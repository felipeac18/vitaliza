"""Status de cada assinatura numa data D, reconstruído a partir dos eventos (sem olhar o futuro).

Regra de ativo (bate com o enunciado): inicio < D <= data_fim (ou sem data_fim), sem canal interno.
Renovação automática em D: último evento entre desligar/religar/renovação/início com data_hora (BRT) < D;
sem evento = ligada.
Plano em D: plano do último evento com plano preenchido antes de D; sem evento = plano_atual.
"""
from __future__ import annotations

import pandas as pd

from . import io

# Uma cobrança de renovação depois de um "desligada" prova que a renovação estava ligada (eventos de loja
# chegam fora de ordem); por isso renovacao e assinatura_iniciada também contam como "ligada".
TOGGLE = {"renovacao_automatica_desligada": False, "renovacao_automatica_religada": True,
          "renovacao": True, "assinatura_iniciada": True}


def ativos_em(D) -> pd.DataFrame:
    D = pd.Timestamp(D)
    a = io.assinaturas()
    m = (a["inicio"] < D) & (a["data_fim"].isna() | (a["data_fim"] >= D))
    return a.loc[m].copy()


def churn_mensal(inicio="2025-01", fim="2026-09") -> pd.DataFrame:
    a = io.assinaturas()
    rows = []
    for m in pd.period_range(inicio, fim, freq="M"):
        D, N = m.start_time, (m + 1).start_time
        act = (a["inicio"] < D) & (a["data_fim"].isna() | (a["data_fim"] >= D))
        lost = act & a["data_fim"].notna() & (a["data_fim"] < N)
        rows.append({"mes": str(m), "ativos": int(act.sum()), "perdas": int(lost.sum()),
                     "churn": lost.sum() / act.sum()})
    return pd.DataFrame(rows)


def status_em(D) -> pd.DataFrame:
    """Uma linha por assinatura ativa em D: plano, canal, renovacao_ligada, publico e próxima renovação."""
    D = pd.Timestamp(D)
    s = ativos_em(D)
    e = io.eventos()
    e = e[(e["data_hora"] < D) & e["user_id"].isin(s["user_id"])]
    t = e[e["evento"].isin(TOGGLE)]
    last_t = t.groupby("user_id").tail(1).set_index("user_id")["evento"].map(TOGGLE)
    s["renovacao_ligada"] = s["user_id"].map(last_t).fillna(True).astype(bool)
    pl = e[e["plano"].notna()].groupby("user_id").tail(1).set_index("user_id")["plano"]
    s["plano"] = s["user_id"].map(pl).fillna(s["plano_atual"])
    s["publico"] = "R"
    s.loc[s["renovacao_ligada"] & s["plano"].eq("mensal"), "publico"] = "P1"
    s.loc[s["renovacao_ligada"] & s["plano"].eq("anual"), "publico"] = "P2"
    # próxima renovação do anual: aniversário do início depois de D
    anos = (D.year - s["inicio"].dt.year)
    prox = s["inicio"] + pd.to_timedelta(0, "D")
    prox = pd.to_datetime({"year": s["inicio"].dt.year + anos, "month": s["inicio"].dt.month,
                           "day": s["inicio"].dt.day.clip(upper=28).where(~((s["inicio"].dt.month == 2) & (s["inicio"].dt.day == 29)), 28)
                           .where(s["inicio"].dt.month == 2, s["inicio"].dt.day)})
    prox = prox.where(prox >= D, prox + pd.DateOffset(years=1))
    s["prox_renovacao_anual"] = prox.where(s["plano"].eq("anual"))
    s["tempo_casa_meses"] = (D - s["inicio"]).dt.days / 30.44
    s["corte"] = D
    return s.reset_index(drop=True)
