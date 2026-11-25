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
6. Duas versões por cliente (`gerar_versoes`): canal da π e canal alternativo (e-mail ↔ WhatsApp).
7. Ligação do CS (`ligacao_cs`): roteiro em JSON (abertura, 3 pontos, fechamento), até 600 caracteres, sem emoji.
8. Contexto do modelo preditivo no prompt (`contexto_modelo`): segmento, persona, faixa de risco (tercil de p no
   público) e os 2–3 fatores SHAP de comportamento e do momento da assinatura, marcados "NUNCA citar no texto"; o guardrail de jargão bloqueia.

Emojis (pedido do Felipe, 02/11): até 2 no push, no WhatsApp e no corpo do e-mail; 0 no assunto e no roteiro de CS;
só os da lista de permitidos (movimento e conquista). O README da marca proíbe ícones em emoji no DESIGN GRÁFICO
(seção Grafismo: "Nada de ... ícones em emoji"); ele não trata do texto das mensagens, então não há conflito.

Regras da marca: `../Marca Vitaliza/README_Marca_Vitaliza.md` (seção Voz) e kickoff S10 (`<cuidados_herdados_da_s5>`).
O data room não tem nomes: o texto usa o placeholder `{nome}`; nenhum outro dado pessoal entra no texto.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from . import llm

REPO = Path(__file__).resolve().parents[2]
CACHE_DIR = REPO / "outputs" / "cache"
CACHE_CARTEIRA = CACHE_DIR / "mensagens_30_09.parquet"
CACHE_CARTEIRA_V2 = CACHE_DIR / "mensagens_30_09_v2.parquet"
VERSAO_PROMPT = "v3"  # v3: emojis, 2–3 fatos, roteiro de CS, contexto do modelo preditivo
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
CANAIS = {"push": {"max_texto": 120, "assunto": False, "max_emoji": 2},
          "whatsapp": {"max_texto": 700, "assunto": False, "max_emoji": 2},
          "email": {"max_texto": 1200, "assunto": True, "max_assunto": 60, "max_emoji": 2},  # 0 no assunto
          "ligacao_cs": {"max_texto": 600, "assunto": False, "max_emoji": 0, "roteiro": True}}  # roteiro do atendente
ALTERNATIVO = {"email": "whatsapp", "whatsapp": "email"}  # quando a carteira não traz `canal_alternativo`

# Emojis: lista de permitidos (movimento e conquista). Qualquer outro reprova; os proibidos têm motivo próprio.
EMOJI_PERMITIDOS = set("🏃🚶🚴🏊💪🔥🎯🏆🥇🏅✨⭐🌟👟📅🗓✅🙌👏🎉🚀📍🌅☀🌳")
EMOJI_PROIBIDOS = set("🩺💊⚖🤕🏥💉🤒🩹🦴⚠⏰🚨⏳⌛❗‼❌🛑⛔😢😞😔💔😡🍔🍩📉")
_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF\u203C\u2049\u3030\u303D]"
                       "(?:[\uFE0F\U0001F3FB-\U0001F3FF]|\u200D[\u2640\u2642\u2600-\u27BF\U0001F000-\U0001FAFF]\uFE0F?)*")


def emojis(s: str) -> list[str]:
    """Emojis do texto, um por sequência (tom de pele, gênero e ZWJ ficam com o emoji-base)."""
    return [m[0] for m in _EMOJI_RE.findall(s or "")]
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
    if "ligac" in c or c in ("cs", "sucessodocliente", "telefone"):
        return "ligacao_cs"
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
    pq = _get(linha, "hm_pct_parque")
    if pq is not None and float(pq) >= 0.5 and _get(linha, "treinos_3m", 0):
        f["onde mais treina"] = "em parques, ao ar livre"
    return f


# Contexto do modelo preditivo: entra no prompt para orientar o tom, NUNCA no texto (guardrail de jargão bloqueia).
# Rótulo honesto (banca de Tecnologia, decisão 116): o bloco junta comportamento E o momento da assinatura (tempo de casa
# e meses como assinante são calendário, não comportamento). O conteúdo não mudou; o nome antigo fica como apelido.
FATORES_COMPORTAMENTO_E_MOMENTO = {
    "dias_ativos_mes": "dias ativos por mês", "dias_ult_mes_taxa": "dias ativos no último mês",
    "tendencia": "tendência de treino", "minutos_mes": "minutos de treino por mês", "treinos_3m": "treinos em 3 meses",
    "pct_ar_livre": "parcela de treinos ao ar livre", "pct_companhia": "parcela de treinos em companhia",
    "treinos_companhia_3m": "treinos em companhia", "zero_treino_2m": "sem treino em 2 meses",
    "sessoes_app_mes": "sessões no app por mês", "conexoes": "amigos conectados", "posts_3m": "posts na rede",
    "tempo_casa_meses": "tempo de casa", "meses_assinante_3m": "meses como assinante"}
FATORES_COMPORTAMENTO = FATORES_COMPORTAMENTO_E_MOMENTO  # apelido (app e versões anteriores)


def faixas_risco(df: pd.DataFrame, col_p: str = "p_churn", col_grupo: str = "publico") -> pd.Series:
    """Faixa de risco (baixa | média | alta) pelos tercis de p dentro do público; None onde p não existe (R)."""
    def um(s):
        if s.notna().sum() < 3:
            return pd.Series([None] * len(s), index=s.index, dtype=object)
        return pd.qcut(s.rank(method="first"), 3, labels=["baixa", "média", "alta"]).astype(object)
    return df.groupby(col_grupo, group_keys=False)[col_p].apply(um).reindex(df.index)


# Fase de tempo de casa (segundo eixo dos segmentos de risco, notebook 16, seção 8): mesmos cortes de 6 e 24 meses.
# A orientação por fase é hipótese [H], lida no E1 por fase; não muda a oferta nem a regra π (o tempo de casa já
# está no score).
FASES = ["Chegando (até 6 meses)", "Firmando (6 a 24 meses)", "Veterano (2 anos ou mais)"]
BRIEFING_FASE = {
    FASES[0]: {"gancho": "Formação de hábito e primeira meta: desafio curto.",
               "tom": "Boas-vindas e incentivo: celebrar os primeiros treinos, sem cobrar constância.",
               "frequencia": "Padrão da regra π (e-mail no dia 0 e push no dia 3)."},
    FASES[1]: {"gancho": "Próximo passo: subir um degrau na meta.",
               "tom": "Parceria: reconhecer a rotina que está se formando.",
               "frequencia": "Padrão da regra π."},
    FASES[2]: {"gancho": "Reconhecimento e novidade, com uma meta nova.",
               "tom": "Respeito de quem conhece a pessoa: sem explicar o básico, sem insistir.",
               "frequencia": "Um contato por ciclo [H]."},
}


def fase_tempo_de_casa(meses) -> str | None:
    """Fase pelo tempo da assinatura vigente, em meses: até 6, de 6 a 24, acima de 24 (mesma regra do notebook 16)."""
    try:
        m = float(meses)
    except (TypeError, ValueError):
        return None
    if m != m:
        return None
    return FASES[0] if m <= 6 else FASES[1] if m <= 24 else FASES[2]


def _segmento_v3(linha) -> tuple[str | None, str | None]:
    """Nome e gancho do segmento v3 (decisão 78) do cliente. Lê `segmento_nome` e `segmento_gancho` da linha (o app
    leva as duas colunas); se só houver o id em `segmento`, busca a ficha em segmentos.py quando o módulo existe."""
    nome, gancho = _get(linha, "segmento_nome"), _get(linha, "segmento_gancho")
    sid = _get(linha, "segmento")
    if sid is not None and (nome is None or gancho is None):
        try:
            from . import segmentos as _sg
            nome = nome or _sg.NOME.get(str(sid))
            gancho = gancho or (_sg.FICHA.get(str(sid)) or {}).get("gancho")
        except Exception:  # noqa: BLE001 — no app publicado o módulo de segmentos não vai junto
            pass
    return (str(nome) if nome is not None else None), (str(gancho) if gancho is not None else None)


def contexto_modelo(linha) -> dict:
    """Payload do preditivo que vai ao LLM (e é mostrado no app). Só fatores de comportamento e do momento da assinatura
    (tempo de casa, meses como assinante): pagamento, lesão,
    evento pessoal e canal de cobrança ficam de fora. Com a segmentação v3 (decisões 78 e 82), leva também o
    segmento do cliente e o gancho do segmento, como contexto que nunca pode ser citado.
    A chave `segmento` continua sendo a fila (P1, P2, R), como nas mensagens pré-geradas."""
    seg_nome, seg_gancho = _segmento_v3(linha)
    extra = {}
    if seg_nome:
        extra["segmento_v3"] = seg_nome
    if seg_gancho:
        extra["gancho_do_segmento"] = seg_gancho
    # a fase só entra junto com o segmento (linhas da carteira v3): as mensagens pré-geradas não mudam
    fase = (_get(linha, "fase") or fase_tempo_de_casa(_get(linha, "tempo_casa_meses"))) if extra else None
    if fase in BRIEFING_FASE:
        extra["fase_tempo_de_casa"] = fase
        extra["orientacao_da_fase"] = BRIEFING_FASE[fase]["gancho"] + " " + BRIEFING_FASE[fase]["tom"]
    fatores = []
    for i in (1, 2, 3):
        var = _get(linha, f"fator{i}_var") or _get(linha, f"fator{i}")
        if var in FATORES_COMPORTAMENTO_E_MOMENTO:
            fatores.append({"fator": FATORES_COMPORTAMENTO_E_MOMENTO[var], "direcao": _get(linha, f"direcao{i}")})
    return {"segmento": _get(linha, "fila") or _get(linha, "publico"), "persona": _get(linha, "persona"),
            **extra, "faixa_risco": _get(linha, "faixa_risco"), "fatores_comportamento_e_momento": fatores[:3],
            "uso": ("contexto para escolher o foco e o tom: NUNCA citar no texto (nem risco, nem faixa, nem fatores, "
                    "nem o nome do segmento, nem o nome da fase de tempo de casa)" if extra else
                    "contexto para escolher o foco e o tom: NUNCA citar no texto (nem risco, nem faixa, nem fatores)")}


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
                     r"\bshap\b", r"\btercil", r"\bfaixa (de )?(risco|alta|media|baixa)", r"\bfatores? de",
                     r"\bperdendo o ritmo\b", r"\bem pausa\b", r"\bpersona\b", r"\bsegmento\b",
                     # nomes dos segmentos v3 (decisão 82). "Rotina firme", "força" e "estúdio" são fala comum
                     # ("sua rotina firme", "treino de força") e só são barrados quando usados como rótulo.
                     r"\bcorredor(es|a|as)? de prova\b", r"\bcorredor(es|a|as)? de longa distancia\b",
                     r"\bcorredor(es|a|as)? de (5|10) ?km\b", r"\btreina em companhia\b", r"\bmodalidade principal\b",
                     r"\b(perfil|grupo|tipo|categoria|classificad[oa]s? como|publico) (de |do |da |e )?"
                     r"(ciclistas?|caminhantes?|forca|estudio|corredor(es|a|as)?|rotina firme)\b",
                     # fase de tempo de casa como rótulo (citar "14 meses de Vitaliza" continua permitido)
                     r"\bfase (de |do |da )?(tempo de casa|chegando|firmando|veteran[oa]s?)\b",
                     r"\b(perfil|grupo|tipo|categoria|classificad[oa]s? como|publico) (de |do |da |e )?"
                     r"(chegando|firmando|veteran[oa]s?)\b"],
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
    """Tamanho em unidades UTF-16 (como push e WhatsApp contam): um emoji vale 2 ou mais."""
    return len((s or "").replace("{nome}", "x" * LEN_NOME).encode("utf-16-le")) // 2


def _roteiro_partes(msg: dict) -> list[str]:
    r = msg.get("roteiro") or {}
    return [r.get("abertura") or "", *(list(r.get("pontos") or [])), r.get("fechamento") or ""]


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

    roteiro = lim.get("roteiro", False)
    # tamanho por canal (no roteiro de CS: abertura + 3 pontos + fechamento)
    n = sum(_len_com_nome(x) for x in _roteiro_partes(msg)) if roteiro else _len_com_nome(texto)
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
    # roteiro de CS: abertura, exatamente 3 pontos e fechamento, todos preenchidos
    if roteiro:
        r = msg.get("roteiro") or {}
        pts = list(r.get("pontos") or [])
        g["roteiro_estrutura"] = bool((r.get("abertura") or "").strip() and (r.get("fechamento") or "").strip()
                                      and len(pts) == 3 and all((x or "").strip() for x in pts))
        if not g["roteiro_estrutura"]:
            motivos.append("o roteiro precisa de abertura, exatamente 3 pontos e fechamento")
    # emojis: quantidade por canal (0 no assunto) e só da lista de permitidos
    em_corpo, em_assunto = emojis(texto + " " + cta), emojis(assunto)
    g["emoji_quantidade"] = len(em_corpo) <= lim["max_emoji"] and not em_assunto
    if not g["emoji_quantidade"]:
        motivos.append(f"{len(em_corpo)} emojis no corpo (máximo {lim['max_emoji']} no canal {canal})"
                       + (" e emoji no assunto (não pode)" if em_assunto else ""))
    fora = [e for e in em_corpo + em_assunto if e not in EMOJI_PERMITIDOS]
    g["emoji_permitidos"] = not fora
    if fora:
        proib = [e for e in fora if e in EMOJI_PROIBIDOS]
        motivos.append(("emoji proibido (saúde, corpo, culpa ou urgência): " if proib else "emoji fora da lista: ")
                       + " ".join(fora[:3]))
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
    # CTA curto e presente (o roteiro de CS não tem botão)
    if not roteiro:
        g["cta"] = 0 < len(cta.strip()) <= MAX_CTA
        if not g["cta"]:
            motivos.append(f"cta vazio ou com mais de {MAX_CTA} caracteres")
    return g, motivos


# ---------------------------------------------------------------------------------------------------------------
# Templates seguros (fallback e base de comparação)
# ---------------------------------------------------------------------------------------------------------------
TEMPLATES = {
    ("desafio", "push"): {"texto": "{nome}, o desafio do mês já começou 🎯 Bora somar treinos e garantir o selo?",
                          "cta": "Ver desafio"},
    ("desafio", "whatsapp"): {"texto": "Oi, {nome}! O desafio do mês da Vitaliza já está no app: uma meta de treinos "
                                       "no seu ritmo e um selo de conquista quando completar 🏆 Bora pelo primeiro treino "
                                       "desta semana?", "cta": "Entrar no desafio"},
    ("desafio", "email"): {"assunto": "{nome}, o desafio do mês começou",
                           "texto": "Oi, {nome}!\n\nO desafio do mês já está no app: uma meta de treinos no seu ritmo, "
                                    "com selo de conquista ao completar. Cada treino conta, seja corrida, caminhada "
                                    "ou pedal.\n\nBora pelo primeiro?", "cta": "Entrar no desafio"},
    ("cupom", "push"): {"texto": "{nome}, separamos um cupom para você seguir treinando com a gente ✨ Bora ver?",
                        "cta": "Ver cupom"},
    ("cupom", "whatsapp"): {"texto": "Oi, {nome}! Separamos um cupom para você seguir treinando com a Vitaliza. "
                                     "Ele já está na sua conta, é só ativar no app. Bora pelo próximo treino?",
                            "cta": "Ativar cupom"},
    ("cupom", "email"): {"assunto": "{nome}, um cupom para seguir treinando",
                         "texto": "Oi, {nome}!\n\nSeparamos um cupom para você seguir treinando com a Vitaliza. "
                                  "Ele já está na sua conta, é só ativar no app.\n\nBora pelo próximo treino?",
                         "cta": "Ativar cupom"},
    ("conteudo", "push"): {"texto": "{nome}, tem treino guiado novo no app, curtinho e no seu ritmo 💪 Bora dar play?",
                           "cta": "Ver treinos"},
    ("conteudo", "whatsapp"): {"texto": "Oi, {nome}! Chegou uma trilha de treinos guiados em vídeo na Vitaliza: "
                                        "curtos, para fazer onde você estiver. Bora dar play no primeiro?",
                               "cta": "Ver a trilha"},
    ("conteudo", "email"): {"assunto": "{nome}, treinos guiados novos no app",
                            "texto": "Oi, {nome}!\n\nChegou uma trilha de treinos guiados em vídeo: curtos, para fazer "
                                     "em casa, no parque ou onde você estiver.\n\nBora dar play no primeiro?",
                            "cta": "Ver a trilha"},
}
_OFERTA_CS = {"desafio": "o desafio do mês no app, com uma meta de treinos e selo de conquista",
              "cupom": "um cupom já separado na sua conta para seguir treinando com a gente",
              "conteudo": "uma trilha de treinos guiados em vídeo, curtos, para fazer onde estiver"}
TEMPLATES_CS = {o: {"abertura": "Oi, {nome}, tudo bem? Aqui é da Vitaliza. Liguei rapidinho para contar uma novidade "
                                "para o seu treino.",
                    "pontos": ["Cada rota que você registrou com a gente conta.",
                               f"Separamos para você {d}.",
                               "Para usar, é só abrir o app; se quiser, eu te mostro agora."],
                    "fechamento": "Posso te ajudar com mais alguma coisa? Bora pelo próximo treino!"}
                for o, d in _OFERTA_CS.items()}


def compor_roteiro(r: dict) -> str:
    return "\n".join([r["abertura"], *[f"• {x}" for x in r["pontos"]], r["fechamento"]])


# Gancho do segmento obrigatório (S10, decisão 112): o texto da IA precisa usar o gancho do briefing do segmento e não
# pode usar o que contradiz o segmento (ex.: Estúdio treina em casa, então nada de "rota" ou quilômetros).
# Termos normalizados (sem acento, minúsculos); basta um de "usar"; nenhum de "evitar".
GANCHO_LEXICO = {
    "corrida_prova": {"usar": ["prova", "proxima meta", "proximo ciclo", "recupera"], "evitar": []},
    "corrida_longa": {"usar": ["volume", "longao", "progress", "por semana", "quilometr"], "evitar": []},
    "corrida_10k": {"usar": ["10 km", "10k", "baixar o tempo", "seu tempo", "4 semanas", "quatro semanas", "pace"], "evitar": []},
    "corrida_5k": {"usar": ["constancia", "tres corridas", "3 corridas", "por semana", "regularidade", "sequencia"], "evitar": []},
    "pedal": {"usar": ["km", "quilometr", "rota", "pedal", "pedalada", "bike"], "evitar": ["aula"]},
    "caminhada": {"usar": ["passo", "dias seguidos", "sequencia", "caminhad"], "evitar": []},
    "forca": {"usar": ["forca", "6 semanas", "seis semanas", "novo ciclo", "treino novo", "treinos novos"], "evitar": []},
    "estudio": {"usar": ["serie nova", "frequencia", "por semana", "em casa"], "evitar": ["rota", "percurso", "pedal", "quilometr", " km"]},
    "companhia": {"usar": ["dupla", "grupo", "junto", "amig", "turma", "parceir"], "evitar": []},
    "perdendo": {"usar": ["dois treinos", "2 treinos", "nesta semana", "esta semana", "meta pequena", "retom", "de volta"], "evitar": []},
    "pausa": {"usar": ["treino curto", "leve", "seu ritmo", "no seu tempo", "nesta semana", "esta semana", "com calma"],
              "evitar": []},
}


def checar_gancho_segmento(msg: dict, segmento) -> tuple[bool | None, str | None]:
    """Guardrail determinístico do gancho do segmento. Devolve (ok, motivo); (None, None) se o segmento é desconhecido.
    Olha assunto, texto, CTA e roteiro (no CS)."""
    lex = GANCHO_LEXICO.get(str(segmento)) if segmento is not None else None
    if lex is None:
        return None, None
    tn = " " + _norm(" ".join([msg.get("assunto") or "", msg.get("texto") or "", msg.get("cta") or ""]
                              + _roteiro_partes(msg))) + " "
    usa = any(w in tn for w in lex["usar"])
    evita = [w.strip() for w in lex["evitar"] if w in tn]
    if usa and not evita:
        return True, None
    from vitaliza import segmentos as _sg
    gancho = (_sg.FICHA.get(str(segmento)) or {}).get("gancho", "")
    partes = []
    if not usa:
        partes.append(f"use o gancho do segmento ({gancho})")
    if evita:
        partes.append("não use termos que não combinam com o segmento: " + ", ".join(evita))
    return False, "; ".join(partes)


def template(oferta: str, canal: str) -> dict:
    if canal == "ligacao_cs":
        r = TEMPLATES_CS[oferta]
        return {"canal": canal, "assunto": "", "texto": compor_roteiro(r), "oferta": oferta, "cta": "",
                "roteiro": {"abertura": r["abertura"], "pontos": list(r["pontos"]), "fechamento": r["fechamento"]}}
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
    "push": ("Push: `texto` com no máximo 95 caracteres (limite duro 120, contando {nome} e emojis), 1 fato do treino "
             "e 1 emoji (no máximo 2); `assunto` vazio."),
    "whatsapp": ("WhatsApp: `texto` de 300 a 600 caracteres, 3 a 5 frases curtas, 2 ou 3 fatos do treino, 1 ou 2 "
                 "emojis; `assunto` vazio."),
    "email": ("E-mail: `assunto` com no máximo 50 caracteres e SEM emoji; `texto` de 350 a 800 caracteres em 2 ou 3 "
              "parágrafos curtos, 2 ou 3 fatos do treino, até 2 emojis no corpo."),
    "ligacao_cs": ("Roteiro de ligação para o atendente da Vitaliza (fala em primeira pessoa, natural, como numa "
                   "conversa): `abertura` (cumprimenta {nome} e diz o motivo positivo da ligação), `ponto1`, `ponto2`, "
                   "`ponto3` (um fato do treino, a oferta, como ativar no app) e `fechamento` (convite e despedida). "
                   "Total de 350 a 550 caracteres somando as cinco partes. SEM emoji."),
}
EMOJI_REGRA = ("Emojis só desta lista: " + " ".join(sorted(EMOJI_PERMITIDOS)) + ". Nunca use emoji de saúde, remédio, "
               "corpo, peso, alerta, relógio, sirene ou rosto triste.")
CONTEXTO_PUBLICO = {"R": ("Assinante do plano anual. A oferta é um convite para seguir no plano anual no próximo ciclo. "
                          "Não mencione renovação, desligamento, cancelamento nem o motivo do contato além da oferta.")}


def _schema(canal: str, oferta: str) -> dict:
    if canal == "ligacao_cs":
        campos = ["canal", "abertura", "ponto1", "ponto2", "ponto3", "fechamento", "oferta"]
        props = {c: {"type": "string"} for c in campos}
        props["canal"] = {"type": "string", "enum": [canal]}
        props["oferta"] = {"type": "string", "enum": [oferta]}
        return {"type": "object", "additionalProperties": False, "required": campos, "properties": props}
    return {"type": "object", "additionalProperties": False,
            "required": ["canal", "assunto", "texto", "oferta", "cta"],
            "properties": {"canal": {"type": "string", "enum": [canal]},
                           "assunto": {"type": "string"},
                           "texto": {"type": "string"},
                           "oferta": {"type": "string", "enum": [oferta]},
                           "cta": {"type": "string"}}}


def montar_prompt(persona: str, tom: str, oferta: str, canal: str, plano: str, fts: dict,
                  correcao: list[str] | None = None, publico: str | None = None,
                  ctx_modelo: dict | None = None) -> list[dict]:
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
               "- Seja caloroso e específico: use os números reais da lista de fatos do treino (quantos o canal pedir), "
               "sem inventar números. Não cite zeros nem queda. Nunca passe do tamanho do canal.\n"
               "- `contexto_do_modelo` (segmento, gancho do segmento, fase de tempo de casa, faixa de risco e fatores) "
               "serve só para escolher foco e tom: o gancho e a orientação da fase ajustam o ângulo do desafio, sem mudar "
               "a oferta. NUNCA cite risco, faixa, fator, modelo, o nome do segmento, o nome da fase ou dado de "
               "comportamento negativo no texto.\n"
               f"- {REGRAS_CANAL[canal]}\n"
               + ("" if canal == "ligacao_cs" else
                  f"- {EMOJI_REGRA}\n- `cta`: 2 a 4 palavras para o botão, com verbo de movimento, sem emoji "
                  "(até 40 caracteres).\n")
               + "- Responda só com o JSON pedido.")
    usuario = {"persona": persona, "quem_e": b["quem"], "tom_da_persona": b["tom"], "valorizar": b["valorizar"],
               "evitar": b["evitar"], "variante_de_tom": f"{tom}: {desc_tom}", "plano": plano, "canal": canal,
               "oferta": oferta, "descricao_da_oferta": of, "fatos_do_treino": fts}
    if publico in CONTEXTO_PUBLICO:
        usuario["contexto_do_contato"] = CONTEXTO_PUBLICO[publico]
    if ctx_modelo:
        usuario["contexto_do_modelo"] = ctx_modelo
    msgs = [{"role": "system", "content": sistema},
            {"role": "user", "content": json.dumps(usuario, ensure_ascii=False, indent=1)}]
    if correcao:
        msgs.append({"role": "user", "content": "A versão anterior foi reprovada pelos guardrails: "
                     + "; ".join(correcao) + ". Escreva outra versão que corrija isso."})
    return msgs


def gerar_texto(apelido: str, persona: str, tom: str, oferta: str, canal: str, plano: str, fts: dict,
                tarefa: str, correcao: list[str] | None = None, teto_usd: float | None = None,
                publico: str | None = None, ctx_modelo: dict | None = None) -> dict:
    """Uma chamada ao LLM. JSON inválido ou erro de API voltam como {'msg': None, 'erro': ...}."""
    try:
        r = llm.chamar(apelido, montar_prompt(persona, tom, oferta, canal, plano, fts, correcao, publico, ctx_modelo),
                       tarefa,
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
    if canal == "ligacao_cs":
        ok = isinstance(js, dict) and all(k in js for k in ("abertura", "ponto1", "ponto2", "ponto3", "fechamento"))
        if ok:
            rt = {"abertura": js["abertura"], "pontos": [js["ponto1"], js["ponto2"], js["ponto3"]],
                  "fechamento": js["fechamento"]}
            js = {"canal": js.get("canal", canal), "assunto": "", "texto": compor_roteiro(rt),
                  "oferta": js.get("oferta", oferta), "cta": "", "roteiro": rt}
    else:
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
    publico = _get(linha, "publico")
    ctx = contexto_modelo(linha)
    custo = 0.0
    tom = (escolher_tom(persona, oferta, canal, plano, fts, tarefa, teto_usd) if usar_jev
           else {"tom": next(iter(variantes_compativeis(persona, oferta))), "prob_tom": None, "conf_tom": None,
                 "custo_usd": 0.0, "erro": None})
    custo += tom["custo_usd"]
    tentativas, correcao, final, guard, jev = [], None, None, None, None
    for i in range(2):  # 1ª tentativa + 1 nova tentativa com o motivo da reprovação
        g = gerar_texto(modelo, persona, tom["tom"], oferta, canal, plano, fts, tarefa, correcao, teto_usd, publico,
                        ctx)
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
    extra = {c: _get(linha, c) for c in ("fila", "acao", "experimento", "braco", "plano_contato", "ganho_esperado_brl",
                                         "p_churn") if _get(linha, c) is not None}
    return {"user_id": _get(linha, "user_id"), "persona": persona, "plano": plano, "oferta": oferta, "canal": canal,
            **extra, "assunto": final.get("assunto") or "", "texto": final["texto"], "cta": final.get("cta", ""),
            "roteiro": final.get("roteiro"), "emojis": emojis(final["texto"]), "contexto_modelo": ctx,
            "tom": tom["tom"], "prob_tom": tom["prob_tom"], "guardrails": guard, "revisar_humano": revisar,
            "aprovado_1a": len(tentativas) > 0 and "guardrails" in tentativas[0]
            and all(v is not False for v in tentativas[0]["guardrails"].values()),
            "n_tentativas": len(tentativas), "origem": origem, "tentativas": tentativas,
            "jev_p_culpa": jev["p_culpa"] if jev else None, "jev_p_voz": jev["p_voz"] if jev else None,
            "jev_confianca": jev["confianca"] if jev else None, "fatos": fts,
            "modelo": llm.MODELOS.get(modelo, modelo), "custo_usd": round(custo, 7),
            "latencia_s": round(time.perf_counter() - t0, 3)}


def canal_alternativo(linha) -> str | None:
    """Canal da versão alternativa: coluna `canal_alternativo` da carteira, se houver; senão e-mail ↔ WhatsApp."""
    try:
        principal = normalizar_canal(_get(linha, "canal"))
    except ValueError:
        return None
    tem_coluna = "canal_alternativo" in (linha.index if hasattr(linha, "index") and not isinstance(linha, dict)
                                         else linha)
    if tem_coluna:
        alt = _get(linha, "canal_alternativo")
        if alt is None:
            return None
        try:
            alt = normalizar_canal(alt)
        except ValueError:  # "nenhum"
            return None
        return alt if alt != principal else None
    return ALTERNATIVO.get(principal)


def gerar_versoes(linha, modelo: str = MODELO_PADRAO, tarefa: str = "genai_teste", usar_jev: bool = True,
                  teto_usd: float | None = 2.0) -> dict:
    """Mensagem no canal da π e no canal alternativo, cada uma com o seu tom e os seus guardrails."""
    p = gerar_mensagem(linha, modelo=modelo, tarefa=tarefa, usar_jev=usar_jev, teto_usd=teto_usd)
    p["versao"] = "principal"
    alt = canal_alternativo(linha)
    a = None
    if alt:
        a = gerar_mensagem(linha, canal=alt, modelo=modelo, tarefa=tarefa, usar_jev=usar_jev, teto_usd=teto_usd)
        a["versao"] = "alternativa"
    return {"principal": p, "alternativa": a}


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
               "cta": v.get("cta"), "versao": v.get("versao") or v.get("rodada"), "fila": v.get("fila"),
               "experimento": v.get("experimento"), "origem": v.get("origem"), "revisar_humano": v.get("revisar_humano"),
               "modelo": v.get("modelo"), "custo_usd": v.get("custo_usd"), "latencia_s": v.get("latencia_s"),
               "resultado": json.dumps(v, ensure_ascii=False, default=str)} for k, v in cache.items()]
    pd.DataFrame(linhas).to_parquet(caminho, index=False)


def _meta_pedido(p: dict) -> dict:
    linha = p["linha"]
    pl = p.get("plano") or plano_de(linha)
    return {"user_id": _get(linha, "user_id"), "persona": p.get("persona") or _get(linha, "persona"), "plano": pl,
            "oferta": normalizar_oferta(p.get("oferta") or _get(linha, "oferta"), pl),
            "canal": normalizar_canal(p.get("canal") or _get(linha, "canal")),
            "modelo": llm.MODELOS.get(p.get("modelo", MODELO_PADRAO), p.get("modelo", MODELO_PADRAO)),
            "rodada": p.get("rodada", "")}


def gerar_lote(pedidos: list[dict], caminho: Path, tarefa: str, workers: int = 8,
               teto_usd: float | None = 2.0) -> list[dict]:
    """`pedidos`: dicts {linha, oferta, canal, persona?, plano?, modelo?, rodada?}. Usa e atualiza o cache."""
    cache = ler_cache(caminho)
    chaves = [chave_cache(_meta_pedido(p)) for p in pedidos]
    falta = [(k, p) for k, p in zip(chaves, pedidos) if k not in cache]

    # Teto pela soma corrente do lote (ler o log inteiro a cada chamada fica lento em lotes de milhares)
    base = llm.gasto_total(tarefa)
    if teto_usd is not None and base >= teto_usd:
        raise RuntimeError(f"teto de US$ {teto_usd} já atingido na tarefa {tarefa}")
    gasto = [base]
    trava = threading.Lock()

    def um(kp):
        k, p = kp
        if teto_usd is not None and gasto[0] >= teto_usd:
            return k, None
        r = gerar_mensagem(p["linha"], oferta=p.get("oferta"), canal=p.get("canal"), persona=p.get("persona"),
                           plano=p.get("plano"), modelo=p.get("modelo", MODELO_PADRAO), tarefa=tarefa, teto_usd=None)
        r["rodada"] = p.get("rodada", "")
        if p.get("versao"):
            r["versao"] = p["versao"]
        with trava:
            gasto[0] += r["custo_usd"] or 0.0
        return k, r

    if falta:
        with ThreadPoolExecutor(workers) as ex:
            for i, (k, r) in enumerate(ex.map(um, falta), 1):
                if r is not None:
                    cache[k] = r
                if i % 250 == 0:  # grava aos poucos: uma queda no meio não perde o que já foi pago
                    gravar_cache(caminho, cache)
        gravar_cache(caminho, cache)
        if teto_usd is not None and gasto[0] >= teto_usd:
            raise RuntimeError(f"teto de US$ {teto_usd} atingido na tarefa {tarefa}; lote parcial gravado no cache")
    return [cache[k] for k in chaves]


def contataveis(carteira: pd.DataFrame) -> pd.DataFrame:
    """Clientes que a π mandou contatar com uma oferta e um canal (fora 'deixar quieto' e sem oferta)."""
    c = carteira.copy()
    ok = c["oferta"].notna() & c["canal"].notna()
    ok &= ~c["oferta"].astype(str).str.lower().isin(["", "nenhuma", "none", "nan", "deixar_quieto", "deixar quieto"])
    ok &= ~c["canal"].astype(str).str.lower().isin(["", "nenhum", "none", "nan"])
    if "acao" in c:
        ok &= ~c["acao"].astype(str).str.lower().str.contains("quieto|nao contatar|não contatar|holdout|controle",
                                                              regex=True)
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


COLS_FATOS = ["treinos_3m", "dias_ativos_mes", "minutos_mes", "treinos_companhia_3m", "conexoes", "tempo_casa_meses",
              "pct_ar_livre", "hm_pct_parque"]
COLS_SHAP = [f"{p}{i}" for i in (1, 2, 3) for p in ("fator", "direcao")] + [f"fator{i}_var" for i in (1, 2, 3)]


def com_fatos(carteira: pd.DataFrame, features: pd.DataFrame | None = None,
              score: pd.DataFrame | None = None) -> pd.DataFrame:
    """Junta à carteira o que a mensagem usa: colunas de treino (`features_30_09`), SHAP (`score_30_09`) e a faixa de
    risco (tercis de p_churn dentro do público)."""
    c = carteira.copy()
    falta = [x for x in COLS_FATOS if x not in c]
    if falta:
        f = features if features is not None else pd.read_parquet(CACHE_DIR / "features_30_09.parquet")
        c = c.merge(f[["user_id", *[x for x in falta if x in f]]], on="user_id", how="left")
    falta = [x for x in COLS_SHAP if x not in c]
    if falta:
        sc = score if score is not None else pd.read_parquet(CACHE_DIR / "score_30_09.parquet")
        c = c.merge(sc[["user_id", *[x for x in falta if x in sc]]], on="user_id", how="left")
    if "faixa_risco" not in c and "p_churn" in c:
        c["faixa_risco"] = faixas_risco(c, "p_churn", "publico")
    return c


def selecionar_v2(carteira: pd.DataFrame, por_fila: int = 1000, n_cs: int = 300) -> pd.DataFrame:
    """Quem recebe GenAI na pré-geração v2. Seleção NEUTRA entre braços (revisor 4, item 7): em cada fila, a cota é
    dividida entre os braços do experimento na proporção do tamanho de cada um (mesma fração por braço) e, dentro do
    braço, a ordem é por p_churn decrescente (p não depende do braço; em R, sem p, ordem estável por user_id).
    Os `n_cs` roteiros de ligação do CS entram à parte. Os demais contatos recebem template seguro."""
    c = contataveis(carteira).copy()
    c["_canal"] = c["canal"].map(normalizar_canal)
    c["_braco"] = c.get("experimento", pd.Series("", index=c.index)).fillna("").astype(str)
    c["_p"] = c["p_churn"].fillna(-1) if "p_churn" in c else -1
    cs = c[c["_canal"] == "ligacao_cs"].sort_values(["_p", "user_id"], ascending=[False, True]).head(n_cs)
    resto = c[c["_canal"] != "ligacao_cs"]
    partes = [cs.assign(_grupo="CS")]
    for fila, g in resto.groupby("fila", sort=True):
        frac = min(1.0, por_fila / len(g))
        cotas = (g["_braco"].value_counts() * frac).round().astype(int)
        dif = min(por_fila, len(g)) - cotas.sum()  # ajuste de arredondamento no maior braço
        cotas[cotas.idxmax()] += dif
        for braco, gb in g.groupby("_braco"):
            partes.append(gb.sort_values(["_p", "user_id"], ascending=[False, True]).head(int(cotas[braco]))
                          .assign(_grupo=fila))
    return pd.concat(partes).drop(columns=["_canal", "_braco", "_p"])


def plano_pregeracao_v2(sel: pd.DataFrame, alt_por_fila: int | None = None) -> list[dict]:
    """Pedidos: versão principal para todos e alternativa para todos (ou só para os `alt_por_fila` primeiros de cada
    grupo; os roteiros de CS são um grupo próprio)."""
    pedidos = []
    for _, g in sel.groupby("_grupo", sort=True):
        for i, (_, r) in enumerate(g.iterrows()):
            r = r.drop("_grupo")
            pedidos.append({"linha": r, "rodada": "principal", "versao": "principal"})
            alt = canal_alternativo(r)
            if alt and (alt_por_fila is None or i < alt_por_fila):
                pedidos.append({"linha": r, "canal": alt, "rodada": "alternativa", "versao": "alternativa"})
    return pedidos


def pregerar_v2(carteira: pd.DataFrame, custo_medio_usd: float, por_fila: int = 1000, n_cs: int = 300,
                caminho: Path = CACHE_CARTEIRA_V2, modelo: str = MODELO_PADRAO, tarefa: str = "genai_pregeracao_v2",
                teto_usd: float = 2.0, workers: int = 16, rodar: bool = True,
                margem: float = 0.10) -> tuple[pd.DataFrame | None, dict]:
    """Estima antes: gasto já feito na tarefa + mensagens que faltam × custo médio, com margem de 10%. Plano A:
    principal + alternativa para todos. Se passar de `teto_usd`, plano B: principal para todos e alternativa só para
    os 300 primeiros de cada fila. Se ainda passar, não roda."""
    sel = selecionar_v2(com_fatos(carteira), por_fila, n_cs)
    planos = {"A": plano_pregeracao_v2(sel), "B": plano_pregeracao_v2(sel, 300)}
    ja = set(ler_cache(caminho))
    gasto_ja = llm.gasto_total(tarefa)
    info = {}
    for nome, ped in planos.items():
        falta = sum(1 for p in ped if chave_cache(_meta_pedido(p | {"modelo": modelo})) not in ja)
        est = gasto_ja + estimar_custo(falta, custo_medio_usd)
        info[nome] = {"n": len(ped), "faltam": falta, "estimativa_total_usd": est,
                      "estimativa_com_margem_usd": est * (1 + margem)}
    escolhido = next((n for n in ("A", "B") if info[n]["estimativa_com_margem_usd"] <= teto_usd), None)
    info.update({"plano": escolhido, "custo_medio_usd": custo_medio_usd, "gasto_ja_usd": gasto_ja, "margem": margem,
                 "n_clientes": len(sel), "por_grupo": sel["_grupo"].value_counts().to_dict()})
    if escolhido is None or not rodar:
        return None, info
    for p in planos[escolhido]:
        p["modelo"] = modelo
    res = gerar_lote(planos[escolhido], caminho, tarefa, workers=workers, teto_usd=teto_usd)
    df = pd.DataFrame([{k: v for k, v in r.items() if k not in ("tentativas",)} for r in res])
    return df, info
