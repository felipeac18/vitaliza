"""Leitura da campanha de retenção de 10/08/2026 (experimento sorteado em 4 grupos).

Funções reutilizáveis:
- base_campanha(): 1 linha por sorteado, com estado em 10/08 (plano, renovação, canal), uso jun–jul e desfechos.
- efeito(): diferença de proporções tratamento − controle, IC95% (Wald, variâncias separadas) e teste z
  (variância combinada sob H0).
- srm(): teste qui-quadrado de Sample Ratio Mismatch.
- holm(): correção de Holm–Bonferroni para uma família de p-valores.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from . import asof, io

D_CAMPANHA = pd.Timestamp("2026-08-10")
FIM_JANELA = pd.Timestamp("2026-09-30 23:59:59")
MESES_PRE = ["2026-06", "2026-07"]
BRACOS = ["desafio", "cupom", "conteudo"]

# Receita líquida por canal (enunciado, seção 03) e custo de servir
TAXA_CANAL = {"app_store": 0.15, "google_play": 0.15, "web_cartao": 0.035, "web_pix": 0.0099}
PRECO = {"mensal": 39.90, "anual": 299.90}
CUSTO_SERVIR_MES = 4.20
CUSTO_OFERTA = {"mensal": 35.91, "anual": 25.00}  # 30% x 3 meses ; 1 mês grátis
CUSTO_EMAIL = 0.01


def base_campanha() -> pd.DataFrame:
    """Sorteados + estado em 10/08 + uso pré + desfechos na janela 10/08–30/09 (BRT)."""
    c = io.campanha()
    s = asof.status_em(D_CAMPANHA)
    cols = ["user_id", "plano", "renovacao_ligada", "canal_cobranca", "inicio", "data_fim"]
    d = c.merge(s[cols], on="user_id", how="left")
    # Quem começou a assinar no próprio dia 10/08 (inicio = 10/08 00:00) não passa em inicio < D;
    # foi sorteado mesmo assim. Estado = o da assinatura recém-criada (renovação ligada).
    novos = d["plano"].isna()
    a = io.assinaturas().drop_duplicates("user_id", keep="last").set_index("user_id")
    for col, src in [("plano", "plano_atual"), ("canal_cobranca", "canal_cobranca"),
                     ("inicio", "inicio"), ("data_fim", "data_fim")]:
        d.loc[novos, col] = d.loc[novos, "user_id"].map(a[src])
    d.loc[novos, "renovacao_ligada"] = True
    d["renovacao_ligada"] = d["renovacao_ligada"].astype(bool)
    d["novo_no_dia"] = novos
    d["data_fim"] = pd.to_datetime(d["data_fim"])

    u = io.uso_mensal()
    u = u[u["mes"].isin(pd.PeriodIndex(MESES_PRE, freq="M"))].groupby("user_id")["atividades"].sum()
    d["treinos_jun_jul"] = d["user_id"].map(u).fillna(0).astype(int)  # linha ausente = 0 treinos
    d["uso"] = np.where(d["treinos_jun_jul"].eq(0), "parado", "ativo")

    e = io.eventos()
    w = e[(e["data_hora"] >= D_CAMPANHA) & (e["data_hora"] <= FIM_JANELA)]
    desl = set(w.loc[w["evento"] == "renovacao_automatica_desligada", "user_id"])
    rel = set(w.loc[w["evento"] == "renovacao_automatica_religada", "user_id"])
    d["saiu"] = d["data_fim"].notna() & d["data_fim"].between(D_CAMPANHA, FIM_JANELA)
    d["desligou"] = d["user_id"].isin(desl)
    d["desligou_ou_saiu"] = d["desligou"] | d["saiu"]
    d["religou"] = d["user_id"].isin(rel)
    d["receita_liquida_mes"] = np.where(
        d["plano"].eq("mensal"), PRECO["mensal"], PRECO["anual"] / 12) * (1 - d["canal_cobranca"].map(TAXA_CANAL))
    return d


def efeito(y_t, y_c) -> dict:
    """Diferença de proporções (t − c). IC95% Wald não combinado; z com proporção combinada (H0: igual)."""
    y_t, y_c = np.asarray(y_t, float), np.asarray(y_c, float)
    n1, n0 = len(y_t), len(y_c)
    p1, p0 = y_t.mean(), y_c.mean()
    diff = p1 - p0
    se = np.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    pp = (y_t.sum() + y_c.sum()) / (n1 + n0)
    se0 = np.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n0))
    z = diff / se0 if se0 > 0 else np.nan
    p = 2 * stats.norm.sf(abs(z))
    return {"n_t": n1, "n_c": n0, "p_t": p1, "p_c": p0, "efeito": diff,
            "ic_lo": diff - 1.96 * se, "ic_hi": diff + 1.96 * se, "z": z, "p": p}


def srm(contagens) -> dict:
    """Qui-quadrado contra alocação igual entre os grupos."""
    obs = np.asarray(list(contagens), float)
    chi2, p = stats.chisquare(obs)
    return {"chi2": chi2, "gl": len(obs) - 1, "p": p}


def holm(p) -> np.ndarray:
    """p-valores ajustados por Holm (step-down), monotônicos e limitados a 1."""
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p)
    adj = np.empty(m)
    run = 0.0
    for i, k in enumerate(o):
        run = max(run, (m - i) * p[k])
        adj[k] = min(1.0, run)
    return adj
