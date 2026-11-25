"""ROI da regra π em forma agregada: a mesma conta de `politica.pnl`, por grupo (bloco × plano × canal × mês).

Por que agregar: o ganho de cada cliente é linear em p e no valor de retenção, e o valor de retenção só depende de
(plano, canal). A carteira inteira cabe numa tabela de ~90 linhas com n e Σp por grupo, e o Excel
(`tools/gerar_excel.py`) refaz a conta com fórmulas vivas sobre ela. Este módulo é a versão em Python da mesma conta:
`tests/test_roi.py` exige Python = Excel = `results.json: politica`.

Blocos (decisão fixa no base; o cenário muda o mundo):
- P1d · P1 contatado com desafio (E1-A e excedente do E1)   - P1c · P1 no braço cupom do E1 (E1-B)
- P1h · P1 elegível no holdout (não contatado)               - P2  · P2 ativo contatado com desafio
- P2h · P2 ativo elegível no holdout (não contatado)         - Rm / Ra · R no braço WhatsApp do E2 (plano mensal / anual)
- Cm / Ca · R no braço de ligação do CS do E3 (plano mensal / anual)
- Q   · P2 parado deixado quieto (fora do holdout): não entra no lucro; base do dano evitado

P&L em dois blocos (politica.pnl):
- **Política** = ganho do desafio em todo elegível (P1d + P1c + P1h + P2 + P2h) − GenAI.
- **Custo do aprendizado** = E1 (desafio − cupom no braço B) + E2 (−ganho do WhatsApp no R) + E3 (−ganho da ligação
  do CS no R) + holdout (ganho do desafio que o holdout deixa de capturar).
- **Dano evitado** (deixar quieto) = efeito de qualquer mensagem no P2 parado × n × margem do ciclo × (1 − religamento)
  × φ_dano: o que a π deixa de perder por não contatar o estrato "não perturbe".
- **Valor de uma onda** (lucro realizado) = política − custo do aprendizado = Σ ganho dos contatados − GenAI.
O ganho de cada contato já desconta o custo de fadiga [H] (custo econômico, não caixa).

Fluxo de CAIXA da onda realizada (escolha: caixa, não competência):
- Mensal retido paga todo mês; caixa do mês m = φ × margem × (1 − k)^(m−1), m = 1..12.
- Anual (P2 e R anual): o desligamento evitado só vira caixa **na renovação** (dias_ate_renovacao a partir de 30/09;
  mediana de 198 dias no P2): no mês da renovação entra a anuidade líquida do canal e o custo de servir sai nos 12 meses
  seguintes. A soma é a mesma da π (φ × (1 − religamento) × margem × 12), mas o caixa vai até o mês 23.
- Contato, WhatsApp, fadiga e GenAI no mês 1; cupom mensal (30% × 3 meses) em 3 parcelas nos meses 1–3.
- Mês 1 = outubro de 2026 (dias 0–30 depois de 30/09).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from vitaliza import politica as pl

CHAVES_GRUPO = ["bloco", "fila", "braco", "oferta", "plano", "canal", "mes_renov"]
BLOCOS = ["P1d", "P1c", "P1h", "P2", "P2h", "Rm", "Ra", "Cm", "Ca", "Q"]
CONTATADOS = ["P1d", "P1c", "P2", "Rm", "Ra", "Cm", "Ca"]
DIAS_MES = 30.44
MESES_CAIXA = 23  # renovação no mês 12 + 11 meses de custo de servir


def agregar_carteira(carteira: pd.DataFrame, score: pd.DataFrame) -> pd.DataFrame:
    """Contatados e elegíveis do holdout da carteira de 30/09, agregados por bloco × plano × canal × mês da renovação.
    Confere que a receita de cada cliente é a da premissa (preço × (1 − taxa do canal)), senão o Excel não reproduz."""
    s = score.set_index("user_id")
    ct = carteira["acao"].eq("contatar")
    hold_el = carteira["braco"].eq("holdout") & carteira["elegivel_pi"].astype(bool)
    quieto = carteira["acao"].eq("deixar quieto")
    d = carteira[ct | hold_el | quieto].copy()
    pub, br = d["publico"], d["braco"]
    d["bloco"] = np.select(
        [d["acao"].eq("deixar quieto"), pub.eq("P1") & br.eq("teste cupom"), pub.eq("P1") & br.eq("holdout"),
         pub.eq("P1"), pub.eq("P2") & br.eq("holdout"), pub.eq("P2"), pub.eq("R") & br.eq("teste whatsapp"),
         pub.eq("R") & br.eq("teste cs")],
        ["Q", "P1c", "P1h", "P1d", "P2h", "P2", "R", "C"], "?")
    assert not d["bloco"].eq("?").any(), "contatado fora dos blocos conhecidos: a π mudou, revise o Excel"
    assert not (pub.eq("P2") & d["parado"] & d["acao"].eq("contatar")).any(), "P2 parado contatado: revise o Excel"
    assert d.loc[d.bloco.eq("R"), "canal"].eq("whatsapp").all()
    assert d.loc[d.bloco.eq("C"), "canal"].eq("ligacao_cs").all()
    assert d.loc[d.bloco.isin(["P1d", "P2"]), "oferta"].eq("desafio").all()
    d["plano"] = d["user_id"].map(s["plano"])
    sufixo = np.where(d["plano"].eq("mensal"), "m", "a")
    d["bloco"] = np.where(d["bloco"].isin(["R", "C"]), d["bloco"] + sufixo, d["bloco"])
    d["canal"] = d["user_id"].map(s["canal_cobranca"])
    d["receita"] = d["user_id"].map(s["valor_mensal_brl"])
    d["p"] = np.nan_to_num(d["p_churn"].astype(float), nan=0.0)
    d["oferta"] = np.where(d["bloco"].isin(["P1h", "P2h"]), "desafio (contrafactual)",
                           np.where(d["bloco"].eq("Q"), "nenhuma (não perturbe)", d["oferta"]))
    dias = d["user_id"].map(s["dias_ate_renovacao"]).astype(float)
    assert dias[d["plano"].eq("anual")].notna().all(), "anual sem dias_ate_renovacao"
    # mês de caixa da renovação (1 = outubro); mensal = 0 (paga todo mês)
    d["mes_renov"] = np.where(d["plano"].eq("anual"), np.clip(np.floor(dias.fillna(0) / DIAS_MES) + 1, 1, 12),
                              0).astype(int)
    assert d["canal"].notna().all() and d["plano"].isin(["mensal", "anual"]).all()
    assert d.loc[d.bloco.isin(["P1d", "P1c", "P1h"]), "plano"].eq("mensal").all()
    assert d.loc[d.bloco.isin(["P2", "P2h", "Q"]), "plano"].eq("anual").all()
    c = pl.cenario(pl.carregar_premissas(), "base")
    esperado = pl.receita_liquida_mensal(d["plano"], d["canal"], c)
    assert np.allclose(d["receita"].to_numpy(), esperado), "receita do score ≠ premissas: o Excel não reproduziria"
    g = (d.groupby(CHAVES_GRUPO).agg(n=("user_id", "size"), soma_p=("p", "sum")).reset_index())
    g["bloco"] = pd.Categorical(g["bloco"], BLOCOS, ordered=True)
    g = g.sort_values(CHAVES_GRUPO).reset_index(drop=True)
    g["bloco"] = g["bloco"].astype(str)
    return g


def _margem_mes(plano, canal, c: dict) -> np.ndarray:
    return pl.receita_liquida_mensal(plano, canal, c) - c["custo_servir_mes"]


def meses_mensal(c: dict) -> float:
    H, k = int(c["horizonte_meses"]), c["churn_pos_retencao_k"]
    return (1 - (1 - k) ** H) / k if k > 0 else float(H)


def ganho_grupos(g: pd.DataFrame, c: dict, modo: str | None = None) -> pd.DataFrame:
    """Por grupo: valor de retenção, benefício com desafio e com cupom, custos e ganho (politica.ganho_contato somado).
    Em R, o 'desafio' é a mensagem por WhatsApp (uplift_whatsapp_R)."""
    modo = modo or c.get("modo_p", "nivel")
    g = g.copy()
    V = pl.valor_retencao(g["plano"].to_numpy(), pl.receita_liquida_mensal(g["plano"], g["canal"], c), c)
    p1, p2 = g.fila.eq("P1").to_numpy(), g.bloco.isin(["P2", "P2h"]).to_numpy()
    r, cs = g.bloco.isin(["Rm", "Ra"]).to_numpy(), g.bloco.isin(["Cm", "Ca"]).to_numpy()

    def benef(chave_p1):
        ch = np.where(p1, chave_p1, np.where(p2, "uplift_anual_ativo_desafio", ""))
        ef_abs = np.array([-c[k] if k else 0.0 for k in ch])
        ef_rel = np.array([pl.uplift_relativo(c, k) if k else 0.0 for k in ch])
        b = (ef_rel * g["soma_p"].to_numpy() if modo == "nivel" else ef_abs * g["n"].to_numpy()) * V
        b = np.where(r, c["uplift_whatsapp_R"] * g["n"].to_numpy() * V, b)
        return np.where(cs, c["uplift_cs"] * g["n"].to_numpy() * V, b)

    canal = np.where(r, c["custo_whatsapp"], np.where(cs, c["custo_cs"], c["custo_push"] + c["custo_email"]))
    g["valor_retencao"] = V
    g["beneficio_desafio"] = benef("uplift_mensal_desafio")
    g["beneficio_cupom"] = np.where(p1, benef("uplift_mensal_cupom"), np.nan)
    g["custo_contato"] = g["n"] * canal                                # caixa
    g["custo_fadiga"] = g["n"] * c.get("custo_fadiga_contato", 0.0)    # econômico [H]
    g["custo_cupom"] = g["n"] * c["resgate_r"] * c["custo_cupom_mensal"]
    g["ganho_desafio"] = g["beneficio_desafio"] - g["custo_contato"] - g["custo_fadiga"]
    g["ganho_cupom"] = g["beneficio_cupom"] - g["custo_contato"] - g["custo_fadiga"] - g["custo_cupom"]
    # oferta efetivamente feita (holdout não é contatado: ganho realizado 0)
    cup = g.bloco.eq("P1c")
    g["beneficio"] = np.where(cup, g["beneficio_cupom"], g["beneficio_desafio"])
    g["ganho_realizado"] = np.where(g.bloco.isin(["P1h", "P2h", "Q"]), 0.0,
                                    np.where(cup, g["ganho_cupom"], g["ganho_desafio"]))
    return g


def pnl(g: pd.DataFrame, c: dict, modo: str | None = None) -> dict:
    """Mesmo dicionário de politica.pnl: política, custo do aprendizado (E1, E2, holdout) e lucro realizado."""
    x = ganho_grupos(g, c, modo)
    b = x.bloco
    pol = float(x.loc[b.isin(["P1d", "P1c", "P1h", "P2", "P2h"]), "ganho_desafio"].sum() - c["genai_mes"])
    e1 = float((x.ganho_desafio - x.ganho_cupom)[b.eq("P1c")].sum())
    e2 = float(-x.loc[b.isin(["Rm", "Ra"]), "ganho_desafio"].sum())
    e3 = float(-x.loc[b.isin(["Cm", "Ca"]), "ganho_desafio"].sum())
    hold = float(x.loc[b.isin(["P1h", "P2h"]), "ganho_desafio"].sum())
    real = float(x["ganho_realizado"].sum() - c["genai_mes"])
    assert abs(real - (pol - e1 - e2 - e3 - hold)) < 1e-6 * max(1.0, abs(real))
    return {"lucro_politica_brl": pol,
            "custo_aprendizado_brl": {"E1_cupom": e1, "E2_whatsapp": e2, "E3_ligacao_cs": e3,
                                      "holdout_oportunidade": hold, "total": e1 + e2 + e3 + hold},
            "lucro_realizado_brl": real}


def dano_evitado(g: pd.DataFrame, c: dict) -> float:
    """Dano evitado por deixar quieto o P2 parado (bloco Q): efeito × n × margem do ciclo × (1 − religamento) × φ_dano
    (= politica: Σ uplift_anual_parado_qualquer × valor_dano)."""
    q = g[g.bloco.eq("Q")]
    marg = _margem_mes(q["plano"], q["canal"], c) * min(int(c["horizonte_meses"]), 12)
    return float(c["uplift_anual_parado_qualquer"] * c["persistencia_phi_dano"] * (1 - c["religamento_anual"])
                 * (q["n"].to_numpy() * marg).sum())


def lucro(g: pd.DataFrame, c: dict, modo: str | None = None) -> float:
    """Valor de uma onda (lucro realizado das mesmas decisões, com GenAI) = politica.reavaliar."""
    return pnl(g, c, modo)["lucro_realizado_brl"]


def por_linha(g: pd.DataFrame, c: dict) -> pd.DataFrame:
    """P&L da onda realizada por linha (contatados), com a GenAI numa linha própria."""
    x = ganho_grupos(g, c)
    nomes = {"P1d": "P1 · desafio", "P1c": "E1 · cupom no P1", "P2": "P2 ativo · desafio", "Rm": "E2 · WhatsApp em R",
             "Ra": "E2 · WhatsApp em R", "Cm": "E3 · ligação do CS em R", "Ca": "E3 · ligação do CS em R"}
    x = x[x.bloco.isin(CONTATADOS)].assign(linha=lambda d: d.bloco.map(nomes))
    x["custo_cupom_real"] = np.where(x.bloco.eq("P1c"), x.custo_cupom, 0.0)
    out = x.groupby("linha", sort=False).agg(n=("n", "sum"), beneficio=("beneficio", "sum"),
                                              custo_contato=("custo_contato", "sum"), custo_fadiga=("custo_fadiga", "sum"),
                                              custo_cupom=("custo_cupom_real", "sum"),
                                              lucro=("ganho_realizado", "sum")).reset_index()
    genai = pd.DataFrame([{"linha": "GenAI", "n": 0, "beneficio": 0.0, "custo_contato": c["genai_mes"],
                           "custo_fadiga": 0.0, "custo_cupom": 0.0, "lucro": -c["genai_mes"]}])
    return pd.concat([out, genai], ignore_index=True)


def pl_mensal(g: pd.DataFrame, c: dict) -> pd.DataFrame:
    """Fluxo de caixa da onda realizada por mês (1..23) e acumulado (convenção do docstring). Soma = lucro()."""
    x = ganho_grupos(g, c)
    x = x[x.bloco.isin(CONTATADOS)]
    H, k = int(c["horizonte_meses"]), c["churn_pos_retencao_k"]
    m = np.arange(1, MESES_CAIXA + 1)
    w_mensal = np.where(m <= H, (1 - k) ** (m - 1), 0.0) / meses_mensal(c)
    caixa = x.loc[x.plano == "mensal", "beneficio"].sum() * w_mensal
    an = x[x.plano == "anual"]
    marg = _margem_mes(an["plano"], an["canal"], c)
    liq = pl.receita_liquida_mensal(an["plano"], an["canal"], c) * 12      # anuidade líquida do canal
    unid = (an["beneficio"] / (12 * marg)).to_numpy()                      # retidos-equivalentes × φ(1 − rel)
    for mr, u, a in zip(an["mes_renov"], unid, liq):
        caixa = caixa + np.where(m == mr, u * a, 0.0) - np.where((m >= mr) & (m < mr + 12), u * c["custo_servir_mes"], 0.0)
    custo_fixo = x.custo_contato.sum() + x.custo_fadiga.sum() + c["genai_mes"]
    cupom = x.loc[x.bloco.eq("P1c"), "custo_cupom"].sum()
    caixa = caixa - np.where(m == 1, custo_fixo, 0.0) - np.where(m <= 3, cupom / 3, 0.0)
    return pd.DataFrame({"mes": m, "caixa": caixa, "acumulado": np.cumsum(caixa)})


def payback(g: pd.DataFrame, c: dict) -> int | None:
    """Primeiro mês com caixa acumulado ≥ 0 (None se não paga até o mês 23)."""
    pm = pl_mensal(g, c)
    ok = pm.loc[pm.acumulado >= -0.005, "mes"]
    return int(ok.iloc[0]) if len(ok) else None


def caixa_12m(g: pd.DataFrame, c: dict) -> float:
    """Caixa acumulado nos 12 primeiros meses (parte do valor da onda que cai no horizonte de 12 meses)."""
    return float(pl_mensal(g, c)["caixa"].iloc[:12].sum())


# =====================================================================================================================
# v2 (S10, após a Aula 7): conta canônica da política "um score, três cortes" (politica_v2.decidir_v2)
# =====================================================================================================================
# Unidade: UM CICLO DE 60 DIAS (decisão 100). Cada cliente elegível recebe o ciclo uma vez a cada 60 dias, casando com a
# janela do rótulo e do uplift; a operação roda metade da carteira por mês, então o REGIME MENSAL = ciclo ÷ 2
# (`regime_v2`). Mesma convenção de ganho da v1 (u × p × V − custos; p em nível [H]).
#
# Blocos v2:  D1 · P1 contatado com desafio      C1 · P1 contatado com cupom (E1-B)      D2 · P2 ativo contatado
#             R4 · R ativo no braço e-mail do E4 H1 · P1 elegível no holdout             H2 · P2 ativo elegível no holdout
#             Q  · P2 parado deixado quieto
# Colunas de grupo: canal_extra (nenhum | whatsapp | ligacao_cs), acima_t (P1 com score ≥ t*), plano, canal de cobrança
# e mês da renovação (anual). WhatsApp e CS: uplift zero no base [H]. R4: efeito ABSOLUTO de religamento × n × V.
#
# Linhas do P&L do ciclo: benefício incremental (só quem fica POR CAUSA do contato; V = φ × LTV)
#   − e-mail − WhatsApp − CS − cupom (r × R$ 35,91) − IA (2 meses: tokens + infraestrutura + reserva) = lucro de caixa;
#   − fadiga [H, econômico, NÃO é caixa] = lucro econômico (a base do ROI).
BLOCOS_V2 = {"D1": "P1 · desafio (cobertura)", "C1": "P1 · cupom (E1-B, acima de t*)",
             "D2": "P2 ativo · desafio (cobertura)", "R4": "R ativo · e-mail de religamento (E4)",
             "H1": "P1 elegível no holdout", "H2": "P2 ativo elegível no holdout",
             "Q": "P2 parado deixado quieto (não perturbe)"}
CHAVES_V2 = ["bloco", "canal_extra", "acima_t", "plano", "canal", "mes_renov"]
CONTATADOS_V2 = ["D1", "C1", "D2", "R4"]
MESES_CICLO = 2


def agregar_v2(cart: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """Carteira v2 (politica_v2.decidir_v2) agregada por bloco × canal extra × acima de t* × plano × canal × mês da
    renovação, com n e Σp. `base` traz canal_cobranca, plano e dias_ate_renovacao por user_id."""
    s = base.drop_duplicates("user_id").set_index("user_id")
    d = cart.copy()
    hold_el = d["holdout"] & d["ganho_desafio_brl"].fillna(-1).gt(0)
    pub = d["publico"]
    ct = d["acao"].eq("contatar")
    d["bloco"] = np.select(
        [d["acao"].eq("deixar quieto"), ct & d["oferta"].eq("cupom"), ct & pub.eq("R"), ct & pub.eq("P1"),
         ct & pub.eq("P2"), hold_el & pub.eq("P1"), hold_el & pub.eq("P2")], ["Q", "C1", "R4", "D1", "D2", "H1", "H2"], "")
    d = d[d["bloco"].ne("")].copy()
    d["plano"] = d["user_id"].map(s["plano"])
    d["canal"] = d["user_id"].map(s["canal_cobranca"])
    dias = d["user_id"].map(s["dias_ate_renovacao"]).astype(float)
    d["mes_renov"] = np.where(d["plano"].eq("anual"), np.clip(np.floor(dias.fillna(0) / DIAS_MES) + 1, 1, 12),
                              0).astype(int)
    d["p"] = np.nan_to_num(d["p_churn"].astype(float), nan=0.0)
    d["acima_t"] = d["acima_t_cupom"].astype(bool)
    assert d.loc[d.bloco.isin(["D1", "C1", "H1"]), "plano"].eq("mensal").all()
    assert d.loc[d.bloco.isin(["D2", "H2", "Q"]), "plano"].eq("anual").all()
    assert not d.loc[d.bloco.isin(["H1", "H2", "Q", "R4"]), "canal_extra"].ne("nenhum").any()
    g = d.groupby(CHAVES_V2).agg(n=("user_id", "size"), soma_p=("p", "sum")).reset_index()
    g["bloco"] = pd.Categorical(g["bloco"], list(BLOCOS_V2), ordered=True)
    g = g.sort_values(CHAVES_V2).reset_index(drop=True)
    g["bloco"] = g["bloco"].astype(str)
    return g


def custo_ia_mes(n_mensagens: float, c: dict, por_mensagem_usd: float, infra_usd_hora: float,
                 horas_mes: float = 730.0, inferencia_brl: float = 0.0, meses: int = 1) -> dict:
    """Custo de IA de `meses` meses: tokens (mensagens × US$/mensagem × câmbio, com o verificador incluído) + inferência
    do score (LightGBM: R$ 0) + infraestrutura (app/score no Space, US$/hora × horas × meses) + reserva até a linha de
    GenAI do orçamento (premissas.genai_mes × meses). O P&L usa a linha cheia (conservador)."""
    tokens = n_mensagens * por_mensagem_usd * c["cambio_brl_usd"]
    infra = infra_usd_hora * horas_mes * meses * c["cambio_brl_usd"]
    inf = inferencia_brl * meses
    calculado = tokens + infra + inf
    linha = max(float(c["genai_mes"]) * meses, calculado)
    return {"meses": meses, "n_mensagens": float(n_mensagens), "tokens_brl": float(tokens), "inferencia_score_brl": float(inf),
            "infraestrutura_brl": float(infra), "calculado_brl": float(calculado),
            "reserva_brl": float(linha - calculado), "total_brl": float(linha)}


def _uplifts_v2(c: dict) -> dict:
    return {"D1": pl.uplift_relativo(c, "uplift_mensal_desafio"), "H1": pl.uplift_relativo(c, "uplift_mensal_desafio"),
            "C1": pl.uplift_relativo(c, "uplift_mensal_cupom"), "D2": pl.uplift_relativo(c, "uplift_anual_ativo_desafio"),
            "H2": pl.uplift_relativo(c, "uplift_anual_ativo_desafio"), "Q": 0.0, "R4": 0.0}


def linhas_v2(g: pd.DataFrame, c: dict) -> pd.DataFrame:
    """Por grupo: valor de reter, benefício (com a oferta feita; holdout = contrafactual do desafio; R4 = efeito absoluto
    de religamento × n), benefício se a oferta fosse o cupom (P1 acima de t*), custos de e-mail, canal extra, cupom e
    fadiga. `fator_janela` (premissa opcional) escala os uplifts (sensibilidade 51 × 60 dias)."""
    x = g.copy()
    fj = c.get("fator_janela", 1.0)
    V = pl.valor_retencao(x["plano"].to_numpy(), pl.receita_liquida_mensal(x["plano"], x["canal"], c), c)
    u = x["bloco"].map(_uplifts_v2(c)).to_numpy(float) * fj
    r4 = x["bloco"].eq("R4").to_numpy()
    ct = x["bloco"].isin(CONTATADOS_V2).to_numpy()
    extra = x["canal_extra"].to_numpy()
    x["valor_retencao"] = V
    x["beneficio"] = np.where(r4, c.get("uplift_email_R", 0.0) * fj * x["n"] * V, u * x["soma_p"].to_numpy() * V)
    x["beneficio_cupom"] = np.where(x["bloco"].isin(["D1", "C1", "H1"]) & x["acima_t"],
                                    pl.uplift_relativo(c, "uplift_mensal_cupom") * fj * x["soma_p"] * V, np.nan)
    x["saidas_evitadas"] = np.where(r4, c.get("uplift_email_R", 0.0) * fj * x["n"], u * x["soma_p"])
    x["custo_email"] = np.where(ct, x["n"] * (c["custo_email"] + c["custo_push"]), 0.0)
    x["custo_whatsapp"] = np.where(extra == "whatsapp", x["n"] * c["custo_whatsapp"], 0.0)
    x["custo_cs"] = np.where(extra == "ligacao_cs", x["n"] * c["custo_cs"], 0.0)
    x["custo_cupom"] = np.where(x["bloco"].eq("C1"), x["n"] * c["resgate_r"] * c["custo_cupom_mensal"], 0.0)
    x["custo_fadiga"] = x["n"] * c.get("custo_fadiga_contato", 0.0) * (ct.astype(float) + (extra != "nenhum"))
    x["lucro"] = np.where(ct, x["beneficio"] - x["custo_email"] - x["custo_whatsapp"] - x["custo_cs"]
                          - x["custo_cupom"] - x["custo_fadiga"], 0.0)
    return x


def pnl_v2(g: pd.DataFrame, c: dict, ia_brl: float | None = None) -> dict:
    """P&L canônico de UM CICLO de 60 dias da política v2: ciclo realizado (com os testes), alvo (cupom em todo P1 acima
    de t*, sem os canais em teste nem o E4), custo do aprendizado e KPIs. Bases declaradas:
    ROI = lucro econômico ÷ custo total (caixa + fadiga); custo por retido = custo de CAIXA ÷ retidos persistentes."""
    ia = float(c["genai_mes"] * MESES_CICLO if ia_brl is None else ia_brl)
    x = linhas_v2(g, c)
    ct = x["bloco"].isin(CONTATADOS_V2)
    s = lambda col, m=ct: float(x.loc[m, col].sum())  # noqa: E731
    beneficio = s("beneficio")
    custos = {"email_push": s("custo_email"), "whatsapp": s("custo_whatsapp"), "ligacao_cs": s("custo_cs"),
              "cupom": s("custo_cupom"), "ia": ia}
    caixa = sum(custos.values())
    fadiga = s("custo_fadiga")
    lucro_caixa = beneficio - caixa
    lucro = lucro_caixa - fadiga
    assert abs(lucro - (s("lucro") - ia)) < 1e-6 * max(1.0, abs(lucro))
    fad = c.get("custo_fadiga_contato", 0.0)
    fj = c.get("fator_janela", 1.0)
    d1a = x["bloco"].eq("D1") & x["acima_t"]
    ganho_cup_extra = (x["beneficio_cupom"] - x["beneficio"]) - x["n"] * c["resgate_r"] * c["custo_cupom_mensal"]
    e1 = float(ganho_cup_extra[d1a].sum())
    e2 = float((x["custo_whatsapp"] + np.where(x["canal_extra"].eq("whatsapp"), x["n"] * fad, 0.0))[ct].sum())
    e3 = float((x["custo_cs"] + np.where(x["canal_extra"].eq("ligacao_cs"), x["n"] * fad, 0.0))[ct].sum())
    e4 = float(-x.loc[x["bloco"].eq("R4"), "lucro"].sum())
    alvo = lucro + e1 + e2 + e3 + e4
    hold = x["bloco"].isin(["H1", "H2"])
    custo_hold_el = x["n"] * (c["custo_email"] + c["custo_push"] + fad)
    hold_op = float((x["beneficio"] - custo_hold_el)[hold].sum())
    evit = s("saidas_evitadas")
    phi_a = c.get("persistencia_phi_anual", c["persistencia_phi"])
    retidos = float((x["saidas_evitadas"] * np.where(x["plano"].eq("anual"), phi_a, c["persistencia_phi"]))[ct].sum())
    n_ct = float(x.loc[ct, "n"].sum())
    return {
        "unidade": "um ciclo de 60 dias (carteira inteira); regime mensal = ciclo ÷ 2", "fator_janela": fj,
        "n_contatados": n_ct, "beneficio_incremental_brl": beneficio, "custos_caixa_brl": custos,
        "custo_caixa_total_brl": caixa, "custo_fadiga_brl": fadiga, "custo_total_brl": caixa + fadiga,
        "lucro_caixa_ciclo_brl": lucro_caixa, "lucro_ciclo_brl": lucro, "lucro_alvo_brl": alvo,
        "custo_aprendizado_brl": {"E1_braco_desafio_acima_t": e1, "E2_whatsapp": e2, "E3_ligacao_cs": e3,
                                  "E4_religamento_R": e4, "total": e1 + e2 + e3 + e4},
        "holdout_oportunidade_brl": hold_op,
        "saidas_evitadas_60d": evit, "retidos_persistentes": retidos,
        "saidas_sem_contato_60d": s("soma_p", ct & ~x["bloco"].eq("R4")),
        "beneficio_por_bloco_brl": {b: float(x.loc[x["bloco"].eq(b), "beneficio"].sum()) for b in CONTATADOS_V2},
        "custo_por_retido_caixa_brl": caixa / retidos if retidos > 0 else None,
        "custo_por_retido_total_brl": (caixa + fadiga) / retidos if retidos > 0 else None,
        "roi_lucro_sobre_custo_total": lucro / (caixa + fadiga) if caixa + fadiga > 0 else None,
        "bases": {"roi": "lucro econômico (com fadiga) ÷ custo total (caixa + fadiga)",
                  "custo_por_retido": "custo de caixa ÷ retidos persistentes (saídas evitadas × φ do plano)",
                  "lucro_caixa": "benefício − custos de caixa (sem fadiga): é o que o fluxo de caixa soma"},
    }


def regime_v2(pn: dict, meses_ciclo: int = MESES_CICLO) -> dict:
    """Visão mensal em regime: com a carteira em duas metades por mês e ciclos de 60 dias sobrepostos, cada mês carrega
    1/meses_ciclo de um ciclo (benefício, custos, contatos, retidos). ROI e custo por retido não mudam."""
    f = 1 / meses_ciclo
    out = {"fator": f, "regra": "mês em regime = ciclo de 60 dias ÷ 2 (metade da carteira por mês)",
           "beneficio_mes_brl": pn["beneficio_incremental_brl"] * f, "custo_caixa_mes_brl": pn["custo_caixa_total_brl"] * f,
           "custos_caixa_mes_brl": {k: v * f for k, v in pn["custos_caixa_brl"].items()},
           "custo_fadiga_mes_brl": pn["custo_fadiga_brl"] * f, "lucro_caixa_mes_brl": pn["lucro_caixa_ciclo_brl"] * f,
           "lucro_mes_brl": pn["lucro_ciclo_brl"] * f, "contatados_mes": pn["n_contatados"] * f,
           "saidas_evitadas_mes": pn["saidas_evitadas_60d"] * f, "retidos_persistentes_mes": pn["retidos_persistentes"] * f,
           "roi_lucro_sobre_custo_total": pn["roi_lucro_sobre_custo_total"],
           "custo_por_retido_caixa_brl": pn["custo_por_retido_caixa_brl"]}
    return out


def fluxo_caixa_v2(g: pd.DataFrame, c: dict, ia_brl: float | None = None) -> pd.DataFrame:
    """Fluxo de CAIXA de um ciclo por mês (1..23): mensal retido paga todo mês com decaimento (1 − k); anual retido
    paga a anuidade líquida no mês da renovação e custa o servir nos 12 meses seguintes; contato, canais e IA no mês 1;
    cupom em 3 parcelas. A fadiga [H] NÃO entra (não é caixa). Soma = lucro de caixa do ciclo."""
    ia = float(c["genai_mes"] * MESES_CICLO if ia_brl is None else ia_brl)
    x = linhas_v2(g, c)
    x = x[x["bloco"].isin(CONTATADOS_V2)]
    H, k = int(c["horizonte_meses"]), c["churn_pos_retencao_k"]
    m = np.arange(1, MESES_CAIXA + 1)
    w_mensal = np.where(m <= H, (1 - k) ** (m - 1), 0.0) / meses_mensal(c)
    caixa = x.loc[x["plano"].eq("mensal"), "beneficio"].sum() * w_mensal
    an = x[x["plano"].eq("anual")]
    marg = _margem_mes(an["plano"], an["canal"], c)
    liq = pl.receita_liquida_mensal(an["plano"], an["canal"], c) * 12
    unid = (an["beneficio"] / (12 * marg)).to_numpy()
    mr_an = np.where(an["bloco"].eq("R4"), np.maximum(an["mes_renov"], 1), an["mes_renov"])
    for mr, u_, a in zip(mr_an, unid, liq):
        caixa = caixa + np.where(m == mr, u_ * a, 0.0) - np.where((m >= mr) & (m < mr + 12), u_ * c["custo_servir_mes"], 0.0)
    fixo = float((x["custo_email"] + x["custo_whatsapp"] + x["custo_cs"]).sum()) + ia
    cupom = float(x["custo_cupom"].sum())
    caixa = caixa - np.where(m == 1, fixo, 0.0) - np.where(m <= 3, cupom / 3, 0.0)
    return pd.DataFrame({"mes": m, "caixa": caixa, "acumulado": np.cumsum(caixa)})


def payback_v2(g: pd.DataFrame, c: dict, ia_brl: float | None = None) -> int | None:
    """Payback DO CICLO: primeiro mês com o caixa acumulado de UM ciclo ≥ 0 (None se não paga até o mês 23). Não inclui
    implantação (dados, app, MLOps) nem custo fixo do time: não é o payback do projeto."""
    f = fluxo_caixa_v2(g, c, ia_brl)
    ok = f.loc[f["acumulado"] >= -0.005, "mes"]
    return int(ok.iloc[0]) if len(ok) else None


def cenario_reversao(premissas: dict, nome: str, extra: dict | None = None) -> dict:
    """Cenário que muda SÓ a reversão (uplifts da campanha no limite do IC95% ou no ponto); o resto fica no base.
    O cupom é desafio + diferença cupom − desafio (o IC da diferença). `extra` = {premissa: {cenário: valor}} para
    efeitos fora de premissas.json (ex.: religamento do R por e-mail) e premissas v2 fixas (ex.: φ do anual)."""
    c = pl.cenario(premissas, "base", uplift_mensal_desafio=nome, uplift_anual_ativo_desafio=nome,
                   uplift_cupom_menos_desafio_mensal=nome)
    c["uplift_mensal_cupom"] = c["uplift_mensal_desafio"] + c["uplift_cupom_menos_desafio_mensal"]
    for k, v in (extra or {}).items():
        c[k] = v[nome] if isinstance(v, dict) else v
    return c


def payback_projeto(caixa_ciclo, implantacao_brl: float = 0.0, custo_mensal_extra_brl: float = 0.0,
                    meses: int = 36, meses_ciclo: int = MESES_CICLO) -> dict:
    """Payback DO PROJETO em regime: todo mês começa meio ciclo (metade da carteira), e cada meio ciclo gera o caixa de
    `caixa_ciclo` (fluxo de um ciclo inteiro por mês 1..n) ÷ meses_ciclo. Subtrai a implantação no mês 0 e um custo fixo
    mensal (revisão humana, MLOps). Devolve o primeiro mês com caixa acumulado ≥ 0 e a série."""
    f = np.asarray(caixa_ciclo, float) / meses_ciclo
    m = np.arange(1, meses + 1)
    mensal = np.array([f[:min(k, len(f))].sum() for k in m])  # mês k: meios ciclos iniciados nos meses 1..k
    liquido = mensal - custo_mensal_extra_brl
    acum = np.cumsum(liquido) - implantacao_brl
    ok = np.where(acum >= -0.005)[0]
    return {"payback_meses": int(m[ok[0]]) if len(ok) else None, "caixa_mensal_brl": liquido.tolist(),
            "acumulado_brl": acum.tolist(), "implantacao_brl": float(implantacao_brl),
            "custo_mensal_extra_brl": float(custo_mensal_extra_brl)}
