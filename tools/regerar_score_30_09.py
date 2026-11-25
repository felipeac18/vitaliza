"""Regera `outputs/cache/score_30_09.parquet` e `features_30_09.parquet` SEM retreinar (decisões 94 e 107).

Usa o modelo gravado em `modelo_final.pkl` (desde a decisão 107, a v2 sem a variável de lesão).

Reproduz a seção 6 do notebook 11 com o modelo de produção já gravado (`modelo_final.pkl`: LightGBM do backtest +
Platt de produção): base de 30/09 (corte 01/10, só dado anterior), persona do notebook 04 (`personas_0930.parquet`),
p de 60 dias, top-3 SHAP e receita líquida. Confere que o p é idêntico ao da carteira v1 (`carteira_30_09.parquet`).
Uso: PYTHONPATH=src python tools/regerar_score_30_09.py
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vitaliza import heatmaps as H, modelo as M, treino_final as T  # noqa: E402

CACHE = T.io.REPO / "outputs" / "cache"
COLS = ["user_id", "assinatura_id", "publico", "plano", "canal_cobranca", "p_churn", "persona", "zero_treino_2m",
        "dias_ate_renovacao", "tempo_casa_meses", "dias_ativos_mes", "tendencia", "evento_futuro", "dias_ate_evento",
        "lesao_posts_90d"] + [f"{p}{j}" for j in (1, 2, 3) for p in ("fator", "valor", "direcao")] + \
       [f"fator{j}_var" for j in (1, 2, 3)] + [f"shap{j}" for j in (1, 2, 3)] + ["valor_mensal_brl"]


def main():
    with open(CACHE / "modelo_final.pkl", "rb") as fh:
        prod = pickle.load(fh)
    assert isinstance(prod, T.ModeloProducao)
    bs = T.base_score()
    assert bs["user_id"].is_unique and len(bs) == 14753
    bs["persona"] = bs["user_id"].map(pd.read_parquet(CACHE / "personas_0930.parquet").set_index("user_id")["persona"])
    risco = bs["publico"].isin(M.PUBLICOS_RISCO).values
    bs["p_churn"] = np.nan
    bs.loc[risco, "p_churn"] = prod.predict_controle(bs[risco])
    bs = bs.join(prod.shap_top(bs[risco]))
    bs["valor_mensal_brl"] = T.valor_mensal_brl(bs["plano"], bs["canal_cobranca"])
    if list(prod.vars) == list(M.VARS_MODELO):  # só o modelo v1 reproduz o p da carteira v1
        ref = pd.read_parquet(CACHE / "carteira_30_09.parquet").set_index("user_id")["p_churn"]
        assert np.allclose(bs.loc[risco, "p_churn"].values, ref.loc[bs.loc[risco, "user_id"]].values), "p ≠ carteira v1"
    score = bs[COLS].copy()
    score.to_parquet(CACHE / "score_30_09.parquet", index=False)
    xall = prod.matriz_controle(bs)
    feats = pd.concat([bs[["user_id", "assinatura_id", "publico", "plano", "canal_cobranca", "persona"] + M.LEGIVEIS
                          + M.LEGIVEIS_TEXTO + H.VARS].reset_index(drop=True),
                       xall.add_prefix("m_").reset_index(drop=True)], axis=1)
    feats.to_parquet(CACHE / "features_30_09.parquet", index=False)
    print("ok", len(score), score["publico"].value_counts().to_dict())


if __name__ == "__main__":
    main()
