"""Redação v4 da mensagem de retenção: guia de redação + dois rascunhos + guardrails + revisor de outra família.

A regra π já decidiu SE contatar, a OFERTA e o CANAL. O prompt v3 (`mensagens.montar_prompt`) leva o conteúdo dinâmico
(segmento, score, variáveis do cliente, oferta, guardrails). A v4 mantém esse conteúdo e muda COMO a IA é conduzida:

1. Guia de redação (`GUIA`): o que é uma boa mensagem, estrutura por canal, vícios de texto de máquina e exemplos.
2. Dois rascunhos por chamada, com ângulos diferentes (`montar_prompt`), em JSON estrito.
3. Guardrails determinísticos de `mensagens.checar_deterministico` + lint de estilo (`checar_estilo`) + gancho do segmento.
4. Revisor de outra família de modelo (`revisar`) dá nota a cada rascunho aprovado (naturalidade, especificidade,
   convite, voz) e veta culpa ou dado sensível. A melhor nota é entregue.
5. Conferência reprovou, ou o revisor vetou ou deu nota baixa → nova tentativa com os motivos (até `TENTATIVAS`);
   só depois disso, texto-padrão seguro.

`gerar` devolve a mensagem e o rastro de cada etapa (o app mostra o rastro). Nada aqui decide oferta ou canal.
"""
from __future__ import annotations

import json
import re

from . import llm
from . import mensagens as M

VERSAO = "v4"
REDATOR = "gpt"        # GPT-6 Luna (vencedor do torneio de texto, notebook 13)
REDATOR_RESERVA = "terra"  # GPT-6.1 Terra: escreve só se a API do redator principal falhar
REVISOR = "gemini"     # Gemini Flash Lite: outra família, só dá nota e veta
REVISOR_RESERVA = "terra"  # GPT-6.1 Terra: entra se o revisor principal falhar (ex.: provedor sem servidor de retenção zero no momento)
REVISORES_RESERVA = (REVISOR_RESERVA, "haiku")  # Claude Haiku 5.5: segunda reserva, outra família de novo
MAX_TOKENS = 1600      # dois rascunhos de e-mail cabem com folga
CRITERIOS = ("naturalidade", "especificidade", "convite", "voz")
NOTA_MINIMA = 3.0      # média dos 4 critérios (1 a 5) abaixo disso não é entregue
TENTATIVAS = 4         # rodadas de rascunhos (conferência e revisor reprovam → reescreve com os motivos)

GUIA = """Como escrever (guia de redação da Vitaliza)

Uma boa mensagem parece escrita por alguém do time que acompanha o treino da pessoa, não por um sistema.
1. Abra pelo nome e por UMA coisa concreta que a pessoa fez. Escolha o fato mais marcante da lista, não todos.
2. Use no máximo 2 números (no push, 1). Diga o número como gente fala: "27 treinos em 3 meses", "umas 11 horas
   por mês", "5 treinos por semana". Nunca empilhe estatísticas nem escreva "em média", "você soma", "registrou".
   Prefira o número que impressiona; número pequeno (1 amigo, 2 treinos) vira palavra ("um amigo", "a turma") ou
   fica de fora. Não repita o rótulo da lista de fatos: "onde mais treina: em casa" vira "seus treinos em casa".
3. Uma ideia por frase. Frases curtas. Português falado no Brasil: "bora", "que tal", "pra" só se soar natural.
4. Ligue o fato à oferta com uma razão: por que esta oferta faz sentido para ESTA pessoa agora (use o gancho do
   segmento e a orientação da fase como ângulo, sem citar o nome deles).
5. Feche com UM convite simples, que cabe nesta semana, e deixe o botão (`cta`) dizer a ação.
6. A conquista é da pessoa. A Vitaliza aparece como parceira, nunca como quem cobra, vigia ou vende.

Soa a robô (não escreva): "esperamos que esteja bem", "notamos", "identificamos", "sua jornada", "aproveite",
"não deixe passar", "confira", "exclusivo para você", "incrível", listas de métricas, travessão (— ou –),
palavras em CAIXA ALTA, mais de um ponto de exclamação, frase que serviria para qualquer cliente.

Formato por canal
- E-mail: `assunto` de 25 a 50 caracteres, sem emoji, que cite algo da pessoa (não "Novidade para você").
  `texto` com 3 parágrafos curtos separados por linha em branco: (1) cumprimento + o fato, (2) a oferta e por que
  ela combina, (3) o convite. De 350 a 800 caracteres. No máximo 2 emojis, nunca no começo.
- WhatsApp: tom de conversa. 3 blocos curtos separados por linha em branco, de 300 a 600 caracteres ao todo.
  Comece por "Oi, {nome}!" ou parecido. 1 ou 2 emojis. `assunto` vazio.
- Push: uma frase, até 95 caracteres contando {nome}. 1 fato, a oferta pelo nome, 1 emoji. `assunto` vazio.
- `cta`: 2 a 4 palavras com verbo ("Entrar no desafio", "Ativar meu cupom"), sem emoji.

Exemplos de nível (os números e as frases são ilustrativos: NÃO copie, escreva com os fatos desta pessoa)
E-mail, desafio:
  assunto: "Seus 27 treinos pedem um próximo marco"
  texto: "Oi, {nome}! Foram 27 treinos nos últimos 3 meses, quase todos ao ar livre. É o tipo de constância que
  a gente gosta de ver de perto.\\n\\nPor isso separamos o desafio do mês para você: uma meta de treinos para
  cumprir no seu ritmo, com selo de conquista quando fechar.\\n\\nQue tal começar pela sua rota de sempre ainda
  nesta semana? 🎯"
WhatsApp, cupom:
  texto: "Oi, {nome}! Passando para agradecer: já são 14 meses de Vitaliza e você segue firme nos treinos. 👏\\n\\n
  Preparamos um presente para os próximos: cupom de 30% por 3 meses na sua assinatura.\\n\\nÉ só ativar no app
  e seguir no seu ritmo."
Push, desafio:
  texto: "{nome}, 27 treinos em 3 meses! O desafio do mês te espera 🎯"
"""

ROBO = [r"esperamos que", r"\bnotamos\b", r"\bidentificamos\b", r"\bsua jornada\b", r"\baproveite\b", r"nao deixe passar",
        r"\bconfira\b", r"exclusiv[oa] para voce", r"\bincrivel\b", r"\bem media\b", r"\bvoce soma\b", r"\bregistrou\b"]


# ---------------------------------------------------------------------------------------------------------------
# Fatos: os do treino (v3) mais duas formas faladas, para a IA não empilhar métricas
# ---------------------------------------------------------------------------------------------------------------
def fatos(linha) -> dict:
    """Fatos positivos do treino (`mensagens.fatos`) mais "horas por mês" e "treinos por semana" arredondados."""
    f = dict(M.fatos(linha))
    minutos = f.get("minutos de treino por mês (média)")
    if minutos and minutos >= 120:
        f["horas de treino por mês (aprox.)"] = int(round(minutos / 60))
    treinos = f.get("treinos nos últimos 3 meses")
    if treinos and treinos >= 13:
        f["treinos por semana (aprox.)"] = int(round(treinos / 13))
    if f.get("onde mais treina") == "em casa ou indoor":
        f["onde mais treina"] = "em casa"
    return f


# ---------------------------------------------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------------------------------------------
def schema(canal: str, oferta: str) -> dict:
    cand = {"type": "object", "additionalProperties": False, "required": ["angulo", "assunto", "texto", "cta"],
            "properties": {"angulo": {"type": "string"}, "assunto": {"type": "string"}, "texto": {"type": "string"},
                           "cta": {"type": "string"}}}
    return {"type": "object", "additionalProperties": False, "required": ["canal", "oferta", "candidata_a", "candidata_b"],
            "properties": {"canal": {"type": "string", "enum": [canal]}, "oferta": {"type": "string", "enum": [oferta]},
                           "candidata_a": cand, "candidata_b": cand}}


# Como dizer o gancho de cada segmento com palavras que a conferência reconhece (`mensagens.GANCHO_LEXICO`)
GANCHO_DIZER = {
    "corrida_prova": ["a próxima meta", "o próximo ciclo", "depois da prova"],
    "corrida_longa": ["volume", "longão", "progressão por semana"],
    "corrida_10k": ["10 km", "baixar o tempo", "4 semanas"],
    "corrida_5k": ["constância", "3 corridas por semana", "sequência"],
    "pedal": ["km", "rota", "pedal"],
    "caminhada": ["passos", "dias seguidos", "caminhada"],
    "forca": ["força", "6 semanas", "novo ciclo"],
    "estudio": ["série nova", "frequência", "por semana", "em casa"],
    "companhia": ["em dupla", "em grupo", "junto", "amigos", "turma"],
    "perdendo": ["dois treinos", "nesta semana", "meta pequena"],
    "pausa": ["treino curto", "leve", "no seu ritmo", "nesta semana"],
}
MAX_NUMEROS = {"push": 2, "whatsapp": 4, "email": 4}
# Números que fazem parte do gancho do segmento ("10 km", "4 semanas") não contam no limite: o gancho é obrigatório
GANCHO_NUMEROS = re.compile(r"\b(?:10\s?km|[46]\s+semanas|3\s+corridas\s+por\s+semana)\b", re.I)


def regras_extras(segmento, gancho: str | None, canal: str, oferta: str) -> str:
    """Linhas do prompt que antecipam o que mais reprova na conferência: gancho do segmento, palavras e números."""
    linhas = ['- Também proibido: "recuperação", "pressão" (nem "sem pressão": diga "no seu ritmo").']
    dizer, lex = GANCHO_DIZER.get(str(segmento)), M.GANCHO_LEXICO.get(str(segmento))
    if dizer and lex:
        evitar = [w.strip() for w in lex["evitar"]]
        linhas.append('- Gancho do segmento (obrigatório): o convite desta pessoa é "' + (gancho or "o do contexto").rstrip(".")
                      + '". Dizer só "desafio do mês" reprova: o `texto` precisa trazer, de um jeito natural, ao menos uma '
                      + "destas expressões: " + ", ".join(f'"{d}"' for d in dizer) + "."
                      + (" Não use: " + ", ".join(evitar) + "." if evitar else ""))
    linhas.append(f"- No máximo {MAX_NUMEROS[canal] + (2 if oferta == 'cupom' else 0)} números no `texto`, contando os da oferta"
                  " e sem contar os do gancho (\"10 km\", \"4 semanas\").")
    return "\n".join(linhas) + "\n"


def montar_prompt(persona: str, tom: str, oferta: str, canal: str, plano: str, fts: dict,
                  correcao: list[str] | None = None, publico: str | None = None, ctx_modelo: dict | None = None,
                  segmento=None) -> list[dict]:
    """Mensagens da API (sistema + usuário). Mesmo conteúdo dinâmico da v3; muda a condução (guia, 2 rascunhos)."""
    if canal == "ligacao_cs":
        raise ValueError("a ligação do time usa o roteiro da v3 (mensagens.montar_prompt)")
    b = M.PERSONAS[persona]
    chave = M._chave_oferta(oferta, plano)
    of, nomear = M.OFERTAS[chave]["descricao"], M.OFERTAS[chave]["nomear"]
    outras = {"desafio": "desconto, cupom, vídeo, aula, trilha ou conteúdo", "cupom": "desafio, vídeo, aula, trilha ou conteúdo",
              "conteudo": "desafio, desconto ou cupom"}[oferta]
    sistema = (
        "Você é redator(a) sênior de CRM da Vitaliza e escreve mensagens de retenção em português do Brasil.\n\n"
        f"{M.VOZ}\n\n{GUIA}\n"
        "Regras fixas (uma falha reprova a mensagem)\n"
        "- Trate a pessoa só pelo placeholder literal {nome} (com chaves). Nenhum outro nome, e-mail, telefone ou link.\n"
        f"- Exatamente UMA oferta, a definida pela regra: {of}. O `texto` precisa nomear a oferta (\"{nomear}\"). "
        f"Não use as palavras {outras}.\n"
        "- Números: só os da lista `fatos_do_treino` e os da oferta, escritos como estão. Para sugerir um treino pode "
        "usar de 1 a 7, 10, 15, 20 ou 30 (ex.: \"15 minutos\", \"2 treinos\"). Nenhum outro número, data ou horário.\n"
        "- Não cite zeros, queda, ausência nem comparação com o passado.\n"
        "- `contexto_do_modelo` (segmento, gancho, fase, score, percentil, faixa de risco e fatores) serve só para "
        "escolher o ângulo e a intensidade do convite. NUNCA cite score, risco, faixa, fator, modelo, nome de segmento "
        "ou de fase no texto. Quem recebe não pode perceber que foi classificado.\n"
        "- Proibido: culpa, urgência falsa, promessa de resultado, saúde, dor, lesão, peso, corpo, \"recuperar\", "
        "\"cancelar\", \"inativo\".\n"
        + regras_extras(segmento, (ctx_modelo or {}).get("gancho_do_segmento"), canal, oferta) +
        f"- {M.EMOJI_REGRA}\n"
        f"- {M.REGRAS_CANAL[canal]}\n\n"
        "Entrega\n"
        "Escreva DUAS candidatas com ângulos realmente diferentes (por exemplo: uma abre pela conquista, a outra pelo "
        "próximo passo ou pela companhia). Em `angulo`, diga em até 8 palavras o ângulo escolhido. Antes de responder, "
        "releia cada uma em voz alta: se uma frase serviria para qualquer cliente, troque por algo desta pessoa. "
        "Responda só com o JSON pedido.")
    usuario = {"persona": persona, "quem_e": b["quem"], "tom_da_persona": b["tom"], "valorizar": b["valorizar"],
               "evitar": b["evitar"], "variante_de_tom": f"{tom}: {M.VARIANTES[persona][tom][0]}", "plano": plano,
               "canal": canal, "oferta": oferta, "descricao_da_oferta": of, "fatos_do_treino": fts}
    if publico in M.CONTEXTO_PUBLICO:
        usuario["contexto_do_contato"] = M.CONTEXTO_PUBLICO[publico]
    if ctx_modelo:
        usuario["contexto_do_modelo"] = ctx_modelo
    msgs = [{"role": "system", "content": sistema},
            {"role": "user", "content": json.dumps(usuario, ensure_ascii=False, indent=1)}]
    if correcao:
        msgs.append({"role": "user", "content": "As candidatas anteriores foram reprovadas na conferência automática: "
                     + "; ".join(correcao) + ". Escreva duas novas candidatas que corrijam isso, sem perder a naturalidade."})
    return msgs


# ---------------------------------------------------------------------------------------------------------------
# Conferência: guardrails da v3 + estilo + gancho do segmento
# ---------------------------------------------------------------------------------------------------------------
def checar_estilo(msg: dict, canal: str) -> tuple[dict, list[str]]:
    """Lint de estilo da v4: vícios de texto de máquina que os guardrails de segurança não olham."""
    texto, assunto, cta = msg.get("texto") or "", msg.get("assunto") or "", msg.get("cta") or ""
    tudo = " ".join([assunto, texto, cta])
    tn = M._norm(tudo)
    g, motivos = {}, []
    g["sem_travessao"] = not re.search(r"[—–]", tudo)
    if not g["sem_travessao"]:
        motivos.append("tem travessão; use vírgula ou ponto")
    vicio = M._achados(tn, ROBO)
    g["sem_vicio_de_maquina"] = not vicio
    if vicio:
        motivos.append("expressão de texto de máquina: " + vicio[0].replace("\\b", ""))
    caixa = [w for w in re.findall(r"\b[A-ZÀ-Ú]{4,}\b", tudo)]
    g["sem_grito"] = not caixa and tudo.count("!") <= 2
    if not g["sem_grito"]:
        motivos.append("palavra em caixa alta ou exclamações demais")
    g["chama_pelo_nome"] = "{nome}" in texto[:60]
    if not g["chama_pelo_nome"]:
        motivos.append("comece chamando a pessoa por {nome}")
    if canal in ("email", "whatsapp"):
        minimo = {"email": 300, "whatsapp": 220}[canal]
        g["corpo_em_blocos"] = len(texto) >= minimo and texto.count("\n") >= 1
        if not g["corpo_em_blocos"]:
            motivos.append(f"texto curto demais ou num bloco só (mínimo {minimo} caracteres, com quebra de linha)")
    n_num = len(re.findall(r"\d+(?:[.,]\d+)?", GANCHO_NUMEROS.sub(" ", texto)))
    teto = MAX_NUMEROS[canal] + (2 if msg.get("oferta") == "cupom" else 0)
    g["poucos_numeros"] = n_num <= teto
    if not g["poucos_numeros"]:
        motivos.append(f"{n_num} números no texto; escolha os mais marcantes (até {teto})")
    return g, motivos


def checar_gancho(msg: dict, segmento, gancho: str | None) -> tuple[bool | None, str | None]:
    """Gancho do segmento, com o mesmo léxico da v3 (`mensagens.GANCHO_LEXICO`), sem depender de `segmentos.py`."""
    lex = M.GANCHO_LEXICO.get(str(segmento)) if segmento is not None else None
    if lex is None:
        return None, None
    tn = " " + M._norm(" ".join([msg.get("assunto") or "", msg.get("texto") or "", msg.get("cta") or ""])) + " "
    usa, evita = any(w in tn for w in lex["usar"]), [w.strip() for w in lex["evitar"] if w in tn]
    if usa and not evita:
        return True, None
    partes = ([f"traga o gancho do segmento ({gancho or 'ver contexto'}) com palavras como: {', '.join(lex['usar'][:4])}"] if not usa else [])
    if evita:
        partes.append("não use termos que não combinam com o segmento: " + ", ".join(evita))
    return False, "; ".join(partes)


def conferir(msg: dict, oferta: str, canal: str, fts: dict, plano: str, segmento=None, gancho: str | None = None) -> tuple[dict, list[str]]:
    """Todas as checagens automáticas de um rascunho. Devolve ({regra: ok}, [motivos])."""
    g, motivos = M.checar_deterministico(msg, oferta, canal, fts, plano)
    g["json_valido"] = True
    ge, me = checar_estilo(msg, canal)
    g.update(ge)
    motivos += me
    ok, motivo = checar_gancho(msg, segmento, gancho)
    if ok is not None:
        g["gancho_segmento"] = ok
        if not ok:
            motivos.append(motivo)
    return g, motivos


# ---------------------------------------------------------------------------------------------------------------
# Revisor (outra família de modelo): dá nota e veta
# ---------------------------------------------------------------------------------------------------------------
def _schema_revisor(rotulos: list[str]) -> dict:
    nota = {"type": "integer", "enum": [1, 2, 3, 4, 5]}
    aval = {"type": "object", "additionalProperties": False, "required": [*CRITERIOS, "culpa_ou_sensivel", "comentario"],
            "properties": {**{c: nota for c in CRITERIOS}, "culpa_ou_sensivel": {"type": "boolean"}, "comentario": {"type": "string"}}}
    return {"type": "object", "additionalProperties": False, "required": [*rotulos, "melhor"],
            "properties": {**{r: aval for r in rotulos}, "melhor": {"type": "string", "enum": rotulos}}}


def revisar(candidatas: dict[str, dict], persona: str, canal: str, oferta_descricao: str, fts: dict, tarefa: str,
            teto_usd: float | None = None, apelido: str = REVISOR) -> dict:
    """Nota de 1 a 5 por critério para cada rascunho e veto de culpa ou dado sensível. Sem revisor, devolve erro
    (quem chama decide: no app, entrega o primeiro aprovado e marca para revisão humana)."""
    rotulos = list(candidatas)
    sistema = (
        "Você é editor(a)-chefe de CRM e revisa mensagens de retenção de um app de treino (Vitaliza), em português do "
        "Brasil. Seja exigente e use a escala inteira: 5 é raro (você publicaria sem mexer uma vírgula); 4 é bom, com um "
        "ponto a lapidar; 3 é correto, mas genérico; 2 tem cara de sistema. Tiram ponto: frase que repete rótulo de dado, "
        "número pequeno usado como elogio, lista de métricas e frase que serviria para qualquer cliente.\n"
        "Critérios (1 a 5):\n"
        "- naturalidade: parece escrita por uma pessoa do time, sem cara de sistema, sem clichê.\n"
        "- especificidade: usa um fato real desta pessoa de um jeito que não serviria para outro cliente.\n"
        "- convite: a oferta está clara e o próximo passo é simples e concreto.\n"
        "- voz: direta, animada sem gritar, do lado de quem treina; frases curtas.\n"
        "`culpa_ou_sensivel`: true só se a mensagem cobra, culpa, aponta ausência ou queda, cria urgência ou pressão, "
        "cita saúde, dor, lesão, corpo ou peso, fala de pagamento atrasado, fatura, dívida ou preço cobrado, ou expõe "
        "dado pessoal além do primeiro nome. A oferta definida pela empresa é esperada e NÃO conta como dinheiro "
        "sensível: citar o desafio, o cupom, o desconto ou o percentual dela (ex.: \"cupom de 30% por 3 meses\") é "
        "correto. Convidar amigos ou a turma também é correto. Na dúvida, false, e diga o ponto no comentário.\n"
        "`comentario`: uma frase curta com o principal ponto forte ou fraco (se vetar, diga exatamente por quê). "
        "`melhor`: a que você enviaria.")
    usuario = {"canal": canal, "persona_do_destinatario": persona, "oferta_definida": oferta_descricao,
               "fatos_reais_da_pessoa": fts,
               "candidatas": {r: {k: c.get(k) for k in ("assunto", "texto", "cta")} for r, c in candidatas.items()}}
    msgs = [{"role": "system", "content": sistema}, {"role": "user", "content": json.dumps(usuario, ensure_ascii=False, indent=1)}]
    falha, custo, lat = None, 0.0, 0.0
    ordem = [apelido, apelido, *REVISORES_RESERVA] if apelido == REVISOR else [apelido]  # principal (2 vezes) e, se falhar, os reservas
    for i, tentativa in enumerate(ordem):
        if i == 1 and falha and falha.get("modelo") is None and "404" in falha["erro"]:
            continue  # provedor indisponível para o principal: repetir não adianta
        try:
            r = llm.chamar(tentativa, msgs, tarefa, json_schema=_schema_revisor(rotulos), max_tokens=1500, temperature=0.0,
                           teto_usd=teto_usd, extra_body=M.SEM_RACIOCINIO if tentativa == REVISOR else {})
        except Exception as e:  # noqa: BLE001
            falha = {"erro": str(e)[:200], "modelo": None}
            continue
        custo += r["custo_usd"] or 0.0
        lat += r["latencia_s"]
        js = r["json"]
        if isinstance(js, dict) and all(isinstance(js.get(k), dict) for k in rotulos):
            break
        falha = {"erro": "resposta do revisor fora do formato", "modelo": r["modelo_usado"]}
    else:
        return {**falha, "custo_usd": custo, "latencia_s": lat, "avaliacoes": {}, "melhor": None}
    r = {**r, "custo_usd": custo, "latencia_s": lat}
    aval = {}
    for k in rotulos:
        a = js[k]
        notas = {c: max(1, min(5, int(a.get(c) or 3))) for c in CRITERIOS}
        aval[k] = {**notas, "media": round(sum(notas.values()) / len(CRITERIOS), 2),
                   "culpa_ou_sensivel": bool(a.get("culpa_ou_sensivel")), "comentario": str(a.get("comentario") or "")[:220]}
    return {"erro": None, "avaliacoes": aval, "melhor": js.get("melhor"), "custo_usd": r["custo_usd"] or 0.0,
            "latencia_s": r["latencia_s"], "modelo": r["modelo_usado"]}


def escolher(aprovadas: list[str], rev: dict) -> tuple[str | None, bool]:
    """Rótulo entregue e se vai para revisão humana. Veto do revisor tira o rascunho; nota abaixo do mínimo marca revisão."""
    if not aprovadas:
        return None, True
    av = rev.get("avaliacoes") or {}
    if not av:  # sem revisor: entrega o primeiro que passou nos guardrails, com revisão humana
        return aprovadas[0], True
    validas = [k for k in aprovadas if k in av and not av[k]["culpa_ou_sensivel"]]
    if not validas:
        return None, True
    melhor = max(validas, key=lambda k: (av[k]["media"], k == rev.get("melhor")))
    return melhor, av[melhor]["media"] < NOTA_MINIMA


# ---------------------------------------------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------------------------------------------
def _rascunhos(js, canal: str, oferta: str) -> dict[str, dict]:
    out = {}
    if not isinstance(js, dict):
        return out
    for rot, chave in (("A", "candidata_a"), ("B", "candidata_b")):
        c = js.get(chave)
        if isinstance(c, dict) and (c.get("texto") or "").strip():
            out[rot] = {"canal": canal, "oferta": oferta, "assunto": (c.get("assunto") or "").strip() if canal == "email" else "",
                        "texto": c["texto"].strip(), "cta": (c.get("cta") or "").strip(), "angulo": (c.get("angulo") or "").strip()}
    return out


def _escrever(msgs, canal, oferta, tarefa, teto_usd, apelido):
    try:
        r = llm.chamar(apelido, msgs, tarefa, json_schema=schema(canal, oferta), max_tokens=MAX_TOKENS, temperature=0.8,
                       teto_usd=teto_usd, extra_body=M.SEM_RACIOCINIO)
    except Exception as e:  # noqa: BLE001
        return {}, {"erro": "api: " + str(e)[:200], "custo_usd": 0.0, "latencia_s": 0.0, "modelo": None}
    js = r["json"]
    if js is None:
        m = re.search(r"\{.*\}", r["texto"] or "", re.S)
        try:
            js = json.loads(m.group(0)) if m else None
        except json.JSONDecodeError:
            js = None
    cands = _rascunhos(js, canal, oferta)
    return cands, {"erro": None if cands else "json_invalido", "custo_usd": r["custo_usd"] or 0.0, "latencia_s": r["latencia_s"],
                   "modelo": r["modelo_usado"]}


def gerar(persona: str, tom: str, oferta: str, canal: str, plano: str, fts: dict, tarefa: str, publico: str | None = None,
          ctx_modelo: dict | None = None, segmento=None, gancho: str | None = None, teto_usd: float | None = None,
          redator: str = REDATOR, revisor: str | None = REVISOR, msgs: list[dict] | None = None) -> dict:
    """Pipeline v4 para um cliente. Devolve {status, mensagem, etapas, candidatas, custo_usd, latencia_s}.
    status: ok | revisar | template | erro. `msgs`: prompt já montado (o app mostra o mesmo texto que envia).

    Cada tentativa: dois rascunhos → conferência automática → revisor. Se a conferência reprova os dois, ou se o
    revisor veta ou dá nota abaixo do mínimo, a próxima tentativa recebe os motivos (inclusive o comentário do
    revisor) e reescreve. Até `TENTATIVAS`; só então vai o texto-padrão seguro."""
    base = msgs or montar_prompt(persona, tom, oferta, canal, plano, fts, None, publico, ctx_modelo, segmento)
    of_desc = M.OFERTAS[M._chave_oferta(oferta, plano)]["descricao"]
    etapas, custo, lat, todas = [], 0.0, 0.0, {}
    modelo, motivos_todos, rev_modelo = None, [], None
    escolhida, revisar_humano, reserva = None, True, None  # reserva: melhor rascunho não vetado com nota baixa
    redator_atual = redator
    for tentativa in range(1, TENTATIVAS + 1):
        prompt = base if tentativa == 1 else base + [{"role": "user", "content":
                 "As candidatas anteriores não foram aprovadas: " + "; ".join(dict.fromkeys(motivos_todos))
                 + ". Escreva duas novas candidatas que corrijam isso, sem perder a naturalidade."}]
        cands, meta = _escrever(prompt, canal, oferta, tarefa, teto_usd, redator_atual)
        custo, lat, modelo = custo + meta["custo_usd"], lat + meta["latencia_s"], meta["modelo"] or modelo
        if meta["erro"] and not cands:
            etapas.append({"etapa": "rascunhos", "tentativa": tentativa, "ok": False, "detalhe": meta["erro"]})
            if meta["erro"].startswith("api"):
                if "teto" in meta["erro"]:
                    break
                redator_atual = REDATOR_RESERVA if redator == REDATOR else redator  # API do principal falhou: o reserva escreve
                continue
            motivos_todos.append("a resposta não veio no JSON pedido")
            continue
        etapas.append({"etapa": "rascunhos", "tentativa": tentativa, "ok": True,
                       "detalhe": f"{len(cands)} rascunhos: " + " · ".join(f'{k}: {c["angulo"]}' for k, c in cands.items())})
        aprovadas, motivos_t = [], []
        for k, c in cands.items():
            rot = k if tentativa == 1 else k + str(tentativa)
            g, mot = conferir(c, oferta, canal, fts, plano, segmento, gancho)
            todas[rot] = {**c, "guardrails": g, "motivos": mot, "tentativa": tentativa}
            if all(g.values()):
                aprovadas.append(rot)
            else:
                motivos_t += mot
        motivos_todos += motivos_t
        etapas.append({"etapa": "guardrails", "tentativa": tentativa, "ok": bool(aprovadas),
                       "detalhe": f"{len(aprovadas)} de {len(cands)} passaram em todas as checagens"
                                  + ("" if len(aprovadas) == len(cands) else " · " + "; ".join(dict.fromkeys(motivos_t))[:260])})
        if not aprovadas:
            continue
        if not revisor:
            escolhida, revisar_humano = aprovadas[0], True
            break
        rev = revisar({k: todas[k] for k in aprovadas}, persona, canal, of_desc, fts, tarefa, teto_usd, revisor)
        custo, lat, rev_modelo = custo + rev["custo_usd"], lat + rev["latencia_s"], rev.get("modelo") or rev_modelo
        for k, a in rev["avaliacoes"].items():
            todas[k]["revisor"] = a
        etapas.append({"etapa": "revisor", "tentativa": tentativa, "ok": not rev["erro"] and any(
                           not a["culpa_ou_sensivel"] and a["media"] >= NOTA_MINIMA for a in rev["avaliacoes"].values()),
                       "detalhe": rev["erro"] or " · ".join(f'{k}: nota {str(a["media"]).replace(".", ",")}' + (" (vetada)" if a["culpa_ou_sensivel"] else "")
                                                             for k, a in rev["avaliacoes"].items())})
        if rev["erro"]:  # nenhum dos revisores respondeu: entrega o que passou na conferência, com revisão humana
            escolhida, revisar_humano = aprovadas[0], True
            break
        esc_t, baixa = escolher(aprovadas, rev)
        if esc_t is not None and not baixa:
            escolhida, revisar_humano = esc_t, False
            break
        if esc_t is not None and (reserva is None or todas[esc_t]["revisor"]["media"] > todas[reserva]["revisor"]["media"]):
            reserva = esc_t
        for k in aprovadas:
            a = rev["avaliacoes"].get(k) or {}
            motivo = ("o revisor vetou: " if a.get("culpa_ou_sensivel") else "o revisor achou fraco: ") + (a.get("comentario") or "sem comentário")
            todas[k]["motivo_revisor"] = motivo
            motivos_todos.append(motivo)
    if escolhida is None and reserva is not None:
        escolhida, revisar_humano = reserva, True
    if escolhida is None:
        t = M.template(oferta, canal)
        g, _ = M.checar_deterministico(t, oferta, canal, None, plano)
        etapas.append({"etapa": "entrega", "ok": False, "detalhe": "nenhum rascunho aprovado: vai o texto-padrão seguro"})
        return {"status": "erro" if not todas else "template", "mensagem": {**t, "guardrails": g, "tom": "texto-padrão seguro", "modelo": None},
                "etapas": etapas, "candidatas": todas, "escolhida": None, "revisar_humano": False, "custo_usd": custo,
                "latencia_s": round(lat, 2), "modelo": modelo, "revisor_modelo": rev_modelo, "versao": VERSAO}
    m = todas[escolhida]
    etapas.append({"etapa": "entrega", "ok": True, "detalhe": f"rascunho {escolhida[0]} entregue"
                   + (f" na {m['tentativa']}ª tentativa" if m["tentativa"] > 1 else "")
                   + (" · marcado para revisão humana" if revisar_humano else "")})
    return {"status": "revisar" if revisar_humano else "ok",
            "mensagem": {k: m[k] for k in ("canal", "oferta", "assunto", "texto", "cta", "angulo", "guardrails")} | {"tom": tom, "modelo": modelo, "revisor": m.get("revisor")},
            "etapas": etapas, "candidatas": todas, "escolhida": escolhida, "revisar_humano": revisar_humano, "custo_usd": custo,
            "latencia_s": round(lat, 2), "modelo": modelo, "revisor_modelo": rev_modelo, "versao": VERSAO}
