# %% [markdown]
# # 03 · Churn mensal e diagnóstico de 2026
#
# Objetivo 1 do case: por que o churn subiu em 2026. Este notebook (i) reconstrói a série mensal de churn
# total, por plano e por canal de cobrança; (ii) separa perdas voluntárias de falhas de pagamento;
# (iii) estima o efeito do reajuste do mensal (01/03/2026) por diferença em diferenças (DiD), mensal × anual;
# (iv) cruza outros suspeitos (tempo de casa, canal de aquisição, uso no mês anterior); (v) descreve a pesquisa
# de saída com o aviso de viés de seleção.
#
# **Regra de churn** (bate com o enunciado): perdas no mês ÷ ativos no início do mês; ativo em D = `inicio < D ≤ data_fim`;
# contas internas fora. **Linguagem:** cruzamento aponta suspeito, não prova causa. O DiD é evidência mais forte,
# mas depende de premissas declaradas na seção 3.

# %%
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt
import statsmodels.formula.api as smf

from vitaliza import io, asof, viz
from vitaliza.viz import DATA, pct

pd.set_option("display.width", 160)
MESES = pd.period_range("2025-01", "2026-09", freq="M")
REAJUSTE, PESQUISA, CAMPANHA = pd.Timestamp("2026-03-01"), pd.Timestamp("2026-06-01"), pd.Timestamp("2026-08-10")
W = 720

# %% [markdown]
# ## 0. Painel assinatura-mês
# Uma linha por assinatura ativa no início de cada mês de jan/25 a set/26, com plano, canal, saída no mês e motivo,
# estado da renovação automática no início do mês (reconstruído dos eventos, sem olhar o futuro), se desligou a
# renovação no mês, tempo de casa, se o anual faz aniversário (renovação) no mês e as atividades do mês anterior.

# %%
a = io.assinaturas()
e = io.eventos()
uso = io.uso_mensal()
uso_key = uso.set_index(["user_id", "mes"])["atividades"]
desl = e[e["evento"] == "renovacao_automatica_desligada"][["user_id", "data_hora"]]

rows = []
for m in MESES:
    D, N = m.start_time, (m + 1).start_time
    s = asof.status_em(D)
    s["mes"] = m
    s["perdeu"] = (s["data_fim"].notna() & (s["data_fim"] < N)).astype(int)
    s["motivo"] = s["motivo_fim"].where(s["perdeu"] == 1)
    du = set(desl.loc[(desl["data_hora"] >= D) & (desl["data_hora"] < N), "user_id"])
    s["desligou"] = s["user_id"].isin(du).astype(int)
    s["aniv_mes"] = (s["plano"].eq("anual") & (s["inicio"].dt.month == m.month)).astype(int)
    idx = pd.MultiIndex.from_arrays([s["user_id"], pd.PeriodIndex([m - 1] * len(s), freq="M")])
    s["ativ_mes_ant"] = uso_key.reindex(idx).to_numpy()
    rows.append(s[["assinatura_id", "user_id", "mes", "plano", "canal_cobranca", "canal_aquisicao", "inicio",
                   "renovacao_ligada", "perdeu", "motivo", "desligou", "aniv_mes", "tempo_casa_meses", "ativ_mes_ant"]])
P = pd.concat(rows, ignore_index=True)
P["ano"] = P["mes"].dt.year
P["mensal"] = P["plano"].eq("mensal").astype(int)
P["post"] = (P["mes"] >= pd.Period("2026-03", "M")).astype(int)
print(P.shape, "linhas assinatura-mês")
print("atividades do mês anterior ausentes:", f"{P['ativ_mes_ant'].isna().mean():.1%}", "(jan/25 não tem dez/24 em uso_mensal)")

# %% [markdown]
# ## 1. Série mensal: total, por plano e por canal de cobrança

# %%
def serie(df, by=None):
    g = df.groupby(["mes"] + ([by] if by else []))
    out = g.agg(ativos=("perdeu", "size"), perdas=("perdeu", "sum")).reset_index()
    out["churn"] = out["perdas"] / out["ativos"]
    out["mes"] = out["mes"].astype(str)
    return out

tot = serie(P)
chk = asof.churn_mensal()
assert (tot[["ativos", "perdas"]].to_numpy() == chk[["ativos", "perdas"]].to_numpy()).all()
tot["ano"] = tot["mes"].str[:4].astype(int)
media_ano = tot.groupby("ano")["churn"].mean()
abril = tot.set_index("mes").loc["2026-04"]
print(tot.to_string(index=False))
print("média 2025:", pct(media_ano[2025], 2), "| média jan–set/26:", pct(media_ano[2026], 2),
      "| abril/26:", int(abril.perdas), "/", int(abril.ativos), "=", pct(abril.churn))

# %%
por_plano = serie(P, "plano")
por_canal = serie(P, "canal_cobranca")
for nome, d, col in [("plano", por_plano, "plano"), ("canal", por_canal, "canal_cobranca")]:
    d["ano"] = d["mes"].str[:4].astype(int)
    print(d.pivot(index="mes", columns=col, values="churn").map(lambda x: pct(x)).to_string())

def medias(d, col):
    return {f"{k}_{ano}": v for (k, ano), v in d.groupby([col, "ano"])["churn"].mean().items()}

med_plano, med_canal = medias(por_plano, "plano"), medias(por_canal, "canal_cobranca")
print(pd.Series(med_plano).map(pct)); print(pd.Series(med_canal).map(pct))

# %% [markdown]
# **Anual: taxa de não renovação.** O anual só sai, por desenho, no aniversário. A taxa mensal do anual mistura quem
# está a 11 meses da renovação com quem renova no mês. A taxa de não renovação divide as saídas pelos anuais que fazem
# aniversário no mês (ativos no início do mês com mês de início = mês corrente).

# %%
an = P[P["plano"].eq("anual")]
nr = an[an["aniv_mes"] == 1].groupby("mes").agg(com_renovacao=("perdeu", "size"), saidas=("perdeu", "sum")).reset_index()
nr["nao_renovacao"] = nr["saidas"] / nr["com_renovacao"]
nr["ano"] = nr["mes"].dt.year
nr["mes"] = nr["mes"].astype(str)
share_aniv = an.loc[an["perdeu"] == 1, "aniv_mes"].mean()
print(nr.to_string(index=False))
print("share das saídas do anual que ocorrem no mês do aniversário:", pct(share_aniv))
nr_ano = nr.groupby("ano").apply(lambda g: g["saidas"].sum() / g["com_renovacao"].sum())
print("não renovação ponderada:", nr_ano.map(pct).to_dict())

# %% [markdown]
# **Mix de planos.** Se a base tivesse ficado mais "mensal", a taxa total subiria mesmo sem piora dentro do plano.

# %%
mix = P.groupby("ano")["mensal"].mean()
print("participação do mensal na base (média de ativos):", mix.map(pct).to_dict())

# %% [markdown]
# ### Gráfico (a): série de churn mensal com médias anuais e marcos

# %%
tot["data"] = pd.to_datetime(tot["mes"])
base = alt.Chart(tot).encode(x=alt.X("data:T", title=None, axis=alt.Axis(format="%b/%y", labelAngle=0, tickCount=11)))
linha = base.mark_line(color=DATA["risco"], strokeWidth=2.5, point=alt.OverlayMarkDef(color=DATA["risco"], size=40)).encode(
    y=alt.Y("churn:Q", title="Churn mensal", axis=alt.Axis(format=".0%"), scale=alt.Scale(domain=[0.04, 0.09])),
    tooltip=["mes", alt.Tooltip("churn:Q", format=".1%"), "perdas", "ativos"])
med = pd.DataFrame({"ini": pd.to_datetime(["2025-01-01", "2026-01-01"]), "fim": pd.to_datetime(["2025-12-01", "2026-09-01"]),
                    "v": [media_ano[2025], media_ano[2026]],
                    "rot": [f"média 2025: {pct(media_ano[2025])}", f"média jan–set/26: {pct(media_ano[2026])}"]})
rmed = alt.Chart(med).mark_rule(color=DATA["neutro"], strokeDash=[5, 4], strokeWidth=1.5).encode(x="ini:T", x2="fim:T", y="v:Q")
tmed = alt.Chart(med).mark_text(align="left", dy=-8, color="#4A5A68", fontSize=12).encode(x="ini:T", y="v:Q", text="rot")
marcos = pd.DataFrame({"d": [REAJUSTE, PESQUISA, CAMPANHA], "rot": ["reajuste do mensal 01/03", "pesquisa de saída 01/06", "campanha 10/08"],
                       "y": [0.088, 0.084, 0.088]})
rm = alt.Chart(marcos).mark_rule(color="#4A5A68", strokeWidth=1).encode(x="d:T")
tm = alt.Chart(marcos).mark_text(align="right", dx=-4, color="#4A5A68", fontSize=12).encode(x="d:T", y="y:Q", text="rot")
pico = alt.Chart(tot[tot["mes"] == "2026-04"]).mark_text(dy=-12, color=DATA["risco"], fontSize=12, fontWeight=600).encode(
    x="data:T", y="churn:Q", text=alt.value(f"abr/26: {pct(abril.churn)}"))
fa = (rmed + tmed + rm + tm + linha + pico).properties(width=W, height=320)
viz.save_svg(fa, "03_churn_mensal")
fa

# %% [markdown]
# ## 2. Voluntário × involuntário
# `renovacao_desligada` = voluntário. `falha_pagamento` e `chargeback` = involuntário (pagamento). `reembolso` fica à parte
# (é pedido do cliente, mas a assinatura termina por estorno).

# %%
CAT = {"renovacao_desligada": "voluntário", "falha_pagamento": "falha de pagamento", "chargeback": "chargeback", "reembolso": "reembolso"}
L = P[P["perdeu"] == 1].copy()
L["cat"] = L["motivo"].map(CAT)
comp = L.groupby(["ano", "cat"]).size().unstack(fill_value=0)
comp_share = comp.div(comp.sum(axis=1), axis=0)
ativos_ano = P.groupby("ano").size()
# contribuição para a taxa: média mensal da taxa de cada componente
cm = L.groupby(["mes", "cat"]).size().unstack(fill_value=0).reindex(MESES, fill_value=0)
den = P.groupby("mes").size().reindex(MESES)
taxa_cat = cm.div(den, axis=0)
taxa_cat_ano = taxa_cat.groupby(taxa_cat.index.year).mean()
print(comp); print(comp_share.map(pct)); print(taxa_cat_ano.map(lambda x: pct(x, 2)))
inv = ["falha de pagamento", "chargeback"]
comp_plano = L.groupby(["ano", "plano", "cat"]).size().unstack(fill_value=0)
print(comp_plano)

# %% [markdown]
# ### Gráfico (c): composição da taxa mensal

# %%
tc = taxa_cat.copy()
tc["pagamento (falha + chargeback)"] = tc[inv].sum(axis=1)
tc = tc[["voluntário", "pagamento (falha + chargeback)", "reembolso"]].reset_index(names="mes")
tc["mes"] = tc["mes"].astype(str)
tc["data"] = pd.to_datetime(tc["mes"])
tcl = tc.melt(["mes", "data"], var_name="componente", value_name="taxa")
ordem = ["voluntário", "pagamento (falha + chargeback)", "reembolso"]
cores = [DATA["risco"], DATA["valor"], DATA["neutro"]]
tcl["ordem"] = tcl["componente"].map({k: i for i, k in enumerate(ordem)})
barras = alt.Chart(tcl).mark_bar(width=26).encode(
    x=alt.X("data:T", title=None, axis=alt.Axis(format="%b/%y", labelAngle=0, tickCount=11)),
    y=alt.Y("taxa:Q", stack="zero", title="Churn mensal (contribuição)", axis=alt.Axis(format=".0%")),
    color=alt.Color("componente:N", scale=alt.Scale(domain=ordem, range=cores), legend=None),
    order=alt.Order("ordem:Q"), tooltip=["componente", alt.Tooltip("taxa:Q", format=".2%")])
last = tc.iloc[-1]
lab = pd.DataFrame({"data": [last["data"]] * 2, "y": [last["voluntário"] / 2, last["voluntário"] + last["pagamento (falha + chargeback)"] / 2 + 0.002],
                    "t": [f"voluntário ({pct(comp_share.loc[2026, 'voluntário'])} das perdas de 2026)",
                          f"pagamento ({pct(comp_share.loc[2026, inv].sum())})"], "c": ordem[:2]})
lt = alt.Chart(lab).mark_text(align="left", dx=18, fontSize=12, fontWeight=600).encode(
    x="data:T", y="y:Q", text="t", color=alt.Color("c:N", scale=alt.Scale(domain=ordem, range=cores), legend=None))
fc = (barras + lt).properties(width=W - 220, height=300)
viz.save_svg(fc, "03_composicao_motivos")
fc

# %% [markdown]
# ## 3. Diferença em diferenças do reajuste de 01/03/2026
#
# **Desenho.** Tratado = mensal (R$ 34,90 → 39,90); controle = anual (preço inalterado). Pré = jan/25–fev/26; pós = mar–set/26.
# Painel assinatura-mês, modelo de probabilidade linear `perdeu ~ efeitos fixos de mês + mensal + mensal×pós`, erros
# agrupados por assinatura. O coeficiente `mensal:post` é o DiD em pontos percentuais de churn mensal.
#
# **Premissas.** (1) Tendências paralelas: sem o reajuste, a diferença mensal − anual teria ficado como no pré-período.
# (2) Nenhum outro choque em mar–set/26 atinge só um dos planos. (3) Sem migração de plano provocada pelo reajuste
# (não há troca de plano na base; mas a escolha de plano na entrada pode ter mudado).
#
# **Limites.** O anual só sai na renovação: sua taxa mensal é baixa e sazonal (depende de quantos fazem aniversário no mês),
# então é um controle imperfeito em nível. Por isso há especificações alternativas: (B) controle sazonal mar–set/25 × mar–set/26;
# (C) pós só até jul/26 (antes da campanha, que deu cupom diferente por plano); (D) desfecho "desligou a renovação no mês"
# entre quem estava com a renovação ligada, que o anual pode fazer a qualquer momento; (E) anual medido pela não renovação.

# %%
def did(df, y="perdeu", label=""):
    m = smf.ols(f"{y} ~ C(mes_s) + mensal + mensal:post", data=df.assign(mes_s=df["mes"].astype(str))).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(df["assinatura_id"])[0]})
    b, (lo, hi), p = m.params["mensal:post"], m.conf_int().loc["mensal:post"], m.pvalues["mensal:post"]
    g = df.groupby(["mensal", "post"])[y].mean()
    out = {"spec": label, "desfecho": y, "coef": b, "ic95_lo": lo, "ic95_hi": hi, "p": p, "n": int(m.nobs),
           "mensal_pre": g[(1, 0)], "mensal_pos": g[(1, 1)], "anual_pre": g[(0, 0)], "anual_pos": g[(0, 1)]}
    print(f"{label:55s} DiD = {b*100:+.2f} p.p. [IC95 {lo*100:+.2f}; {hi*100:+.2f}] p={p:.3g} n={int(m.nobs):,}")
    return out

mar_set = P["mes"].dt.month.between(3, 9)
specs = [
    did(P, label="A. principal: pré jan/25–fev/26, pós mar–set/26"),
    did(P[mar_set], label="B. sazonal: mar–set/25 × mar–set/26"),
    did(P[P["mes"] <= pd.Period("2026-07", "M")], label="C. pós só mar–jul/26 (antes da campanha)"),
    did(P[P["renovacao_ligada"]], y="desligou", label="D. desfecho: desligou a renovação no mês"),
    did(P[(P["plano"].eq("mensal")) | (P["aniv_mes"] == 1)], label="E. anual só no mês de renovação (não renovação)"),
]
did_tab = pd.DataFrame(specs)
did_tab

# %% [markdown]
# **Checagem agregada (mês × plano).** Mesma conta em 42 células, WLS ponderado por ativos, erros robustos HC1.

# %%
agg = P.groupby(["mes", "mensal"]).agg(churn=("perdeu", "mean"), ativos=("perdeu", "size")).reset_index()
agg["post"] = (agg["mes"] >= pd.Period("2026-03", "M")).astype(int)
agg["mes_s"] = agg["mes"].astype(str)
wls = smf.wls("churn ~ C(mes_s) + mensal + mensal:post", data=agg, weights=agg["ativos"]).fit(cov_type="HC1")
did_agg = {"coef": wls.params["mensal:post"], "ic95_lo": wls.conf_int().loc["mensal:post", 0],
           "ic95_hi": wls.conf_int().loc["mensal:post", 1], "p": wls.pvalues["mensal:post"], "n_celulas": int(wls.nobs)}
print({k: (round(v * 100, 2) if k.startswith(("coef", "ic")) else v) for k, v in did_agg.items()})

# %% [markdown]
# **Tendências paralelas (estudo de evento).** Coeficiente mensal × mês, referência fev/26. No pré-período os coeficientes
# deveriam oscilar em torno de zero sem tendência.

# %%
ref = "2026-02"
Pe = P.assign(mes_s=P["mes"].astype(str))
for m in MESES.astype(str):
    if m != ref:
        Pe[f"i_{m.replace('-', '_')}"] = ((Pe["mes_s"] == m) & (Pe["mensal"] == 1)).astype(int)
inter = [c for c in Pe.columns if c.startswith("i_")]
es = smf.ols("perdeu ~ C(mes_s) + mensal + " + " + ".join(inter), data=Pe).fit(
    cov_type="cluster", cov_kwds={"groups": pd.factorize(Pe["assinatura_id"])[0]})
ev = pd.DataFrame({"mes": [c[2:].replace("_", "-") for c in inter], "coef": es.params[inter].to_numpy(),
                   "lo": es.conf_int().loc[inter, 0].to_numpy(), "hi": es.conf_int().loc[inter, 1].to_numpy()})
ev = pd.concat([ev, pd.DataFrame([{"mes": ref, "coef": 0.0, "lo": 0.0, "hi": 0.0}])]).sort_values("mes").reset_index(drop=True)
ev["data"] = pd.to_datetime(ev["mes"])
ev["periodo"] = np.where(ev["mes"] >= "2026-03", "pós", "pré")
pre = ev[(ev["periodo"] == "pré") & (ev["mes"] != ref)]
# teste conjunto: coeficientes pré = 0 e tendência linear no pré
pre_names = [f"i_{m.replace('-', '_')}" for m in pre["mes"]]
wald_pre = es.wald_test(", ".join(f"{c} = 0" for c in pre_names), scalar=True)
pre_tr = smf.ols("d ~ t", data=agg[agg["post"] == 0].pivot(index="mes", columns="mensal", values="churn")
                 .pipe(lambda x: pd.DataFrame({"d": x[1] - x[0], "t": range(len(x))}))).fit(cov_type="HC1")
print(ev.assign(coef=lambda x: (x.coef * 100).round(2), lo=lambda x: (x.lo * 100).round(2), hi=lambda x: (x.hi * 100).round(2)).to_string(index=False))
print("Wald pré = 0: p =", f"{float(wald_pre.pvalue):.3g}", "| tendência linear da diferença no pré:",
      f"{pre_tr.params['t']*100:+.3f} p.p./mês (p={pre_tr.pvalues['t']:.3g})")

# %%
ce = alt.Chart(ev).encode(x=alt.X("data:T", title=None, axis=alt.Axis(format="%b/%y", labelAngle=0, tickCount=11)))
fe = (alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#4A5A68").encode(y="y:Q")
      + alt.Chart(pd.DataFrame({"d": [REAJUSTE]})).mark_rule(color="#4A5A68", strokeDash=[4, 3]).encode(x="d:T")
      + alt.Chart(pd.DataFrame({"d": [REAJUSTE], "y": [ev["hi"].max()], "t": ["reajuste 01/03"]})).mark_text(
          align="left", dx=4, fontSize=12, color="#4A5A68").encode(x="d:T", y="y:Q", text="t")
      + ce.mark_rule(strokeWidth=2).encode(y=alt.Y("lo:Q", title="Mensal − anual vs. fev/26 (p.p.)", axis=alt.Axis(format=".0%")), y2="hi:Q",
          color=alt.Color("periodo:N", scale=alt.Scale(domain=["pré", "pós"], range=[DATA["neutro"], DATA["risco"]]), legend=None))
      + ce.mark_point(filled=True, size=60).encode(y="coef:Q",
          color=alt.Color("periodo:N", scale=alt.Scale(domain=["pré", "pós"], range=[DATA["neutro"], DATA["risco"]]), legend=None))
      ).properties(width=W, height=280)
viz.save_svg(fe, "03_did_tendencias")
fe

# %% [markdown]
# ### Gráfico (b): churn por plano antes e depois do reajuste (DiD visual)

# %%
pp = por_plano.copy()
pp["data"] = pd.to_datetime(pp["mes"])
pp["rot"] = pp["plano"]
cor_plano = alt.Scale(domain=["mensal", "anual"], range=[DATA["risco"], DATA["valor"]])
lin = alt.Chart(pp).mark_line(strokeWidth=2, point=True).encode(
    x=alt.X("data:T", title=None, axis=alt.Axis(format="%b/%y", labelAngle=0, tickCount=11)),
    y=alt.Y("churn:Q", title="Churn mensal", axis=alt.Axis(format=".0%")),
    color=alt.Color("plano:N", scale=cor_plano, legend=None), tooltip=["mes", "plano", alt.Tooltip("churn:Q", format=".1%")])
seg = did_tab.iloc[0]
ms = pd.DataFrame({"plano": ["mensal", "mensal", "anual", "anual"],
                   "ini": pd.to_datetime(["2025-01-01", "2026-03-01"] * 2), "fim": pd.to_datetime(["2026-02-01", "2026-09-01"] * 2),
                   "v": [seg.mensal_pre, seg.mensal_pos, seg.anual_pre, seg.anual_pos]})
ms["t"] = ms["v"].map(lambda x: pct(x))
rseg = alt.Chart(ms).mark_rule(strokeDash=[6, 4], strokeWidth=2, opacity=0.7).encode(x="ini:T", x2="fim:T", y="v:Q",
                                                                                    color=alt.Color("plano:N", scale=cor_plano, legend=None))
tseg = alt.Chart(ms).mark_text(align="left", dy=-8, fontSize=12, fontWeight=600).encode(x="ini:T", y="v:Q", text="t",
                                                                                       color=alt.Color("plano:N", scale=cor_plano, legend=None))
lp = pp[pp["mes"] == "2026-09"]
tl = alt.Chart(lp).mark_text(align="left", dx=8, fontSize=12, fontWeight=600).encode(x="data:T", y="churn:Q", text="rot",
                                                                                    color=alt.Color("plano:N", scale=cor_plano, legend=None))
rr = alt.Chart(pd.DataFrame({"d": [REAJUSTE], "y": [pp["churn"].max()], "t": ["reajuste 01/03"]}))
fb = (rr.mark_rule(color="#4A5A68", strokeDash=[4, 3]).encode(x="d:T")
      + rr.mark_text(align="left", dx=4, fontSize=12, color="#4A5A68").encode(x="d:T", y="y:Q", text="t")
      + lin + rseg + tseg + tl).properties(width=W - 60, height=320)
viz.save_svg(fb, "03_did_planos")
fb

# %% [markdown]
# ## 4. Outros suspeitos da subida de 2026 (cruzamentos rápidos: taxa e n)

# %% [markdown]
# **Tempo de casa no início do mês.** Se a base de 2026 ficou mais "nova", e novos saem mais, a taxa total sobe por mix.

# %%
bins = [-0.01, 3, 6, 12, 24, 999]
labs = ["0–3m", "3–6m", "6–12m", "12–24m", "24m+"]
P["casa"] = pd.cut(P["tempo_casa_meses"], bins, labels=labs)
tc_tab = P.groupby(["ano", "casa"], observed=True).agg(n=("perdeu", "size"), churn=("perdeu", "mean")).reset_index()
tc_tab["share_base"] = tc_tab["n"] / tc_tab.groupby("ano")["n"].transform("sum")
print(tc_tab.pivot(index="casa", columns="ano", values=["churn", "share_base"]).map(pct))
# padronização: churn 2026 com o mix de tempo de casa de 2025
w25 = tc_tab[tc_tab.ano == 2025].set_index("casa")["share_base"]
c26 = tc_tab[tc_tab.ano == 2026].set_index("casa")["churn"]
c25 = tc_tab[tc_tab.ano == 2025].set_index("casa")["churn"]
w26 = tc_tab[tc_tab.ano == 2026].set_index("casa")["share_base"]
casa_pad = {"churn_2025": (w25 * c25).sum(), "churn_2026": (w26 * c26).sum(), "churn_2026_mix_2025": (w25 * c26).sum()}
print({k: pct(v, 2) for k, v in casa_pad.items()})
# mesma coisa por plano (o mensal concentra a saída)
tcp = P[P.mensal == 1].groupby(["ano", "casa"], observed=True)["perdeu"].agg(["size", "mean"]).unstack(0)
print("mensal por tempo de casa:\n", tcp)

# %% [markdown]
# **Canal de aquisição.** Churn mensal por canal, 2025 × 2026, e participação na base.

# %%
aq = P.groupby(["canal_aquisicao", "ano"]).agg(n=("perdeu", "size"), churn=("perdeu", "mean")).reset_index()
aq["share_base"] = aq["n"] / aq.groupby("ano")["n"].transform("sum")
aq_w = aq.pivot(index="canal_aquisicao", columns="ano", values=["churn", "share_base", "n"])
aq_w[("delta_pp", "")] = aq_w[("churn", 2026)] - aq_w[("churn", 2025)]
print(aq_w.sort_values(("delta_pp", "")))
aqp = P.groupby(["canal_aquisicao", "plano", "ano"])["perdeu"].agg(["size", "mean"]).unstack(-1)
print(aqp)

# %% [markdown]
# **Cupom de influenciador no anual (R$ 239,90 no 1º ano).** Quem entrou com cupom renova a preço cheio. Comparamos a não
# renovação na **primeira** renovação anual: com cupom × sem cupom, 2025 × 2026.

# %%
pg = io.pagamentos()
cupom = set(pg.loc[pg["valor"].round(2).eq(239.90), "user_id"])
A1 = an[an["aniv_mes"] == 1].copy()
A1["anos_casa"] = (A1["mes"].dt.year - A1["inicio"].dt.year)
A1 = A1[A1["anos_casa"] == 1]
A1["cupom"] = A1["user_id"].isin(cupom).map({True: "com cupom R$ 239,90", False: "sem cupom"})
cup = A1.groupby(["cupom", "ano"]).agg(n=("perdeu", "size"), nao_renov=("perdeu", "mean")).reset_index()
print(cup)
cup_aq = A1.groupby(["canal_aquisicao", "ano"]).agg(n=("perdeu", "size"), nao_renov=("perdeu", "mean")).unstack(-1)
print(cup_aq)
n1a = A1.groupby("ano").size()
share_cup = A1.groupby("ano")["cupom"].apply(lambda s: (s == "com cupom R$ 239,90").mean())
print("primeiras renovações anuais por ano:", n1a.to_dict(), "| share com cupom:", share_cup.map(pct).to_dict())
# contribuição: quantas saídas do anual em 2026 vêm de primeira renovação com cupom
cup_saidas_26 = int(A1[(A1.ano == 2026) & (A1.cupom != "sem cupom")]["perdeu"].sum())
print("saídas 2026 na 1ª renovação com cupom:", cup_saidas_26, "de", int(L[L.ano == 2026].shape[0]), "perdas totais 2026")

# %% [markdown]
# **Uso no mês anterior (atividades em `uso_mensal`).** Churn no mês por faixa de atividades do mês anterior (fev/25 em diante).

# %%
U = P[P["ativ_mes_ant"].notna()].copy()
U["freq"] = pd.cut(U["ativ_mes_ant"], [-1, 0, 3, 7, 11, 999], labels=["0", "1–3", "4–7", "8–11", "12+"])
fr = U.groupby(["ano", "freq"], observed=True).agg(n=("perdeu", "size"), churn=("perdeu", "mean")).reset_index()
fr["share_base"] = fr["n"] / fr.groupby("ano")["n"].transform("sum")
print(fr.pivot(index="freq", columns="ano", values=["churn", "share_base"]).map(pct))
frp = U.groupby(["plano", "freq"], observed=True).agg(n=("perdeu", "size"), churn=("perdeu", "mean")).reset_index()
print(frp)
med_ativ = U.groupby(["ano"])["ativ_mes_ant"].mean()
print("atividades médias no mês anterior:", med_ativ.round(2).to_dict())
w25f = fr[fr.ano == 2025].set_index("freq")["share_base"]; c26f = fr[fr.ano == 2026].set_index("freq")["churn"]
freq_pad = {"churn_2026": U[U.ano == 2026]["perdeu"].mean(), "churn_2026_mix_uso_2025": (w25f * c26f).sum(),
            "churn_2025": U[U.ano == 2025]["perdeu"].mean()}
print({k: pct(v, 2) for k, v in freq_pad.items()})

# %% [markdown]
# ## 5. Pesquisa de saída (site, desde 01/06/2026)
# **Viés de seleção:** só quem paga pelo site vê a pesquisa (~30% da base) e só ~10% das assinaturas encerradas em
# jun–set responderam. Quem responde se escolheu sozinho; a distribuição abaixo **não** representa o motivo de quem sai
# pela loja nem de quem não respondeu.

# %%
q = io.tabela("pesquisa_saida")
q["respondido_em"] = pd.to_datetime(q["respondido_em"])
q = q[~q["user_id"].isin(io.internos())]
qa = q.merge(a[["user_id", "data_fim", "motivo_fim", "plano_atual", "canal_cobranca"]], on="user_id", how="left")
fim_jun_set = a[a["data_fim"].between("2026-06-01", "2026-09-30 23:59:59")]
qa["encerrou_jun_set"] = qa["data_fim"].between("2026-06-01", "2026-09-30 23:59:59")
enc = qa[qa["encerrou_jun_set"]]
dist = enc["motivo_principal"].value_counts().rename("n").to_frame()
dist["share"] = dist["n"] / dist["n"].sum()
dist_all = qa["motivo_principal"].value_counts().rename("n").to_frame()
dist_all["share"] = dist_all["n"] / dist_all["n"].sum()
pesq = {"respostas_total": len(qa), "respostas_encerradas_jun_set": len(enc),
        "respostas_ainda_ativas_em_30_09": int(qa["data_fim"].isna().sum()),
        "encerradas_jun_set_total": len(fim_jun_set),
        "encerradas_jun_set_loja": int(fim_jun_set["canal_cobranca"].isin(["app_store", "google_play"]).sum()),
        "encerradas_jun_set_site": int(fim_jun_set["canal_cobranca"].str.startswith("web").sum())}
pesq["taxa_resposta_sobre_total"] = pesq["respostas_encerradas_jun_set"] / pesq["encerradas_jun_set_total"]
pesq["taxa_resposta_sobre_site"] = pesq["respostas_encerradas_jun_set"] / pesq["encerradas_jun_set_site"]
print(pesq); print(dist.assign(share=dist.share.map(pct))); print(dist_all.assign(share=dist_all.share.map(pct)))
print(pd.crosstab(enc["motivo_principal"], enc["plano_atual"]))

# %% [markdown]
# ## 6. Registro dos números citáveis

# %%
def recs(df):
    return df.to_dict(orient="records")

viz.record("churn", {
    "regra": "perdas no mês / ativos no início do mês; ativo em D = inicio < D <= data_fim; sem canal interno",
    "serie_mensal": recs(tot[["mes", "ativos", "perdas", "churn"]]),
    "media_2025": media_ano[2025], "media_2026_jan_set": media_ano[2026],
    "abril_2026": {"perdas": int(abril.perdas), "ativos": int(abril.ativos), "churn": abril.churn},
    "serie_por_plano": recs(por_plano[["mes", "plano", "ativos", "perdas", "churn"]]),
    "serie_por_canal": recs(por_canal[["mes", "canal_cobranca", "ativos", "perdas", "churn"]]),
    "media_por_plano": med_plano, "media_por_canal": med_canal,
    "mix_mensal_na_base": {str(k): v for k, v in mix.items()},
    "anual_nao_renovacao_mensal": recs(nr[["mes", "com_renovacao", "saidas", "nao_renovacao"]]),
    "anual_nao_renovacao_ano": {str(k): v for k, v in nr_ano.items()},
    "anual_share_saidas_no_aniversario": share_aniv,
    "composicao_perdas_n": {str(k): v for k, v in comp.to_dict(orient="index").items()},
    "composicao_perdas_share": {str(k): v for k, v in comp_share.to_dict(orient="index").items()},
    "composicao_taxa_media_mensal": {str(k): v for k, v in taxa_cat_ano.to_dict(orient="index").items()},
    "composicao_por_plano_n": {f"{k[0]}_{k[1]}": v for k, v in comp_plano.to_dict(orient="index").items()},
    "did": recs(did_tab), "did_principal": specs[0], "did_agregado_wls": did_agg,
    "did_estudo_evento": recs(ev[["mes", "coef", "lo", "hi"]]),
    "did_pre_wald_p": float(wald_pre.pvalue), "did_pre_tendencia_pp_mes": pre_tr.params["t"], "did_pre_tendencia_p": pre_tr.pvalues["t"],
    "tempo_casa": recs(tc_tab.assign(casa=tc_tab.casa.astype(str))), "tempo_casa_padronizado": casa_pad,
    "aquisicao": recs(aq), "cupom_primeira_renovacao": recs(cup),
    "cupom_share_primeiras_renovacoes": {str(k): v for k, v in share_cup.items()},
    "cupom_saidas_2026_primeira_renovacao": cup_saidas_26,
    "uso_mes_anterior": recs(fr.assign(freq=fr.freq.astype(str))),
    "uso_mes_anterior_por_plano": recs(frp.assign(freq=frp.freq.astype(str))),
    "uso_padronizado": freq_pad, "uso_atividades_medias": {str(k): v for k, v in med_ativ.items()},
    "pesquisa": pesq, "pesquisa_motivos_encerradas": {k: {"n": int(r.n), "share": r.share} for k, r in dist.iterrows()},
    "pesquisa_motivos_todas": {k: {"n": int(r.n), "share": r.share} for k, r in dist_all.iterrows()},
})
print("ok")
