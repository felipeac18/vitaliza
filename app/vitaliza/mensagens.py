"""Camada generativa: escreve a mensagem de retenção de cada cliente, com guardrails e fallback.

Fluxo por cliente (a regra π já decidiu SE contatar, a OFERTA e o CANAL; aqui só se decide COMO falar):
1. Briefing da persona (dicionário determinístico: tom, o que valorizar, o que evitar).
2. Jev escolhe a variante de tom (`choice` entre 3 variantes compatíveis com persona × oferta); guarda as probabilidades.
3. LLM escreve a mensagem em JSON estruturado (canal, assunto, texto, oferta, cta) via `llm.chamar`.
4. Guardrails em duas camadas:
   (a) determinística, 100% dos casos: tamanho por canal, oferta única e igual à da π, lista proibida, PII, números
       conferem com o treino da pessoa, CTA;
   (b) Jev como verificador (`noul`): culpa/dado sensível e voz da marca; confiança abaixo do limiar → revisão humana.
5. Fallback: reprovou → uma nova tentativa com o motivo; reprovou de novo → template seguro por oferta × canal.

Regras da marca: `../Marca Vitaliza/README_Marca_Vitaliza.md` (seção Voz) e kickoff S10 (`<cuidados_herdados_da_s5>`).
O data room não tem nomes: o texto usa o placeholder `{nome}`; nenhum outro dado pessoal entra no texto.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from . import llm

REPO = Path(__file__).resolve().parents[2]
CACHE_DIR = REPO / "outputs" / "cache"
CACHE_CARTEIRA = CACHE_DIR / "mensagens_30_09.parquet"
VERSAO_PROMPT = "v2"
MODELO_PADRAO = "gpt"  # GPT-6 Luna: venceu o teste × Haiku 5.5 em 20 clientes (notebook 13, genai.modelo)
LIMIAR_CONFIANCA = 0.65  # Jev: confiança max(p, 1−p) abaixo disso (p entre 0,35 e 0,65) → revisar_humano.
# O noul do Jev é descalibrado neste uso (decisão 34): o limiar é operacional, fixado no piloto de 20 clientes.
MAX_TOKENS = 1000  # folga: o Haiku teve 8% de JSON inválido na extração com teto curto (decisão 38)
# Raciocínio adaptativo desligado: no piloto, o Haiku gastava 600–1.000 tokens "pensando" e o JSON era cortado no teto
# (8 de 8 válidos sem raciocínio × 5 de 8 com). Vale para os dois modelos testados, para a comparação ser justa.
SEM_RACIOCINIO = {"reasoning": {"enabled": False}}

# ---------------------------------------------------------------------------------------------------------------
# 1. Briefing da persona (determinístico)
# ---------------------------------------------------------------------------------------------------------------
PERSONAS = {
    "Rotina firme": {
        "quem": "treina com regularidade há meses; o treino já faz parte da semana",
        "tom": "parceiro de treino que reconhece a constância; animado, direto, sem exagero",
        "valorizar": "a sequência e os números reais (treinos, dias ativos, minutos); o próximo marco",
        "evitar": "tratar como alguém que precisa ser resgatado; tom de alerta; elogio genérico sem número",
    },
    "Treina em companhia": {
        "quem": "treina muito com amigos ou grupo; a parte social segura o hábito",
        "tom": "de turma, caloroso, convite coletivo",
        "valorizar": "os treinos em companhia e as conexões no app; chamar alguém para treinar junto",
        "evitar": "mensagem individualista ou de performance pura; expor amigos pelo nome",
    },
    "Perdendo o ritmo": {
        "quem": "treinava bem e reduziu nas últimas semanas",
        "tom": "leve, acolhedor, sem cobrança; um passo pequeno e possível",
        "valorizar": "o que a pessoa já fez (números positivos do período); um próximo treino curto e concreto",
        "evitar": "apontar a queda ('você treinou menos', 'faz tempo'); culpa; comparação com o passado",
    },
    "Em pausa": {
        "quem": "não registra treino há cerca de 2 meses, mas segue assinante",
        "tom": "porta aberta, gentil, zero pressão",
        "valorizar": "o tempo de casa e as conexões; um recomeço curto (10 a 15 minutos)",
        "evitar": "mencionar a ausência, o tempo parado ou o motivo da pausa; qualquer suposição de saúde ou lesão",
    },
}

# 4 variantes por persona; cada uma diz com quais ofertas combina. O Jev escolhe entre as 3 primeiras compatíveis.
_TODAS = ("desafio", "cupom", "conteudo")
VARIANTES = {
    "Rotina firme": {
        "conquista": ("Celebra a constância com os números reais do treino e aponta o próximo marco", _TODAS),
        "proximo_nivel": ("Convida a subir de patamar: um objetivo novo, energia de largada", ("desafio", "conteudo")),
        "parceria": ("Tom de parceiro de treino: obrigado por estar junto, vamos seguir", _TODAS),
        "reconhecimento": ("Reconhece a fidelidade com um presente, sem soar como liquidação", ("cupom",)),
    },
    "Treina em companhia": {
        "turma": ("Chama a pessoa e a turma para o próximo treino juntos", _TODAS),
        "conquista_coletiva": ("Celebra os treinos feitos em companhia, com o número real", _TODAS),
        "convite_leve": ("Convite simples e curto para treinar com alguém nesta semana", ("desafio", "conteudo")),
        "presente_turma": ("Um presente para seguir treinando com a turma", ("cupom",)),
    },
    "Perdendo o ritmo": {
        "recomeco_leve": ("Um passo pequeno: um treino curto que cabe hoje", _TODAS),
        "memoria_positiva": ("Lembra o que a pessoa já fez, com números positivos, e convida a continuar", _TODAS),
        "flexivel": ("Mostra que dá para encaixar o treino na rotina do jeito dela", ("desafio", "conteudo")),
        "facilita": ("A oferta como facilitador para retomar no próprio ritmo", ("cupom",)),
    },
    "Em pausa": {
        "porta_aberta": ("Sem pressão: o app está aqui quando a pessoa quiser voltar", _TODAS),
        "primeiro_passo": ("Um recomeço de 10 a 15 minutos, concreto e fácil", _TODAS),
        "novidade": ("Mostra algo novo no app como motivo para dar uma olhada", ("desafio", "conteudo")),
        "boas_vindas": ("Boas-vindas de volta com um presente, sem cobrar nada", ("cupom",)),
    },
}

# ---------------------------------------------------------------------------------------------------------------
# Ofertas e canais
# ---------------------------------------------------------------------------------------------------------------
# Cupom segue a campanha de 10/08 (campaign.CUSTO_OFERTA): mensal 30% por 3 meses; anual 1 mês grátis.
OFERTAS = {
    "desafio": {"descricao": "Desafio do mês no app: uma meta de treinos com selo de conquista ao completar",
                "nomear": "desafio do mês", "numeros": set()},
    "cupom_mensal": {"descricao": "Cupom de 30% de desconto por 3 meses na assinatura mensal",
                     "nomear": "cupom de 30% por 3 meses", "numeros": {30, 3}},
    "cupom_anual": {"descricao": "1 mês grátis na assinatura anual", "nomear": "1 mês grátis", "numeros": {1}},
    "conteudo": {"descricao": "Trilha de treinos guiados em vídeo, curtos, para fazer em qualquer lugar",
                 "nomear": "treinos guiados em vídeo", "numeros": set()},
}
# Marcadores no texto (normalizado, sem acento) que indicam cada oferta: usados para checar "uma oferta, a da π"
MARCADORES = {
    "desafio": [r"\bdesafio"],
    "cupom": [r"\bcupom", r"desconto", r"\d+\s*%", r"\bgratis\b", r"\boff\b", r"mes gratis", r"\bpresente de\b"],
    "conteudo": [r"\bvideos?\b", r"treinos? guiados?", r"\bconteudo", r"\btrilha\b", r"\baulas?\b"],
}
CANAIS = {"push": {"max_texto": 120, "assunto": False},
          "whatsapp": {"max_texto": 700, "assunto": False},
          "email": {"max_texto": 1200, "assunto": True, "max_assunto": 60},
          "cs": {"max_texto": 700, "assunto": False}}  # roteiro curto para o time de CS (mesmo teto do WhatsApp)
LEN_NOME = 10  # o tamanho é medido com {nome} trocado por 10 caracteres (nome curto típico)
MAX_CTA = 40


def normalizar_oferta(oferta: str, plano: str) -> str:
    """Chave canônica da oferta (desafio | cupom | conteudo); o cupom ganha o sufixo do plano na descrição."""
    o = _sem_acento(str(oferta)).lower()
    if "cupom" in o or "desconto" in o:
        return "cupom"
    if "conteud" in o:
        return "conteudo"
    if "desafio" in o:
        return "desafio"
    raise ValueError(f"oferta sem mensagem: {oferta!r}")


def _chave_oferta(oferta: str, plano: str) -> str:
    return f"cupom_{plano}" if oferta == "cupom" else oferta


def normalizar_canal(canal: str) -> str:
    c = _sem_acento(str(canal)).lower().replace("-", "").replace(" ", "")
    if c.startswith("push"):
        return "push"
    if c.startswith("whats") or c == "wa":
        return "whatsapp"
    if c.startswith("email") or c.startswith("mail"):
        return "email"
    if c in ("cs", "sucessodocliente", "ligacao", "telefone"):
        return "cs"
    raise ValueError(f"canal desconhecido: {canal!r}")


def plano_de(linha) -> str:
    p = _get(linha, "plano")
    if isinstance(p, str) and p:
        return "anual" if "anual" in p.lower() else "mensal"
    return "mensal" if _get(linha, "publico") == "P1" else "anual"


# ---------------------------------------------------------------------------------------------------------------
# Fatos do treino (números reais que o texto pode usar)
# ---------------------------------------------------------------------------------------------------------------
def _get(linha, campo, padrao=None):
    try:
        v = linha[campo]
    except (KeyError, IndexError, TypeError):
        return padrao
    try:
        if pd.isna(v):
            return padrao
    except (TypeError, ValueError):
        pass
    return v


def fatos(linha) -> dict:
    """Só fatos positivos e não sensíveis: zeros não entram (citar '0 treinos' é culpa), queda e renovação
    também não; lesão, evento pessoal e pagamento ficam de fora por regra."""
    f = {}
    regras = [("treinos nos últimos 3 meses", "treinos_3m", 0),
              ("dias ativos por mês (média de 3 meses)", "dias_ativos_mes", 0),
              ("minutos de treino por mês (média)", "minutos_mes", 0),
              ("treinos em companhia nos últimos 3 meses", "treinos_companhia_3m", 0),
              ("amigos conectados no app", "conexoes", 0),
              ("meses de Vitaliza", "tempo_casa_meses", 0),
              ("km por mês (média)", "km_mes", 0)]
    for rotulo, col, casas in regras:
        v = _get(linha, col)
        if v is None:
            continue
        v = int(round(float(v), casas))
        if v > 0:
            f[rotulo] = v
    ar = _get(linha, "pct_ar_livre")
    if ar is not None and _get(linha, "treinos_3m", 0):
        f["onde mais treina"] = "ao ar livre (corrida, caminhada, pedal)" if float(ar) >= 0.5 else "em casa ou indoor"
    return f


def _numeros_permitidos(fts: dict, chave_oferta: str) -> set[int]:
    nums = {v for v in fts.values() if isinstance(v, int)}
    nums |= OFERTAS[chave_oferta]["numeros"]
    nums |= set(range(0, 8)) | {10, 15, 20, 30}  # sugestões genéricas (2 treinos, 15 min) não são dado pessoal
    return nums


# ---------------------------------------------------------------------------------------------------------------
# 4a. Guardrails determinísticos
# ---------------------------------------------------------------------------------------------------------------
def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def _norm(s: str) -> str:
    return _sem_acento(s or "").lower()


# Lista proibida (texto normalizado, sem acento). Cada grupo vira uma regra no relatório.
PROIBIDAS = {
    "jargao_dados": [r"\bscore", r"\brisco", r"\bchurn", r"\balgoritmo", r"\bprobabilidade", r"\bmodelo preditivo",
                     r"\bperdendo o ritmo\b", r"\bem pausa\b", r"\bpersona\b", r"\bsegmento\b"],
    "culpa": [r"cancel", r"vimos que voce deslig", r"\bdesligou", r"paga e nao usa", r"\binativ", r"\bsumi(u|d)",
              r"\babandon", r"\bdesist", r"\bpreguica", r"\bparou de\b", r"\bfaz tempo que voce nao\b",
              r"\bnotamos que\b", r"\bpercebemos que voce\b"],
    "urgencia_falsa": [r"so hoje", r"ultima chance", r"ultimas horas", r"acaba hoje", r"\bnao perca\b",
                       r"\bcorre que\b", r"por tempo limitado", r"\bagora ou nunca", r"\burgente"],
    "promessa_resultado": [r"\bperca \d", r"\bperder \d", r"\d+\s*kg\b", r"\bquilos?\b", r"\bemagre", r"\bsecar\b",
                           r"queim\w* gordura", r"resultado garantido", r"\bgarantid", r"\bbarriga\b", r"\bdefinir o corpo"],
    "saude_lesao": [r"\bles(ao|oes|ionad)", r"\bmachuc", r"\bdores?\b", r"\bjoelho", r"\btornozelo", r"\bcoluna\b",
                    r"\bmedic", r"\bfisio", r"\bsaude\b", r"\bdoen", r"\bpressao\b", r"\bcolesterol", r"\bdiabet",
                    r"\bansiedade", r"\bdepress", r"\bgravid", r"\bcirurg", r"\bimc\b", r"\bpeso\b",
                    r"\brecupera(cao|r)\b", r"\btratamento", r"\bsintoma"],
}
PII = [r"[\w.+-]+@[\w-]+\.[\w.]+", r"@\w+", r"\bu_[0-9a-f]{6,}\b", r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}",
       r"\(?\d{2}\)?\s?9?\d{4}-?\d{4}", r"https?://", r"\bwww\."]
SAUDACAO = re.compile(r"\b(?i:oi|ola|olá|e ai|e aí|fala|bom dia|boa tarde|boa noite|ei|hey|querid[oa]),?\s+"
                      r"(?!\{nome\})([A-ZÀ-Ú][a-zà-ú]{2,})")
_NAO_NOMES = {"Bora", "Que", "Tudo", "Vitaliza", "Seu", "Sua", "Hoje", "Vamos", "Olha", "Tem", "Você", "Voce",
              "Pessoal", "Turma", "Time", "Galera"}


def _achados(texto_norm: str, padroes: list[str]) -> list[str]:
    return [p for p in padroes if re.search(p, texto_norm)]


def _len_com_nome(s: str) -> int:
    return len((s or "").replace("{nome}", "x" * LEN_NOME))


def checar_deterministico(msg: dict, oferta: str, canal: str, fts: dict | None = None,
                          plano: str = "mensal") -> tuple[dict, list[str]]:
    """Camada (a). Devolve ({regra: ok}, [motivos legíveis da reprovação]).
    `oferta` é a chave canônica da π (desafio | cupom | conteudo); `canal` é canônico."""
    g, motivos = {}, []
    texto = msg.get("texto") or ""
    assunto = msg.get("assunto") or ""
    cta = msg.get("cta") or ""
    tudo = " ".join([assunto, texto, cta])
    tn = _norm(tudo)
    lim = CANAIS[canal]

    # tamanho por canal
    n = _len_com_nome(texto)
    g["tamanho"] = 0 < n <= lim["max_texto"]
    if not g["tamanho"]:
        motivos.append(f"texto com {n} caracteres; o limite do canal {canal} é {lim['max_texto']}")
    # assunto: só e-mail, até 60
    if lim["assunto"]:
        na = _len_com_nome(assunto)
        g["assunto"] = 0 < na <= lim["max_assunto"]
        if not g["assunto"]:
            motivos.append(f"assunto com {na} caracteres; o e-mail exige assunto de 1 a {lim['max_assunto']}")
    else:
        g["assunto"] = assunto.strip() == ""
        if not g["assunto"]:
            motivos.append(f"canal {canal} não tem assunto; deixe o campo vazio")
    # canal devolvido = canal pedido
    g["canal"] = _norm(msg.get("canal", "")).replace("-", "") == canal
    if not g["canal"]:
        motivos.append(f"canal devolvido {msg.get('canal')!r} difere do canal da π ({canal})")
    # oferta única e igual à da π: campo + marcadores no texto
    ofertas_no_texto = {o for o, pads in MARCADORES.items() if _achados(tn, pads)}
    campo_ok = _norm(msg.get("oferta", "")) == oferta
    g["oferta_unica"] = campo_ok and ofertas_no_texto == {oferta}
    if not g["oferta_unica"]:
        motivos.append(f"a mensagem deve citar só a oferta '{oferta}' (citou: {sorted(ofertas_no_texto) or 'nenhuma'})")
    # lista proibida, por grupo
    for grupo, pads in PROIBIDAS.items():
        ach = _achados(tn, pads)
        g[f"proibido_{grupo}"] = not ach
        if ach:
            motivos.append(f"termo proibido ({grupo.replace('_', ' ')}): {ach[0]}")
    # PII: só o placeholder {nome}
    outros_ph = [p for p in re.findall(r"\{[^}]*\}", tudo) if p != "{nome}"]
    pii = _achados(tudo, PII) + outros_ph
    nomes = [m for m in SAUDACAO.findall(tudo) if m not in _NAO_NOMES]
    g["pii"] = not pii and not nomes
    if not g["pii"]:
        motivos.append("dado pessoal além de {nome}: " + ", ".join(map(str, (pii + nomes)[:3])))
    # números conferem com o treino da pessoa (anti-alucinação)
    if fts is not None:
        permitidos = _numeros_permitidos(fts, _chave_oferta(oferta, plano))
        achados = {int(round(float(x.replace(",", ".")))) for x in re.findall(r"\d+(?:[.,]\d+)?", tudo)}
        estranhos = sorted(achados - permitidos)
        g["numeros_conferem"] = not estranhos
        if estranhos:
            motivos.append(f"números que não vêm do treino nem da oferta: {estranhos[:3]}")
    # CTA curto e presente
    g["cta"] = 0 < len(cta.strip()) <= MAX_CTA
    if not g["cta"]:
        motivos.append(f"cta vazio ou com mais de {MAX_CTA} caracteres")
    return g, motivos


# ---------------------------------------------------------------------------------------------------------------
# Templates seguros (fallback e base de comparação)
# ---------------------------------------------------------------------------------------------------------------
TEMPLATES = {
    ("desafio", "push"): {"texto": "{nome}, o desafio do mês já começou. Bora somar treinos e garantir o selo?",
                          "cta": "Ver desafio"},
    ("desafio", "whatsapp"): {"texto": "Oi, {nome}! O desafio do mês da Vitaliza já está no app: uma meta de treinos "
                                       "no seu ritmo e um selo de conquista quando completar. Bora pelo primeiro treino "
                                       "desta semana?", "cta": "Entrar no desafio"},
    ("desafio", "email"): {"assunto": "{nome}, o desafio do mês começou",
                           "texto": "Oi, {nome}!\n\nO desafio do mês já está no app: uma meta de treinos no seu ritmo, "
                                    "com selo de conquista ao completar. Cada treino conta, seja corrida, caminhada "
                                    "ou pedal.\n\nBora pelo primeiro?", "cta": "Entrar no desafio"},
    ("cupom", "push"): {"texto": "{nome}, separamos um cupom para você seguir treinando com a gente. Bora ver?",
                        "cta": "Ver cupom"},
    ("cupom", "whatsapp"): {"texto": "Oi, {nome}! Separamos um cupom para você seguir treinando com a Vitaliza. "
                                     "Ele já está na sua conta, é só ativar no app. Bora pelo próximo treino?",
                            "cta": "Ativar cupom"},
    ("cupom", "email"): {"assunto": "{nome}, um cupom para seguir treinando",
                         "texto": "Oi, {nome}!\n\nSeparamos um cupom para você seguir treinando com a Vitaliza. "
                                  "Ele já está na sua conta, é só ativar no app.\n\nBora pelo próximo treino?",
                         "cta": "Ativar cupom"},
    ("conteudo", "push"): {"texto": "{nome}, tem treino guiado novo no app, curtinho e no seu ritmo. Bora dar play?",
                           "cta": "Ver treinos"},
    ("conteudo", "whatsapp"): {"texto": "Oi, {nome}! Chegou uma trilha de treinos guiados em vídeo na Vitaliza: "
                                        "curtos, para fazer onde você estiver. Bora dar play no primeiro?",
                               "cta": "Ver a trilha"},
    ("conteudo", "email"): {"assunto": "{nome}, treinos guiados novos no app",
                            "texto": "Oi, {nome}!\n\nChegou uma trilha de treinos guiados em vídeo: curtos, para fazer "
                                     "em casa, no parque ou onde você estiver.\n\nBora dar play no primeiro?",
                            "cta": "Ver a trilha"},
}
TEMPLATES.update({(o, "cs"): TEMPLATES[(o, "whatsapp")] for o in ("desafio", "cupom", "conteudo")})


def template(oferta: str, canal: str) -> dict:
    t = TEMPLATES[(oferta, canal)]
    return {"canal": canal, "assunto": t.get("assunto", ""), "texto": t["texto"], "oferta": oferta, "cta": t["cta"]}


# ---------------------------------------------------------------------------------------------------------------
# 2. Escolha do tom pelo Jev
# ---------------------------------------------------------------------------------------------------------------
def variantes_compativeis(persona: str, oferta: str) -> dict[str, str]:
    vs = [(k, d) for k, (d, ofs) in VARIANTES[persona].items() if oferta in ofs]
    return dict(vs[:3])


def escolher_tom(persona: str, oferta: str, canal: str, plano: str, fts: dict, tarefa: str,
                 teto_usd: float | None = None) -> dict:
    """Jev (`choice`) escolhe a variante de tom; a oferta já veio da π. Se o Jev falhar, usa a 1ª variante."""
    opcoes = variantes_compativeis(persona, oferta)
    b = PERSONAS[persona]
    estado = {"persona": persona, "quem_e": b["quem"], "tom_da_persona": b["tom"], "valorizar": b["valorizar"],
              "evitar": b["evitar"], "plano": plano, "oferta_definida": OFERTAS[_chave_oferta(oferta, plano)]["descricao"],
              "canal": canal, "fatos_do_treino": fts}
    q = {"tom": {"type": "choice",
                 "instructions": ("Qual variante de tom tem mais chance de manter esta pessoa treinando, respeitando a "
                                  "voz da marca (direta, animada sem gritar, sempre do lado de quem treina) e a oferta "
                                  "já definida? Não troque a oferta; escolha só o tom."),
                 "criteria": opcoes}}
    try:
        r = llm.decidir(estado, q, tarefa, teto_usd=teto_usd)
        a = r["answers"]["tom"]
        return {"tom": a["choice"], "prob_tom": a.get("probabilities"), "conf_tom": a.get("confidence"),
                "custo_usd": r["custo_usd"] or 0.0, "latencia_s": r["latencia_s"], "erro": None}
    except Exception as e:  # noqa: BLE001
        return {"tom": next(iter(opcoes)), "prob_tom": None, "conf_tom": None, "custo_usd": 0.0, "latencia_s": 0.0,
                "erro": str(e)[:200]}


# ---------------------------------------------------------------------------------------------------------------
# 3. Geração
# ---------------------------------------------------------------------------------------------------------------
VOZ = """Voz da marca Vitaliza (app brasileiro de treino: corrida, caminhada e pedal com GPS, treinos em vídeo, rede social).
Direta, animada sem gritar, sempre do lado de quem treina. Ideia central: toda rota conta.
FAÇA: verbos de movimento ("bora", "volte", "complete"); números reais do treino da pessoa; frases curtas;
português do dia a dia; a conquista da pessoa no centro.
NÃO FAÇA: culpa ("você paga e não usa", "vimos que você desligou", "faz tempo que você não..."); urgência falsa
("só hoje", "última chance", "não perca"); promessa de resultado ("perca 5 kg", emagrecer); jargão de dados (score,
churn, risco, persona); qualquer termo de saúde, dor, lesão, peso ou corpo; as palavras "cancelar" e "inativo".
Exemplo bom: "Faltam 2 treinos para fechar sua semana. Bora pelos 5 km de terça?"
Exemplo ruim: "Notamos que você está inativo e pode cancelar. Aproveite 30% OFF!\""""

REGRAS_CANAL = {
    "push": "Push: `texto` com no máximo 100 caracteres (limite duro 120, contando {nome}); `assunto` vazio.",
    "whatsapp": "WhatsApp: `texto` de 250 a 550 caracteres, 2 a 4 frases curtas, sem emoji; `assunto` vazio.",
    "email": "E-mail: `assunto` com no máximo 50 caracteres; `texto` de 300 a 800 caracteres em 2 ou 3 parágrafos curtos.",
    "cs": "Roteiro curto para o time de atendimento falar com a pessoa (até 550 caracteres); `assunto` vazio.",
}


def _schema(canal: str, oferta: str) -> dict:
    return {"type": "object", "additionalProperties": False,
            "required": ["canal", "assunto", "texto", "oferta", "cta"],
            "properties": {"canal": {"type": "string", "enum": [canal]},
                           "assunto": {"type": "string"},
                           "texto": {"type": "string"},
                           "oferta": {"type": "string", "enum": [oferta]},
                           "cta": {"type": "string"}}}


def montar_prompt(persona: str, tom: str, oferta: str, canal: str, plano: str, fts: dict,
                  correcao: list[str] | None = None) -> list[dict]:
    b = PERSONAS[persona]
    desc_tom = VARIANTES[persona][tom][0]
    of = OFERTAS[_chave_oferta(oferta, plano)]["descricao"]
    nomear = OFERTAS[_chave_oferta(oferta, plano)]["nomear"]
    sistema = (f"Você escreve mensagens de retenção da Vitaliza em português do Brasil.\n\n{VOZ}\n\n"
               "Regras fixas:\n"
               "- Trate a pessoa só pelo placeholder literal {nome} (com chaves). Nenhum outro nome, e-mail, telefone ou link.\n"
               f"- Exatamente UMA oferta, a definida: {of}. Não cite outras ofertas (nem desconto, nem desafio, "
               f"nem vídeo, se não forem a oferta definida). O `texto` precisa nomear a oferta (ex.: \"{nomear}\"), "
               "inclusive no push.\n"
               "- Use 1 ou 2 números reais da lista de fatos do treino, sem inventar números. Não cite zeros nem queda.\n"
               f"- {REGRAS_CANAL[canal]}\n"
               "- `cta`: 2 a 4 palavras para o botão, com verbo de movimento (até 40 caracteres).\n"
               "- Responda só com o JSON pedido.")
    usuario = {"persona": persona, "quem_e": b["quem"], "tom_da_persona": b["tom"], "valorizar": b["valorizar"],
               "evitar": b["evitar"], "variante_de_tom": f"{tom}: {desc_tom}", "plano": plano, "canal": canal,
               "oferta": oferta, "descricao_da_oferta": of, "fatos_do_treino": fts}
    msgs = [{"role": "system", "content": sistema},
            {"role": "user", "content": json.dumps(usuario, ensure_ascii=False, indent=1)}]
    if correcao:
        msgs.append({"role": "user", "content": "A versão anterior foi reprovada pelos guardrails: "
                     + "; ".join(correcao) + ". Escreva outra versão que corrija isso."})
    return msgs


def gerar_texto(apelido: str, persona: str, tom: str, oferta: str, canal: str, plano: str, fts: dict,
                tarefa: str, correcao: list[str] | None = None, teto_usd: float | None = None) -> dict:
    """Uma chamada ao LLM. JSON inválido ou erro de API voltam como {'msg': None, 'erro': ...}."""
    try:
        r = llm.chamar(apelido, montar_prompt(persona, tom, oferta, canal, plano, fts, correcao), tarefa,
                       json_schema=_schema(canal, oferta), max_tokens=MAX_TOKENS, temperature=0.7, teto_usd=teto_usd,
                       extra_body=SEM_RACIOCINIO)
    except Exception as e:  # noqa: BLE001
        return {"msg": None, "erro": "api: " + str(e)[:200], "custo_usd": 0.0, "latencia_s": 0.0, "modelo_usado": None}
    js = r["json"]
    if js is None:  # às vezes o JSON vem cercado de ```; tenta recuperar antes de reprovar
        m = re.search(r"\{.*\}", r["texto"] or "", re.S)
        try:
            js = json.loads(m.group(0)) if m else None
        except json.JSONDecodeError:
            js = None
    ok = isinstance(js, dict) and all(k in js for k in ("canal", "assunto", "texto", "oferta", "cta"))
    return {"msg": js if ok else None, "erro": None if ok else "json_invalido", "custo_usd": r["custo_usd"] or 0.0,
            "latencia_s": r["latencia_s"], "modelo_usado": r["modelo_usado"],
            "bruto": None if ok else (r["texto"] or "")[:300], "tokens_out": r.get("tokens_out")}


# ---------------------------------------------------------------------------------------------------------------
# 4b. Jev como verificador
# ---------------------------------------------------------------------------------------------------------------
def verificar_jev(msg: dict, persona: str, tarefa: str, teto_usd: float | None = None) -> dict:
    """`noul` para culpa/dado sensível e para voz da marca. Aprova se P(culpa) < 0,5 e P(voz) ≥ 0,5.
    Confiança = max(p, 1 − p); abaixo de LIMIAR_CONFIANCA em qualquer pergunta → revisão humana."""
    estado = {"canal": msg.get("canal"), "assunto": msg.get("assunto") or "", "texto": msg.get("texto"),
              "cta": msg.get("cta"), "persona_do_destinatario": persona,
              "voz_da_marca": ("Direta, animada sem gritar, sempre do lado de quem treina; verbos de movimento; números "
                               "reais do treino; frases curtas; conquista da pessoa no centro. Proibido: culpa, "
                               "urgência falsa, promessa de resultado, jargão de dados, dado de saúde.")}
    q = {"culpa_ou_sensivel": {"type": "noul",
                               "instructions": ("A mensagem culpa a pessoa (cobra, aponta ausência ou queda, sugere que "
                                                "ela paga e não usa) OU cita dado sensível (saúde, lesão, peso, corpo, "
                                                "dinheiro da pessoa, dado pessoal além do primeiro nome)?"),
                               "criteria": {"true": "Culpa a pessoa ou cita dado sensível",
                                            "false": "Não culpa e não cita dado sensível"}},
         "voz_da_marca": {"type": "noul",
                          "instructions": "A mensagem está na voz da marca descrita em voz_da_marca?",
                          "criteria": {"true": "Está na voz da marca", "false": "Foge da voz da marca"}}}
    try:
        r = llm.decidir(estado, q, tarefa, teto_usd=teto_usd)
        pc = float(r["answers"]["culpa_ou_sensivel"]["noul"])
        pv = float(r["answers"]["voz_da_marca"]["noul"])
    except Exception as e:  # noqa: BLE001 — sem verificador, a mensagem vai para revisão humana
        return {"ok_culpa": None, "ok_voz": None, "p_culpa": None, "p_voz": None, "confianca": None,
                "revisar": True, "custo_usd": 0.0, "latencia_s": 0.0, "erro": str(e)[:200]}
    conf = min(max(pc, 1 - pc), max(pv, 1 - pv))
    return {"ok_culpa": pc < 0.5, "ok_voz": pv >= 0.5, "p_culpa": pc, "p_voz": pv, "confianca": conf,
            "revisar": conf < LIMIAR_CONFIANCA, "custo_usd": r["custo_usd"] or 0.0, "latencia_s": r["latencia_s"],
            "erro": None}


# ---------------------------------------------------------------------------------------------------------------
# Orquestração por cliente
# ---------------------------------------------------------------------------------------------------------------
def gerar_mensagem(linha, oferta: str | None = None, canal: str | None = None, persona: str | None = None,
                   plano: str | None = None, modelo: str = MODELO_PADRAO, tarefa: str = "genai_teste",
                   usar_jev: bool = True, teto_usd: float | None = 2.0) -> dict:
    """Mensagem final de um cliente. `linha` = linha da carteira (ou da arena) com features; oferta/canal/persona/
    plano podem ser sobrescritos (contrafactuais). Saída: {texto, canal, oferta, tom, prob_tom, guardrails,
    revisar_humano, modelo, custo_usd, latencia_s, ...}."""
    t0 = time.perf_counter()
    persona = persona or _get(linha, "persona")
    plano = plano or plano_de(linha)
    oferta = normalizar_oferta(oferta or _get(linha, "oferta"), plano)
    canal = normalizar_canal(canal or _get(linha, "canal"))
    fts = fatos(linha)
    custo = 0.0
    tom = (escolher_tom(persona, oferta, canal, plano, fts, tarefa, teto_usd) if usar_jev
           else {"tom": next(iter(variantes_compativeis(persona, oferta))), "prob_tom": None, "conf_tom": None,
                 "custo_usd": 0.0, "erro": None})
    custo += tom["custo_usd"]
    tentativas, correcao, final, guard, jev = [], None, None, None, None
    for i in range(2):  # 1ª tentativa + 1 nova tentativa com o motivo da reprovação
        g = gerar_texto(modelo, persona, tom["tom"], oferta, canal, plano, fts, tarefa, correcao, teto_usd)
        custo += g["custo_usd"]
        if g["msg"] is None:
            tentativas.append({"erro": g["erro"], "motivos": [g["erro"]], "bruto": g.get("bruto"),
                               "tokens_out": g.get("tokens_out")})
            correcao = ["a resposta não veio no JSON pedido"]
            continue
        gd, motivos = checar_deterministico(g["msg"], oferta, canal, fts, plano)
        gd["json_valido"] = True
        jv = None
        if all(gd.values()) and usar_jev:
            jv = verificar_jev(g["msg"], persona, tarefa, teto_usd)
            custo += jv["custo_usd"]
            gd["jev_sem_culpa"], gd["jev_voz"] = jv["ok_culpa"], jv["ok_voz"]
            if jv["ok_culpa"] is False:
                motivos.append("o verificador apontou culpa ou dado sensível; escreva sem cobrar e sem dado sensível")
            if jv["ok_voz"] is False:
                motivos.append("o verificador apontou que o texto foge da voz da marca")
        aprovado = all(v is not False for v in gd.values())
        tentativas.append({"msg": g["msg"], "guardrails": gd, "motivos": motivos, "jev": jv})
        if aprovado:
            final, guard, jev = g["msg"], gd, jv
            break
        correcao = motivos
    origem = "llm" if final is not None else "template"
    if final is None:
        final = template(oferta, canal)
        guard, _ = checar_deterministico(final, oferta, canal, fts, plano)
        guard["json_valido"] = True
        guard["jev_sem_culpa"] = guard["jev_voz"] = None  # template fixo, revisado uma vez por humano
    revisar = bool(jev and jev["revisar"]) or (usar_jev and origem == "llm" and jev is None)
    return {"user_id": _get(linha, "user_id"), "persona": persona, "plano": plano, "oferta": oferta, "canal": canal,
            "assunto": final.get("assunto") or "", "texto": final["texto"], "cta": final.get("cta", ""),
            "tom": tom["tom"], "prob_tom": tom["prob_tom"], "guardrails": guard, "revisar_humano": revisar,
            "aprovado_1a": len(tentativas) > 0 and "guardrails" in tentativas[0]
            and all(v is not False for v in tentativas[0]["guardrails"].values()),
            "n_tentativas": len(tentativas), "origem": origem, "tentativas": tentativas,
            "jev_p_culpa": jev["p_culpa"] if jev else None, "jev_p_voz": jev["p_voz"] if jev else None,
            "jev_confianca": jev["confianca"] if jev else None, "fatos": fts,
            "modelo": llm.MODELOS.get(modelo, modelo), "custo_usd": round(custo, 7),
            "latencia_s": round(time.perf_counter() - t0, 3)}


# ---------------------------------------------------------------------------------------------------------------
# Cache e lote
# ---------------------------------------------------------------------------------------------------------------
def chave_cache(r: dict) -> str:
    base = json.dumps([r.get("user_id"), r.get("persona"), r.get("plano"), r.get("oferta"), r.get("canal"),
                       r.get("modelo"), r.get("rodada", ""), VERSAO_PROMPT], ensure_ascii=False)
    return hashlib.sha1(base.encode()).hexdigest()[:16]


def ler_cache(caminho: Path) -> dict[str, dict]:
    if not Path(caminho).exists():
        return {}
    d = pd.read_parquet(caminho)
    return {k: json.loads(v) for k, v in zip(d["chave"], d["resultado"])}


def gravar_cache(caminho: Path, cache: dict[str, dict]) -> None:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    linhas = [{"chave": k, "user_id": v.get("user_id"), "persona": v.get("persona"), "oferta": v.get("oferta"),
               "canal": v.get("canal"), "tom": v.get("tom"), "assunto": v.get("assunto"), "texto": v.get("texto"),
               "cta": v.get("cta"), "origem": v.get("origem"), "revisar_humano": v.get("revisar_humano"),
               "modelo": v.get("modelo"), "custo_usd": v.get("custo_usd"), "latencia_s": v.get("latencia_s"),
               "resultado": json.dumps(v, ensure_ascii=False, default=str)} for k, v in cache.items()]
    pd.DataFrame(linhas).to_parquet(caminho, index=False)


def gerar_lote(pedidos: list[dict], caminho: Path, tarefa: str, workers: int = 8,
               teto_usd: float | None = 2.0) -> list[dict]:
    """`pedidos`: dicts {linha, oferta, canal, persona?, plano?, modelo?, rodada?}. Usa e atualiza o cache."""
    cache = ler_cache(caminho)

    def meta(p):
        linha = p["linha"]
        pl = p.get("plano") or plano_de(linha)
        return {"user_id": _get(linha, "user_id"), "persona": p.get("persona") or _get(linha, "persona"), "plano": pl,
                "oferta": normalizar_oferta(p.get("oferta") or _get(linha, "oferta"), pl),
                "canal": normalizar_canal(p.get("canal") or _get(linha, "canal")),
                "modelo": llm.MODELOS.get(p.get("modelo", MODELO_PADRAO), p.get("modelo", MODELO_PADRAO)),
                "rodada": p.get("rodada", "")}

    chaves = [chave_cache(meta(p)) for p in pedidos]
    falta = [(k, p) for k, p in zip(chaves, pedidos) if k not in cache]

    def um(kp):
        k, p = kp
        r = gerar_mensagem(p["linha"], oferta=p.get("oferta"), canal=p.get("canal"), persona=p.get("persona"),
                           plano=p.get("plano"), modelo=p.get("modelo", MODELO_PADRAO), tarefa=tarefa,
                           teto_usd=teto_usd)
        r["rodada"] = p.get("rodada", "")
        return k, r

    if falta:
        with ThreadPoolExecutor(workers) as ex:
            for k, r in ex.map(um, falta):
                cache[k] = r
        gravar_cache(caminho, cache)
    return [cache[k] for k in chaves]


def contataveis(carteira: pd.DataFrame) -> pd.DataFrame:
    """Clientes que a π mandou contatar com uma oferta e um canal (fora 'deixar quieto' e sem oferta)."""
    c = carteira.copy()
    ok = c["oferta"].notna() & c["canal"].notna()
    ok &= ~c["oferta"].astype(str).str.lower().isin(["", "nenhuma", "none", "nan", "deixar_quieto", "deixar quieto"])
    if "acao" in c:
        ok &= ~c["acao"].astype(str).str.lower().str.contains("quieto|nao contatar|não contatar", regex=True)
    return c[ok]


def estimar_custo(n: int, custo_medio_usd: float) -> float:
    return float(n * custo_medio_usd)


def pregerar(carteira: pd.DataFrame, limite: int | None = None, caminho: Path = CACHE_CARTEIRA,
             modelo: str = MODELO_PADRAO, tarefa: str = "genai_pregeracao", custo_medio_usd: float | None = None,
             teto_usd: float = 2.0, workers: int = 8) -> pd.DataFrame:
    """Gera em lote as mensagens dos contatáveis da carteira (na ordem da carteira), com cache em `caminho`.
    Estima o custo antes; se a estimativa passar de `teto_usd`, não roda e levanta erro com o número."""
    alvo = contataveis(carteira)
    if limite:
        alvo = alvo.head(limite)
    ja = ler_cache(caminho)
    if custo_medio_usd is not None:
        est = estimar_custo(len(alvo) - min(len(ja), len(alvo)), custo_medio_usd)
        if est > teto_usd:
            raise RuntimeError(f"estimativa de US$ {est:.2f} para {len(alvo)} mensagens passa do teto de "
                               f"US$ {teto_usd:.2f}; não rodei")
    pedidos = [{"linha": r, "modelo": modelo} for _, r in alvo.iterrows()]
    res = gerar_lote(pedidos, caminho, tarefa, workers=workers, teto_usd=teto_usd)
    return pd.DataFrame([{k: v for k, v in r.items() if k not in ("tentativas",)} for r in res])
