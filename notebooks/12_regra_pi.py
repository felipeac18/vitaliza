# %% [markdown]
# # 12 · Regra de decisão π: quem contatar, com o quê, e quem deixar quieto
# A π tem três camadas (plano elevado, seção 2; decisões 28–30 e 42): o **estrato** decide se contatar e qual oferta,
# o **risco** ordena a fila e a **persona** só muda o tom. Todo número vem de `outputs/results.json` ou de
# `premissas.json` (gerado por `tools/gerar_premissas.py`); premissas sem dado estão marcadas [H].
#
# - **(a)** Curva de lucro de 3 políticas na arena (teste fora do tempo, coorte de 31/07, controle, peso IPW).
# - **(b)** Lucro π de cada motor do torneio (decisão 31), com IC bootstrap, menos o custo de inferência.
# - **(c)** Aplicação à base de 30/09 (`outputs/cache/score_30_09.parquet`) → `outputs/cache/carteira_30_09.parquet`.
# - **(d)** Sensibilidade: p em nível × p só para ordenar; r; φ; k.
#
# **Como o lucro é medido na arena.** A arena só tem não tratados, com o desfecho sem contato (y). Contatar um ativo
# com o desafio salva, em valor esperado, a fração "uplift relativo do estrato" de quem sairia (y = 1): é a premissa
# "p em nível" [H]. No P2 parado, quem ficaria (y = 0) passa a desligar com probabilidade efeito / (1 − taxa do
# controle). Daí saem os destinos de Siegel: persuadível, perdido, garantido e não perturbe.

# %%
import sys; sys.path.insert(0, "../src")
import json
import altair as alt
import numpy as np
import pandas as pd
from vitaliza import io, politica as pl, viz
from vitaliza.viz import DATA, INK, MUTED

CACHE = io.REPO / "outputs" / "cache"
SEMENTE, B = 42, 1000
PREM = pl.carregar_premissas()
c = pl.cenario(PREM, "base")
R = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
TR = R["torneio_risco"]

arena = pd.read_parquet(CACHE / "arena_teste.parquet")
arena["plano"] = np.where(arena.publico.eq("P1"), "mensal", "anual")
arena["parado"] = arena.zero_treino_2m.astype(bool)
arena["receita_mes"] = pl.receita_liquida_mensal(arena.plano, arena.canal_cobranca, c)
arena["V"] = pl.valor_retencao(arena.plano, arena.receita_mes, c)
{k: round(c[k], 4) if isinstance(c[k], float) else c[k] for k in
 ["persistencia_phi", "churn_pos_retencao_k", "resgate_r", "horizonte_meses", "religamento_anual"]}

# %% [markdown]
# ## Valor de uma retenção e r de break-even do cupom
# Mensal: φ × margem × Σ (1 − k)^t em 12 meses. Anual: φ × (1 − religamento) × margem de um ciclo.

# %%
v_med = arena.groupby("publico").V.mean()
ef = {k: c[k] for k in ["uplift_mensal_desafio", "uplift_mensal_cupom", "uplift_anual_ativo_desafio"]}
ur = {k: pl.uplift_relativo(c, k) for k in ef}
custo_contato = c["custo_push"] + c["custo_email"]
# break-even: r em que o cupom empata com o desafio (incremento do cupom paga o resgate) e com "não fazer nada"
r_be_vs_desafio = -(ef["uplift_mensal_cupom"] - ef["uplift_mensal_desafio"]) * v_med["P1"] / c["custo_cupom_mensal"]
r_be_vs_nada = (-ef["uplift_mensal_cupom"] * v_med["P1"] - custo_contato) / c["custo_cupom_mensal"]
# uplift do cupom (p.p.) que o empata com o desafio no r observado
be_uplift_pp = (ef["uplift_mensal_desafio"] - c["resgate_r"] * c["custo_cupom_mensal"] / v_med["P1"]) * 100
valor_tab = pd.DataFrame({"valor_medio_retencao_brl": v_med, "uplift_relativo_desafio":
                          [ur["uplift_mensal_desafio"], ur["uplift_anual_ativo_desafio"]]})
print(f"r break-even cupom × desafio: {r_be_vs_desafio:.3f}; cupom × nada: {r_be_vs_nada:.3f}; "
      f"r base (clique): {c['resgate_r']:.3f}")
valor_tab.round(3)

# %% [markdown]
# ## (a) Curva de lucro de 3 políticas na arena
# - **Por risco:** contata do maior p para o menor, sem olhar o estrato (o modelo de churn "clássico").
# - **π (uplift do estrato × risco):** ordena pelo ganho esperado p × uplift relativo × valor − custo; P2 parado vai
#   para o fim (ganho negativo), ou seja, nunca é contatado antes do pico.
# - **Todos:** contatar sem ordem; a reta liga zero ao lucro de contatar a coorte inteira.
#
# Ponderação: `peso_ipw` (o controle representa os sorteados do público, ≈ coorte P1 + P2 de 31/07).

# %%
w_a = arena.peso_ipw.to_numpy()
real = pl.valor_realizado(arena.publico, arena.parado, arena.rotulo, arena.V, c)
g_hat = pl.ganho_contato(arena.publico, arena.parado, np.full(len(arena), "desafio"), arena.p_lgbm_recal, arena.V, c)
ord_risco = np.lexsort((arena.user_id, -arena.p_lgbm_recal.to_numpy()))
ord_pi = np.lexsort((arena.user_id, -g_hat))
cv = {"Por risco": pl.curva(ord_risco, real, w_a), "π (uplift do estrato × risco)": pl.curva(ord_pi, real, w_a)}
total = cv["Por risco"].lucro.iloc[-1]
cv["Todos (sem ordem)"] = pd.DataFrame({"frac": [0, 1.0], "lucro": [0, total]})


def _pico(df):
    i = df.lucro.idxmax()
    return {"frac": float(df.frac[i]), "lucro_brl": float(df.lucro[i]), "n_ponderado": float(df.frac[i] * w_a.sum())}


picos = {k: _pico(v) for k, v in cv.items() if k != "Todos (sem ordem)"}
# lucro de cada política no ponto de operação dela: π e risco no pico; todos = contatar 100%
lucro_politicas = {"pi_pico": picos["π (uplift do estrato × risco)"], "risco_pico": picos["Por risco"],
                   "todos_100pct_brl": float(total),
                   "pi_menos_risco_no_pico_brl": picos["π (uplift do estrato × risco)"]["lucro_brl"] - picos["Por risco"]["lucro_brl"],
                   "pi_menos_todos_brl": picos["π (uplift do estrato × risco)"]["lucro_brl"] - float(total)}
# destinos de Siegel de quem a política por risco contata até o pico dela e no total
i_r = cv["Por risco"].lucro.idxmax()
siegel_risco_pico = cv["Por risco"].loc[i_r, ["persuadivel", "perdido", "garantido", "nao_perturbe"]].to_dict()
siegel_total = cv["Por risco"].iloc[-1][["persuadivel", "perdido", "garantido", "nao_perturbe"]].to_dict()
# o risco não enxerga o "não perturbe": P2 parado × P2 ativo no p médio e no rótulo sem contato (peso IPW)
p2 = arena[arena.publico.eq("P2")]
risco_p2 = {("parado" if k else "ativo"): {
    "p_medio": float(np.average(g.p_lgbm_recal, weights=g.peso_ipw)),
    "taxa_sem_contato": float(np.average(g.rotulo, weights=g.peso_ipw)), "n": int(len(g))}
    for k, g in p2.groupby("parado")}
risco_p2
# %%
pd.DataFrame(picos).T.round(3), lucro_politicas, {k: round(v) for k, v in siegel_total.items()}

# %%
COR = {"π (uplift do estrato × risco)": DATA["retencao"], "Por risco": DATA["risco"], "Todos (sem ordem)": DATA["neutro"]}
grade = np.linspace(0, 1, 201)
linhas = []
for k, v in cv.items():
    y = np.interp(grade, np.r_[0, v.frac], np.r_[0, v.lucro])
    linhas.append(pd.DataFrame({"Política": k, "frac": grade, "lucro_mil": y / 1000}))
dl = pd.concat(linhas)
dp = pd.DataFrame([{"Política": k, "frac": v["frac"], "lucro_mil": v["lucro_brl"] / 1000,
                    "rot": f"pico: R$ {v['lucro_brl']/1000:.1f} mil".replace(".", ",")} for k, v in picos.items()])
esc = alt.Scale(domain=list(COR), range=list(COR.values()))
base_ch = alt.Chart(dl).mark_line(strokeWidth=2.5).encode(
    x=alt.X("frac:Q", title="% da coorte contatada (P1 + P2, ponderado)", axis=alt.Axis(format="%")),
    y=alt.Y("lucro_mil:Q", title="Lucro acumulado (R$ mil, 12 meses)"),
    color=alt.Color("Política:N", scale=esc, legend=alt.Legend(orient="top", title=None)),
    strokeDash=alt.condition("datum['Política'] == 'Todos (sem ordem)'", alt.value([5, 4]), alt.value([1, 0])))
pts = alt.Chart(dp).mark_point(size=90, filled=True).encode(x="frac:Q", y="lucro_mil:Q",
                                                             color=alt.Color("Política:N", scale=esc, legend=None))
txt = alt.Chart(dp).mark_text(dy=-12, fontSize=12, fontWeight=600).encode(
    x="frac:Q", y="lucro_mil:Q", text="rot:N", color=alt.Color("Política:N", scale=esc, legend=None))
zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=MUTED).encode(y="y:Q")
top = alt.layer(zero, base_ch, pts, txt).properties(width=620, height=300)

# faixa dos destinos de Siegel na ordem "por risco": quem entra na fila a cada % contatado
NOMES = {"persuadivel": "Persuadível", "garantido": "Garantido", "perdido": "Perdido", "nao_perturbe": "Não perturbe"}
cr = cv["Por risco"]
grade_b = np.linspace(0, 1, 26)  # faixas de 4 p.p. da coorte: composição de quem entra na fila
band = []
for k, nome in NOMES.items():
    band.append(pd.DataFrame({"frac": grade_b, "Destino": nome, "pessoas": np.interp(grade_b, np.r_[0, cr.frac], np.r_[0, cr[k]])}))
db = pd.concat(band)
db["pessoas_inc"] = db.groupby("Destino").pessoas.diff().fillna(0)
ESC_S = alt.Scale(domain=list(NOMES.values()), range=[DATA["retencao"], DATA["neutro"], "#B9C2C9", DATA["risco"]])
bot = alt.Chart(db[db.frac > 0]).mark_area(interpolate="step-before").encode(
    x=alt.X("frac:Q", title="% da coorte contatada, na ordem por risco", axis=alt.Axis(format="%")),
    y=alt.Y("pessoas_inc:Q", stack="normalize", title="Destino de quem entra", axis=alt.Axis(format="%")),
    color=alt.Color("Destino:N", scale=ESC_S, legend=alt.Legend(orient="top", title="Destinos de Siegel")),
    order=alt.Order("Destino:N")).properties(width=620, height=120)
ch_curva = alt.vconcat(top, bot).resolve_scale(color="independent").properties(title={
    "text": "A π lucra mais em toda a curva: pesa o uplift do estrato e deixa o 'não perturbe' fora da fila",
    "subtitle": ["Arena: coorte de 31/07, controle com peso IPW; lucro em 12 meses com p em nível [H] e premissas base",
                 "Fonte: outputs/cache/arena_teste.parquet; premissas.json; results.json (campanha, backtest)"]})
viz.save_svg(ch_curva, "12_curva_lucro_politicas")
ch_curva

# %% [markdown]
# ## (b) Lucro π de cada motor do torneio (fecha a decisão 31)
# Mesma regra π com as probabilidades de cada motor, na amostra da arena (2.000; peso `peso_ipw × peso_amostra`).
# Dois pontos de operação:
# - **π sem teto (no pico):** contata todo ativo com ganho esperado > 0. Com push + e-mail a R$ 0,01, o ganho é
#   positivo para todo P1 e P2 ativo com qualquer p > 0: a ordem quase não muda o lucro, e o motor só pesa pelo custo.
# - **π com contato escasso:** só ~1 em cada 10 pagantes cabe (a capacidade do WhatsApp, `premissas.fracao_contato_escasso`).
#   Aqui a ordem decide, e é onde a qualidade do risco vira R$.
#
# Custo de inferência = re-score diário da base × 30 dias (`torneio_risco.placar.<motor>.brl_por_dia_base`).
# Falha de resposta recebe a taxa-base do treino (o erro conta contra o motor).

# %%
am = arena[arena.amostra_arena].reset_index(drop=True)
w_m = (am.peso_ipw * am.peso_amostra).to_numpy()
resp = pd.read_parquet(CACHE / "torneio_respostas.parquet")
taxa_t = TR["taxa_treino_dada_aos_llms"]
MOT = ["lgbm", "jev", "gpt", "gemini", "haiku"]
NOME = {"lgbm": "LightGBM", "jev": "Jev", "gpt": "GPT-6 Luna", "gemini": "Gemini 3.1 Flash Lite", "haiku": "Claude Haiku 5.5"}
probs = {"lgbm": am.p_lgbm_recal.to_numpy()}
for m in MOT[1:]:
    probs[m] = am.user_id.map(resp[resp.motor == m].set_index("user_id")["p"]).fillna(am.publico.map(taxa_t)).to_numpy()
real_m = pl.valor_realizado(am.publico, am.parado, am.rotulo, am.V, c)
lucro_i = real_m.lucro.to_numpy()
ativo = ~((am.publico == "P2") & am.parado).to_numpy()
ghat = {m: pl.ganho_contato(am.publico, am.parado, np.full(len(am), "desafio"), probs[m], am.V, c) for m in MOT}
inf_mes = {m: c["custo_inferencia_dia_base"][m] * c["dias_mes"] for m in MOT}
FR = c["fracao_contato_escasso"]


def _lucros(idx):
    """Lucro π sem teto e com contato escasso, para cada motor, numa reamostragem idx."""
    w, l = w_m[idx], lucro_i[idx]
    out = {}
    for m in MOT:
        g = ghat[m][idx]
        sem_teto = float(np.sum(w * l * (g > 0)))
        o = np.lexsort((idx, -g))
        cw = np.cumsum(w[o])
        k = np.searchsorted(cw, FR * w.sum()) + 1
        escasso = float(np.sum((w * l)[o][:k] * (g[o][:k] > 0)))
        out[m] = (sem_teto - inf_mes[m], escasso - inf_mes[m])
    return out


ponto = _lucros(np.arange(len(am)))
rng = np.random.default_rng(SEMENTE)
boots = [_lucros(rng.integers(0, len(am), len(am))) for _ in range(B)]
placar = []
for m in MOT:
    st = np.array([b[m][0] for b in boots]); es = np.array([b[m][1] for b in boots])
    d_st = np.array([b[m][0] - b["lgbm"][0] for b in boots]); d_es = np.array([b[m][1] - b["lgbm"][1] for b in boots])
    placar.append({"motor": m, "nome": NOME[m], "custo_inferencia_mes_brl": inf_mes[m],
                   "lucro_liq_sem_teto_brl": ponto[m][0], "ic_sem_teto": np.percentile(st, [2.5, 97.5]).tolist(),
                   "lucro_liq_escasso_brl": ponto[m][1], "ic_escasso": np.percentile(es, [2.5, 97.5]).tolist(),
                   "dif_vs_lgbm_sem_teto_brl": ponto[m][0] - ponto["lgbm"][0],
                   "ic_dif_vs_lgbm_sem_teto": np.percentile(d_st, [2.5, 97.5]).tolist(),
                   "dif_vs_lgbm_escasso_brl": ponto[m][1] - ponto["lgbm"][1],
                   "ic_dif_vs_lgbm_escasso": np.percentile(d_es, [2.5, 97.5]).tolist(),
                   "p_lgbm_melhor_escasso": float(np.mean(d_es < 0)) if m != "lgbm" else None})
placar = pd.DataFrame(placar).set_index("motor")
vencedor = placar.lucro_liq_escasso_brl.idxmax()
ic_lgbm_vence = all(placar.loc[m, "ic_dif_vs_lgbm_escasso"][1] < 0 for m in MOT[1:])
placar[["custo_inferencia_mes_brl", "lucro_liq_sem_teto_brl", "lucro_liq_escasso_brl", "dif_vs_lgbm_escasso_brl",
        "ic_dif_vs_lgbm_escasso"]].round(1)

# %%
pt = placar.reset_index()
pt["lo"] = pt.ic_escasso.str[0] / 1000
pt["hi"] = pt.ic_escasso.str[1] / 1000
pt["mid"] = pt.lucro_liq_escasso_brl / 1000
pt["rot"] = pt.mid.map(lambda v: f"R$ {v:.1f} mil".replace(".", ","))
ordem = pt.sort_values("mid", ascending=False).nome.tolist()
bc = alt.Chart(pt).encode(y=alt.Y("nome:N", sort=ordem, title=None))
ch_mot = alt.layer(
    bc.mark_rule(color=MUTED, strokeWidth=2).encode(
        x=alt.X("lo:Q", title="Lucro líquido π com contato escasso (R$ mil, IC95% bootstrap)"), x2="hi:Q"),
    bc.mark_point(size=110, filled=True).encode(
        x="mid:Q", color=alt.condition(alt.datum.motor == "lgbm", alt.value(DATA["retencao"]), alt.value(DATA["neutro"]))),
    bc.mark_text(dy=-13, fontSize=12, color=INK).encode(x="mid:Q", text="rot:N"),
).properties(width=560, height=230, title={
    "text": f"{NOME[vencedor]} entrega o maior lucro líquido da π: a ordem da fila vale mais que o custo de inferência",
    "subtitle": ["Mesma regra π com o p de cada motor; contato para ~1 em 10 pagantes; menos inferência diária × 30 dias",
                 "Fonte: arena_teste.parquet (amostra 2.000), torneio_respostas.parquet, torneio_risco.placar"]})
viz.save_svg(ch_mot, "12_lucro_motores")
ch_mot

# %% [markdown]
# ## (c) Aplicação à base de 30/09
# Contrato de `score_30_09.parquet`: `user_id`, `publico` (P1/P2/R), `p_churn` (NaN em R), `persona`, `zero_treino_2m`,
# `dias_ate_renovacao`, `canal_cobranca`, `valor_mensal_brl` (receita líquida/mês; NaN → calculado pelas premissas).
# Saída por cliente em `carteira_30_09.parquet`. Os cenários mantêm a decisão do base e mudam o mundo (premissas
# pessimistas / otimistas, inclusive p em nível × absoluto e o uplift no extremo do IC).

# %%
ARQ_SCORE = CACHE / "score_30_09.parquet"
carteira = None
if ARQ_SCORE.exists():
    score = pd.read_parquet(ARQ_SCORE)
    faltam = {"user_id", "publico", "p_churn", "persona", "zero_treino_2m", "dias_ate_renovacao",
              "canal_cobranca"} - set(score.columns)
    assert not faltam, f"score_30_09 sem as colunas {faltam}"
    carteira = pl.decidir(score, c)
    carteira.to_parquet(CACHE / "carteira_30_09.parquet", index=False)
    res_cart = pl.resumo(carteira, c)
    cen_cart = {n: pl.reavaliar(carteira, score, pl.cenario(PREM, n)) for n in pl.CENARIOS}
    print(json.dumps(res_cart, ensure_ascii=False, indent=1))
    print({k: round(v) for k, v in cen_cart.items()})
else:
    res_cart, cen_cart = {"status": "pendente: score_30_09.parquet ainda não existe"}, None
    print(res_cart["status"])

# %% [markdown]
# ## (d) Sensibilidade
# Uma premissa por vez no extremo pessimista e otimista, as outras no base, com a decisão fixa.
# Roda na carteira de 30/09 se ela existir; senão, na arena (mesma π, coorte de 31/07).

# %%
if carteira is not None:
    alvo_cart, alvo_dec, onde = score, carteira, "carteira de 30/09"
else:
    alvo_cart = arena[["user_id", "publico", "persona", "zero_treino_2m", "dias_ate_renovacao",
                       "canal_cobranca"]].assign(p_churn=arena.p_lgbm_recal)
    alvo_dec, onde = pl.decidir(alvo_cart, c), "arena, 2.949 clientes sem peso"
base_lucro = pl.reavaliar(alvo_dec, alvo_cart, c)
SENS = ["modo_p", "resgate_r", "persistencia_phi", "churn_pos_retencao_k", "uplift_mensal_desafio",
        "uplift_anual_ativo_desafio", "uplift_mensal_cupom", "uplift_whatsapp_R"]
sens = []
for k in SENS:
    lo = pl.reavaliar(alvo_dec, alvo_cart, pl.cenario(PREM, "base", **{k: "pessimista"}))
    hi = pl.reavaliar(alvo_dec, alvo_cart, pl.cenario(PREM, "base", **{k: "otimista"}))
    sens.append({"premissa": k, "pessimista_brl": lo, "base_brl": base_lucro, "otimista_brl": hi, "amplitude_brl": hi - lo})
sens = pd.DataFrame(sens).sort_values("amplitude_brl", ascending=False).reset_index(drop=True)

# p em nível × p só para ordenar, na curva da arena: lucro realizado com o uplift absoluto do estrato
c_abs = pl.cenario(PREM, "base", modo_p="absoluto")
real_abs = real.copy()
u_abs = np.where(arena.publico.eq("P1"), -c["uplift_mensal_desafio"], -c["uplift_anual_ativo_desafio"])
nao_p = ~(arena.publico.eq("P2") & arena.parado).to_numpy()
real_abs["lucro"] = np.where(nao_p, u_abs * arena.V - custo_contato, real.lucro)
g_abs = pl.ganho_contato(arena.publico, arena.parado, np.full(len(arena), "desafio"), arena.p_lgbm_recal, arena.V, c_abs)
pico_abs = {"pi": _pico(pl.curva(np.lexsort((arena.user_id, -g_abs)), real_abs, w_a)),
            "risco": _pico(pl.curva(ord_risco, real_abs, w_a))}
print(onde, round(base_lucro))
sens.round(0), pico_abs

# %%
ds = sens.melt(id_vars=["premissa", "base_brl"], value_vars=["pessimista_brl", "otimista_brl"], var_name="lado",
               value_name="lucro")
ROT = {"modo_p": "p em nível × absoluto [H]", "resgate_r": "Resgate do cupom r", "persistencia_phi": "Persistência φ [H]",
       "churn_pos_retencao_k": "Churn após retido k [H]", "uplift_mensal_desafio": "Uplift desafio mensal (IC)",
       "uplift_anual_ativo_desafio": "Uplift desafio anual ativo (IC)", "uplift_mensal_cupom": "Uplift cupom mensal (IC)",
       "uplift_whatsapp_R": "Uplift WhatsApp em R [H]"}
ds["Premissa"] = ds.premissa.map(ROT)
ds["lado"] = ds.lado.map({"pessimista_brl": "Pessimista", "otimista_brl": "Otimista"})
ds["mil"] = ds.lucro / 1000
ds["base_mil"] = ds.base_brl / 1000
ordem_s = [ROT[k] for k in sens.premissa]
ch_sens = alt.layer(
    alt.Chart(ds).mark_bar(height=16).encode(
        y=alt.Y("Premissa:N", sort=ordem_s, title=None), x=alt.X("base_mil:Q", title=f"Lucro esperado da π (R$ mil, {onde})"),
        x2="mil:Q", color=alt.Color("lado:N", scale=alt.Scale(domain=["Pessimista", "Otimista"],
                                                               range=[DATA["risco"], DATA["retencao"]]),
                                     legend=alt.Legend(orient="top", title=None))),
    alt.Chart(pd.DataFrame({"x": [base_lucro / 1000]})).mark_rule(color=INK).encode(x="x:Q"),
).properties(width=560, height=280, title={
    "text": f"{ROT[sens.premissa[0]]} e {ROT[sens.premissa[1]].lower()} são as premissas que mais mexem no lucro da π",
    "subtitle": ["Uma premissa por vez no extremo da faixa; decisão fixa no base; inclui a GenAI de R$ 500/mês",
                 "Fonte: premissas.json; results.json (campanha, backtest)"]})
viz.save_svg(ch_sens, "12_sensibilidade")
ch_sens

# %% [markdown]
# ## Registro em results.json

# %%
viz.record("politica", {
    "premissas": "premissas.json (tools/gerar_premissas.py)",
    "regra": {"P1": "desafio (padrão, decisão 29 [H]); cupom só no braço de teste",
              "P2 ativo": "desafio (decisão 28)", "P2 parado": "deixar quieto (zero atividade em todas as origens, decisão 30)",
              "R": "braço de teste por WhatsApp (uplift zero no base)", "controle": "10% permanente",
              "ganho": "p × uplift relativo do estrato × valor − custo (p em nível, decisão 42 [H])",
              "corte": "pico da curva de lucro esperado (ganho marginal > 0), tetos e orçamento",
              "persona": "só briefing de tom; sem efeito no ganho"},
    "valor_medio_retencao_brl": v_med.to_dict(),
    "uplift_relativo": ur,
    "break_even_r": {"cupom_vs_desafio": r_be_vs_desafio, "cupom_vs_nada": r_be_vs_nada, "r_base_clique": c["resgate_r"],
                     "uplift_cupom_break_even_pp_no_r_base": be_uplift_pp},
    "curva_arena": {"n": int(len(arena)), "peso": "peso_ipw", "populacao_ponderada": float(w_a.sum()),
                    "picos": picos, "lucro_politicas": lucro_politicas,
                    "siegel_risco_ate_pico": siegel_risco_pico, "risco_P2_parado_x_ativo": risco_p2, "siegel_contatar_todos": siegel_total,
                    "figura": "outputs/figures/12_curva_lucro_politicas.svg"},
    "torneio_lucro": {"n": int(len(am)), "peso": "peso_ipw × peso_amostra", "bootstrap_B": B,
                      "fracao_contato_escasso": FR, "custo_inferencia": "brl_por_dia_base × dias_mes",
                      "placar": {m: r.to_dict() for m, r in placar.iterrows()},
                      "vencedor_escasso": vencedor, "lgbm_vence_todos_ic": bool(ic_lgbm_vence),
                      "figura": "outputs/figures/12_lucro_motores.svg"},
    "carteira_30_09": {"resumo": res_cart, "lucro_cenarios_brl": cen_cart,
                       "arquivo": "outputs/cache/carteira_30_09.parquet" if carteira is not None else None},
    "sensibilidade": {"onde": onde, "lucro_base_brl": base_lucro, "tabela": sens.to_dict(orient="records"),
                      "pico_arena_p_absoluto": pico_abs, "figura": "outputs/figures/12_sensibilidade.svg"},
})
viz.merge_results()
"ok"
