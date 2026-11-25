"""Re-score ao vivo com o LightGBM de produção (árvores em texto + calibração de Platt)."""
import numpy as np


def criar_rescore(DATA, MOD):
    """Carrega o booster de `data/lgbm.txt` e devolve a função `rescore(linha, dias_ult, posts, conexoes)`."""
    import lightgbm as lgb

    BST = lgb.Booster(model_str=(DATA / "lgbm.txt").read_text(encoding="utf-8"))

    def rescore(linha, dias_ult=None, posts=None, conexoes=None):
        """Re-pontua o cliente com o modelo de produção (árvores + Platt), mudando só as variáveis dos controles.
        A média de 3 meses e a tendência acompanham a mudança do último mês."""
        x = {v: float(linha[f"m_{v}"]) for v in MOD["vars"]}
        if dias_ult is not None:
            _ult0 = float(linha.get("dias_ult_mes_taxa") or 0)
            _media0 = float(linha.get("dias_ativos_mes") or 0)
            _meses = max(float(linha.get("meses_assinante_3m") or 3), 1.0)
            _media = max(_media0 + (dias_ult - _ult0) / _meses, 0)
            x["x_dias_ult_mes_taxa"] = np.log1p(dias_ult)
            x["x_dias_ativos_mes"] = np.log1p(_media)
            x["x_tendencia"] = float(np.log((dias_ult + 1) / (_media + 1)))
        if posts is not None:
            x["x_posts_3m"] = np.log1p(posts)
        if conexoes is not None:
            x["x_conexoes"] = np.log1p(conexoes)
        X = np.array([[x[v] for v in MOD["vars"]]])
        s = float(np.clip(BST.predict(X)[0], 1e-6, 1 - 1e-6))
        p = 1 / (1 + np.exp(MOD["platt_a"] * np.log(s / (1 - s)) + MOD["platt_b"]))
        return float(p), dict(zip(MOD["vars"], BST.predict(X, pred_contrib=True)[0][:-1]))
    return rescore
