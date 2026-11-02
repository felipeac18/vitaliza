# %% [markdown]
# # 15 · ROI da regra π: valor de uma onda, fluxo de caixa, payback e bootstrap de P(lucro > 0)
#
# **Pergunta:** com a carteira de 30/09 já decidida pela π (notebook 12), qual a chance de o disparo dar lucro em
# cada cenário, dado o que a campanha mediu e o que é premissa [H]?
#
# - **Mesma conta do notebook 12, em forma agregada** (`src/vitaliza/roi.py`): o ganho é linear em p e no valor de
#   retenção, que só depende de plano e canal. A carteira cabe em ~160 grupos (bloco × plano × canal × mês da
#   renovação) com n e Σp, incluindo os elegíveis do holdout. É essa tabela que o Excel (`tools/gerar_excel.py`) usa
#   com fórmulas vivas.
# - **P&L em dois blocos** (`politica.pnl`): **política** (desafio em todo elegível − GenAI) − **custo do aprendizado**
#   (E1 cupom, E2 WhatsApp, E3 ligação do CS, holdout) = **valor de uma onda** (lucro realizado). O ganho desconta a
#   fadiga [H]. O dano evitado por deixar quieto o P2 parado sai à parte (não entra no lucro).
# - **Fluxo em regime de caixa:** o anual retido só paga na renovação (`dias_ate_renovacao`); o payback sai daí.
# - **Decisão fixa, mundo muda:** como em `politica.pnl`, as decisões são as do cenário base.
# - **Bootstrap (10 mil simulações por cenário):**
#   - Uplifts da campanha reamostrados pelo IC95% (Wald). Cada taxa (tratado e controle) é sorteada de uma normal
#     com o erro-padrão binomial, o que reproduz exatamente o IC da diferença. O desafio e o cupom do mensal dividem
#     o mesmo grupo controle, e a correlação entre eles fica preservada.
#   - **Pessimista, base, otimista:** as premissas [H] (φ, k, r, modo de p, fadiga, uplifts do WhatsApp e do CS) ficam fixas no valor
#     do cenário; só a incerteza de amostragem da campanha varia.
#   - **Integrado:** as premissas [H] também são sorteadas dentro da faixa do `premissas.json`, com distribuição
#     triangular (mínimo, moda = base, máximo); o modo de p é absoluto em 50% das simulações [H].
# - Taxas de controle, preços, taxas de canal, custos e o religamento do anual ficam fixos (enunciado ou medidos).

# %%
import sys; sys.path.insert(0, "../src")
import json
import altair as alt
import numpy as np
import pandas as pd
from vitaliza import io, politica as pl, roi, viz
from vitaliza.viz import DATA, INK, MUTED

CACHE = io.REPO / "outputs" / "cache"
SEMENTE, B = 42, 10_000
PREM = pl.carregar_premissas()
R = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
CAMP, POL = R["campanha"], R["politica"]

carteira = pd.read_parquet(CACHE / "carteira_30_09.parquet")
score = pd.read_parquet(CACHE / "score_30_09.parquet")
g = roi.agregar_carteira(carteira, score)
g

# %% [markdown]
# ## A forma agregada reproduz o notebook 12
# Política, custo do aprendizado e valor da onda pela tabela de grupos × `politica.pnl` na carteira inteira ×
# `results.json: politica`; e a sensibilidade do notebook 12 (alvo: lucro da política).

# %%
CEN = {n: pl.cenario(PREM, n) for n in pl.CENARIOS}
CART = POL["carteira_30_09"]
pn_roi = {n: roi.pnl(g, c) for n, c in CEN.items()}
pn_pol = {n: pl.pnl(carteira, score, c) for n, c in CEN.items()}
confere = pd.DataFrame({
    "politica_roi": {n: v["lucro_politica_brl"] for n, v in pn_roi.items()},
    "politica_results": CART["lucro_politica_cenarios_brl"],
    "aprendizado_roi": {n: v["custo_aprendizado_brl"]["total"] for n, v in pn_roi.items()},
    "aprendizado_results": {n: v["total"] for n, v in CART["custo_aprendizado_brl"].items()},
    "onda_roi": {n: v["lucro_realizado_brl"] for n, v in pn_roi.items()},
    "onda_pnl_carteira": {n: v["lucro_realizado_brl"] for n, v in pn_pol.items()},
    "onda_results": CART["lucro_realizado_cenarios_brl"],
})
assert np.allclose(confere.onda_roi, confere.onda_pnl_carteira, atol=0.01)
for a, b in [("politica_roi", "politica_results"), ("aprendizado_roi", "aprendizado_results"), ("onda_roi", "onda_results")]:
    assert np.allclose(confere[a], confere[b], atol=1.0), a
for n in CEN:
    for k, v in CART["custo_aprendizado_brl"][n].items():
        assert abs(pn_roi[n]["custo_aprendizado_brl"][k] - v) < 1.0, (n, k)
dano = {n: roi.dano_evitado(g, c) for n, c in CEN.items()}
assert abs(dano["base"] - POL["dano_evitado"]["dano_evitado_brl"]) < 1.0
alvo = "lucro_politica_brl" if "política" in POL["sensibilidade"].get("alvo", "") else "lucro_realizado_brl"
sens = pd.DataFrame(POL["sensibilidade"]["tabela"])
sens["roi_pess"] = [roi.pnl(g, pl.cenario(PREM, "base", **{k: "pessimista"}))[alvo] for k in sens.premissa]
sens["roi_otim"] = [roi.pnl(g, pl.cenario(PREM, "base", **{k: "otimista"}))[alvo] for k in sens.premissa]
assert np.allclose(sens.roi_pess, sens.pessimista_brl, atol=1.0) and np.allclose(sens.roi_otim, sens.otimista_brl, atol=1.0)
confere.round(0)

# %% [markdown]
# ## Valor da onda por fila, fluxo de caixa e payback
# Regime de **caixa** (não competência): mensal retido paga todo mês e decai a (1 − k); anual retido paga a anuidade
# líquida no mês da renovação e custa o servir nos 12 meses seguintes; cupom em 3 parcelas; contato, WhatsApp e GenAI
# no mês 1 (a fadiga é custo econômico, lançada no mês 1). O caixa vai até o mês 23; a soma é o valor da onda.

# %%
pl_fila = {n: roi.por_linha(g, c) for n, c in CEN.items()}
pl_mes = {n: roi.pl_mensal(g, c) for n, c in CEN.items()}
paybacks = {n: roi.payback(g, c) for n, c in CEN.items()}
caixa12 = {n: roi.caixa_12m(g, c) for n, c in CEN.items()}
assert all(abs(pl_mes[n].caixa.sum() - roi.lucro(g, c)) < 0.01 for n, c in CEN.items())
print(paybacks, {n: round(v) for n, v in caixa12.items()})
pl_fila["base"].round(0)

# %% [markdown]
# ## Bootstrap de P(lucro > 0)
# Conta vetorizada sobre os agregados (Σ n × margem e Σ p × margem por bloco), conferida contra `roi.lucro` no ponto.

# %%
cb = CEN["base"]
marg = pl.receita_liquida_mensal(g.plano, g.canal, cb) - cb["custo_servir_mes"]
A = {b: float((g.soma_p * marg)[g.bloco.eq(b)].sum()) for b in roi.BLOCOS}   # Σ p × margem
N = {b: float((g.n * marg)[g.bloco.eq(b)].sum()) for b in roi.BLOCOS}        # Σ n × margem
n_ = {b: int(g.n[g.bloco.eq(b)].sum()) for b in roi.BLOCOS}                  # clientes


def lucro_vet(phi, k, r, nivel, ef_d, pc_m, ef_c, ef_a, pc_a, u_wa, u_cs, fad, c=cb):
    """(lucro da política, valor da onda), vetorizado. ef_* = efeito absoluto; pc_* = taxa do controle."""
    H = int(c["horizonte_meses"])
    M = np.where(k > 0, (1 - (1 - k) ** H) / np.where(k > 0, k, 1), H)
    fm, fa = phi * M, phi * (1 - c["religamento_anual"]) * min(H, 12)

    def b(blocos, ef, pc, f):
        return f * np.where(nivel, -ef / pc * sum(A[x] for x in blocos), -ef * sum(N[x] for x in blocos))

    pe = c["custo_push"] + c["custo_email"] + fad
    pol = (b(["P1d", "P1c", "P1h"], ef_d, pc_m, fm) + b(["P2", "P2h"], ef_a, pc_a, fa)
           - sum(n_[x] for x in ["P1d", "P1c", "P1h", "P2", "P2h"]) * pe - c["genai_mes"])
    onda = (b(["P1d"], ef_d, pc_m, fm) + b(["P1c"], ef_c, pc_m, fm) + b(["P2"], ef_a, pc_a, fa)
            + u_wa * (fm * N["Rm"] + fa * N["Ra"]) + u_cs * (fm * N["Cm"] + fa * N["Ca"])
            - (n_["P1d"] + n_["P1c"] + n_["P2"]) * pe - n_["P1c"] * r * c["custo_cupom_mensal"]
            - (n_["Rm"] + n_["Ra"]) * (c["custo_whatsapp"] + fad) - (n_["Cm"] + n_["Ca"]) * (c["custo_cs"] + fad)
            - c["genai_mes"])
    return pol, onda


def _args(c):
    return dict(phi=c["persistencia_phi"], k=c["churn_pos_retencao_k"], r=c["resgate_r"], nivel=c["modo_p"] == "nivel",
                ef_d=c["uplift_mensal_desafio"], pc_m=c["uplift_mensal_desafio__controle"],
                ef_c=c["uplift_mensal_cupom"], ef_a=c["uplift_anual_ativo_desafio"],
                pc_a=c["uplift_anual_ativo_desafio__controle"], u_wa=c["uplift_whatsapp_R"], u_cs=c["uplift_cs"],
                fad=c["custo_fadiga_contato"])


for n, c in CEN.items():
    pol, tot = lucro_vet(**_args(c))
    assert abs(float(tot) - pn_roi[n]["lucro_realizado_brl"]) < 0.01, n
    assert abs(float(pol) - pn_roi[n]["lucro_politica_brl"]) < 0.01, n
assert CAMP["mensal_desafio"]["p_c"] == CAMP["mensal_cupom"]["p_c"]  # mesmo controle no mensal

# %%
rng = np.random.default_rng(SEMENTE)


def _taxa(p, n, size):
    return rng.normal(p, np.sqrt(p * (1 - p) / n), size)


def sortear_uplifts(c, size):
    """Efeitos da campanha em torno do valor do cenário, com o erro-padrão do IC da campanha."""
    md, mc, aa = CAMP["mensal_desafio"], CAMP["mensal_cupom"], CAMP["anual_ligado_ativo_desafio"]
    pc_m, pc_a = _taxa(md["p_c"], md["n_c"], size), _taxa(aa["p_c"], aa["n_c"], size)
    # tratado sorteado em torno de controle + efeito do cenário (no base, o efeito medido)
    ef_d = _taxa(md["p_c"] + c["uplift_mensal_desafio"], md["n_t"], size) - pc_m
    ef_c = _taxa(mc["p_c"] + c["uplift_mensal_cupom"], mc["n_t"], size) - pc_m
    ef_a = _taxa(aa["p_c"] + c["uplift_anual_ativo_desafio"], aa["n_t"], size) - pc_a
    return dict(ef_d=ef_d, pc_m=pc_m, ef_c=ef_c, ef_a=ef_a, pc_a=pc_a)


def tri(chave, size):
    f = PREM[chave]["faixa"]
    lo, hi = min(f.values()), max(f.values())
    return rng.triangular(lo, f["base"], hi, size) if hi > lo else np.full(size, f["base"])


sims, sims_pol = {}, {}
for n, c in CEN.items():
    # uplift sorteado em torno do valor CENTRAL medido: o cenário muda só as premissas [H]
    a = _args(c)
    a.update(sortear_uplifts(CEN["base"], B))
    sims_pol[n], sims[n] = lucro_vet(**a)
a = dict(phi=tri("persistencia_phi", B), k=tri("churn_pos_retencao_k", B), r=tri("resgate_r", B),
         nivel=rng.random(B) >= 0.5, u_wa=tri("uplift_whatsapp_R", B), u_cs=tri("uplift_cs", B),
         fad=tri("custo_fadiga_contato", B),
         **sortear_uplifts(CEN["base"], B))
sims_pol["integrado"], sims["integrado"] = lucro_vet(**a)

boot = pd.DataFrame({n: {"p_politica_pos": float(np.mean(sims_pol[n] > 0)), "p_lucro_pos": float(np.mean(s > 0)),
                         "media_politica_brl": float(sims_pol[n].mean()), "media_brl": float(s.mean()),
                         "p05_politica_brl": float(np.percentile(sims_pol[n], 5)),
                         "p95_politica_brl": float(np.percentile(sims_pol[n], 95)),
                         "p05_brl": float(np.percentile(s, 5)), "p50_brl": float(np.percentile(s, 50)),
                         "p95_brl": float(np.percentile(s, 95)),
                         "lucro_ponto_brl": float(roi.lucro(g, CEN[n])) if n in CEN else None,
                         "politica_ponto_brl": pn_roi[n]["lucro_politica_brl"] if n in CEN else None}
                     for n, s in sims.items()}).T
# IC do efeito reproduzido pelo sorteio (confere a reamostragem contra a campanha)
u = sortear_uplifts(CEN["base"], 200_000)
ic_sim = {k: np.percentile(u[k], [2.5, 97.5]).tolist() for k in ["ef_d", "ef_c", "ef_a"]}
ic_camp = {"ef_d": [CAMP["mensal_desafio"]["ic_lo"], CAMP["mensal_desafio"]["ic_hi"]],
           "ef_c": [CAMP["mensal_cupom"]["ic_lo"], CAMP["mensal_cupom"]["ic_hi"]],
           "ef_a": [CAMP["anual_ligado_ativo_desafio"]["ic_lo"], CAMP["anual_ligado_ativo_desafio"]["ic_hi"]]}
assert all(np.allclose(ic_sim[k], ic_camp[k], atol=0.002) for k in ic_sim)
boot.round(3)

# %% [markdown]
# **Como ler.** Cada cenário fixa as premissas [H] (φ, k, r, modo de p, fadiga, uplift do WhatsApp) e deixa variar só a
# incerteza de amostragem da campanha: P(lucro > 0) mede se o IC da campanha basta para garantir o sinal naquele mundo.
# O integrado é a pergunta "quanto acreditar no base", com todas as [H] soltas ao mesmo tempo. A política é o que a π
# faz por padrão; o custo do aprendizado (E1, E2, E3, holdout) é o preço de medir o que ainda não foi testado.
# **Ponto × faixa:** o ponto do pessimista/otimista põe os uplifts na borda do IC95%; o bootstrap sorteia em torno do
# centro. Por isso o ponto cai fora da faixa P5–P95 simulada nesses dois cenários (nota gravada em `roi`).

# %%
NOME = {"pessimista": "Pessimista", "base": "Base", "otimista": "Otimista", "integrado": "Integrado ([H] sorteadas)"}
COR = {"Pessimista": DATA["risco"], "Base": DATA["valor"], "Otimista": DATA["retencao"],
       "Integrado ([H] sorteadas)": DATA["neutro"]}
lim = [float(np.floor(min(s.min() for s in sims.values()) / 10_000) * 10), float(np.ceil(max(s.max() for s in sims.values()) / 10_000) * 10)]
paineis = []
for i, (n, s) in enumerate(sims.items()):
    cont, bordas = np.histogram(s / 1000, bins=60, range=lim)
    h = pd.DataFrame({"de": bordas[:-1], "ate": bordas[1:], "n": cont})
    ultimo = i == len(sims) - 1
    paineis.append(alt.layer(
        alt.Chart(h).mark_bar(color=COR[NOME[n]], opacity=0.9).encode(
            x=alt.X("de:Q", scale=alt.Scale(domain=lim),
                    title="Valor de uma onda: política − custo do aprendizado (R$ mil)" if ultimo else None,
                    axis=alt.Axis(labels=ultimo)), x2="ate:Q", y=alt.Y("n:Q", title=None)),
        alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK, strokeDash=[4, 3]).encode(x="x:Q"),
    ).properties(width=560, height=80, title={
        "text": (f"{NOME[n]} · P(valor da onda > 0) = {viz.pct(boot.loc[n, 'p_lucro_pos'])} · "
                 f"P(política > 0) = {viz.pct(boot.loc[n, 'p_politica_pos'])}"), "fontSize": 13}))
ch = alt.vconcat(*paineis, spacing=8).properties(title={
    "text": (f"Uma onda da π dá lucro em {viz.pct(boot.loc['base', 'p_lucro_pos'], 0)} das simulações no base "
             f"e em {viz.pct(boot.loc['pessimista', 'p_lucro_pos'], 0)} no pessimista"),
    "subtitle": [f"{B:,} simulações por cenário; uplifts pelo IC95% da campanha; decisão fixa no base; inclui a GenAI".replace(",", "."),
                 "Fonte: carteira_30_09.parquet; premissas.json; results.json (campanha, politica)"]})
viz.save_svg(ch, "15_roi_bootstrap")
ch

# %% [markdown]
# ## Registro em results.json

# %%
(viz.RES / "roi.json").unlink(missing_ok=True)  # seção regravada inteira: sem chaves velhas
viz.record("roi", {
    "metodo": {"conta": "src/vitaliza/roi.py (agregado de politica.pnl: bloco × plano × canal × mês da renovação)",
               "decisao": "fixa no base (carteira_30_09); o cenário muda o mundo",
               "rotulo": "valor de uma onda = lucro da política − custo do aprendizado (E1, E2, holdout) = lucro "
                         "realizado; soma de todo o caixa da onda",
               "regime_fluxo": "caixa: mensal retido decai (1 − k) ao mês; anual retido paga a anuidade líquida no mês "
                               "da renovação (dias_ate_renovacao) e custa o servir nos 12 meses seguintes; cupom em 3 "
                               "parcelas; contato, WhatsApp, fadiga e GenAI no mês 1; mês 1 = outubro de 2026",
               "bootstrap": "uplifts por taxa (tratado e controle) ~ normal com erro-padrão binomial (reproduz o IC95% "
                            "Wald da campanha); cenários com [H] fixas; integrado com [H] triangulares na faixa e "
                            "modo de p absoluto em 50% [H]",
               "B": B, "semente": SEMENTE},
    "carteira_agregada": g.to_dict(orient="records"),
    "lucro_cenarios_brl": confere.onda_roi.to_dict(),
    "valor_onda_cenarios_brl": confere.onda_roi.to_dict(),
    "lucro_politica_cenarios_brl": confere.politica_roi.to_dict(),
    "custo_aprendizado_cenarios_brl": {n: v["custo_aprendizado_brl"] for n, v in pn_roi.items()},
    "caixa_12m_brl": caixa12,
    "p_lucro_positivo": {n: float(boot.loc[n, "p_lucro_pos"]) for n in boot.index},
    "p_lucro_positivo_politica": {n: float(boot.loc[n, "p_politica_pos"]) for n in boot.index},
    "faixa_simulada_brl": {n: {"onda": {"media": float(boot.loc[n, "media_brl"]), "p05": float(boot.loc[n, "p05_brl"]),
                                        "p95": float(boot.loc[n, "p95_brl"]), "ponto_cenario": boot.loc[n, "lucro_ponto_brl"]},
                               "politica": {"media": float(boot.loc[n, "media_politica_brl"]),
                                            "p05": float(boot.loc[n, "p05_politica_brl"]),
                                            "p95": float(boot.loc[n, "p95_politica_brl"]),
                                            "ponto_cenario": boot.loc[n, "politica_ponto_brl"]}}
                           for n in boot.index},
    "nota_ponto_fora_da_faixa": ("Por que o ponto do pessimista e do otimista cai fora da faixa P5–P95 simulada: o ponto "
                                 "do cenário põe os uplifts da campanha na BORDA do IC95% (premissas.json, faixa), junto "
                                 "com as [H] no extremo; o bootstrap fixa só as [H] do cenário e sorteia os uplifts em "
                                 "torno do CENTRO medido. A chance de os três uplifts caírem juntos na borda é muito "
                                 "menor que 5%, então o ponto fica além do P5 (pessimista) ou do P95 (otimista). No base, "
                                 "ponto e mediana coincidem."),
    "dano_evitado_brl": dano,
    "nota_p_lucro_positivo": "p_lucro_positivo = P(valor da onda > 0); p_lucro_positivo_politica = P(lucro da "
                             "política > 0); chaves pessimista, base, otimista e integrado",
    "por_linha": {n: d.to_dict(orient="records") for n, d in pl_fila.items()},
    "fluxo_caixa_mensal": {n: d.to_dict(orient="list") for n, d in pl_mes.items()},
    "payback_meses": paybacks,
    "bootstrap": boot.to_dict(orient="index"),
    "ic_uplift_simulado_vs_campanha": {"simulado": ic_sim, "campanha": ic_camp},
    "excel": "reports/s10/Vitaliza_ROI_S10.xlsx (tools/gerar_excel.py)",
    "figura": "outputs/figures/15_roi_bootstrap.svg",
})
viz.merge_results()
"ok"
