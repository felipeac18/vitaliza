# %% [markdown]
# # 08 · Backtest do modelo de risco de churn (S10)
#
# **Pergunta:** com o que sabemos no fim de cada mês, dá para ordenar quem vai sair (P1) ou desligar a renovação (P2)
# nos 60 dias seguintes, e a probabilidade estimada é confiável o bastante para entrar na regra π?
#
# **Desenho (plano elevado, seção 5, risco 2):**
# - **Rótulo** na janela [corte, corte + 2 meses): P1 = saiu; P2 = desligou a renovação **ou** saiu. R (renovação já
#   desligada no corte) é composição, não risco: fica fora e só é contado.
# - **Treino** empilhado nos cortes de fim de jan, fev, mar, abr e mai/2026 (convenção do repo: "31/05" = 2026-06-01 00:00).
# - **Validação** temporal para escolher modelo, canal e calibração: treino em jan–mar, validação em mai (só cortes cuja
#   janela de rótulo termina até o corte de validação). A calibração final usa predições fora da dobra com
#   **GroupKFold por usuário** (o mesmo usuário nunca está no treino e no teste da dobra).
# - **Teste fora do tempo:** coorte de 31/07 (corte 2026-08-01), janela 01/08–30/09. A campanha de 10/08 tratou quase
#   todos, então o teste usa **só o braço controle**, com IPW para representar os sorteados, e é reportado também sem peso.
#   Os 254 que saíram entre 01 e 09/08 não foram sorteados e **nunca** entram como controle.
# - O braço da campanha **não** entra como feature.

# %%
import sys; sys.path.insert(0, "../src")
import json
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt
from sklearn.metrics import roc_auc_score
from vitaliza import io, viz, modelo as M
from vitaliza.viz import DATA

pd.set_option("display.float_format", lambda x: f"{x:,.4f}")
CACHE = viz.REPO / "outputs" / "cache"
N_BOOT = 1000
RES = {}

base = M.base_empilhada(M.CORTES_TREINO + [M.CORTE_TESTE])
base["corte"] = pd.to_datetime(base["corte"])
contagem = base.groupby(["corte", "publico"]).size().unstack()
taxas = base[base["publico"].isin(M.PUBLICOS_RISCO)].groupby(["corte", "publico"])["rotulo"].mean().unstack()
pd.concat([contagem.add_prefix("n_"), taxas.add_prefix("taxa_")], axis=1)

# %% [markdown]
# ## 1. Rótulos por corte
# - R fica fora do modelo de risco (contagem acima, coluna `n_R`).
# - A taxa de P1 sobe em mar–abr e cai depois: é o período do reajuste (decisão 16, "consistente com choque em mar–mai").
#   O treino carrega esse choque; a calibração no teste é o ponto a vigiar.
# - Na coorte de 31/07, a taxa "natural" (todos, sem separar braço) já está contaminada pela campanha; o teste usa o controle.

# %%
RES["rotulo"] = {"janela": "[corte, corte + 2 meses-calendário); corte 01/08 -> 01/08 a 30/09",
                 "P1": "saiu (data_fim da assinatura vigente) na janela",
                 "P2": "desligou a renovação automática ou saiu na janela",
                 "R": "fora do modelo (composição, não risco); só contagem"}
RES["contagem_por_corte"] = {str(c.date()): {p: int(v) for p, v in r.items()} for c, r in contagem.iterrows()}
RES["taxa_rotulo_por_corte"] = {str(c.date()): {p: float(v) for p, v in r.items()} for c, r in taxas.iterrows()}
RES["n_R_fora_do_modelo"] = {str(c.date()): int(v) for c, v in contagem["R"].items()}

b = base[base["publico"].isin(M.PUBLICOS_RISCO)].reset_index(drop=True)
b["rotulo"] = b["rotulo"].astype(int)
tr_all = b[b["corte"].isin(pd.to_datetime(M.CORTES_TREINO))].reset_index(drop=True)
te_all = b[b["corte"].eq(pd.Timestamp(M.CORTE_TESTE))].reset_index(drop=True)
print("treino empilhado:", len(tr_all), "linhas;", tr_all["user_id"].nunique(), "usuários | coorte de teste:", len(te_all))

# %% [markdown]
# ## 2. Validação temporal: modelos, canal de cobrança e um modelo × um por público
# Treino nos cortes de jan, fev e mar (rótulos até 31/05); validação no corte de mai (rótulo jun–jul).

# %%
vtr = b[b["corte"].isin(pd.to_datetime(M.CORTES_VAL_TREINO))].reset_index(drop=True)
vva = b[b["corte"].eq(pd.Timestamp(M.CORTE_VAL))].reset_index(drop=True)
Xvtr, fill_v = M.matriz(vtr); Xvva, _ = M.matriz(vva, fill_v)
yvtr, yvva = vtr["rotulo"], vva["rotulo"]

def por_publico(y, p, pub, w=None, n_boot=0):
    out = {"total": M.metricas(y, p, w, n_boot=n_boot)}
    for g in M.PUBLICOS_RISCO:
        m = (pub == g).values
        out[g] = M.metricas(np.asarray(y)[m], np.asarray(p)[m], None if w is None else np.asarray(w)[m], n_boot=n_boot)
    return out

val, pv = {}, {}
for tag, vars_ in [("sem_canal", M.VARS_BASE), ("com_canal", M.VARS_BASE + M.VARS_CANAL)]:
    for nome in M.MODELOS:
        m = M.novo_modelo(nome).fit(Xvtr[vars_], yvtr)
        pv[(tag, nome)] = m.predict_proba(Xvva[vars_])[:, 1]
        val[f"{tag}|{nome}"] = por_publico(yvva, pv[(tag, nome)], vva["publico"])
pd.DataFrame({k: {f"{g}_{mt}": v[g][mt] for g in ["total", "P1", "P2"] for mt in ["auc", "brier", "lift_top10"]}
              for k, v in val.items()}).T

# %%
# Canal: diferença pareada de AUC (com − sem canal) no LightGBM, bootstrap na validação
rng = np.random.RandomState(M.SEED)
y_ = yvva.values; a_, c_ = pv[("sem_canal", "lgbm")], pv[("com_canal", "lgbm")]
dif = []
for _ in range(N_BOOT):
    i = rng.randint(0, len(y_), len(y_))
    dif.append(roc_auc_score(y_[i], c_[i]) - roc_auc_score(y_[i], a_[i]))
canal = {"auc_sem": val["sem_canal|lgbm"]["total"]["auc"], "auc_com": val["com_canal|lgbm"]["total"]["auc"],
         "dif_auc": float(roc_auc_score(y_, c_) - roc_auc_score(y_, a_)),
         "dif_auc_ic": [float(np.percentile(dif, 2.5)), float(np.percentile(dif, 97.5))],
         "dif_auc_logistica": val["com_canal|logistica"]["total"]["auc"] - val["sem_canal|logistica"]["total"]["auc"]}
canal["entra"] = bool(canal["dif_auc_ic"][0] > 0)  # regra fixada antes: entra se o IC do ganho pareado excluir zero
canal["decisao"] = ("canal entra: ganho pequeno, mas com IC acima de zero (também na logística); é informação conhecida no "
                    "corte e carrega o risco de falha de pagamento, que difere por meio de cobrança [H]" if canal["entra"] else
                    "canal fica fora: ganho de AUC com IC que inclui zero")
VARS_C = M.VARS_BASE + (M.VARS_CANAL if canal["entra"] else [])
print(canal)

# %% [markdown]
# ### Variáveis de texto (objetivo 5), mesma regra pré-registrada do canal
# - **Onboarding** (só respostas com `respondido_em` antes do corte), extraído pelo regex de `extracao.py`, que empatou com o
#   melhor LLM nos 50 rótulos: `evento_futuro` (evento com data ainda por vir), `dias_ate_evento` e `evento_passou_90d`
#   (o evento aconteceu nos 90 dias antes do corte). Evento futuro e evento passado ficam separados.
# - **Lesão em posts:** regex do notebook 06, só posts nos 90 dias antes do corte; posts de "intenção de sair" ficam fora (eco).
# - Entra se o IC95% do ganho pareado de AUC do LightGBM na validação excluir zero.

# %%
pt_ = {}
for nome in M.MODELOS:
    pt_[nome] = M.novo_modelo(nome).fit(Xvtr[VARS_C + M.VARS_TEXTO], yvtr).predict_proba(Xvva[VARS_C + M.VARS_TEXTO])[:, 1]
    val[f"com_texto|{nome}"] = por_publico(yvva, pt_[nome], vva["publico"])
TAG_C = "com_canal" if canal["entra"] else "sem_canal"
rng = np.random.RandomState(M.SEED)
a_ = pv[(TAG_C, "lgbm")]; c_ = pt_["lgbm"]
dif = []
for _ in range(N_BOOT):
    i = rng.randint(0, len(y_), len(y_))
    dif.append(roc_auc_score(y_[i], c_[i]) - roc_auc_score(y_[i], a_[i]))
taxa_texto = {c: vtr.groupby(vtr[c] > 0)["rotulo"].mean().rename(lambda k: "sim" if k else "nao").to_dict()
              for c in ["evento_futuro", "evento_passou_90d", "lesao_posts_90d"]}
vars_texto = {"variaveis": M.VARS_TEXTO, "auc_sem": val[f"{TAG_C}|lgbm"]["total"]["auc"], "auc_com": val["com_texto|lgbm"]["total"]["auc"],
              "dif_auc": float(roc_auc_score(y_, c_) - roc_auc_score(y_, a_)),
              "dif_auc_ic": [float(np.percentile(dif, 2.5)), float(np.percentile(dif, 97.5))],
              "dif_auc_logistica": val["com_texto|logistica"]["total"]["auc"] - val[f"{TAG_C}|logistica"]["total"]["auc"],
              "taxa_rotulo_treino_val": taxa_texto,
              "prevalencia_teste": {c: float((te_all[c] > 0).mean()) for c in ["evento_futuro", "evento_passou_90d", "lesao_posts_90d"]},
              "fonte": "onboarding: extracao.extrair_regex_df (respondido_em < corte); posts: regex LESAO do notebook 06 (90 dias < corte)"}
vars_texto["entra"] = bool(vars_texto["dif_auc_ic"][0] > 0)
VARS = VARS_C + (M.VARS_TEXTO if vars_texto["entra"] else [])
assert VARS == M.VARS_MODELO, "atualize modelo.VARS_MODELO para a decisão do backtest"
TAG = "com_texto" if vars_texto["entra"] else TAG_C
print({k: v for k, v in vars_texto.items() if k != "taxa_rotulo_treino_val"})

# %%
# Um modelo com `publico_P2` × um LightGBM por público (mesmas features)
p_sep = np.zeros(len(vva))
for g in M.PUBLICOS_RISCO:
    a, c = vtr["publico"].eq(g).values, vva["publico"].eq(g).values
    p_sep[c] = M.novo_modelo("lgbm").fit(Xvtr.loc[a, VARS], yvtr[a]).predict_proba(Xvva.loc[c, VARS])[:, 1]
sep = por_publico(yvva, p_sep, vva["publico"])
um_ou_dois = {"um_modelo": {g: val[f"{TAG}|lgbm"][g]["auc"] for g in ["total", "P1", "P2"]},
              "um_por_publico": {g: sep[g]["auc"] for g in ["total", "P1", "P2"]}}
um_ou_dois["escolha"] = ("um modelo com publico_P2" if um_ou_dois["um_modelo"]["total"] >= um_ou_dois["um_por_publico"]["total"]
                         else "um modelo por público")
print(um_ou_dois)

# %%
# Número de árvores do LightGBM (parada antecipada na validação) e calibração: Platt × isotônica
from lightgbm import early_stopping
es = M.novo_modelo("lgbm", n_estimators=3000).fit(Xvtr[VARS], yvtr, eval_set=[(Xvva[VARS], yvva)],
                                                  callbacks=[early_stopping(200, verbose=False)])
N_ARVORES = int(round(es.best_iteration_ * 1.1, -1))  # +10%: o treino final tem 5 cortes em vez de 3
cal_val = {}
for nome in M.MODELOS:
    kw = {"n_estimators": N_ARVORES} if nome == "lgbm" else {}
    s_oof = M.oof(nome, Xvtr[VARS], yvtr, vtr["user_id"], **kw)
    s_va = M.novo_modelo(nome, **kw).fit(Xvtr[VARS], yvtr).predict_proba(Xvva[VARS])[:, 1]
    for met in ["platt", "isotonica"]:
        p = M.Calibrador(met).fit(s_oof, yvtr).transform(s_va)
        cal_val[f"{nome}|{met}"] = {"brier": M.metricas(yvva, p, n_boot=0)["brier"], "ece": M.ece(yvva, p),
                                    "auc": M.metricas(yvva, p, n_boot=0)["auc"]}
    cal_val[f"{nome}|sem"] = {"brier": M.metricas(yvva, s_va, n_boot=0)["brier"], "ece": M.ece(yvva, s_va),
                              "auc": M.metricas(yvva, s_va, n_boot=0)["auc"]}
cv = pd.DataFrame(cal_val).T
d_brier = cal_val["lgbm|isotonica"]["brier"] - cal_val["lgbm|platt"]["brier"]
CAL = "isotonica" if d_brier < -0.0005 else "platt"
print("árvores:", N_ARVORES, "| calibração escolhida:", CAL, "| Brier iso − Platt:", round(d_brier, 5))
cv

# %% [markdown]
# **Escolhas da validação** (números em `backtest.validacao`):
# - **Canal de cobrança:** regra fixada antes de olhar: entra se o IC95% (bootstrap pareado) do ganho de AUC no LightGBM
#   excluir zero. O ganho é pequeno (~0,003), mas o IC fica acima de zero e a logística ganha na mesma direção: **entra**.
#   É informação conhecida no corte e plausivelmente carrega o risco de falha de pagamento, que difere por meio de cobrança [H].
#   O plano elevado proíbe plano e canal só no k-means das personas; o público (plano) também entra aqui como `publico_P2`.
#   `VARS_MODELO` em `modelo.py` registra a decisão (o notebook confere).
# - **Texto:** pela mesma regra, as 4 variáveis de texto entram se o IC do ganho excluir zero (`backtest.vars_texto`).
#   Quem cita evento ou posta sobre lesão sai mais (taxas em `vars_texto.taxa_rotulo_treino_val`), mas é cruzamento:
#   aponta suspeito, não causa [H].
# - **Um modelo com `publico_P2`** em vez de um por público: AUC igual ou melhor no total e em cada público, com o dobro
#   de dados por árvore.
# - **Calibração:** Platt, salvo se a isotônica reduzir o Brier em mais de 0,0005. Platt tem 2 parâmetros, preserva a
#   ordenação sem empates (a isotônica cria degraus, que embaralham o decil do topo) e é mais estável quando a taxa-base
#   muda entre cortes, que é o nosso caso (reajuste em mar–mai).

# %%
RES["validacao"] = {"desenho": "treino cortes 2026-02-01/03-01/04-01; validação corte 2026-06-01 (rótulo jun–jul)",
                    "metricas": val, "canal": canal, "vars_texto": vars_texto, "um_ou_por_publico": um_ou_dois,
                    "lgbm_n_arvores": N_ARVORES, "lgbm_best_iteration_val": int(es.best_iteration_),
                    "calibracao": cal_val, "calibracao_escolhida": CAL,
                    "regra_calibracao": "isotônica só se reduzir o Brier do LightGBM em > 0,0005; senão Platt"}

# %% [markdown]
# ## 3. Treino final empilhado (jan–mai) e calibração por GroupKFold de usuário

# %%
Xtr, FILL = M.matriz(tr_all)
ytr = tr_all["rotulo"]
finais = {}
for nome in M.MODELOS:
    kw = {"n_estimators": N_ARVORES} if nome == "lgbm" else {}
    finais[nome] = M.ModeloCalibrado(nome, CAL, vars=VARS, **kw).fit(Xtr, ytr, tr_all["user_id"])
    print(nome, "OOF AUC (treino, por usuário):", round(roc_auc_score(ytr, finais[nome].s_oof), 4))

# %% [markdown]
# ## 4. Teste fora do tempo: coorte de 31/07, só o braço controle, com IPW
#
# **Os 254:** quem estava ativo em 31/07 e saiu entre 01 e 10/08 (antes do disparo) não foi sorteado. Eles não têm braço
# e **não** são controle: incluí-los no controle colocaria no teste um grupo que, por construção, já saiu (todos com rótulo 1),
# e misturaria "saiu antes da campanha" com "não recebeu mensagem". O controle é uma amostra sorteada de quem **chegou ativo a
# 10/08**; por isso a taxa-base do teste é condicional a ter sobrevivido os primeiros 9 dias, e fica **abaixo** da taxa da
# coorte. Reportamos a diferença (reconstrução: 254 como estrato à parte, com o próprio rótulo, + controle ponderado).
#
# **IPW:** P(controle | features, público, canal) estimada entre os sorteados da coorte; peso = 1/P, normalizado por público
# para somar o número de sorteados. Como o sorteio foi aleatório, os pesos devem ficar perto de 4 e o equilíbrio já ser bom;
# o IPW corrige o desequilíbrio de acaso e faz o controle representar os sorteados.

# %%
camp = io.campanha()[["user_id", "grupo"]]
te = te_all.merge(camp, on="user_id", how="left")
coorte_toda = base[base["corte"].eq(pd.Timestamp(M.CORTE_TESTE))].merge(camp, on="user_id", how="left")
nao_sorteados = coorte_toda[coorte_toda["grupo"].isna()]
os_254 = {"n": int(len(nao_sorteados)), "por_publico": nao_sorteados["publico"].value_counts().to_dict(),
          "rotulo_1_P1_P2": int(te.loc[te["grupo"].isna(), "rotulo"].sum()),
          "n_P1_P2": int(te["grupo"].isna().sum())}
print(os_254)

sorteados = te[te["grupo"].notna()].reset_index(drop=True)
Xs, _ = M.matriz(sorteados, FILL)
Xps = Xs[VARS]
w_all, ps = M.pesos_ipw(sorteados, Xps, sorteados["grupo"].ne("controle"))
sorteados["peso_ipw"], sorteados["p_controle"] = w_all, ps
ctrl = sorteados[sorteados["grupo"].eq("controle")].reset_index(drop=True)
Xc, _ = M.matriz(ctrl, FILL)
g_ctrl = sorteados["grupo"].eq("controle").astype(int)
equil = pd.DataFrame({c: {"smd_sem_peso": M.smd(Xps[c], g_ctrl), "smd_ipw": M.smd(Xps[c], g_ctrl, w_all)}
                      for c in Xps.columns}).T
print("pesos no controle:", ctrl["peso_ipw"].describe().round(3).to_dict())
print("|SMD| máx sem peso:", round(equil["smd_sem_peso"].abs().max(), 4), "| com IPW:", round(equil["smd_ipw"].abs().max(), 4))
equil.round(4)

# %%
# Efeito dos 254 na taxa-base
tb = {}
for g in M.PUBLICOS_RISCO + ["total"]:
    c = ctrl if g == "total" else ctrl[ctrl["publico"].eq(g)]
    n254 = te[te["grupo"].isna() & (te["publico"].eq(g) if g != "total" else True)]
    sw = c["peso_ipw"].sum()
    t_ipw = float(np.average(c["rotulo"], weights=c["peso_ipw"]))
    reconstr = float((n254["rotulo"].sum() + (c["peso_ipw"] * c["rotulo"]).sum()) / (len(n254) + sw))
    trat = sorteados[sorteados["grupo"].ne("controle") & (sorteados["publico"].eq(g) if g != "total" else True)]
    tb[g] = {"n_controle": int(len(c)), "taxa_controle_sem_peso": float(c["rotulo"].mean()), "taxa_controle_ipw": t_ipw,
             "n_254": int(len(n254)), "taxa_coorte_reconstruida": reconstr, "efeito_254_pp": (reconstr - t_ipw) * 100,
             "taxa_tratados_referencia": float(trat["rotulo"].mean())}
pd.DataFrame(tb).T

# %% [markdown]
# ## 5. Métricas no teste, por público e total (IPW e sem peso)

# %%
P = {nome: finais[nome].predict(Xc) for nome in M.MODELOS}
teste = {}
for nome in M.MODELOS:
    teste[nome] = {"ipw": por_publico(ctrl["rotulo"], P[nome], ctrl["publico"], ctrl["peso_ipw"], n_boot=N_BOOT),
                   "sem_peso": por_publico(ctrl["rotulo"], P[nome], ctrl["publico"], None, n_boot=N_BOOT)}
linhas = []
for nome, r in teste.items():
    for peso, rr in r.items():
        for g, m in rr.items():
            linhas.append({"modelo": nome, "peso": peso, "publico": g, "auc": m["auc"], "auc_lo": m["auc_ic"][0],
                           "auc_hi": m["auc_ic"][1], "pr_auc": m["pr_auc"], "brier": m["brier"],
                           "brier_lo": m["brier_ic"][0], "brier_hi": m["brier_ic"][1], "lift_top10": m["lift_top10"],
                           "captura_top10": m["captura_top10"], "taxa_base": m["taxa_base"], "p_media": m["p_media"], "n": m["n"]})
TAB = pd.DataFrame(linhas)
TAB[TAB["peso"].eq("ipw")].round(4)

# %%
# Curvas de calibração (IPW) por público
curvas = []
for nome in ["logistica", "lgbm"]:
    for g in M.PUBLICOS_RISCO:
        m = ctrl["publico"].eq(g).values
        c = M.curva_calibracao(ctrl["rotulo"][m], P[nome][m], ctrl["peso_ipw"][m], bins=10)
        curvas.append(c.assign(modelo=nome, publico=g))
CURVAS = pd.concat(curvas, ignore_index=True)
ece_teste = {nome: {g: M.ece(ctrl["rotulo"][ctrl["publico"].eq(g)], P[nome][ctrl["publico"].eq(g).values],
                             ctrl["peso_ipw"][ctrl["publico"].eq(g)]) for g in M.PUBLICOS_RISCO} for nome in M.MODELOS}
ece_teste

# %% [markdown]
# **Nível do risco.** No teste o modelo superestima o risco médio (mais em P1). Hipótese inicial: o treino inclui o período
# do reajuste (mar–mai), com taxa de P1 mais alta [H]; as duas sensibilidades abaixo (Platt só no corte de 31/05 e cortes de
# 2025) testam isso. Primeiro: o mesmo escore, com o Platt reajustado só no corte mais recente (31/05).
# É sensibilidade, não troca do modelo: a ordenação (AUC) não muda, só o nível.

# %%
ult = tr_all["corte"].eq(pd.Timestamp(M.CORTES_TREINO[-1])).values
recal = {}
for nome in ["logistica", "lgbm"]:
    cal_u = M.Calibrador(CAL).fit(finais[nome].s_oof[ult], ytr[ult])
    pr = cal_u.transform(finais[nome].score(Xc))
    recal[nome] = {}
    for g in M.PUBLICOS_RISCO + ["total"]:
        m = np.ones(len(ctrl), bool) if g == "total" else ctrl["publico"].eq(g).values
        r = M.metricas(ctrl["rotulo"][m], pr[m], ctrl["peso_ipw"][m], n_boot=0)
        recal[nome][g] = {"p_media": r["p_media"], "taxa_base": r["taxa_base"], "brier": r["brier"],
                          "ece": M.ece(ctrl["rotulo"][m], pr[m], ctrl["peso_ipw"][m])}
pd.DataFrame({(n, g): v for n, d in recal.items() for g, v in d.items()}).T

# %% [markdown]
# ### Recalibração de produção (Platt no controle da coorte de 31/07)
# O escore do modelo não muda; refazemos só o Platt na coorte mais recente com rótulo limpo (controle de 31/07, pesos IPW).
# Para não medir a calibração nos mesmos rótulos usados no ajuste, a probabilidade reportada é **fora da dobra**
# (5 dobras estratificadas por público × rótulo). Comparamos Platt global × Platt por público. As métricas do teste acima
# **não mudam** (são do modelo calibrado no treino); esta seção diz qual calibrador vai para a carteira de hoje.

# %%
def _calib_resumo(y, p, w, pub):
    out = {}
    for g in M.PUBLICOS_RISCO + ["total"]:
        m = np.ones(len(y), bool) if g == "total" else (np.asarray(pub) == g)
        r = M.metricas(np.asarray(y)[m], np.asarray(p)[m], np.asarray(w)[m], n_boot=0)
        out[g] = {"p_media": r["p_media"], "taxa_base": r["taxa_base"], "vies_pp": (r["p_media"] - r["taxa_base"]) * 100,
                  "brier": r["brier"], "auc": r["auc"], "ece": M.ece(np.asarray(y)[m], np.asarray(p)[m], np.asarray(w)[m])}
    return out

yc_, wc_, pc_ = ctrl["rotulo"].values, ctrl["peso_ipw"].values, ctrl["publico"].values
cal_prod = {"antes": _calib_resumo(yc_, P["lgbm"], wc_, pc_)}
oof_rc = {}
for modo, pp in [("global", False), ("por_publico", True)]:
    oof_rc[modo] = M.recalibrar_cv(finais["lgbm"].score(Xc), yc_, wc_, pc_, por_publico=pp)
    cal_prod[f"oof_{modo}"] = _calib_resumo(yc_, oof_rc[modo], wc_, pc_)
MODO_RC = min(["global", "por_publico"], key=lambda k: cal_prod[f"oof_{k}"]["total"]["brier"])
RECAL_PROD = M.RecalibradorProducao(por_publico=(MODO_RC == "por_publico")).fit(finais["lgbm"].score(Xc), yc_, wc_, pc_)
P_RECAL = oof_rc[MODO_RC]  # fora da dobra: é o que vai para a arena (p_lgbm_recal)
cal_prod.update(escolha=MODO_RC, regra="menor Brier fora da dobra (IPW) no total",
                coeficientes={str(g): {"a": float(c.m.a_), "b": float(c.m.b_)} for g, c in RECAL_PROD.cal.items()},
                nota="Platt refeito no controle de 31/07 com pesos IPW; métricas fora da dobra (5 dobras); teste original inalterado")
pd.DataFrame({(k, g): v for k, d in cal_prod.items() if isinstance(d, dict) and "total" in d for g, v in d.items()}).T

# %% [markdown]
# ### Sensibilidade sazonal: cortes de 2025 no treino
# Ago–set já era baixo em 2025. Se parte do viés é sazonal (e não só o reajuste), pôr no treino os cortes cuja janela de
# rótulo cobre ago–set/25 deve baixar o nível previsto no teste. Duas variantes, só LightGBM + Platt (OOF por usuário):
# **A** = treino atual + cortes de fim de jul e fim de ago/25; **B** = treino atual + todos os fins de mês de jan a dez/25.
#
# **Leitura** (números em `backtest.sensibilidade_sazonal` e `backtest.calibracao_producao`): os cortes de 2025 não mexem
# no viés; o Platt refeito no controle de 31/07 zera o viés médio fora da dobra sem mudar a ordenação. Vai para produção
# o Platt de produção (`calibracao_producao.escolha`).

# %%
CORTES_25 = [str(d.date()) for d in pd.date_range("2025-02-01", "2026-01-01", freq="MS")]
b25 = M.base_empilhada(CORTES_25)
b25["corte"] = pd.to_datetime(b25["corte"])
b25 = b25[b25["publico"].isin(M.PUBLICOS_RISCO)].reset_index(drop=True)
b25["rotulo"] = b25["rotulo"].astype(int)
taxa_25 = b25.groupby(["corte", "publico"])["rotulo"].mean().unstack()
variantes = {"A_ago_set_25": ["2025-08-01", "2025-09-01"], "B_ano_2025": CORTES_25}
sazonal = {"atual": _calib_resumo(yc_, P["lgbm"], wc_, pc_)}
for nome_v, cs in variantes.items():
    trv = pd.concat([tr_all, b25[b25["corte"].isin(pd.to_datetime(cs))]], ignore_index=True)
    Xv_, fv_ = M.matriz(trv)
    mv = M.ModeloCalibrado("lgbm", CAL, vars=VARS, n_estimators=N_ARVORES).fit(Xv_, trv["rotulo"], trv["user_id"])
    Xcv, _ = M.matriz(ctrl, fv_)
    sazonal[nome_v] = _calib_resumo(yc_, mv.predict(Xcv), wc_, pc_)
    sazonal[nome_v]["n_treino"] = int(len(trv))
vies = {k: v["total"]["vies_pp"] for k, v in sazonal.items()}
melhor_saz = min(vies, key=lambda k: abs(vies[k]))
sazonal["taxa_rotulo_2025"] = {str(c.date()): {p: float(x) for p, x in r.items()} for c, r in taxa_25.iterrows()}
sazonal["vies_total_pp"] = vies
sazonal["taxa_rotulo_corte_ago_set_25"] = {c: sazonal["taxa_rotulo_2025"][c] for c in ["2025-08-01", "2025-09-01"]}
reduz = abs(vies[melhor_saz]) < abs(vies["atual"]) - 0.5
sazonal["reduz_vies"] = bool(reduz)
sazonal["recomendacao"] = (
    (f"{melhor_saz} reduz o viés no teste; incluir os cortes de 2025 no retreino e manter o Platt de produção. " if reduz else
     "Os cortes de 2025 não reduzem o viés (diferença < 0,5 p.p.): no rótulo de 60 dias, ago–set/25 não foi baixo para P1 "
     "(taxa do corte de 31/07/25 parecida com a do controle de 31/07/26), então o viés não vem da sazonalidade do treino. "
     "O modelo vê a coorte de 31/07/26 com perfil de risco mais alto do que ela realizou [H: deslocamento de covariáveis "
     "ou mudança na relação feature → saída depois do reajuste]. ")
    + "Recomendação: produção = modelo atual + Platt de produção refeito na coorte rotulada mais recente (controle de 31/07), "
      "repetido a cada nova coorte rotulada; cortes de 2025 ficam fora do treino.")
pd.DataFrame({(k, g): v for k, d in sazonal.items() if isinstance(d, dict) and "total" in d for g, v in d.items() if isinstance(v, dict)}).T

# %%
NOME_MOD = {"logistica": "Logística", "arvore": "Árvore", "rf": "Random Forest", "lgbm": "LightGBM"}
cc = CURVAS.assign(Modelo=CURVAS["modelo"].map(NOME_MOD), Público=CURVAS["publico"])
mx = float(max(cc["p_media"].max(), cc["taxa_obs"].max())) * 1.05
def _cal(g):
    d = cc[cc["Público"].eq(g)]
    diag = alt.Chart(pd.DataFrame({"x": [0, mx], "y": [0, mx]})).mark_line(color=DATA["neutro"], strokeDash=[4, 4]).encode(x="x:Q", y="y:Q")
    pts = alt.Chart(d).mark_line(point=True).encode(
        x=alt.X("p_media:Q", title="Probabilidade prevista (média do decil)", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, mx])),
        y=alt.Y("taxa_obs:Q", title="Taxa observada no controle (IPW)", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, mx])),
        color=alt.Color("Modelo:N", scale=alt.Scale(domain=["Logística", "LightGBM"], range=[DATA["neutro"], DATA["valor"]])))
    return alt.layer(diag, pts).properties(width=300, height=300, title=g)
ch_cal = alt.hconcat(_cal("P1"), _cal("P2")).properties(
    title={"text": "Calibração no teste fora do tempo (coorte de 31/07, controle)",
           "subtitle": f"Decis da probabilidade calibrada ({CAL}); linha tracejada = calibração perfeita"})
viz.save_svg(ch_cal, "08_calibracao")
ch_cal

# %%
ta = TAB[TAB["peso"].eq("ipw")].assign(Modelo=lambda d: d["modelo"].map(NOME_MOD),
                                        Público=lambda d: d["publico"].replace({"total": "Total"}))
def _auc(g):
    bc = alt.Chart(ta[ta["Público"].eq(g)]).encode(y=alt.Y("Modelo:N", sort=[NOME_MOD[m] for m in M.MODELOS], title=None))
    return alt.layer(
        bc.mark_rule(color=DATA["neutro"]).encode(x=alt.X("auc_lo:Q", title="AUC (IC95% bootstrap)", scale=alt.Scale(domain=[0.5, 0.8])), x2="auc_hi:Q"),
        bc.mark_point(filled=True, size=70, color=DATA["valor"]).encode(x="auc:Q"),
    ).properties(width=220, height=120, title=g)
ch_auc = alt.hconcat(_auc("P1"), _auc("P2"), _auc("Total")).properties(
    title={"text": "AUC no teste fora do tempo, por modelo e público",
           "subtitle": "Braço controle da coorte de 31/07, ponderado por IPW; barra = IC95% bootstrap"})
viz.save_svg(ch_auc, "08_auc_modelos")
ch_auc

# %% [markdown]
# ## 6. SHAP do LightGBM: importância global e top-3 por cliente

# %%
SV = M.shap_lgbm(finais["lgbm"], Xc)
imp = M.importancia_global(SV)
legivel_c = ctrl[M.LEGIVEIS + M.LEGIVEIS_TEXTO].copy()
TOP3 = M.top_fatores(SV, legivel_c, k=3)
imp_df = imp.rename("shap_abs_medio").reset_index().rename(columns={"index": "feature"})
imp_df["Feature"] = imp_df["feature"].str[2:].map(lambda c: M.DESCRICAO.get(c, (c,))[0].split(" (")[0].split(":")[0])
ch_shap = alt.Chart(imp_df.head(12)).mark_bar(color=DATA["valor"]).encode(
    x=alt.X("shap_abs_medio:Q", title="|SHAP| médio (log-odds)"),
    y=alt.Y("Feature:N", sort="-x", title=None)).properties(width=420, height=300, title={
        "text": "O que mais move o risco no LightGBM",
        "subtitle": "Importância global por SHAP no teste (controle da coorte de 31/07)"})
viz.save_svg(ch_shap, "08_shap_global")
print(TOP3["fator1"].value_counts().head(8).to_dict())
ch_shap

# %% [markdown]
# ## 7. Escolha do modelo e erros por plano e canal

# %%
t_ipw = TAB[TAB["peso"].eq("ipw") & TAB["publico"].eq("total")].set_index("modelo")
ESCOLHIDO = max(M.MODELOS, key=lambda n: val[f"{TAG}|{n}"]["total"]["auc"])  # escolha pela validação, não pelo teste
auc_dif_bt = []
rng = np.random.RandomState(M.SEED + 1)
yv, wv = ctrl["rotulo"].values, ctrl["peso_ipw"].values
for _ in range(N_BOOT):
    i = rng.randint(0, len(yv), len(yv))
    auc_dif_bt.append(roc_auc_score(yv[i], P["lgbm"][i], sample_weight=wv[i]) - roc_auc_score(yv[i], P["logistica"][i], sample_weight=wv[i]))
dif_lgbm_log = {"dif_auc": float(t_ipw.loc["lgbm", "auc"] - t_ipw.loc["logistica", "auc"]),
                "ic": [float(np.percentile(auc_dif_bt, 2.5)), float(np.percentile(auc_dif_bt, 97.5))]}
print(dif_lgbm_log)
t_ipw[["auc", "auc_lo", "auc_hi", "pr_auc", "brier", "lift_top10", "captura_top10"]]

# %%
pe = P[ESCOLHIDO]
erros = []
for (g, c), d in ctrl.assign(p=pe).groupby(["publico", "canal_cobranca"]):
    w = d["peso_ipw"]
    r = {"publico": g, "canal": c, "n": len(d), "taxa_obs": float(np.average(d["rotulo"], weights=w)),
         "p_media": float(np.average(d["p"], weights=w))}
    r["calib_pp"] = (r["p_media"] - r["taxa_obs"]) * 100
    r["brier"] = float(np.average((d["p"] - d["rotulo"]) ** 2, weights=w))
    r["auc"] = float(roc_auc_score(d["rotulo"], d["p"], sample_weight=w)) if d["rotulo"].nunique() == 2 else np.nan
    erros.append(r)
ERR = pd.DataFrame(erros)
# por persona (descritivo)
pers = pd.read_parquet(CACHE / "personas_0731.parquet").set_index("user_id")["persona"]
ctrl["persona"] = ctrl["user_id"].map(pers)
err_pers = ctrl.assign(p=pe).groupby("persona").apply(lambda d: pd.Series({
    "n": len(d), "taxa_obs": np.average(d["rotulo"], weights=d["peso_ipw"]), "p_media": np.average(d["p"], weights=d["peso_ipw"])}))
ERR.round(4)

# %% [markdown]
# **Leitura dos erros** (números em `backtest.erros_plano_canal`): a coluna `calib_pp` é previsto − observado em p.p.
# Sinal positivo = o modelo superestima o risco naquela célula. Cruzamento aponta suspeito, não causa: diferença por canal
# pode vir de falha de pagamento (involuntário), que o modelo só vê pelas recusas dos últimos 90 dias. [H]

# %% [markdown]
# ## 7b. Pontos de operação: matriz de confusão e precisão × recall (controle, IPW)
# Capacidade em pessoas da base sorteada (soma dos pesos IPW): **top 300** (CS) e **top 1.500** (WhatsApp), mais cada decil.
# No total, a fila é única (P1 e P2 juntos); por público, a fila é só daquele público. VP/FP/FN/VN em pessoas da população.

# %%
pontos = {}
for g in ["total"] + M.PUBLICOS_RISCO:
    m = np.ones(len(ctrl), bool) if g == "total" else ctrl["publico"].eq(g).values
    yg, pg, wg = ctrl["rotulo"].values[m], pe[m], ctrl["peso_ipw"].values[m]
    pontos[g] = {"populacao": float(wg.sum()),
                 "top_300_cs": M.ponto_operacao(yg, pg, wg, k=300, n_boot=N_BOOT),
                 "top_1500_whatsapp": M.ponto_operacao(yg, pg, wg, k=1500, n_boot=N_BOOT),
                 "decis": {f"top_{d*10}pct": M.ponto_operacao(yg, pg, wg, frac=d / 10, n_boot=N_BOOT) for d in range(1, 11)}}
pd.DataFrame({(g, k): {c: v[k][c] for c in ["k_populacao", "vp", "fp", "fn", "vn", "precisao", "recall"]}
              for g, v in pontos.items() for k in ["top_300_cs", "top_1500_whatsapp"]}).T.round(3)

# %% [markdown]
# ## 7c. Uplift da campanha por tercil de p̂
# As features são de 01/08, antes do disparo de 10/08: o escore não é afetado pelo braço. Pontuamos tratados e controle
# da coorte (sorteados; os 254 seguem fora) e medimos o uplift absoluto (braço − controle, p.p.) por estrato × tercil de p̂.
# Desfecho na janela da campanha (10/08–30/09): P1 = saiu; P2 = desligou ou saiu. Estratos: mensal (P1, renovação ligada),
# anual ligado ativo e anual ligado parado (`zero_treino_2m`, decisão 30). Tercis definidos dentro de cada estrato.
# Interação: Q de Cochran entre os 3 tercis e diferença T3 − T1. Achado exploratório; n.s. = [H].
#
# **Leitura** (`backtest.uplift_por_tercil.leitura`): o ganho absoluto do desafio (mensal e anual ativo) e do cupom (mensal)
# cresce do tercil de menor para o de maior risco, com efeito relativo parecido; as interações não passam de p < 0,05,
# então é hipótese [H]. No anual parado, qualquer mensagem piora em todos os tercis.

# %%
rc = M.rotulos_em(M.CORTE_TESTE, ini="2026-08-10")[["user_id", "rotulo"]].rename(columns={"rotulo": "y_camp"})
us = sorteados.merge(rc, on="user_id", how="left")
us["p_hat"] = finais[ESCOLHIDO].predict(M.matriz(us, FILL)[0])
us["estrato"] = np.where(us["publico"].eq("P1"), "mensal",
                         np.where(us["zero_treino_2m"].eq(1), "anual ligado parado", "anual ligado ativo"))
us["tercil"] = us.groupby("estrato")["p_hat"].transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=["T1", "T2", "T3"]).astype(str))
upl, linhas_u = {}, []
for est, d in us.groupby("estrato"):
    upl[est] = {}
    for braco in ["desafio", "cupom", "qualquer"]:
        cel = []
        for t in ["T1", "T2", "T3"]:
            dt = d[d["tercil"].eq(t)]
            yt = dt.loc[dt["grupo"].ne("controle") if braco == "qualquer" else dt["grupo"].eq(braco), "y_camp"]
            r = M.uplift(yt, dt.loc[dt["grupo"].eq("controle"), "y_camp"], n_boot=N_BOOT)
            r.update(tercil=t, p_hat_medio=float(dt["p_hat"].mean()), uplift_relativo=r["uplift_pp"] / 100 / r["taxa_c"] if r["taxa_c"] > 0 else np.nan)
            r["sig"] = bool(r["ic_lo_pp"] > 0 or r["ic_hi_pp"] < 0)
            r["marca"] = "" if r["sig"] else "[H]"
            cel.append(r)
            linhas_u.append({"estrato": est, "braco": braco, **r})
        upl[est][braco] = {"tercis": cel, "interacao": M.interacao_tercil(cel)}
UPL = pd.DataFrame(linhas_u)
inter = pd.DataFrame({(e, b_): v["interacao"] for e, d in upl.items() for b_, v in d.items()}).T
UPL[["estrato", "braco", "tercil", "p_hat_medio", "n_t", "n_c", "taxa_c", "uplift_pp", "ic_lo_pp", "ic_hi_pp", "marca"]].round(3)

# %%
inter.round(4)

# %%
n_sig_inter = int((inter["p_Q"] < 0.05).sum())
# Efeito relativo (uplift / taxa do controle) por tercil: se fica parecido entre tercis, o uplift absoluto cresce com p̂
rel = UPL[UPL["estrato"].isin(["mensal", "anual ligado ativo"])].pivot_table(index=["estrato", "braco"], columns="tercil", values="uplift_relativo")
abs_cresce = {f"{e}|{b_}": bool(abs(v["tercis"][2]["uplift_pp"]) > abs(v["tercis"][0]["uplift_pp"]))
              for e, d in upl.items() if e != "anual ligado parado" for b_, v in d.items()}
leitura_uplift = {
    "n_testes_interacao": int(len(inter)), "n_interacao_p_menor_005": n_sig_inter,
    "menor_p_Q": float(inter["p_Q"].min()),
    "uplift_relativo_por_tercil": {f"{e}|{b_}": {t: float(v) for t, v in r.items()} for (e, b_), r in rel.iterrows()},
    "abs_T3_maior_que_T1": abs_cresce,
    "regra": ("se o uplift absoluto não varia com p̂, p entra na π só para ordenar; se cresce com p̂ (efeito relativo "
              "constante), p entra em nível: ganho esperado = p calibrado × efeito relativo do estrato"),
    "recomendacao": (
        "p em nível, com o Platt de produção, como hipótese [H]: nos braços que funcionam (desafio no mensal e no anual "
        "ligado ativo; cupom no mensal) o ganho absoluto cresce do T1 ao T3 com efeito relativo parecido entre tercis, mas "
        "nenhuma interação é significativa (menor p do Q = " + f"{inter['p_Q'].min():.3f}".replace(".", ",") + ", 9 testes, "
        "sem correção). Cupom e conteúdo no anual ativo não reduzem a saída em nenhum tercil. No anual ligado parado o dano é alto em "
        "todos os tercis: o estrato decide (não perturbe), p não entra. Alternativa conservadora, se a banca exigir "
        "significância: uplift médio do estrato em nível e p só para ordenar; a ordem da fila é a mesma nas duas"),
}
leitura_uplift

# %% [markdown]
# ## 8. Arquivo da arena (decisão 31): uma linha por cliente do teste

# %%
arena = ctrl[["user_id", "publico", "persona", "canal_cobranca"] + M.LEGIVEIS + M.LEGIVEIS_TEXTO].copy()
arena = pd.concat([arena, Xc[VARS].reset_index(drop=True)], axis=1)
arena["rotulo"] = ctrl["rotulo"].values
arena["peso_ipw"] = ctrl["peso_ipw"].values
arena["p_lgbm"] = P["lgbm"]
arena["p_lgbm_recal"] = P_RECAL
arena["p_logistica"] = P["logistica"]
arena = pd.concat([arena, TOP3.reset_index(drop=True)], axis=1)
N_ARENA = 2000
rng = np.random.RandomState(M.SEED)
arena["estrato"] = arena["publico"] + "|" + arena["rotulo"].astype(str)
alvo = (arena["estrato"].value_counts(normalize=True) * N_ARENA).round().astype(int)
sel = []
for e, n in alvo.items():
    idx = arena.index[arena["estrato"].eq(e)]
    sel += list(rng.choice(idx, size=min(n, len(idx)), replace=False))
arena["amostra_arena"] = arena.index.isin(sel)
arena["peso_amostra"] = arena["estrato"].map(arena["estrato"].value_counts() / arena.loc[arena["amostra_arena"], "estrato"].value_counts()).where(arena["amostra_arena"])
arena = arena.drop(columns="estrato")
arena.to_parquet(CACHE / "arena_teste.parquet", index=False)
print(len(arena), "linhas;", int(arena["amostra_arena"].sum()), "na amostra")
arena[arena["amostra_arena"]].groupby(["publico", "rotulo"]).size()

# %%
dic = {
    "versao": 2, "fonte": "notebooks/08_backtest.py", "corte": "2026-08-01 00:00 (coorte de 31/07)",
    "janela_rotulo": "01/08/2026 a 30/09/2026",
    "populacao": "braço controle da campanha de 10/08, públicos P1 e P2 (R fora); os 254 que saíram entre 01 e 09/08 não entram",
    "rotulo": {"P1": "1 = saiu (fim da assinatura) na janela", "P2": "1 = desligou a renovação automática ou saiu na janela"},
    "chaves": {"user_id": "id do assinante", "publico": "P1 = mensal com renovação ligada; P2 = anual com renovação ligada",
               "persona": "persona de comportamento em 31/07 (notebook 04, v2)",
               "canal_cobranca": "canal de cobrança (entra no modelo como x_canal_*, web_pix = referência; ver backtest.canal)",
               "peso_ipw": "peso IPW do controle (representa os sorteados do público)",
               "p_lgbm": f"P(churn) do LightGBM calibrado ({CAL}) no treino (jan–mai/26)",
               "p_lgbm_recal": f"P(churn) do LightGBM com Platt de produção ({MODO_RC}) refeito no controle de 31/07, fora da dobra (5 dobras)", "p_logistica": f"P(churn) da regressão logística calibrada ({CAL})",
               "amostra_arena": f"True = amostra estratificada por público × rótulo (~{N_ARENA}, semente {M.SEED})",
               "peso_amostra": "inverso da fração amostrada no estrato público × rótulo",
               "fator1..3 / valor1..3 / shap1..3 / direcao1..3": "top-3 fatores SHAP do LightGBM (log-odds)"},
    "features": {c: {"descricao": M.DESCRICAO[c][0], "unidade": M.DESCRICAO[c][1],
                     "coluna_legivel": c if c in M.LEGIVEIS + M.LEGIVEIS_TEXTO else None, "coluna_modelo": f"x_{c}",
                     "transformacao": ("log1p; 0 se sem evento futuro" if c == "dias_ate_evento" else "log1p") if c in M.LOG else ("preenchida com média do treino se sem treino" if c in M.PROPORCOES else "nenhuma"),
                     "no_modelo": f"x_{c}" in VARS}
                 for c in list(M.LEGIVEIS) + list(M.LEGIVEIS_TEXTO) + ["sem_treino_3m", "publico_P2"] + [f"canal_{k}" for k in M.CANAIS[:-1]]},
    "preenchimento_proporcoes": FILL,
}
(CACHE / "arena_dicionario.json").write_text(json.dumps(dic, ensure_ascii=False, indent=2), encoding="utf-8")
print("ok")

# %% [markdown]
# ## 9. Gravação em `results.json` (seção `backtest`)

# %%
sens254 = {}
for nome in ["logistica", "lgbm"]:
    extra = te[te["grupo"].isna()].reset_index(drop=True)
    Xe, _ = M.matriz(extra, FILL)
    yy = np.r_[ctrl["rotulo"].values, extra["rotulo"].values]
    pp = np.r_[P[nome], finais[nome].predict(Xe)]
    ww = np.r_[ctrl["peso_ipw"].values, np.ones(len(extra))]
    sens254[nome] = {"auc_controle_mais_254": float(roc_auc_score(yy, pp, sample_weight=ww)),
                     "p_media_nos_254": float(finais[nome].predict(Xe).mean())}

out = viz.RES / "backtest.json"
if out.exists():
    out.unlink()
viz.record("backtest", {
    **RES,
    "cortes_treino": M.CORTES_TREINO, "corte_teste": M.CORTE_TESTE,
    "convencao_corte": "corte '31/07' = 2026-08-01 00:00 BRT; features só com dado < corte",
    "n_treino": int(len(tr_all)), "n_usuarios_treino": int(tr_all["user_id"].nunique()),
    "n_coorte_teste_P1_P2": int(len(te_all)), "n_controle_teste": int(len(ctrl)),
    "features_modelo": VARS, "canal": canal, "vars_texto": vars_texto,
    "campos_estaticos": M.CAMPOS_ESTATICOS,
    "calibracao_producao": cal_prod, "sensibilidade_sazonal": sazonal,
    "pontos_operacao": pontos,
    "uplift_por_tercil": {"desfecho": "janela da campanha 10/08–30/09; P1 saiu; P2 desligou ou saiu", "escore": f"{ESCOLHIDO} calibrado, features de 01/08",
                          "estratos": upl, "leitura": leitura_uplift}, "um_ou_por_publico": um_ou_dois["escolha"],
    "calibracao": CAL, "lgbm_n_arvores": N_ARVORES,
    "os_254": os_254, "taxa_base": tb,
    "ipw": {"modelo_propensao": "logística P(controle | features + público + canal) entre os sorteados da coorte",
            "peso_controle": ctrl["peso_ipw"].describe().to_dict(),
            "smd_max_sem_peso": float(equil["smd_sem_peso"].abs().max()), "smd_max_ipw": float(equil["smd_ipw"].abs().max())},
    "teste": teste, "ece_teste_ipw": ece_teste,
    "curva_calibracao": CURVAS.to_dict(orient="records"),
    "modelo_escolhido": ESCOLHIDO, "dif_auc_lgbm_menos_logistica_ipw": dif_lgbm_log,
    "shap_global": imp.to_dict(),
    "erros_plano_canal": ERR.to_dict(orient="records"),
    "erros_persona": err_pers.reset_index().to_dict(orient="records"),
    "sensibilidade_254": sens254, "sensibilidade_recalibracao_ultimo_corte": recal,
    "arena": {"arquivo": "outputs/cache/arena_teste.parquet", "dicionario": "outputs/cache/arena_dicionario.json",
              "n": int(len(arena)), "n_amostra": int(arena["amostra_arena"].sum()), "semente": M.SEED},
})
viz.merge_results()
print("ok")
