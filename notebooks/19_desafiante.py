# %% [markdown]
# # 19 · Desafiante: tickets de suporte e ajuste temporal valem a troca do modelo?
# **S10 · tarefa 1.1c (time-box).** Regra pré-registrada no contrato (versão 2): o desafiante só substitui o modelo
# de produção se o ganho de **lucro da política v2** agregado nas três dobras tiver IC95% acima de zero **e** o AUC
# agregado não piorar. AUC sozinho não decide.
#
# **O desafiante (um só):** o mesmo LightGBM com três variáveis novas dos tickets de suporte (total, "cancelamento" e
# "cobrança" nos 90 dias antes do corte, pela categoria do atendente) e o número de árvores escolhido por parada
# antecipada numa validação temporal interna (o último corte de treino de cada dobra). Status e data de resolução do
# ticket ficam de fora: são posteriores à abertura.

# %%
import sys; sys.path.insert(0, "../src")
import json
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from lightgbm import early_stopping
from sklearn.metrics import roc_auc_score
from vitaliza import io, modelo as M, politica as pl, politica_v2 as pv, validacao as V, viz
from IPython.display import display

CACHE = io.REPO / "outputs" / "cache"
RES = io.REPO / "outputs" / "results"
SEMENTE, B, N_ARVORES = 42, 1000, 470
TH = json.loads((RES / "threshold.json").read_text(encoding="utf-8"))
VAL = json.loads((RES / "validacao.json").read_text(encoding="utf-8"))
c = pl.cenario(pl.carregar_premissas(), "base")
FRAC, N_COB_OP = TH["cupom"]["percentil_operacao_P1"], TH["cobertura"]["clientes_ciclo"]


def sc(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")


def brl(x):
    return ("−" if x < 0 else "") + f"R$ {abs(x):,.0f}".replace(",", ".")


base = pd.read_parquet(CACHE / "base_empilhada_v2.parquet")
tk = pd.concat([V.tickets_em(cc).assign(corte=cc) for cc in sorted(base["corte"].unique())], ignore_index=True)
base = base.merge(tk, on=["user_id", "corte"], how="left")
for col in ["tickets_90d", "tickets_cancelamento_90d", "tickets_cobranca_90d"]:
    base[col] = base[col].fillna(0).astype(int)
arena = pd.read_parquet(CACHE / "arena_teste.parquet")[["user_id", "peso_ipw", "rotulo", "persona"]]
camp = io.campanha()[["user_id", "grupo"]]
D = {k: V.dados_dobra(base, k, arena, camp) for k in V.DOBRAS}
cobertura_tk = base.groupby("corte").apply(lambda x: pd.Series({
    "com_ticket": float((x.tickets_90d > 0).mean()), "com_cancelamento": float((x.tickets_cancelamento_90d > 0).mean()),
    "com_cobranca": float((x.tickets_cobranca_90d > 0).mean()),
    "taxa_saida_com_cancelamento": float(x.loc[x.tickets_cancelamento_90d > 0, "rotulo"].mean()) if (x.tickets_cancelamento_90d > 0).any() else np.nan,
    "taxa_saida_sem_ticket": float(x.loc[x.tickets_90d.eq(0), "rotulo"].mean())}))
cobertura_tk.round(3)

# %% [markdown]
# ## Treino nas mesmas dobras: produção × desafiante

# %%
VARS_D = M.VARS_MODELO_V2 + V.VARS_TICKETS
PRED, AJUSTE = {}, {}
for k, (tr, te) in D.items():
    Xtr, fill = M.matriz(tr)
    Xte, _ = M.matriz(te, fill)
    prod = M.ModeloCalibrado("lgbm", "platt", vars=M.VARS_MODELO_V2, n_estimators=N_ARVORES).fit(Xtr, tr["rotulo"], tr["user_id"])
    PRED[(k, "producao")] = prod.predict(Xte)
    Xtr_t, Xte_t = V.com_tickets(tr, Xtr), V.com_tickets(te, Xte)
    cortes = sorted(tr["corte"].unique())
    ini, val = tr["corte"].isin(cortes[:-1]).to_numpy(), tr["corte"].eq(cortes[-1]).to_numpy()
    es = M.novo_modelo("lgbm", n_estimators=3000).fit(
        Xtr_t.loc[ini, VARS_D], tr.loc[ini, "rotulo"], eval_set=[(Xtr_t.loc[val, VARS_D], tr.loc[val, "rotulo"])],
        callbacks=[early_stopping(200, verbose=False)])
    n_arv = int(max(50, round(es.best_iteration_ * 1.1, -1)))  # mesma regra do notebook 08 (+10% pelo treino maior)
    AJUSTE[k] = {"validacao_interna": cortes[-1], "treino_interno": cortes[:-1], "melhor_iteracao": int(es.best_iteration_),
                 "n_arvores": n_arv}
    des = M.ModeloCalibrado("lgbm", "platt", vars=VARS_D, n_estimators=n_arv).fit(Xtr_t, tr["rotulo"], tr["user_id"])
    PRED[(k, "desafiante")] = des.predict(Xte_t)
    if k == "C":
        sv = M.shap_lgbm(des, Xte_t)
        imp = sv.drop(columns="base").abs().mean()
        AJUSTE["participacao_tickets_shap_C"] = float(imp[V.VARS_TICKETS].sum() / imp.sum())
assert abs(roc_auc_score(D["C"][1]["rotulo"], PRED[("C", "producao")], sample_weight=D["C"][1]["w"])
           - VAL["metricas"]["lgbm"]["C"]["auc"]) < 1e-9
_aj = pd.DataFrame({k: {"Validação interna (corte)": v["validacao_interna"], "Cortes de treino interno": ", ".join(v["treino_interno"]),
                        "Melhor iteração": v["melhor_iteracao"], "Árvores usadas": v["n_arvores"]}
                    for k, v in AJUSTE.items() if k in D}).T.rename_axis("Dobra")
display(_aj)
print(f"Parte do SHAP da dobra C que vai para as três variáveis de tickets: {AJUSTE['participacao_tickets_shap_C'] * 100:.1f}%".replace(".", ","))

# %% [markdown]
# ## A régua: lucro realizado da política v2 em cada dobra (e o AUC, como condição)
# Bootstrap pareado: os mesmos clientes reamostrados nos dois modelos. O lucro é reescalado para a carteira operada
# de 30/09, como no notebook 18.

# %%
POS = {k: int(D[k][1]["rotulo"].sum()) for k in D}


def lucro_dobra(k, p, idx=None):
    te = D[k][1]
    at = ~te["zero_treino_2m"].astype(bool).to_numpy()
    t = te[at].reset_index(drop=True)
    pp = np.asarray(p)[at]
    if idx is not None:
        t, pp = t.iloc[idx].reset_index(drop=True), pp[idx]
    plano = np.where(t["publico"].eq("P1"), "mensal", "anual")
    Vv = pl.valor_retencao(plano, pl.receita_liquida_mensal(plano, t["canal_cobranca"], c), c)
    w = t["w"].to_numpy()
    lp = V.lucro_por_linha(t["publico"].to_numpy(), t["rotulo"].to_numpy(), pp, Vv, c, FRAC, w=w)
    esc = N_COB_OP / w.sum()
    return {"politica_v2": float(((lp["cobertura"] + lp["cupom"]) * w).sum() * esc),
            "cupom": float((lp["cupom"] * w).sum() * esc), "escasso": float((lp["escasso"] * w).sum() * esc)}


pt = {k: {m: lucro_dobra(k, PRED[(k, m)]) for m in ["producao", "desafiante"]} for k in D}
auc = {k: {m: roc_auc_score(D[k][1]["rotulo"], PRED[(k, m)], sample_weight=D[k][1]["w"]) for m in ["producao", "desafiante"]} for k in D}
rng = np.random.default_rng(SEMENTE)
bd = {m: [] for m in ["politica_v2", "cupom", "escasso", "auc"]}
bd_k = {k: {m: [] for m in ["politica_v2", "escasso", "auc"]} for k in D}
for _ in range(B):
    dif = {m: {} for m in bd}
    for k in D:
        te = D[k][1]
        n_at = int((~te["zero_treino_2m"].astype(bool)).sum())
        i = rng.integers(0, n_at, n_at)
        a, b_ = lucro_dobra(k, PRED[(k, "desafiante")], i), lucro_dobra(k, PRED[(k, "producao")], i)
        for m in ["politica_v2", "cupom", "escasso"]:
            dif[m][k] = a[m] - b_[m]
        at = ~te["zero_treino_2m"].astype(bool).to_numpy()
        y, w = te["rotulo"].to_numpy()[at][i], te["w"].to_numpy()[at][i]
        dif["auc"][k] = (roc_auc_score(y, PRED[(k, "desafiante")][at][i], sample_weight=w)
                         - roc_auc_score(y, PRED[(k, "producao")][at][i], sample_weight=w))
        for m in ["politica_v2", "escasso", "auc"]:
            bd_k[k][m].append(dif[m][k])
    for m in bd:
        bd[m].append(V.agregar(dif[m], POS))
ic = lambda s: [float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))]  # noqa: E731
d_pt = {m: V.agregar({k: pt[k]["desafiante"][m] - pt[k]["producao"][m] for k in D}, POS) for m in ["politica_v2", "cupom", "escasso"]}
d_auc = V.agregar({k: auc[k]["desafiante"] - auc[k]["producao"] for k in D}, POS)
lucro = {"agregado": {"delta_politica_v2_brl": d_pt["politica_v2"], "delta_politica_v2_ic": ic(bd["politica_v2"]),
                      "delta_cupom_brl": d_pt["cupom"], "delta_cupom_ic": ic(bd["cupom"]),
                      "delta_escasso_brl": d_pt["escasso"], "delta_escasso_ic": ic(bd["escasso"])},
         "por_dobra": {k: {"producao": pt[k]["producao"], "desafiante": pt[k]["desafiante"],
                           "delta_politica_v2_ic": ic(bd_k[k]["politica_v2"]), "delta_escasso_ic": ic(bd_k[k]["escasso"])} for k in D},
         "escala": "R$ por ciclo de 60 dias, reescalado para a carteira operada de 30/09"}
metricas = {"auc_por_dobra": auc, "delta_auc_agregado": d_auc, "delta_auc_ic": ic(bd["auc"]),
            "auc_agregado_producao": V.agregar({k: auc[k]["producao"] for k in D}, POS),
            "auc_agregado_desafiante": V.agregar({k: auc[k]["desafiante"] for k in D}, POS)}
adota = bool(lucro["agregado"]["delta_politica_v2_ic"][0] > 0 and d_auc >= 0)
veredito = (("ADOTA: " if adota else "MANTÉM o modelo de produção: ")
            + f"Δ lucro da política v2 {brl(d_pt['politica_v2'])} por ciclo [IC95% {brl(lucro['agregado']['delta_politica_v2_ic'][0])}; "
              f"{brl(lucro['agregado']['delta_politica_v2_ic'][1])}], Δ AUC agregado {sc(d_auc)} [{sc(metricas['delta_auc_ic'][0])}; "
              f"{sc(metricas['delta_auc_ic'][1])}]; no contato escasso, Δ {brl(d_pt['escasso'])} [{brl(lucro['agregado']['delta_escasso_ic'][0])}; "
              f"{brl(lucro['agregado']['delta_escasso_ic'][1])}]. "
            + ("" if adota else "O ganho não passa da régua pré-registrada: os tickets cobrem poucos clientes e o ajuste de árvores "
                                "não muda a ordem do topo o bastante para mudar o lucro."))
print(veredito)
pd.DataFrame({k: {"auc_prod": auc[k]["producao"], "auc_des": auc[k]["desafiante"],
                  "lucro_prod": pt[k]["producao"]["politica_v2"], "lucro_des": pt[k]["desafiante"]["politica_v2"],
                  "escasso_prod": pt[k]["producao"]["escasso"], "escasso_des": pt[k]["desafiante"]["escasso"]} for k in D}).T.round(3)

# %%
viz.record("desafiante", {
    "fonte": "notebooks/19_desafiante.py; validacao.tickets_em e com_tickets",
    "modelo": {"nome": "LightGBM + tickets de suporte + árvores por validação temporal interna",
               "features_novas": [v[2:] for v in V.VARS_TICKETS],
               "regra_sem_vazamento": "tickets com aberto_em < corte, janela de 90 dias; status e resolução fora",
               "categorias": "categoria do atendente (cancelamento, cobrança); rótulo humano com ruído, sem revisão"},
    "cobertura_tickets": cobertura_tk.reset_index().to_dict(orient="records"),
    "ajuste": AJUSTE, "metricas": metricas, "lucro": lucro,
    "regra": "adota se Δ lucro da política v2 agregado tiver IC95% > 0 e o AUC agregado não piorar (pré-registrada)",
    "adota": adota, "veredito": veredito,
    "poder_do_criterio": ("baixo: o lucro do score muda só nas ~300 decisões de cupom por ciclo (topo do mensal), então o IC do "
                          "Δ lucro é largo; a evidência principal contra a troca é o Δ AUC agregado, pequeno e com IC colado em zero"),
})
viz.merge_results()
print("gravado: desafiante")
