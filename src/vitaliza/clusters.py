"""K-means de comportamento, árvore explicativa e validação das personas por churn e por resposta à campanha.

Desfechos (plano elevado, item 1.4):
- mensal: saiu (data_fim) na janela;
- anual: desligou a renovação automática OU saiu na janela (o anual só expira na renovação).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

from . import features as F
from . import io

SEED = 42


def ajustar(f: pd.DataFrame, ks=(3, 4, 5, 6, 7, 8), vars=F.KMEANS_VARS, amostra_sil=6000):
    """Ajusta scaler + k-means para cada k. Retorna dict com X padronizado, scaler, fill e modelos/silhuetas."""
    X, fill = F.matriz(f, vars)
    sc = StandardScaler().fit(X)
    Z = sc.transform(X)
    rng = np.random.RandomState(SEED)
    idx = rng.choice(len(Z), size=min(amostra_sil, len(Z)), replace=False)
    out = {"Z": Z, "scaler": sc, "fill": fill, "vars": list(vars), "modelos": {}, "silhueta": {}}
    for k in ks:
        km = KMeans(n_clusters=k, random_state=SEED, n_init=20).fit(Z)
        out["modelos"][k] = km
        out["silhueta"][k] = float(silhouette_score(Z[idx], km.labels_[idx]))
    return out


def aplicar(f: pd.DataFrame, fit: dict, km: KMeans) -> np.ndarray:
    """Mesmo scaler, mesmo preenchimento e mesmos centróides da coorte de ajuste."""
    X, _ = F.matriz(f, fit["vars"], fill=fit["fill"])
    return km.predict(fit["scaler"].transform(X))


def estabilidade(Z: np.ndarray, k: int, n_sementes=10, n_boot=20, frac=0.8, n_init=20) -> dict:
    """Estabilidade do k-means em k.
    - sementes: ajusta com `n_sementes` random_state diferentes (mesmo n_init) e tira o ARI médio entre todos os pares;
    - bootstrap: `n_boot` subamostras de `frac` da coorte (sem reposição), ajusta e compara com o ajuste cheio
      (random_state = SEED) nas linhas comuns (ARI)."""
    cheio = KMeans(n_clusters=k, random_state=SEED, n_init=n_init).fit(Z).labels_
    labs = [KMeans(n_clusters=k, random_state=s, n_init=n_init).fit(Z).labels_ for s in range(n_sementes)]
    ari_sem = [adjusted_rand_score(labs[i], labs[j]) for i in range(n_sementes) for j in range(i + 1, n_sementes)]
    rng = np.random.RandomState(SEED)
    ari_boot = []
    for b in range(n_boot):
        ix = rng.choice(len(Z), size=int(frac * len(Z)), replace=False)
        lb = KMeans(n_clusters=k, random_state=SEED + 1 + b, n_init=n_init).fit(Z[ix]).labels_
        ari_boot.append(adjusted_rand_score(cheio[ix], lb))
    return {"ari_sementes_media": float(np.mean(ari_sem)), "ari_sementes_min": float(np.min(ari_sem)),
            "ari_boot_media": float(np.mean(ari_boot)), "ari_boot_p10": float(np.percentile(ari_boot, 10)),
            "ari_boot_min": float(np.min(ari_boot))}


def fundir_ward(centros: np.ndarray, n_grupos=4) -> tuple[np.ndarray, np.ndarray]:
    """Aglomeração hierárquica (Ward) dos centróides padronizados. Só comportamento: nada de churn/campanha.
    Retorna (rótulo 0..n_grupos-1 por centróide, matriz de ligação)."""
    L = linkage(centros, method="ward")
    return fcluster(L, t=n_grupos, criterion="maxclust") - 1, L


def _x_arvore(f, vars):
    X, _ = F.matriz(f, vars)
    for c in F.LOG_VARS:  # regras na escala original: desfaz o log1p
        if c in X:
            X[c] = np.expm1(X[c])
    return X


def arvore(f: pd.DataFrame, y, vars, max_depth=3, nomes=None):
    """Árvore rasa sobre as features em escala original (regras legíveis). Retorna (modelo, acurácia, texto)."""
    X = _x_arvore(f, vars)
    t = DecisionTreeClassifier(max_depth=max_depth, random_state=SEED, min_samples_leaf=50).fit(X, y)
    acc = float((t.predict(X) == np.asarray(y)).mean())
    txt = export_text(t, feature_names=[F.ROTULO.get(v, v) for v in vars], decimals=2,
                      class_names=nomes)
    return t, acc, txt


def arvore_validacao(f: pd.DataFrame, y, vars, max_depth=3, test_size=0.3, cv=5) -> dict:
    """Acurácia da árvore rasa: treino (ajuste cheio), holdout estratificado e validação cruzada estratificada."""
    X, y = _x_arvore(f, vars), np.asarray(y)
    mk = lambda: DecisionTreeClassifier(max_depth=max_depth, random_state=SEED, min_samples_leaf=50)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=test_size, stratify=y, random_state=SEED)
    t = mk().fit(Xtr, ytr)
    cvs = cross_val_score(mk(), X, y, cv=StratifiedKFold(cv, shuffle=True, random_state=SEED))
    return {"acuracia_treino_cheio": float((mk().fit(X, y).predict(X) == y).mean()),
            "acuracia_treino_70": float((t.predict(Xtr) == ytr).mean()),
            "acuracia_holdout_30": float((t.predict(Xte) == yte).mean()), "n_holdout": int(len(yte)),
            "cv5_media": float(cvs.mean()), "cv5_dp": float(cvs.std()), "cv5_folds": [float(v) for v in cvs]}


def desfecho(s: pd.DataFrame, ini, fim) -> pd.Series:
    """1 se, entre ini (inclusive) e fim (exclusivo): mensal saiu; anual desligou a renovação ou saiu.
    `s` precisa de user_id e plano (plano no corte)."""
    ini, fim = pd.Timestamp(ini), pd.Timestamp(fim)
    a = io.assinaturas()
    a = a[a["user_id"].isin(s["user_id"])]
    saiu_ids = set(a.loc[a["data_fim"].notna() & (a["data_fim"] >= ini) & (a["data_fim"] < fim), "user_id"])
    e = io.eventos()
    desl_ids = set(e.loc[(e["evento"] == "renovacao_automatica_desligada") & (e["data_hora"] >= ini)
                         & (e["data_hora"] < fim), "user_id"])
    saiu = s["user_id"].isin(saiu_ids)
    desl = s["user_id"].isin(desl_ids)
    return (saiu | (s["plano"].eq("anual") & desl)).astype(int)


def diff_ic(y1: pd.Series, y0: pd.Series, z=1.96) -> dict:
    """Diferença de proporções (braço − controle) em p.p., IC95% de Wald."""
    n1, n0 = len(y1), len(y0)
    p1, p0 = y1.mean() if n1 else np.nan, y0.mean() if n0 else np.nan
    se = np.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0) if n1 and n0 else np.nan
    d = p1 - p0
    return {"n_braco": n1, "n_controle": n0, "taxa_braco": p1, "taxa_controle": p0,
            "dif_pp": d * 100, "ic_lo_pp": (d - z * se) * 100, "ic_hi_pp": (d + z * se) * 100,
            "z": d / se if se and se > 0 else np.nan}


def efeitos_campanha(df: pd.DataFrame, por=("persona", "plano"), y="y_camp", grupo="grupo") -> pd.DataFrame:
    """Para cada célula `por`, efeito de cada braço vs. controle."""
    rows = []
    for chave, g in df.groupby(list(por)):
        ctrl = g.loc[g[grupo] == "controle", y]
        for braco in ["conteudo", "desafio", "cupom", "qualquer"]:
            yb = g.loc[g[grupo] != "controle", y] if braco == "qualquer" else g.loc[g[grupo] == braco, y]
            r = dict(zip(por, chave if isinstance(chave, tuple) else (chave,)))
            r.update({"braco": braco, **diff_ic(yb, ctrl)})
            rows.append(r)
    return pd.DataFrame(rows)
