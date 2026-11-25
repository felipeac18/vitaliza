# %% [markdown]
# # 17 · Política v2: um score, três cortes
# **S10 · núcleo de decisão refeito depois da Aula 7 (24/11).** Contrato das chaves: `docs/contrato_numeros_s10.md`.
#
# **A pergunta do Conselho:** a partir de que score a Vitaliza intervém, com o quê, e quanto isso rende?
#
# **O que mudou desde o Artefato 1.** A v1 cortava no pico da curva de lucro. Como o e-mail quase não custa, o pico
# ficava em quase todo mundo: o modelo "quase não decidia". A Aula 7 trouxe três ideias: o corte é decisão de negócio,
# o erro tem preço diferente em cada ação e a escolha sob incerteza se defende com critérios (Maximin, Laplace,
# Maximax e arrependimento). A v2 aplica isso: **o mesmo score decide três coisas, cada uma com o seu corte.**
#
# | Camada | Ação | Preço do falso positivo | Corte | O que pesa |
# |---|---|---|---|---|
# | 1 · Cobertura | desafio por e-mail + 1 push | e-mail + fadiga [H] | break-even de cobertura p\*_cob | recall |
# | 2 · Cupom | 30% por 3 meses no mensal | resgate × R$ 35,91 | fórmula de break-even t\* | precisão |
# | 3 · Canais escassos | WhatsApp e ligação do CS | custo do canal | não há corte de preço: teste top-N nos tetos | aprender |
#
# **Unidade de tempo (decisão 100): o ciclo de 60 dias.** Cada cliente elegível recebe o ciclo uma vez a cada 60 dias,
# a mesma janela do rótulo e do uplift medido em agosto. A operação roda metade da carteira por mês (sorteio por hash),
# então **um mês em regime = metade de um ciclo**. Todo valor "por ciclo" cobre a carteira inteira; `roi_v2.regime` dá a
# visão mensal.
#
# **Como ler.** Os números saem das células de código e vão para `results.json` (seções `threshold`,
# `politica_v2`, `payoff`, `experimentos_v2`, `roi_v2`). O texto narra a lógica; nenhum número é digitado à mão.
# Premissa sem dado leva **[H]**.

# %%
import sys; sys.path.insert(0, "../src")
import json
import altair as alt
import numpy as np
import pandas as pd
from vitaliza import io, politica as pl, politica_v2 as pv, roi, viz
from vitaliza.viz import DATA, INK, MUTED

CACHE = io.REPO / "outputs" / "cache"
RES = io.REPO / "outputs" / "results"
SEMENTE = 42
T_CORTE = "2026-10-01"  # carteira de 30/09 (corte 01/10 00:00 BRT)
R = {k: json.loads((RES / f"{k}.json").read_text(encoding="utf-8"))
     for k in ["campanha", "politica", "experimentos", "base", "churn", "genai", "backtest"]}
CAMP = R["campanha"]
PREM = pl.carregar_premissas()
c = pl.cenario(PREM, "base")
CANAIS = ["app_store", "google_play", "web_cartao", "web_pix"]
# premissas v2 fora de premissas.json (gravadas em roi_v2.premissas, com origem)
REL = CAMP["religamento_desligados_desafio"]
c["persistencia_phi_anual"] = c["persistencia_phi"]     # [H] sem dado para diferenciar; faixa própria na sensibilidade
c["uplift_email_R"] = REL["efeito"]                     # religamento por e-mail/push em agosto (n.s.)
EXTRA = {"persistencia_phi_anual": c["persistencia_phi_anual"],
         "uplift_email_R": {"pessimista": REL["ic_lo"], "base": REL["efeito"], "otimista": REL["ic_hi"]}}


def brl(x, mil=False):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    s = "−" if x < 0 else ""
    if mil:
        return f"{s}R$ {abs(x)/1000:,.1f} mil".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s}R$ {abs(x):,.0f}".replace(",", ".")


def brl2(x):
    return f"R$ {x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, d=1):
    return viz.pct(x, d)


def num(x):
    return f"{x:,.0f}".replace(",", ".")


def sc(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")

# %% [markdown]
# ## 1. Insumos: a carteira de 30/09 e a dobra rotulada
# - **Carteira de 30/09:** 1 linha por pagante ativo, com o score de produção (LightGBM do backtest + Platt de
#   produção, risco de 60 dias), público, plano, canal de cobrança e dias até a renovação. Se o
#   `score_30_09.parquet` do notebook 11 não estiver no cache, a base é remontada: score da carteira v1
#   (`carteira_30_09.parquet`) + status e renovação recalculados no corte, só com dado anterior a 01/10.
# - **Dobra rotulada 01/08 (controle):** braço controle da campanha no corte de 01/08 (coorte de 31/07), com o
#   desfecho observado em 60 dias e peso IPW, pontuado pelo **modelo de produção v2** (sem a variável de lesão,
#   decisão 107). **Ressalva:** o Platt de produção foi ajustado nela; a precisão observada é honesta, mas o mapa
#   score → probabilidade é in-sample. As outras dobras estão no notebook 18.

# %%
ARQ_SCORE = CACHE / "score_30_09.parquet"
COLS = ["user_id", "publico", "plano", "canal_cobranca", "p_churn", "persona", "zero_treino_2m", "dias_ate_renovacao"]
if ARQ_SCORE.exists():
    base = pd.read_parquet(ARQ_SCORE)[COLS]
    origem_base = "outputs/cache/score_30_09.parquet (notebook 11; regerável sem retreino por tools/regerar_score_30_09.py)"
else:
    from vitaliza import asof, modelo as M
    v1 = pd.read_parquet(CACHE / "carteira_30_09.parquet")[["user_id", "publico", "p_churn", "persona", "parado"]]
    st = (asof.status_em(T_CORTE).drop_duplicates("user_id", keep="last")[["user_id", "plano", "canal_cobranca", "publico"]]
          .rename(columns={"publico": "publico_status"}))
    ex = M.extras_em(T_CORTE)[["user_id", "dias_ate_renovacao"]]
    base = v1.merge(st, on="user_id", how="left").merge(ex, on="user_id", how="left")
    assert base["publico"].eq(base["publico_status"]).all(), "público da carteira ≠ status em 01/10"
    base["zero_treino_2m"] = base.pop("parado").astype(int)
    base = base[COLS]
    origem_base = ("outputs/cache/carteira_30_09.parquet (score de produção, notebook 12) + asof.status_em e "
                   "modelo.extras_em em 01/10 (data room)")
cont = base["publico"].value_counts().to_dict()
assert len(base) == R["base"]["ativos_30_09"] and (cont["P1"], cont["P2"], cont["R"]) == (
    R["base"]["publico_P1"], R["base"]["publico_P2"], R["base"]["publico_R"])
base.to_parquet(CACHE / "base_v2_30_09.parquet", index=False)

d = pl.preparar(base, c)
d["p"] = np.nan_to_num(d["p_churn"].astype(float), nan=0.0)
d["LTV"] = pv.ltv(d["plano"], d["canal_cobranca"], c)
d["holdout"] = pl.sorteio(d["user_id"], "controle") < c["controle_permanente"]
N_ATIVOS = len(d)

arena = pd.read_parquet(CACHE / "arena_teste.parquet")
# score do modelo de produção v2 (sem lesão) na dobra 01/08 (controle), no lugar do p da v1 gravado na arena
import pickle
from vitaliza import modelo as M, validacao as V
with open(CACHE / "modelo_final.pkl", "rb") as fh:
    PROD = pickle.load(fh)
assert "x_lesao_posts_90d" not in PROD.vars, "modelo de produção ainda usa a variável de lesão"
_arq_emp = CACHE / "base_empilhada_v2.parquet"
_bemp = pd.read_parquet(_arq_emp) if _arq_emp.exists() else (
    M.base_em(V.DOBRAS["C"]["corte"]).assign(corte=V.DOBRAS["C"]["corte"]).query("publico in ['P1', 'P2']")
    .assign(rotulo=lambda x: x["rotulo"].astype(int)))
_, _teC = V.dados_dobra(_bemp, "C", arena[["user_id", "peso_ipw", "rotulo", "persona"]], io.campanha()[["user_id", "grupo"]])
_pv2 = pd.Series(PROD.predict(PROD.matriz_controle(_teC)), index=_teC["user_id"].to_numpy())
arena["p_lgbm_recal"] = arena["user_id"].map(_pv2)  # p de produção v2 (Platt de produção), nome da coluna mantido
assert arena["p_lgbm_recal"].notna().all()
arena["plano"] = np.where(arena["publico"].eq("P1"), "mensal", "anual")
arena["parado"] = arena["zero_treino_2m"].astype(bool)
arena["V"] = pl.valor_retencao(arena["plano"], pl.receita_liquida_mensal(arena["plano"], arena["canal_cobranca"], c), c)
arena["LTV"] = pv.ltv(arena["plano"], arena["canal_cobranca"], c)
A12 = arena[~arena["parado"]].reset_index(drop=True)            # P1 + P2 ativos
A1 = A12[A12["publico"].eq("P1")].reset_index(drop=True)          # P1 ativo: a dobra do cupom
print(origem_base)
print(f"Carteira de 30/09: {num(len(d))} clientes (P1 {num(cont['P1'])} · P2 {num(cont['P2'])} · R {num(cont['R'])}). "
      f"Dobra 01/08 (controle): {num(len(A12))} ativos em P1 + P2, dos quais {num(len(A1))} no P1 ativo "
      f"(a dobra do cupom), com {num(int(A1['rotulo'].sum()))} saídas.")

# %% [markdown]
# ## 2. Quanto vale um assinante e quanto vale reter um (definidos uma vez)
# - **LTV de 12 meses** = o que o assinante deixa depois da taxa do canal e do custo de servir (enunciado, seção 03),
#   sem φ e sem desconto temporal [H]. No mensal, a margem de cada mês pesa pela chance de ainda estar lá
#   (churn do retido k); no anual, um ciclo descontado o religamento observado.
# - **Valor de reter (V)** = φ × LTV: a campanha mediu 51 dias, e só a fração φ [H] do efeito vira retenção real.
#   É o V que entra em toda conta de ganho; o LTV entra na fórmula de perda por falso negativo da Aula 7.

# %%
ltv_canal = {k: float(pv.ltv(["mensal"], [k], c)[0]) for k in CANAIS}
LTV_P1_MIX = float(pv.ltv(["mensal"], [None], c)[0])
LTV_P2_MIX = float(pv.ltv(["anual"], [None], c)[0])
V_P1_MIX = float(pv.valor_reter(["mensal"], [None], c)[0])
V_P2_MIX = float(pv.valor_reter(["anual"], [None], c)[0])
assert np.isclose(V_P1_MIX, pl.valor_retencao(["mensal"], pl.receita_liquida_mensal(["mensal"], [None], c), c)[0])
tab_ltv = pd.DataFrame({"LTV 12 meses (mensal)": ltv_canal,
                        "V = φ × LTV (mensal)": {k: c["persistencia_phi"] * v for k, v in ltv_canal.items()}})
tab_ltv.loc["mix de canais"] = [LTV_P1_MIX, V_P1_MIX]
print(f"Anual (mix): LTV {brl(LTV_P2_MIX)}, V {brl(V_P2_MIX)}; φ = {sc(c['persistencia_phi'])}; "
      f"k = {pct(c['churn_pos_retencao_k'])} ao mês; meses de margem do mensal = {sc(pv.meses_mensal(c))}")
tab_ltv.round(2)

# %% [markdown]
# ## 3. Camada 1 · Cobertura: por que aqui pesa o recall
# O desafio por e-mail + push custa centavos; o que pesa no falso positivo é a fadiga [H] (o canal que se gasta para
# o próximo ciclo). O falso negativo custa o que o desafio teria salvo: uplift relativo × V. Como o erro de deixar
# passar é dezenas de vezes mais caro que o alarme falso, o break-even fica perto de zero e quase todo ativo entra.
# Ficam de fora só os que a campanha mostrou que não se deve tocar (anual parado), o holdout e o R.

# %%
U_D, U_A = pv.uplift_rel(c, "uplift_mensal_desafio"), pv.uplift_rel(c, "uplift_anual_ativo_desafio")
FP_COB = pv.custo_contato_padrao(c)
FN_COB_P1, FN_COB_P2 = U_D * V_P1_MIX, U_A * V_P2_MIX
PSTAR_COB_P1 = float(pv.p_star_cobertura(V_P1_MIX, U_D, c))
PSTAR_COB_P2 = float(pv.p_star_cobertura(V_P2_MIX, U_A, c))
ativo = d["publico"].isin(["P1", "P2"]) & ~d["parado"]
d["g_des"] = np.where(ativo, pv.ganho_desafio(d["publico"], d["p"], d["valor_retencao_brl"], c), np.nan)
cob = ativo & (d["g_des"] > 0)
cob_op = cob & ~d["holdout"]
# dobra: a mesma regra (ganho do desafio > 0) com o score da arena
selA = pv.ganho_desafio(A12["publico"], A12["p_lgbm_recal"], A12["V"], c) > 0
m_cob = pv.metricas(A12["rotulo"], selA, A12["peso_ipw"])
cobertura = {
    "p_star_P1": PSTAR_COB_P1, "p_star_P2": PSTAR_COB_P2,
    "formula": "(e-mail + push + fadiga [H]) ÷ (uplift relativo do desafio no estrato × V)",
    "custo_falso_positivo_brl": FP_COB, "custo_falso_negativo_P1_brl": FN_COB_P1,
    "custo_falso_negativo_P2_brl": FN_COB_P2, "razao_fn_fp_P1": FN_COB_P1 / FP_COB,
    "clientes_ciclo": int(cob_op.sum()), "pct_ativos": float(cob_op.sum() / N_ATIVOS),
    "base_pct": "clientes do ciclo (fora do holdout) ÷ 14.753 ativos",
    "acima_do_corte_com_holdout": int(cob.sum()), "pct_ativos_acima_do_corte_com_holdout": float(cob.sum() / N_ATIVOS),
    "abaixo_p_star": int((ativo & ~cob).sum()),
    "precisao": m_cob["precisao"], "recall": m_cob["recall"], "fonte_metricas": "dobra 01/08 (controle), IPW"}
print(f"p*_cob: P1 {pct(PSTAR_COB_P1)} · P2 {pct(PSTAR_COB_P2)}. Falso positivo {brl2(FP_COB)}; falso negativo no "
      f"P1 {brl2(FN_COB_P1)} ({sc(FN_COB_P1 / FP_COB, 0)} vezes mais caro).")
print(f"Cobertura: {num(cob_op.sum())} clientes por ciclo fora do holdout ({pct(cob_op.sum() / N_ATIVOS)} dos ativos); "
      f"na dobra, precisão {pct(m_cob['precisao'])} e recall {pct(m_cob['recall'])}.")

# %% [markdown]
# ## 4. Camada 2 · Cupom: o threshold pela fórmula de break-even
# O cupom não substitui o desafio de graça: ele queima o resgate (r × R$ 35,91) de **todo** mundo que o usa, inclusive
# de quem ficaria. Ele só se paga onde a chance de sair é alta o bastante para que o efeito **extra** sobre o desafio
# compense:
#
# **t\* = (r × R$ 35,91) ÷ (Δu × V)**, com Δu = uplift relativo do cupom menos o do desafio (campanha de 10/08) e
# V = valor de reter do mensal.
#
# - O corte sai da fórmula, não do argmax de uma curva ruidosa. Como V muda com a taxa do canal, t\* muda com ele:
#   a faixa por canal mostra quanto.
# - A curva de lucro do cupom é **chata perto do ótimo**: o cliente marginal vale quase zero. Reportamos a faixa de
#   cortes que entrega ≥ 90% do lucro máximo.
# - **Operação por percentil dentro do P1:** todo mês, o topo X% do P1 por score. Se a calibração derivar, o volume e
#   o orçamento não mudam; a precisão observada do topo é o gatilho para subir ou descer o corte (KPI).

# %%
DU = pv.uplift_rel_extra_cupom(c)
R_CUP = c["resgate_r"] * c["custo_cupom_mensal"]
T_STAR = float(pv.p_star_cupom(V_P1_MIX, c))
T_CANAL = {k: float(pv.p_star_cupom(c["persistencia_phi"] * v, c)) for k, v in ltv_canal.items()}
T_OP = round(T_STAR, 2)
p1_ativo = ativo & d["publico"].eq("P1")
p1_cob, p1_op = cob & d["publico"].eq("P1"), cob_op & d["publico"].eq("P1")
P1 = d[p1_op].reset_index(drop=True)                        # o público operado (fora do holdout)
P1["g_cup"] = pv.ganho_cupom_extra(P1["p"], P1["valor_retencao_brl"], c)
grade = np.round(np.arange(0.10, 0.6001, 0.005), 3)
curva = pd.DataFrame([{"t": t, "clientes": int((P1["p"] >= t).sum()),
                       "pct_P1": float((d.loc[p1_ativo, "p"] >= t).mean()),
                       "lucro_brl": float(P1.loc[P1["p"] >= t, "g_cup"].sum())} for t in grade])
i_max = curva["lucro_brl"].idxmax()
LUCRO_MAX, T_MAX = float(curva.loc[i_max, "lucro_brl"]), float(curva.loc[i_max, "t"])
ok = curva[curva["lucro_brl"] >= 0.9 * LUCRO_MAX]
FAIXA = (float(ok["t"].min()), float(ok["t"].max()))
assert ok["t"].diff().dropna().le(0.0051).all(), "faixa de 90% não é contígua"
LUCRO_T = float(P1.loc[P1["p"] >= T_OP, "g_cup"].sum())
FRAC_T = float((d.loc[p1_ativo, "p"] >= T_OP).mean())        # percentil operado: topo do P1 ativo
acima_op = P1["p"] >= T_OP
V_ACIMA = float(P1.loc[acima_op, "valor_retencao_brl"].mean())
PREC_BE = R_CUP / (DU * V_ACIMA)
print(f"Δu (cupom − desafio, relativo) = {pct(DU)}; r × R$ 35,91 = {brl2(R_CUP)}; V do mensal = {brl2(V_P1_MIX)}")
print(f"t* pela fórmula = {sc(T_STAR, 3)} (por canal: " + ", ".join(f"{k} {sc(v, 3)}" for k, v in T_CANAL.items()) + ")")
print(f"Corte operado {sc(T_OP)}: regra = topo {pct(FRAC_T)} do P1 ativo por score (percentil); no ciclo, "
      f"{num(acima_op.sum())} clientes fora do holdout = {pct(acima_op.sum() / len(P1))} do P1 operado e "
      f"{pct(acima_op.sum() / N_ATIVOS)} dos ativos; lucro do cupom sobre o desafio {brl(LUCRO_T)} por ciclo (máximo da curva "
      f"{brl(LUCRO_MAX)} em {sc(T_MAX, 3)}).")
print(f"Faixa com ≥ 90% do máximo: {sc(FAIXA[0])} a {sc(FAIXA[1])}. Precisão de break-even do grupo: {pct(PREC_BE)}.")

# %% [markdown]
# ### Validação na dobra: a precisão acima de t\* supera o break-even?
# Mesmo percentil dentro do P1 ativo, aplicado à dobra rotulada. A precisão (taxa de saída sem contato no topo) tem
# IC bootstrap reamostrando clientes. Junto, o lucro **realizado** do cupom e das três políticas (desafio para todos =
# "só estrato", cupom para todo o mensal = "ingênua", e a v2), sorteando também os uplifts da campanha.

# %%
CORTES_CUPOM = [0.20, 0.25, T_OP, 0.35, 0.40]
CORTES_CUPOM = sorted(set(round(x, 2) for x in CORTES_CUPOM))
FRAC = {t: float((d.loc[p1_ativo, "p"] >= t).mean()) for t in CORTES_CUPOM}
N_P1_OP = int(p1_op.sum())
cc_ = FP_COB
cupom_custo = R_CUP


def boot_arena(B=2000, semente=SEMENTE):
    rng = np.random.default_rng(semente)
    U = pv.sortear_uplifts(CAMP, B, rng)
    y0, p0_, w0, V0 = (A1[k].to_numpy(float) for k in ["rotulo", "p_lgbm_recal", "peso_ipw", "V"])
    out = []
    for b in range(B + 1):  # b = B: amostra original com os uplifts do base
        if b < B:
            i = rng.integers(0, len(y0), len(y0))
            ud, uc = U["u_d"][b], U["u_c"][b]
        else:
            i, ud, uc = np.arange(len(y0)), U_D, pv.uplift_rel(c, "uplift_mensal_cupom")
        y, p, w, V = y0[i], p0_[i], w0[i], V0[i]
        esc = N_P1_OP / w.sum()
        des = (ud * y * V - cc_) * w
        cup = (uc * y * V - cc_ - cupom_custo) * w
        r_ = {"b": b, "so_estrato": des.sum() * esc, "ingenua": cup.sum() * esc}
        for t, f in FRAC.items():
            m = pv.topo(p, f, w)
            r_[f"v2_{t}"] = (des[~m].sum() + cup[m].sum()) * esc
            r_[f"cupom_{t}"] = (cup[m] - des[m]).sum() * esc
            r_[f"prec_{t}"] = (w * y)[m].sum() / w[m].sum()
            r_[f"recall_{t}"] = (w * y)[m].sum() / (w * y).sum()
        out.append(r_)
    t = pd.DataFrame(out)
    return t[t.b < B], t[t.b == B].iloc[0]


BOOT, PONTO = boot_arena()
ic = lambda s: [float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))]  # noqa: E731
val = []
for t in CORTES_CUPOM:
    m = pv.metricas(A1["rotulo"], pv.topo(A1["p_lgbm_recal"], FRAC[t], A1["peso_ipw"]), A1["peso_ipw"])
    val.append({"t": t, "frac_P1": FRAC[t], "precisao": float(PONTO[f"prec_{t}"]), "precisao_ic": ic(BOOT[f"prec_{t}"]),
                "p_precisao_acima_be": float((BOOT[f"prec_{t}"] > PREC_BE).mean()),
                "recall": float(PONTO[f"recall_{t}"]), "recall_ic": ic(BOOT[f"recall_{t}"]),
                "lucro_cupom_arena_brl": float(PONTO[f"cupom_{t}"]), "lucro_cupom_arena_ic": ic(BOOT[f"cupom_{t}"]),
                "lucro_cupom_carteira_brl": float(P1.loc[P1["p"] >= t, "g_cup"].sum()),
                "n_linhas": m["n_linhas"], "positivos": m["positivos_linhas"]})
val = pd.DataFrame(val)
v_t = val.set_index("t").loc[T_OP]
validacao = {"dobra": "01/08 (controle): controle da campanha no corte de 01/08, rótulo de 60 dias, peso IPW (P1 ativo)",
             "corte": T_OP, "frac_P1": FRAC[T_OP], "precisao": float(v_t["precisao"]),
             "precisao_ic": list(v_t["precisao_ic"]), "precisao_break_even": PREC_BE,
             "p_bootstrap_precisao_acima_be": float(v_t["p_precisao_acima_be"]),
             "passa": bool(v_t["precisao"] > PREC_BE), "ic_inferior_acima_be": bool(v_t["precisao_ic"][0] > PREC_BE),
             "n_linhas": int(v_t["n_linhas"]), "positivos": int(v_t["positivos"]),
             "ressalva": "Platt de produção ajustado nesta mesma dobra; a 1.1b repete em dobras temporais (k → k+1)",
             "por_corte": val.drop(columns=[]).to_dict(orient="records")}
print(f"No corte {sc(T_OP)}: precisão observada {pct(v_t['precisao'])} [IC95% {pct(v_t['precisao_ic'][0])}; "
      f"{pct(v_t['precisao_ic'][1])}] contra break-even {pct(PREC_BE)}; P(precisão > break-even) = "
      f"{pct(v_t['p_precisao_acima_be'], 0)} ({int(v_t['positivos'])} saídas em {int(v_t['n_linhas'])} clientes da dobra).")
val.round(3)

# %%
base_ch = alt.Chart(curva.assign(lucro_mil=curva.lucro_brl / 1000)).mark_line(color=DATA["retencao"], strokeWidth=2.5).encode(
    x=alt.X("t:Q", title="Corte do cupom (score mínimo no P1)", scale=alt.Scale(domain=[0.10, 0.60], nice=False, zero=False)),
    y=alt.Y("lucro_mil:Q", title="Lucro do cupom sobre o desafio (R$ mil por ciclo de 60 dias)"))
faixa_ch = alt.Chart(pd.DataFrame({"a": [FAIXA[0]], "b": [FAIXA[1]]})).mark_rect(color=DATA["retencao"], opacity=0.12).encode(
    x="a:Q", x2="b:Q")
regra = alt.Chart(pd.DataFrame({"t": [T_STAR], "rot": [f"t* = {sc(T_STAR)} (fórmula)"]})).mark_rule(
    color=INK, strokeDash=[4, 3]).encode(x="t:Q")
rot = alt.Chart(pd.DataFrame({"t": [T_STAR], "y": [LUCRO_MAX / 1000], "rot": [f"t* = {sc(T_STAR)} (fórmula)"]})).mark_text(
    align="left", dx=6, dy=-8, color=INK, fontWeight=600).encode(x="t:Q", y="y:Q", text="rot:N")
pts = val.assign(lo=[a[0] / 1000 for a in val.lucro_cupom_arena_ic], hi=[a[1] / 1000 for a in val.lucro_cupom_arena_ic],
                 m=val.lucro_cupom_arena_brl / 1000)
err = alt.Chart(pts).mark_rule(color=DATA["valor"]).encode(x="t:Q", y="lo:Q", y2="hi:Q")
dot = alt.Chart(pts).mark_point(color=DATA["valor"], filled=True, size=60).encode(x="t:Q", y="m:Q")
zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=MUTED).encode(y="y:Q")
fig_curva = alt.layer(faixa_ch, zero, base_ch, err, dot, regra, rot).properties(
    width=620, height=300, title=alt.Title("O cupom só se paga no topo do mensal, e a curva é chata perto do ótimo",
    subtitle=["Linha: lucro esperado na carteira de 30/09 · faixa: ≥ 90% do máximo · pontos azuis: lucro realizado na "
              "dobra 01/08 (controle) com IC95%"]))
viz.save_svg(fig_curva, "17_cupom_curva")
fig_curva

# %% [markdown]
# ## 5. O modelo evita prejuízo: ingênua × só estrato × v2
# Três políticas para o mensal ativo, todas contra "não contatar":
# - **Só estrato (sem modelo):** desafio para todo o P1 ativo.
# - **Ingênua:** cupom para todo o P1 ativo (a resposta intuitiva de "dar desconto para quem pode sair").
# - **v2:** desafio para todos e cupom só acima de t\*.
#
# Na carteira, o IC90 vem da incerteza dos uplifts da campanha; na dobra, das pessoas e dos uplifts juntos.

# %%
B_CART = 10000
U = pv.sortear_uplifts(CAMP, B_CART, np.random.default_rng(SEMENTE))
pV_all = float((P1["p"] * P1["valor_retencao_brl"]).sum())
pV_acima = float((P1.loc[acima_op, "p"] * P1.loc[acima_op, "valor_retencao_brl"]).sum())
n1, n_ac = len(P1), int(acima_op.sum())
U_C = pv.uplift_rel(c, "uplift_mensal_cupom")


def pols(ud, uc):
    so = ud * pV_all - n1 * FP_COB
    ing = uc * pV_all - n1 * FP_COB - n1 * R_CUP
    v2 = ud * (pV_all - pV_acima) + uc * pV_acima - n1 * FP_COB - n_ac * R_CUP
    return so, ing, v2


so0, ing0, v20 = pols(U_D, U_C)
so_b, ing_b, v2_b = pols(U["u_d"].to_numpy(), U["u_c"].to_numpy())
ic90 = lambda s: [float(np.percentile(s, 5)), float(np.percentile(s, 95))]  # noqa: E731
comp_cart = {"populacao": "P1 ativo na cobertura, fora do holdout", "n": n1, "n_cupom_v2": n_ac,
             "so_estrato_brl": so0, "ingenua_cupom_todos_brl": ing0, "politica_v2_brl": v20,
             "v2_menos_ingenua_brl": v20 - ing0, "v2_menos_so_estrato_brl": v20 - so0,
             "ingenua_menos_so_estrato_brl": ing0 - so0,
             "ic90": {"so_estrato": ic90(so_b), "ingenua": ic90(ing_b), "v2": ic90(v2_b),
                      "v2_menos_ingenua": ic90(v2_b - ing_b), "v2_menos_so_estrato": ic90(v2_b - so_b),
                      "ingenua_menos_so_estrato": ic90(ing_b - so_b)},
             "p_v2_maior_que_ingenua": float((v2_b > ing_b).mean()), "p_v2_maior_que_so_estrato": float((v2_b > so_b).mean()),
             "fonte_ic": "uplifts sorteados das taxas da campanha (politica_v2.sortear_uplifts), B = 10.000"}
comp_arena = {"dobra": validacao["dobra"], "escala": "somas ponderadas reescaladas para o P1 operado",
              "so_estrato_brl": float(PONTO["so_estrato"]), "ingenua_cupom_todos_brl": float(PONTO["ingenua"]),
              "politica_v2_brl": float(PONTO[f"v2_{T_OP}"]),
              "v2_menos_ingenua_brl": float(PONTO[f"v2_{T_OP}"] - PONTO["ingenua"]),
              "v2_menos_so_estrato_brl": float(PONTO[f"v2_{T_OP}"] - PONTO["so_estrato"]),
              "ic95": {"so_estrato": ic(BOOT["so_estrato"]), "ingenua": ic(BOOT["ingenua"]), "v2": ic(BOOT[f"v2_{T_OP}"]),
                       "v2_menos_ingenua": ic(BOOT[f"v2_{T_OP}"] - BOOT["ingenua"]),
                       "v2_menos_so_estrato": ic(BOOT[f"v2_{T_OP}"] - BOOT["so_estrato"])},
              "B": int(len(BOOT))}
MPC = pv.MESES_POR_CICLO
orc_ing = {"n_cupons_ciclo": n1, "reserva_100pct_ciclo_brl": n1 * c["custo_cupom_mensal"], "esperado_ciclo_brl": n1 * R_CUP,
           "reserva_100pct_mes_brl": n1 * c["custo_cupom_mensal"] / MPC, "esperado_mes_brl": n1 * R_CUP / MPC,
           "orcamento_mes_brl": c["orcamento_crm_mes"],
           "fracao_orcamento_esperada_mes": n1 * R_CUP / MPC / c["orcamento_crm_mes"],
           "fracao_orcamento_reserva_mes": n1 * c["custo_cupom_mensal"] / MPC / c["orcamento_crm_mes"]}
# onde o score vale mais: um canal escasso (topo de 10% da base) SE ele tiver o efeito relativo do desafio [H]
F10 = 0.10 * N_ATIVOS / ativo.sum()
ESC12 = cob_op.sum() / A12["peso_ipw"].sum()


def _escasso(y, p_, w, V_, pub, ud, ua):
    g_ = np.where(pub == "P1", ud, ua) * y * V_
    m = pv.topo(p_, F10, w)
    return ((w * g_)[m].sum() - F10 * (w * g_).sum()) * ESC12


a12 = {k: A12[k].to_numpy() for k in ["rotulo", "p_lgbm_recal", "peso_ipw", "V", "publico"]}
esc_pt = _escasso(a12["rotulo"].astype(float), a12["p_lgbm_recal"], a12["peso_ipw"], a12["V"], a12["publico"], U_D, U_A)
rng_e = np.random.default_rng(SEMENTE + 5)
U_e = pv.sortear_uplifts(CAMP, 1000, rng_e)
esc_b = []
for b in range(1000):
    i = rng_e.integers(0, len(A12), len(A12))
    esc_b.append(_escasso(a12["rotulo"][i].astype(float), a12["p_lgbm_recal"][i], a12["peso_ipw"][i], a12["V"][i],
                          a12["publico"][i], U_e["u_d"][b], U_e["u_a"][b]))
valor_escasso = {"frac_base": 0.10, "delta_brl": float(esc_pt), "ic95": ic(esc_b),
                 "definicao": "benefício do topo de 10% da base por score − o de 10% sorteados, por ciclo, se o canal escasso "
                              "tiver o efeito relativo do desafio [H]; custos iguais nas duas escolhas",
                 "condicao": "só vale se o E2 (WhatsApp) ou o E3 (CS) mostrarem efeito; hoje o efeito desses canais é zero no base",
                 "dobra": validacao["dobra"]}
print(f"Score num canal escasso (se E2/E3 provarem efeito): {brl(esc_pt)} por ciclo [IC95% {brl(ic(esc_b)[0])}; {brl(ic(esc_b)[1])}]")
print(f"Carteira (P1, por ciclo): só estrato {brl(so0)} · ingênua {brl(ing0)} · v2 {brl(v20)}.")
print(f"v2 − ingênua = {brl(v20 - ing0)} [IC90 {brl(ic90(v2_b - ing_b)[0])}; {brl(ic90(v2_b - ing_b)[1])}]; "
      f"v2 − só estrato = {brl(v20 - so0)} [IC90 {brl(ic90(v2_b - so_b)[0])}; {brl(ic90(v2_b - so_b)[1])}].")
print(f"Dobra: v2 − ingênua = {brl(comp_arena['v2_menos_ingenua_brl'])} [IC95 {brl(comp_arena['ic95']['v2_menos_ingenua'][0])}; "
      f"{brl(comp_arena['ic95']['v2_menos_ingenua'][1])}].")
print(f"Ingênua no orçamento: {num(n1)} cupons por ciclo = {brl(orc_ing['esperado_mes_brl'])} esperados por mês "
      f"({pct(orc_ing['fracao_orcamento_esperada_mes'], 0)} dos R$ 40 mil) e {brl(orc_ing['reserva_100pct_mes_brl'])} por mês "
      f"se todos resgatarem.")

# %%
dp = pd.DataFrame([
    {"Política": "Só estrato (desafio a todos)", "v": so0, "lo": ic90(so_b)[0], "hi": ic90(so_b)[1], "cor": "neutro"},
    {"Política": "Ingênua (cupom a todo o mensal)", "v": ing0, "lo": ic90(ing_b)[0], "hi": ic90(ing_b)[1], "cor": "risco"},
    {"Política": f"v2 (cupom acima de {sc(T_OP)})", "v": v20, "lo": ic90(v2_b)[0], "hi": ic90(v2_b)[1], "cor": "retencao"}])
for k in ["v", "lo", "hi"]:
    dp[k] = dp[k] / 1000
esc_c = alt.Scale(domain=["neutro", "risco", "retencao"], range=[DATA["neutro"], DATA["risco"], DATA["retencao"]])
barras = alt.Chart(dp).mark_bar(size=34).encode(
    y=alt.Y("Política:N", sort=None, title=None), x=alt.X("v:Q", title="Lucro no mensal (R$ mil por ciclo de 60 dias, contra não contatar)"),
    color=alt.Color("cor:N", scale=esc_c, legend=None))
erros = alt.Chart(dp).mark_rule(color=INK).encode(y=alt.Y("Política:N", sort=None), x="lo:Q", x2="hi:Q")
txt = alt.Chart(dp).mark_text(align="left", dx=8, fontWeight=600, color=INK).encode(
    y=alt.Y("Política:N", sort=None), x="hi:Q", text=alt.Text("v:Q", format=",.1f"))
fig_pol = alt.layer(barras, erros, txt).properties(width=560, height=150, title=alt.Title(
    "O modelo evita prejuízo: o cupom a todo o mensal destrói valor",
    subtitle=["Carteira de 30/09, P1 ativo fora do holdout · barra de erro: IC90 dos uplifts da campanha"]))
viz.save_svg(fig_pol, "17_politicas")
fig_pol

# %% [markdown]
# ## 6. Camada 3 · WhatsApp e CS: testes top-N, não camadas de preço
# A campanha de agosto só testou push e e-mail. WhatsApp (R$ 0,40, teto de 1.500 por mês) e ligação do CS (R$ 18, teto
# de 300) não têm uplift medido, então não existe corte de preço defensável para eles. O score faz o que sabe fazer:
# **ordenar**. A escada fica: CS para o topo 300, WhatsApp para os 1.500 seguintes, e-mail para todos, cada canal novo
# em teste 50/50 contra "só e-mail". Duas perguntas por canal:
# - Se o canal repetisse o efeito relativo do desafio, qual precisão o pagaria? (break-even de precisão)
# - Com a precisão que o topo realmente tem, qual efeito relativo extra o canal precisa ter? (uplift mínimo)

# %%
cobop = d[cob_op].copy()
cobop = cobop.iloc[np.lexsort((cobop["user_id"].to_numpy(), -cobop["p"].to_numpy()))].reset_index(drop=True)
N_CS, N_WA = int(c["teto_cs_mes"]), int(c["teto_whatsapp_mes"])
F_CS, F_WA = N_CS / len(cobop), (N_CS + N_WA) / len(cobop)
grp_cs, grp_wa = cobop.iloc[:N_CS], cobop.iloc[N_CS:N_CS + N_WA]


def banda(df, f_lo, f_hi):
    return pv.topo(df["p_lgbm_recal"], f_hi, df["peso_ipw"]) & ~(pv.topo(df["p_lgbm_recal"], f_lo, df["peso_ipw"])
                                                                if f_lo > 0 else np.zeros(len(df), bool))


A12c = A12[selA].reset_index(drop=True)  # a dobra restrita à cobertura (mesma regra)


def boot_banda(f_lo, f_hi, B=2000, semente=SEMENTE):
    rng = np.random.default_rng(semente)
    y0, p0_, w0 = (A12c[k].to_numpy(float) for k in ["rotulo", "p_lgbm_recal", "peso_ipw"])
    pr = []
    for _ in range(B):
        i = rng.integers(0, len(y0), len(y0))
        y, p, w = y0[i], p0_[i], w0[i]
        m = pv.topo(p, f_hi, w) & ~(pv.topo(p, f_lo, w) if f_lo > 0 else np.zeros(len(p), bool))
        pr.append((w * y)[m].sum() / w[m].sum())
    m = banda(A12c, f_lo, f_hi)
    mt = pv.metricas(A12c["rotulo"], m, A12c["peso_ipw"])
    return mt, ic(pr)


def canal_topn(nome, grp, custo, f_lo, f_hi):
    mt, icp = boot_banda(f_lo, f_hi)
    Vb = float(grp["valor_retencao_brl"].mean())
    ub = float(np.where(grp["publico"].eq("P1"), U_D, U_A).mean())
    return {"canal": nome, "custo_brl": custo, "teto_mes": int(c["teto_cs_mes"] if nome == "ligacao_cs" else c["teto_whatsapp_mes"]),
            "populacao": f"posições {int(f_lo * len(cobop)) + 1} a {int(round(f_hi * len(cobop)))} da cobertura por score",
            "n": int(len(grp)), "score_min": float(grp["p"].min()), "p_medio": float(grp["p"].mean()),
            "pct_P1": float(grp["publico"].eq("P1").mean()), "valor_reter_medio_brl": Vb, "uplift_rel_desafio_medio": ub,
            "precisao": mt["precisao"], "precisao_ic": icp, "recall_na_cobertura": mt["recall"],
            "p_star_se_uplift_desafio": float(pv.p_star_canal(custo, Vb, ub, c)),
            "uplift_rel_minimo": pv.uplift_minimo_canal(custo, mt["precisao"], Vb, c),
            "uplift_rel_minimo_ic": [pv.uplift_minimo_canal(custo, icp[1], Vb, c), pv.uplift_minimo_canal(custo, icp[0], Vb, c)]}


canais = {"cs": canal_topn("ligacao_cs", grp_cs, c["custo_cs"], 0.0, F_CS),
          "whatsapp": canal_topn("whatsapp", grp_wa, c["custo_whatsapp"], F_CS, F_WA)}
for k, v in canais.items():
    print(f"{k}: precisão {pct(v['precisao'])} [{pct(v['precisao_ic'][0])}; {pct(v['precisao_ic'][1])}] · "
          f"break-even se repetir o desafio {pct(v['p_star_se_uplift_desafio'])} · uplift relativo mínimo "
          f"{pct(v['uplift_rel_minimo'])} (desafio: {pct(v['uplift_rel_desafio_medio'])}; cupom: {pct(U_C)})")

# %% [markdown]
# ### A oferta do anual (1 mês grátis no fim do ciclo, R$ 25): precificada como o cupom
# Mesma fórmula de break-even, com o efeito EXTRA da oferta anual sobre o desafio no anual ativo (campanha de 10/08).

# %%
EA, ED = CAMP["anual_ligado_ativo_cupom"], CAMP["anual_ligado_ativo_desafio"]
taxa_ca = ED["p_c"]
du_anual = (-(EA["efeito"]) - (-ED["efeito"])) / taxa_ca          # redução relativa extra do cupom anual sobre o desafio
terc_a = R["backtest"]["uplift_por_tercil"]["estratos"]["anual ligado ativo"]
t3a = {k: terc_a[k]["tercis"][2]["uplift_pp"] for k in ["desafio", "cupom"]}
p2op = d[cob_op & d["publico"].eq("P2")]
topo_p2 = p2op[p2op["p"] >= p2op["p"].quantile(1 - FRAC_T)]
g_anual = du_anual * topo_p2["p"] * topo_p2["valor_retencao_brl"] - c["resgate_r"] * c["custo_cupom_anual"]
oferta_anual = {
    "oferta": "1 mês grátis no fim do ciclo anual (R$ 25 de receita abatida; enunciado, seção 03)",
    "efeito_cupom_anual_ativo_pp": 100 * EA["efeito"], "ic_pp": [100 * EA["ic_lo"], 100 * EA["ic_hi"]],
    "efeito_desafio_anual_ativo_pp": 100 * ED["efeito"],
    "efeito_cupom_anual_ligado_todo_pp": 100 * CAMP["anual_ligado_cupom"]["efeito"],
    "sig_holm_anual_ligado_todo": CAMP["anual_ligado_cupom"]["sig_holm"],
    "du_rel_extra_sobre_desafio": float(du_anual),
    "tercil_maior_risco_pp": {"cupom": t3a["cupom"], "desafio": t3a["desafio"]},
    "break_even_p": None if du_anual <= 0 else float(c["resgate_r"] * c["custo_cupom_anual"] / (du_anual * V_P2_MIX)),
    "topo_P2_mesmo_percentil": {"n_ciclo": int(len(topo_p2)), "p_medio": float(topo_p2["p"].mean()),
                                "lucro_sobre_desafio_brl": float(g_anual.sum())},
    "decisao": "excluída",
    "motivo": ("na campanha, a oferta anual aumentou o desligamento (anual ligado: efeito positivo e significativo após Holm) "
               "e ficou pior que o desafio em todos os tercis de risco; o efeito extra sobre o desafio é negativo, então "
               "não existe break-even. Não vira E6: testar exporia o anual a um dano já medido em sorteio")}
print(f"Oferta anual: efeito extra sobre o desafio = {pct(du_anual)} (relativo); no topo do P2, {brl(g_anual.sum())} por ciclo. "
      f"Decisão: {oferta_anual['decisao']}.")

# %% [markdown]
# ## 7. Tabela única por corte, matriz de confusão em R$ e a frase de precisão × recall
# **Perda por falso negativo (Aula 7):** N × churn × (1 − recall) × LTV, com N × churn = saídas esperadas do público
# na carteira (Σp) e o recall da dobra. **Líquida** = × uplift × φ: só a parte que o contato teria evitado (na
# cobertura, o uplift do desafio; no cupom, o Δu extra sobre o desafio, porque quem fica abaixo do corte ainda recebe
# o desafio).

# %%
ativos_df = d[ativo]
sp_ativos = float(ativos_df["p"].sum())
LTV_at, V_at = float(ativos_df["LTV"].mean()), float(ativos_df["valor_retencao_brl"].mean())
u_at = float(np.average(np.where(ativos_df["publico"].eq("P1"), U_D, U_A), weights=ativos_df["p"]))
P1at = d[p1_ativo]
sp_P1, LTV_P1, V_P1 = float(P1at["p"].sum()), float(P1at["LTV"].mean()), float(P1at["valor_retencao_brl"].mean())
linhas = []


def linha_cob(nome, sel_cart_op, sel_cart_all, sel_arena, risco):
    m = pv.metricas(A12["rotulo"], sel_arena, A12["peso_ipw"])
    esc = sel_cart_op.sum() / max(m["n_w"], 1e-9)
    fn_b = max(0.0, sp_ativos * (1 - m["recall"]) * LTV_at)
    return {"camada": "cobertura", "corte": nome, "score_min": float(d.loc[sel_cart_all, "p"].min()),
            "pct_publico": float(sel_cart_op.sum() / (ativo & ~d["holdout"]).sum()), "pct_ativos": float(sel_cart_op.sum() / N_ATIVOS),
            "clientes_ciclo": int(sel_cart_op.sum()), "precisao": m["precisao"], "precisao_ic": None, "recall": m["recall"],
            "custo_brl": float(sel_cart_op.sum() * FP_COB), "perda_fn_bruta_brl": fn_b,
            "perda_fn_liquida_brl": fn_b * u_at * c["persistencia_phi"], "custo_fp_brl": m["fp_w"] * esc * FP_COB,
            "lucro_esperado_brl": float(d.loc[sel_cart_op, "g_des"].sum()), "risco": risco}


topo10_all = ativo & pv.topo(np.where(ativo, d["p"], -1), 0.10)
linhas.append(linha_cob(f"Cobertura (p ≥ p*_cob ≈ {sc(PSTAR_COB_P1, 3)})", cob_op, cob, selA,
                        "fadiga e descadastro [H]; o e-mail de agosto não testou o efeito de ciclos seguidos"))
sel10 = pv.topo(A12["p_lgbm_recal"], 0.10 * N_ATIVOS / ativo.sum(), A12["peso_ipw"])
linhas.append(linha_cob("Só o topo de 10% da base (contato escasso)", topo10_all & ~d["holdout"], topo10_all, sel10,
                        "deixa passar a maioria das saídas que o desafio evitaria a centavos"))
corte_t_all = ativo & (d["p"] >= T_OP)
selT = A12["p_lgbm_recal"] >= T_OP
linhas.append(linha_cob(f"Cobertura cortada no t* do cupom ({sc(T_OP)})", corte_t_all & ~d["holdout"], corte_t_all, selT,
                        "usar o corte de um canal caro num canal barato: perde quase todo o recall"))
for t in CORTES_CUPOM:
    vv = val.set_index("t").loc[t]
    sel_all = p1_ativo & (d["p"] >= t)
    sel_op = P1["p"] >= t
    m = pv.metricas(A1["rotulo"], pv.topo(A1["p_lgbm_recal"], FRAC[t], A1["peso_ipw"]), A1["peso_ipw"])
    esc = N_P1_OP / A1["peso_ipw"].sum()
    fn_b = max(0.0, sp_P1 * (1 - vv["recall"]) * LTV_P1)
    risco = ("o corte da fórmula; o E1 confirma o Δu" if t == T_OP else
             "abaixo da faixa: precisão perto do break-even, cupom queimado em quem fica" if t < FAIXA[0] else
             "dentro da faixa: lucro ≥ 90% do máximo" if t <= FAIXA[1] else "conservador: deixa ganho na mesa")
    linhas.append({"camada": "cupom", "corte": f"Cupom com score ≥ {sc(t)}" + (" (t*)" if t == T_OP else ""),
                   "score_min": t, "pct_publico": float(sel_op.sum() / len(P1)), "percentil_regra_P1": FRAC[t],
                   "pct_ativos": float(sel_op.sum() / N_ATIVOS), "clientes_ciclo": int(sel_op.sum()),
                   "precisao": float(vv["precisao"]), "precisao_ic": list(vv["precisao_ic"]), "recall": float(vv["recall"]),
                   "custo_brl": float(sel_op.sum() * R_CUP), "custo_reserva_100pct_brl": float(sel_op.sum() * c["custo_cupom_mensal"]),
                   "perda_fn_bruta_brl": fn_b, "perda_fn_liquida_brl": fn_b * DU * c["persistencia_phi"],
                   "custo_fp_brl": m["fp_w"] * esc * R_CUP, "lucro_esperado_brl": float(P1.loc[sel_op, "g_cup"].sum()),
                   "risco": risco})
linhas.append({"camada": "cupom", "corte": "Cupom para todo o mensal (ingênua)", "score_min": 0.0, "pct_publico": 1.0,
               "pct_ativos": float(n1 / N_ATIVOS), "clientes_ciclo": n1,
               "precisao": float(np.average(A1["rotulo"], weights=A1["peso_ipw"])), "precisao_ic": None, "recall": 1.0,
               "custo_brl": n1 * R_CUP, "custo_reserva_100pct_brl": n1 * c["custo_cupom_mensal"], "perda_fn_bruta_brl": 0.0,
               "perda_fn_liquida_brl": 0.0, "custo_fp_brl": float(((1 - A1["rotulo"]) * A1["peso_ipw"]).sum() * N_P1_OP / A1["peso_ipw"].sum() * R_CUP),
               "lucro_esperado_brl": float(P1["g_cup"].sum()), "risco": "estoura o orçamento se o resgate for alto"})
for k, v in canais.items():
    grp = grp_cs if k == "cs" else grp_wa
    linhas.append({"camada": "canal", "corte": ("Ligação do CS · topo 300" if k == "cs" else "WhatsApp · 1.500 seguintes"),
                   "score_min": v["score_min"], "pct_publico": float(len(grp) / len(cobop)),
                   "pct_ativos": float(len(grp) / N_ATIVOS), "clientes_ciclo": int(len(grp)), "precisao": v["precisao"],
                   "precisao_ic": v["precisao_ic"], "recall": v["recall_na_cobertura"],
                   "custo_brl": float(len(grp) * (v["custo_brl"] + c["custo_fadiga_contato"])),
                   "perda_fn_bruta_brl": None, "perda_fn_liquida_brl": None, "custo_fp_brl": None, "lucro_esperado_brl": None,
                   "risco": "canal não testado: teste 50/50, uplift zero no base [H]"})
tabela = pd.DataFrame(linhas)
tabela[["camada", "corte", "score_min", "pct_ativos", "clientes_ciclo", "precisao", "recall", "custo_brl",
        "perda_fn_bruta_brl", "perda_fn_liquida_brl", "lucro_esperado_brl"]].round(3)

# %%
selT1 = pv.topo(A1["p_lgbm_recal"], FRAC[T_OP], A1["peso_ipw"])
y1, w1, V1 = A1["rotulo"].to_numpy(float), A1["peso_ipw"].to_numpy(), A1["V"].to_numpy()
esc = N_P1_OP / w1.sum()
# base única: cada célula contra "não fazer nada"; acima de t* recebe cupom, abaixo recebe o desafio da cobertura
real = np.where(selT1, U_C * y1 * V1 - FP_COB - R_CUP, U_D * y1 * V1 - FP_COB)
celulas = {"vp": selT1 & (y1 == 1), "fp": selT1 & (y1 == 0), "fn": ~selT1 & (y1 == 1), "vn": ~selT1 & (y1 == 0)}
LEIT = {"vp": "sairia e recebeu cupom: u do cupom × V − e-mail/fadiga − resgate",
        "fp": "ficaria e recebeu cupom: e-mail/fadiga + resgate queimados",
        "fn": "sairia e recebeu só o desafio: u do desafio × V − e-mail/fadiga",
        "vn": "ficaria e recebeu o desafio: só o custo do e-mail/fadiga"}
conf = {"base": (f"contrafactual único 'não fazer nada' para as 4 células, no corte {sc(T_OP)} do P1; dobra 01/08 (controle) "
                 f"reescalada para os {num(N_P1_OP)} P1 operados; a soma das células = lucro realizado do P1 na v2, por ciclo")}
for k, m in celulas.items():
    n_ = float(w1[m].sum() * esc)
    tot = float((w1 * real)[m].sum() * esc)
    conf[k] = {"n": n_, "brl_total": tot, "brl_por_cliente": tot / n_ if n_ else 0.0, "leitura": LEIT[k]}
conf["soma_brl"] = float(sum(conf[k]["brl_total"] for k in celulas))
assert abs(conf["soma_brl"] - PONTO[f"v2_{T_OP}"]) < 1.0, "matriz em R$ não fecha com o lucro realizado"
# grade do slider do app: a mesma conta da matriz, corte a corte (o app consome só esta chave)
n_op_P1 = int(len(P1))
opera = P1["p"]
curva_t = {round(x["t"], 3): x for x in curva.to_dict(orient="records")}
grade_linhas = []
for t in np.round(np.arange(0.10, 0.6001, 0.01), 2):
    fr = float((d.loc[p1_ativo, "p"] >= t).mean())
    sel_g = pv.topo(A1["p_lgbm_recal"], fr, A1["peso_ipw"])
    real_g = np.where(sel_g, U_C * y1 * V1 - FP_COB - R_CUP, U_D * y1 * V1 - FP_COB)
    cel_g = {"vp": sel_g & (y1 == 1), "fp": sel_g & (y1 == 0), "fn": ~sel_g & (y1 == 1), "vn": ~sel_g & (y1 == 0)}
    n_cli = int((opera >= t).sum())
    lin = {"t": float(t), "percentil_regra_P1": fr, "clientes": n_cli, "pct_P1": n_cli / n_op_P1, "pct_ativos": n_cli / N_ATIVOS}
    for kk, mm in cel_g.items():
        lin[f"n_{kk}"] = float(w1[mm].sum() * esc)
        lin[f"brl_{kk}"] = float((w1 * real_g)[mm].sum() * esc)
    lin["precisao"] = lin["n_vp"] / (lin["n_vp"] + lin["n_fp"]) if lin["n_vp"] + lin["n_fp"] else None
    lin["recall"] = lin["n_vp"] / (lin["n_vp"] + lin["n_fn"])
    lin["lucro_decisao_brl"] = sum(lin[f"brl_{kk}"] for kk in cel_g)
    cu = curva_t.get(round(float(t), 3))
    lin["lucro_cupom_carteira_brl"] = cu["lucro_brl"] if cu else None
    grade_linhas.append(lin)
g_op = next(x for x in grade_linhas if abs(x["t"] - T_OP) < 1e-9)
assert abs(g_op["n_vp"] - conf["vp"]["n"]) < 1e-6 and abs(g_op["lucro_decisao_brl"] - conf["soma_brl"]) < 1e-6
assert abs(g_op["precisao"] - validacao["precisao"]) < 1e-9
grade = {"metodo": ("para cada corte t (passo 0,01): a regra de percentil do P1 ativo na carteira de 30/09 escolhe o topo da "
                    "dobra 01/08 (controle, peso IPW, score de produção v2); as quatro células são reescaladas para os P1 "
                    "operados do ciclo e valoradas contra 'não fazer nada' (acima: cupom; abaixo: desafio)"),
         "base": {"n_p1_operados": n_op_P1, "n_ativos": N_ATIVOS, "n_linhas_dobra": int(len(A1)),
                  "pct_ativos": "clientes do ciclo (fora do holdout, score ≥ t) ÷ 14.753 ativos"},
         "confere": f"no corte operacional {sc(T_OP)}, a linha reproduz threshold.matriz_confusao_t_star e a precisão da dobra 01/08",
         # campos de compatibilidade com o app: R$ por cliente de cada célula no corte operacional e valores do texto
         "valor_por_cliente_brl": {k: conf[k]["brl_por_cliente"] for k in ["vp", "fp", "fn", "vn"]},
         "valores_do_texto_brl": {"vp": DU * V_P1_MIX, "fp": -R_CUP},
         "n_p1_operados": n_op_P1, "n_linhas_arena": int(len(A1)),
         "fonte": "dobra 01/08 (controle, peso IPW, P1 ativo, score de produção v2) reescalada para os P1 operados",
         "linhas": grade_linhas}
for lin in grade["linhas"]:
    lin["lucro_carteira_brl"] = lin["lucro_cupom_carteira_brl"]  # nome que o app já lê
frase = (f"Na cobertura (desafio por e-mail + push), pesa o recall: deixar passar quem vai sair custa {brl2(FN_COB_P1)} "
         f"no mensal e o alarme falso custa {brl2(FP_COB)}, por isso entra todo ativo acima de {pct(PSTAR_COB_P1)} de risco. "
         f"No cupom do mensal, pesa a precisão: cada falso positivo queima {brl2(R_CUP)} de resgate e o acerto rende "
         f"{brl2(DU * V_P1_MIX)} a mais que o desafio, mas também paga o resgate ({brl2(DU * V_P1_MIX - R_CUP)} líquidos); "
         f"por isso o break-even é {pct(PREC_BE)} de precisão e o cupom vai só a quem tem score ≥ {sc(T_OP)} "
         f"(regra: topo {pct(FRAC[T_OP])} do mensal por score), onde a precisão observada na dobra 01/08 (controle) foi "
         f"{pct(validacao['precisao'])}. Queremos verificar no E1 se o cupom reduz a saída nesse grupo pelo menos "
         f"{sc(100 * R_CUP / V_ACIMA, 1)} p.p. além do desafio.")
print(frase)
pd.DataFrame({k: conf[k] for k in ["vp", "fp", "fn", "vn"]}).T

# %% [markdown]
# ## 8. Matriz de payoff: decidir o corte sob incerteza
# **Ações:** cortes do cupom. **Estados do mundo:** as três incertezas que movem t\* — resgate r, persistência φ e o
# efeito extra do cupom Δu — em três níveis cada (27 estados), cada valor com a sua origem. **Payoff:** lucro do cupom
# sobre o desafio na carteira operada, R$ por ciclo. Quatro critérios clássicos (Aula 7):
# - **Maximin** (pessimista): o corte com o melhor pior caso.
# - **Laplace** (sem saber qual estado é mais provável): a melhor média.
# - **Maximax** (otimista): o melhor melhor caso.
# - **Minimax regret:** o corte que menos se arrepende contra o melhor corte de cada estado.

# %%
CORTES_PAYOFF = sorted(set([0.20, 0.25, T_OP, 0.40]))
estados = pv.estados_payoff(c, CAMP)
Mpay = pv.matriz_payoff(P1["p"], P1["LTV"], CORTES_PAYOFF, estados, c)
crit = pv.criterios_decisao(Mpay)
M0 = pd.concat([pd.DataFrame([np.zeros(Mpay.shape[1])], index=["sem cupom"], columns=Mpay.columns), Mpay])
crit0 = pv.criterios_decisao(M0)
i_base = estados.index[(estados.resgate_r == c["resgate_r"]) & (estados.phi == c["persistencia_phi"])
                       & np.isclose(estados.du_rel, DU)][0]
assert np.isclose(Mpay.loc[T_OP].iloc[i_base], LUCRO_T, rtol=1e-6), "payoff no estado base ≠ lucro da carteira"
tab_crit = pd.DataFrame({k: {"escolha": crit["escolha"][k], "valor_brl": crit["valores"][k][str(crit["escolha"][k])]}
                         for k in ["maximin", "laplace", "maximax", "minimax_regret"]}).T
esc_ = crit["escolha"]
votos = pd.Series(list(esc_.values())).value_counts()
recomendado = T_OP
rec_txt = (f"Corte {sc(T_OP)} (t* da fórmula). Laplace escolhe {sc(esc_['laplace'])} e o minimax regret escolhe "
           f"{sc(esc_['minimax_regret'])}; Maximin ({sc(esc_['maximin'])}) e Maximax ({sc(esc_['maximax'])}) ficam nas "
           f"pontas, como esperado. Com a ação 'sem cupom' na mesa, o Maximin escolhe "
           f"{crit0['escolha']['maximin'] if isinstance(crit0['escolha']['maximin'], str) else sc(crit0['escolha']['maximin'])}: "
           f"no estado em que o cupom não acrescenta nada (Δu ≈ 0), todo cupom é prejuízo. Por isso o cupom acima de t* "
           f"entra como teste (E1, 50/50) e não em escala; o arrependimento máximo de operar em {sc(T_OP)} é "
           f"{brl(crit['valores']['minimax_regret'][str(T_OP)])} por ciclo, pequeno contra os "
           f"{brl(-comp_cart['ingenua_menos_so_estrato_brl'])} que a ingênua destrói.")
print(rec_txt)
tab_crit

# %%
mm = Mpay.reset_index().melt(id_vars="index", var_name="estado", value_name="payoff").rename(columns={"index": "corte"})
mm["corte_txt"] = mm["corte"].map(lambda x: sc(x))
mm["payoff_mil"] = mm["payoff"] / 1000
heat = alt.Chart(mm).mark_rect().encode(
    x=alt.X("estado:N", sort=list(estados.estado), title="Estado do mundo (resgate · persistência · Δu extra)",
            axis=alt.Axis(labelAngle=-60, labelFontSize=9)),
    y=alt.Y("corte_txt:N", title="Corte do cupom", sort=[sc(x) for x in CORTES_PAYOFF]),
    color=alt.Color("payoff_mil:Q", title="R$ mil/ciclo", scale=alt.Scale(scheme="redblue", domainMid=0)))
fig_pay = heat.properties(width=700, height=170, title=alt.Title(
    "Matriz de payoff: o corte importa menos que o estado do mundo",
    subtitle=["Lucro do cupom sobre o desafio (R$ mil por ciclo de 60 dias) · vermelho = prejuízo"]))
viz.save_svg(fig_pay, "17_payoff")
fig_pay

# %% [markdown]
# ## 9. A regra por cliente (carteira v2 de 30/09, um ciclo de 60 dias)
# `politica_v2.decidir_v2` aplica as três camadas e os testes, com sorteio por hash (o holdout é o mesmo da v1).
# - **E1 estratificado:** o sorteio cupom × desafio é balanceado dentro de cada célula E2/E3, porque quase todo o topo
#   do mensal também está no teste do CS. A análise do E1 entra com o braço do E3 como estrato.
# - **Reentrada do cupom:** cada pessoa entra no E1 uma vez (o braço é fixo pelo hash); quem recebe o cupom não recebe
#   outro por 12 meses e, nos ciclos seguintes, volta ao desafio.
# - **R ativo vira teste (E4):** "deixar ir" dependia da fadiga [H]; o E4 mede se o e-mail de religamento se paga e
#   quanto descadastro ele gera.
# - Quem fica de fora, e por quê, vai explícito para o Slide 4.

# %%
cart = pv.decidir_v2(base, c, T_OP, n_topo_cs=N_CS, n_topo_wa=N_WA)
seg = pd.read_parquet(CACHE / "segmentos_0930.parquet")[["user_id", "segmento", "segmento_nome"]]
cart = cart.merge(seg, on="user_id", how="left")
assert cart["user_id"].is_unique and len(cart) == N_ATIVOS
assert cart.loc[cart.acao.eq("contatar") & cart.publico.eq("R"), "e4"].eq("E4-e-mail").all()
assert not (cart["parado"] & cart["acao"].eq("contatar")).any()
assert int(cart["camada"].eq("cobertura").sum()) == cobertura["clientes_ciclo"]
assert int((cart["e1"] != "").sum()) == int(acima_op.sum())
estr = cart[cart.e1.ne("")].assign(celula=lambda x: x.e2.replace("", "fora do E2") + " | " + x.e3.replace("", "fora do E3"))
tab_estr = estr.groupby(["celula", "e1"]).size().unstack(fill_value=0)
assert (tab_estr.max(axis=1) - tab_estr.min(axis=1)).le(1).all(), "E1 desbalanceado dentro de uma célula E2/E3"
ARQ_CART = CACHE / "carteira_v2_30_09.parquet"
cart.to_parquet(ARQ_CART, index=False)
res_cart = pv.resumo_v2(cart, c)
V_R = float(d.loc[d["publico"].eq("R") & ~d["parado"], "valor_retencao_brl"].mean())
fora = {"holdout": int(cart["holdout"].sum()), "nao_perturbe_P2_parado": int(cart["acao"].eq("deixar quieto").sum()),
        "P1_parado": int((cart["publico"].eq("P1") & cart["parado"] & ~cart["holdout"]).sum()),
        "R_deixar_ir": int(cart["acao"].eq("deixar ir").sum()),
        "R_parado_deixar_ir": int((cart["acao"].eq("deixar ir") & cart["parado"]).sum()),
        "R_controle_E4": int(cart["e4"].eq("E4-controle").sum()), "R_email_E4": int(cart["e4"].eq("E4-e-mail").sum()),
        "abaixo_p_star_cobertura": int((ativo & ~cob & ~d["holdout"]).sum()),
        "regra": "fora do contato: holdout (mede), P2 parado (contato faz sair), P1 e R parados (decisão 30), metade do R "
                 "ativo (controle do E4) e quem fica abaixo do break-even de cobertura"}
fora["R_evidencia"] = {
    "efeito_religamento_email_agosto": REL["efeito"], "ic": [REL["ic_lo"], REL["ic_hi"]],
    "fonte": "campanha.religamento_desligados_desafio", "valor_reter_R_brl": V_R,
    "break_even_com_fadiga": FP_COB / V_R, "break_even_sem_fadiga": (c["custo_email"] + c["custo_push"]) / V_R,
    "leitura": (f"a decisão depende da fadiga [H]: com R$ {sc(c['custo_fadiga_contato'])} por contato, o efeito pontual de agosto "
                f"(+{sc(100 * REL['efeito'])} p.p.) fica abaixo do break-even ({sc(100 * FP_COB / V_R)} p.p.); sem fadiga o "
                f"break-even cai para {sc(100 * (c['custo_email'] + c['custo_push']) / V_R)} p.p. e o e-mail se pagaria. Por isso "
                f"o R ativo vira o teste E4 (50/50), que também mede o descadastro, isto é, a própria fadiga")}
fora["whatsapp_sem_uso_mes"] = int(c["teto_whatsapp_mes"]) - int(round(res_cart["whatsapp"] / MPC))
silencio = {"canonico": int(cart["acao"].eq("deixar quieto").sum()),
            "definicao": "silêncio = 'não perturbe': P2 parado (zero treino em 2 meses) fora do holdout; não recebe nada",
            "com_holdout": int((cart["publico"].eq("P2") & cart["parado"]).sum()),
            "no_holdout": int((cart["publico"].eq("P2") & cart["parado"] & cart["holdout"]).sum()),
            "outros_sem_contato": {"holdout_total": fora["holdout"], "P1_parado": fora["P1_parado"],
                                   "R_parado": fora["R_parado_deixar_ir"], "R_controle_E4": fora["R_controle_E4"],
                                   "abaixo_p_star_cobertura": fora["abaixo_p_star_cobertura"]},
            "nota": "a contagem oficial é o canônico (fora do holdout); 'com_holdout' só para reconciliar com a base"}
assert silencio["canonico"] + silencio["no_holdout"] == silencio["com_holdout"]
# pausa de até 60 dias (enunciado) [H]: opção de autoatendimento no playbook (o cliente declara o motivo, ex.: lesão);
# o sinal de lesão em posts NÃO escolhe quem recebe (decisão 107). Precificada no público do cupom (topo do mensal).
rec_m = float(pl.receita_liquida_mensal(["mensal"], [None], c)[0])
pbar_l = float(P1.loc[acima_op, "p"].mean())
custo_pausa = 2 * rec_m                                      # [H] 2 meses de receita adiados para fora do horizonte de 12
q_be = (1 - pbar_l) * custo_pausa / (pbar_l * V_P1_MIX)
pausa = {"oferta": "pausa da assinatura por até 60 dias (enunciado, seção 03)",
         "publico": "autoatendimento: quem pede a pausa e declara o motivo; precificada no topo do mensal (acima de t*)",
         "n_ciclo_referencia": int(acima_op.sum()), "p_medio": pbar_l, "custo_por_pausa_de_quem_ficaria_brl": custo_pausa,
         "valor_reter_brl": V_P1_MIX, "retorno_break_even": float(q_be),
         "formula": "paga se a fração q de quem sairia e volta após a pausa ≥ (1 − p̄) × 2 meses de receita ÷ (p̄ × V)",
         "status": ("[H] não testada; opção de autoatendimento no playbook, com o motivo declarado pelo cliente (base: "
                    "consentimento, LGPD art. 11, I); o post de lesão não é usado para escolher quem recebe; fora do ROI")}
print(f"Carteira do ciclo: {num(res_cart['contatados'])} contatados (e-mail + push), {num(res_cart['cupons'])} cupons, "
      f"{num(res_cart['whatsapp'])} WhatsApp, {num(res_cart['cs'])} ligações do CS, {num(sum(res_cart['e4'].values()))} no teste E4 do R; "
      f"custo reservado {brl(res_cart['custo_reservado_mes_brl'])} por mês; lucro esperado {brl(res_cart['lucro_esperado_ciclo_brl'])} por ciclo.")
print(fora["R_evidencia"]["leitura"])
tab_estr

# %% [markdown]
# ## 10. Experimentos com poder: quantos ciclos até decidir, e em que semana
# **Gate de valor esperado** (o da v1, `experimentos.gates.regra`), com **horizonte fixo pré-registrado**: no ciclo K,
# **adota** se a redução estimada passa do break-even e o IC80% unilateral exclui dano; senão **abandona**. Antes de K,
# **para cedo por futilidade** se o limite superior do IC80% unilateral fica abaixo do break-even. K é o menor número de
# ciclos em que o gate adota com ≥ 80% de chance quando o efeito é o de interesse (o esperado, ou um que pague o canal
# com 50% de folga); com efeito nulo, a chance de adotar por engano fica ≤ 20% por construção.
#
# **Calendário real na cadência de 60 dias:** cada ciclo inscreve a carteira em duas metades mensais, então K ciclos
# levam 2K meses de envios, e a leitura vem 60 dias + 1 semana depois do último envio. Nas 10 primeiras semanas só há
# **leitura parcial e gate de segurança** (descadastro, reclamação, resgate r̂ da primeira metade).

# %%
MAX_ONDAS = 12
CRITERIO_GATE = ("gate de valor: adota se a estimativa ≥ break-even E o limite inferior do IC80% unilateral > 0 "
                 "(α = 20% unilateral: com efeito nulo, adota por engano no máximo 20% das vezes); MDE com α = 5% "
                 "bilateral e poder de 80%")
CRITERIO_HOLDOUT = ("holdout: a política segue se o IC95% bilateral (α = 5%) do uplift tratado − holdout excluir zero; "
                    "é mais exigente porque decide escalar a política inteira")


def desenho(n_t, n_c, p0, delta_ref, be):
    """Gate de horizonte fixo pré-registrado (ver o texto acima). n_t e n_c são POR CICLO de 60 dias."""
    d_int = max(delta_ref, 1.5 * be)
    tab = []
    for k in range(1, MAX_ONDAS + 1):
        nt, nc = k * n_t, k * n_c
        gi, g0, gr = (pv.prob_gate(p0, x, be, nt, nc) for x in (d_int, 0.0, delta_ref))
        tab.append({"ciclos": k, "mde_pp": 100 * pv.mde(p0, nt, nc), "poder_superioridade": pv.poder(p0, -d_int, nt, nc),
                    "p_adotar_se_interesse": gi["p_adotar"], "p_adotar_se_referencia": gr["p_adotar"],
                    "p_adotar_se_nulo": g0["p_adotar"], "p_futilidade_se_nulo": g0["p_abandonar"],
                    "p_futilidade_se_referencia": gr["p_abandonar"]})
    tab = pd.DataFrame(tab)
    k_c = pv.ondas_para(lambda k: tab.loc[k - 1, "p_adotar_se_interesse"] >= 0.8, MAX_ONDAS)
    k_f = pv.ondas_para(lambda k: tab.loc[k - 1, "p_futilidade_se_nulo"] >= 0.8, MAX_ONDAS)
    return {"n_t_por_ciclo": float(n_t), "n_c_por_ciclo": float(n_c), "p0": p0, "delta_esperado": delta_ref,
            "delta_interesse": d_int, "break_even_reducao": be, "mde_pp_1_ciclo": float(tab.loc[0, "mde_pp"]),
            "poder_1_ciclo": float(tab.loc[0, "poder_superioridade"]),
            "ciclos_para_concluir": k_c, "ciclos_para_futilidade_se_nulo": k_f,
            "semana_conclusao": pv.semana_conclusao(k_c) if k_c else None,
            "p_adotar_na_conclusao": float(tab.loc[(k_c or MAX_ONDAS) - 1, "p_adotar_se_interesse"]),
            "p_adotar_se_esperado_na_conclusao": float(tab.loc[(k_c or MAX_ONDAS) - 1, "p_adotar_se_referencia"]),
            "criterio_gate": CRITERIO_GATE,
            "p_falsa_adocao_max": float(tab["p_adotar_se_nulo"].max()),
            "por_ciclo": tab.to_dict(orient="records")}


def e1_no_corte(t):
    g = P1[P1["p"] >= t]
    n_b = float((cart.loc[cart.p_churn.ge(t) & cart.e1.ne(""), "e1"] == "E1-B").sum()) if t == T_OP else len(g) * 0.5
    n_a = float(len(g) - n_b)
    pbar, Vbar = float(g["p"].mean()), float(g["valor_retencao_brl"].mean())
    out = desenho(n_b, n_a, pbar * (1 - U_D), DU * pbar, R_CUP / Vbar)
    out.update({"corte": t, "n_por_ciclo": int(len(g)), "p_medio": pbar, "valor_reter_medio_brl": Vbar})
    return out


e1_alt = {t: e1_no_corte(t) for t in sorted(set([0.25, T_OP, 0.35, 0.40]))}
e1 = e1_alt[T_OP]
tercil = R["backtest"]["uplift_por_tercil"]["estratos"]["mensal"]
t3 = {k: tercil[k]["tercis"][2] for k in ["desafio", "cupom"]}
checagem_t3 = {"fonte": "backtest.uplift_por_tercil.estratos.mensal (campanha de agosto, tercil de maior risco)",
               "taxa_controle": t3["cupom"]["taxa_c"],
               "cupom_menos_desafio_observado_pp": t3["cupom"]["uplift_pp"] - t3["desafio"]["uplift_pp"],
               "previsto_p_em_nivel_pp": 100 * DU * t3["cupom"]["taxa_c"],
               "interacao_cupom_tercil_p_sem_correcao": tercil["cupom"]["interacao"]["p_Q"]}
e1.update({"hipotese": "o cupom reduz a saída do P1 acima de t* além do desafio, o bastante para pagar o resgate",
           "populacao": f"P1 ativo na cobertura, fora do holdout, score ≥ {sc(T_OP)} (regra: topo {pct(FRAC_T)} do P1)",
           "bracos": {"A": "desafio (e-mail + push)", "B": "cupom de 30% por 3 meses (e-mail + push)"},
           "alocacao": "50/50 por hash do user_id (sal 'cupom'), estratificado pelas células E2/E3",
           "estratificacao": {"celulas": {k: {kk: int(vv) for kk, vv in v.items()} for k, v in tab_estr.T.to_dict().items()},
                              "n_no_E3": int(estr["e3"].ne("").sum()), "n_total": int(len(estr)),
                              "analise": "regressão com braço do E1 + célula E2/E3 como estrato (fatorial)"},
           "reentrada": "entra no E1 uma vez (braço fixo pelo hash); cupom no máximo 1 vez a cada 12 meses; depois, desafio",
           "desfecho": "saiu em 60 dias após o envio (rótulo P1); resgate r̂ medido na 1ª cobrança",
           "delta_fonte": "Δu × p̄ do grupo (p em nível [H]); break-even = r × R$ 35,91 ÷ V̄ (recalculado com r̂)",
           "checagem_tercil_agosto": checagem_t3,
           "cortes_alternativos": [{k: v for k, v in e.items() if k != "por_ciclo"} for e in e1_alt.values()],
           "reavaliacao": (f"semana 10: só gate de segurança (descadastro, reclamação, r̂ da primeira metade); leitura interina "
                           f"na semana {pv.semana_conclusao(2):.0f} (2 ciclos); decisão na semana {e1['semana_conclusao']:.0f}")})


def topn(grp, braco_col, rot_trat, custo, delta_ref_rel, nome_ref):
    n_t = float((cart[braco_col] == rot_trat).sum())
    n_c = float((cart[braco_col] != "").sum() - n_t)
    pbar = float(grp["p"].mean())
    ubar = float(np.where(grp["publico"].eq("P1"), U_D, U_A).mean())
    p0 = pbar * (1 - ubar)
    Vbar = float(grp["valor_retencao_brl"].mean())
    be = (custo + c["custo_fadiga_contato"]) / Vbar
    out = desenho(n_t, n_c, p0, delta_ref_rel * p0, be)
    out.update({"p_medio_sem_contato": pbar, "valor_reter_medio_brl": Vbar, "efeito_referencia": nome_ref,
                "efeito_referencia_relativo": delta_ref_rel})
    return out


e3 = topn(grp_cs, "e3", "E3-ligação", c["custo_cs"], U_C, "[H] a ligação repete o efeito relativo do cupom sobre quem já recebeu o e-mail")
e3_alt = topn(grp_cs, "e3", "E3-ligação", c["custo_cs"], float(np.where(grp_cs["publico"].eq("P1"), U_D, U_A).mean()),
              "[H] a ligação repete o efeito relativo do desafio")
e3.update({"hipotese": "[H] a ligação do CS reduz a saída do topo 300 além do e-mail",
           "populacao": canais["cs"]["populacao"] + " (por ciclo)", "alocacao": "50/50 por hash (sal 'cs'); controle = só e-mail",
           "bracos": {"A": "só e-mail + push", "B": "ligação do CS + e-mail + push"},
           "se_repetir_o_desafio": {"delta_esperado": e3_alt["delta_esperado"],
                                    "p_futilidade_1_ciclo": e3_alt["por_ciclo"][0]["p_futilidade_se_referencia"],
                                    "p_futilidade_2_ciclos": e3_alt["por_ciclo"][1]["p_futilidade_se_referencia"]},
           "reavaliacao": f"decisão na semana {e3['semana_conclusao']:.0f} (1 ciclo); sem efeito, o CS sai e o custo fica como aprendizado"})
ubar_wa = float(np.where(grp_wa["publico"].eq("P1"), U_D, U_A).mean())
e2 = topn(grp_wa, "e2", "E2-WhatsApp", c["custo_whatsapp"], 0.5 * ubar_wa,
          "[H] o WhatsApp acrescenta metade do efeito relativo do desafio sobre quem já recebeu o e-mail")
e2.update({"hipotese": "[H] um WhatsApp reduz a saída dos 1.500 que seguem o topo além do e-mail",
           "populacao": canais["whatsapp"]["populacao"] + " (por ciclo)", "alocacao": "50/50 por hash (sal 'whatsapp'); controle = só e-mail",
           "bracos": {"A": "só e-mail + push", "B": "WhatsApp + e-mail + push"},
           "reavaliacao": f"decisão na semana {e2['semana_conclusao']:.0f}; o break-even é baixo: a pergunta é se há efeito e se há fadiga"})
# E4: religamento no R ativo (aumento, não redução: o desenho usa a aproximação simétrica da variância)
e4 = desenho(float(cart["e4"].eq("E4-e-mail").sum()), float(cart["e4"].eq("E4-controle").sum()), REL["p_c"],
             max(REL["efeito"], 1e-6), FP_COB / V_R)
e4.update({"hipotese": "o e-mail de religamento aumenta o religamento do R ativo o bastante para pagar o contato e a fadiga",
           "populacao": "R ativo (renovação desligada, não parado), fora do holdout", "alocacao": "50/50 por hash (sal 'religamento')",
           "bracos": {"A": "nada (deixar ir)", "B": "e-mail de religamento + push"},
           "desfecho": "religou a renovação em 60 dias ou até a renovação; descadastro do e-mail como guardrail (mede a fadiga)",
           "break_even_sem_fadiga": (c["custo_email"] + c["custo_push"]) / V_R,
           "leitura": ("não tem poder para o break-even com fadiga; é barato (centavos de caixa) e serve para descartar efeito "
                       "grande, medir o descadastro (a fadiga [H]) e decidir o R com dado, não por premissa"),
           "reavaliacao": f"segurança na semana 10; leitura completa na semana {pv.semana_conclusao(1):.0f}"})
# E5: conteúdo (texto da IA com o gancho do segmento × template genérico) em toda a cobertura
n5_ia, n5_tp = float(cart["e5"].eq("E5-IA").sum()), float(cart["e5"].eq("E5-template").sum())
clique0 = CAMP["taxa_clique_por_grupo"]["desafio"]
custo_ia_contato = 2 * R["genai"]["custo"]["por_mensagem_usd"] * c["cambio_brl_usd"]
e5 = desenho(n5_ia, n5_tp, clique0, 0.15 * clique0, custo_ia_contato / V_P1_MIX)
cob5 = cart[cart["e5"].ne("")]
u5 = np.where(cob5["publico"].eq("P1"), U_D, U_A)
p0_saida5 = float((cob5["p_churn"] * (1 - u5)).mean())
e5.update({"hipotese": "o texto da IA com o gancho do segmento aumenta a adesão ao desafio (e não piora a saída) contra o template",
           "populacao": "toda a cobertura (P1 e P2 ativos fora do holdout)", "alocacao": "50/50 por hash (sal 'texto')",
           "bracos": {"A": "desafio com template genérico", "B": "desafio com texto da IA (gancho do segmento + score + variáveis)"},
           "desfecho_primario": "adesão ao desafio em 14 dias (clique/inscrição); base = clique do desafio em agosto",
           "efeito_referencia": "[H] +15% relativos na adesão", "desfecho_guarda": "saída em 60 dias",
           "mde_saida_pp_1_ciclo": 100 * pv.mde(p0_saida5, n5_ia, n5_tp), "p0_saida": p0_saida5,
           "custo_incremental_ciclo_brl": n5_ia * custo_ia_contato,
           "leitura": ("responde à crítica de 'oferta única': o incentivo segue o público e o score; o CONTEÚDO muda por "
                       "segmento e é testado. Custo quase zero (tokens); decide pela adesão, com a saída como guarda"),
           "reavaliacao": "adesão lida em 14 dias (semana 2 e 6 para as duas metades); saída na semana 14"})
ct = cart["camada"].eq("cobertura")
h_el = cart["holdout"] & cart["ganho_desafio_brl"].fillna(-1).gt(0)
u_ct = np.where(cart.loc[ct, "publico"].eq("P1"), U_D, U_A)
p_ct = cart.loc[ct, "p_churn"].to_numpy(float)
p0_h = float(cart.loc[h_el, "p_churn"].mean())
delta_h = float((u_ct * p_ct).sum() / ct.sum())
be_h = float((cart.loc[ct, "custo_brl"].mean() + c["custo_fadiga_contato"]) / cart.loc[ct, "valor_retencao_brl"].mean())
hold = desenho(float(ct.sum()), float(h_el.sum()), p0_h, delta_h, be_h)
hold.update({"criterio_gate": CRITERIO_HOLDOUT, "hipotese": "a política v2 reduz a saída (e gera lucro) contra não contatar ninguém",
             "populacao": "cobertura × holdout elegível (P1 e P2 ativos)",
             "reavaliacao": f"a cada ciclo (60 dias); primeira leitura completa na semana {hold['semana_conclusao']:.0f}; "
                            f"lucro acumulado em 6 e 12 meses, IC agrupado por pessoa"})
gates = [
    {"teste": "E1 · cupom × desafio acima de t*", "decisao": "cupom vira padrão acima de t*",
     "adotar_se": "redução extra ≥ r̂ × R$ 35,91 ÷ V e IC80% unilateral > 0",
     "abandonar_se": "limite superior do IC80% < break-even (com r̂)", "reavaliacao": e1["reavaliacao"],
     "ciclos_para_concluir": e1["ciclos_para_concluir"], "semana_conclusao": e1["semana_conclusao"]},
    {"teste": "E2 · WhatsApp (1.500 seguintes)", "decisao": "WhatsApp para os 1.500 seguintes a cada ciclo",
     "adotar_se": "redução ≥ (R$ 0,40 + fadiga) ÷ V e IC80% unilateral > 0, sem alta de descadastro",
     "abandonar_se": "limite superior do IC80% < break-even ou descadastro acima do gatilho",
     "reavaliacao": e2["reavaliacao"], "ciclos_para_concluir": e2["ciclos_para_concluir"], "semana_conclusao": e2["semana_conclusao"]},
    {"teste": "E3 · ligação do CS (topo 300)", "decisao": "CS liga para o topo 300 a cada ciclo",
     "adotar_se": "redução ≥ (R$ 18 + fadiga) ÷ V e IC80% unilateral > 0",
     "abandonar_se": "limite superior do IC80% < break-even", "reavaliacao": e3["reavaliacao"],
     "ciclos_para_concluir": e3["ciclos_para_concluir"], "semana_conclusao": e3["semana_conclusao"]},
    {"teste": "E4 · e-mail de religamento no R ativo", "decisao": "o R ativo entra na cobertura (ou fica em 'deixar ir')",
     "adotar_se": "aumento de religamento ≥ break-even e IC80% unilateral > 0, com descadastro abaixo do gatilho",
     "abandonar_se": "descadastro acima do gatilho ou limite superior do IC80% < break-even", "reavaliacao": e4["reavaliacao"],
     "ciclos_para_concluir": e4["ciclos_para_concluir"], "semana_conclusao": e4["semana_conclusao"]},
    {"teste": "E5 · conteúdo: IA com gancho × template", "decisao": "texto da IA com o gancho do segmento para toda a cobertura",
     "adotar_se": "adesão ao desafio maior com IC80% unilateral > 0 e saída em 60 dias não pior (IC95% bilateral)",
     "abandonar_se": "adesão não sobe: volta o template (mais barato)", "reavaliacao": e5["reavaliacao"],
     "ciclos_para_concluir": e5["ciclos_para_concluir"], "semana_conclusao": e5["semana_conclusao"]},
    {"teste": "Holdout 10% · política inteira", "decisao": "a política segue (e escala) ou é revista",
     "adotar_se": "uplift tratado − holdout > 0 com IC95% e lucro do IC em 6 meses acima de zero",
     "abandonar_se": "uplift ≤ 0 por 2 ciclos seguidos", "reavaliacao": hold["reavaliacao"],
     "ciclos_para_concluir": hold["ciclos_para_concluir"], "semana_conclusao": hold["semana_conclusao"]}]
EV1 = {g_["teste"][:2]: g_ for g_ in R["experimentos"]["gates"]["tabela"]}
antes = []
for nome, e, desc in [("E1", e1, "cupom × desafio 50/50 só acima de t*, estratificado"), ("E2", e2, "WhatsApp nos 1.500 seguintes ao topo"),
                      ("E3", e3, "ligação do CS no topo 300")]:
    antes.append({"teste": nome, "v1_desenho": EV1[nome]["teste"], "v1_efeito_ref_pp": EV1[nome]["efeito_ref_pp"],
                  "v1_break_even_pp": EV1[nome]["break_even_pp"], "v1_poder_gate_no_ref": EV1[nome]["poder_gate_valor_no_ref"],
                  "v2_desenho": desc, "v2_efeito_esperado_pp": 100 * e["delta_esperado"],
                  "v2_break_even_pp": 100 * e["break_even_reducao"], "v2_ciclos_para_concluir": e["ciclos_para_concluir"],
                  "v2_semana_conclusao": e["semana_conclusao"], "v2_p_adotar_na_conclusao": e["p_adotar_na_conclusao"]})
SEM_MES = 30.44 / 7
cron = [{"semana": 0.0, "marco": "metade A da carteira: ciclo 1 (cobertura, E1, E2, E3, E4); holdout sorteado"},
        {"semana": 1.0, "marco": "ligações do CS até o dia 7; guardrails de descadastro e reclamação (diário)"},
        {"semana": SEM_MES, "marco": "metade B da carteira: ciclo 1; resgate r̂ da metade A na 1ª cobrança com desconto"},
        {"semana": 2 * SEM_MES, "marco": "metade A: ciclo 2"},
        {"semana": (61 + 7) / 7, "marco": "leitura parcial da metade A: só gate de segurança (descadastro, reclamação, r̂); "
                                          "nenhum teste decide aqui"},
        {"semana": pv.semana_conclusao(1), "marco": "ciclo 1 completo: holdout (lucro), decisão do E3, segurança do E4; "
                                                     "ponto de reavaliação do Conselho"},
        {"semana": pv.semana_conclusao(2), "marco": "decisão do E2; leitura interina do E1"},
        {"semana": e1["semana_conclusao"], "marco": f"decisão do E1 ({e1['ciclos_para_concluir']} ciclos); recalibração do t* com r̂"}]
pd.DataFrame(gates)[["teste", "ciclos_para_concluir", "semana_conclusao"]]

# %%
po = pd.DataFrame(e1["por_ciclo"]).melt(id_vars="ciclos", value_vars=["p_adotar_se_interesse", "p_futilidade_se_nulo",
                                                                       "p_adotar_se_nulo"], var_name="porta", value_name="prob")
NOMES_P = {"p_adotar_se_interesse": "Adotar, se o efeito for o esperado", "p_futilidade_se_nulo": "Parar cedo, se o efeito for nulo",
           "p_adotar_se_nulo": "Adotar por engano, se o efeito for nulo"}
po["porta"] = po["porta"].map(NOMES_P)
esc_p = alt.Scale(domain=list(NOMES_P.values()), range=[DATA["retencao"], DATA["valor"], DATA["risco"]])
lin = alt.Chart(po).mark_line(point=True, strokeWidth=2.5).encode(
    x=alt.X("ciclos:Q", title="Ciclos de 60 dias do E1 (2 meses de envios cada)", scale=alt.Scale(domain=[1, MAX_ONDAS])),
    y=alt.Y("prob:Q", title="Probabilidade de o gate decidir", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
    color=alt.Color("porta:N", scale=esc_p, legend=alt.Legend(orient="top", title=None, labelLimit=320, columns=2)))
ref80 = alt.Chart(pd.DataFrame({"y": [0.8]})).mark_rule(color=MUTED, strokeDash=[4, 3]).encode(y="y:Q")
fig_ondas = alt.layer(ref80, lin).properties(width=560, height=240, title=alt.Title(
    f"E1: quantos ciclos até o teste do cupom decidir (corte {sc(T_OP)})",
    subtitle=[f"Gate de valor esperado com horizonte fixo · decide na semana {e1['semana_conclusao']:.0f} · tracejado: 80%"]))
viz.save_svg(fig_ondas, "17_ondas_e1")
fig_ondas

# %% [markdown]
# ## 11. ROI canônico (`roi.py`): um ciclo de 60 dias e o mês em regime
# Só entra a receita de quem fica **por causa** do contato (uplift da campanha de 10/08, nunca 100%). Custos de caixa:
# e-mail, WhatsApp, CS, cupom e IA (tokens com o verificador, inferência do score em R$ 0 e infraestrutura do app [H],
# dentro da linha de GenAI do orçamento; dois meses por ciclo). A **fadiga [H] não é caixa**: entra no lucro econômico
# (base do ROI) e fica fora do fluxo de caixa e do payback. **Payback do ciclo** = meses até o caixa de UM ciclo se
# pagar; não inclui implantação (dados, app, MLOps) nem custo fixo do time. Cenários mudam **só a reversão**.

# %%
INFRA_USD_H, HORAS_MES = 0.03, 730.0  # [H] tabela de preços de hardware dos Spaces do Hugging Face (CPU upgrade)
n_msgs = 2 * res_cart["contatados"] + res_cart["whatsapp"] + res_cart["cs"]
ia = roi.custo_ia_mes(n_msgs, c, R["genai"]["custo"]["por_mensagem_usd"], INFRA_USD_H, HORAS_MES,
                      R["politica"]["torneio_lucro"]["placar"]["lgbm"]["custo_inferencia_mes_brl"], meses=MPC)
g = roi.agregar_v2(cart, base)
ciclo = roi.pnl_v2(g, c, ia["total_brl"])
assert abs(ciclo["lucro_ciclo_brl"] - (cart["ganho_esperado_brl"].sum() - ia["total_brl"])) < 1.0, "roi.py ≠ carteira"
regime = roi.regime_v2(ciclo)
cen_c = {n: roi.cenario_reversao(PREM, n, EXTRA) for n in pl.CENARIOS}
assert abs(roi.pnl_v2(g, cen_c["base"], ia["total_brl"])["lucro_ciclo_brl"] - ciclo["lucro_ciclo_brl"]) < 0.01
fluxo = {n: roi.fluxo_caixa_v2(g, cen_c[n], ia["total_brl"]) for n in pl.CENARIOS}
assert abs(fluxo["base"]["caixa"].sum() - ciclo["lucro_caixa_ciclo_brl"]) < 0.01
cen = {}
for n in pl.CENARIOS:
    o = roi.pnl_v2(g, cen_c[n], ia["total_brl"])
    cen[n] = {"uplifts": {k: cen_c[n][k] for k in ["uplift_mensal_desafio", "uplift_mensal_cupom", "uplift_anual_ativo_desafio",
                                                   "uplift_email_R"]},
              "lucro_ciclo_brl": o["lucro_ciclo_brl"], "lucro_caixa_ciclo_brl": o["lucro_caixa_ciclo_brl"],
              "lucro_mes_regime_brl": roi.regime_v2(o)["lucro_mes_brl"], "lucro_alvo_brl": o["lucro_alvo_brl"],
              "beneficio_incremental_brl": o["beneficio_incremental_brl"], "custo_total_brl": o["custo_total_brl"],
              "roi_lucro_sobre_custo_total": o["roi_lucro_sobre_custo_total"],
              "payback_ciclo_meses": roi.payback_v2(g, cen_c[n], ia["total_brl"]), "saidas_evitadas_60d": o["saidas_evitadas_60d"],
              "retidos_persistentes": o["retidos_persistentes"], "custo_por_retido_caixa_brl": o["custo_por_retido_caixa_brl"],
              "caixa_12m_brl": float(fluxo[n]["caixa"].iloc[:12].sum())}
x = roi.linhas_v2(g, c)
x["linha"] = x["bloco"].map(roi.BLOCOS_V2) + np.where(x["canal_extra"].eq("whatsapp"), " + WhatsApp (E2)",
                                                      np.where(x["canal_extra"].eq("ligacao_cs"), " + ligação do CS (E3)", ""))
lin_pl = (x[x["bloco"].isin(roi.CONTATADOS_V2)].groupby("linha", sort=False)
          .agg(n=("n", "sum"), beneficio=("beneficio", "sum"), email_push=("custo_email", "sum"),
               whatsapp=("custo_whatsapp", "sum"), ligacao_cs=("custo_cs", "sum"), cupom=("custo_cupom", "sum"),
               fadiga=("custo_fadiga", "sum"), lucro=("lucro", "sum")).reset_index())
ia_l = pd.DataFrame([{"linha": f"IA · {k} (2 meses)", "n": 0, "beneficio": 0.0, "email_push": 0.0, "whatsapp": 0.0, "ligacao_cs": 0.0,
                      "cupom": 0.0, "fadiga": 0.0, "ia": v, "lucro": -v}
                     for k, v in [("tokens", ia["tokens_brl"]), ("infraestrutura", ia["infraestrutura_brl"]),
                                  ("inferência do score", ia["inferencia_score_brl"]), ("reserva da linha", ia["reserva_brl"])]])
lin_pl = pd.concat([lin_pl.assign(ia=0.0), ia_l], ignore_index=True)
assert abs(lin_pl["lucro"].sum() - ciclo["lucro_ciclo_brl"]) < 0.01
print(f"Ciclo de 60 dias: benefício {brl(ciclo['beneficio_incremental_brl'])} − caixa {brl(ciclo['custo_caixa_total_brl'])} = "
      f"lucro de caixa {brl(ciclo['lucro_caixa_ciclo_brl'])}; − fadiga {brl(ciclo['custo_fadiga_brl'])} = lucro econômico "
      f"{brl(ciclo['lucro_ciclo_brl'])}; ROI {sc(ciclo['roi_lucro_sobre_custo_total'], 1)}×; payback do ciclo "
      f"{cen['base']['payback_ciclo_meses']} meses; custo por retido {brl(ciclo['custo_por_retido_caixa_brl'])} (caixa).")
print(f"Regime mensal: lucro {brl(regime['lucro_mes_brl'])} por mês, custo de caixa {brl(regime['custo_caixa_mes_brl'])} por mês.")
print("Cenários (só a reversão muda): " + "; ".join(
    f"{n} {brl(v['lucro_ciclo_brl'])} por ciclo, payback de {v['payback_ciclo_meses']} mês(es)" for n, v in cen.items()) + ".")
lin_pl.round(0)

# %% [markdown]
# ### Incerteza, sensibilidade e a versão "case v2"
# - **Bootstrap:** P(lucro do ciclo > 0) sorteando só os uplifts da campanha, e "integrado", sorteando também as
#   premissas [H] (φ do mensal e do anual, resgate, k, fadiga) entre os seus três níveis.
# - **Tornado:** cada premissa no seu limite, o resto no base. Duas linhas novas: o **φ próprio do anual** (o P2 é
#   quase metade do benefício e decide na renovação, a ~200 dias) e a **janela 51 × 60 dias** (o uplift foi medido em 51
#   dias e aplicado a um risco de 60).
# - **Case v2** (régua da Aula 7): LTV R$ 287 e CAC R$ 142 entram só onde a fórmula usa.

# %%
xb = roi.linhas_v2(g, c)
ctb = xb["bloco"].isin(roi.CONTATADOS_V2)
Bk = {k: float((xb["soma_p"] * xb["valor_retencao"])[ctb & xb["bloco"].eq(k)].sum()) for k in ["D1", "C1", "D2"]}
Bk["R4"] = float((xb["n"] * xb["valor_retencao"])[xb["bloco"].eq("R4")].sum())
custo_fixo = ciclo["custo_total_brl"]
assert abs(U_D * Bk["D1"] + U_C * Bk["C1"] + U_A * Bk["D2"] + c["uplift_email_R"] * Bk["R4"] - custo_fixo
           - ciclo["lucro_ciclo_brl"]) < 0.01
U10 = pv.sortear_uplifts(CAMP, 10000, np.random.default_rng(SEMENTE + 1))
luc_u = U10["u_d"] * Bk["D1"] + U10["u_c"] * Bk["C1"] + U10["u_a"] * Bk["D2"] + U10["ef_r"] * Bk["R4"] - custo_fixo
MED_RENOV_P2 = float(base.loc[base["publico"].eq("P2"), "dias_ate_renovacao"].median())
PHI_A_PESS = c["persistencia_phi"] * 60 / MED_RENOV_P2     # [H] só a fração coberta pela janela medida chega à renovação
rng = np.random.default_rng(SEMENTE + 2)
B_INT = 2000
U2 = pv.sortear_uplifts(CAMP, B_INT, rng)
niv = lambda k: [PREM[k]["faixa"][n] for n in pl.CENARIOS]  # noqa: E731
r_niv = [0.5 * c["resgate_r"], c["resgate_r"], 2 * c["resgate_r"]]
luc_int = []
for b in range(B_INT):
    cb = dict(c)
    cb.update(persistencia_phi=float(rng.choice(niv("persistencia_phi"))),
              persistencia_phi_anual=float(rng.choice([PHI_A_PESS, c["persistencia_phi"], 1.0])),
              churn_pos_retencao_k=float(rng.choice(niv("churn_pos_retencao_k"))),
              custo_fadiga_contato=float(rng.choice(niv("custo_fadiga_contato"))), resgate_r=float(rng.choice(r_niv)))
    cb["uplift_mensal_desafio"] = -U2["u_d"][b] * cb["uplift_mensal_desafio__controle"]
    cb["uplift_mensal_cupom"] = -U2["u_c"][b] * cb["uplift_mensal_cupom__controle"]
    cb["uplift_anual_ativo_desafio"] = -U2["u_a"][b] * cb["uplift_anual_ativo_desafio__controle"]
    cb["uplift_email_R"] = U2["ef_r"][b]
    luc_int.append(roi.pnl_v2(g, cb, ia["total_brl"])["lucro_ciclo_brl"])
luc_int = np.array(luc_int)
boot = {"so_uplift": {"B": len(luc_u), "p_lucro_positivo": float((luc_u > 0).mean()), "media_brl": float(luc_u.mean()),
                      "ic90_brl": ic90(luc_u)},
        "integrado": {"B": B_INT, "p_lucro_positivo": float((luc_int > 0).mean()), "media_brl": float(luc_int.mean()),
                      "ic90_brl": ic90(luc_int),
                      "premissas_sorteadas": "φ do mensal, k e fadiga nos 3 níveis de premissas.json; φ do anual em "
                                             "{pessimista, base, 1}; resgate em ½, 1 e 2 × clique"},
        "unidade": "lucro econômico de um ciclo de 60 dias"}


def com(**kw):
    cc2 = dict(c)
    cc2.update(kw)
    return roi.pnl_v2(g, cc2, ia["total_brl"])["lucro_ciclo_brl"]


fx = lambda k, n: PREM[k]["faixa"][n]  # noqa: E731
du_lo = fx("uplift_cupom_menos_desafio_mensal", "pessimista")
du_hi = fx("uplift_cupom_menos_desafio_mensal", "otimista")
ud0 = c["uplift_mensal_desafio"]
L0 = ciclo["lucro_ciclo_brl"]
tornado = [
    {"premissa": "Persistência φ do mensal [H]", "baixo": 0.25, "alto": 1.0,
     "lucro_baixo_brl": com(persistencia_phi=0.25), "lucro_alto_brl": com(persistencia_phi=1.0)},
    {"premissa": "Persistência φ do anual [H]", "baixo": PHI_A_PESS, "alto": 1.0,
     "lucro_baixo_brl": com(persistencia_phi_anual=PHI_A_PESS), "lucro_alto_brl": com(persistencia_phi_anual=1.0)},
    {"premissa": "Uplift do desafio no mensal (IC95%)", "baixo": fx("uplift_mensal_desafio", "pessimista"), "alto": fx("uplift_mensal_desafio", "otimista"),
     "lucro_baixo_brl": com(uplift_mensal_desafio=fx("uplift_mensal_desafio", "pessimista"),
                            uplift_mensal_cupom=fx("uplift_mensal_desafio", "pessimista") + c["uplift_cupom_menos_desafio_mensal"]),
     "lucro_alto_brl": com(uplift_mensal_desafio=fx("uplift_mensal_desafio", "otimista"),
                           uplift_mensal_cupom=fx("uplift_mensal_desafio", "otimista") + c["uplift_cupom_menos_desafio_mensal"])},
    {"premissa": "Uplift do desafio no anual ativo (IC95%)", "baixo": fx("uplift_anual_ativo_desafio", "pessimista"),
     "alto": fx("uplift_anual_ativo_desafio", "otimista"),
     "lucro_baixo_brl": com(uplift_anual_ativo_desafio=fx("uplift_anual_ativo_desafio", "pessimista")),
     "lucro_alto_brl": com(uplift_anual_ativo_desafio=fx("uplift_anual_ativo_desafio", "otimista"))},
    {"premissa": "Fadiga por contato [H]", "baixo": 2.0, "alto": 0.0,
     "lucro_baixo_brl": com(custo_fadiga_contato=fx("custo_fadiga_contato", "pessimista")),
     "lucro_alto_brl": com(custo_fadiga_contato=fx("custo_fadiga_contato", "otimista"))},
    {"premissa": "Janela do uplift: 51 × 60 dias", "baixo": 51 / 60, "alto": 60 / 51,
     "lucro_baixo_brl": com(fator_janela=51 / 60), "lucro_alto_brl": com(fator_janela=60 / 51)},
    {"premissa": "Churn do retido k", "baixo": fx("churn_pos_retencao_k", "pessimista"), "alto": fx("churn_pos_retencao_k", "otimista"),
     "lucro_baixo_brl": com(churn_pos_retencao_k=fx("churn_pos_retencao_k", "pessimista")),
     "lucro_alto_brl": com(churn_pos_retencao_k=fx("churn_pos_retencao_k", "otimista"))},
    {"premissa": "Δu extra do cupom (IC95%)", "baixo": du_lo, "alto": du_hi,
     "lucro_baixo_brl": com(uplift_mensal_cupom=ud0 + du_lo), "lucro_alto_brl": com(uplift_mensal_cupom=ud0 + du_hi)},
    {"premissa": "Religamento do R por e-mail (IC95%)", "baixo": REL["ic_lo"], "alto": REL["ic_hi"],
     "lucro_baixo_brl": com(uplift_email_R=REL["ic_lo"]), "lucro_alto_brl": com(uplift_email_R=REL["ic_hi"])},
    {"premissa": "Resgate do cupom r", "baixo": 2 * c["resgate_r"], "alto": 0.5 * c["resgate_r"],
     "lucro_baixo_brl": com(resgate_r=2 * c["resgate_r"]), "lucro_alto_brl": com(resgate_r=0.5 * c["resgate_r"])},
    {"premissa": "Custo de IA (linha × 2 / só o calculado)", "baixo": 2 * ia["total_brl"], "alto": ia["calculado_brl"],
     "lucro_baixo_brl": L0 - ia["total_brl"], "lucro_alto_brl": L0 + ia["reserva_brl"]}]
for t_ in tornado:
    t_["amplitude_brl"] = abs(t_["lucro_alto_brl"] - t_["lucro_baixo_brl"])
tornado = sorted(tornado, key=lambda r: -r["amplitude_brl"])
janela = {"declaracao": "o uplift foi medido em 51 dias (10/08 a 30/09) e é aplicado ao risco de 60 dias como efeito relativo",
          "impacto_beneficio": {"se_o_efeito_nao_crescer_apos_51_dias": 51 / 60 - 1, "se_crescer_proporcional": 60 / 51 - 1},
          "lucro_ciclo_brl": {"51_60": com(fator_janela=51 / 60), "base": L0, "60_51": com(fator_janela=60 / 51)}}
phi_anual = {"base": c["persistencia_phi_anual"], "pessimista": PHI_A_PESS, "otimista": 1.0,
             "mediana_dias_ate_renovacao_P2": MED_RENOV_P2,
             "parcela_do_beneficio_P2": ciclo["beneficio_por_bloco_brl"]["D2"] / ciclo["beneficio_incremental_brl"],
             "fonte": "[H] base = φ do mensal (sem dado para diferenciar); pessimista = φ × 60 ÷ dias até a renovação mediana"}
LTV_V2, CAC_V2, N_V2, CHURN_V2 = 287.0, 142.0, 27901, 0.102
esc_v2 = LTV_V2 / LTV_P1_MIX
V_v2 = c["persistencia_phi"] * LTV_V2
t_v2 = float(pv.p_star_cupom(V_v2, c))
benef_mensal = float(xb.loc[ctb & xb["bloco"].isin(["D1", "C1"]), "beneficio"].sum())
rec_cob = cobertura["recall"]
rec_t = float(val.set_index("t").loc[T_OP, "recall"])
sens_v2 = {
    "fonte": "Aula 7, slides 4 e 17 (régua do 'case v2'); não bate com os dados entregues (D-S10-1)",
    "ltv_v2_brl": LTV_V2, "cac_v2_brl": CAC_V2, "ltv_nosso_mensal_brl": LTV_P1_MIX, "escala_ltv": esc_v2,
    "t_star_v2": t_v2, "t_star_base": T_STAR, "t_star_v2_dentro_da_faixa": bool(FAIXA[0] <= t_v2 <= FAIXA[1]),
    "p_star_cob_P1_v2": float(pv.p_star_cobertura(V_v2, U_D, c)),
    "lucro_ciclo_v2_brl": L0 + (esc_v2 - 1) * benef_mensal,
    "custo_por_retido_caixa_brl": ciclo["custo_por_retido_caixa_brl"], "kpi_cac_base": c["cac"], "kpi_cac_v2": CAC_V2,
    "perda_fn_aula7_v2": {"formula": "27.901 × 10,2% × (1 − recall) × R$ 287 (ilustrativo; N e churn do case v2 não se reproduzem)",
                          "cobertura_brl": max(0.0, N_V2 * CHURN_V2 * (1 - rec_cob) * LTV_V2),
                          "corte_no_t_star_brl": N_V2 * CHURN_V2 * (1 - rec_t) * LTV_V2},
    "nao_reproduzivel": ["27.901 assinantes", "churn de 10,2%/mês", "MRR perdido de R$ 113,5 mil", "orçamento de R$ 600 mil"],
    "decisao_muda": bool(not (FAIXA[0] <= t_v2 <= FAIXA[1]))}
print(f"P(lucro > 0): só uplift {pct(boot['so_uplift']['p_lucro_positivo'])}, integrado {pct(boot['integrado']['p_lucro_positivo'])} "
      f"(IC90 {brl(boot['integrado']['ic90_brl'][0])}; {brl(boot['integrado']['ic90_brl'][1])}). Janela 51×60: "
      f"{brl(janela['lucro_ciclo_brl']['51_60'])} a {brl(janela['lucro_ciclo_brl']['60_51'])}. φ do anual pessimista {sc(PHI_A_PESS)}.")
pd.DataFrame(tornado)[["premissa", "lucro_baixo_brl", "lucro_alto_brl", "amplitude_brl"]].round(0)

# %%
dt = pd.DataFrame(tornado)
dt_l = pd.concat([dt.assign(lado="limite desfavorável", v=dt.lucro_baixo_brl / 1000),
                  dt.assign(lado="limite favorável", v=dt.lucro_alto_brl / 1000)])
b0 = L0 / 1000
tor = alt.Chart(dt_l).mark_bar(size=16).encode(
    y=alt.Y("premissa:N", sort=list(dt.premissa), title=None, axis=alt.Axis(labelLimit=320)),
    x=alt.X("v:Q", title="Lucro do ciclo de 60 dias (R$ mil)"), x2=alt.X2("base:Q"),
    color=alt.Color("lado:N", scale=alt.Scale(domain=["limite desfavorável", "limite favorável"],
                                              range=[DATA["risco"], DATA["retencao"]]), legend=alt.Legend(orient="top", title=None))
).transform_calculate(base=str(b0))
rb = alt.Chart(pd.DataFrame({"x": [b0]})).mark_rule(color=INK).encode(x="x:Q")
fig_tor = alt.layer(tor, rb).properties(width=520, height=270, title=alt.Title(
    "O lucro depende mais da persistência e do uplift do desafio que do cupom",
    subtitle=[f"Lucro do ciclo no base: R$ {sc(b0, 1)} mil · cada barra move uma premissa"]))
viz.save_svg(fig_tor, "17_tornado")
fig_tor

# %% [markdown]
# ### Dimensionar contra o problema e KPIs com meta e gatilho
# Sempre na mesma janela: os retidos de um ciclo (60 dias) contra as saídas da base em 60 dias. KPIs com valor
# esperado, meta e gatilho; o orçamento mensal é o custo em regime (metade de um ciclo por mês).

# %%
serie = pd.DataFrame(R["churn"]["serie_mensal"])
s26 = serie[serie["mes"].between("2026-01", "2026-09")]
saidas_mes = float(s26["perdas"].mean())
saidas_60d = saidas_mes * MPC
comp = R["churn"]["composicao_por_plano_n"]
n_m, n_a = sum(comp["2026_mensal"].values()), sum(comp["2026_anual"].values())
rec_m = float(pl.receita_liquida_mensal(["mensal"], [None], c)[0])
rec_a = float(pl.receita_liquida_mensal(["anual"], [None], c)[0])
rec_saida = (n_m * rec_m + n_a * rec_a) / (n_m + n_a)
dim = {"saidas_mes_2026": saidas_mes, "saidas_60d_base": saidas_60d, "fonte_saidas": "churn.serie_mensal (média jan–set/2026)",
       "receita_liquida_media_por_saida_brl": rec_saida, "mix_saidas_mensal": n_m / (n_m + n_a),
       "mrr_perdido_mes_brl": saidas_mes * rec_saida,
       "mrr_perdido_mes_preco_cheio_brl": saidas_mes * (n_m * c["preco_mensal"] + n_a * c["preco_anual"] / 12) / (n_m + n_a),
       "saidas_esperadas_contatados_60d": ciclo["saidas_sem_contato_60d"],
       "saidas_evitadas_ciclo_60d": ciclo["saidas_evitadas_60d"], "retidos_persistentes_ciclo": ciclo["retidos_persistentes"],
       "pct_churn_devolvido_60d": ciclo["retidos_persistentes"] / saidas_60d,
       "pct_saidas_evitadas_sobre_saidas_60d": ciclo["saidas_evitadas_60d"] / saidas_60d,
       "pct_saidas_dos_contatados_evitadas": ciclo["saidas_evitadas_60d"] / ciclo["saidas_sem_contato_60d"],
       "retidos_persistentes_mes_regime": regime["retidos_persistentes_mes"],
       "mrr_devolvido_mes_regime_brl": regime["retidos_persistentes_mes"] * rec_saida,
       "leitura": "mesma janela: retidos persistentes de um ciclo (60 dias) ÷ saídas da base em 60 dias (≈ 2 × saídas/mês)"}
orc = {"orcamento_mes_brl": c["orcamento_crm_mes"], "reservado_mes_brl": res_cart["custo_reservado_mes_brl"],
       "esperado_mes_brl": res_cart["custo_esperado_mes_brl"], "custo_caixa_mes_regime_brl": regime["custo_caixa_mes_brl"],
       "folga_mes_brl": c["orcamento_crm_mes"] - res_cart["custo_reservado_mes_brl"],
       "fracao_reservada_mes": res_cart["fracao_orcamento_reservada_mes"],
       "fracao_esperada_mes": res_cart["custo_esperado_mes_brl"] / c["orcamento_crm_mes"],
       "leitura": "orçamento mensal = custo em regime (metade de um ciclo + IA do mês); é teto, não meta"}
# custos que o payback do ciclo não leva [H]: implantação, revisão humana das mensagens e MLOps
HORA_TEC, HORA_REV = 120.0, 40.0                             # [H] R$/hora (time de dados/CRM; revisor de CRM)
HORAS_IMPL = {"dados e pipeline": 80, "modelo e validação": 60, "CRM e integração dos canais": 60, "app e Space": 20}
IMPLANTACAO = HORA_TEC * sum(HORAS_IMPL.values())
FRAC_REV = R["genai"]["pregeracao"]["revisar_humano"]        # fração das mensagens que vai para revisão humana (v1)
MIN_REV = 2.0                                                # [H] minutos por mensagem revisada
msgs_mes = n_msgs / MPC
REVISAO_MES = FRAC_REV * msgs_mes * MIN_REV / 60 * HORA_REV
MLOPS_MES = 16 * HORA_TEC                                    # [H] monitoramento, recalibração por gatilho, re-treino rateado
caixa_ciclo = {n: fluxo[n]["caixa"].to_numpy() for n in pl.CENARIOS}
pp = {"sem_custos_extras": roi.payback_projeto(caixa_ciclo["base"]),
      "com_implantacao_revisao_mlops": roi.payback_projeto(caixa_ciclo["base"], IMPLANTACAO, REVISAO_MES + MLOPS_MES),
      "pessimista_com_custos": roi.payback_projeto(caixa_ciclo["pessimista"], IMPLANTACAO, REVISAO_MES + MLOPS_MES)}
payback_projeto = {"premissas": {"implantacao_horas": HORAS_IMPL, "hora_tecnica_brl": HORA_TEC, "implantacao_brl": IMPLANTACAO,
                                 "fracao_mensagens_revisadas": FRAC_REV, "minutos_por_revisao": MIN_REV, "hora_revisor_brl": HORA_REV,
                                 "mensagens_mes_regime": msgs_mes, "revisao_humana_mes_brl": REVISAO_MES,
                                 "mlops_mes_brl": MLOPS_MES, "fonte": "[H] horas e custos-hora; fração de revisão de genai.pregeracao"},
                   **{k: {"payback_meses": v["payback_meses"], "acumulado_12m_brl": v["acumulado_brl"][11],
                          "caixa_mensal_regime_brl": v["caixa_mensal_brl"][-1]} for k, v in pp.items()},
                   "leitura": "payback do PROJETO em regime (metade da carteira por mês), com e sem implantação, revisão e MLOps"}
lucro_mes_liquido = regime["lucro_mes_brl"] - REVISAO_MES - MLOPS_MES
print(f"Payback do projeto: {pp['sem_custos_extras']['payback_meses']} mês(es) sem custos extras; "
      f"{pp['com_implantacao_revisao_mlops']['payback_meses']} com implantação ({brl(IMPLANTACAO)}), revisão "
      f"({brl(REVISAO_MES)}/mês) e MLOps ({brl(MLOPS_MES)}/mês); pessimista {pp['pessimista_com_custos']['payback_meses']}.")
PREC_ESPERADA = float(P1.loc[acima_op, "p"].mean())
DESC_META, DESC_GAT = 0.002, 0.005                           # [H] descadastro por envio: alvo e ação
# meta = alvo para ESCALAR (decisão 117): o valor do KPI no cenário em que o ciclo ainda rende ROI ≥ 2× (benefício
# reduzido até lá); esperado = base; gatilho = ação (lucro do ciclo zerado, CAC, break-even ou teto)
ROI_ESCALA = 2.0
B_, C_ = ciclo["beneficio_incremental_brl"], ciclo["custo_total_brl"]
F_ESCALA, F_ZERO = (ROI_ESCALA + 1) * C_ / B_, C_ / B_
c_esc = dict(c, fator_janela=F_ESCALA)
ciclo_esc = roi.pnl_v2(g, c_esc, ia["total_brl"])
assert abs(ciclo_esc["roi_lucro_sobre_custo_total"] - ROI_ESCALA) < 1e-6
pb_esc = roi.payback_v2(g, c_esc, ia["total_brl"])
pp_esc = roi.payback_projeto(roi.fluxo_caixa_v2(g, c_esc, ia["total_brl"])["caixa"].to_numpy(), IMPLANTACAO, REVISAO_MES + MLOPS_MES)
reten = lambda f: 1 - (ciclo["saidas_sem_contato_60d"] - f * ciclo["saidas_evitadas_60d"]) / ciclo["n_contatados"]  # noqa: E731
n_braco_a = int(cart["e1"].eq("E1-A").sum())
uso_escala = (res_cart["custo_reservado_mes_brl"] + n_braco_a * c["custo_cupom_mensal"] / MPC) / c["orcamento_crm_mes"]
_rr = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
tx_template = _rr.get("genai_v2", {}).get("taxa_template")
TPL_META, TPL_GAT = 0.10, 0.25                                # [H] mensagens que caem no template seguro: alvo e pausa
CRIT_ROI = f"valor do KPI no cenário em que o ciclo ainda rende ROI ≥ {sc(ROI_ESCALA, 0)}× (uplift a {pct(F_ESCALA, 0)} do esperado)"
kpis = [
    {"kpi": "Uplift da política", "definicao": "saída em 60 dias do holdout elegível − da cobertura (P1 + P2)",
     "valor_esperado": delta_h, "meta": F_ESCALA * delta_h, "gatilho": F_ZERO * delta_h, "unidade": "fração (p.p./100)",
     "criterio_meta": CRIT_ROI, "frequencia": "a cada ciclo (leitura aos 60 dias)", "fonte": "experimentos_v2.holdout",
     "gatilho_regra": "abaixo do uplift que zera o lucro do ciclo por 2 leituras → parar e rever oferta e canal"},
    {"kpi": "Retenção em 60 dias da cobertura", "definicao": "1 − saída dos contatados em 60 dias",
     "valor_esperado": reten(1.0), "meta": reten(F_ESCALA), "gatilho": reten(F_ZERO), "unidade": "fração",
     "criterio_meta": CRIT_ROI, "frequencia": "a cada ciclo", "fonte": "roi_v2.ciclo",
     "gatilho_regra": "na retenção que zera o lucro do ciclo → parar e rever"},
    {"kpi": "Payback do ciclo", "definicao": "primeiro mês com o caixa acumulado de UM ciclo ≥ 0 (sem implantação nem MLOps)",
     "valor_esperado": cen["base"]["payback_ciclo_meses"], "meta": max(pb_esc, cen["base"]["payback_ciclo_meses"] + 1),
     "gatilho": cen["pessimista"]["payback_ciclo_meses"], "unidade": "meses",
     "criterio_meta": CRIT_ROI + "; no mínimo 1 mês de folga sobre o esperado",
     "frequencia": "mensal (caixa realizado)", "fonte": "roi_v2.cenarios", "gatilho_regra": "no payback do pessimista ou pior → rever custo de canal e cupom"},
    {"kpi": "Payback do projeto", "definicao": "meses até o caixa em regime pagar implantação, revisão e MLOps [H]",
     "valor_esperado": pp["com_implantacao_revisao_mlops"]["payback_meses"], "meta": pp_esc["payback_meses"], "gatilho": 12,
     "unidade": "meses", "criterio_meta": CRIT_ROI, "frequencia": "mensal", "fonte": "roi_v2.payback_projeto; gatilho [H]",
     "gatilho_regra": "sem payback em 12 meses → rever escopo da implantação (no pessimista o projeto não se paga em 36)"},
    {"kpi": "Custo por retido incremental (caixa)", "definicao": "custo de CAIXA do ciclo ÷ retidos persistentes (saídas evitadas × φ)",
     "valor_esperado": ciclo["custo_por_retido_caixa_brl"], "meta": ciclo_esc["custo_por_retido_caixa_brl"], "gatilho": c["cac"],
     "unidade": "R$", "criterio_meta": CRIT_ROI, "frequencia": "a cada leitura do holdout", "fonte": "roi_v2.ciclo; enunciado (CAC R$ 118)",
     "gatilho_regra": "≥ CAC: reter custaria mais que adquirir → cortar o canal mais caro"},
    {"kpi": "Custo por retido incremental (com fadiga)", "definicao": "custo de caixa + fadiga [H] ÷ retidos persistentes",
     "valor_esperado": ciclo["custo_por_retido_total_brl"], "meta": ciclo_esc["custo_por_retido_total_brl"], "gatilho": c["cac"],
     "unidade": "R$", "criterio_meta": CRIT_ROI, "frequencia": "a cada leitura do holdout", "fonte": "roi_v2.ciclo",
     "gatilho_regra": "≥ CAC → reduzir a frequência de contato"},
    {"kpi": "Precisão do cupom (topo do mensal acima de t*)", "definicao": "saída em 60 dias do braço A do E1 ÷ (1 − u do desafio)",
     "valor_esperado": PREC_ESPERADA, "meta": 1.5 * PREC_BE, "gatilho": PREC_BE, "unidade": "fração",
     "criterio_meta": "precisão em que o cupom paga o resgate com 50% de folga (1,5 × break-even): só aí o cupom escala",
     "frequencia": "a cada ciclo", "fonte": "threshold.cupom.precisoes; validacao.precisao_cupom (manchete)",
     "gatilho_regra": "abaixo do break-even por 2 ciclos → subir o percentil do cupom ou recalibrar"},
    {"kpi": "Resgate do cupom r̂", "definicao": "cupons usados na 1ª cobrança ÷ cupons enviados (E1-B)",
     "valor_esperado": c["resgate_r"], "meta": PREC_ESPERADA * DU * V_ACIMA / (1.5 * c["custo_cupom_mensal"]),
     "gatilho": 2 * c["resgate_r"], "unidade": "fração",
     "criterio_meta": "resgate máximo em que o cupom, na precisão esperada, ainda paga o resgate com 50% de folga",
     "frequencia": "primeira metade e depois mensal", "fonte": "premissas.resgate_r", "gatilho_regra": "acima de 2 × clique → recalcular t*"},
    {"kpi": "Descadastro por envio (fadiga)", "definicao": "descadastros ÷ e-mails enviados (cobertura e E4)",
     "valor_esperado": None, "meta": DESC_META, "gatilho": DESC_GAT, "unidade": "fração",
     "criterio_meta": "[H] sem linha de base: a primeira metade do ciclo 1 calibra o alvo",
     "frequencia": "diário", "fonte": "[H] alvo e gatilho até haver linha de base; E4 e guardrails medem",
     "gatilho_regra": "acima do gatilho em um dia → pausar o envio e rever texto e frequência"},
    {"kpi": "Mensagens que caem no template seguro", "definicao": "mensagens do lote que reprovam duas vezes nos guardrails ÷ mensagens do lote",
     "valor_esperado": tx_template, "meta": TPL_META, "gatilho": TPL_GAT, "unidade": "fração",
     "criterio_meta": "[H] alvo para estender a GenAI a toda a cobertura (E5): no máximo 1 em 10 mensagens no template",
     "frequencia": "a cada lote", "fonte": "genai_v2.taxa_template",
     "gatilho_regra": "acima do gatilho → pausar o lote e rever briefing, gancho e guardrails"},
    {"kpi": "Uso do orçamento", "definicao": "reserva do mês em regime ÷ R$ 40 mil", "valor_esperado": orc["fracao_reservada_mes"],
     "meta": uso_escala, "gatilho": 1.0, "unidade": "fração",
     "criterio_meta": "uso do orçamento se o cupom escalar para todo o topo do mensal (E1 adotado)",
     "frequencia": "mensal", "fonte": "roi_v2.orcamento", "gatilho_regra": "reserva acima do teto: o braço cupom encolhe antes do sorteio"}]
assert all(k["meta"] != k["gatilho"] for k in kpis), "meta e gatilho iguais"
assert all(k["meta"] != k["valor_esperado"] for k in kpis if k["valor_esperado"] is not None), "meta igual ao esperado"
kpis_regra = {"meta": "alvo para ESCALAR, com critério escrito em cada linha (em geral: ROI do ciclo ≥ 2×)",
              "esperado": "valor do cenário base", "gatilho": "valor que dispara a ação escrita em gatilho_regra",
              "roi_escala": ROI_ESCALA, "fracao_do_uplift_na_meta": F_ESCALA, "fracao_do_uplift_que_zera_o_lucro": F_ZERO}
print(f"Problema: {num(saidas_mes)} saídas/mês ({num(saidas_60d)} em 60 dias). Um ciclo evita {num(ciclo['saidas_evitadas_60d'])} "
      f"saídas em 60 dias e retém {num(ciclo['retidos_persistentes'])} de forma persistente: {pct(dim['pct_churn_devolvido_60d'])} "
      f"das saídas de 60 dias da base. Orçamento: {pct(orc['fracao_reservada_mes'], 0)} reservado por mês.")
pd.DataFrame(kpis)[["kpi", "valor_esperado", "meta", "gatilho", "unidade"]]

# %%
fc = pd.concat([f.assign(cenario=n) for n, f in fluxo.items()])
fc["acum_mil"] = fc["acumulado"] / 1000
esc_f = alt.Scale(domain=["pessimista", "base", "otimista"], range=[DATA["risco"], DATA["valor"], DATA["retencao"]])
fig_fc = alt.layer(
    alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=MUTED).encode(y="y:Q"),
    alt.Chart(fc).mark_line(strokeWidth=2.5).encode(
        x=alt.X("mes:Q", title="Mês depois do início do ciclo"), y=alt.Y("acum_mil:Q", title="Caixa acumulado do ciclo (R$ mil)"),
        color=alt.Color("cenario:N", scale=esc_f, legend=alt.Legend(orient="top", title="Reversão (uplift)")))
).properties(width=560, height=240, title=alt.Title("Payback de um ciclo nos três cenários de reversão (sem implantação)",
                                                     subtitle=["Só o uplift muda entre os cenários; fadiga fora (não é caixa)"]))
viz.save_svg(fig_fc, "17_fluxo_caixa")
fig_fc

# %% [markdown]
# ## 12. Registro em `results.json` (contrato `docs/contrato_numeros_s10.md`)

# %%
viz.record("threshold", {
    "fonte": "notebooks/17_politica_v2.py; src/vitaliza/politica_v2.py", "unidade": "ciclo de 60 dias (carteira inteira)",
    "ltv": {"formula": "mensal: (receita líquida − R$ 4,20) × Σ_{t<12} (1 − k)^t; anual: (anuidade líquida − 12 × R$ 4,20) × "
                       "(1 − religamento); sem φ e sem desconto temporal [H]",
            "mensal_mix_brl": LTV_P1_MIX, "mensal_por_canal_brl": ltv_canal, "anual_mix_brl": LTV_P2_MIX,
            "meses_de_margem_mensal": pv.meses_mensal(c), "k_mensal": c["churn_pos_retencao_k"]},
    "valor_reter": {"phi": c["persistencia_phi"], "phi_anual": c["persistencia_phi_anual"], "P1_mix_brl": V_P1_MIX,
                    "P2_mix_brl": V_P2_MIX, "formula": "V = φ do plano × LTV (φ [H])"},
    "cobertura": cobertura,
    "cupom": {"formula": "t* = r × R$ 35,91 ÷ (Δu relativo extra × V)", "resgate_r": c["resgate_r"],
              "custo_cupom_brl": c["custo_cupom_mensal"], "du_rel_extra": DU, "valor_reter_P1_brl": V_P1_MIX,
              "t_star_formula": T_STAR, "t_star_por_canal": T_CANAL, "t_operacional": T_OP,
              "t_argmax_curva": T_MAX, "faixa": {"lo": FAIXA[0], "hi": FAIXA[1],
                                                 "criterio": "cortes com lucro esperado ≥ 90% do máximo (carteira de 30/09)"},
              "percentil_operacao_P1": FRAC[T_OP],
              "operacao": "regra: o topo percentil_operacao_P1 do P1 ativo por score, a cada ciclo (com ou sem holdout)",
              "clientes_ciclo": int(acima_op.sum()), "pct_P1_operado": float(acima_op.sum() / len(P1)),
              "pct_ativos": float(acima_op.sum() / N_ATIVOS),
              "base_pct": "clientes do ciclo fora do holdout ÷ P1 operado e ÷ 14.753 ativos",
              "custo_falso_positivo_brl": R_CUP, "ganho_extra_acerto_brl": DU * V_P1_MIX,
              "precisao_break_even": PREC_BE, "reducao_break_even_pp": 100 * R_CUP / V_ACIMA,
              "lucro_no_t_star_brl": LUCRO_T, "lucro_maximo_brl": LUCRO_MAX, "validacao_arena": validacao,
              "grade": grade,
              "precisoes": {"teste_01_08_controle": validacao["precisao"], "esperada_carteira_30_09": PREC_ESPERADA,
                            "nota": "manchete em validacao.precisao_cupom (média das três dobras)"},
              "curva": curva.to_dict(orient="records"), "figura": "outputs/figures/17_cupom_curva.svg"},
    "canais": canais, "oferta_anual": oferta_anual,
    "tabela_cortes": tabela.to_dict(orient="records"),
    "matriz_confusao_t_star": conf,
    "frase_precisao_recall": frase,
})
viz.record("politica_v2", {
    "fonte": "notebooks/17_politica_v2.py; politica_v2.decidir_v2",
    "base": origem_base, "unidade": "ciclo de 60 dias (carteira inteira); a operação roda metade por mês",
    "regra": {"cadencia": "cada cliente elegível recebe o ciclo uma vez a cada 60 dias (metade da carteira por mês)",
              "cobertura": "P1 e P2 ativos com p ≥ p*_cob: desafio por e-mail no dia 0 + 1 push no dia 3",
              "cupom": "P1 com score ≥ t* (topo do P1 por percentil): E1 50/50 cupom × desafio, estratificado por E2/E3; "
                       "cupom no máximo 1 vez a cada 12 meses",
              "canais": "topo 300 da cobertura: E3 (ligação do CS × só e-mail); 1.500 seguintes: E2 (WhatsApp × só e-mail)",
              "R": "R ativo: E4 (e-mail de religamento × nada); R parado: deixar ir",
              "fora": fora["regra"],
              "ganho": "u × p × V − custo do canal − fadiga [H] (− r × R$ 35,91 no cupom); p em nível [H]",
              "persona": "só o tom do briefing; sem efeito no ganho"},
    "carteira": {"resumo": res_cart, "arquivo": "outputs/cache/carteira_v2_30_09.parquet", "colunas": list(cart.columns)},
    "quem_fica_de_fora": fora, "silencio": silencio,
    "comparacao": {"carteira": comp_cart, "arena": comp_arena, "orcamento_ingenua": orc_ing,
                   "figura": "outputs/figures/17_politicas.svg"},
    "onde_o_modelo_paga": {"cupom": {"delta_brl": comp_cart["v2_menos_so_estrato_brl"], "ic90": comp_cart["ic90"]["v2_menos_so_estrato"],
                                     "leitura": "o score escolhe quem recebe o cupom (v2 − só estrato), por ciclo"},
                           "canal_escasso": valor_escasso,
                           "nota": "valores da v2; o número da v1 (politica.onde_o_modelo_paga) não se soma a estes"},
    "oferta_pausa_lesao": pausa,
    "tese": (f"A regra econômica (estrato da campanha + break-even do cupom) evita {brl(-comp_cart['ingenua_menos_so_estrato_brl'])} "
             f"por ciclo contra o cupom para todo o mensal, que ainda reservaria {brl(orc_ing['reserva_100pct_mes_brl'])} por mês "
             f"contra R$ 40 mil. O score soma {brl(comp_cart['v2_menos_so_estrato_brl'])} por ciclo [IC90 "
             f"{brl(comp_cart['ic90']['v2_menos_so_estrato'][0])}; {brl(comp_cart['ic90']['v2_menos_so_estrato'][1])}] ao "
             f"escolher QUEM recebe o cupom: no topo de {pct(FRAC_T)} do mensal, a precisão é {pct(validacao['precisao'])} contra "
             f"{pct(PREC_BE)} de break-even (estável nas três dobras: validacao.cupom_dobras). E vale até "
             f"{brl(valor_escasso['delta_brl'])} por ciclo se o E2 ou o E3 provarem que um canal escasso tem efeito: é onde "
             f"ordenar pesa."),
})
viz.record("payoff", {
    "fonte": "notebooks/17_politica_v2.py; politica_v2.matriz_payoff e criterios_decisao",
    "unidade": "R$ por ciclo de 60 dias: lucro do cupom sobre o desafio na carteira operada (P1 fora do holdout)",
    "acoes": [{"corte": t, "clientes": int((P1["p"] >= t).sum()), "percentil_regra_P1": float((d.loc[p1_ativo, "p"] >= t).mean())}
              for t in CORTES_PAYOFF],
    "estados": estados.to_dict(orient="records"),
    "matriz": [{"corte": float(t), "estado": e, "payoff_brl": float(Mpay.loc[t, e])} for t in Mpay.index for e in Mpay.columns],
    "criterios": {k: {"escolha": crit["escolha"][k], "valor": crit["valores"][k][str(crit["escolha"][k])],
                      "valores_por_corte": crit["valores"][k]} for k in ["maximin", "laplace", "maximax", "minimax_regret"]},
    "regret_max_por_corte": crit["valores"]["minimax_regret"],
    "com_sem_cupom": {"escolha": crit0["escolha"], "valores": crit0["valores"]},
    "recomendacao": {"corte": recomendado, "texto": rec_txt},
    "figura": "outputs/figures/17_payoff.svg",
})
viz.record("experimentos_v2", {
    "fonte": "notebooks/17_politica_v2.py; politica_v2.poder, mde, prob_gate e semana_conclusao",
    "convencoes": {"alfa": pv.ALFA, "poder": pv.PODER, "teste": "z bicaudal para diferença de proporções (MDE)",
                   "gate": "adota: estimativa ≥ break-even e IC80% unilateral > 0; abandona: limite superior do IC80% "
                           "unilateral < break-even; senão continua",
                   "concluir": "P(adotar | efeito de interesse) ≥ 80% (horizonte fixo); P(adotar | efeito nulo) ≤ 20%",
                   "ciclo": "cada cliente recebe o ciclo uma vez a cada 60 dias; a carteira roda em duas metades mensais",
                   "calendario": "K ciclos = 2K meses de envios; leitura 60 dias + 1 semana depois do último envio",
                   "semana_10": "só leitura parcial e gate de segurança (descadastro, reclamação, r̂)",
                   "criterio_gate": CRITERIO_GATE, "criterio_holdout": CRITERIO_HOLDOUT,
                   "p_adotar_se_esperado": "P(adotar) quando o efeito é o esperado (referência), além do de interesse",
                   "holdout": c["controle_permanente"], "max_ciclos": MAX_ONDAS},
    "e1": e1, "e2": e2, "e3": e3, "e4": e4, "e5": e5, "holdout": hold, "gates": gates, "antes_depois": antes, "cronograma": cron,
    "figura": "outputs/figures/17_ondas_e1.svg",
})
viz.record("roi_v2", {
    "fonte": "notebooks/17_politica_v2.py; src/vitaliza/roi.py (bloco v2)",
    "unidade": "ciclo de 60 dias (carteira inteira); regime mensal = ciclo ÷ 2",
    "premissas": [
        {"nome": "cadencia_dias", "valor": pv.CADENCIA_DIAS, "fonte": "decisão 100: casa com a janela do rótulo e do uplift"},
        {"nome": "meses_por_ciclo", "valor": MPC, "fonte": "operação em duas metades mensais por hash"},
        {"nome": "t_operacional", "valor": T_OP, "fonte": "threshold.cupom.t_star_formula (arredondado)"},
        {"nome": "n_topo_cs", "valor": N_CS, "fonte": "enunciado: teto de 300 atendimentos/mês"},
        {"nome": "n_topo_whatsapp", "valor": N_WA, "fonte": "enunciado: teto de 1.500 mensagens/mês"},
        {"nome": "fracao_teste", "valor": 0.5, "fonte": "desenho 50/50 (poder máximo para n fixo)"},
        {"nome": "persistencia_phi_anual", "valor": c["persistencia_phi_anual"], "faixa": [PHI_A_PESS, 1.0], "fonte": phi_anual["fonte"]},
        {"nome": "uplift_email_R", "valor": c["uplift_email_R"], "faixa": [REL["ic_lo"], REL["ic_hi"]],
         "fonte": "campanha.religamento_desligados_desafio (efeito e IC95%; n.s.)"},
        {"nome": "mensagens_por_contato", "valor": 2, "fonte": "genai.pregeracao (principal + alternativa); +1 por WhatsApp/CS"},
        {"nome": "custo_mensagem_usd", "valor": R["genai"]["custo"]["por_mensagem_usd"], "fonte": "genai.custo.por_mensagem_usd"},
        {"nome": "infra_usd_hora", "valor": INFRA_USD_H, "fonte": "[H] Hugging Face Spaces, CPU upgrade (conferir na publicação)"},
        {"nome": "horas_mes", "valor": HORAS_MES, "fonte": "24 h × 365 ÷ 12"},
        {"nome": "cambio_brl_usd", "valor": c["cambio_brl_usd"], "fonte": "premissas.cambio_brl_usd"},
        {"nome": "ltv_case_v2", "valor": LTV_V2, "fonte": "Aula 7, slide 17 (case v2)"},
        {"nome": "cac_case_v2", "valor": CAC_V2, "fonte": "Aula 7, slide 17 (case v2)"}],
    "ia": ia, "ciclo": ciclo, "regime": regime, "linhas": lin_pl.to_dict(orient="records"),
    "cenarios": cen, "payback_ciclo_meses": cen["base"]["payback_ciclo_meses"],
    "payback_nota": "payback DO CICLO: meses até o caixa de um ciclo se pagar; sem implantação (dados, app, MLOps) nem time",
    "fluxo_caixa": {n: {"mes": f["mes"].tolist(), "caixa": f["caixa"].tolist(), "acumulado": f["acumulado"].tolist()}
                    for n, f in fluxo.items()},
    "fluxo_caixa_nota": "caixa sem a fadiga [H]; soma = lucro de caixa do ciclo",
    "bootstrap": boot, "sensibilidade": tornado, "janela_51_60": janela, "phi_anual": phi_anual,
    "sensibilidade_v2": sens_v2, "kpis": kpis, "dimensionamento": dim, "orcamento": orc,
    "payback_projeto": payback_projeto, "lucro_mes_liquido_revisao_mlops_brl": lucro_mes_liquido, "kpis_regra": kpis_regra,
    "carteira_agregada": g.to_dict(orient="records"),
    "figuras": ["outputs/figures/17_tornado.svg", "outputs/figures/17_fluxo_caixa.svg"],
})
viz.merge_results()
print("gravado: threshold, politica_v2, payoff, experimentos_v2, roi_v2")

# %% [markdown]
# ## Resumo executivo (gerado dos números gravados)

# %%
RR = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
th, pv2, pay, ex2, r2 = (RR[k] for k in ["threshold", "politica_v2", "payoff", "experimentos_v2", "roi_v2"])
print(f"1. Um score, três cortes. Cobertura: p*_cob {pct(th['cobertura']['p_star_P1'])} → {num(th['cobertura']['clientes_ciclo'])} "
      f"clientes por ciclo ({pct(th['cobertura']['pct_ativos'])} dos ativos), recall {pct(th['cobertura']['recall'])}. Cupom: t* "
      f"{sc(th['cupom']['t_star_formula'], 3)} (faixa {sc(th['cupom']['faixa']['lo'])}–{sc(th['cupom']['faixa']['hi'])}), "
      f"{num(th['cupom']['clientes_ciclo'])} clientes por ciclo ({pct(th['cupom']['pct_P1_operado'])} do P1 operado, "
      f"{pct(th['cupom']['pct_ativos'])} dos ativos), precisão {pct(th['cupom']['validacao_arena']['precisao'])} contra "
      f"{pct(th['cupom']['precisao_break_even'])} de break-even.")
print(f"2. {pv2['tese']}")
print(f"3. Payoff: Maximin {pay['criterios']['maximin']['escolha']}, Laplace {pay['criterios']['laplace']['escolha']}, "
      f"Maximax {pay['criterios']['maximax']['escolha']}, minimax regret {pay['criterios']['minimax_regret']['escolha']}.")
print("4. " + "; ".join((f"{g_['teste'].split(' ·')[0]} decide em {g_['ciclos_para_concluir']} ciclo(s), semana "
                          f"{g_['semana_conclusao']:.0f}") if g_["ciclos_para_concluir"] else
                         f"{g_['teste'].split(' ·')[0]} não fecha no break-even (gate de segurança e descarte de efeito grande)"
                         for g_ in ex2["gates"]) + ".")
print(f"5. ROI: lucro {brl(r2['ciclo']['lucro_ciclo_brl'])} por ciclo de 60 dias = {brl(r2['regime']['lucro_mes_brl'])} por mês em "
      f"regime (pessimista {brl(r2['cenarios']['pessimista']['lucro_ciclo_brl'])}, otimista {brl(r2['cenarios']['otimista']['lucro_ciclo_brl'])} "
      f"por ciclo); ROI {sc(r2['ciclo']['roi_lucro_sobre_custo_total'], 1)}×; payback do ciclo {r2['payback_ciclo_meses']} meses; "
      f"custo por retido {brl(r2['ciclo']['custo_por_retido_caixa_brl'])} contra CAC R$ 118; P(lucro > 0) integrado "
      f"{pct(r2['bootstrap']['integrado']['p_lucro_positivo'])}; devolve {pct(r2['dimensionamento']['pct_churn_devolvido_60d'])} "
      f"das saídas de 60 dias; usa {pct(r2['orcamento']['fracao_reservada_mes'], 0)} do orçamento mensal.")
