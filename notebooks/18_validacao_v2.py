# %% [markdown]
# # 18 · Validação v2: o score resiste fora do tempo?
# **S10 · tarefa 1.1b.** Contrato e pré-registro: `docs/contrato_numeros_s10.md` (seção "1.1b e 1.1c").
#
# **A pergunta:** o score que decide a política v2 (notebook 17) funciona em mais de um momento, contra baselines
# simples, com uma calibração que não foi ajustada no próprio teste? E onde ele erra?
#
# **O que esta versão corrige na validação da v1**
# - A v1 tinha **uma** dobra fora do tempo (controle de 31/07, 342 saídas) e usava o mesmo controle para medir,
#   calibrar e escolher. Aqui são **três dobras**, cada modelo treinado só com cortes cuja janela de rótulo termina
#   antes do teste; o número de manchete é o **agregado pré-registrado**.
# - Dois baselines explícitos: **só calendário** (tempo de casa, dias até a renovação e plano) e **logística**.
# - A calibração é testada como em produção: **Platt ajustado na dobra k e aplicado na k+1, com o mesmo modelo**.
# - Leitura crítica: SHAP agrupado (calendário × comportamento × texto × pagamento), perfis de erro e três clientes
#   reais que atravessam todos os entregáveis.

# %%
import sys; sys.path.insert(0, "../src")
import json
import pickle
import warnings
warnings.filterwarnings("ignore")
import altair as alt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, roc_curve
from vitaliza import io, modelo as M, politica as pl, politica_v2 as pv, validacao as V, viz
from vitaliza.viz import DATA, INK, MUTED
from IPython.display import display

CACHE = io.REPO / "outputs" / "cache"
RES = io.REPO / "outputs" / "results"
SEMENTE, B = 42, 1000
N_ARVORES = 470
R = {k: json.loads((RES / f"{k}.json").read_text(encoding="utf-8"))
     for k in ["backtest", "threshold", "politica_v2", "campanha", "segmentos"]}
TH = R["threshold"]
c = pl.cenario(pl.carregar_premissas(), "base")
assert R["backtest"]["lgbm_n_arvores"] == N_ARVORES


def sc(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def pct(x, d=1):
    return viz.pct(x, d)


def brl(x):
    s = "−" if x < 0 else ""
    return f"{s}R$ {abs(x):,.0f}".replace(",", ".")


def r2(x):
    return f"R$ {x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

# %% [markdown]
# ## 1. As três dobras
# - **A · 01/05** (rótulo de maio a junho): treino nos cortes de 01/02 e 01/03.
# - **B · 01/06** (rótulo de junho a julho): treino de 01/02 a 01/04.
# - **C · 01/08, só o braço controle da campanha, com IPW** (rótulo de agosto a setembro): treino de 01/02 a 01/06, que
#   é exatamente o modelo de produção. O corte de 01/07 fica de fora: a janela dele atravessa a campanha de 10/08.
#
# Hiperparâmetros congelados do backtest (470 árvores). O número de árvores saiu de uma validação em 01/06: a dobra B
# é levemente otimista, e isso fica declarado.

# %%
base = M.base_empilhada(V.CORTES_DISPONIVEIS + [V.DOBRAS["C"]["corte"]])
base["corte"] = pd.to_datetime(base["corte"]).dt.strftime("%Y-%m-%d")
base = base[base["publico"].isin(M.PUBLICOS_RISCO)].reset_index(drop=True)
base["rotulo"] = base["rotulo"].astype(int)
base.to_parquet(CACHE / "base_empilhada_v2.parquet", index=False)
arena = pd.read_parquet(CACHE / "arena_teste.parquet")[["user_id", "peso_ipw", "rotulo", "persona"]]
camp = io.campanha()[["user_id", "grupo"]]


D = {k: V.dados_dobra(base, k, arena, camp) for k in V.DOBRAS}
dobras_info = {k: {"corte": V.DOBRAS[k]["corte"], "nome": V.DOBRAS[k]["nome"], "treino": V.cortes_de_treino(V.DOBRAS[k]["corte"]),
                   "controle_ipw": V.DOBRAS[k]["controle"], "n": int(len(te)), "n_pos": int(te["rotulo"].sum()),
                   "taxa_base": float(np.average(te["rotulo"], weights=te["w"])),
                   "taxa_base_P1": float(np.average(te.loc[te.publico.eq("P1"), "rotulo"], weights=te.loc[te.publico.eq("P1"), "w"])),
                   "taxa_base_P2": float(np.average(te.loc[te.publico.eq("P2"), "rotulo"], weights=te.loc[te.publico.eq("P2"), "w"])),
                   "n_treino": int(len(tr))} for k, (tr, te) in D.items()}
assert dobras_info["C"]["n"] == R["backtest"]["n_controle_teste"]
pd.DataFrame(dobras_info).T[["nome", "treino", "n", "n_pos", "taxa_base", "taxa_base_P1", "taxa_base_P2", "n_treino"]]

# %% [markdown]
# ## 2. Três modelos em cada dobra: só calendário, logística e LightGBM
# Cada modelo é ajustado nos cortes de treino da dobra; a probabilidade vem de um Platt ajustado **no próprio treino**
# (escores fora da dobra por usuário), nunca no teste.

# %%
MODELOS = {"calendario": ("lgbm", V.VARS_CALENDARIO), "logistica": ("logistica", M.VARS_MODELO_V2),
           "lgbm": ("lgbm", M.VARS_MODELO_V2), "lgbm_v1_com_lesao": ("lgbm", M.VARS_MODELO)}
NOME_MODELO = {"calendario": "Só calendário", "logistica": "Logística", "lgbm": "LightGBM (produção)",
               "lgbm_v1_com_lesao": "LightGBM v1 (com lesão)"}
FIT, PRED, RAW, FILLS = {}, {}, {}, {}
for k, (tr, te) in D.items():
    Xtr, fill = M.matriz(tr)
    Xte, _ = M.matriz(te, fill)
    FILLS[k] = fill
    for nm, (alg, vs) in MODELOS.items():
        kw = {"n_estimators": N_ARVORES} if alg == "lgbm" else {}
        mc = M.ModeloCalibrado(alg, "platt", vars=vs, **kw).fit(Xtr, tr["rotulo"], tr["user_id"])
        FIT[(k, nm)] = mc
        RAW[(k, nm)] = mc.score(Xte)
        PRED[(k, nm)] = mc.predict(Xte)
auc_c = roc_auc_score(D["C"][1]["rotulo"], PRED[("C", "lgbm_v1_com_lesao")], sample_weight=D["C"][1]["w"])
assert abs(auc_c - R["backtest"]["teste"]["lgbm"]["ipw"]["total"]["auc"]) < 1e-9, "a v1 na dobra C não reproduz o backtest"
met = {nm: {k: M.metricas(D[k][1]["rotulo"], PRED[(k, nm)], D[k][1]["w"], n_boot=B) for k in D} for nm in MODELOS}
pd.DataFrame({(nm, k): {m: met[nm][k][m] for m in ["auc", "pr_auc", "brier", "lift_top10", "taxa_base"]}
              for nm in MODELOS for k in D}).T.round(3)

# %% [markdown]
# ### Agregado pré-registrado e quanto o comportamento acrescenta
# Bootstrap pareado: em cada rodada, os mesmos clientes reamostrados (dentro de cada dobra) entram nos três modelos.

# %%
POS = {k: dobras_info[k]["n_pos"] for k in D}
rng = np.random.default_rng(SEMENTE)
boot = {nm: {m: [] for m in ["auc", "pr_auc", "brier", "lift"]} for nm in MODELOS}


def _lift(y, p, w):
    return M._top(y, p, w)[0]


for _ in range(B):
    idx = {k: rng.integers(0, len(D[k][1]), len(D[k][1])) for k in D}
    for nm in MODELOS:
        vals = {m: {} for m in ["auc", "pr_auc", "brier", "lift"]}
        for k, i in idx.items():
            y, w, p = D[k][1]["rotulo"].to_numpy()[i], D[k][1]["w"].to_numpy()[i], PRED[(k, nm)][i]
            vals["auc"][k] = roc_auc_score(y, p, sample_weight=w)
            vals["pr_auc"][k] = average_precision_score(y, p, sample_weight=w)
            vals["brier"][k] = brier_score_loss(y, p, sample_weight=w)
            vals["lift"][k] = _lift(y, p, w)
        for m in vals:
            boot[nm][m].append(V.agregar(vals[m], POS))
ic = lambda s: [float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))]  # noqa: E731
agregado = {}
for nm in MODELOS:
    pt = {m: V.agregar({k: met[nm][k][mm] for k in D}, POS)
          for m, mm in [("auc", "auc"), ("pr_auc", "pr_auc"), ("brier", "brier"), ("lift", "lift_top10")]}
    agregado[nm] = {"auc": pt["auc"], "auc_ic": ic(boot[nm]["auc"]), "pr_auc": pt["pr_auc"], "pr_auc_ic": ic(boot[nm]["pr_auc"]),
                    "brier": pt["brier"], "brier_ic": ic(boot[nm]["brier"]), "lift_top10": pt["lift"],
                    "lift_top10_ic": ic(boot[nm]["lift"]), "taxa_base_media": V.agregar({k: dobras_info[k]["taxa_base"] for k in D}, POS)}
d_cal = np.array(boot["lgbm"]["auc"]) - np.array(boot["calendario"]["auc"])
d_log = np.array(boot["lgbm"]["auc"]) - np.array(boot["logistica"]["auc"])
comport = {"dauc_agregado": agregado["lgbm"]["auc"] - agregado["calendario"]["auc"], "dauc_ic": ic(d_cal),
           "por_dobra": {k: met["lgbm"][k]["auc"] - met["calendario"][k]["auc"] for k in D},
           "dpr_auc_agregado": agregado["lgbm"]["pr_auc"] - agregado["calendario"]["pr_auc"],
           "auc_so_calendario": agregado["calendario"]["auc"], "auc_lgbm": agregado["lgbm"]["auc"],
           "fracao_do_ganho_sobre_acaso": (agregado["calendario"]["auc"] - 0.5) / (agregado["lgbm"]["auc"] - 0.5)}
lgbm_log = {"dauc_agregado": agregado["lgbm"]["auc"] - agregado["logistica"]["auc"], "dauc_ic": ic(d_log),
            "por_dobra": {k: met["lgbm"][k]["auc"] - met["logistica"][k]["auc"] for k in D}}
d_lgpd = np.array(boot["lgbm"]["auc"]) - np.array(boot["lgbm_v1_com_lesao"]["auc"])
custo_lgpd = {"decisao": "lesão em posts (dado de saúde, LGPD art. 11) sai do score (decisão 107)",
              "dauc_v2_menos_v1_agregado": agregado["lgbm"]["auc"] - agregado["lgbm_v1_com_lesao"]["auc"], "dauc_ic": ic(d_lgpd),
              "por_dobra": {k: met["lgbm"][k]["auc"] - met["lgbm_v1_com_lesao"][k]["auc"] for k in D}}
print(f"Custo de tirar a lesão: ΔAUC {sc(custo_lgpd['dauc_v2_menos_v1_agregado'], 4)} [{sc(custo_lgpd['dauc_ic'][0], 4)}; "
      f"{sc(custo_lgpd['dauc_ic'][1], 4)}]")
print(f"AUC agregado: LightGBM {sc(agregado['lgbm']['auc'], 3)} [{sc(agregado['lgbm']['auc_ic'][0], 3)}; "
      f"{sc(agregado['lgbm']['auc_ic'][1], 3)}] · logística {sc(agregado['logistica']['auc'], 3)} · só calendário "
      f"{sc(agregado['calendario']['auc'], 3)}.")
print(f"O comportamento acrescenta {sc(comport['dauc_agregado'], 3)} de AUC [{sc(comport['dauc_ic'][0], 3)}; "
      f"{sc(comport['dauc_ic'][1], 3)}]; o calendário sozinho já entrega {pct(comport['fracao_do_ganho_sobre_acaso'], 0)} do "
      f"ganho do LightGBM sobre o acaso. LightGBM − logística: {sc(lgbm_log['dauc_agregado'], 3)} [{sc(lgbm_log['dauc_ic'][0], 3)}; "
      f"{sc(lgbm_log['dauc_ic'][1], 3)}].")
pd.DataFrame(agregado).T[["auc", "auc_ic", "pr_auc", "brier", "lift_top10"]]

# %% [markdown]
# ## 3. Calibração honesta: Platt na dobra k, testado na k+1
# Em produção o Platt foi ajustado no controle de 31/07 e aplicado à carteira de 30/09. Para saber quanto esse passo
# erra, repetimos o mesmo gesto onde há rótulo: o modelo da dobra k pontua a dobra k e a k+1; o Platt ajustado na k
# calibra a k+1. Comparamos com o Platt do treino e com o Platt "trapaceado" (ajustado na própria k+1).

# %%
transf = []
for k, k1 in [("A", "B"), ("B", "C")]:
    mc = FIT[(k, "lgbm")]
    te_k, te_k1 = D[k][1], D[k1][1]
    s_k = RAW[(k, "lgbm")]
    s_k1 = mc.score(M.matriz(te_k1, FILLS[k])[0])
    y1, w1 = te_k1["rotulo"].to_numpy(), te_k1["w"].to_numpy()
    cal_k = M.Calibrador("platt").fit(s_k, te_k["rotulo"].to_numpy(), te_k["w"].to_numpy())
    cal_in = M.Calibrador("platt").fit(s_k1, y1, w1)
    p_tr = mc.cal.transform(s_k1)
    p_k, p_in = cal_k.transform(s_k1), cal_in.transform(s_k1)
    linha = {"de": k, "para": k1, "modelo": f"LightGBM da dobra {k}",
             "taxa_base_k": dobras_info[k]["taxa_base"], "taxa_base_k1": dobras_info[k1]["taxa_base"],
             "drift_taxa_base_pp": 100 * (dobras_info[k1]["taxa_base"] - dobras_info[k]["taxa_base"]),
             "vies_pp_platt_k": V.vies_pp(y1, p_k, w1), "ece_platt_k": M.ece(y1, p_k, w1),
             "vies_pp_platt_treino": V.vies_pp(y1, p_tr, w1), "ece_platt_treino": M.ece(y1, p_tr, w1),
             "vies_pp_in_sample": V.vies_pp(y1, p_in, w1), "ece_in_sample": M.ece(y1, p_in, w1),
             "brier_platt_k": float(brier_score_loss(y1, p_k, sample_weight=w1)),
             "brier_in_sample": float(brier_score_loss(y1, p_in, sample_weight=w1))}
    for pub in ["P1", "P2"]:
        m = te_k1["publico"].eq(pub).to_numpy()
        linha[f"vies_pp_platt_k_{pub}"] = V.vies_pp(y1[m], p_k[m], w1[m])
    transf.append(linha)
transf = pd.DataFrame(transf)
LIM_VIES, LIM_DRIFT = 2.0, 3.0  # pré-registrados (contrato, versão 2)
max_vies = float(transf["vies_pp_platt_k"].abs().max())
max_drift = float(transf["drift_taxa_base_pp"].abs().max())
drift_cortes = {k: float(v) for k, v in base.groupby("corte")["rotulo"].mean().items()}
gatilho = {"regra": "refazer o Platt na última onda rotulada (controle/holdout) quando |viés| > limiar_vies_pp no total ou a "
                    "taxa-base mudar > limiar_drift_pp entre ondas; subir o percentil do cupom quando a precisão observada "
                    "do topo ficar abaixo do break-even por 2 ondas",
           "limiar_vies_pp": LIM_VIES, "limiar_drift_pp": LIM_DRIFT,
           "vies_k_k1_max_observado_pp": max_vies, "drift_max_observado_pp": max_drift,
           "dispararia_nas_dobras": bool(max_vies > LIM_VIES or max_drift > LIM_DRIFT),
           "taxa_rotulo_por_corte_treino": drift_cortes,
           "leitura": ("o percentil protege o volume e o orçamento; o viés move o valor esperado e o p*_cob, por isso o gatilho "
                       "olha a primeira leitura do holdout (semana 10) contra o p médio previsto da carteira")}
display(transf[["de", "para", "drift_taxa_base_pp", "vies_pp_platt_k", "ece_platt_k", "vies_pp_platt_treino", "vies_pp_in_sample"]].round(2)
        .rename(columns={"de": "Calibra em", "para": "Testa em", "drift_taxa_base_pp": "Deriva da taxa-base (p.p.)",
                         "vies_pp_platt_k": "Viés, Platt da dobra k (p.p.)", "ece_platt_k": "ECE, Platt da dobra k",
                         "vies_pp_platt_treino": "Viés, Platt do treino (p.p.)", "vies_pp_in_sample": "Viés in-sample (p.p.)"})
        .set_index(["Calibra em", "Testa em"]))
print(f"Gatilho: |viés| k→k+1 máximo {sc(max_vies, 1)} p.p. (limiar {sc(LIM_VIES, 1)}); drift máximo {sc(max_drift, 1)} p.p. "
      f"(limiar {sc(LIM_DRIFT, 1)}); dispararia? {gatilho['dispararia_nas_dobras']}")

# %% [markdown]
# ## 4. O score na política: cupom e cobertura em cada dobra
# - **Cupom:** o topo do P1 ativo no **mesmo percentil** do t\* (notebook 17). Precisão observada contra o break-even.
# - Valores em R$ por ciclo de 60 dias, reescalados para a carteira operada de 30/09.
# - **Cobertura:** quem tem p ≥ p\*_cob (probabilidade do Platt do treino).
# - Matriz de confusão em pessoas e em R$, reescalada para a carteira operada de 30/09.
# - **Lucro realizado da política v2** por dobra (é a régua do desafiante na 1.1c).

# %%
FRAC = TH["cupom"]["percentil_operacao_P1"]
PRS = {}
BE = TH["cupom"]["precisao_break_even"]
DU = pv.uplift_rel_extra_cupom(c)
R_CUP = c["resgate_r"] * c["custo_cupom_mensal"]
CC = pv.custo_contato_padrao(c)
N_P1_OP = R["politica_v2"]["comparacao"]["carteira"]["n"]
N_COB_OP = TH["cobertura"]["clientes_ciclo"]


def politica_na_dobra(k, p, w_override=None):
    te = D[k][1]
    at = ~te["zero_treino_2m"].astype(bool).to_numpy()
    t = te[at].reset_index(drop=True)
    plano = np.where(t["publico"].eq("P1"), "mensal", "anual")
    Vv = pl.valor_retencao(plano, pl.receita_liquida_mensal(plano, t["canal_cobranca"], c), c)
    w = t["w"].to_numpy()
    lp = V.lucro_por_linha(t["publico"].to_numpy(), t["rotulo"].to_numpy(), np.asarray(p)[at], Vv, c, FRAC, w=w)
    return t, Vv, w, lp


cupom_dobras, conf_cup, conf_cob, lucro_dobras, ERR = [], {}, {}, {}, {}
for k in D:
    t, Vv, w, lp = politica_na_dobra(k, PRED[(k, "lgbm")])
    y = t["rotulo"].to_numpy()
    p1 = t["publico"].eq("P1").to_numpy()
    sel = lp["sel_cupom"]
    rng = np.random.default_rng(SEMENTE)
    prs = []
    idx1 = np.where(p1)[0]
    for _ in range(B):
        i = rng.choice(idx1, len(idx1))
        m = pv.topo(PRED[(k, "lgbm")][~D[k][1]["zero_treino_2m"].astype(bool).to_numpy()][i], FRAC, w[i])
        prs.append((w[i] * y[i])[m].sum() / w[i][m].sum())
    prec = float((w * y)[sel].sum() / w[sel].sum())
    PRS[k] = np.array(prs)
    rec = float((w * y)[sel].sum() / (w * y)[p1].sum())
    cupom_dobras.append({"dobra": k, "nome": V.DOBRAS[k]["nome"], "frac_P1": FRAC, "precisao": prec, "precisao_ic": ic(prs),
                         "recall_no_P1": rec, "break_even": BE, "p_acima_be": float((np.array(prs) > BE).mean()),
                         "n_linhas": int(sel.sum()), "positivos": int(y[sel].sum())})
    # matriz do cupom (P1 ativo), reescalada para o P1 operado
    e1 = N_P1_OP / w[p1].sum()
    u_c = pv.uplift_rel(c, "uplift_mensal_cupom")
    real1 = np.where(sel, u_c * y * Vv - CC - R_CUP, pv.uplift_rel(c, "uplift_mensal_desafio") * y * Vv - CC)
    q = {"vp": (sel & (y == 1)), "fp": (sel & (y == 0)), "fn": (p1 & ~sel & (y == 1)), "vn": (p1 & ~sel & (y == 0))}
    conf_cup[k] = {}
    for kk, m in q.items():
        n_, tot = float(w[m].sum() * e1), float((w * real1)[m].sum() * e1)
        conf_cup[k][kk] = {"n": n_, "brl_total": tot, "brl_por_cliente": tot / n_ if n_ else 0.0}
    conf_cup[k]["soma_brl"] = float(sum(conf_cup[k][kk]["brl_total"] for kk in q))
    conf_cup[k]["precisao"], conf_cup[k]["recall"] = prec, rec
    # matriz da cobertura (P1 + P2 ativos)
    cob = lp["sel_cobertura"]
    e2 = N_COB_OP / w.sum()
    u = np.where(p1, pv.uplift_rel(c, "uplift_mensal_desafio"), pv.uplift_rel(c, "uplift_anual_ativo_desafio"))
    uV = float(np.average(u * Vv, weights=w))
    q2 = {"vp": cob & (y == 1), "fp": cob & (y == 0), "fn": ~cob & (y == 1), "vn": ~cob & (y == 0)}
    real2 = np.where(cob, u * y * Vv - CC, 0.0)
    conf_cob[k] = {}
    for kk, m in q2.items():
        n_, tot = float(w[m].sum() * e2), float((w * real2)[m].sum() * e2)
        conf_cob[k][kk] = {"n": n_, "brl_total": tot, "brl_por_cliente": tot / n_ if n_ else 0.0}
    conf_cob[k]["soma_brl"] = float(sum(conf_cob[k][kk]["brl_total"] for kk in q2))
    conf_cob[k]["precisao"] = float((w * y)[cob].sum() / w[cob].sum())
    conf_cob[k]["recall"] = float((w * y)[cob].sum() / (w * y).sum())
    esc = N_COB_OP / w.sum()
    lucro_dobras[k] = {kk: float((lp[kk] * w).sum() * esc) for kk in ["cobertura", "cupom", "escasso"]}
    lucro_dobras[k]["politica_v2"] = lucro_dobras[k]["cobertura"] + lucro_dobras[k]["cupom"]
    ERR[k] = (t, sel, lp["sel_escasso"], w, y, p1)
prs_all = [d["precisao"] for d in cupom_dobras]
pos_cup = {d["dobra"]: d["positivos"] for d in cupom_dobras}
cupom_agregado = {"precisao": V.agregar({d["dobra"]: d["precisao"] for d in cupom_dobras}, POS),
                  "break_even": BE, "todas_acima_do_be": bool(all(p > BE for p in prs_all)),
                  "ic_inferior_acima_do_be": [d["dobra"] for d in cupom_dobras if d["precisao_ic"][0] > BE]}
agr_b = [V.agregar({k: PRS[k][i] for k in D}, POS) for i in range(B)]
pc = {d_["dobra"]: d_ for d_ in cupom_dobras}
precisao_cupom = {
    "manchete": cupom_agregado["precisao"], "manchete_ic": ic(agr_b),
    "definicao_manchete": "precisão do topo do mensal no percentil de t*, média das três dobras fora do tempo ponderada pelas saídas",
    "dobra_01_05": pc["A"]["precisao"], "dobra_01_06": pc["B"]["precisao"], "dobra_01_08_controle": pc["C"]["precisao"],
    "teste_01_08_controle_notebook_17": TH["cupom"]["precisoes"]["teste_01_08_controle"],
    "esperada_carteira_30_09": TH["cupom"]["precisoes"]["esperada_carteira_30_09"], "break_even": BE}
precisao_cupom["frase_oficial"] = (
    f"A precisão do cupom é {pct(precisao_cupom['manchete'])} (média das três dobras fora do tempo, ponderada pelas saídas; "
    f"IC95% {pct(precisao_cupom['manchete_ic'][0])} a {pct(precisao_cupom['manchete_ic'][1])}). Por dobra: "
    f"{pct(pc['A']['precisao'])} em 01/05, {pct(pc['B']['precisao'])} em 01/06 e {pct(pc['C']['precisao'])} em 01/08 (controle). "
    f"Na carteira de 30/09, o score calibrado prevê {pct(precisao_cupom['esperada_carteira_30_09'])} para o mesmo topo (é a meta "
    f"do KPI). Todas ficam acima do break-even de {pct(BE)}.")
assert abs(precisao_cupom["dobra_01_08_controle"] - precisao_cupom["teste_01_08_controle_notebook_17"]) < 1e-9,     "a dobra 01/08 do notebook 18 tem de bater com a do notebook 17"
print(precisao_cupom["frase_oficial"])
_t = pd.DataFrame(cupom_dobras)
_t["IC95% da precisão"] = [f"{pct(a)} a {pct(b)}" for a, b in _t["precisao_ic"]]
_t["precisao"] = _t["precisao"].map(pct)
_t["recall_no_P1"] = _t["recall_no_P1"].map(pct)
_t["p_acima_be"] = _t["p_acima_be"].map(lambda x: pct(x, 0))
display(_t[["nome", "precisao", "IC95% da precisão", "recall_no_P1", "p_acima_be", "positivos"]].rename(columns={
    "nome": "Dobra", "precisao": "Precisão no topo do cupom", "recall_no_P1": "Recall no P1",
    "p_acima_be": "P(precisão > break-even)", "positivos": "Saídas no topo"}).set_index("Dobra"))
display(pd.DataFrame(lucro_dobras).T.round(0).rename(columns={"cobertura": "Cobertura", "cupom": "Cupom", "escasso": "Contato escasso",
        "politica_v2": "Política v2 (cobertura + cupom)"}).rename_axis("Lucro realizado (R$ por ciclo)"))

# %%
roc_pts, linhas_roc = [], []
for k in D:
    te = D[k][1]
    for nm in ["calendario", "lgbm"]:
        fpr, tpr, _ = roc_curve(te["rotulo"], PRED[(k, nm)], sample_weight=te["w"])
        g = np.linspace(0, 1, 51)
        tp = np.interp(g, fpr, tpr)
        roc_pts.append({"dobra": k, "modelo": nm, "fpr": g.tolist(), "tpr": tp.tolist(), "auc": met[nm][k]["auc"]})
        linhas_roc.append(pd.DataFrame({"fpr": g, "tpr": tp, "Dobra": V.DOBRAS[k]["nome"], "Modelo": NOME_MODELO[nm]}))
dr = pd.concat(linhas_roc)
diag = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(color=MUTED, strokeDash=[4, 3]).encode(x="x:Q", y="y:Q")
roc_ch = alt.Chart(dr).mark_line(strokeWidth=2).encode(
    x=alt.X("fpr:Q", title="Falsos positivos (fração de quem fica)"), y=alt.Y("tpr:Q", title="Recall (fração de quem sai)"),
    color=alt.Color("Modelo:N", scale=alt.Scale(domain=list(NOME_MODELO.values())[::2], range=[DATA["neutro"], DATA["retencao"]]),
                    legend=alt.Legend(orient="top", title=None)),
    strokeDash=alt.StrokeDash("Dobra:N", legend=alt.Legend(orient="top", title="Dobra")))
fig_roc = alt.layer(diag, roc_ch).properties(width=360, height=320, title=alt.Title(
    "ROC nas três dobras: o LightGBM sempre acima do calendário",
    subtitle=[f"AUC agregado {sc(agregado['lgbm']['auc'], 3)} contra {sc(agregado['calendario']['auc'], 3)} só calendário"]))
viz.save_svg(fig_roc, "18_roc_dobras")
# trade-off precisão × recall no P1 (decisão do cupom), por dobra
tro = []
for k in D:
    t, Vv, w, lp = politica_na_dobra(k, PRED[(k, "lgbm")])
    p1 = t["publico"].eq("P1").to_numpy()
    pp = PRED[(k, "lgbm")][~D[k][1]["zero_treino_2m"].astype(bool).to_numpy()][p1]
    yy, ww = t["rotulo"].to_numpy()[p1], w[p1]
    for f in [0.01, 0.02, 0.03, 0.05, FRAC, 0.08, 0.10, 0.15, 0.20, 0.30, 0.50, 1.0]:
        m = pv.topo(pp, f, ww)
        tro.append({"dobra": k, "Dobra": V.DOBRAS[k]["nome"], "frac_P1": f, "precisao": float((ww * yy)[m].sum() / ww[m].sum()),
                    "recall": float((ww * yy)[m].sum() / (ww * yy).sum())})
tro = pd.DataFrame(tro)
be_rule = alt.Chart(pd.DataFrame({"y": [BE]})).mark_rule(color=DATA["risco"], strokeDash=[4, 3]).encode(y="y:Q")
pr_ch = alt.Chart(tro).mark_line(point=True, strokeWidth=2).encode(
    x=alt.X("recall:Q", title="Recall no mensal", axis=alt.Axis(format="%")),
    y=alt.Y("precisao:Q", title="Precisão do topo", axis=alt.Axis(format="%")),
    color=alt.Color("Dobra:N", scale=alt.Scale(range=[DATA["valor"], DATA["retencao"], INK]), legend=alt.Legend(orient="top")))
fig_pr = alt.layer(be_rule, pr_ch).properties(width=360, height=320, title=alt.Title(
    "No topo do mensal, a precisão fica acima do break-even do cupom",
    subtitle=["Linha vermelha: precisão de break-even do cupom · cada ponto é um percentil do P1"]))
viz.save_svg(fig_pr, "18_precisao_recall_dobras")
alt.hconcat(fig_roc, fig_pr).resolve_scale(color="independent", strokeDash="independent")

# %%
V_P1 = TH["valor_reter"]["P1_mix_brl"]
frase = (f"Na cobertura, pesa o recall: deixar passar quem vai sair custa {r2(pv.uplift_rel(c, 'uplift_mensal_desafio') * V_P1)} "
         f"no mensal e o alarme falso, {r2(CC)}; nas três dobras fora do tempo, a cobertura pegou "
         f"{pct(min(conf_cob[k]['recall'] for k in D))} de quem saiu (pior das três). No cupom do mensal, pesa a precisão: cada falso "
         f"positivo queima {r2(R_CUP)} e o acerto rende {r2(DU * V_P1)} a mais que o desafio, mas também paga o resgate; no topo de {pct(FRAC)} do "
         f"mensal, a precisão foi " + ", ".join(f"{pct(d['precisao'])} em {d['nome']}" for d in cupom_dobras)
         + f", contra {pct(BE)} de break-even. Queremos verificar no E1 se o cupom reduz a saída desse grupo além do "
           f"desafio o bastante para pagar o resgate.")
print(frase)

# %% [markdown]
# ## 5. Leitura do modelo: SHAP agrupado
# Quatro grupos: **calendário** (tempo de casa, dias até a renovação, meses como assinante, plano), **comportamento**
# (uso, tendência, social), **texto** (onboarding e posts de lesão) e **pagamento** (recusas, desligou antes, canal de
# cobrança). A pergunta crítica: o score diz **quando** a pessoa pode sair (calendário) ou **por quê** (comportamento)?
# Só o segundo é o que o CRM consegue mover.

# %%
mc_c = FIT[("C", "lgbm")]
Xc = M.matriz(D["C"][1], FILLS["C"])[0]
sv_c = M.shap_lgbm(mc_c, Xc)
with open(CACHE / "modelo_final.pkl", "rb") as fh:
    PROD = pickle.load(fh)
fe = pd.read_parquet(CACHE / "features_30_09.parquet")
risco = fe["publico"].ne("R").to_numpy()
X30 = fe.loc[risco, [f"m_{v}" for v in PROD.vars]].set_axis(PROD.vars, axis=1)
sv_30 = M.shap_lgbm(PROD.m, X30)
grp = {"dobra_C": V.shap_agrupado(sv_c).to_dict(), "carteira_30_09": V.shap_agrupado(sv_30).to_dict()}
for pub in ["P1", "P2"]:
    grp[f"carteira_30_09_{pub}"] = V.shap_agrupado(sv_30[fe.loc[risco, "publico"].eq(pub).to_numpy()]).to_dict()
top_var = sv_30.drop(columns="base").abs().mean().sort_values(ascending=False)
top1 = pd.Series([V.grupo_da_var(v) for v in sv_30.drop(columns="base").abs().idxmax(axis=1)]).value_counts(normalize=True).to_dict()
cal_share = grp["carteira_30_09"].get("calendário", 0.0)
leitura_shap = (f"O calendário responde por {pct(cal_share, 0)} do |SHAP| na carteira de 30/09 ({pct(grp['carteira_30_09_P1'].get('calendário', 0), 0)} "
                f"no mensal) e é o fator nº 1 de {pct(top1.get('calendário', 0), 0)} dos clientes: o score diz sobretudo QUANDO a "
                f"pessoa pode sair (perto da cobrança, nos primeiros meses). O comportamento soma {pct(grp['carteira_30_09'].get('comportamento', 0), 0)} "
                f"e é a parte que o CRM move; texto e pagamento são sinais raros e fortes. Por isso o score ordena e escolhe o "
                f"momento, o estrato da campanha escolhe a oferta, e o comportamento entra no briefing da mensagem; e o baseline "
                f"só-calendário fica no model card como a régua honesta do que o comportamento acrescenta.")
shap_agr = {"grupos": {g: [v[2:] for v in vs] for g, vs in V.GRUPOS_SHAP.items()}, "participacao": grp,
            "fator1_por_grupo_30_09": top1, "top10_variaveis_30_09": {k[2:]: float(v) for k, v in top_var.head(10).items()},
            "leitura": leitura_shap}
print(leitura_shap)
pd.DataFrame(grp).round(3)

# %% [markdown]
# ## 6. Onde o modelo erra, e o que a política faz com cada erro
# Juntamos as três dobras (a C com peso IPW). Duas decisões: o **cupom** (topo do P1) e o **contato escasso** (topo de
# 10%, que é onde a ordem do score mais vale). **FN** = saiu e ficou abaixo do corte; **FP** = ficou e estava acima.
# A "taxa de escape" de um grupo é a fração de quem saiu nele que o corte não pegou.

# %%
linhas_err = []
for k, (t, sel, esc, w, y, p1) in ERR.items():
    tt = t.assign(w=w, y=y, sel_cupom=sel, sel_escasso=esc, dobra=k,
                  fase=V.fase(t["tempo_casa_meses"]), estrato=t["publico"])
    linhas_err.append(tt)
E = pd.concat(linhas_err, ignore_index=True)


def perfil(df, sel_col, por):
    out = {}
    for g, x in df.groupby(por):
        pos = (x.w * x.y).sum()
        out[str(g)] = {"n_w": float(x.w.sum()), "saidas_w": float(pos),
                       "taxa_escape": float((x.w * x.y * ~x[sel_col]).sum() / pos) if pos else None,
                       "fp_sobre_selecionados": float((x.w * (1 - x.y) * x[sel_col]).sum() / (x.w * x[sel_col]).sum())
                       if (x.w * x[sel_col]).sum() else None,
                       "pct_dos_fn": float((x.w * x.y * ~x[sel_col]).sum() / (df.w * df.y * ~df[sel_col]).sum())}
    return out


def medias(df, m):
    cols = ["tempo_casa_meses", "dias_ate_renovacao", "dias_ativos_mes", "tendencia", "recusas_pagto_90d", "posts_3m"]
    return {cc: float(np.average(df.loc[m, cc].fillna(0), weights=df.loc[m, "w"])) for cc in cols}


Ep1 = E[E.estrato.eq("P1")]
erros = {
    "cupom": {"populacao": "P1 ativo, três dobras", "por_fase": perfil(Ep1, "sel_cupom", "fase"),
              "por_canal": perfil(Ep1, "sel_cupom", "canal_cobranca"),
              "por_persona_dobra_C": perfil(Ep1[Ep1.dobra.eq("C")], "sel_cupom", "persona"),
              "perfil_medio": {"VP": medias(Ep1, Ep1.sel_cupom & Ep1.y.eq(1)), "FP": medias(Ep1, Ep1.sel_cupom & Ep1.y.eq(0)),
                               "FN": medias(Ep1, ~Ep1.sel_cupom & Ep1.y.eq(1)), "VN": medias(Ep1, ~Ep1.sel_cupom & Ep1.y.eq(0))}},
    "escasso": {"populacao": "P1 + P2 ativos, três dobras, topo de 10%", "por_estrato": perfil(E, "sel_escasso", "estrato"),
                "por_fase": perfil(E, "sel_escasso", "fase"), "por_canal": perfil(E, "sel_escasso", "canal_cobranca"),
                "por_persona_dobra_C": perfil(E[E.dobra.eq("C")], "sel_escasso", "persona"),
                "perfil_medio": {"VP": medias(E, E.sel_escasso & E.y.eq(1)), "FN": medias(E, ~E.sel_escasso & E.y.eq(1)),
                                 "FP": medias(E, E.sel_escasso & E.y.eq(0))}},
}
fn = erros["escasso"]["perfil_medio"]["FN"]
vp = erros["escasso"]["perfil_medio"]["VP"]
esc_fase = {f: v["taxa_escape"] for f, v in erros["escasso"]["por_fase"].items()}
erros["o_que_a_politica_faz"] = {
    "FN_do_cupom": "saiu sem cupom, mas recebeu o desafio da cobertura: perde-se só o efeito extra do cupom (Δu × V)",
    "FP_do_cupom": f"ficaria e recebeu cupom: custo esperado de R$ {R_CUP:.2f} (resgate); limitado ao topo do mensal e medido no E1",
    "FN_da_cobertura": "quase não existe: a cobertura pega quase todos os ativos (recall ~100%); fica fora quem está parado, de propósito",
    "FP_da_cobertura": f"ficaria e recebeu e-mail: R$ {CC:.2f} (com fadiga [H]); o guardrail de descadastro vigia",
    "FN_do_contato_escasso": "quem sai longe da cobrança e com uso ainda estável: o score (calendário) não vê; o canal escasso "
                             "fica no topo, e esses recebem o e-mail da cobertura",
    "parados": "P2 parado sai mais, mas contato faz sair ainda mais (não perturbe): erro aceito de propósito"}
cp = erros["cupom"]["perfil_medio"]
esc_pub = {f: v["taxa_escape"] for f, v in erros["escasso"]["por_estrato"].items()}
esc_pers = {f: v["taxa_escape"] for f, v in erros["escasso"]["por_persona_dobra_C"].items()}
erros["leitura"] = (f"No mensal, o topo do cupom acerta quem chegou há pouco ({sc(cp['VP']['tempo_casa_meses'], 1)} meses de casa nos "
                    f"acertos contra {sc(cp['FN']['tempo_casa_meses'], 1)} em quem escapa) e quem está perdendo ritmo (tendência "
                    f"{sc(cp['VP']['tendencia'])} contra {sc(cp['FN']['tendencia'])}): quem sai com uso estável e mais tempo de casa "
                    f"passa batido. No contato escasso (topo de 10%), escapam {pct(esc_pub['P1'], 0)} das saídas do mensal e "
                    f"{pct(esc_pub['P2'], 0)} do anual, que decide na renovação, longe do corte. Por fase: "
                    + ", ".join(f"{f} {pct(v, 0)}" for f, v in esc_fase.items() if v is not None)
                    + ". Por persona (dobra C): " + ", ".join(f"{f} {pct(v, 0)}" for f, v in esc_pers.items() if v is not None) + ".")
print(erros["leitura"])
pd.DataFrame(erros["escasso"]["por_fase"]).T.round(3)

# %% [markdown]
# ## 7. Três clientes reais (fio condutor do Deck, do Plano, do app e dos vídeos)
# Um que recebe o **cupom**, um que recebe **só o desafio** e um que fica em **silêncio**. Nada de foto ou biografia:
# só o que está no arquivo. O "limite" diz o que o dado não permite afirmar.

# %%
cart = pd.read_parquet(CACHE / "carteira_v2_30_09.parquet").set_index("user_id")
score = pd.read_parquet(CACHE / "score_30_09.parquet").set_index("user_id")
seg = pd.read_parquet(CACHE / "segmentos_0930.parquet").set_index("user_id")
SAUDE = {"lesao_posts_90d"}  # dado de saúde (LGPD art. 11): não pode ser o fator nº 1 do cliente-fio
cand = cart[cart["e1"].eq("E1-B")].join(score[["fator1_var", "fator2_var", "fator3_var"]])
cand = cand[~cand[["fator1_var", "fator2_var", "fator3_var"]].isin(SAUDE).any(axis=1)]
med = cand["p_churn"].median()
u_cupom = (cand.assign(dist=(cand["p_churn"] - med).abs()).reset_index().sort_values(["dist", "user_id"]).iloc[0]["user_id"])
PAPEIS = {u_cupom: "cupom", "u_003a5b4f": "só desafio", "u_0055bddd": "silêncio"}
assert score.loc[u_cupom, "fator1_var"] not in SAUDE
clientes = []
for u, papel in PAPEIS.items():
    a, s = cart.loc[u], score.loc[u]
    top3 = [{"fator": s[f"fator{j}"], "variavel": s[f"fator{j}_var"], "valor": (None if pd.isna(s[f"valor{j}"]) else float(s[f"valor{j}"])),
             "direcao": s[f"direcao{j}"], "shap": float(s[f"shap{j}"])} for j in (1, 2, 3)]
    exps = [x for x in [a["e1"], a["e2"], a["e3"]] if x]
    limite = {"cupom": "não sabemos se o cupom muda a decisão desta pessoa (só o E1 mede); o score diz quando, não por quê",
              "só desafio": "abaixo do corte do cupom por pouco: num mês com outra calibração poderia cruzar t*; o percentil decide",
              "silêncio": "risco alto, mas o contato faz o anual parado sair mais (campanha); não sabemos se ele ainda usaria o app"}[papel]
    clientes.append({
        "user_id": u, "papel": papel, "publico": a["publico"], "plano": a["plano"], "canal_cobranca": a["canal_cobranca"],
        "segmento": seg.loc[u, "segmento_nome"], "persona": a["persona"], "fase": str(V.fase([s["tempo_casa_meses"]])[0]),
        "tempo_casa_meses": float(s["tempo_casa_meses"]), "dias_ate_renovacao": float(s["dias_ate_renovacao"]),
        "dias_ativos_mes": float(s["dias_ativos_mes"]), "score": float(a["p_churn"]), "percentil_publico": float(a["percentil_publico"]),
        "acima_t_cupom": bool(a["p_churn"] >= TH["cupom"]["t_operacional"]), "top3_shap": top3,
        "decisao": {"acao": a["acao"], "oferta": a["oferta"], "canal": a["canal"], "canal_extra": a["canal_extra"],
                    "experimentos": exps, "camada": a["camada"]},
        "fatores_sensiveis": [t_["fator"] for t_ in top3 if t_["variavel"] in SAUDE],
        "motivo": a["motivo"], "ganho_esperado_brl": float(a["ganho_esperado_brl"]),
        "valor_reter_brl": float(a["valor_retencao_brl"]), "limite": limite})
criterio = ("um cliente por decisão da política v2: cupom (E1-B, sem dado de saúde no top-3 SHAP, o mais perto da mediana do "
            "score do braço), só desafio logo abaixo de t* e silêncio do 'não perturbe' com risco alto (os dois últimos do "
            "rascunho do Board Deck); dados só do arquivo. Fator de saúde (lesão) aparece marcado em fatores_sensiveis e "
            "não é citado na mensagem")
for cl in clientes:
    _d = cl["decisao"]
    print(f"[{cl['papel']}] {cl['user_id']} · {cl['publico']} · {cl['segmento']} · score {sc(cl['score'], 3)} "
          f"(percentil {pct(cl['percentil_publico'], 0)} do público)\n"
          f"    decisão: {_d['acao']}, oferta {_d['oferta']}, canal {_d['canal']}; experimentos {', '.join(_d['experimentos']) or 'nenhum'}\n"
          f"    top-3 SHAP: {'; '.join(t_['fator'] for t_ in cl['top3_shap'])}")

# %% [markdown]
# ## 8. Registro em `results.json`

# %%
viz.record("validacao", {
    "fonte": "notebooks/18_validacao_v2.py; src/vitaliza/validacao.py",
    "pre_registro": {"dobras": "A = 01/05, B = 01/06, C = 01/08 controle (IPW); 01/07 fora (campanha)",
                     "agregado": V.AGREGADO, "baselines": "só calendário (LightGBM, 3 variáveis) e logística (todas)",
                     "calibracao": "Platt na dobra k, testado na k+1 com o mesmo modelo",
                     "gatilho": {"limiar_vies_pp": LIM_VIES, "limiar_drift_pp": LIM_DRIFT},
                     "desafiante": "adota se Δ lucro da política v2 agregado tiver IC95% > 0 e o AUC agregado não piorar",
                     "registro": "docs/contrato_numeros_s10.md, versão 2 (25/11/2026), antes da execução"},
    "dobras": dobras_info,
    "metricas": {nm: met[nm] for nm in MODELOS}, "agregado": agregado,
    "comportamento_acrescenta": comport, "lgbm_menos_logistica": lgbm_log, "custo_lgpd_sem_lesao": custo_lgpd,
    "calibracao": {"transferencias": transf.to_dict(orient="records"), "gatilho": gatilho},
    "cupom_dobras": {"por_dobra": cupom_dobras, "agregado": cupom_agregado}, "precisao_cupom": precisao_cupom,
    "confusao": {"cupom": conf_cup, "cobertura": conf_cob,
                 "base": "contrafactual único 'não fazer nada' em todas as células; a soma das células = lucro realizado da "
                         "camada (cupom: P1 com cupom acima de t* e desafio abaixo; cobertura: desafio para quem passa p*_cob)",
                 "escala": "pessoas da dobra (IPW na C) reescaladas para a carteira operada de 30/09, por ciclo de 60 dias"},
    "roc": roc_pts, "trade_off": tro.to_dict(orient="records"), "frase_precisao_recall": frase,
    "shap_agrupado": shap_agr, "erros": erros, "lucro_dobras": lucro_dobras,
    "figuras": ["outputs/figures/18_roc_dobras.svg", "outputs/figures/18_precisao_recall_dobras.svg"],
})
tese_score = (f"O score escolhe quem recebe o cupom: no topo de {pct(FRAC)} do mensal, a precisão foi "
              + ", ".join(f"{pct(d_['precisao'])} ({d_['nome']})" for d_ in cupom_dobras)
              + f", sempre acima dos {pct(BE)} de break-even; o lucro da camada do cupom por dobra foi "
              + ", ".join(f"{brl(lucro_dobras[k_]['cupom'])} ({V.DOBRAS[k_]['nome']})" for k_ in D) + " por ciclo.")
viz.record("validacao", {"tese_score": tese_score})
viz.record("clientes", {"fonte": "notebooks/18_validacao_v2.py (carteira_v2_30_09, score_30_09, segmentos_0930)",
                        "criterio": criterio, "lista": clientes})
viz.merge_results()
print("gravado: validacao, clientes")
