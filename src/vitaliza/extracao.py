"""Extração estruturada dos textos de onboarding (objetivo 5).

Três peças:
1. ESQUEMA de saída (dataclass `Extracao`) com 6 campos fechados.
2. Baseline por regex (`extrair_regex`) que preenche o esquema sem custo.
3. Prompt pt-BR para o Claude Haiku 5.5 (`SYSTEM_PROMPT`, `montar_mensagens`) pedindo JSON estrito,
   com 3 exemplos few-shot tirados dos dados. **Nada aqui chama API**: as chaves só entram na S10.

Premissas de custo (`estimar_custo`), do plano elevado (02_Plano_Elevado.md, seção 4, preço conferido em 02/11/2026):
- Haiku 5.5: US$ 0,10 por milhão de tokens de entrada e US$ 0,50 por milhão de saída.
- Message Batches API: metade do preço.
- Câmbio: parâmetro explícito (R$/US$), sem valor "oficial" embutido.

Convenções de data (valem para regex, LLM e rótulo manual):
- Datas resolvidas em relação a `respondido_em`; mês/dia sem ano = próxima ocorrência em ou após a resposta.
- "em <mês>" ou "até <mês>" = dia 15; "começo/início de <mês>" = dia 05; "meados de <mês>" = dia 15;
  "fim/final de <mês>" = dia 25.
- "daqui N dias/semanas/meses" = respondido_em + N dias / 7N dias / N meses de calendário.
- Verão sem data explícita = 21/12 (início do verão) da próxima ocorrência.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import asdict, dataclass, fields
from typing import Optional

import pandas as pd

# ---------------------------------------------------------------------------------------------
# 1. Esquema
# ---------------------------------------------------------------------------------------------
CATEGORIAS = ("estetica", "saude", "desempenho", "social", "bem_estar", "evento", "vazio")
TIPOS_EVENTO = ("prova_corrida", "desafio_bike", "viagem", "casamento", "formatura", "verao", "outro")
CANAIS = ("amigo", "influenciador", "anuncio", "busca_loja", "empresa", "outro", "vazio")


@dataclass
class Extracao:
    objetivo_categoria: Optional[str] = None      # CATEGORIAS; None = extrator não decidiu
    tem_evento_com_prazo: bool = False
    data_evento: Optional[str] = None             # "AAAA-MM-DD" ou None
    tipo_evento: Optional[str] = None             # TIPOS_EVENTO ou None
    dias_por_semana_num: Optional[int] = None     # 0–7 ou None
    canal_conheceu: Optional[str] = None          # CANAIS; None = extrator não decidiu


CAMPOS = [f.name for f in fields(Extracao)]

JSON_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": CAMPOS,
    "properties": {
        "objetivo_categoria": {"type": "string", "enum": list(CATEGORIAS)},
        "tem_evento_com_prazo": {"type": "boolean"},
        # anyOf em vez de type: [x, "null"]: forma aceita por todos os provedores (Anthropic recusa enum + tipo lista)
        "data_evento": {"anyOf": [{"type": "string", "description": "AAAA-MM-DD"}, {"type": "null"}]},
        "tipo_evento": {"anyOf": [{"type": "string", "enum": list(TIPOS_EVENTO)}, {"type": "null"}]},
        "dias_por_semana_num": {"anyOf": [{"type": "integer", "description": "0 a 7"}, {"type": "null"}]},
        "canal_conheceu": {"type": "string", "enum": list(CANAIS)},
    },
}


def validar(d: dict) -> Extracao:
    """Valida um dict (ex.: JSON do LLM) contra o esquema; levanta ValueError se fugir dele."""
    falta = set(CAMPOS) - set(d)
    if falta:
        raise ValueError(f"campos ausentes: {sorted(falta)}")
    if d["objetivo_categoria"] not in CATEGORIAS:
        raise ValueError(f"objetivo_categoria inválida: {d['objetivo_categoria']}")
    if d["tipo_evento"] is not None and d["tipo_evento"] not in TIPOS_EVENTO:
        raise ValueError(f"tipo_evento inválido: {d['tipo_evento']}")
    if d["canal_conheceu"] not in CANAIS:
        raise ValueError(f"canal_conheceu inválido: {d['canal_conheceu']}")
    if d["data_evento"] is not None:
        pd.Timestamp(d["data_evento"])  # levanta se inválida
    n = d["dias_por_semana_num"]
    if n is not None and not (isinstance(n, int) and 0 <= n <= 7):
        raise ValueError(f"dias_por_semana_num inválido: {n}")
    return Extracao(**{k: d[k] for k in CAMPOS})


# ---------------------------------------------------------------------------------------------
# 2. Baseline por regex
# ---------------------------------------------------------------------------------------------
def normalizar(s) -> str:
    """minúsculas, sem acento, sem emoji, espaços simples."""
    if s is None or (isinstance(s, float) and pd.isna(s)) or s is pd.NA:
        return ""
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip()


LIXO = re.compile(r"^(nada|nao sei|sla|k+|asdf|ok|x|n/?a)?$")


def _e_lixo(t: str) -> bool:
    return bool(LIXO.match(re.sub(r"[^a-z0-9 /]", "", t).strip()))


MESES = {"janeiro": 1, "fevereiro": 2, "marco": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7,
         "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
RX_MES = "(" + "|".join(MESES) + ")"

# ordem importa: o primeiro tipo que casa vence
RX_TIPO = [
    ("prova_corrida", r"maratona|marathon|\bprova\b|corrida de \d+ ?k"),
    ("desafio_bike", r"pedal de \d+|gran ?fondo|desafio de (bike|pedal)"),
    ("casamento", r"casamento"),
    ("formatura", r"formatura"),
    ("viagem", r"viagem|mochil|ferias|praia"),
    ("outro", r"festa|aniversario|apresentacao|evento d[aoe]|confraterniza|reveillon|natal|ano novo"),
    ("verao", r"\bverao\b"),
]

# categorias do objetivo (o motivo); "evento" só quando o texto é apenas o evento
RX_CAT = [
    ("desempenho", r"\bpace\b|evoluir|subir de nivel|planilha|mais rapido|baixar meu tempo|faster"),
    ("bem_estar", r"saude mental|disposic|dormir|momento so meu|celular|ansiedade|desligar a cabeca|feel better"),
    ("estetica", r"perder|emagrec|secar|barriga|definir|corpo|em forma|espelho|\d+ ?kg|lose weight|get fit|\bpeso\b"),
    ("saude", r"colesterol|pressao|dor nas costas|medico|sedentari|saude|healthy"),
    ("social", r"galera|namorad|grupo|pessoal do trabalho|companhia|amiga me chamou|treinar junto"),
]

# canal: casa no texto normalizado SEM espaços (tolera "vi u manuncio", "minh airma usa")
RX_CANAL = [
    ("influenciador", r"@"),
    ("empresa", r"empresa|convenio|beneficio|trabalho"),
    ("amigo", r"amigo|indicacao|irma|pessoaldacorrida|namorad"),
    ("busca_loja", r"google|pesquis|procurei|loja|appstore|playstore"),
    ("anuncio", r"anuncio|propaganda|reels|insta|face|youtube|tiktok"),
]


def _proxima(ano: int, mes: int, dia: int, ref: pd.Timestamp) -> Optional[pd.Timestamp]:
    for a in (ano, ano + 1):
        try:
            d = pd.Timestamp(year=a, month=mes, day=dia)
        except ValueError:
            return None
        if d >= ref.normalize():
            return d
    return None


def resolver_data(t: str, ref: pd.Timestamp, tipo: Optional[str]) -> Optional[pd.Timestamp]:
    """Resolve a data do evento em texto normalizado `t`, relativa a `ref` (respondido_em)."""
    m = re.search(r"daqui (?:uns |umas |a )?(\d{1,3}) (dia|semana|mes|meses)", t)
    if m:
        n, u = int(m.group(1)), m.group(2)
        if u == "dia":
            return ref + pd.Timedelta(days=n)
        if u == "semana":
            return ref + pd.Timedelta(days=7 * n)
        return ref + pd.DateOffset(months=n)
    m = re.search(r"\b(\d{1,2})/(\d{1,2})\b", t)
    if m:
        return _proxima(ref.year, int(m.group(2)), int(m.group(1)), ref)
    m = re.search(r"\b(\d{1,2}) de " + RX_MES, t)
    if m:
        return _proxima(ref.year, MESES[m.group(2)], int(m.group(1)), ref)
    m = re.search(r"(comeco|inicio|meados|fim|final) de " + RX_MES, t)
    if m:
        dia = {"comeco": 5, "inicio": 5, "meados": 15, "fim": 25, "final": 25}[m.group(1)]
        return _proxima(ref.year, MESES[m.group(2)], dia, ref)
    m = re.search(r"\b(?:em|ate|e|no|na) " + RX_MES, t)
    if m and tipo != "verao":
        return _proxima(ref.year, MESES[m.group(1)], 15, ref)
    if tipo == "verao":
        return _proxima(ref.year, 12, 21, ref)
    return None


def extrair_regex(objetivo_texto, como_conheceu, dias_por_semana, respondido_em) -> Extracao:
    """Baseline: preenche o esquema só com regras. None em categoria/canal = regex não decidiu."""
    out = Extracao()
    ref = pd.Timestamp(respondido_em)

    # objetivo + evento
    t = normalizar(objetivo_texto)
    if _e_lixo(t):
        out.objetivo_categoria = "vazio"
    else:
        for tipo, rx in RX_TIPO:
            if re.search(rx, t):
                out.tipo_evento = tipo
                break
        if out.tipo_evento:
            d = resolver_data(t, ref, out.tipo_evento)
            if d is not None:
                out.data_evento = d.strftime("%Y-%m-%d")
                out.tem_evento_com_prazo = True
        for cat, rx in RX_CAT:
            if re.search(rx, t):
                out.objetivo_categoria = cat
                break
        if out.objetivo_categoria is None and out.tipo_evento:
            out.objetivo_categoria = "evento"

    # dias por semana
    d = normalizar(dias_por_semana)
    m = re.match(r"^(\d)(?!\d)", d)   # "3", "3x", "3 vezes"
    if m and int(m.group(1)) <= 7:
        out.dias_por_semana_num = int(m.group(1))
    elif re.search(r"\btod[oa]s?\b|todo dia|diario", d):
        out.dias_por_semana_num = 7

    # canal
    c = normalizar(como_conheceu)
    if _e_lixo(c):
        out.canal_conheceu = "vazio"
    else:
        cs = c.replace(" ", "")
        out.canal_conheceu = next((k for k, rx in RX_CANAL if re.search(rx, cs)), "outro")
    return out


def extrair_regex_df(df: pd.DataFrame, prefixo: str = "regex_") -> pd.DataFrame:
    """Aplica o regex a um DataFrame do onboarding e devolve as 6 colunas com prefixo."""
    rows = [asdict(extrair_regex(r.objetivo_texto, r.como_conheceu, r.dias_por_semana, r.respondido_em))
            for r in df.itertuples(index=False)]
    out = pd.DataFrame(rows, index=df.index).add_prefix(prefixo)
    out[f"{prefixo}dias_por_semana_num"] = out[f"{prefixo}dias_por_semana_num"].astype("Int64")
    return out


# ---------------------------------------------------------------------------------------------
# 3. Prompt para o LLM (Claude Haiku 5.5; nenhuma chamada é feita aqui)
# ---------------------------------------------------------------------------------------------
MODELO = "Claude Haiku 5.5 (id exato da API a confirmar na S10)"

SYSTEM_PROMPT = """Você extrai informação estruturada das respostas de onboarding do app de treino Vitaliza.
Cada resposta tem: a data em que foi respondida (respondido_em), o objetivo em texto livre, como a pessoa conheceu o app e quantos dias por semana pretende treinar. Os textos têm erros de digitação, emojis, gírias e às vezes inglês: interprete a intenção, não a grafia.

Devolva SOMENTE um objeto JSON, sem texto antes ou depois, sem markdown, com exatamente estes 6 campos:

{
  "objetivo_categoria": "estetica" | "saude" | "desempenho" | "social" | "bem_estar" | "evento" | "vazio",
  "tem_evento_com_prazo": true | false,
  "data_evento": "AAAA-MM-DD" | null,
  "tipo_evento": "prova_corrida" | "desafio_bike" | "viagem" | "casamento" | "formatura" | "verao" | "outro" | null,
  "dias_por_semana_num": inteiro de 0 a 7 | null,
  "canal_conheceu": "amigo" | "influenciador" | "anuncio" | "busca_loja" | "empresa" | "outro" | "vazio"
}

Definições
- objetivo_categoria = o MOTIVO de treinar, não o evento:
  - estetica: perder peso, emagrecer, secar barriga, definir o corpo, ficar em forma, "lose weight", "get fit".
  - saude: colesterol, pressão, dor nas costas, ordem médica, sair do sedentarismo, "cuidar da saúde".
  - desempenho: pace, tempo nos 10k, correr mais rápido, evoluir na corrida ou no pedal, treinar com planilha.
  - social: treinar com amigos, namorado(a), grupo, galera, colegas de trabalho, ter companhia.
  - bem_estar: disposição, sono, ansiedade, saúde mental, desligar a cabeça, momento só seu, sair do celular.
  - evento: o texto fala SÓ do evento, sem outro motivo (ex.: "preciso estar pronta pro verão").
  - vazio: resposta ausente ou sem conteúdo ("nada", "ok", "x", "kkkk", "asdf", "nao sei", emoji solto).
  Se houver motivo E evento, a categoria é a do motivo.
- tipo_evento = o evento futuro citado, ou null se não houver:
  - prova_corrida: prova, corrida de N km, 5k/10k/21k como prova, meia maratona, maratona.
  - desafio_bike: pedal de N km, granfondo, desafio de bike.
  - viagem: viagem, mochilão, férias, praia.
  - casamento (próprio ou de outra pessoa); formatura; verao (o verão como prazo).
  - outro: festa, aniversário, apresentação, evento da empresa e qualquer outro evento datado.
  "Baixar meu tempo nos 10k" é meta de desempenho, NÃO é evento.
- data_evento: a data do evento resolvida em relação a respondido_em, ou null se não houver data. Convenções:
  - dia/mês sem ano = próxima ocorrência em ou depois de respondido_em;
  - "em <mês>" ou "até <mês>" = dia 15; "começo/início de <mês>" = dia 05; "meados de <mês>" = dia 15; "fim/final de <mês>" = dia 25;
  - "daqui N dias" = respondido_em + N dias; "daqui N semanas" = + 7×N dias; "daqui N meses" = + N meses de calendário;
  - verão sem data explícita = 21/12 da próxima ocorrência.
- tem_evento_com_prazo = true somente se tipo_evento não é null E data_evento não é null.
- dias_por_semana_num: o número de dias ("3", "3x", "3 vezes" → 3; "todos", "todo dia" → 7); null se não der para saber.
- canal_conheceu:
  - influenciador: qualquer perfil com @ (stories, cupom, post de influenciador).
  - amigo: indicação de amigo, familiar ou do grupo de corrida ("minha irmã usa", "o pessoal da corrida usa").
  - anuncio: anúncio ou propaganda no Instagram, Facebook, YouTube, reels, sem @ de influenciador.
  - busca_loja: pesquisou no Google ou na loja de apps.
  - empresa: convênio, benefício ou desconto da empresa.
  - outro: já conhecia, viu alguém usando no parque, qualquer outra origem.
  - vazio: resposta ausente ou sem conteúdo.
Não invente: se não está no texto, use null (ou "vazio" nas categorias)."""

USER_TEMPLATE = """respondido_em: {respondido_em}
objetivo_texto: {objetivo_texto}
como_conheceu: {como_conheceu}
dias_por_semana: {dias_por_semana}"""

# 3 exemplos reais do onboarding.csv (onboarding_id citado); as saídas seguem as convenções acima
FEW_SHOT = [
    ({"onboarding_id": "o_050594", "respondido_em": "2026-04-01",
      "objetivo_texto": "a viagem pro nordeste é daqui 55 dias, quero perder uns 4kg",
      "como_conheceu": "cupom da @carolfit", "dias_por_semana": "5"},
     {"objetivo_categoria": "estetica", "tem_evento_com_prazo": True, "data_evento": "2026-05-26",
      "tipo_evento": "viagem", "dias_por_semana_num": 5, "canal_conheceu": "influenciador"}),
    ({"onboarding_id": "o_007360", "respondido_em": "2024-08-07",
      "objetivo_texto": "preciso estar pronto pra meu casamento 14 de outubro",
      "como_conheceu": None, "dias_por_semana": None},
     {"objetivo_categoria": "evento", "tem_evento_com_prazo": True, "data_evento": "2024-10-14",
      "tipo_evento": "casamento", "dias_por_semana_num": None, "canal_conheceu": "vazio"}),
    ({"onboarding_id": "o_015759", "respondido_em": "2024-12-20",
      "objetivo_texto": "baixar meu tempo nos 10k",
      "como_conheceu": "indicçaão de amigo", "dias_por_semana": "todos"},
     {"objetivo_categoria": "desempenho", "tem_evento_com_prazo": False, "data_evento": None,
      "tipo_evento": None, "dias_por_semana_num": 7, "canal_conheceu": "amigo"}),
]
FEW_SHOT_IDS = [e[0]["onboarding_id"] for e in FEW_SHOT]


def _campo(v) -> str:
    return "(vazio)" if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NA else str(v)


def montar_user(respondido_em, objetivo_texto, como_conheceu, dias_por_semana) -> str:
    return USER_TEMPLATE.format(respondido_em=str(respondido_em)[:10], objetivo_texto=_campo(objetivo_texto),
                                como_conheceu=_campo(como_conheceu), dias_por_semana=_campo(dias_por_semana))


def montar_mensagens(respondido_em, objetivo_texto, como_conheceu, dias_por_semana) -> dict:
    """Payload no formato da Messages API (system + few-shot como turnos + a resposta-alvo). Não envia nada."""
    msgs = []
    for x, y in FEW_SHOT:
        msgs.append({"role": "user", "content": montar_user(x["respondido_em"], x["objetivo_texto"],
                                                            x["como_conheceu"], x["dias_por_semana"])})
        msgs.append({"role": "assistant", "content": json.dumps(y, ensure_ascii=False)})
    msgs.append({"role": "user", "content": montar_user(respondido_em, objetivo_texto, como_conheceu, dias_por_semana)})
    return {"system": SYSTEM_PROMPT, "messages": msgs, "max_tokens": 150, "temperature": 0}


def prompt_markdown() -> str:
    """Prompt completo legível (para outputs/piloto/prompt_extracao.md)."""
    linhas = ["# Prompt de extração do onboarding (Claude Haiku 5.5)", "",
              f"Modelo: {MODELO}. Temperatura 0, max_tokens 150. Uma requisição por resposta, via Message Batches API.",
              "Nenhuma chamada foi feita no piloto: as chaves de API só entram na S10.", "",
              "## System", "", "```text", SYSTEM_PROMPT, "```", "",
              "## Exemplos few-shot (turnos user/assistant, tirados do onboarding.csv)", ""]
    for i, (x, y) in enumerate(FEW_SHOT, 1):
        linhas += [f"### Exemplo {i} ({x['onboarding_id']})", "", "user:", "```text",
                   montar_user(x["respondido_em"], x["objetivo_texto"], x["como_conheceu"], x["dias_por_semana"]),
                   "```", "assistant:", "```json", json.dumps(y, ensure_ascii=False), "```", ""]
    linhas += ["## Turno do usuário (template)", "", "```text", USER_TEMPLATE, "```", "",
               "Campos ausentes entram como `(vazio)`. `respondido_em` em AAAA-MM-DD.", "",
               "## Esquema JSON (para validação da saída)", "", "```json",
               json.dumps(JSON_SCHEMA, ensure_ascii=False, indent=2), "```", ""]
    return "\n".join(linhas)


# ---------------------------------------------------------------------------------------------
# 4. Custo
# ---------------------------------------------------------------------------------------------
PRECO_IN_POR_MTOK = 0.10   # US$ por milhão de tokens de entrada (Haiku 5.5, plano elevado, conferido em 02/11/2026)
PRECO_OUT_POR_MTOK = 0.50  # US$ por milhão de tokens de saída
DESCONTO_BATCH = 0.5       # Message Batches API: metade do preço


def tokens_aprox(texto: str) -> int:
    """Premissa declarada: ~4 caracteres por token (aproximação; o tokenizador real só na S10)."""
    return max(1, round(len(texto) / 4))


def estimar_custo(n_textos: int, tokens_in: float, tokens_out: float,
                  preco_in_por_mtok: float = PRECO_IN_POR_MTOK, preco_out_por_mtok: float = PRECO_OUT_POR_MTOK,
                  batch: bool = True, cambio: float = 5.50) -> dict:
    """Custo da extração de `n_textos`, com `tokens_in`/`tokens_out` POR texto.

    `cambio` em R$ por US$ é premissa explícita (o padrão 5,50 é ilustrativo; troque pelo do dia).
    """
    fator = DESCONTO_BATCH if batch else 1.0
    usd_in = n_textos * tokens_in / 1e6 * preco_in_por_mtok * fator
    usd_out = n_textos * tokens_out / 1e6 * preco_out_por_mtok * fator
    usd = usd_in + usd_out
    return {"n_textos": int(n_textos), "tokens_in_por_texto": float(tokens_in), "tokens_out_por_texto": float(tokens_out),
            "batch": bool(batch), "cambio_brl_usd": float(cambio),
            "usd": round(usd, 4), "brl": round(usd * cambio, 2),
            "usd_por_mil_textos": round(usd / n_textos * 1000, 4) if n_textos else 0.0}


# ---------------------------------------------------------------------------------------------
# 5. Avaliação (regex × manual, LLM × manual)
# ---------------------------------------------------------------------------------------------
def _norm_val(v):
    if v is None or v is pd.NA or (isinstance(v, float) and pd.isna(v)):
        return None
    s = str(v).strip().lower()
    if s in ("", "nan", "none", "null", "<na>"):
        return None
    if s in ("true", "verdadeiro", "sim", "1", "1.0"):
        return "true"
    if s in ("false", "falso", "nao", "não", "0", "0.0"):
        return "false"
    try:
        f = float(s)
        if f.is_integer():
            return str(int(f))
    except ValueError:
        pass
    try:
        if re.match(r"^\d{4}-\d{1,2}-\d{1,2}", s) or re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", s):
            return pd.to_datetime(s, dayfirst="/" in s).strftime("%Y-%m-%d")
    except ValueError:
        pass
    return s


def avaliar(df: pd.DataFrame, fonte: str = "regex", ref: str = "manual") -> pd.DataFrame | str:
    """Acerto por campo de `fonte_` contra `ref_`, só nas linhas com o rótulo de referência preenchido.

    Para campos booleanos/nulos, "vazio" na planilha manual = null (ex.: sem data_evento).
    Uma linha conta como rotulada se `manual_objetivo_categoria` estiver preenchida.
    Retorna "pendente" enquanto não houver rótulos (ou saída da fonte).
    """
    chave = f"{ref}_objetivo_categoria"
    if chave not in df or df[chave].map(_norm_val).isna().all():
        return "pendente"
    if df[f"{fonte}_objetivo_categoria"].map(_norm_val).isna().all():
        return "pendente"
    rot = df[df[chave].map(_norm_val).notna()]
    linhas = []
    for c in CAMPOS:
        a = rot[f"{fonte}_{c}"].map(_norm_val)
        b = rot[f"{ref}_{c}"].map(_norm_val)
        if c == "tem_evento_com_prazo":
            a, b = a.fillna("false"), b.fillna("false")
        ok = (a == b) | (a.isna() & b.isna())
        linhas.append({"campo": c, "n": int(len(rot)), "acertos": int(ok.sum()), "acerto": float(ok.mean())})
    res = pd.DataFrame(linhas)
    tudo = pd.concat([(rot[f"{fonte}_{c}"].map(_norm_val).fillna("false" if c == "tem_evento_com_prazo" else "∅")
                       == rot[f"{ref}_{c}"].map(_norm_val).fillna("false" if c == "tem_evento_com_prazo" else "∅"))
                      for c in CAMPOS], axis=1).all(axis=1)
    res.loc[len(res)] = {"campo": "linha_inteira", "n": int(len(rot)), "acertos": int(tudo.sum()), "acerto": float(tudo.mean())}
    return res


# ---------------------------------------------------------------------------------------------
# 6. Extração por modelo (S10): LLMs gerais via OpenRouter e Jev via Decisions API
# ---------------------------------------------------------------------------------------------
TAREFA_EXTRACAO = "extracao_onboarding"

DESC_CAT = {"estetica": "Aparência ou peso: emagrecer, definir, ficar em forma",
            "saude": "Saúde clínica: colesterol, pressão, dor, ordem médica, sair do sedentarismo",
            "desempenho": "Desempenho esportivo: pace, tempo nos 10k, evoluir no treino",
            "social": "Treinar com amigos, parceiro(a), grupo ou colegas",
            "bem_estar": "Disposição, sono, ansiedade, saúde mental, desligar a cabeça",
            "evento": "Fala só de um evento futuro, sem outro motivo",
            "vazio": "Resposta ausente ou sem conteúdo (ok, kkkk, nada, emoji)"}
DESC_TIPO = {"nenhum": "Nenhum evento futuro citado (meta de tempo nos 10k NÃO é evento)",
             "prova_corrida": "Prova de corrida: 5k/10k/21k como prova, meia, maratona",
             "desafio_bike": "Desafio ou pedal longo de bike, granfondo",
             "viagem": "Viagem, férias, praia, mochilão",
             "casamento": "Casamento (próprio ou de outra pessoa)",
             "formatura": "Formatura", "verao": "O verão como prazo",
             "outro": "Outro evento datado: festa, aniversário, apresentação, evento da empresa"}
DESC_CANAL = {"amigo": "Indicação de amigo, familiar ou grupo de corrida",
              "influenciador": "Perfil com @, stories ou cupom de influenciador",
              "anuncio": "Anúncio ou propaganda em rede social, sem @",
              "busca_loja": "Pesquisou no Google ou na loja de apps",
              "empresa": "Convênio, benefício ou desconto da empresa",
              "outro": "Qualquer outra origem", "vazio": "Resposta ausente ou sem conteúdo"}
DESC_DIAS = {**{str(i): f"{i} dia(s) por semana" for i in range(8)}, "nao_informado": "Não dá para saber o número"}


def extrair_llm(linha, apelido: str, teto_usd: float | None = 2.0) -> dict:
    """Prompt do piloto (system + few-shot) num LLM geral, com saída em JSON estruturado."""
    p = montar_mensagens(linha["respondido_em"], linha["objetivo_texto"], linha["como_conheceu"],
                         linha["dias_por_semana"])
    from . import llm
    r = llm.chamar(apelido, [{"role": "system", "content": p["system"]}] + p["messages"], TAREFA_EXTRACAO,
                   json_schema=JSON_SCHEMA, max_tokens=300, teto_usd=teto_usd)
    if r["json"] is None:  # falha de formato é falha do motor, registrada à parte do acerto
        raise ValueError("json_invalido")
    return {**{c: r["json"].get(c) for c in CAMPOS}, "custo_usd": r["custo_usd"], "latencia_s": r["latencia_s"]}


def extrair_jev(linha, teto_usd: float | None = 2.0) -> dict:
    """Jev decide as categorias (choice com probabilidades); a data vem do resolvedor determinístico aplicado
    ao tipo que o Jev escolheu (Jev não gera texto, logo não escreve datas)."""
    from . import llm
    estado = {"respondido_em": str(linha["respondido_em"])[:10], "objetivo": _campo(linha["objetivo_texto"]),
              "como_conheceu": _campo(linha["como_conheceu"]), "dias_por_semana": _campo(linha["dias_por_semana"])}
    q = {"objetivo_categoria": {"type": "choice", "instructions": "Qual é o MOTIVO de treinar? Se houver motivo e evento, vale o motivo.", "criteria": DESC_CAT},
         "tipo_evento": {"type": "choice", "instructions": "Qual evento futuro a pessoa cita como prazo?", "criteria": DESC_TIPO},
         "canal_conheceu": {"type": "choice", "instructions": "Como a pessoa conheceu o app?", "criteria": DESC_CANAL},
         "dias_por_semana": {"type": "choice", "instructions": "Quantos dias por semana pretende treinar? ('todo dia' = 7)", "criteria": DESC_DIAS}}
    r = llm.decidir(estado, q, TAREFA_EXTRACAO, teto_usd=teto_usd)
    a = r["answers"]
    tipo = a["tipo_evento"]["choice"]
    tipo = None if tipo == "nenhum" else tipo
    data = resolver_data(normalizar(linha["objetivo_texto"]), pd.Timestamp(linha["respondido_em"]), tipo) if tipo else None
    dias = a["dias_por_semana"]["choice"]
    return {"objetivo_categoria": a["objetivo_categoria"]["choice"], "tipo_evento": tipo,
            "data_evento": data.strftime("%Y-%m-%d") if data is not None else None,
            "tem_evento_com_prazo": bool(tipo and data is not None),
            "dias_por_semana_num": None if dias == "nao_informado" else int(dias),
            "canal_conheceu": a["canal_conheceu"]["choice"],
            "confianca_min": min(v.get("confidence", 1.0) for v in a.values()),
            "custo_usd": r["custo_usd"], "latencia_s": r["latencia_s"]}
