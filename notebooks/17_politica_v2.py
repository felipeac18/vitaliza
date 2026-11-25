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
# - **Dobra rotulada (arena):** braço controle da coorte de 31/07, com o desfecho observado em 60 dias e peso IPW.
#   É a única dobra com rótulo e sem contato. **Ressalva:** o Platt de produção foi ajustado nela; a precisão
#   observada é honesta, mas o mapa score → probabilidade é in-sample. A 1.1b acrescenta dobras temporais.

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
arena["plano"] = np.where(arena["publico"].eq("P1"), "mensal", "anual")
arena["parado"] = arena["zero_treino_2m"].astype(bool)
arena["V"] = pl.valor_retencao(arena["plano"], pl.receita_liquida_mensal(arena["plano"], arena["canal_cobranca"], c), c)
arena["LTV"] = pv.ltv(arena["plano"], arena["canal_cobranca"], c)
A12 = arena[~arena["parado"]].reset_index(drop=True)            # P1 + P2 ativos
A1 = A12[A12["publico"].eq("P1")].reset_index(drop=True)          # P1 ativo: a dobra do cupom
print(origem_base)
print({"carteira": len(d), "P1": cont["P1"], "P2": cont["P2"], "R": cont["R"], "arena_P1_P2_ativos": len(A12),
       "arena_P1_ativos": len(A1), "positivos_P1": int(A1["rotulo"].sum())})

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
# a próxima onda). O falso negativo custa o que o desafio teria salvo: uplift relativo × V. Como o erro de deixar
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
    "clientes_mes": int(cob_op.sum()), "clientes_com_holdout": int(cob.sum()),
    "pct_ativos": float(cob.sum() / N_ATIVOS), "pct_P1_P2_ativos": float(cob.sum() / ativo.sum()),
    "abaixo_p_star": int((ativo & ~cob).sum()),
    "precisao": m_cob["precisao"], "recall": m_cob["recall"], "fonte_metricas": "arena (controle 31/07, IPW)"}
print(f"p*_cob: P1 {pct(PSTAR_COB_P1)} · P2 {pct(PSTAR_COB_P2)}. Falso positivo {brl2(FP_COB)}; falso negativo no "
      f"P1 {brl2(FN_COB_P1)} ({sc(FN_COB_P1 / FP_COB, 0)} vezes mais caro).")
print(f"Cobertura: {num(cob_op.sum())} clientes por onda fora do holdout ({pct(cob.sum() / N_ATIVOS)} dos ativos, "
      f"com o holdout); na dobra, precisão {pct(m_cob['precisao'])} e recall {pct(m_cob['recall'])}.")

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
print(f"Corte operado {sc(T_OP)} = topo {pct(FRAC_T)} do P1 ativo: {num(acima_op.sum())} clientes por onda fora do "
      f"holdout; lucro do cupom sobre o desafio {brl(LUCRO_T)} (máximo da curva {brl(LUCRO_MAX)} em {sc(T_MAX, 3)}).")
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
validacao = {"dobra": "arena: controle da coorte de 31/07, rótulo de 60 dias, peso IPW (P1 ativo)",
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
    y=alt.Y("lucro_mil:Q", title="Lucro do cupom sobre o desafio (R$ mil por onda)"))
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
              "dobra de 31/07 com IC95%"]))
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
orc_ing = {"n_cupons": n1, "reserva_100pct_brl": n1 * c["custo_cupom_mensal"], "esperado_brl": n1 * R_CUP,
           "orcamento_brl": c["orcamento_crm_mes"],
           "fracao_orcamento_esperada": n1 * R_CUP / c["orcamento_crm_mes"],
           "fracao_orcamento_reserva": n1 * c["custo_cupom_mensal"] / c["orcamento_crm_mes"]}
print(f"Carteira (P1, por onda): só estrato {brl(so0)} · ingênua {brl(ing0)} · v2 {brl(v20)}.")
print(f"v2 − ingênua = {brl(v20 - ing0)} [IC90 {brl(ic90(v2_b - ing_b)[0])}; {brl(ic90(v2_b - ing_b)[1])}]; "
      f"v2 − só estrato = {brl(v20 - so0)} [IC90 {brl(ic90(v2_b - so_b)[0])}; {brl(ic90(v2_b - so_b)[1])}].")
print(f"Dobra: v2 − ingênua = {brl(comp_arena['v2_menos_ingenua_brl'])} [IC95 {brl(comp_arena['ic95']['v2_menos_ingenua'][0])}; "
      f"{brl(comp_arena['ic95']['v2_menos_ingenua'][1])}].")
print(f"Ingênua no orçamento: {num(n1)} cupons = {brl(orc_ing['esperado_brl'])} esperados "
      f"({pct(orc_ing['fracao_orcamento_esperada'], 0)} dos R$ 40 mil) e {brl(orc_ing['reserva_100pct_brl'])} se todos resgatarem.")

# %%
dp = pd.DataFrame([
    {"Política": "Só estrato (desafio a todos)", "v": so0, "lo": ic90(so_b)[0], "hi": ic90(so_b)[1], "cor": "neutro"},
    {"Política": "Ingênua (cupom a todo o mensal)", "v": ing0, "lo": ic90(ing_b)[0], "hi": ic90(ing_b)[1], "cor": "risco"},
    {"Política": f"v2 (cupom acima de {sc(T_OP)})", "v": v20, "lo": ic90(v2_b)[0], "hi": ic90(v2_b)[1], "cor": "retencao"}])
for k in ["v", "lo", "hi"]:
    dp[k] = dp[k] / 1000
esc_c = alt.Scale(domain=["neutro", "risco", "retencao"], range=[DATA["neutro"], DATA["risco"], DATA["retencao"]])
barras = alt.Chart(dp).mark_bar(size=34).encode(
    y=alt.Y("Política:N", sort=None, title=None), x=alt.X("v:Q", title="Lucro no mensal (R$ mil por onda, contra não contatar)"),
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
            "pct_publico": float(sel_cart_all.sum() / ativo.sum()), "pct_ativos": float(sel_cart_all.sum() / N_ATIVOS),
            "clientes_mes": int(sel_cart_op.sum()), "precisao": m["precisao"], "precisao_ic": None, "recall": m["recall"],
            "custo_brl": float(sel_cart_op.sum() * FP_COB), "perda_fn_bruta_brl": fn_b,
            "perda_fn_liquida_brl": fn_b * u_at * c["persistencia_phi"], "custo_fp_brl": m["fp_w"] * esc * FP_COB,
            "lucro_esperado_brl": float(d.loc[sel_cart_op, "g_des"].sum()), "risco": risco}


topo10_all = ativo & pv.topo(np.where(ativo, d["p"], -1), 0.10)
linhas.append(linha_cob(f"Cobertura (p ≥ p*_cob ≈ {sc(PSTAR_COB_P1, 3)})", cob_op, cob, selA,
                        "fadiga e descadastro [H]; o e-mail de agosto não testou o efeito de ondas seguidas"))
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
                   "score_min": t, "pct_publico": float(sel_all.sum() / p1_ativo.sum()),
                   "pct_ativos": float(sel_all.sum() / N_ATIVOS), "clientes_mes": int(sel_op.sum()),
                   "precisao": float(vv["precisao"]), "precisao_ic": list(vv["precisao_ic"]), "recall": float(vv["recall"]),
                   "custo_brl": float(sel_op.sum() * R_CUP), "custo_reserva_100pct_brl": float(sel_op.sum() * c["custo_cupom_mensal"]),
                   "perda_fn_bruta_brl": fn_b, "perda_fn_liquida_brl": fn_b * DU * c["persistencia_phi"],
                   "custo_fp_brl": m["fp_w"] * esc * R_CUP, "lucro_esperado_brl": float(P1.loc[sel_op, "g_cup"].sum()),
                   "risco": risco})
linhas.append({"camada": "cupom", "corte": "Cupom para todo o mensal (ingênua)", "score_min": 0.0, "pct_publico": 1.0,
               "pct_ativos": float(p1_ativo.sum() / N_ATIVOS), "clientes_mes": n1,
               "precisao": float(np.average(A1["rotulo"], weights=A1["peso_ipw"])), "precisao_ic": None, "recall": 1.0,
               "custo_brl": n1 * R_CUP, "custo_reserva_100pct_brl": n1 * c["custo_cupom_mensal"], "perda_fn_bruta_brl": 0.0,
               "perda_fn_liquida_brl": 0.0, "custo_fp_brl": float(((1 - A1["rotulo"]) * A1["peso_ipw"]).sum() * N_P1_OP / A1["peso_ipw"].sum() * R_CUP),
               "lucro_esperado_brl": float(P1["g_cup"].sum()), "risco": "estoura o orçamento se o resgate for alto"})
for k, v in canais.items():
    grp = grp_cs if k == "cs" else grp_wa
    linhas.append({"camada": "canal", "corte": ("Ligação do CS · topo 300" if k == "cs" else "WhatsApp · 1.500 seguintes"),
                   "score_min": v["score_min"], "pct_publico": float(len(grp) / ativo.sum()),
                   "pct_ativos": float(len(grp) / N_ATIVOS), "clientes_mes": int(len(grp)), "precisao": v["precisao"],
                   "precisao_ic": v["precisao_ic"], "recall": v["recall_na_cobertura"],
                   "custo_brl": float(len(grp) * (v["custo_brl"] + c["custo_fadiga_contato"])),
                   "perda_fn_bruta_brl": None, "perda_fn_liquida_brl": None, "custo_fp_brl": None, "lucro_esperado_brl": None,
                   "risco": "canal não testado: teste 50/50, uplift zero no base [H]"})
tabela = pd.DataFrame(linhas)
tabela[["camada", "corte", "score_min", "pct_ativos", "clientes_mes", "precisao", "recall", "custo_brl",
        "perda_fn_bruta_brl", "perda_fn_liquida_brl", "lucro_esperado_brl"]].round(3)

# %%
mT = pv.metricas(A1["rotulo"], pv.topo(A1["p_lgbm_recal"], FRAC[T_OP], A1["peso_ipw"]), A1["peso_ipw"])
esc = N_P1_OP / A1["peso_ipw"].sum()
ganho_vp = DU * V_P1_MIX - R_CUP
conf = {"base": f"decisão do cupom (no lugar do desafio) no corte {sc(T_OP)}; dobra de 31/07 reescalada para os "
                f"{num(N_P1_OP)} P1 operados",
        "vp": {"n": mT["vp_w"] * esc, "brl_por_cliente": ganho_vp, "leitura": "sairia e recebeu cupom: Δu × V − r × R$ 35,91"},
        "fp": {"n": mT["fp_w"] * esc, "brl_por_cliente": -R_CUP, "leitura": "ficaria e recebeu cupom: resgate queimado"},
        "fn": {"n": mT["fn_w"] * esc, "brl_por_cliente": -ganho_vp, "leitura": "sairia e ficou só com o desafio: ganho extra que se perde"},
        "vn": {"n": mT["vn_w"] * esc, "brl_por_cliente": R_CUP, "leitura": "ficaria e não recebeu cupom: resgate economizado (contra a ingênua)"}}
for k in ["vp", "fp", "fn", "vn"]:
    conf[k]["brl_total"] = conf[k]["n"] * conf[k]["brl_por_cliente"]
conf["lucro_da_decisao_brl"] = conf["vp"]["brl_total"] + conf["fp"]["brl_total"]
frase = (f"Na cobertura (desafio por e-mail + push), pesa o recall: deixar passar quem vai sair custa {brl2(FN_COB_P1)} "
         f"no mensal e o alarme falso custa {brl2(FP_COB)}, por isso entra todo ativo acima de {pct(PSTAR_COB_P1)} de risco. "
         f"No cupom do mensal, pesa a precisão: cada falso positivo queima {brl2(R_CUP)} de resgate e o acerto só rende "
         f"{brl2(DU * V_P1_MIX)} a mais que o desafio, então o cupom vai só a quem tem score ≥ {sc(T_OP)} "
         f"(topo {pct(FRAC[T_OP])} do mensal), onde a precisão observada é {pct(validacao['precisao'])} contra "
         f"{pct(PREC_BE)} de break-even. Queremos verificar no E1 se o cupom reduz a saída nesse grupo pelo menos "
         f"{sc(100 * R_CUP / V_ACIMA, 1)} p.p. além do desafio.")
print(frase)
pd.DataFrame({k: conf[k] for k in ["vp", "fp", "fn", "vn"]}).T

# %% [markdown]
# ## 8. Matriz de payoff: decidir o corte sob incerteza
# **Ações:** cortes do cupom. **Estados do mundo:** as três incertezas que movem t\* — resgate r, persistência φ e o
# efeito extra do cupom Δu — em três níveis cada (27 estados), cada valor com a sua origem. **Payoff:** lucro do cupom
# sobre o desafio na carteira operada, R$ por onda. Quatro critérios clássicos (Aula 7):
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
           f"{brl(crit['valores']['minimax_regret'][str(T_OP)])} por onda, pequeno contra os "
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
    color=alt.Color("payoff_mil:Q", title="R$ mil/onda", scale=alt.Scale(scheme="redblue", domainMid=0)))
fig_pay = heat.properties(width=700, height=170, title=alt.Title(
    "Matriz de payoff: o corte importa menos que o estado do mundo",
    subtitle=["Lucro do cupom sobre o desafio (R$ mil por onda) · vermelho = prejuízo"]))
viz.save_svg(fig_pay, "17_payoff")
fig_pay

# %% [markdown]
# ## 9. A regra por cliente (carteira v2 de 30/09)
# `politica_v2.decidir_v2` aplica as três camadas e os testes, com sorteio por hash (o holdout é o mesmo da v1).
# Quem fica de fora, e por quê, vai explícito para o Slide 4.

# %%
cart = pv.decidir_v2(base, c, T_OP, n_topo_cs=N_CS, n_topo_wa=N_WA)
seg = pd.read_parquet(CACHE / "segmentos_0930.parquet")[["user_id", "segmento", "segmento_nome"]]
cart = cart.merge(seg, on="user_id", how="left")
assert cart["user_id"].is_unique and len(cart) == N_ATIVOS
assert cart.loc[cart.acao.eq("contatar"), "publico"].isin(["P1", "P2"]).all()
assert not (cart["parado"] & cart["acao"].eq("contatar")).any()
assert int(cart["acao"].eq("contatar").sum()) == cobertura["clientes_mes"]
assert int((cart["e1"] != "").sum()) == int(acima_op.sum())
ARQ_CART = CACHE / "carteira_v2_30_09.parquet"
cart.to_parquet(ARQ_CART, index=False)
res_cart = pv.resumo_v2(cart, c)
fora = {"holdout": int(cart["holdout"].sum()), "nao_perturbe_P2_parado": int(cart["acao"].eq("deixar quieto").sum()),
        "P1_parado": int((cart["publico"].eq("P1") & cart["parado"] & ~cart["holdout"]).sum()),
        "R_deixar_ir": int(cart["acao"].eq("deixar ir").sum()),
        "abaixo_p_star_cobertura": int((ativo & ~cob & ~d["holdout"]).sum()),
        "regra": "fora do contato: holdout (mede), P2 parado (contato faz sair), P1 parado e R (o contato não move), "
                 "e quem fica abaixo do break-even de cobertura"}
rel = CAMP["religamento_desligados_desafio"]
V_R = float(d.loc[d["publico"].eq("R"), "valor_retencao_brl"].mean())
fora["R_evidencia"] = {"efeito_religamento_email_agosto": rel["efeito"], "ic": [rel["ic_lo"], rel["ic_hi"]],
                       "fonte": "campanha.religamento_desligados_desafio",
                       "break_even_email": FP_COB / V_R, "valor_reter_R_brl": V_R,
                       "leitura": "o efeito pontual do e-mail no religamento fica abaixo do break-even e o IC cruza zero; "
                                  "o score não cobre o R. Sobra do teto de WhatsApp fica sem uso por decisão"}
fora["whatsapp_sem_uso"] = int(c["teto_whatsapp_mes"]) - int(res_cart["whatsapp"])
print({k: v for k, v in res_cart.items() if k in ["contatados", "cupons", "whatsapp", "cs", "custo_reservado_brl",
                                                     "lucro_esperado_brl"]}, fora)

# %% [markdown]
# ## 10. Experimentos com poder: quantas ondas até decidir
# **Gate de valor esperado** (o da v1, `experimentos.gates.regra`), agora com **horizonte fixo pré-registrado**: na
# onda K, **adota** se a redução estimada passa do break-even e o IC80% unilateral exclui dano; senão **abandona**. Antes
# de K, **para cedo por futilidade** se o limite superior do IC80% unilateral fica abaixo do break-even. K é o menor
# número de ondas em que o gate adota com ≥ 80% de chance quando o efeito é o de interesse (o esperado, ou um que
# pague o canal com 50% de folga); quando o efeito é nulo, a chance de adotar por engano fica ≤ 20% por construção.
#
# - **E1 · cupom × desafio, 50/50, só acima de t\*.** O efeito esperado vem de "p em nível" (Δu × p̄ do grupo); a
#   checagem empírica é o tercil de maior risco de agosto.
# - **E2 · WhatsApp + e-mail × só e-mail**, nos 1.500 que seguem o topo; **E3 · ligação do CS + e-mail × só e-mail**,
#   no topo 300. Efeitos de referência [H], porque nada mediu esses canais.
# - **Holdout permanente de 10%:** mede o lucro incremental da política inteira.

# %%
MAX_ONDAS = 12


def desenho(n_t, n_c, p0, delta_ref, be):
    """Gate de horizonte fixo pré-registrado: na onda K adota se a redução estimada ≥ break-even e o IC80% unilateral
    exclui dano; senão abandona. Antes de K, para por futilidade se o limite superior do IC80% < break-even.
    Efeito de interesse = max(efeito de referência, 1,5 × break-even): o esperado, ou um efeito que pague com folga.
    K = menor número de ondas com P(adotar | efeito de interesse) ≥ 80%. P(adotar | efeito nulo) ≤ 20% por construção."""
    d_int = max(delta_ref, 1.5 * be)
    tab = []
    for k in range(1, MAX_ONDAS + 1):
        nt, nc = k * n_t, k * n_c
        gi, g0, gr = (pv.prob_gate(p0, x, be, nt, nc) for x in (d_int, 0.0, delta_ref))
        tab.append({"ondas": k, "mde_pp": 100 * pv.mde(p0, nt, nc), "poder_superioridade": pv.poder(p0, -d_int, nt, nc),
                    "p_adotar_se_interesse": gi["p_adotar"], "p_adotar_se_referencia": gr["p_adotar"],
                    "p_adotar_se_nulo": g0["p_adotar"], "p_futilidade_se_nulo": g0["p_abandonar"],
                    "p_futilidade_se_referencia": gr["p_abandonar"]})
    tab = pd.DataFrame(tab)
    k_c = pv.ondas_para(lambda k: tab.loc[k - 1, "p_adotar_se_interesse"] >= 0.8, MAX_ONDAS)
    k_f = pv.ondas_para(lambda k: tab.loc[k - 1, "p_futilidade_se_nulo"] >= 0.8, MAX_ONDAS)
    return {"n_t_por_onda": float(n_t), "n_c_por_onda": float(n_c), "p0": p0, "delta_esperado": delta_ref,
            "delta_interesse": d_int, "break_even_reducao": be, "mde_pp_1_onda": float(tab.loc[0, "mde_pp"]),
            "poder_1_onda": float(tab.loc[0, "poder_superioridade"]),
            "ondas_para_concluir": k_c, "ondas_para_futilidade_se_nulo": k_f,
            "p_adotar_na_conclusao": float(tab.loc[(k_c or MAX_ONDAS) - 1, "p_adotar_se_interesse"]),
            "p_falsa_adocao_max": float(tab["p_adotar_se_nulo"].max()),
            "por_onda": tab.to_dict(orient="records")}


def e1_no_corte(t):
    g = P1[P1["p"] >= t]
    n_b = float((cart.loc[cart.p_churn.ge(t) & cart.e1.ne(""), "e1"] == "E1-B").sum()) if t == T_OP else len(g) * 0.5
    n_a = float(len(g) - n_b)
    pbar, Vbar = float(g["p"].mean()), float(g["valor_retencao_brl"].mean())
    out = desenho(n_b, n_a, pbar * (1 - U_D), DU * pbar, R_CUP / Vbar)
    out.update({"corte": t, "n_por_onda": int(len(g)), "p_medio": pbar, "valor_reter_medio_brl": Vbar})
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
           "populacao": f"P1 ativo na cobertura, fora do holdout, score ≥ {sc(T_OP)} (topo {pct(FRAC[T_OP])} do P1)",
           "bracos": {"A": "desafio (e-mail + push)", "B": "cupom de 30% por 3 meses (e-mail + push)"},
           "alocacao": "50/50 por hash do user_id (sal 'cupom'; o braço B da v1 continua no B)",
           "desfecho": "saiu em 60 dias após o envio (rótulo P1); resgate r̂ medido na 1ª cobrança",
           "delta_fonte": "Δu × p̄ do grupo (p em nível [H]); break-even = r × R$ 35,91 ÷ V̄ (recalculado com r̂)",
           "checagem_tercil_agosto": checagem_t3,
           "cortes_alternativos": [{k: v for k, v in e.items() if k != "por_onda"} for e in e1_alt.values()],
           "reavaliacao": "leitura interina com 2 ondas fechadas; r̂ da onda 1 refaz o break-even; decisão final na onda "
                          "indicada em ondas_para_concluir (ou antes, se um gate passar)"})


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
           "populacao": canais["cs"]["populacao"], "alocacao": "50/50 por hash (sal 'cs'); controle = só e-mail",
           "bracos": {"A": "só e-mail + push", "B": "ligação do CS + e-mail + push"},
           "se_repetir_o_desafio": {k: e3_alt[k] for k in ["delta_esperado", "ondas_para_futilidade_se_nulo"]} | {"p_futilidade_1_onda": e3_alt["por_onda"][0]["p_futilidade_se_referencia"], "p_futilidade_2_ondas": e3_alt["por_onda"][1]["p_futilidade_se_referencia"]},
           "reavaliacao": "futilidade na leitura da onda 1 (semana 10): sem efeito, o CS sai; o custo é aprendizado"})
ubar_wa = float(np.where(grp_wa["publico"].eq("P1"), U_D, U_A).mean())
e2 = topn(grp_wa, "e2", "E2-WhatsApp", c["custo_whatsapp"], 0.5 * ubar_wa,
          "[H] o WhatsApp acrescenta metade do efeito relativo do desafio sobre quem já recebeu o e-mail")
e2.update({"hipotese": "[H] um WhatsApp reduz a saída dos 1.500 que seguem o topo além do e-mail",
           "populacao": canais["whatsapp"]["populacao"], "alocacao": "50/50 por hash (sal 'whatsapp'); controle = só e-mail",
           "bracos": {"A": "só e-mail + push", "B": "WhatsApp + e-mail + push"},
           "reavaliacao": "leitura na onda 1; o break-even é baixo, então a pergunta é se há efeito e se há fadiga"})
# holdout: política inteira contra ninguém
ct = cart["acao"].eq("contatar")
h_el = cart["holdout"] & cart["ganho_desafio_brl"].fillna(-1).gt(0)
u_ct = np.where(cart.loc[ct, "publico"].eq("P1"), U_D, U_A)
p_ct = cart.loc[ct, "p_churn"].to_numpy(float)
p0_h = float(cart.loc[h_el, "p_churn"].mean())
delta_h = float((u_ct * p_ct).sum() / ct.sum())
be_h = float((res_cart["custo_esperado_brl"] / ct.sum() + c["custo_fadiga_contato"]) / cart.loc[ct, "valor_retencao_brl"].mean())
hold = desenho(float(ct.sum()), float(h_el.sum()), p0_h, delta_h, be_h)
hold.update({"hipotese": "a política v2 reduz a saída (e gera lucro) contra não contatar ninguém",
             "populacao": "contatados × holdout elegível (P1 e P2 ativos na cobertura)",
             "reavaliacao": "a cada onda (60 dias); lucro acumulado em 6 e 12 meses, IC agrupado por pessoa"})
gates = [
    {"teste": "E1 · cupom × desafio acima de t*", "decisao": "cupom vira padrão acima de t*",
     "adotar_se": "redução extra ≥ r̂ × R$ 35,91 ÷ V e IC80% unilateral > 0",
     "abandonar_se": "limite superior do IC80% < break-even (com r̂)", "reavaliacao": e1["reavaliacao"],
     "ondas_para_concluir": e1["ondas_para_concluir"]},
    {"teste": "E2 · WhatsApp (1.500 seguintes)", "decisao": "WhatsApp para os 1.500 seguintes todo mês",
     "adotar_se": "redução ≥ (R$ 0,40 + fadiga) ÷ V e IC80% unilateral > 0, sem alta de descadastro",
     "abandonar_se": "limite superior do IC80% < break-even ou descadastro acima do gatilho",
     "reavaliacao": e2["reavaliacao"], "ondas_para_concluir": e2["ondas_para_concluir"]},
    {"teste": "E3 · ligação do CS (topo 300)", "decisao": "CS liga para o topo 300 todo mês",
     "adotar_se": "redução ≥ (R$ 18 + fadiga) ÷ V e IC80% unilateral > 0",
     "abandonar_se": "limite superior do IC80% < break-even", "reavaliacao": e3["reavaliacao"],
     "ondas_para_concluir": e3["ondas_para_concluir"]},
    {"teste": "Holdout 10% · política inteira", "decisao": "a política segue (e escala o orçamento) ou é revista",
     "adotar_se": "uplift tratado − holdout > 0 com IC95% e lucro do IC em 6 meses acima de zero",
     "abandonar_se": "uplift ≤ 0 por 2 ondas seguidas", "reavaliacao": hold["reavaliacao"],
     "ondas_para_concluir": hold["ondas_para_concluir"]}]
EV1 = {g_["teste"][:2]: g_ for g_ in R["experimentos"]["gates"]["tabela"]}


def _v2txt(e):
    return e["ondas_para_concluir"], e["p_adotar_na_conclusao"]


antes = []
for nome, e, desc in [("E1", e1, "cupom × desafio 50/50 só acima de t*"), ("E2", e2, "WhatsApp nos 1.500 seguintes ao topo"),
                      ("E3", e3, "ligação do CS no topo 300")]:
    k, pa = _v2txt(e)
    antes.append({"teste": nome, "v1_desenho": EV1[nome]["teste"], "v1_efeito_ref_pp": EV1[nome]["efeito_ref_pp"],
                  "v1_break_even_pp": EV1[nome]["break_even_pp"], "v1_poder_gate_no_ref": EV1[nome]["poder_gate_valor_no_ref"],
                  "v2_desenho": desc, "v2_efeito_esperado_pp": 100 * e["delta_esperado"],
                  "v2_break_even_pp": 100 * e["break_even_reducao"], "v2_ondas_para_concluir": k,
                  "v2_p_adotar_na_conclusao": pa})
cron = [{"semana": 0, "marco": "sorteio por hash e onda 1: cobertura, E1, E2 e E3"},
        {"semana": 1, "marco": "ligações do CS até o dia 7; guardrails de descadastro e reclamação (diário)"},
        {"semana": 4, "marco": "onda 2; r̂ (resgate) da onda 1 na 1ª cobrança com desconto"},
        {"semana": 8, "marco": "onda 3"},
        {"semana": 10, "marco": "leitura da onda 1 (60 dias + 1 semana): holdout, futilidade do E3 e do E2, break-even do E1 com r̂"},
        {"semana": 14, "marco": "leitura interina do E1 com 2 ondas; ponto de reavaliação do Conselho"}]
pd.DataFrame([{k: v for k, v in g.items()} for g in gates])

# %%
po = pd.DataFrame(e1["por_onda"]).melt(id_vars="ondas", value_vars=["p_adotar_se_interesse", "p_futilidade_se_nulo",
                                                                     "p_adotar_se_nulo"], var_name="porta", value_name="prob")
NOMES_P = {"p_adotar_se_interesse": "Adotar, se o efeito for o esperado", "p_futilidade_se_nulo": "Parar cedo, se o efeito for nulo",
           "p_adotar_se_nulo": "Adotar por engano, se o efeito for nulo"}
po["porta"] = po["porta"].map(NOMES_P)
esc_p = alt.Scale(domain=list(NOMES_P.values()), range=[DATA["retencao"], DATA["valor"], DATA["risco"]])
lin = alt.Chart(po).mark_line(point=True, strokeWidth=2.5).encode(
    x=alt.X("ondas:Q", title="Ondas mensais do E1", scale=alt.Scale(domain=[1, MAX_ONDAS])),
    y=alt.Y("prob:Q", title="Probabilidade de o gate decidir", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
    color=alt.Color("porta:N", scale=esc_p, legend=alt.Legend(orient="top", title=None, labelLimit=320, columns=2)))
ref80 = alt.Chart(pd.DataFrame({"y": [0.8]})).mark_rule(color=MUTED, strokeDash=[4, 3]).encode(y="y:Q")
fig_ondas = alt.layer(ref80, lin).properties(width=560, height=240, title=alt.Title(
    f"E1: quantas ondas até o teste do cupom decidir (corte {sc(T_OP)})",
    subtitle=["Gate de valor esperado com horizonte fixo · linha tracejada: 80%"]))
viz.save_svg(fig_ondas, "17_ondas_e1")
fig_ondas

# %% [markdown]
# ## 11. ROI canônico (`roi.py`): a conta de uma onda
# Só entra a receita de quem fica **por causa** do contato (uplift da campanha de 10/08, nunca 100%). Os custos são
# todos os do enunciado, mais a IA: tokens das mensagens (com o verificador), inferência do score (LightGBM, R$ 0) e
# infraestrutura do app [H], dentro da linha de GenAI do orçamento. A fadiga [H] é custo econômico, não caixa.
# Cenários mudam **só a reversão** (uplifts no IC95% da campanha); a decisão fica fixa.

# %%
INFRA_USD_H, HORAS_MES = 0.03, 730.0  # [H] tabela de preços de hardware dos Spaces do Hugging Face (CPU upgrade)
n_msgs = 2 * res_cart["contatados"] + res_cart["whatsapp"] + res_cart["cs"]
ia = roi.custo_ia_mes(n_msgs, c, R["genai"]["custo"]["por_mensagem_usd"], INFRA_USD_H, HORAS_MES,
                      R["politica"]["torneio_lucro"]["placar"]["lgbm"]["custo_inferencia_mes_brl"])
g = roi.agregar_v2(cart, base)
onda = roi.pnl_v2(g, c, ia["total_brl"])
assert abs(onda["lucro_onda_brl"] - res_cart["lucro_esperado_brl"]) < 1.0, "roi.py ≠ carteira"
fluxo = {n: roi.fluxo_caixa_v2(g, roi.cenario_reversao(PREM, n), ia["total_brl"]) for n in pl.CENARIOS}
assert abs(fluxo["base"]["caixa"].sum() - onda["lucro_onda_brl"]) < 0.01
cen = {}
for n in pl.CENARIOS:
    cn = roi.cenario_reversao(PREM, n)
    o = roi.pnl_v2(g, cn, ia["total_brl"])
    cen[n] = {"uplifts": {k: cn[k] for k in ["uplift_mensal_desafio", "uplift_mensal_cupom", "uplift_anual_ativo_desafio"]},
              "lucro_onda_brl": o["lucro_onda_brl"], "lucro_alvo_brl": o["lucro_alvo_brl"],
              "beneficio_incremental_brl": o["beneficio_incremental_brl"], "custo_total_brl": o["custo_total_brl"],
              "roi_lucro_sobre_custo_total": o["roi_lucro_sobre_custo_total"],
              "payback_meses": roi.payback_v2(g, cn, ia["total_brl"]), "saidas_evitadas_60d": o["saidas_evitadas_60d"],
              "retidos_persistentes": o["retidos_persistentes"], "custo_por_retido_caixa_brl": o["custo_por_retido_caixa_brl"],
              "caixa_12m_brl": float(fluxo[n]["caixa"].iloc[:12].sum())}
x = roi.linhas_v2(g, c)
x["linha"] = x["bloco"].map(roi.BLOCOS_V2) + np.where(x["canal_extra"].eq("whatsapp"), " + WhatsApp (E2)",
                                                      np.where(x["canal_extra"].eq("ligacao_cs"), " + ligação do CS (E3)", ""))
lin_pl = (x[x["bloco"].isin(roi.CONTATADOS_V2)].groupby("linha", sort=False)
          .agg(n=("n", "sum"), beneficio=("beneficio", "sum"), email_push=("custo_email", "sum"),
               whatsapp=("custo_whatsapp", "sum"), ligacao_cs=("custo_cs", "sum"), cupom=("custo_cupom", "sum"),
               fadiga=("custo_fadiga", "sum"), lucro=("lucro", "sum")).reset_index())
ia_l = pd.DataFrame([{"linha": f"IA · {k}", "n": 0, "beneficio": 0.0, "email_push": 0.0, "whatsapp": 0.0, "ligacao_cs": 0.0,
                      "cupom": 0.0, "fadiga": 0.0, "ia": v, "lucro": -v}
                     for k, v in [("tokens", ia["tokens_brl"]), ("infraestrutura", ia["infraestrutura_brl"]),
                                  ("inferência do score", ia["inferencia_score_brl"]), ("reserva da linha", ia["reserva_brl"])]])
lin_pl = pd.concat([lin_pl.assign(ia=0.0), ia_l], ignore_index=True)
assert abs(lin_pl["lucro"].sum() - onda["lucro_onda_brl"]) < 0.01
print(f"Onda v2: benefício {brl(onda['beneficio_incremental_brl'])} − caixa {brl(onda['custo_caixa_total_brl'])} − fadiga "
      f"{brl(onda['custo_fadiga_brl'])} = lucro {brl(onda['lucro_onda_brl'])}; ROI {sc(onda['roi_lucro_sobre_custo_total'], 1)}×; "
      f"payback {cen['base']['payback_meses']} meses; custo por retido {brl(onda['custo_por_retido_caixa_brl'])} (CAC R$ "
      f"{num(c['cac'])}). IA: tokens {brl(ia['tokens_brl'])} + infra {brl(ia['infraestrutura_brl'])} na linha de {brl(ia['total_brl'])}.")
print({n: (round(v["lucro_onda_brl"]), v["payback_meses"]) for n, v in cen.items()})
lin_pl.round(0)

# %% [markdown]
# ### Incerteza, sensibilidade e a versão "case v2"
# - **Bootstrap:** P(lucro da onda > 0) sorteando só os uplifts da campanha, e "integrado", sorteando também as
#   premissas [H] (φ, resgate, k, fadiga) entre os seus três níveis.
# - **Tornado:** cada premissa no seu limite, o resto no base.
# - **Case v2** (régua da Aula 7): LTV R$ 287 e CAC R$ 142 entram só onde a fórmula usa (valor de reter do mensal, t\*,
#   perda por falso negativo e o KPI de custo por retido). 27.901 assinantes e churn de 10,2% não batem com os dados
#   entregues: aparecem só na fórmula ilustrativa da perda por falso negativo.

# %%
xb = roi.linhas_v2(g, c)
ctb = xb["bloco"].isin(roi.CONTATADOS_V2)
Bk = {k: float((xb["soma_p"] * xb["valor_retencao"])[ctb & xb["bloco"].eq(k)].sum()) for k in ["D1", "C1", "D2"]}
custo_fixo = onda["custo_total_brl"]
U10 = pv.sortear_uplifts(CAMP, 10000, np.random.default_rng(SEMENTE + 1))
luc_u = U10["u_d"] * Bk["D1"] + U10["u_c"] * Bk["C1"] + U10["u_a"] * Bk["D2"] - custo_fixo
assert abs(U_D * Bk["D1"] + U_C * Bk["C1"] + U_A * Bk["D2"] - custo_fixo - onda["lucro_onda_brl"]) < 0.01
rng = np.random.default_rng(SEMENTE + 2)
B_INT = 2000
U2 = pv.sortear_uplifts(CAMP, B_INT, rng)
niv = lambda k: [PREM[k]["faixa"][n] for n in pl.CENARIOS]  # noqa: E731
r_niv = [0.5 * c["resgate_r"], c["resgate_r"], 2 * c["resgate_r"]]
luc_int = []
for b in range(B_INT):
    cb = pl.cenario(PREM, "base", persistencia_phi=float(rng.choice(niv("persistencia_phi"))),
                    churn_pos_retencao_k=float(rng.choice(niv("churn_pos_retencao_k"))),
                    custo_fadiga_contato=float(rng.choice(niv("custo_fadiga_contato"))), resgate_r=float(rng.choice(r_niv)))
    cb["uplift_mensal_desafio"] = -U2["u_d"][b] * cb["uplift_mensal_desafio__controle"]
    cb["uplift_mensal_cupom"] = -U2["u_c"][b] * cb["uplift_mensal_cupom__controle"]
    cb["uplift_anual_ativo_desafio"] = -U2["u_a"][b] * cb["uplift_anual_ativo_desafio__controle"]
    luc_int.append(roi.pnl_v2(g, cb, ia["total_brl"])["lucro_onda_brl"])
luc_int = np.array(luc_int)
boot = {"so_uplift": {"B": len(luc_u), "p_lucro_positivo": float((luc_u > 0).mean()), "media_brl": float(luc_u.mean()),
                      "ic90_brl": ic90(luc_u)},
        "integrado": {"B": B_INT, "p_lucro_positivo": float((luc_int > 0).mean()), "media_brl": float(luc_int.mean()),
                      "ic90_brl": ic90(luc_int),
                      "premissas_sorteadas": "φ, k e fadiga nos 3 níveis de premissas.json; resgate em ½, 1 e 2 × clique"}}


def com(**kw):
    cc2 = pl.cenario(PREM, "base")
    cc2.update(kw)
    return roi.pnl_v2(g, cc2, ia["total_brl"])["lucro_onda_brl"]


fx = lambda k, n: PREM[k]["faixa"][n]  # noqa: E731
du_lo = fx("uplift_cupom_menos_desafio_mensal", "pessimista")
du_hi = fx("uplift_cupom_menos_desafio_mensal", "otimista")
ud0 = c["uplift_mensal_desafio"]
tornado = [
    {"premissa": "Persistência φ [H]", "baixo": 0.25, "alto": 1.0,
     "lucro_baixo_brl": com(persistencia_phi=0.25), "lucro_alto_brl": com(persistencia_phi=1.0)},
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
    {"premissa": "Churn do retido k", "baixo": fx("churn_pos_retencao_k", "pessimista"), "alto": fx("churn_pos_retencao_k", "otimista"),
     "lucro_baixo_brl": com(churn_pos_retencao_k=fx("churn_pos_retencao_k", "pessimista")),
     "lucro_alto_brl": com(churn_pos_retencao_k=fx("churn_pos_retencao_k", "otimista"))},
    {"premissa": "Δu extra do cupom (IC95%)", "baixo": du_lo, "alto": du_hi,
     "lucro_baixo_brl": com(uplift_mensal_cupom=ud0 + du_lo), "lucro_alto_brl": com(uplift_mensal_cupom=ud0 + du_hi)},
    {"premissa": "Resgate do cupom r", "baixo": 2 * c["resgate_r"], "alto": 0.5 * c["resgate_r"],
     "lucro_baixo_brl": com(resgate_r=2 * c["resgate_r"]), "lucro_alto_brl": com(resgate_r=0.5 * c["resgate_r"])},
    {"premissa": "Custo de IA (linha × 2 / só o calculado)", "baixo": 2 * ia["total_brl"], "alto": ia["calculado_brl"],
     "lucro_baixo_brl": onda["lucro_onda_brl"] - ia["total_brl"], "lucro_alto_brl": onda["lucro_onda_brl"] + ia["reserva_brl"]}]
for t_ in tornado:
    t_["amplitude_brl"] = abs(t_["lucro_alto_brl"] - t_["lucro_baixo_brl"])
tornado = sorted(tornado, key=lambda r: -r["amplitude_brl"])
# case v2
LTV_V2, CAC_V2, N_V2, CHURN_V2 = 287.0, 142.0, 27901, 0.102
esc_v2 = LTV_V2 / LTV_P1_MIX
V_v2 = c["persistencia_phi"] * LTV_V2
t_v2 = float(pv.p_star_cupom(V_v2, c))
benef_mensal = float(xb.loc[ctb & xb["plano"].eq("mensal"), "beneficio"].sum())
rec_cob = cobertura["recall"]
rec_t = float(val.set_index("t").loc[T_OP, "recall"])
sens_v2 = {
    "fonte": "Aula 7, slides 4 e 17 (régua do 'case v2'); não bate com os dados entregues (D-S10-1)",
    "ltv_v2_brl": LTV_V2, "cac_v2_brl": CAC_V2, "ltv_nosso_mensal_brl": LTV_P1_MIX, "escala_ltv": esc_v2,
    "t_star_v2": t_v2, "t_star_base": T_STAR, "t_star_v2_dentro_da_faixa": bool(FAIXA[0] <= t_v2 <= FAIXA[1]),
    "p_star_cob_P1_v2": float(pv.p_star_cobertura(V_v2, U_D, c)),
    "lucro_onda_v2_brl": onda["lucro_onda_brl"] + (esc_v2 - 1) * benef_mensal,
    "custo_por_retido_caixa_brl": onda["custo_por_retido_caixa_brl"], "kpi_cac_base": c["cac"], "kpi_cac_v2": CAC_V2,
    "perda_fn_aula7_v2": {"formula": "27.901 × 10,2% × (1 − recall) × R$ 287 (ilustrativo; N e churn do case v2 não se reproduzem)",
                          "cobertura_brl": max(0.0, N_V2 * CHURN_V2 * (1 - rec_cob) * LTV_V2),
                          "corte_no_t_star_brl": N_V2 * CHURN_V2 * (1 - rec_t) * LTV_V2},
    "nao_reproduzivel": ["27.901 assinantes", "churn de 10,2%/mês", "MRR perdido de R$ 113,5 mil", "orçamento de R$ 600 mil"],
    "decisao_muda": bool(not (FAIXA[0] <= t_v2 <= FAIXA[1]))}
print(f"P(lucro > 0): só uplift {pct(boot['so_uplift']['p_lucro_positivo'])}, integrado {pct(boot['integrado']['p_lucro_positivo'])} "
      f"(IC90 {brl(boot['integrado']['ic90_brl'][0])}; {brl(boot['integrado']['ic90_brl'][1])}).")
print(f"Case v2: t* {sc(t_v2, 3)} (base {sc(T_STAR, 3)}; faixa {sc(FAIXA[0])}–{sc(FAIXA[1])}); decisão muda? {sens_v2['decisao_muda']}")
pd.DataFrame(tornado)[["premissa", "lucro_baixo_brl", "lucro_alto_brl", "amplitude_brl"]].round(0)

# %%
dt = pd.DataFrame(tornado)
dt["ordem"] = range(len(dt))
dt_l = pd.concat([dt.assign(lado="limite desfavorável", v=dt.lucro_baixo_brl / 1000),
                  dt.assign(lado="limite favorável", v=dt.lucro_alto_brl / 1000)])
b0 = onda["lucro_onda_brl"] / 1000
tor = alt.Chart(dt_l).mark_bar(size=16).encode(
    y=alt.Y("premissa:N", sort=list(dt.premissa), title=None, axis=alt.Axis(labelLimit=320)),
    x=alt.X("v:Q", title="Lucro da onda (R$ mil)"), x2=alt.X2("base:Q"),
    color=alt.Color("lado:N", scale=alt.Scale(domain=["limite desfavorável", "limite favorável"],
                                              range=[DATA["risco"], DATA["retencao"]]), legend=alt.Legend(orient="top", title=None))
).transform_calculate(base=str(b0))
rb = alt.Chart(pd.DataFrame({"x": [b0]})).mark_rule(color=INK).encode(x="x:Q")
fig_tor = alt.layer(tor, rb).properties(width=520, height=230, title=alt.Title(
    "O lucro depende mais da persistência e do uplift do desafio que do cupom",
    subtitle=[f"Lucro da onda no base: R$ {sc(b0, 1)} mil · cada barra move uma premissa"]))
viz.save_svg(fig_tor, "17_tornado")
fig_tor

# %% [markdown]
# ### Dimensionar contra o problema e KPIs com meta e gatilho
# Quanto do churn a política devolve: as saídas evitadas de uma onda contra as saídas esperadas dos contatados e
# contra o churn mensal da base. KPIs com valor esperado, meta e gatilho (o que dispara a revisão).

# %%
serie = pd.DataFrame(R["churn"]["serie_mensal"])
s26 = serie[serie["mes"].between("2026-01", "2026-09")]
saidas_mes = float(s26["perdas"].mean())
comp = R["churn"]["composicao_por_plano_n"]
n_m, n_a = sum(comp["2026_mensal"].values()), sum(comp["2026_anual"].values())
rec_m = float(pl.receita_liquida_mensal(["mensal"], [None], c)[0])
rec_a = float(pl.receita_liquida_mensal(["anual"], [None], c)[0])
rec_saida = (n_m * rec_m + n_a * rec_a) / (n_m + n_a)
mrr_perdido = saidas_mes * rec_saida
dim = {"saidas_mes_2026": saidas_mes, "fonte_saidas": "churn.serie_mensal (média jan–set/2026)",
       "receita_liquida_media_por_saida_brl": rec_saida, "mix_saidas_mensal": n_m / (n_m + n_a),
       "mrr_perdido_mes_brl": mrr_perdido,
       "mrr_perdido_mes_preco_cheio_brl": saidas_mes * (n_m * c["preco_mensal"] + n_a * c["preco_anual"] / 12) / (n_m + n_a),
       "saidas_esperadas_contatados_60d": onda["saidas_sem_contato_60d"],
       "saidas_evitadas_onda_60d": onda["saidas_evitadas_60d"], "retidos_persistentes_onda": onda["retidos_persistentes"],
       "pct_saidas_dos_contatados_evitadas": onda["saidas_evitadas_60d"] / onda["saidas_sem_contato_60d"],
       "pct_um_mes_de_churn_devolvido_persistente": onda["retidos_persistentes"] / saidas_mes,
       "mrr_devolvido_persistente_brl": onda["retidos_persistentes"] * rec_saida,
       "leitura": "uma onda evita parte das saídas da janela de 60 dias dos contatados; ondas seguidas não somam [H]"}
orc = {"orcamento_brl": c["orcamento_crm_mes"], "reservado_brl": res_cart["custo_reservado_brl"],
       "esperado_brl": res_cart["custo_esperado_brl"], "folga_brl": c["orcamento_crm_mes"] - res_cart["custo_reservado_brl"],
       "fracao_reservada": res_cart["fracao_orcamento_reservada"],
       "fracao_esperada": res_cart["custo_esperado_brl"] / c["orcamento_crm_mes"],
       "leitura": "o orçamento é teto, não meta: gastar mais (cupom a todos) destrói valor"}
kpis = [
    {"kpi": "Uplift da política", "definicao": "saída em 60 dias do holdout elegível − dos contatados (P1 + P2)",
     "valor_esperado": delta_h, "meta": delta_h, "gatilho": hold["mde_pp_1_onda"] / 100, "unidade": "fração (p.p./100)",
     "frequencia": "a cada onda (leitura aos 60 dias)", "fonte": "experimentos_v2.holdout",
     "gatilho_regra": "abaixo do MDE de uma onda por 2 leituras seguidas → rever oferta e canal"},
    {"kpi": "Retenção em 60 dias dos contatados", "definicao": "1 − saída dos contatados em 60 dias",
     "valor_esperado": 1 - (onda["saidas_sem_contato_60d"] - onda["saidas_evitadas_60d"]) / onda["n_contatados"],
     "meta": 1 - (onda["saidas_sem_contato_60d"] - onda["saidas_evitadas_60d"]) / onda["n_contatados"],
     "gatilho": 1 - onda["saidas_sem_contato_60d"] / onda["n_contatados"], "unidade": "fração",
     "frequencia": "a cada onda", "fonte": "roi_v2.onda", "gatilho_regra": "igual ou pior que sem contato (holdout)"},
    {"kpi": "Payback", "definicao": "primeiro mês com caixa acumulado da onda ≥ 0", "valor_esperado": cen["base"]["payback_meses"],
     "meta": cen["base"]["payback_meses"], "gatilho": cen["pessimista"]["payback_meses"], "unidade": "meses",
     "frequencia": "mensal (caixa realizado)", "fonte": "roi_v2.cenarios", "gatilho_regra": "acima do payback do cenário pessimista"},
    {"kpi": "Custo por retido incremental", "definicao": "custo de caixa da onda ÷ retidos persistentes (saídas evitadas × φ)",
     "valor_esperado": onda["custo_por_retido_caixa_brl"], "meta": onda["custo_por_retido_caixa_brl"], "gatilho": c["cac"],
     "unidade": "R$", "frequencia": "a cada leitura do holdout", "fonte": "roi_v2.onda; enunciado (CAC R$ 118)",
     "gatilho_regra": "≥ CAC: reter custaria mais que adquirir"},
    {"kpi": "Precisão do topo do mensal (acima de t*)", "definicao": "saída em 60 dias do braço A do E1 ÷ (1 − u do desafio)",
     "valor_esperado": float(P1.loc[acima_op, "p"].mean()), "meta": PREC_BE, "gatilho": PREC_BE, "unidade": "fração",
     "frequencia": "a cada onda", "fonte": "threshold.cupom", "gatilho_regra": "abaixo do break-even por 2 ondas → subir o percentil ou recalibrar"},
    {"kpi": "Resgate do cupom r̂", "definicao": "cupons usados na 1ª cobrança ÷ cupons enviados (E1-B)",
     "valor_esperado": c["resgate_r"], "meta": c["resgate_r"], "gatilho": 2 * c["resgate_r"], "unidade": "fração",
     "frequencia": "onda 1 e depois mensal", "fonte": "premissas.resgate_r", "gatilho_regra": "acima de 2 × clique → recalcular t*"},
    {"kpi": "Uso do orçamento", "definicao": "reserva da onda ÷ R$ 40 mil", "valor_esperado": orc["fracao_reservada"],
     "meta": orc["fracao_reservada"], "gatilho": 1.0, "unidade": "fração", "frequencia": "mensal",
     "fonte": "roi_v2.orcamento", "gatilho_regra": "reserva acima do teto: o braço cupom encolhe antes do sorteio"}]
print(f"Problema: {num(saidas_mes)} saídas/mês e {brl(mrr_perdido)} de MRR líquido perdido/mês. Uma onda evita "
      f"{num(onda['saidas_evitadas_60d'])} saídas em 60 dias ({pct(dim['pct_saidas_dos_contatados_evitadas'])} das esperadas "
      f"nos contatados) e retém {num(onda['retidos_persistentes'])} de forma persistente ({pct(dim['pct_um_mes_de_churn_devolvido_persistente'])} "
      f"de um mês de churn). Orçamento: {pct(orc['fracao_reservada'], 0)} reservado.")
pd.DataFrame(kpis)[["kpi", "valor_esperado", "meta", "gatilho", "unidade"]]

# %%
fc = pd.concat([f.assign(cenario=n) for n, f in fluxo.items()])
fc["acum_mil"] = fc["acumulado"] / 1000
esc_f = alt.Scale(domain=["pessimista", "base", "otimista"], range=[DATA["risco"], DATA["valor"], DATA["retencao"]])
fig_fc = alt.layer(
    alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=MUTED).encode(y="y:Q"),
    alt.Chart(fc).mark_line(strokeWidth=2.5).encode(
        x=alt.X("mes:Q", title="Mês depois da onda (1 = outubro)"), y=alt.Y("acum_mil:Q", title="Caixa acumulado (R$ mil)"),
        color=alt.Color("cenario:N", scale=esc_f, legend=alt.Legend(orient="top", title="Reversão (uplift)")))
).properties(width=560, height=240, title=alt.Title("Payback de uma onda nos três cenários de reversão",
                                                     subtitle=["Só o uplift muda entre os cenários; a decisão fica fixa"]))
viz.save_svg(fig_fc, "17_fluxo_caixa")
fig_fc

# %% [markdown]
# ## 12. Registro em `results.json` (contrato `docs/contrato_numeros_s10.md`)

# %%
viz.record("threshold", {
    "fonte": "notebooks/17_politica_v2.py; src/vitaliza/politica_v2.py",
    "ltv": {"formula": "mensal: (receita líquida − R$ 4,20) × Σ_{t<12} (1 − k)^t; anual: (anuidade líquida − 12 × R$ 4,20) × "
                       "(1 − religamento); sem φ e sem desconto temporal [H]",
            "mensal_mix_brl": LTV_P1_MIX, "mensal_por_canal_brl": ltv_canal, "anual_mix_brl": LTV_P2_MIX,
            "meses_de_margem_mensal": pv.meses_mensal(c), "k_mensal": c["churn_pos_retencao_k"]},
    "valor_reter": {"phi": c["persistencia_phi"], "P1_mix_brl": V_P1_MIX, "P2_mix_brl": V_P2_MIX,
                    "formula": "V = φ × LTV (φ [H])"},
    "cobertura": cobertura,
    "cupom": {"formula": "t* = r × R$ 35,91 ÷ (Δu relativo extra × V)", "resgate_r": c["resgate_r"],
              "custo_cupom_brl": c["custo_cupom_mensal"], "du_rel_extra": DU, "valor_reter_P1_brl": V_P1_MIX,
              "t_star_formula": T_STAR, "t_star_por_canal": T_CANAL, "t_operacional": T_OP,
              "t_argmax_curva": T_MAX, "faixa": {"lo": FAIXA[0], "hi": FAIXA[1],
                                                 "criterio": "cortes com lucro esperado ≥ 90% do máximo (carteira de 30/09)"},
              "pct_P1": FRAC[T_OP], "pct_ativos": float((p1_ativo & (d["p"] >= T_OP)).sum() / N_ATIVOS),
              "clientes_mes": int(acima_op.sum()), "operacao": "topo pct_P1 do P1 ativo por score, todo mês",
              "custo_falso_positivo_brl": R_CUP, "ganho_extra_acerto_brl": DU * V_P1_MIX,
              "precisao_break_even": PREC_BE, "reducao_break_even_pp": 100 * R_CUP / V_ACIMA,
              "lucro_no_t_star_brl": LUCRO_T, "lucro_maximo_brl": LUCRO_MAX, "validacao_arena": validacao,
              "curva": curva.to_dict(orient="records"), "figura": "outputs/figures/17_cupom_curva.svg"},
    "canais": canais,
    "tabela_cortes": tabela.to_dict(orient="records"),
    "matriz_confusao_t_star": conf,
    "frase_precisao_recall": frase,
})
viz.record("politica_v2", {
    "fonte": "notebooks/17_politica_v2.py; politica_v2.decidir_v2",
    "base": origem_base,
    "regra": {"cobertura": "P1 e P2 ativos com p ≥ p*_cob: desafio por e-mail no dia 0 + 1 push no dia 3",
              "cupom": f"P1 com score ≥ t* (topo do P1 por percentil): E1 50/50 cupom × desafio; cupom vira padrão se o E1 passar",
              "canais": "topo 300 da cobertura: E3 (ligação do CS × só e-mail); 1.500 seguintes: E2 (WhatsApp × só e-mail)",
              "fora": fora["regra"],
              "ganho": "u × p × V − custo do canal − fadiga [H] (− r × R$ 35,91 no cupom); p em nível [H]",
              "persona": "só o tom do briefing; sem efeito no ganho"},
    "carteira": {"resumo": res_cart, "arquivo": "outputs/cache/carteira_v2_30_09.parquet",
                 "colunas": list(cart.columns)},
    "quem_fica_de_fora": fora,
    "comparacao": {"carteira": comp_cart, "arena": comp_arena, "orcamento_ingenua": orc_ing,
                   "figura": "outputs/figures/17_politicas.svg"},
    "onde_o_modelo_paga": {"fonte": "politica.onde_o_modelo_paga (notebook 12, v1; a ordem do score não mudou)",
                           **R["politica"]["onde_o_modelo_paga"]},
    "tese": (f"O modelo evita prejuízo: cupom para todo o mensal rende {brl(-comp_cart['ingenua_menos_so_estrato_brl'])} a "
             f"menos por onda que o desafio (e reserva {brl(orc_ing['reserva_100pct_brl'])} contra R$ 40 mil); com o corte "
             f"{sc(T_OP)}, o cupom vai a {pct(FRAC[T_OP])} do mensal e a política fica {brl(comp_cart['v2_menos_ingenua_brl'])} acima "
             f"da ingênua. Quando o contato é escasso (10% da base), o score vale "
             f"{brl(R['politica']['onde_o_modelo_paga']['10pct']['modelo_sobre_estrato_brl'])} por onda sobre o estrato sozinho."),
})
viz.record("payoff", {
    "fonte": "notebooks/17_politica_v2.py; politica_v2.matriz_payoff e criterios_decisao",
    "unidade": "R$ por onda: lucro do cupom sobre o desafio na carteira operada (P1 fora do holdout)",
    "acoes": [{"corte": t, "clientes": int((P1["p"] >= t).sum()), "pct_P1": float((d.loc[p1_ativo, "p"] >= t).mean())}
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
    "fonte": "notebooks/17_politica_v2.py; politica_v2.poder, mde e prob_gate",
    "convencoes": {"alfa": pv.ALFA, "poder": pv.PODER, "teste": "z bicaudal para diferença de proporções (MDE)",
                   "gate": "adota: estimativa ≥ break-even e IC80% unilateral > 0; abandona: limite superior do IC80% "
                           "unilateral < break-even; senão continua",
                   "concluir": "P(adotar | efeito esperado) ≥ 80% e P(abandonar | efeito nulo) ≥ 80%",
                   "onda": "1 envio por mês, desfecho em 60 dias + 1 semana de fechamento",
                   "ondas_independentes": "[H] cada onda traz um grupo novo (o score do mensal gira com o dia da cobrança); "
                                          "a análise oficial agrupa por pessoa",
                   "holdout": c["controle_permanente"], "max_ondas": MAX_ONDAS},
    "e1": e1, "e2": e2, "e3": e3, "holdout": hold, "gates": gates, "antes_depois": antes, "cronograma": cron,
    "figura": "outputs/figures/17_ondas_e1.svg",
})
viz.record("roi_v2", {
    "fonte": "notebooks/17_politica_v2.py; src/vitaliza/roi.py (bloco v2)",
    "premissas": [
        {"nome": "t_operacional", "valor": T_OP, "fonte": "threshold.cupom.t_star_formula (arredondado)"},
        {"nome": "n_topo_cs", "valor": N_CS, "fonte": "enunciado: teto de 300 atendimentos/mês"},
        {"nome": "n_topo_whatsapp", "valor": N_WA, "fonte": "enunciado: teto de 1.500 mensagens/mês"},
        {"nome": "fracao_teste", "valor": 0.5, "fonte": "desenho 50/50 (poder máximo para n fixo)"},
        {"nome": "mensagens_por_contato", "valor": 2, "fonte": "genai.pregeracao (principal + alternativa); +1 por WhatsApp/CS"},
        {"nome": "custo_mensagem_usd", "valor": R["genai"]["custo"]["por_mensagem_usd"], "fonte": "genai.custo.por_mensagem_usd"},
        {"nome": "infra_usd_hora", "valor": INFRA_USD_H, "fonte": "[H] Hugging Face Spaces, CPU upgrade (conferir na publicação)"},
        {"nome": "horas_mes", "valor": HORAS_MES, "fonte": "24 h × 365 ÷ 12"},
        {"nome": "cambio_brl_usd", "valor": c["cambio_brl_usd"], "fonte": "premissas.cambio_brl_usd"},
        {"nome": "ltv_case_v2", "valor": LTV_V2, "fonte": "Aula 7, slide 17 (case v2)"},
        {"nome": "cac_case_v2", "valor": CAC_V2, "fonte": "Aula 7, slide 17 (case v2)"}],
    "ia": ia, "onda": onda, "linhas": lin_pl.to_dict(orient="records"),
    "cenarios": cen, "payback_meses": cen["base"]["payback_meses"],
    "fluxo_caixa": {n: {"mes": f["mes"].tolist(), "caixa": f["caixa"].tolist(), "acumulado": f["acumulado"].tolist()}
                    for n, f in fluxo.items()},
    "bootstrap": boot, "sensibilidade": tornado, "sensibilidade_v2": sens_v2, "kpis": kpis,
    "dimensionamento": dim, "orcamento": orc, "carteira_agregada": g.to_dict(orient="records"),
    "figuras": ["outputs/figures/17_tornado.svg", "outputs/figures/17_fluxo_caixa.svg"],
})
viz.merge_results()
print("gravado: threshold, politica_v2, payoff, experimentos_v2, roi_v2")

# %% [markdown]
# ## Resumo executivo (gerado dos números gravados)

# %%
RR = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
th, pv2, pay, ex2, r2 = (RR[k] for k in ["threshold", "politica_v2", "payoff", "experimentos_v2", "roi_v2"])
print(f"1. Um score, três cortes. Cobertura: p*_cob {pct(th['cobertura']['p_star_P1'])} → {num(th['cobertura']['clientes_mes'])} "
      f"clientes ({pct(th['cobertura']['pct_ativos'])} dos ativos), recall {pct(th['cobertura']['recall'])}. Cupom: t* "
      f"{sc(th['cupom']['t_star_formula'], 3)} (faixa {sc(th['cupom']['faixa']['lo'])}–{sc(th['cupom']['faixa']['hi'])}), "
      f"topo {pct(th['cupom']['pct_P1'])} do mensal = {num(th['cupom']['clientes_mes'])} clientes, precisão "
      f"{pct(th['cupom']['validacao_arena']['precisao'])} contra {pct(th['cupom']['precisao_break_even'])} de break-even.")
print(f"2. {pv2['tese']}")
print(f"3. Payoff: Maximin {pay['criterios']['maximin']['escolha']}, Laplace {pay['criterios']['laplace']['escolha']}, "
      f"Maximax {pay['criterios']['maximax']['escolha']}, minimax regret {pay['criterios']['minimax_regret']['escolha']}.")
print(f"4. E1 conclui em {ex2['e1']['ondas_para_concluir']} ondas; E2 em {ex2['e2']['ondas_para_concluir']}; E3 em "
      f"{ex2['e3']['ondas_para_concluir']}; holdout em {ex2['holdout']['ondas_para_concluir']}.")
print(f"5. ROI: lucro da onda {brl(r2['onda']['lucro_onda_brl'])} (pessimista {brl(r2['cenarios']['pessimista']['lucro_onda_brl'])}, "
      f"otimista {brl(r2['cenarios']['otimista']['lucro_onda_brl'])}), payback {r2['payback_meses']} meses, custo por retido "
      f"{brl(r2['onda']['custo_por_retido_caixa_brl'])} contra CAC R$ 118; P(lucro > 0) integrado "
      f"{pct(r2['bootstrap']['integrado']['p_lucro_positivo'])}; devolve {pct(r2['dimensionamento']['pct_um_mes_de_churn_devolvido_persistente'])} "
      f"de um mês de churn; usa {pct(r2['orcamento']['fracao_reservada'], 0)} do orçamento.")
