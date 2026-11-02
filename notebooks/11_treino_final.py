# %% [markdown]
# # 11 · Treino final do modelo de risco, heatmaps e score da base de 30/09 (S10)
#
# **Pergunta:** com o desenho do plano (seção 5, risco 2), qual é o modelo que pontua a carteira de hoje, os mapas de
# calor das rotas ("pixels", objetivo 5) melhoram a ordenação, e qual é o risco de cada assinante ativo em 30/09?
#
# **Desenho (fixado antes de olhar):**
# - **Coorte:** ativos em 31/07 (corte 2026-08-01 00:00 BRT), **só os sorteados** da campanha de 10/08, P1 e P2.
#   Os 254 que saíram entre 01 e 09/08 não foram sorteados e **nunca** entram como controle; R fica fora.
# - **Rótulo:** janela [10/08, 29/09), **50 dias, declarado**. P1 = saiu; P2 = desligou a renovação ou saiu.
#   O p do score é, portanto, risco em ~50 dias (o backtest usou 60).
# - **Braço como covariável** (controle = referência; desafio, cupom, conteúdo). Na pontuação, **todos entram como controle**.
# - **Modelo:** LightGBM com os hiperparâmetros e o número de árvores do backtest (`backtest.lgbm_n_arvores`), as mesmas
#   features do backtest final (`backtest.features_modelo`, com canal e texto), mais os heatmaps se passarem na regra.
# - **Calibração:** Platt global (decisão 41), ajustado nas predições fora da dobra do braço controle.
# - **Regra pré-registrada dos heatmaps:** entram se o IC95% do ganho pareado de AUC, por validação cruzada no treino final,
#   excluir zero.
# - **Robustez:** modelo treinado só com o controle; correlação de Spearman entre os scores na base de 30/09.
#
# **Score de produção = modelo do backtest + Platt de produção** (decisão tomada a partir deste notebook):
# o LightGBM empilhado jan–mai/26 do notebook 08 (com texto e canal), com o Platt global refeito no controle de 31/07
# (decisão 41), ordena melhor o controle do que o modelo do plano, com o IC da diferença excluindo zero (seções 5b e 5c).
# A janela do rótulo do score volta a ser a do backtest: **60 dias** ([corte, corte + 2 meses)). O modelo do plano
# (sorteados + braço como covariável, 50 dias) fica neste notebook como **exibição de robustez**.

# %%
import sys; sys.path.insert(0, "../src")
import json
import pickle
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt
from scipy import stats
from sklearn.metrics import roc_auc_score
from vitaliza import asof, io, viz, features as F, modelo as M, heatmaps as H, clusters as C, treino_final as T
from vitaliza.viz import DATA

pd.set_option("display.float_format", lambda x: f"{x:,.4f}")
pd.set_option("display.width", 200)
CACHE = viz.REPO / "outputs" / "cache"
N_BOOT = 1000
RES = {}

BT = json.loads((viz.RES / "backtest.json").read_text(encoding="utf-8"))
N_ARVORES = int(BT["lgbm_n_arvores"])
assert BT["features_modelo"] == M.VARS_MODELO, "features do backtest final divergem de modelo.VARS_MODELO"
assert BT["calibracao"] == "platt"
print("árvores (backtest):", N_ARVORES, "| features do backtest:", len(M.VARS_MODELO))

# %% [markdown]
# ## 1. Heatmaps: o que são e se podem ser usados no corte
#
# Dicionário de dados, seção 14 (`heatmaps_90d/`): uma imagem por assinante e data, nas pastas `2026-07-31/` e
# `2026-09-30/`; cada imagem é o mapa da pessoa **nos 90 dias até a data da pasta**. Só existe imagem para quem era
# assinante pagante naquela data e treinou ao ar livre no período. O fundo é estilizado (não são ruas reais), com cores
# fixas: verde = parque, azul = água, areia = praia, amarelo = avenida. A rota é pintada por cima; mais passagens, cor mais forte.
#
# **Regra de corte:** o retrato de 31/07 cobre até 31/07, portanto só usa dado anterior ao corte de 01/08; só é usado
# com esse corte (`heatmaps.features_em` recusa outro). O de 30/09 só é usado com o corte de 01/10.
#
# **Features** (`src/vitaliza/heatmaps.py`, contagem de pixels por cor): tem mapa, % de pixels de rota, intensidade total
# e média, % de células ativas (grade 12×12), concentração (Herfindahl entre células), dispersão (raio de giração) e o
# "onde" sugerido pelo dicionário: parcela da rota em parque, orla (água/praia) e avenida.

# %%
import zipfile
MACOSX = {d: sum(n.startswith("__MACOSX/") for n in zipfile.ZipFile(H.PASTA_ZIP / f"heatmaps_{d}.zip").namelist())
          for d in H.CORTE_DA_PASTA}
hm = {d: H.features_pasta(d) for d in H.CORTE_DA_PASTA}
n_img = {d: int(len(v)) for d, v in hm.items()}
ativos = {d: set(asof.status_em(c)["user_id"]) for d, c in H.CORTE_DA_PASTA.items()}
fora_ativos = {d: int((~hm[d]["user_id"].isin(ativos[d])).sum()) for d in hm}
print("imagens:", n_img, "| fora dos ativos no corte:", fora_ativos, "| __MACOSX ignorados no zip:", MACOSX)
pd.concat({d: v[H.VARS].describe().T[["mean", "50%", "max"]] for d, v in hm.items()}, axis=1)

# %% [markdown]
# ### Checagem de vazamento: a presença da imagem depende do treino antes ou depois do corte?
# Se o retrato de 31/07 olhasse agosto, quem só treinou depois do corte teria imagem. Cruzamos, entre os ativos no corte,
# ter imagem × ter treinado (qualquer tipo; e ao ar livre) nos 90 dias antes e nos 60 dias depois.

# %%
at = io.atividades()
vaz = {}
for d, c in H.CORTE_DA_PASTA.items():
    ids = pd.Index(sorted(ativos[d]))
    tem = ids.isin(hm[d]["user_id"])
    w_ant = at[(at["inicio"] >= c - pd.Timedelta(days=90)) & (at["inicio"] < c)]
    w_dep = at[(at["inicio"] >= c) & (at["inicio"] < c + pd.Timedelta(days=60))]
    q = pd.DataFrame({"img": tem,
                      "treino_antes": ids.isin(w_ant["user_id"]),
                      "ar_livre_antes": ids.isin(w_ant.loc[w_ant["tipo"].isin(F.AR_LIVRE), "user_id"]),
                      "ar_livre_depois": ids.isin(w_dep.loc[w_dep["tipo"].isin(F.AR_LIVRE), "user_id"])}, index=ids)
    sem_treino = q[~q["treino_antes"]]
    vaz[d] = {"n_ativos": int(len(q)), "n_com_imagem": int(q["img"].sum()),
              "sem_treino_antes_n": int(len(sem_treino)), "sem_treino_antes_com_imagem": int(sem_treino["img"].sum()),
              "sem_treino_antes_mas_ar_livre_depois_n": int(sem_treino["ar_livre_depois"].sum()),
              "sem_treino_antes_mas_ar_livre_depois_com_imagem": int((sem_treino["img"] & sem_treino["ar_livre_depois"]).sum()),
              "pct_imagem_com_ar_livre_antes": float(q.loc[q["img"], "ar_livre_antes"].mean()),
              "pct_imagem_entre_ar_livre_antes": float(q.loc[q["ar_livre_antes"], "img"].mean())}
pd.DataFrame(vaz)

# %% [markdown]
# **Leitura** (`treino_final.heatmaps.vazamento`): nenhum ativo sem treino nos 90 dias antes do corte tem imagem, nem os que
# treinaram ao ar livre só depois do corte. A imagem é função do que aconteceu **antes** do retrato, como diz o dicionário.
# Uma minoria tem imagem sem treino ao ar livre registrado na janela (só treino indoor): o gerador do mapa não bate
# 1 a 1 com `atividades.parquet`, mas não olha o futuro. O retrato de 31/07 pode ser usado com o corte de 01/08.

# %%
coorte = T.coorte_treino()
assert coorte["user_id"].is_unique
rho_hm = {c: float(stats.spearmanr(coorte["hm_intensidade_total"], coorte[c], nan_policy="omit").statistic)
          for c in ["ar_livre_3m", "treinos_3m", "dias_ativos_mes", "pct_ar_livre"]}
print("Spearman da intensidade total do mapa com:", {k: round(v, 3) for k, v in rho_hm.items()})
q5 = coorte.assign(q=pd.qcut(coorte["hm_intensidade_total"].rank(method="first"), 5, labels=[f"Q{i}" for i in range(1, 6)]))
taxa_q = q5[q5["grupo"].eq("controle")].groupby(["publico", "q"])["rotulo"].agg(["mean", "size"]).reset_index()
taxa_q

# %%
tq = taxa_q.assign(Público=taxa_q["publico"], Quintil=taxa_q["q"].astype(str))
ch_hm = alt.Chart(tq).mark_bar(color=DATA["valor"]).encode(
    x=alt.X("Quintil:N", title="Quintil da intensidade total do mapa de calor (Q1 = sem mapa ou menor)"),
    y=alt.Y("mean:Q", title="Taxa de saída no controle (50 dias)", axis=alt.Axis(format="%")),
    column=alt.Column("Público:N", title=None)).properties(width=240, height=220, title={
        "text": "Taxa de saída por intensidade do mapa de calor",
        "subtitle": "Braço controle da coorte de 31/07; rótulo de 10/08 a 28/09"})
viz.save_svg(ch_hm, "11_heatmap_quintis")
ch_hm

# %% [markdown]
# ## 2. Coorte do treino final

# %%
s0731 = asof.status_em(T.CORTE).drop_duplicates("user_id", keep="last")
camp = io.campanha()[["user_id", "grupo"]]
nao_sorteados = s0731[~s0731["user_id"].isin(camp["user_id"])]
coorte_info = {
    "corte": T.CORTE, "janela_rotulo": f"[{T.INI_ROTULO}, {T.FIM_ROTULO})",
    "dias_janela": int((pd.Timestamp(T.FIM_ROTULO) - pd.Timestamp(T.INI_ROTULO)).days),
    "ativos_no_corte": int(len(s0731)), "publicos_no_corte": s0731["publico"].value_counts().to_dict(),
    "nao_sorteados": int(len(nao_sorteados)), "nao_sorteados_na_coorte": int(coorte["user_id"].isin(nao_sorteados["user_id"]).sum()),
    "n": int(len(coorte)), "n_por_publico_braco": coorte.groupby(["publico", "grupo"]).size().unstack().to_dict(orient="index"),
    "taxa_rotulo_por_publico_braco": coorte.groupby(["publico", "grupo"])["rotulo"].mean().unstack().to_dict(orient="index"),
    "R_fora": int(s0731["publico"].eq("R").sum()),
}
assert coorte_info["nao_sorteados_na_coorte"] == 0 and coorte_info["dias_janela"] == 50
print({k: v for k, v in coorte_info.items() if not isinstance(v, dict)})
coorte.groupby(["publico", "grupo"])["rotulo"].agg(["size", "mean"]).unstack()

# %% [markdown]
# ## 3. Regra dos heatmaps: ganho pareado de AUC por validação cruzada
# Mesmas 5 dobras (estratificadas por público × braço × rótulo, semente 42) para os dois modelos; o IC95% vem de bootstrap
# pareado das predições fora da dobra. Base = features do backtest + braço.

# %%
X, FILL = T.matriz(coorte)
y = coorte["rotulo"].values
FOLDS = T.dobras(coorte)
VARS_BASE = M.VARS_MODELO + T.VARS_BRACO
s_base = T.oof_lgbm(X[VARS_BASE], y, FOLDS, N_ARVORES)
s_hm = T.oof_lgbm(X[VARS_BASE + T.VARS_HM], y, FOLDS, N_ARVORES)
rng = np.random.RandomState(M.SEED)
dif = []
for _ in range(N_BOOT):
    i = rng.randint(0, len(y), len(y))
    dif.append(roc_auc_score(y[i], s_hm[i]) - roc_auc_score(y[i], s_base[i]))
regra_hm = {"auc_sem": float(roc_auc_score(y, s_base)), "auc_com": float(roc_auc_score(y, s_hm)),
            "dif_auc": float(roc_auc_score(y, s_hm) - roc_auc_score(y, s_base)),
            "dif_auc_ic": [float(np.percentile(dif, 2.5)), float(np.percentile(dif, 97.5))],
            "regra": "entram se o IC95% do ganho pareado de AUC (OOF, 5 dobras, bootstrap 1.000) excluir zero",
            "variaveis": T.VARS_HM}
# sensibilidade (não decide): o mesmo ganho em outras 4 sementes de dobra
sens = []
for sd in [1, 2, 3, 4]:
    fo = T.dobras(coorte, seed=sd)
    sens.append(float(roc_auc_score(y, T.oof_lgbm(X[VARS_BASE + T.VARS_HM], y, fo, N_ARVORES))
                      - roc_auc_score(y, T.oof_lgbm(X[VARS_BASE], y, fo, N_ARVORES))))
regra_hm["dif_auc_outras_sementes"] = sens
regra_hm["entram"] = bool(regra_hm["dif_auc_ic"][0] > 0)
regra_hm["decisao"] = ("heatmaps entram: IC do ganho acima de zero" if regra_hm["entram"] else
                       "heatmaps ficam fora do modelo: o IC do ganho inclui zero; o que o mapa mede (volume ao ar livre) já "
                       "está nas features de treino. Ficam no arquivo de features para a mensagem (o 'onde' treina)")
VARS = VARS_BASE + (T.VARS_HM if regra_hm["entram"] else [])
print({k: v for k, v in regra_hm.items() if k != "variaveis"})

# %% [markdown]
# ## 4. Treino final e calibração
# O LightGBM é ajustado na coorte toda; o Platt global usa o escore fora da dobra do braço controle (decisão 41).
# Para medir a calibração sem usar os mesmos rótulos do ajuste do Platt, a probabilidade reportada no controle é
# fora da dobra também no Platt (`modelo.recalibrar_cv`, 5 dobras, global).

# %%
MF = T.ModeloFinal(VARS, N_ARVORES).fit(coorte, folds=FOLDS)
ctrl = coorte["grupo"].eq("controle").values
pub = coorte["publico"].values

def _auc_ic(yy, pp):
    r = M.metricas(yy, pp, n_boot=N_BOOT)
    return {k: r[k] for k in ["n", "n_pos", "taxa_base", "auc", "auc_ic", "pr_auc", "lift_top10", "captura_top10"]}

auc_cv = {"todos_sorteados": {"total": _auc_ic(y, MF.s_oof)}, "controle": {"total": _auc_ic(y[ctrl], MF.s_oof[ctrl])}}
for g in M.PUBLICOS_RISCO:
    auc_cv["todos_sorteados"][g] = _auc_ic(y[pub == g], MF.s_oof[pub == g])
    m = ctrl & (pub == g)
    auc_cv["controle"][g] = _auc_ic(y[m], MF.s_oof[m])
pd.DataFrame({(a, g): {k: v for k, v in r.items() if k != "auc_ic"} | {"auc_lo": r["auc_ic"][0], "auc_hi": r["auc_ic"][1]}
              for a, d in auc_cv.items() for g, r in d.items()}).T

# %%
def _calib(yy, pp, pb):
    out = {}
    for g in M.PUBLICOS_RISCO + ["total"]:
        m = np.ones(len(yy), bool) if g == "total" else (pb == g)
        out[g] = {"p_media": float(pp[m].mean()), "taxa_base": float(yy[m].mean()),
                  "vies_pp": float((pp[m].mean() - yy[m].mean()) * 100), "brier": float(np.mean((pp[m] - yy[m]) ** 2)),
                  "ece": M.ece(yy[m], pp[m])}
    return out

p_ctrl_oof = M.recalibrar_cv(MF.s_oof[ctrl], y[ctrl], np.ones(ctrl.sum()), pub[ctrl], por_publico=False)
calib = {"metodo": "Platt global no OOF do braço controle (decisão 41)",
         "coeficientes": {"a": float(MF.cal.m.a_), "b": float(MF.cal.m.b_)},
         "controle_oof": _calib(y[ctrl], p_ctrl_oof, pub[ctrl])}
# sensibilidade: Platt ajustado em todos os sorteados (cada um com o seu braço)
cal_todos = M.Calibrador("platt").fit(MF.s_oof, y)
calib["sens_platt_todos_sorteados"] = {"coeficientes": {"a": float(cal_todos.m.a_), "b": float(cal_todos.m.b_)}}
CURVA = M.curva_calibracao(y[ctrl], p_ctrl_oof, bins=10)
pd.DataFrame(calib["controle_oof"]).T

# %%
mx = float(max(CURVA["p_media"].max(), CURVA["taxa_obs"].max())) * 1.05
diag = alt.Chart(pd.DataFrame({"x": [0, mx], "y": [0, mx]})).mark_line(color=DATA["neutro"], strokeDash=[4, 4]).encode(x="x:Q", y="y:Q")
pts = alt.Chart(CURVA).mark_line(point=True, color=DATA["valor"]).encode(
    x=alt.X("p_media:Q", title="Probabilidade prevista (média do decil)", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, mx])),
    y=alt.Y("taxa_obs:Q", title="Taxa observada no controle", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, mx])))
ch_cal = alt.layer(diag, pts).properties(width=340, height=320, title={
    "text": "Calibração do treino final no controle",
    "subtitle": "Decis do p fora da dobra (escore e Platt); tracejado = calibração perfeita"})
viz.save_svg(ch_cal, "11_calibracao")
ch_cal

# %% [markdown]
# ### O braço no modelo (checagem, não estimativa de uplift)
# Probabilidade média prevista na coorte se todos estivessem em cada braço. Serve para ver se a covariável capturou a
# direção do efeito medido no notebook 05; a estimativa de uplift continua sendo a do experimento [H].

# %%
pd_braco = {}
for b in ["controle"] + T.BRACOS:
    Xb = T.matriz(coorte.assign(grupo=b), MF.fill)[0][MF.vars]
    pb_ = MF.predict(Xb)
    pd_braco[b] = {g: float(pb_[pub == g].mean()) for g in M.PUBLICOS_RISCO}
pd_braco = pd.DataFrame(pd_braco)
pd_braco.assign(**{f"{b}_menos_controle_pp": (pd_braco[b] - pd_braco["controle"]) * 100 for b in T.BRACOS})

# %% [markdown]
# ## 5. Robustez: modelo só com o controle
# Mesmo LightGBM e mesmas features, sem o braço, treinado só no controle. Comparamos a AUC fora da dobra no controle e a
# ordenação na base de 30/09 (Spearman entre os scores e sobreposição do decil de maior risco).

# %%
cc = coorte[ctrl].reset_index(drop=True)
Xcc = X.loc[ctrl, M.VARS_MODELO].reset_index(drop=True)
fo_c = T.dobras(cc)
s_c_oof = T.oof_lgbm(Xcc, cc["rotulo"].values, fo_c, N_ARVORES)
m_ctrl = M.novo_modelo("lgbm", n_estimators=N_ARVORES).fit(Xcc, cc["rotulo"].values)
yc = cc["rotulo"].values
rng = np.random.RandomState(M.SEED)
dif_c = []
for _ in range(N_BOOT):
    i = rng.randint(0, len(yc), len(yc))
    dif_c.append(roc_auc_score(yc[i], MF.s_oof[ctrl][i]) - roc_auc_score(yc[i], s_c_oof[i]))
rob = {"auc_controle_modelo_so_controle": _auc_ic(yc, s_c_oof),
       "auc_controle_modelo_final": auc_cv["controle"]["total"],
       "dif_auc_final_menos_so_controle": float(roc_auc_score(yc, MF.s_oof[ctrl]) - roc_auc_score(yc, s_c_oof)),
       "dif_auc_ic": [float(np.percentile(dif_c, 2.5)), float(np.percentile(dif_c, 97.5))]}
print(rob["dif_auc_final_menos_so_controle"], rob["dif_auc_ic"])

# %% [markdown]
# ### Comparação com o modelo do backtest (só informativa; não muda o desenho)
# O modelo do backtest (empilhado jan–mai/26, mesmas features e árvores) pontua o mesmo controle com as features de 01/08.
# Comparamos a AUC no rótulo de 50 dias com a AUC fora da dobra do treino final (bootstrap pareado). Se o empilhado ordenar
# melhor, é um ponto para a decisão de produção, não para trocar o desenho aqui.

# %%
bt = M.base_empilhada(M.CORTES_TREINO)
bt = bt[bt["publico"].isin(M.PUBLICOS_RISCO)].reset_index(drop=True)
Xbt, FILL_BT = M.matriz(bt)
m_bt = M.novo_modelo("lgbm", n_estimators=N_ARVORES).fit(Xbt[M.VARS_MODELO], bt["rotulo"].astype(int))
s_bt_c = m_bt.predict_proba(M.matriz(cc, FILL_BT)[0][M.VARS_MODELO])[:, 1]
rng = np.random.RandomState(M.SEED)
dif_bt = []
for _ in range(N_BOOT):
    i = rng.randint(0, len(yc), len(yc))
    dif_bt.append(roc_auc_score(yc[i], MF.s_oof[ctrl][i]) - roc_auc_score(yc[i], s_bt_c[i]))
pc_ = cc["publico"].values
rob["modelo_backtest"] = {
    "n_treino": int(len(bt)), "auc_controle_rotulo_50d": _auc_ic(yc, s_bt_c),
    "auc_controle_por_publico": {g: float(roc_auc_score(yc[pc_ == g], s_bt_c[pc_ == g])) for g in M.PUBLICOS_RISCO},
    "auc_final_por_publico": {g: float(roc_auc_score(yc[pc_ == g], MF.s_oof[ctrl][pc_ == g])) for g in M.PUBLICOS_RISCO},
    "dif_auc_final_menos_backtest": float(roc_auc_score(yc, MF.s_oof[ctrl]) - roc_auc_score(yc, s_bt_c)),
    "dif_auc_ic": [float(np.percentile(dif_bt, 2.5)), float(np.percentile(dif_bt, 97.5))]}
print({k: v for k, v in rob["modelo_backtest"].items() if k != "auc_controle_rotulo_50d"},
      round(rob["modelo_backtest"]["auc_controle_rotulo_50d"]["auc"], 4))

# %% [markdown]
# ### 5c. Score de produção: modelo do backtest + Platt de produção (60 dias)
# Mesmo LightGBM do notebook 08 (cortes de jan–mai/26, `modelo.VARS_MODELO`, árvores do backtest). O Platt global é
# refeito no braço controle da coorte de 31/07, rótulo de 60 dias [01/08, 01/10), com os pesos IPW do notebook 08.
# Conferimos que os coeficientes batem com `backtest.calibracao_producao`.

# %%
te60 = M.base_em(M.CORTE_TESTE)
te60 = te60[te60["publico"].isin(M.PUBLICOS_RISCO)].merge(camp, on="user_id", how="left")
sort60 = te60[te60["grupo"].notna()].reset_index(drop=True)
sort60["rotulo"] = sort60["rotulo"].astype(int)
w60, _ = M.pesos_ipw(sort60, M.matriz(sort60, FILL_BT)[0][M.VARS_MODELO], sort60["grupo"].ne("controle"))
c60 = sort60["grupo"].eq("controle").values
PROD = T.ModeloProducao(N_ARVORES).fit(bt, sort60[c60].reset_index(drop=True), w60.values[c60])
coef_bt = BT["calibracao_producao"]["coeficientes"]["None"]
assert BT["calibracao_producao"]["escolha"] == "global"
assert np.isclose(PROD.cal.m.a_, coef_bt["a"]) and np.isclose(PROD.cal.m.b_, coef_bt["b"]), "Platt de produção não reproduz o backtest"
producao = {"modelo": "LightGBM do backtest (cortes jan–mai/26, texto e canal) + Platt de produção global (decisão 41)",
            "janela_rotulo": "60 dias: [corte, corte + 2 meses); corte 01/10 -> 01/10 a 30/11",
            "n_treino": int(len(bt)), "n_controle_platt": int(c60.sum()),
            "coeficientes_platt": {"a": float(PROD.cal.m.a_), "b": float(PROD.cal.m.b_)},
            "auc_teste_controle_60d_ipw": BT["teste"]["lgbm"]["ipw"]["total"]["auc"],
            "auc_teste_controle_60d_ipw_ic": BT["teste"]["lgbm"]["ipw"]["total"]["auc_ic"],
            "criterio": "maior AUC no controle de 31/07 com o IC da diferença pareada excluindo zero"}
mb = rob["modelo_backtest"]
_r = lambda m, pop, rot, a, ic: {"modelo": m, "populacao": pop, "rotulo": rot, "auc": a, "ic_lo": ic[0], "ic_hi": ic[1]}
comparacao = pd.DataFrame([
    _r("Plano: sorteados + braço (OOF)", "todos os sorteados", "50 dias", auc_cv["todos_sorteados"]["total"]["auc"], auc_cv["todos_sorteados"]["total"]["auc_ic"]),
    _r("Plano: sorteados + braço (OOF)", "só controle", "50 dias", auc_cv["controle"]["total"]["auc"], auc_cv["controle"]["total"]["auc_ic"]),
    _r("Backtest (produção)", "só controle", "50 dias", mb["auc_controle_rotulo_50d"]["auc"], mb["auc_controle_rotulo_50d"]["auc_ic"]),
    _r("Diferença plano − backtest", "só controle", "50 dias", mb["dif_auc_final_menos_backtest"], mb["dif_auc_ic"]),
    _r("Backtest (produção), teste do notebook 08", "só controle, IPW", "60 dias", producao["auc_teste_controle_60d_ipw"], producao["auc_teste_controle_60d_ipw_ic"]),
])
comparacao

# %% [markdown]
# ## 6. Score da base de 30/09 (corte 2026-10-01): modelo de produção
# Todos os ativos em 30/09, incluindo R. Features só com dado anterior a 01/10; heatmaps do retrato de 30/09 (só no
# arquivo de features); persona pela mesma lógica do notebook 04 (`clusters.personas_v2`). **p = modelo do backtest +
# Platt de produção, risco em 60 dias.** R não tem risco: `p_churn` vazio. O top-3 SHAP vem do modelo de produção.

# %%
bs = T.base_score()
assert bs["user_id"].is_unique
K = json.loads((viz.RES / "clusters.json").read_text(encoding="utf-8"))["k_escolhido"]
pers = C.personas_v2(cortes=(T.CORTE_SCORE,), k=K)[T.CORTE_SCORE].set_index("user_id")
bs["persona"] = bs["user_id"].map(pers["persona"])
ref = pd.read_parquet(CACHE / "personas_0930.parquet").set_index("user_id")["persona"]
persona_igual_nb04 = float((bs.set_index("user_id")["persona"].reindex(ref.index) == ref).mean())
print("persona igual ao notebook 04:", persona_igual_nb04)

risco = bs["publico"].isin(M.PUBLICOS_RISCO).values
bs["p_churn"] = np.nan
bs.loc[risco, "p_churn"] = PROD.predict_controle(bs[risco])
bs = bs.join(PROD.shap_top(bs[risco]))  # R fica sem fatores
# exibição de robustez: p do modelo do plano (sorteados + braço, 50 dias), pontuado como controle
p_plano = MF.predict_controle(bs[risco])
p_prod = bs.loc[risco, "p_churn"].values
pub_r = bs.loc[risco, "publico"].values
producao["spearman_p_producao_vs_plano"] = {"total": float(stats.spearmanr(p_prod, p_plano).statistic),
    **{g: float(stats.spearmanr(p_prod[pub_r == g], p_plano[pub_r == g]).statistic) for g in M.PUBLICOS_RISCO}}
producao["p_medio_por_publico"] = {"producao_60d": {g: float(p_prod[pub_r == g].mean()) for g in M.PUBLICOS_RISCO},
                                   "plano_50d": {g: float(p_plano[pub_r == g].mean()) for g in M.PUBLICOS_RISCO}}
print(producao["spearman_p_producao_vs_plano"], producao["p_medio_por_publico"])
bs["valor_mensal_brl"] = T.valor_mensal_brl(bs["plano"], bs["canal_cobranca"])

# robustez na base de 30/09: Spearman entre o modelo final (como controle) e o modelo só com o controle
Xs = MF.matriz_controle(bs[risco])
s_final = MF.score(Xs)
s_soctrl = m_ctrl.predict_proba(Xs[M.VARS_MODELO])[:, 1]
pub_s = bs.loc[risco, "publico"].values
rob["spearman_base_0930"] = {"total": float(stats.spearmanr(s_final, s_soctrl).statistic),
                             **{g: float(stats.spearmanr(s_final[pub_s == g], s_soctrl[pub_s == g]).statistic) for g in M.PUBLICOS_RISCO}}
d1 = s_final >= np.quantile(s_final, 0.9); d2 = s_soctrl >= np.quantile(s_soctrl, 0.9)
rob["sobreposicao_top10"] = float((d1 & d2).sum() / d1.sum())
rob["p_media_base_0930_platt_todos_sorteados"] = float(cal_todos.transform(s_final).mean())
s_bt_0930 = m_bt.predict_proba(M.matriz(bs[risco], FILL_BT)[0][M.VARS_MODELO])[:, 1]
rob["modelo_backtest"]["spearman_base_0930"] = {
    "total": float(stats.spearmanr(s_final, s_bt_0930).statistic),
    **{g: float(stats.spearmanr(s_final[pub_s == g], s_bt_0930[pub_s == g]).statistic) for g in M.PUBLICOS_RISCO}}
d3 = s_bt_0930 >= np.quantile(s_bt_0930, 0.9)
rob["modelo_backtest"]["sobreposicao_top10"] = float((d1 & d3).sum() / d1.sum())
print(rob["spearman_base_0930"], round(rob["sobreposicao_top10"], 3))

# %%
COLS = ["user_id", "assinatura_id", "publico", "plano", "canal_cobranca", "p_churn", "persona", "zero_treino_2m",
        "dias_ate_renovacao", "tempo_casa_meses", "dias_ativos_mes", "tendencia", "evento_futuro", "dias_ate_evento",
        "lesao_posts_90d"] + [f"{p}{j}" for j in (1, 2, 3) for p in ("fator", "valor", "direcao")] + \
       [f"fator{j}_var" for j in (1, 2, 3)] + [f"shap{j}" for j in (1, 2, 3)] + ["valor_mensal_brl"]
score = bs[COLS].copy()
cont = score["publico"].value_counts().to_dict()
assert (cont["P1"], cont["P2"], cont["R"]) == (6107, 6396, 2250) and len(score) == 14753
assert score.loc[score["publico"].eq("R"), "p_churn"].isna().all() and score.loc[~score["publico"].eq("R"), "p_churn"].notna().all()
score.to_parquet(CACHE / "score_30_09.parquet", index=False)

# features por usuário (legíveis + matriz do modelo de produção) para o app re-pontuar ao vivo
Xall = PROD.matriz_controle(bs)
feats = pd.concat([bs[["user_id", "assinatura_id", "publico", "plano", "canal_cobranca", "persona"] + M.LEGIVEIS +
                      M.LEGIVEIS_TEXTO + H.VARS].reset_index(drop=True),
                   Xall.add_prefix("m_").reset_index(drop=True)], axis=1)
feats.to_parquet(CACHE / "features_30_09.parquet", index=False)
with open(CACHE / "modelo_final.pkl", "wb") as fh:
    pickle.dump(PROD, fh)  # modelo de produção (backtest + Platt de produção)
with open(CACHE / "modelo_final.pkl", "rb") as fh:
    mf2 = pickle.load(fh)
assert np.allclose(mf2.predict_controle(bs[risco]), score.loc[risco, "p_churn"].values)
print(len(score), cont)
score.head()

# %%
resumo = score[score["publico"].ne("R")].groupby("publico")["p_churn"].describe(percentiles=[0.1, 0.5, 0.9])
por_persona = score[score["publico"].ne("R")].groupby(["persona", "publico"])["p_churn"].agg(["size", "mean"]).unstack()
fatores = score["fator1"].value_counts().head(10)
display(resumo); display(por_persona); fatores

# %% [markdown]
# **Leitura** (gerada a partir dos números; chaves em `treino_final`). **Score de produção = backtest + Platt de produção**:
# o p é risco em **60 dias** (janela do rótulo do backtest). O modelo do plano (50 dias) fica como robustez. `valor_mensal_brl` = preço de tabela × (1 − taxa do canal),
# a mesma conta de `campaign.base_campanha`, sem custo de servir.

# %%
def _f(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")
def _ic(v, d=3):
    return f"[{_f(v[0], d)}; {_f(v[1], d)}]"
mb = rob["modelo_backtest"]
print(f"Heatmaps: ganho de AUC {_f(regra_hm['dif_auc'])} {_ic(regra_hm['dif_auc_ic'])} -> "
      f"{'entram' if regra_hm['entram'] else 'ficam fora'} (Spearman da intensidade com treinos ao ar livre: {_f(rho_hm['ar_livre_3m'], 2)}).")
print(f"AUC fora da dobra, todos os sorteados: {_f(auc_cv['todos_sorteados']['total']['auc'])} {_ic(auc_cv['todos_sorteados']['total']['auc_ic'])}; "
      f"só controle: {_f(auc_cv['controle']['total']['auc'])} {_ic(auc_cv['controle']['total']['auc_ic'])}.")
print(f"Modelo do backtest no mesmo controle (rótulo de 50 dias): {_f(mb['auc_controle_rotulo_50d']['auc'])} "
      f"{_ic(mb['auc_controle_rotulo_50d']['auc_ic'])}; final − backtest = {_f(mb['dif_auc_final_menos_backtest'])} {_ic(mb['dif_auc_ic'])}.")
print(f"Robustez (só controle): Spearman na base de 30/09 = {_f(rob['spearman_base_0930']['total'], 2)} "
      f"(P1 {_f(rob['spearman_base_0930']['P1'], 2)}, P2 {_f(rob['spearman_base_0930']['P2'], 2)}); "
      f"sobreposição do decil de topo = {_f(rob['sobreposicao_top10'], 2)}; AUC no controle, final − só controle = "
      f"{_f(rob['dif_auc_final_menos_so_controle'])} {_ic(rob['dif_auc_ic'])}.")
print(f"Final × backtest na base de 30/09: Spearman = {_f(mb['spearman_base_0930']['total'], 2)}; "
      f"sobreposição do decil de topo = {_f(mb['sobreposicao_top10'], 2)}.")
print(f"Produção × plano na base de 30/09 (p): Spearman = {_f(producao['spearman_p_producao_vs_plano']['total'], 2)}; "
      f"p médio produção P1 {_f(producao['p_medio_por_publico']['producao_60d']['P1'])}, P2 {_f(producao['p_medio_por_publico']['producao_60d']['P2'])} "
      f"(plano: P1 {_f(producao['p_medio_por_publico']['plano_50d']['P1'])}, P2 {_f(producao['p_medio_por_publico']['plano_50d']['P2'])}).")
print(f"Calibração do modelo do plano (Platt global no controle, fora da dobra): viés P1 {_f(calib['controle_oof']['P1']['vies_pp'], 1)} p.p., "
      f"P2 {_f(calib['controle_oof']['P2']['vies_pp'], 1)} p.p., total {_f(calib['controle_oof']['total']['vies_pp'], 1)} p.p.")

# %% [markdown]
# ## 7. Gravação em `results.json` (seção `treino_final`)

# %%
out = viz.RES / "treino_final.json"
if out.exists():
    out.unlink()
viz.record("treino_final", {
    "desenho": {"coorte": "ativos em 31/07 (corte 2026-08-01), só sorteados da campanha de 10/08, P1 e P2",
                "rotulo": "[10/08, 29/09), 50 dias; P1 = saiu; P2 = desligou ou saiu",
                "braco": "covariável one-hot (controle = referência); pontuação como controle",
                "modelo": f"LightGBM, hiperparâmetros do backtest, {N_ARVORES} árvores",
                "calibracao": "Platt global no OOF do controle (decisão 41)",
                "os_254": "não sorteados: fora do treino, nunca controle",
                "papel": "exibição de robustez; o score de produção é o modelo do backtest + Platt de produção (ver producao)"},
    "producao": producao, "comparacao_auc": comparacao.to_dict(orient="records"),
    "coorte": coorte_info,
    "heatmaps": {"n_imagens": n_img, "fora_dos_ativos": fora_ativos, "vazamento": vaz,
                 "spearman_intensidade": rho_hm, "taxa_por_quintil_controle": taxa_q.to_dict(orient="records"),
                 "arquivos_macosx_ignorados": MACOSX,
                 "fonte": "dicionário de dados, seção 14: 90 dias até a data da pasta; só pagantes que treinaram ao ar livre"},
    "regra_heatmaps": regra_hm, "features_modelo": VARS, "n_arvores": N_ARVORES,
    "auc_cv": auc_cv, "calibracao": calib, "curva_calibracao_controle": CURVA.to_dict(orient="records"),
    "p_medio_por_braco": pd_braco.to_dict(orient="index"),
    "robustez": rob,
    "score_30_09": {"arquivo": "outputs/cache/score_30_09.parquet", "features": "outputs/cache/features_30_09.parquet",
                    "modelo": "outputs/cache/modelo_final.pkl", "n": int(len(score)), "por_publico": cont,
                    "persona_igual_notebook_04": persona_igual_nb04,
                    "p_churn_por_publico": resumo.to_dict(orient="index"),
                    "p_churn_por_persona": {f"{p}|{g}": float(v) for (p, g), v in por_persona["mean"].stack().items()},
                    "fator1_mais_frequente": fatores.to_dict(),
                    "horizonte": "p_churn = risco em 60 dias (rótulo do backtest), modelo do backtest + Platt de produção",
                    "modelo_score": "producao",
                    "valor_mensal_brl": "preço de tabela × (1 − taxa do canal), campaign.PRECO e TAXA_CANAL; sem custo de servir"},
})
viz.merge_results()
print("ok")
