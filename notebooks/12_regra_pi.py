# %% [markdown]
# # 12 · Regra de decisão π: quem contatar, com o quê, e quem deixar quieto
# A π tem três camadas (plano elevado, seção 2; decisões 28–30 e 42): o **estrato** decide se contatar e qual oferta,
# o **risco** ordena a fila e a **persona** só muda o tom. Todo número vem de `outputs/results.json` ou de
# `premissas.json` (gerado por `tools/gerar_premissas.py`); premissas sem dado estão marcadas [H].
#
# - **(a)** Curva de lucro de 3 políticas na arena (teste fora do tempo, coorte de 31/07, controle, peso IPW), onde o
#   modelo paga e como o custo de fadiga [H] move o corte.
# - **(b)** Lucro π de cada motor do torneio (decisão 31), com IC bootstrap, menos o custo de inferência.
# - **(c)** Aplicação à base de 30/09 → `outputs/cache/carteira_30_09.parquet`, com o P&L em dois blocos (política ×
#   custo do aprendizado), o estresse de caixa e o dano evitado do "não perturbe".
# - **(d)** Sensibilidade do lucro da política.
#
# **Como o lucro é medido na arena.** A arena só tem não tratados, com o desfecho sem contato (y). Contatar um ativo
# com o desafio salva, em valor esperado, a fração "uplift relativo do estrato" de quem sairia (y = 1): é a premissa
# "p em nível" [H]. No P2 parado, quem ficaria (y = 0) passa a desligar com probabilidade efeito / (1 − taxa do
# controle). Os destinos de Siegel (persuadível, perdido, garantido, não perturbe) são **implícitos pelas premissas**:
# não se observa o destino de uma pessoa, só o do estrato sorteado.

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


def _prep_arena(c):
    a = pd.read_parquet(CACHE / "arena_teste.parquet")
    a["plano"] = np.where(a.publico.eq("P1"), "mensal", "anual")
    a["parado"] = a.zero_treino_2m.astype(bool)
    a["receita_mes"] = pl.receita_liquida_mensal(a.plano, a.canal_cobranca, c)
    a["V"] = pl.valor_retencao(a.plano, a.receita_mes, c)
    return a


arena = _prep_arena(c)
{k: round(c[k], 4) if isinstance(c[k], float) else c[k] for k in
 ["persistencia_phi", "persistencia_phi_dano", "churn_pos_retencao_k", "resgate_r", "custo_fadiga_contato",
  "horizonte_meses", "religamento_anual"]}

# %% [markdown]
# ## Valor de uma retenção e break-even do cupom (um só, usado também no E1 do notebook 14)
# Mensal: φ × margem × Σ (1 − k)^t em 12 meses. Anual: φ × (1 − religamento) × margem de um ciclo.
# O break-even usa `politica.break_even_cupom`, com o valor de retenção do mensal no mix de canais.

# %%
v_med = arena.groupby("publico").V.mean()
ur = {k: pl.uplift_relativo(c, k) for k in ["uplift_mensal_desafio", "uplift_mensal_cupom", "uplift_anual_ativo_desafio"]}
custo_contato = c["custo_push"] + c["custo_email"] + c["custo_fadiga_contato"]
be = pl.break_even_cupom(c)
print(f"cupom − desafio: precisa de {be['reducao_extra_necessaria']*100:.2f} p.p. a mais de redução; agosto deu "
      f"{be['reducao_extra_observada_agosto']*100:.2f} p.p.; r de break-even {be['r_break_even']:.3f} × r base {be['r_base']:.3f}")
pd.DataFrame({"valor_medio_retencao_brl": v_med})

# %% [markdown]
# ## (a) Curva de lucro de 3 políticas na arena
# - **Por risco:** contata do maior p para o menor, sem olhar o estrato (o modelo de churn "clássico").
# - **π (uplift do estrato × risco):** ordena pelo ganho esperado p × uplift relativo × valor − custo; P2 parado vai
#   para o fim (ganho negativo), ou seja, nunca é contatado antes do pico.
# - **Todos:** contatar sem ordem; a reta liga zero ao lucro de contatar a coorte inteira.
#
# **De onde vem o lucro.** O ganho da π sobre as outras vem do **estrato**: deixar o P2 parado fora e dar a cada
# estrato o seu uplift. No pico, a π contata quase todos os ativos, e aí a ordem do modelo pouco importa. O modelo
# paga quando o contato é escasso: ver "onde o modelo paga" abaixo.
#
# Ponderação: `peso_ipw` (o controle representa os sorteados do público, ≈ coorte P1 + P2 de 31/07).

# %%
w_a = arena.peso_ipw.to_numpy()
real = pl.valor_realizado(arena.publico, arena.parado, arena.rotulo, arena.V, c)
g_hat = pl.ganho_contato(arena.publico, arena.parado, np.full(len(arena), "desafio"), arena.p_lgbm_recal, arena.V, c)
ord_risco = np.lexsort((arena.user_id, -arena.p_lgbm_recal.to_numpy()))
ord_pi = np.lexsort((arena.user_id, -g_hat))
# só estrato, sem modelo: ativos em ordem sorteada (hash), P2 parado no fim
ativo_a = ~(arena.publico.eq("P2") & arena.parado).to_numpy()
ord_estrato = np.lexsort((pl.sorteio(arena.user_id, "ordem"), ~ativo_a))
cv = {"Por risco": pl.curva(ord_risco, real, w_a), "π (uplift do estrato × risco)": pl.curva(ord_pi, real, w_a)}
cv_estrato = pl.curva(ord_estrato, real, w_a)
total = cv["Por risco"].lucro.iloc[-1]
cv["Todos (sem ordem)"] = pd.DataFrame({"frac": [0, 1.0], "lucro": [0, total]})


def _pico(df, w=w_a):
    i = df.lucro.idxmax()
    return {"frac": float(df.frac[i]), "lucro_brl": float(df.lucro[i]), "n_ponderado": float(df.frac[i] * w.sum())}


def _em(df, f):
    return float(np.interp(f, np.r_[0, df.frac], np.r_[0, df.lucro]))


picos = {k: _pico(v) for k, v in cv.items() if k != "Todos (sem ordem)"}
lucro_politicas = {"pi_pico": picos["π (uplift do estrato × risco)"], "risco_pico": picos["Por risco"],
                   "todos_100pct_brl": float(total),
                   "pi_menos_risco_no_pico_brl": picos["π (uplift do estrato × risco)"]["lucro_brl"] - picos["Por risco"]["lucro_brl"],
                   "pi_menos_todos_brl": picos["π (uplift do estrato × risco)"]["lucro_brl"] - float(total),
                   "fonte_do_ganho": "estrato (P2 parado fora; uplift por estrato); no pico a ordem do modelo pouco pesa"}
i_r = cv["Por risco"].lucro.idxmax()
siegel_risco_pico = cv["Por risco"].loc[i_r, ["persuadivel", "perdido", "garantido", "nao_perturbe"]].to_dict()
siegel_total = cv["Por risco"].iloc[-1][["persuadivel", "perdido", "garantido", "nao_perturbe"]].to_dict()
# o risco não enxerga o "não perturbe": P2 parado × P2 ativo no p médio e no rótulo sem contato (peso IPW)
p2 = arena[arena.publico.eq("P2")]
risco_p2 = {("parado" if k else "ativo"): {
    "p_medio": float(np.average(g.p_lgbm_recal, weights=g.peso_ipw)),
    "taxa_sem_contato": float(np.average(g.rotulo, weights=g.peso_ipw)), "n": int(len(g))}
    for k, g in p2.groupby("parado")}
# onde o modelo paga: 10% e 20% de contato (π × só risco × só estrato, sem modelo)
onde_paga = {f"{int(f*100)}pct": {"pi_brl": _em(cv["π (uplift do estrato × risco)"], f), "so_risco_brl": _em(cv["Por risco"], f),
                                  "so_estrato_sem_modelo_brl": _em(cv_estrato, f)} for f in (0.10, 0.20)}
for v in onde_paga.values():
    v["modelo_sobre_estrato_brl"] = v["pi_brl"] - v["so_estrato_sem_modelo_brl"]
onde_paga["pico"] = {"pi_brl": picos["π (uplift do estrato × risco)"]["lucro_brl"],
                     "so_estrato_sem_modelo_brl": _pico(cv_estrato)["lucro_brl"]}
onde_paga["pico"]["modelo_sobre_estrato_brl"] = onde_paga["pico"]["pi_brl"] - onde_paga["pico"]["so_estrato_sem_modelo_brl"]
risco_p2, pd.DataFrame(picos).T.round(3), pd.DataFrame(onde_paga).T.round(0)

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
    color=alt.Color("Destino:N", scale=ESC_S, legend=alt.Legend(orient="top", title="Destinos de Siegel (implícitos pelas premissas)")),
    order=alt.Order("Destino:N")).properties(width=620, height=120)
ch_curva = alt.vconcat(top, bot).resolve_scale(color="independent").properties(title={
    "text": "A π lucra mais em toda a curva: o ganho vem do estrato, que deixa o 'não perturbe' fora da fila",
    "subtitle": ["Arena: coorte de 31/07, controle com peso IPW; lucro em 12 meses com p em nível [H] e premissas base",
                 "Fonte: outputs/cache/arena_teste.parquet; premissas.json; results.json (campanha, backtest)"]})
viz.save_svg(ch_curva, "12_curva_lucro_politicas")
ch_curva

# %% [markdown]
# ### Custo de fadiga [H]: o corte e o pico se mexem
# Cada contato custa também `custo_fadiga_contato` (opt-out, canal gasto para ondas futuras), sem medida no data room.
# Com fadiga maior, sai da fila quem tem p baixo: o corte (ganho esperado > 0) e o pico da curva recuam.

# %%
fad = []
fad_curvas = []
for nome in pl.CENARIOS:
    cf = pl.cenario(PREM, "base", custo_fadiga_contato=nome)
    rf = pl.valor_realizado(arena.publico, arena.parado, arena.rotulo, arena.V, cf)
    gf = pl.ganho_contato(arena.publico, arena.parado, np.full(len(arena), "desafio"), arena.p_lgbm_recal, arena.V, cf)
    cvf = pl.curva(np.lexsort((arena.user_id, -gf)), rf, w_a)
    pk = _pico(cvf)
    fad.append({"cenario": nome, "custo_fadiga_brl": cf["custo_fadiga_contato"],
                "corte_frac_ganho_esperado_pos": float(w_a[gf > 0].sum() / w_a.sum()),
                "pico_frac": pk["frac"], "pico_lucro_brl": pk["lucro_brl"]})
    fad_curvas.append(pd.DataFrame({"Fadiga": f"R$ {cf['custo_fadiga_contato']:.2f} por contato".replace(".", ","),
                                    "frac": grade, "lucro_mil": np.interp(grade, np.r_[0, cvf.frac], np.r_[0, cvf.lucro]) / 1000}))
fad = pd.DataFrame(fad)
ch_fad = alt.Chart(pd.concat(fad_curvas)).mark_line(strokeWidth=2.5).encode(
    x=alt.X("frac:Q", title="% da coorte contatada, na ordem da π", axis=alt.Axis(format="%")),
    y=alt.Y("lucro_mil:Q", title="Lucro acumulado (R$ mil, 12 meses)"),
    color=alt.Color("Fadiga:N", scale=alt.Scale(range=[DATA["retencao"], DATA["valor"], DATA["risco"]]),
                    legend=alt.Legend(orient="top", title="Custo de fadiga [H]"))
).properties(width=560, height=260, title={
    "text": "Com custo de fadiga, a π para antes: o corte e o pico recuam para quem tem mais risco",
    "subtitle": ["Arena: coorte de 31/07, peso IPW; custo_fadiga_contato na faixa otimista / base / pessimista [H]",
                 "Fonte: premissas.json; outputs/cache/arena_teste.parquet"]})
viz.save_svg(ch_fad, "12_fadiga_corte")
fad.round(3)

# %% [markdown]
# ## (b) Lucro π de cada motor do torneio (fecha a decisão 31)
# Mesma regra π com as probabilidades de cada motor, na amostra da arena (2.000; peso `peso_ipw × peso_amostra`).
# - **π sem teto (no pico):** quase todo ativo tem ganho esperado > 0; a ordem pouco muda o lucro.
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
# contato escasso: modelo × estrato sem modelo (ativos sorteados) na mesma amostra
o_est = np.lexsort((pl.sorteio(am.user_id, "ordem"), (am.publico.eq("P2") & am.parado).to_numpy()))
k_est = np.searchsorted(np.cumsum(w_m[o_est]), FR * w_m.sum()) + 1
escasso_estrato = float(np.sum((w_m * lucro_i)[o_est][:k_est]))
onde_paga["escasso"] = {"fracao": FR, "pi_brl": ponto["lgbm"][1], "so_estrato_sem_modelo_brl": escasso_estrato,
                        "modelo_sobre_estrato_brl": ponto["lgbm"][1] - escasso_estrato,
                        "nota": "amostra da arena (2.000; peso_ipw × peso_amostra)"}
placar[["custo_inferencia_mes_brl", "lucro_liq_sem_teto_brl", "lucro_liq_escasso_brl", "dif_vs_lgbm_escasso_brl",
        "ic_dif_vs_lgbm_escasso"]].round(1), onde_paga["escasso"]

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
#
# **P&L em dois blocos** (decisões fixas no base; o mundo muda por cenário):
# - **Política:** a π aplicada a todo elegível (P1 e P2 ativos com ganho > 0), com desafio, menos a GenAI.
# - **Custo do aprendizado:** E1 (cupom no lugar do desafio no braço B), E2 (WhatsApp no R), E3 (ligação do CS nos R de
#   maior valor com renovação em 60 dias), os dois com uplift zero no base, e o custo de oportunidade do holdout.
#
# **Canal explícito por cliente** (`canal`, `plano_contato`, `canal_alternativo`): P1 e P2 recebem o desafio por e-mail
# no dia 0 e 1 push de lembrete no dia 3 (teto de 1 push por semana); WhatsApp (≤ 1.500/mês) e ligação do CS
# (≤ 300/mês) ficam com os testes em R, porque nenhum dos dois foi testado.
# - **Pessimista** usa r = 2 × o clique [H]; r = 100% fica só no **estresse de caixa**, que não é cenário de lucro.
# - **Orçamento:** o braço cupom é dimensionado antes do sorteio para caber nos R$ 40 mil com resgate de 100%; é a
#   reserva do cupom que ocupa o orçamento, não os contatos.

# %%
ARQ_SCORE = CACHE / "score_30_09.parquet"
carteira, pnl_cen, estresse, uso, dano = None, None, None, None, None
if ARQ_SCORE.exists():
    score = pd.read_parquet(ARQ_SCORE)
    faltam = {"user_id", "publico", "p_churn", "persona", "zero_treino_2m", "dias_ate_renovacao",
              "canal_cobranca"} - set(score.columns)
    assert not faltam, f"score_30_09 sem as colunas {faltam}"
    carteira = pl.decidir(score, c)
    carteira.to_parquet(CACHE / "carteira_30_09.parquet", index=False)
    res_cart = pl.resumo(carteira, c)
    pnl_cen = {n: pl.pnl(carteira, score, pl.cenario(PREM, n)) for n in pl.CENARIOS}
    estresse = pl.estresse_caixa(carteira, c)
    estresse["lucro_realizado_brl"] = pl.reavaliar(carteira, score, pl.cenario(PREM, "base", resgate_r=c["resgate_estresse_caixa"]))
    reserva_cupom = float(carteira.loc[carteira.oferta.eq("cupom"), "custo_reservado_brl"].sum())
    uso = {"reservado_total_brl": res_cart["custo_reservado_brl"], "reserva_cupom_brl": reserva_cupom,
           "contatos_brl": estresse["contatos_brl"], "genai_brl": c["genai_mes"],
           "esperado_no_base_brl": res_cart["custo_esperado_brl"],
           "fracao_orcamento_reservada": res_cart["custo_reservado_brl"] / c["orcamento_crm_mes"],
           "fracao_orcamento_esperada_base": res_cart["custo_esperado_brl"] / c["orcamento_crm_mes"],
           "fracao_e1_efetiva": res_cart["fracao_e1_efetiva"],
           "canais": {"e-mail": {"usado": res_cart["email"], "teto": None,
                                 "custo_brl": res_cart["email"] * (c["custo_email"] + c["custo_push"])},
                      "push": {"usado": res_cart["push"], "teto_por_cliente_semana": c["teto_push_semana"],
                               "max_por_cliente": res_cart["push_max_por_cliente"]},
                      "whatsapp": {"usado": res_cart["whatsapp"], "teto": res_cart["teto_whatsapp"],
                                   "custo_brl": res_cart["whatsapp"] * c["custo_whatsapp"]},
                      "ligacao_cs": {"usado": res_cart["cs"], "teto": res_cart["teto_cs"],
                                     "custo_brl": res_cart["cs"] * c["custo_cs"]}},
           "leitura": "o orçamento aperta só pela reserva do braço cupom (resgate de 100%); os contatos da política "
                      "custam pouco e nunca são cortados; WhatsApp e CS ficam abaixo do teto por desenho dos testes"}
    print(json.dumps(res_cart, ensure_ascii=False, indent=1))
    print(json.dumps({"pnl": pnl_cen, "estresse": estresse, "uso": uso}, ensure_ascii=False, indent=1))
else:
    res_cart = {"status": "pendente: score_30_09.parquet ainda não existe"}
    print(res_cart["status"])

# %% [markdown]
# ### Dano evitado do "não perturbe": um só número, com a ponte
# 721 parados em 30/09 pela definição da S5 (`uso_mensal`) → parados por todas as origens (decisão 30) → fora do
# holdout → × efeito da campanha × margem de um ciclo → × (1 − religamento) → × φ_dano [H].

# %%
if carteira is not None:
    q = carteira[carteira.acao.eq("deixar quieto")]
    sq = score.set_index("user_id").loc[q.user_id]
    margem_ciclo = (sq["valor_mensal_brl"].astype(float).fillna(
        pd.Series(pl.receita_liquida_mensal(sq.plano, sq.canal_cobranca, c), index=sq.index)) - c["custo_servir_mes"]) * 12
    ef_d = c["uplift_anual_parado_qualquer"]
    bruto = float(ef_d * margem_ciclo.sum())
    com_rel = bruto * (1 - c["religamento_anual"])

    def _dano(ef, phi_d):
        return com_rel / ef_d * ef * phi_d

    fx = PREM["uplift_anual_parado_qualquer"]["faixa"]
    fd = PREM["persistencia_phi_dano"]["faixa"]
    dano = {
        "ponte_n": {"parados_S5_uso_mensal": R["campanha"]["n_P2_parado_30_09"],
                    "parados_todas_origens": int(((score.publico == "P2") & score.zero_treino_2m.astype(bool)).sum()),
                    "fora_do_holdout_deixar_quieto": int(len(q))},
        "efeito_campanha": ef_d, "efeito_fonte": "campanha.anual_ligado_parado_qualquer",
        "ponte_brl": {"efeito_x_margem_ciclo": bruto, "x_1_menos_religamento": com_rel,
                      "x_phi_dano_base": _dano(ef_d, c["persistencia_phi_dano"])},
        "dano_evitado_brl": _dano(ef_d, c["persistencia_phi_dano"]),
        "faixa_brl": {"baixa": _dano(fx["otimista"], fd["pessimista"]), "alta": _dano(fx["pessimista"], fd["otimista"])},
        "nota": "um só número de manchete; a S5 citava R$ por pessoa × 721 (uso_mensal). Faixa = IC do efeito × φ_dano [H]",
    }
    print(json.dumps(dano, ensure_ascii=False, indent=1))

# %% [markdown]
# ## (d) Sensibilidade do lucro da política
# Uma premissa por vez no extremo pessimista e otimista, as outras no base, com a decisão fixa; o alvo é o bloco
# "Política" do P&L (sem o custo do aprendizado). `modo_p` não é um cenário pessimista: aparece como a **alternativa**
# "p absoluto" (p só ordena), num único ponto.

# %%
if carteira is not None:
    alvo_cart, alvo_dec, onde = score, carteira, "carteira de 30/09"
else:
    alvo_cart = arena[["user_id", "publico", "persona", "zero_treino_2m", "dias_ate_renovacao",
                       "canal_cobranca"]].assign(p_churn=arena.p_lgbm_recal)
    alvo_dec, onde = pl.decidir(alvo_cart, c), "arena, 2.949 clientes sem peso"


def _lp(cc):
    return pl.pnl(alvo_dec, alvo_cart, cc)["lucro_politica_brl"]


base_lucro = _lp(c)
SENS = ["resgate_r", "persistencia_phi", "churn_pos_retencao_k", "custo_fadiga_contato", "uplift_mensal_desafio",
        "uplift_anual_ativo_desafio", "uplift_mensal_cupom", "uplift_whatsapp_R"]
sens = []
for k in SENS:
    sens.append({"premissa": k, "pessimista_brl": _lp(pl.cenario(PREM, "base", **{k: "pessimista"})), "base_brl": base_lucro,
                 "otimista_brl": _lp(pl.cenario(PREM, "base", **{k: "otimista"}))})
alt_abs = _lp(pl.cenario(PREM, "base", modo_p=PREM["modo_p"]["alternativa"]))
sens.append({"premissa": "modo_p", "pessimista_brl": alt_abs, "base_brl": base_lucro, "otimista_brl": alt_abs})
sens = pd.DataFrame(sens)
sens["amplitude_brl"] = (sens.otimista_brl - sens.pessimista_brl).abs().where(sens.premissa != "modo_p",
                                                                                (alt_abs - base_lucro).__abs__())
sens = sens.sort_values("amplitude_brl", ascending=False).reset_index(drop=True)

# p em nível × p só para ordenar, na curva da arena: lucro realizado com o uplift absoluto do estrato
c_abs = pl.cenario(PREM, "base", modo_p="absoluto")
real_abs = real.copy()
u_abs = np.where(arena.publico.eq("P1"), -c["uplift_mensal_desafio"], -c["uplift_anual_ativo_desafio"])
real_abs["lucro"] = np.where(ativo_a, u_abs * arena.V - custo_contato, real.lucro)
g_abs = pl.ganho_contato(arena.publico, arena.parado, np.full(len(arena), "desafio"), arena.p_lgbm_recal, arena.V, c_abs)
pico_abs = {"pi": _pico(pl.curva(np.lexsort((arena.user_id, -g_abs)), real_abs, w_a)),
            "risco": _pico(pl.curva(ord_risco, real_abs, w_a))}
print(onde, round(base_lucro))
sens.round(0), pico_abs

# %%
ds = sens.melt(id_vars=["premissa", "base_brl"], value_vars=["pessimista_brl", "otimista_brl"], var_name="lado",
               value_name="lucro")
ds = ds[~((ds.premissa == "modo_p") & (ds.lado == "otimista_brl"))]
# premissas que só mexem no custo do aprendizado (cupom, WhatsApp) têm amplitude zero aqui: ficam fora do gráfico
ds = ds[ds.premissa.isin(sens.loc[sens.amplitude_brl > 0, "premissa"])]
sens_graf = sens[sens.amplitude_brl > 0].reset_index(drop=True)
ROT = {"modo_p": "p absoluto (alternativa) [H]", "resgate_r": "Resgate do cupom r [H]", "persistencia_phi": "Persistência φ [H]",
       "churn_pos_retencao_k": "Churn após retido k [H]", "custo_fadiga_contato": "Custo de fadiga [H]",
       "uplift_mensal_desafio": "Uplift desafio mensal (IC)", "uplift_anual_ativo_desafio": "Uplift desafio anual ativo (IC)",
       "uplift_mensal_cupom": "Uplift cupom mensal (IC)", "uplift_whatsapp_R": "Uplift WhatsApp em R [H]"}
ds["Premissa"] = ds.premissa.map(ROT)
ds["lado"] = np.where(ds.premissa.eq("modo_p"), "Alternativa",
                      ds.lado.map({"pessimista_brl": "Pessimista", "otimista_brl": "Otimista"}))
ds["mil"] = ds.lucro / 1000
ds["base_mil"] = ds.base_brl / 1000
ordem_s = [ROT[k] for k in sens_graf.premissa]
ch_sens = alt.layer(
    alt.Chart(ds).mark_bar(height=16).encode(
        y=alt.Y("Premissa:N", sort=ordem_s, title=None),
        x=alt.X("base_mil:Q", title=f"Lucro da política (R$ mil, {onde})"), x2="mil:Q",
        color=alt.Color("lado:N", scale=alt.Scale(domain=["Pessimista", "Otimista", "Alternativa"],
                                                  range=[DATA["risco"], DATA["retencao"], DATA["valor"]]),
                        legend=alt.Legend(orient="top", title=None))),
    alt.Chart(pd.DataFrame({"x": [base_lucro / 1000]})).mark_rule(color=INK).encode(x="x:Q"),
).properties(width=560, height=300, title={
    "text": f"{ROT[sens_graf.premissa[0]]} e {ROT[sens_graf.premissa[1]][0].lower() + ROT[sens_graf.premissa[1]][1:]} são as premissas que mais mexem no lucro da política",
    "subtitle": ["Uma premissa por vez no extremo da faixa; decisão fixa no base; bloco Política (com GenAI de R$ 500/mês);",
                 "r, uplift do cupom e WhatsApp mexem só no custo do aprendizado.",
                 "Fonte: premissas.json; results.json (campanha, backtest)"]})
viz.save_svg(ch_sens, "12_sensibilidade")
ch_sens

# %% [markdown]
# ## Registro em results.json

# %%
def _cen(chave):
    return {n: (v[chave] if pnl_cen else None) for n, v in (pnl_cen or {}).items()} or None


viz.record("politica", {
    "premissas": "premissas.json (tools/gerar_premissas.py)",
    "regra": {"P1": "desafio (padrão, decisão 29 [H]); cupom só no braço B do E1 (80/20 por hash)",
              "P2 ativo": "desafio (decisão 28)", "P2 parado": "deixar quieto (zero atividade em todas as origens, decisão 30)",
              "R": "E3: ligação do CS × controle (50/50 por hash) nos 300 de maior valor com renovação em 60 dias, "
                   "separados antes do E2; E2: WhatsApp × controle (50/50 por hash) no restante (uplift zero no base)",
              "canal": "P1/P2: e-mail no dia 0 + 1 push no dia 3; R: WhatsApp (E2) ou ligação do CS (E3)",
              "holdout": "10% permanente, por hash",
              "ganho": "p × uplift relativo do estrato × valor − custo de canal − custo de fadiga [H] (p em nível, decisão 42 [H])",
              "corte": "pico da curva de lucro esperado (ganho marginal > 0)",
              "orcamento": "o braço cupom é dimensionado antes do sorteio (resgate de 100%); excedente por hash volta ao "
                           "desafio; ninguém da política fica sem contato por orçamento",
              "persona": "só briefing de tom; sem efeito no ganho"},
    "valor_medio_retencao_brl": v_med.to_dict(),
    "uplift_relativo": ur,
    "break_even": be,
    "curva_arena": {"n": int(len(arena)), "peso": "peso_ipw", "populacao_ponderada": float(w_a.sum()),
                    "picos": picos, "lucro_politicas": lucro_politicas,
                    "siegel": "destinos implícitos pelas premissas (não observados por pessoa)",
                    "siegel_risco_ate_pico": siegel_risco_pico, "siegel_contatar_todos": siegel_total,
                    "risco_P2_parado_x_ativo": risco_p2, "figura": "outputs/figures/12_curva_lucro_politicas.svg"},
    "onde_o_modelo_paga": {**onde_paga, "fadiga": fad.to_dict(orient="records"),
                           "leitura": "no pico, o ganho vem do estrato; o modelo paga quando o contato é escasso ou "
                                      "quando a fadiga encurta a fila",
                           "figura_fadiga": "outputs/figures/12_fadiga_corte.svg"},
    "torneio_lucro": {"n": int(len(am)), "peso": "peso_ipw × peso_amostra", "bootstrap_B": B,
                      "fracao_contato_escasso": FR, "custo_inferencia": "brl_por_dia_base × dias_mes",
                      "placar": {m: r.to_dict() for m, r in placar.iterrows()},
                      "vencedor_escasso": vencedor, "lgbm_vence_todos_ic": bool(ic_lgbm_vence),
                      "figura": "outputs/figures/12_lucro_motores.svg"},
    "carteira_30_09": {"resumo": res_cart,
                       "lucro_politica_cenarios_brl": _cen("lucro_politica_brl"),
                       "custo_aprendizado_brl": _cen("custo_aprendizado_brl"),
                       "lucro_realizado_cenarios_brl": _cen("lucro_realizado_brl"),
                       "lucro_cenarios_brl": _cen("lucro_realizado_brl"),
                       "estresse_caixa_brl": estresse, "uso_orcamento": uso,
                       "nota_cenarios": "pessimista: r = 2 × clique [H], φ, k, fadiga e uplift no extremo; r = 100% só no "
                                        "estresse de caixa; lucro_cenarios_brl = lucro realizado (compatibilidade)",
                       "arquivo": "outputs/cache/carteira_30_09.parquet" if carteira is not None else None},
    "dano_evitado": dano,
    "sensibilidade": {"onde": onde, "alvo": "lucro da política", "lucro_base_brl": base_lucro,
                      "tabela": sens.to_dict(orient="records"),
                      "pico_arena_p_absoluto": pico_abs, "figura": "outputs/figures/12_sensibilidade.svg"},
})
# chaves antigas substituídas
_p = viz.RES / "politica.json"
_d = json.loads(_p.read_text(encoding="utf-8"))
_d.pop("break_even_r", None)
if dano:  # o app lê resumo.dano_evitado_brl: mesmo número da manchete (politica.dano_evitado)
    _d["carteira_30_09"]["resumo"]["dano_evitado_brl"] = dano["dano_evitado_brl"]
_p.write_text(json.dumps(_d, ensure_ascii=False, indent=2), encoding="utf-8")
viz.merge_results()
"ok"

# %% [markdown]
# ## (e) Matriz de confusão e trade-off precisão × recall, justificado em R$ (revisão do Grupo 13, S10)
# Mesma arena (controle de 31/07, peso IPW) e mesmo score dos pontos de operação do notebook 08 (`p_lgbm`): a fila é
# única (P1 + P2), do maior p̂ para o menor. Para cada tamanho de fila (300 = teto do CS, 1.500 = teto do WhatsApp,
# 3.000 = e-mail + push a ~1/4 da coorte) e cada canal:
# - **VP** (sai e foi contatado): vale, em média, uplift relativo do estrato × valor de reter (LTV de 12 meses) [H];
# - **FP** (ficaria e foi contatado): custa o canal + a fadiga [H]; no P2 parado, ainda há o dano do "não perturbe";
# - **FN** (sai sem contato): perde o LTV de 12 meses; o que a política deixa de capturar é uplift × LTV.
# Lucro esperado da fila = benefício dos VP − dano nos parados contatados − tamanho da fila × custo por contato.
# Precisão de break-even = custo por contato ÷ valor médio de um VP: abaixo dela, o canal perde dinheiro.

# %%
from vitaliza import modelo as M

y_a = arena.rotulo.to_numpy().astype(bool)
p_a = arena.p_lgbm.to_numpy()
V_a = arena.V.to_numpy()
ativo_a = ~(arena.publico.eq("P2") & arena.parado).to_numpy()
u_a = np.where(arena.publico.eq("P1"), ur["uplift_mensal_desafio"], ur["uplift_anual_ativo_desafio"])
bruto_a = (real.lucro + custo_contato).to_numpy()  # benefício (VP) ou dano (parado), antes do custo do contato
CANAIS_FILA = {"email_push": ("e-mail + push", c["custo_email"] + c["custo_push"]),
               "whatsapp": ("WhatsApp", c["custo_whatsapp"]), "ligacao_cs": ("ligação do CS", c["custo_cs"])}


def _fila(kk):
    sel = M._top_k_mask(p_a, w_a, kk)
    cf = M.confusao(y_a, sel, w_a)
    n_sel = float(w_a[sel].sum())
    v_vp = float((u_a * V_a * w_a)[sel & y_a & ativo_a].sum() / max(w_a[sel & y_a].sum(), 1e-9))
    out = {**cf, "k_populacao": n_sel, "frac_populacao": n_sel / w_a.sum(), "limiar_p": float(p_a[sel].min()),
           "beneficio_brl": float((bruto_a * w_a)[sel].sum()),
           "valor_medio_vp_brl": v_vp,
           "ltv_fn_brl": float((V_a * w_a)[~sel & y_a].sum()),
           "ganho_nao_capturado_fn_brl": float((u_a * V_a * w_a)[~sel & y_a & ativo_a].sum()),
           "por_canal": {}}
    for ch, (nome, cc) in CANAIS_FILA.items():
        cu = cc + c["custo_fadiga_contato"]
        out["por_canal"][ch] = {"nome": nome, "custo_contato_brl": cu, "custo_fp_brl": cf["fp"] * cu,
                                "custo_fila_brl": n_sel * cu, "lucro_brl": out["beneficio_brl"] - n_sel * cu,
                                "precisao_break_even": cu / v_vp if v_vp > 0 else None}
    return out


FILAS = {"300": 300, "1500": 1500, "3000": 3000}
tof_pontos = {k: _fila(v) for k, v in FILAS.items()}
curva_pr = []
for f in np.unique(np.r_[np.linspace(0.01, 0.1, 10), np.linspace(0.12, 1.0, 45), [v / w_a.sum() for v in FILAS.values()]]):
    d = _fila(f * w_a.sum())
    curva_pr.append({"frac": float(f), "k_populacao": d["k_populacao"], "precisao": d["precisao"], "recall": d["recall"],
                     "limiar_p": d["limiar_p"], **{f"lucro_{ch}_brl": d["por_canal"][ch]["lucro_brl"] for ch in CANAIS_FILA}})
cpr = pd.DataFrame(curva_pr)
i_pico = cpr.lucro_email_push_brl.idxmax()
escolhido = {"canal": "email_push", "frac": float(cpr.frac[i_pico]), "k_populacao": float(cpr.k_populacao[i_pico]),
             "precisao": float(cpr.precisao[i_pico]), "recall": float(cpr.recall[i_pico]),
             "lucro_brl": float(cpr.lucro_email_push_brl[i_pico]),
             "regra": "e-mail + push até o pico do lucro esperado: contato barato favorece o recall; WhatsApp e CS só "
                      "onde a precisão passa do break-even (no P1/P2, o CS não passa; por isso fica no R, como teste E3)"}
escolhido["ponto"] = _fila(escolhido["k_populacao"])
tof = {"fonte": "notebooks/12_regra_pi.py (e): arena_teste.parquet (p_lgbm, peso_ipw), premissas base",
       "populacao": float(w_a.sum()), "fadiga_brl": c["custo_fadiga_contato"],
       "valor_vp": "uplift relativo do estrato (desafio) × valor de reter, média ponderada dos VP ativos [H]",
       "pontos": tof_pontos, "curva": curva_pr, "escolhido": escolhido,
       "conferencia_08": {k: {"vp_08": R["backtest"]["pontos_operacao"]["total"][f"top_{k}_{'cs' if k == '300' else 'whatsapp'}"]["vp"],
                              "vp_aqui": tof_pontos[k]["vp"]} for k in ["300", "1500"]},
       "figura": "outputs/figures/12_precisao_recall.svg"}
pd.DataFrame({k: {"VP": v["vp"], "FP": v["fp"], "FN": v["fn"], "precisão": v["precisao"], "recall": v["recall"],
                  **{f"lucro {x['nome']}": x["lucro_brl"] for x in v["por_canal"].values()},
                  **{f"break-even {x['nome']}": x["precisao_break_even"] for x in v["por_canal"].values()}}
              for k, v in tof_pontos.items()}).round(3)

# %%
ROT = {"300": "Top 300 · CS", "1500": "Top 1.500 · WhatsApp", "3000": "Top 3.000 · e-mail + push"}
dpts = pd.DataFrame([{"ponto": ROT[k], "recall": v["recall"], "precisao": v["precisao"]} for k, v in tof_pontos.items()]
                    + [{"ponto": "Pico do lucro · e-mail + push", "recall": escolhido["recall"], "precisao": escolhido["precisao"]}])
be_pr = pd.DataFrame([{"canal": f"break-even {v['nome']}", "y": v["precisao_break_even"]}
                   for ch, v in tof_pontos["1500"]["por_canal"].items() if ch != "email_push"])
linha_pr = alt.Chart(cpr).mark_line(strokeWidth=2.5, color=DATA["valor"]).encode(
    x=alt.X("recall:Q", title="Recall: % de quem sai que entra na fila", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
    y=alt.Y("precisao:Q", title="Precisão: % da fila que sairia", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 0.8])))
pts_pr = alt.Chart(dpts).mark_point(size=90, filled=True, color=INK).encode(x="recall:Q", y="precisao:Q")
txt_pr = alt.Chart(dpts[dpts.recall < 0.8]).mark_text(align="left", dx=8, dy=-8, fontSize=12, fontWeight=600, color=INK).encode(
    x="recall:Q", y="precisao:Q", text="ponto:N")
txt_pr2 = alt.Chart(dpts[dpts.recall >= 0.8]).mark_text(align="right", dx=-4, dy=-12, fontSize=12, fontWeight=600, color=INK).encode(
    x="recall:Q", y="precisao:Q", text="ponto:N")
r_be = alt.Chart(be_pr).mark_rule(strokeDash=[5, 4], color=DATA["risco"]).encode(y="y:Q")
t_be = alt.Chart(be_pr.assign(x=0.5)).mark_text(align="center", dy=-7, fontSize=12, color=DATA["risco"]).encode(
    x="x:Q", y="y:Q", text="canal:N")
ch_pr = alt.layer(linha_pr, r_be, t_be, pts_pr, txt_pr, txt_pr2).properties(width=620, height=260, title={
    "text": "Precisão × recall: o canal caro pede precisão; o barato, recall",
    "subtitle": ["Fila única P1 + P2 por p̂; linhas tracejadas = precisão mínima para o canal pagar o contato [H]",
                 "Fonte: outputs/cache/arena_teste.parquet (controle de 31/07, IPW); premissas.json (base)"]})
viz.save_svg(ch_pr, "12_precisao_recall")
viz.record("politica", {"trade_off_fila": tof})
viz.merge_results()
ch_pr
