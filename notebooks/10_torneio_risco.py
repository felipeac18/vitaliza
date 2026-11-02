# %% [markdown]
# # 10 · Torneio de motores de decisão: quem estima melhor o risco de churn (decisão 31)
# Arena = teste fora do tempo do notebook 08 (coorte de 31/07, braço controle, P1 e P2), amostra estratificada de
# 2.000 clientes. Concorrentes: LightGBM calibrado (base), Jev (Decisions API, `noul` = probabilidade calibrada
# nativa), GPT-6 Luna, Gemini 3.1 Flash Lite e Claude Haiku 5.5 com a mesma ficha tipada.
#
# - Os LLMs recebem a taxa-base média do público **nos cortes de treino** (mesma informação que o LightGBM teve) e
#   nada posterior ao corte; braço da campanha e persona ficam fora.
# - Métricas ponderadas por `peso_ipw × peso_amostra` (a amostra é estratificada pelo rótulo).
# - Três leituras por motor: **crua**, **recalibrada** (Platt com validação cruzada em 2 dobras, para comparar
#   ordenação sem punir o nível) e **empilhada com o LightGBM** (logística em logit(p_lgbm) e logit(p_motor), 2 dobras).
# - Decisão provisória por AUC; o lucro da política π dos 5 motores entra no ponto 2 com estas mesmas probabilidades.
# - Os LLMs são **zero-shot** (sem exemplos rotulados): o teste mede LLM zero-shot × ML treinado, não "LLM × ML" em geral.

# %%
import sys; sys.path.insert(0, "../src")
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from vitaliza import io, llm, torneio, viz

CACHE = io.REPO / "outputs" / "cache"
MOTORES = ["jev", "gpt", "gemini", "haiku"]
N_BASE = 14_753  # ativos em 30/09 (results.base.ativos_30_09): base da projeção de custo diário
CAMBIO = 5.50
SEMENTE = 42
B = 1000  # reamostragens bootstrap

arena = pd.read_parquet(CACHE / "arena_teste.parquet")
dic = json.loads((CACHE / "arena_dicionario.json").read_text(encoding="utf-8"))
dicionario = {v["coluna_legivel"]: v["descricao"] for v in dic["features"].values() if v.get("coluna_legivel")}
dicionario["canal_cobranca"] = "Canal de cobrança"
bt = json.loads((io.REPO / "outputs" / "results" / "backtest.json").read_text(encoding="utf-8"))
taxa_treino = {p: float(np.mean([bt["taxa_rotulo_por_corte"][c][p] for c in bt["cortes_treino"]])) for p in ("P1", "P2")}
taxa_treino

# %% [markdown]
# ## Rodar os motores (com cache; teto de US$ 2 na tarefa)

# %%
resp = torneio.rodar(arena, dicionario, taxa_treino, motores=MOTORES)
resp.groupby("motor").agg(n=("user_id", "size"), erros=("erro", lambda s: s.notna().sum()),
                          custo_usd=("custo_usd", "sum"), lat_p50=("latencia_s", "median"))

# %%
am = arena[arena.amostra_arena].copy()
am["w"] = am.peso_ipw * am.peso_amostra
for m in MOTORES:
    am[f"p_{m}"] = am.user_id.map(resp[resp.motor == m].set_index("user_id")["p"])
am["p_lgbm_"] = am.p_lgbm
cobertura = {m: float(am[f"p_{m}"].notna().mean()) for m in MOTORES}
cobertura

# %% [markdown]
# ## Placar de risco
# Falha de resposta (sem probabilidade) recebe a taxa-base do treino: o erro conta contra o motor.

# %%
def _logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))

def _cv_prob(X, y, w):
    out = np.zeros(len(y))
    for tr, te in StratifiedKFold(2, shuffle=True, random_state=SEMENTE).split(X, y):
        out[te] = LogisticRegression().fit(X[tr], y[tr], sample_weight=w[tr]).predict_proba(X[te])[:, 1]
    return out

y, w = am.rotulo.to_numpy(), am.w.to_numpy()
base_p = am.publico.map(taxa_treino).to_numpy()
probs = {"lgbm": am.p_lgbm.to_numpy()}
for m in MOTORES:
    probs[m] = am[f"p_{m}"].fillna(pd.Series(base_p, index=am.index)).to_numpy()

def _metr(p):
    return {"auc": roc_auc_score(y, p, sample_weight=w), "brier": float(np.average((p - y) ** 2, weights=w)),
            "p_media": float(np.average(p, weights=w))}

linhas, empilhado = [], {}
for m, p in probs.items():
    rec = _cv_prob(_logit(p)[:, None], y, w)
    r = {"motor": m, **{f"{k}_cru": v for k, v in _metr(p).items()}, "brier_recal": _metr(rec)["brier"]}
    if m != "lgbm":
        st = _cv_prob(np.c_[_logit(probs["lgbm"]), _logit(p)], y, w)
        empilhado[m] = st
        r["auc_empilhado_lgbm"] = _metr(st)["auc"]
    linhas.append(r)
placar = pd.DataFrame(linhas).set_index("motor")
placar["taxa_obs"] = float(np.average(y, weights=w))
placar.round(4)

# %% [markdown]
# ## IC por bootstrap: diferença de AUC contra o LightGBM (cru e empilhado)

# %%
rng = np.random.default_rng(SEMENTE)
idx = [rng.integers(0, len(y), len(y)) for _ in range(B)]

def _ic_dif(pa, pb):
    d = []
    for i in idx:
        if y[i].min() == y[i].max():
            continue
        d.append(roc_auc_score(y[i], pa[i], sample_weight=w[i]) - roc_auc_score(y[i], pb[i], sample_weight=w[i]))
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]

ic = {}
for m in MOTORES:
    ic[m] = {"dif_auc_vs_lgbm": float(placar.loc[m, "auc_cru"] - placar.loc["lgbm", "auc_cru"]),
             "ic_dif_auc_vs_lgbm": _ic_dif(probs[m], probs["lgbm"]),
             "ganho_empilhado": float(placar.loc[m, "auc_empilhado_lgbm"] - placar.loc["lgbm", "auc_cru"]),
             "ic_ganho_empilhado": _ic_dif(empilhado[m], probs["lgbm"])}
pd.DataFrame(ic).T.round(4)

# %% [markdown]
# ## Custo e velocidade em escala
# Custo por mil decisões a partir do `usage.cost` real de cada chamada; projeção = re-score diário da base de 30/09.
# O LightGBM roda local: custo de API zero e latência desprezível.

# %%
custo = resp.groupby("motor").agg(usd_por_mil=("custo_usd", lambda s: s.mean() * 1000),
                                  lat_p50_s=("latencia_s", "median"), lat_p95_s=("latencia_s", lambda s: s.quantile(.95)))
custo.loc["lgbm"] = [0.0, np.nan, np.nan]
custo["brl_por_dia_base"] = custo.usd_por_mil * N_BASE / 1000 * CAMBIO
custo["brl_por_ano_base_diario"] = custo.brl_por_dia_base * 365
custo.round(4)

# %%
placar_final = placar.join(custo).join(pd.DataFrame(ic).T)
viz.record("torneio_risco", {
    "arena_n": int(len(am)), "ponderacao": "peso_ipw × peso_amostra", "taxa_treino_dada_aos_llms": taxa_treino,
    "taxa_observada_ipw": float(np.average(y, weights=w)), "cobertura_respostas": cobertura,
    "modelos": {m: llm.MODELOS.get(m, llm.JEV) for m in MOTORES},
    "placar": {m: {k: (v if isinstance(v, list) else (None if pd.isna(v) else round(float(v), 5)))
                   for k, v in r.items()} for m, r in placar_final.iterrows()},
    "n_base_projecao": N_BASE, "cambio_brl_usd": CAMBIO, "bootstrap_B": B,
    "nota": "LLMs com a mesma ficha tipada do LightGBM; recalibrado e empilhado por validação cruzada em 2 dobras",
})
viz.merge_results()
placar_final.round(4)
