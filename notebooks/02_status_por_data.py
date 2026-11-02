# %% [markdown]
# # 02 · Status por data e os três públicos
# `assinaturas.csv` é um retrato de 01/10: o status de qualquer data passada sai de `eventos_assinatura.csv`.
# Aqui reconstruímos os ativos em cada data, reconciliamos com o enunciado e separamos os três públicos
# de 30/09, que definem o que cada assinante ainda pode decidir.

# %%
import sys; sys.path.insert(0, "../src")
import pandas as pd, altair as alt
from vitaliza import io, asof, viz

# %% [markdown]
# ## Reconciliação com o enunciado
# Regra: ativo em D se `inicio < D ≤ data_fim` (ou sem fim), sem o canal interno.

# %%
datas = {"2025-01-01": 8540, "2026-04-01": 14237, "2026-09-01": 14319, "2026-10-01": 14753}
rec = pd.DataFrame([{"data": d, "ativos": len(asof.ativos_em(d)), "enunciado": n} for d, n in datas.items()])
rec["bate"] = rec.ativos == rec.enunciado; rec

# %%
serie = asof.churn_mensal()
m25 = serie[serie.mes.str.startswith("2025")].churn.mean()
m26 = serie[serie.mes.str.startswith("2026")].churn.mean()
abr = serie.set_index("mes").loc["2026-04"]
print(f"churn médio 2025 {m25:.4f} | 2026 {m26:.4f} | abr/26 {abr.churn:.4f} ({abr.perdas}/{abr.ativos})")

# %% [markdown]
# ## Três públicos em 30/09
# - **P1** mensal com renovação ligada: ainda decide todo mês.
# - **P2** anual com renovação ligada: só pode sair na renovação. Para quem renova depois de 29/11, o rótulo
#   "saiu em 60 dias" é vazio por construção.
# - **R** renovação desligada: já decidiu sair; continua usando até o fim do período pago.

# %%
s = asof.status_em("2026-10-01")
pub = s.publico.value_counts().reindex(["P1", "P2", "R"])
r_plano = s[s.publico == "R"].plano.value_counts()
p2 = s[s.publico == "P2"]
p2_renova_60d = int((p2.prox_renovacao_anual <= pd.Timestamp("2026-11-29 23:59")).sum())
anual = s[s.plano == "anual"]
anual_renova_60d = int((anual.prox_renovacao_anual <= pd.Timestamp("2026-11-29 23:59")).sum())
anual_rotulo_vazio = 1 - anual_renova_60d / len(anual)
check_retrato = pd.crosstab(s.renovacao_ligada, s.renovacao_automatica)
print(pub.to_dict(), r_plano.to_dict(), "P2 renova até 29/11:", p2_renova_60d); check_retrato

# %%
plano_pct = s.plano.value_counts(normalize=True).to_dict()
canal_pct = s.canal_cobranca.value_counts(normalize=True).to_dict()
p2_sem_renovacao_60d = 1 - p2_renova_60d / len(p2)

# %%
df = pd.DataFrame({"publico": ["P1 · mensal, renovação ligada", "P2 · anual, renovação ligada", "R · renovação desligada"],
                   "n": pub.values})
bar = alt.Chart(df).mark_bar(color=viz.DATA["valor"], cornerRadiusEnd=4).encode(
    x=alt.X("n:Q", title="Assinantes em 30/09", axis=alt.Axis(format=",d")),
    y=alt.Y("publico:N", title=None, sort=None, axis=alt.Axis(labelLimit=260)))
txt = bar.mark_text(align="left", dx=6, fontSize=13, color=viz.INK).encode(text=alt.Text("n:Q", format=",d"))
viz.save_svg((bar + txt).properties(width=520, height=140), "02_publicos")

# %%
viz.record("base", {
    "reconciliacao": rec.to_dict("records"),
    "churn_medio_2025": m25, "churn_medio_2026": m26,
    "churn_abr26": float(abr.churn), "perdas_abr26": int(abr.perdas), "ativos_abr26": int(abr.ativos),
    "ativos_30_09": int(len(s)),
    "publico_P1": int(pub["P1"]), "publico_P2": int(pub["P2"]), "publico_R": int(pub["R"]),
    "publico_R_anual": int(r_plano.get("anual", 0)), "publico_R_mensal": int(r_plano.get("mensal", 0)),
    "P2_renova_ate_29_11": p2_renova_60d, "anual_total": int(len(anual)), "anual_renova_ate_29_11": anual_renova_60d,
    "anual_rotulo_60d_vazio_pct": anual_rotulo_vazio, "P2_sem_renovacao_60d_pct": p2_sem_renovacao_60d,
    "plano_pct": plano_pct, "canal_pct": canal_pct,
    "retrato_bate_renovacao": bool((check_retrato.values.diagonal().sum() == len(s))),
})
