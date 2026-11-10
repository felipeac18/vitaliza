# %% [markdown]
# # 16 · Segmentação unificada (v3): persona e risco na mesma árvore
#
# **Por que este notebook existe.** No feedback da aula de 09/11/2026, o professor apontou que a nossa persona e a
# nossa segmentação de risco deveriam ser parecidas, e estavam diferentes: a persona vinha do comportamento
# (notebook 04, 4 grupos, 73% da base em "Rotina firme") e o risco vinha do estrato da campanha e do score
# (notebooks 05, 08 e 12). Quem lia o Customer Segmentation Report e depois o Plano de Intervenção via duas
# segmentações.
#
# **O que muda.** As 4 personas continuam (nível 1). A maior delas é aberta por **modalidade principal** (nível 2) e
# a modalidade maior, a corrida, por **tipo de corredor** (nível 3). O teste deste notebook é direto: a árvore só
# vale se **cada nível separar o risco**, no churn observado e no score do modelo.
#
# **Perguntas**
# 1. Como fica a base em 11 segmentos, em 31/07 e em 30/09?
# 2. Os segmentos saem em ritmos diferentes? (churn observado, cortes de jan a mai e controle de 31/07)
# 3. O score do modelo conta a mesma história? (p̂ médio por segmento em 30/09 e valor em risco)
# 4. Quanto a segmentação se aproximou do risco? (antes × depois: variância do score explicada e AUC)
# 5. As variáveis de esporte melhoram o modelo de risco? (mesma regra pré-registrada do notebook 08)
# 6. Os segmentos reagem de forma diferente à campanha de 10/08? (exploratório)
#
# **Regras** (`src/vitaliza/segmentos.py`): tudo com dado anterior ao corte, mesma janela das features. O segmento
# não muda a oferta (isso é do estrato) nem entra no score: ele descreve onde o risco mora e escolhe gancho e tom.

# %%
import sys; sys.path.insert(0, "../src")
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt
from IPython.display import SVG, display
from scipy import stats as st
from sklearn.metrics import roc_auc_score

from vitaliza import campaign, io, viz
from vitaliza import clusters as C
from vitaliza import features as F
from vitaliza import modelo as M
from vitaliza import segmentos as S
from vitaliza.campaign import holm

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)
pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
CACHE = viz.REPO / "outputs" / "cache"
CORTE_AJUSTE, CORTE_ATUAL = "2026-08-01", "2026-10-01"
RES = {}
ORDEM = [S.NOME[i] for i in S.IDS]
CORES = [S.COR[i] for i in S.IDS]

# %% [markdown]
# ## 1. Segmento em cada corte
#
# As personas de cada corte usam o mesmo scaler e os mesmos centróides da coorte de 31/07 (`clusters.personas_v2`).
# Para cada corte de treino (fins de jan a mai), para 31/07 e para 30/09 calculamos a modalidade principal, o perfil
# de corrida e o objetivo com data, e aplicamos a regra da árvore.

# %%
cortes_hist = list(M.CORTES_TREINO)
per = C.personas_v2(corte_ajuste=CORTE_AJUSTE, cortes=tuple(cortes_hist + [CORTE_ATUAL]))
seg = {c: S.segmentos_em(c, per[str(pd.Timestamp(c).date())]) for c in cortes_hist + [CORTE_AJUSTE, CORTE_ATUAL]}
s07, s09 = seg[CORTE_AJUSTE], seg[CORTE_ATUAL]
s07.to_parquet(CACHE / "segmentos_0731.parquet", index=False)
s09.to_parquet(CACHE / "segmentos_0930.parquet", index=False)

tam = pd.DataFrame({"n_0731": s07["segmento"].value_counts(), "n_0930": s09["segmento"].value_counts()}).reindex(S.IDS)
tam["pct_0731"], tam["pct_0930"] = tam["n_0731"] / len(s07), tam["n_0930"] / len(s09)
tam.insert(0, "segmento", [S.NOME[i] for i in tam.index])
tam.insert(1, "nivel1", [S.NIVEL1[i] for i in tam.index])
tam.insert(2, "nivel2", [S.NIVEL2[i] for i in tam.index])
tam

# %%
# Nível 2: modalidade principal dentro de Rotina firme, e quão "principal" ela é
firme = s09[s09["persona"].eq("Rotina firme")]
mod = firme["modalidade"].value_counts().reindex(S.MODALIDADES)
niv2 = pd.DataFrame({"n": mod, "pct_da_rotina_firme": mod / len(firme), "pct_da_base": mod / len(s09),
                     "pct_treinos_na_modalidade_mediana": firme.groupby("modalidade")["pct_modalidade"].median()})
print("modalidades por pessoa (Rotina firme), mediana:", firme["n_modalidades"].median())
niv2

# %%
# Nível 3: tipo de corredor dentro de corrida (Rotina firme)
cor = firme[firme["modalidade"].eq("corrida")]
niv3 = cor.groupby("segmento", observed=True).agg(n=("user_id", "size"), longao_km_mediana=("corrida_longao_km", "median"),
                                                  km_semana_mediana=("corrida_km_semana", "median"))
niv3["pct_dos_corredores"] = niv3["n"] / len(cor)
niv3.index = [S.NOME[i] for i in niv3.index]
niv3

# %% [markdown]
# **Leitura.** "Rotina firme" deixa de ser um bloco de 73%: o maior segmento passa a ser o Estúdio (funcional, HIIT e
# yoga em vídeo), com 28% da base, e ele é homogêneo no que importa: risco baixo nos dois públicos. A corrida é a
# modalidade principal de mais de um terço da Rotina firme e é onde o risco mais varia, e por isso ganha o terceiro
# nível. A modalidade principal concentra cerca de 60% dos treinos da pessoa: é "principal", não "única".

# %%
base = alt.Chart(tam.assign(pct=tam["pct_0930"], rot=[f"{v:,.0f}".replace(",", ".") for v in tam["n_0930"]])).encode(
    y=alt.Y("segmento:N", sort=ORDEM, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=13)),
    x=alt.X("pct:Q", title="% da base em 30/09", axis=alt.Axis(format=".0%")))
g = (base.mark_bar(height=22).encode(color=alt.Color("segmento:N", scale=alt.Scale(domain=ORDEM, range=CORES), legend=None))
     + base.mark_text(align="left", dx=5, fontSize=13).encode(text="rot:N")).properties(
    width=560, height=360, title=alt.TitleParams("A persona de 73% vira oito segmentos por esporte",
                                                 subtitle="Assinantes por segmento em 30/09/2026 (11 segmentos; 4 personas no nível 1)"))
viz.save_svg(g, "16_tamanho_segmentos")
display(SVG(filename=str(viz.FIG / "16_tamanho_segmentos.svg")))

# %% [markdown]
# ## 2. Os segmentos saem em ritmos diferentes? (churn observado)
#
# Duas amostras, as mesmas do modelo de risco:
# - **histórico:** cortes de fim de jan a fim de mai/26 empilhados, sem campanha no período; rótulo em 60 dias
#   (mensal: saiu; anual com renovação ligada: desligou ou saiu);
# - **fora do tempo:** coorte de 31/07, só o grupo controle da campanha, com os pesos IPW do notebook 08.
#
# Só P1 e P2 têm rótulo de risco. O público R (renovação desligada) fica fora, como no modelo.

# %%
hist = []
for c in cortes_hist:
    r = M.rotulos_em(c)[["user_id", "publico", "rotulo"]]
    hist.append(seg[c].merge(r, on="user_id").assign(corte=c))
hist = pd.concat(hist, ignore_index=True)
hist = hist[hist["publico"].isin(M.PUBLICOS_RISCO)].reset_index(drop=True)

def tabela_churn(d, peso=None):
    linhas = []
    for pub in M.PUBLICOS_RISCO:
        dp = d[d["publico"].eq(pub)]
        ref = float(np.average(dp["rotulo"], weights=None if peso is None else dp[peso]))
        for sid in S.IDS:
            x = dp[dp["segmento"].astype(str).eq(sid)]
            ic = S.taxa_ic(x["rotulo"])
            if peso is not None and len(x):
                ic["taxa"] = float(np.average(x["rotulo"], weights=x[peso]))
            linhas.append({"publico": pub, "segmento_id": sid, "segmento": S.NOME[sid], **ic,
                           "taxa_publico": ref, "lift": (ic["taxa"] / ref) if ic["taxa"] is not None else None})
    return pd.DataFrame(linhas)

ch_hist = tabela_churn(hist)
ch_hist.pivot(index="segmento", columns="publico", values=["taxa", "n", "lift"]).reindex(ORDEM)

# %%
arena = pd.read_parquet(CACHE / "arena_teste.parquet")[["user_id", "publico", "rotulo", "peso_ipw", "p_lgbm_recal"]]
oot = arena.merge(s07[["user_id", "persona", "segmento", "modalidade"]], on="user_id", how="left")
ch_oot = tabela_churn(oot, peso="peso_ipw")
ch_oot.pivot(index="segmento", columns="publico", values=["taxa", "n", "lift"]).reindex(ORDEM)

# %%
# Teste de independência segmento × churn (qui-quadrado) em cada público, histórico; e estabilidade do ranking por corte
indep = {}
for pub in M.PUBLICOS_RISCO:
    d = hist[hist["publico"].eq(pub)]
    tab = pd.crosstab(d["segmento"].astype(str), d["rotulo"])
    chi2, p, gl, _ = st.chi2_contingency(tab)
    indep[pub] = {"chi2": float(chi2), "gl": int(gl), "p": float(p), "n": int(len(d)),
                  "v_cramer": float(np.sqrt(chi2 / (len(d) * (min(tab.shape) - 1))))}
rank_corte = (hist[hist["publico"].eq("P1")].groupby(["corte", "segmento"], observed=True)["rotulo"].mean()
              .unstack().rename(columns=S.NOME))
rho_cortes = rank_corte.T.corr(method="spearman")
estab = float(rho_cortes.values[np.triu_indices(len(rho_cortes), 1)].mean())
print(indep, "| correlação de Spearman média do ranking entre cortes (P1):", round(estab, 3))
rank_corte.round(3)

# %%
d = ch_hist.dropna(subset=["taxa"]).copy()
d["publico_nome"] = d["publico"].map({"P1": "Mensal (P1)", "P2": "Anual com renovação ligada (P2)"})
d = d[d["n"] >= 100]
b = alt.Chart(d).encode(
    y=alt.Y("segmento:N", sort=ORDEM, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=13)),
    color=alt.Color("segmento:N", scale=alt.Scale(domain=ORDEM, range=CORES), legend=None))
pts = b.mark_point(filled=True, size=110).encode(x=alt.X("taxa:Q", title="Saída em 60 dias", axis=alt.Axis(format=".0%")))
ics = b.mark_rule(strokeWidth=2).encode(x="ic_lo:Q", x2="ic_hi:Q")
ref = alt.Chart(d).mark_rule(strokeDash=[4, 4], color=viz.MUTED).encode(x="mean(taxa_publico):Q")
g = alt.layer(ics, pts, ref).properties(width=330, height=330).facet(
    column=alt.Column("publico_nome:N", title=None, sort=["Mensal (P1)", "Anual com renovação ligada (P2)"])).properties(
    title=alt.TitleParams("Cada nível da árvore separa o risco: o corredor de prova sai mais que o dobro do treino de força",
                          subtitle="Churn observado por segmento, cortes de jan a mai/26 empilhados, IC95% · tracejado = média do público · n ≥ 100"))
viz.save_svg(g, "16_churn_segmentos")
display(SVG(filename=str(viz.FIG / "16_churn_segmentos.svg")))

# %% [markdown]
# **Leitura.** Dentro da antiga "Rotina firme", a saída em 60 dias vai de cerca de 15% (força, estúdio, caminhada) a
# mais de 35% (corredor de prova) no mensal. Os três níveis ordenam o risco na mesma direção nos dois públicos e o
# ranking se repete de corte em corte. A leitura é descritiva: o segmento aponta onde o risco mora, não a causa.

# %% [markdown]
# ## 3. O score do modelo conta a mesma história?
#
# Agora o lado do modelo: p̂ do LightGBM calibrado em 30/09 (`score_30_09.parquet`), por segmento e público, e o
# **valor em risco** (soma de p̂ × valor de retenção da carteira). Faixa de risco do segmento: razão entre o p̂ médio do
# segmento e o do público, ponderada pelos dois públicos. Alto ≥ 1,15; baixo ≤ 0,90; médio no intervalo.

# %%
score = pd.read_parquet(CACHE / "score_30_09.parquet")[["user_id", "publico", "p_churn"]]
cart = pd.read_parquet(CACHE / "carteira_30_09.parquet")[["user_id", "fila", "acao", "oferta", "valor_retencao_brl",
                                                         "ganho_se_contatar_brl", "parado"]]
a = s09.merge(score, on="user_id").merge(cart, on="user_id")
a["valor_em_risco"] = a["p_churn"] * a["valor_retencao_brl"]
ref_pub = a.groupby("publico")["p_churn"].mean()
ALTO, BAIXO = 1.15, 0.90
linhas = []
for sid in S.IDS:
    x = a[a["segmento"].astype(str).eq(sid)]
    r = {"segmento_id": sid, "segmento": S.NOME[sid], "nivel1": S.NIVEL1[sid], "nivel2": S.NIVEL2[sid], "cor": S.COR[sid],
         "n": int(len(x)), "pct_base": len(x) / len(a)}
    num = den = 0.0
    for pub in ["P1", "P2", "R"]:
        xp = x[x["publico"].eq(pub)]
        r[f"n_{pub}"] = int(len(xp))
        if pub != "R":
            pm = float(xp["p_churn"].mean()) if len(xp) else None
            r[f"p_{pub}"] = pm
            r[f"lift_{pub}"] = pm / float(ref_pub[pub]) if pm is not None else None
            if pm is not None:
                num += len(xp) * pm / float(ref_pub[pub]); den += len(xp)
    r["lift"] = num / den if den else None
    r["faixa"] = None if r["lift"] is None else ("alto" if r["lift"] >= ALTO else "baixo" if r["lift"] <= BAIXO else "médio")
    r["valor_em_risco_brl"] = float(x["valor_em_risco"].sum())
    r["pct_valor_em_risco"] = None
    r["contatados"] = int(x["acao"].eq("contatar").sum())
    r["nao_perturbe"] = int(x["fila"].eq("deixar quieto").sum())
    r["ganho_esperado_brl"] = float(x.loc[x["acao"].eq("contatar"), "ganho_se_contatar_brl"].sum())
    r.update({k: v for k, v in S.FICHA[sid].items()})
    linhas.append(r)
risco = pd.DataFrame(linhas)
risco["pct_valor_em_risco"] = risco["valor_em_risco_brl"] / risco["valor_em_risco_brl"].sum()
risco[["segmento", "n", "pct_base", "p_P1", "p_P2", "lift", "faixa", "valor_em_risco_brl", "pct_valor_em_risco",
       "contatados", "nao_perturbe", "ganho_esperado_brl"]]

# %%
# Previsto × observado por segmento e público: o score (30/09) e o churn histórico apontam para os mesmos segmentos?
po = ch_hist[["publico", "segmento_id", "segmento", "taxa", "n"]].rename(columns={"taxa": "observado", "n": "n_hist"})
po["previsto"] = [risco.set_index("segmento_id").at[s, f"p_{p}"] for s, p in zip(po["segmento_id"], po["publico"])]
po = po.dropna(subset=["observado", "previsto"])
po = po[po["n_hist"] >= 100]
rho = {p: float(st.spearmanr(po.loc[po.publico.eq(p), "previsto"], po.loc[po.publico.eq(p), "observado"])[0])
       for p in M.PUBLICOS_RISCO}
rho["todos"] = float(st.spearmanr(po["previsto"], po["observado"])[0])
print("Spearman previsto × observado:", rho)
po["publico_nome"] = po["publico"].map({"P1": "Mensal (P1)", "P2": "Anual ligado (P2)"})
lim = float(max(po["previsto"].max(), po["observado"].max()) * 1.08)
diag = alt.Chart(pd.DataFrame({"x": [0, lim], "y": [0, lim]})).mark_line(strokeDash=[4, 4], color=viz.MUTED).encode(x="x:Q", y="y:Q")
pt = alt.Chart(po).mark_point(filled=True, size=140, opacity=0.9).encode(
    x=alt.X("previsto:Q", title="Risco previsto pelo modelo em 30/09 (p̂ médio)", axis=alt.Axis(format=".0%"), scale=alt.Scale(domain=[0, lim])),
    y=alt.Y("observado:Q", title="Churn observado em 60 dias (jan a mai/26)", axis=alt.Axis(format=".0%"), scale=alt.Scale(domain=[0, lim])),
    color=alt.Color("segmento:N", scale=alt.Scale(domain=ORDEM, range=CORES), legend=alt.Legend(title=None, labelLimit=240, symbolSize=120)),
    shape=alt.Shape("publico_nome:N", legend=alt.Legend(title=None)))
g = (diag + pt).properties(width=520, height=420, title=alt.TitleParams(
    "Persona e risco contam a mesma história",
    subtitle="Cada ponto é um segmento num público: o que o modelo prevê × o que de fato saiu"))
viz.save_svg(g, "16_previsto_observado")
display(SVG(filename=str(viz.FIG / "16_previsto_observado.svg")))

# %%
# Mapa segmento × faixa de risco individual (tercil de p̂ dentro do público, a mesma faixa que vai no prompt)
ar = a[a["publico"].isin(M.PUBLICOS_RISCO)].copy()
ar["faixa_cliente"] = ar.groupby("publico")["p_churn"].transform(
    lambda v: pd.qcut(v.rank(method="first"), 3, labels=["baixo", "médio", "alto"])).astype(str)
mapa = pd.crosstab(ar["segmento"].astype(str), ar["faixa_cliente"], normalize="index").reindex(S.IDS)[["baixo", "médio", "alto"]]
mapa_n = pd.crosstab(ar["segmento"].astype(str), ar["faixa_cliente"]).reindex(S.IDS)[["baixo", "médio", "alto"]]
ml = mapa.rename(index=S.NOME).reset_index().melt("segmento", var_name="faixa", value_name="pct")
hm = alt.Chart(ml).encode(y=alt.Y("segmento:N", sort=ORDEM, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=13)),
                          x=alt.X("faixa:N", sort=["baixo", "médio", "alto"], title="Faixa de risco do cliente (tercil de p̂ no público)",
                                  axis=alt.Axis(labelAngle=0, labelFontSize=13)))
g = (hm.mark_rect().encode(color=alt.Color("pct:Q", scale=alt.Scale(scheme="orangered", domain=[0, 0.8]), legend=None))
     + hm.mark_text(fontSize=14, fontWeight=600).encode(text=alt.Text("pct:Q", format=".0%"),
                                                        color=alt.condition("datum.pct > 0.45", alt.value("white"), alt.value(viz.INK)))
     ).properties(width=420, height=360, title=alt.TitleParams(
    "Onde está o risco alto: mapa segmento × faixa de risco",
    subtitle="% dos clientes de cada segmento em cada tercil de risco, P1 e P2 em 30/09"))
viz.save_svg(g, "16_mapa_risco")
display(SVG(filename=str(viz.FIG / "16_mapa_risco.svg")))
mapa.rename(index=S.NOME)

# %% [markdown]
# ## 4. Quanto a segmentação se aproximou do risco? (antes × depois)
#
# Três medidas, sempre comparando a segmentação antiga (4 personas) com a nova (11 segmentos):
# - **variância do score explicada** (η²): quanto do p̂ do modelo em 30/09 as médias dos grupos explicam, dentro de cada público;
# - **AUC só com a segmentação:** a taxa histórica de cada grupo × público (jan a mai) usada como "modelo" no teste fora
#   do tempo (controle de 31/07, IPW). Mede quanto do poder de ordenação do modelo já está na tabela de segmentos;
# - **concentração do risco alto:** % dos clientes do tercil de maior risco que caem nos segmentos de faixa alta.

# %%
eta = {}
for pub in M.PUBLICOS_RISCO:
    x = a[a["publico"].eq(pub)]
    eta[pub] = {"persona_4": S.eta2(x["p_churn"], x["persona"]), "segmento_11": S.eta2(x["p_churn"], x["segmento"])}
tx_seg = hist.groupby(["publico", hist["segmento"].astype(str)])["rotulo"].mean()
tx_per = hist.groupby(["publico", "persona"])["rotulo"].mean()
tx_pub = hist.groupby("publico")["rotulo"].mean()
oot["s_seg"] = [tx_seg.get((p, str(s)), tx_pub[p]) for p, s in zip(oot["publico"], oot["segmento"])]
oot["s_per"] = [tx_per.get((p, s), tx_pub[p]) for p, s in zip(oot["publico"], oot["persona"])]
oot["s_pub"] = oot["publico"].map(tx_pub)

def auc_ic(col, n_boot=1000):
    y, s, w = oot["rotulo"].values, oot[col].values, oot["peso_ipw"].values
    rng = np.random.RandomState(M.SEED)
    bs = []
    for _ in range(n_boot):
        i = rng.randint(0, len(y), len(y))
        bs.append(roc_auc_score(y[i], s[i], sample_weight=w[i]))
    return {"auc": float(roc_auc_score(y, s, sample_weight=w)), "ic": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}

auc = {"so_publico": auc_ic("s_pub"), "persona_4": auc_ic("s_per"), "segmento_11": auc_ic("s_seg"),
       "lightgbm": auc_ic("p_lgbm_recal")}
auc["fracao_do_ganho_do_modelo"] = {k: (auc[k]["auc"] - 0.5) / (auc["lightgbm"]["auc"] - 0.5)
                                    for k in ["so_publico", "persona_4", "segmento_11"]}
alto_ids = list(risco.loc[risco["faixa"].eq("alto"), "segmento_id"])
top = ar[ar["faixa_cliente"].eq("alto")]
conc = {"segmentos_faixa_alta": [S.NOME[i] for i in alto_ids],
        "pct_da_base_P1P2": float(ar["segmento"].astype(str).isin(alto_ids).mean()),
        "pct_do_tercil_alto": float(top["segmento"].astype(str).isin(alto_ids).mean()),
        "pct_do_valor_em_risco": float(risco.loc[risco["faixa"].eq("alto"), "pct_valor_em_risco"].sum())}
print("η² do score:", eta); print("AUC fora do tempo:", auc); print("concentração:", conc)

# %%
d = pd.DataFrame([{"modelo": n, "auc": auc[k]["auc"], "lo": auc[k]["ic"][0], "hi": auc[k]["ic"][1]} for k, n in
                  [("so_publico", "Só o público (plano)"), ("persona_4", "4 personas (v2)"),
                   ("segmento_11", "11 segmentos (v3)"), ("lightgbm", "LightGBM calibrado")]])
ordem_m = list(d["modelo"])
b = alt.Chart(d).encode(y=alt.Y("modelo:N", sort=ordem_m, title=None, axis=alt.Axis(labelLimit=220, labelFontSize=13)))
g = (b.mark_bar(height=26).encode(x=alt.X("auc:Q", title="AUC no teste fora do tempo (controle de 31/07, IPW)", scale=alt.Scale(domain=[0.5, 0.75])), x2=alt.datum(0.5),
                                  color=alt.Color("modelo:N", scale=alt.Scale(domain=ordem_m, range=[viz.DATA["neutro"], "#C08000", viz.DATA["retencao"], viz.DATA["valor"]]), legend=None))
     + b.mark_rule(strokeWidth=2, color=viz.INK).encode(x="lo:Q", x2="hi:Q")
     + b.mark_text(align="left", dx=6, fontSize=13, fontWeight=600).encode(x="hi:Q", text=alt.Text("auc:Q", format=".3f"))
     ).properties(width=520, height=190, title=alt.TitleParams(
    "A nova segmentação carrega mais do poder de ordenação do modelo",
    subtitle="A tabela de segmentos usada como modelo de risco, contra o LightGBM · IC95% por bootstrap"))
viz.save_svg(g, "16_auc_segmentacao")
display(SVG(filename=str(viz.FIG / "16_auc_segmentacao.svg")))

# %% [markdown]
# **Leitura.** A segmentação não substitui o modelo: o LightGBM continua ordenando melhor, porque olha cada cliente
# (tempo de casa, dias até a cobrança, recusas de pagamento) e não só o grupo. O que mudou é a coerência: a tabela
# de segmentos agora explica uma parte bem maior do score e do churn, de modo que o Report, o Plano e o app falam
# dos mesmos grupos. O modelo ordena **dentro** do segmento; o segmento diz **onde** olhar e **como** falar.

# %% [markdown]
# ## 5. As variáveis de esporte melhoram o modelo de risco?
#
# Mesma regra pré-registrada do notebook 08 (decisões 39 e 40): a variável entra se o IC95% do ganho pareado de AUC do
# LightGBM na validação (treino jan a mar, validação mai) excluir zero. Candidatas: modalidade principal (4
# indicadores), longão e quilômetros de corrida por semana. O objetivo com data já está no modelo (decisão 40).

# %%
def base_com_esporte(cortes):
    out = []
    for c in cortes:
        b = M.base_em(c).merge(S.esporte_em(c), on="user_id", how="left")
        out.append(b.assign(corte=pd.Timestamp(c)))
    return pd.concat(out, ignore_index=True)

bb = base_com_esporte(M.CORTES_VAL_TREINO + [M.CORTE_VAL])
bb = bb[bb["publico"].isin(M.PUBLICOS_RISCO)].reset_index(drop=True)
Xb, _ = M.matriz(bb)
for m in S.MODALIDADES[:-1]:
    Xb[f"x_mod_{m}"] = bb["modalidade"].eq(m).astype(int)
Xb["x_corrida_longao_km"] = np.log1p(bb["corrida_longao_km"].fillna(0))
Xb["x_corrida_km_semana"] = np.log1p(bb["corrida_km_semana"].fillna(0))
VARS_ESPORTE = [f"x_mod_{m}" for m in S.MODALIDADES[:-1]] + ["x_corrida_longao_km", "x_corrida_km_semana"]
tr = bb["corte"].isin(pd.to_datetime(M.CORTES_VAL_TREINO)).values
va = bb["corte"].eq(pd.Timestamp(M.CORTE_VAL)).values
y = bb["rotulo"].values
p_sem = M.novo_modelo("lgbm").fit(Xb.loc[tr, M.VARS_MODELO], y[tr]).predict_proba(Xb.loc[va, M.VARS_MODELO])[:, 1]
p_com = M.novo_modelo("lgbm").fit(Xb.loc[tr, M.VARS_MODELO + VARS_ESPORTE], y[tr]).predict_proba(
    Xb.loc[va, M.VARS_MODELO + VARS_ESPORTE])[:, 1]
yv = y[va]
rng = np.random.RandomState(M.SEED)
dif = []
for _ in range(1000):
    i = rng.randint(0, len(yv), len(yv))
    dif.append(roc_auc_score(yv[i], p_com[i]) - roc_auc_score(yv[i], p_sem[i]))
esporte_modelo = {"variaveis": VARS_ESPORTE, "auc_sem": float(roc_auc_score(yv, p_sem)), "auc_com": float(roc_auc_score(yv, p_com)),
                  "dif_auc": float(roc_auc_score(yv, p_com) - roc_auc_score(yv, p_sem)),
                  "dif_auc_ic": [float(np.percentile(dif, 2.5)), float(np.percentile(dif, 97.5))], "n_validacao": int(va.sum())}
esporte_modelo["ic_exclui_zero"] = bool(esporte_modelo["dif_auc_ic"][0] > 0)
esporte_modelo["decisao"] = (
    "ganho com IC acima de zero: as variáveis de esporte ficam como candidatas ao próximo retreino; o score de produção "
    "desta entrega não muda (mensagens pré-geradas e experimentos estão amarrados a ele)" if esporte_modelo["ic_exclui_zero"] else
    "IC inclui zero: o modelo já captura o esporte por '% de treinos ao ar livre' e pelo objetivo com data; as variáveis "
    "ficam fora do score e o segmento segue como camada de leitura e de mensagem")
esporte_modelo

# %% [markdown]
# ## 6. Os segmentos reagem de forma diferente à campanha de 10/08? (exploratório)
#
# Efeito do desafio (e do cupom, no mensal) contra o controle, por modalidade principal em 31/07, nos dois estratos em
# que a campanha funcionou: mensal e anual com renovação ligada e ativo. É leitura **exploratória**: a campanha não
# foi desenhada para isso, os grupos são pequenos e a correção de Holm vale sobre todos os testes desta seção.

# %%
camp = campaign.base_campanha()
f07 = F.features_em(CORTE_AJUSTE)[["user_id", "zero_treino_2m"]]
cc = camp.merge(s07[["user_id", "persona", "segmento", "modalidade"]], on="user_id", how="inner").merge(f07, on="user_id", how="left")
cc["y"] = np.where(cc["plano"].eq("mensal"), cc["saiu"], cc["desligou_ou_saiu"]).astype(int)
cc["estrato"] = np.select([cc["plano"].eq("mensal"), cc["plano"].eq("anual") & cc["renovacao_ligada"] & cc["zero_treino_2m"].eq(0)],
                          ["mensal", "anual ligado ativo"], default="outros")
cc["grupo_seg"] = np.where(cc["persona"].eq("Rotina firme"), cc["modalidade"].map(S.NOME_MODALIDADE), cc["persona"])
linhas = []
for (est, gs), g in cc[cc["estrato"].ne("outros")].groupby(["estrato", "grupo_seg"]):
    ctrl = g.loc[g["grupo"].eq("controle"), "y"]
    for braco in (["desafio", "cupom"] if est == "mensal" else ["desafio"]):
        yb = g.loc[g["grupo"].eq(braco), "y"]
        if len(yb) < 30 or len(ctrl) < 30:
            continue
        e = C.diff_ic(yb, ctrl)
        e["p"] = float(2 * (1 - st.norm.cdf(abs(e["z"])))) if e["z"] == e["z"] else None
        linhas.append({"estrato": est, "grupo": gs, "braco": braco, **e})
ef = pd.DataFrame(linhas)
ef["p_holm"] = holm(ef["p"].values)
ef["sig_holm"] = ef["p_holm"] < 0.05
ef["leitura"] = np.where(ef["n_braco"] < 100, "sem leitura (n < 100)", np.where(ef["sig_holm"], "significativo após Holm",
                         np.where(ef["ic_hi_pp"] < 0, "sinal (IC < 0), n.s. após Holm", "n.s.")))
ef[["estrato", "grupo", "braco", "n_braco", "n_controle", "taxa_controle", "dif_pp", "ic_lo_pp", "ic_hi_pp", "p_holm", "leitura"]]

# %%
d = ef[(ef["braco"].eq("desafio")) & (ef["n_braco"] >= 100)].copy()
ordem_g = ["Corrida", "Pedal", "Caminhada", "Força", "Estúdio", "Treina em companhia", "Perdendo o ritmo", "Em pausa"]
b = alt.Chart(d).encode(y=alt.Y("grupo:N", sort=ordem_g, title=None, axis=alt.Axis(labelLimit=220, labelFontSize=13)))
g = alt.layer(b.mark_rule(strokeWidth=2, color=viz.DATA["retencao"]).encode(x=alt.X("ic_lo_pp:Q", title="Efeito do desafio na saída (p.p.; negativo = retém)"), x2="ic_hi_pp:Q"),
              b.mark_point(size=110, color=viz.DATA["retencao"]).encode(x="dif_pp:Q", fill=alt.condition("datum.sig_holm", alt.value(viz.DATA["retencao"]), alt.value("white"))),
              b.mark_rule(color=viz.MUTED, strokeDash=[4, 4]).encode(x=alt.datum(0), y=alt.value(0), y2=alt.value(230))
              ).properties(width=330, height=230).facet(column=alt.Column("estrato:N", title=None)).properties(
    title=alt.TitleParams("O desafio retém na mesma direção em quase todo esporte",
                          subtitle="Desafio × controle por modalidade, campanha de 10/08, IC95% · ponto oco = n.s. após Holm · n ≥ 100 por braço · exploratório"))
viz.save_svg(g, "16_campanha_modalidade")
display(SVG(filename=str(viz.FIG / "16_campanha_modalidade.svg")))

# %% [markdown]
# **Leitura.** Nenhuma modalidade inverte o sinal do desafio nos dois estratos em que ele é a oferta padrão: a decisão
# "qual oferta" continua sendo do estrato (decisões 28 e 29). O que o segmento muda é o **conteúdo** do desafio e o
# tom. A diferença de efeito entre esportes fica como hipótese para o experimento E1, lido por segmento.

# %% [markdown]
# ## 6b. Números de apoio ao Report da S5 (acréscimos; nenhuma chave anterior muda)
#
# - churn observado por **nível** da árvore (persona, modalidade) e por **faixa de risco**, para mostrar que cada nível
#   separa o risco e que a faixa vinda do score bate com o que de fato saiu;
# - teste de independência só **dentro de Rotina firme**: abrir a persona de 73% se justifica?
# - nível 2 sozinho (8 grupos) na variância do score e no AUC, e a **diferença pareada de AUC** entre as tabelas
#   (mesmas reamostras), para dizer com honestidade se o ganho de ordenação é significativo.

# %%
N2 = {sid: ("corrida" if sid.startswith("corrida_") else sid) for sid in S.IDS}
FAIXA = dict(zip(risco["segmento_id"], risco["faixa"]))
for d_ in (hist, oot, a):
    d_["grupo_n2"] = d_["segmento"].astype(str).map(N2)
hist["faixa_seg"] = hist["segmento"].astype(str).map(FAIXA)

def _por(col, valores):
    return {str(v): {p: S.taxa_ic(hist.loc[hist[col].astype(str).eq(str(v)) & hist["publico"].eq(p), "rotulo"])
                     for p in M.PUBLICOS_RISCO} for v in valores}

nivel1_churn = _por("persona", ["Rotina firme", "Treina em companhia", "Perdendo o ritmo", "Em pausa"])
nivel2_churn = _por("grupo_n2", S.MODALIDADES)
faixas_churn = _por("faixa_seg", ["alto", "médio", "baixo"])
rf = hist[hist["persona"].eq("Rotina firme")]
rf_interno = {}
for pub in M.PUBLICOS_RISCO:
    d_ = rf[rf["publico"].eq(pub)]
    tab = pd.crosstab(d_["segmento"].astype(str), d_["rotulo"])
    chi2, p_, gl, _ = st.chi2_contingency(tab)
    tx = d_.groupby(d_["segmento"].astype(str))["rotulo"].mean()
    rf_interno[pub] = {"chi2": float(chi2), "gl": int(gl), "p": float(p_), "n": int(len(d_)),
                       "taxa_min": float(tx.min()), "segmento_min": S.NOME[tx.idxmin()],
                       "taxa_max": float(tx.max()), "segmento_max": S.NOME[tx.idxmax()]}

eta_n2 = {pub: S.eta2(a.loc[a["publico"].eq(pub), "p_churn"], a.loc[a["publico"].eq(pub), "grupo_n2"])
          for pub in M.PUBLICOS_RISCO}
tx_n2 = hist.groupby(["publico", "grupo_n2"])["rotulo"].mean()
oot["s_n2"] = [tx_n2.get((p, g), tx_pub[p]) for p, g in zip(oot["publico"], oot["grupo_n2"])]

def auc_dif(ca, cb, n_boot=1000):
    """Diferença pareada de AUC (ca − cb) no teste fora do tempo, mesmas reamostras e mesmos pesos IPW."""
    y, w, sa, sb = oot["rotulo"].values, oot["peso_ipw"].values, oot[ca].values, oot[cb].values
    rng = np.random.RandomState(M.SEED)
    bs = []
    for _ in range(n_boot):
        i = rng.randint(0, len(y), len(y))
        bs.append(roc_auc_score(y[i], sa[i], sample_weight=w[i]) - roc_auc_score(y[i], sb[i], sample_weight=w[i]))
    lo, hi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
    return {"dif": float(roc_auc_score(y, sa, sample_weight=w) - roc_auc_score(y, sb, sample_weight=w)),
            "ic": [lo, hi], "ic_exclui_zero": bool(lo > 0 or hi < 0)}

apoio = {
    "nivel1_churn_hist": nivel1_churn, "nivel2_churn_hist": nivel2_churn, "faixas_churn_hist": faixas_churn,
    "rotina_firme_interno": rf_interno,
    "alinhamento_nivel2": {"n_grupos": int(len(set(N2.values()))), "eta2_score": eta_n2, "auc_oot": auc_ic("s_n2")},
    "auc_dif_pareada": {"segmento_11_vs_persona_4": auc_dif("s_seg", "s_per"),
                        "segmento_11_vs_so_publico": auc_dif("s_seg", "s_pub"),
                        "nivel2_vs_persona_4": auc_dif("s_n2", "s_per"),
                        "lightgbm_vs_segmento_11": auc_dif("p_lgbm_recal", "s_seg"),
                        "n_teste": int(len(oot))},
    "nao_perturbe_total": int(risco["nao_perturbe"].sum()),
    "contatados_total": int(risco["contatados"].sum()),
}
apoio

# %% [markdown]
# ## 7. Gravação em `results.json` (seção `segmentos`)

# %%
def _linhas(df):
    return [{k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items()} for r in df.to_dict("records")]

seg_out = []
hist_ix = ch_hist.set_index(["segmento_id", "publico"])
oot_ix = ch_oot.set_index(["segmento_id", "publico"])
for r in risco.to_dict("records"):
    sid = r["segmento_id"]
    r["n_0731"], r["pct_0731"] = int(tam.at[sid, "n_0731"]), float(tam.at[sid, "pct_0731"])
    r["n_0930"], r["pct_0930"] = int(tam.at[sid, "n_0930"]), float(tam.at[sid, "pct_0930"])
    for pub in M.PUBLICOS_RISCO:
        h, o = hist_ix.loc[(sid, pub)], oot_ix.loc[(sid, pub)]
        r[f"churn_hist_{pub}"] = {"taxa": h["taxa"], "ic_lo": h["ic_lo"], "ic_hi": h["ic_hi"], "n": int(h["n"]), "lift": h["lift"]}
        r[f"churn_oot_{pub}"] = {"taxa": o["taxa"], "n": int(o["n"]), "lift": o["lift"]}
    r["mapa_faixa"] = {k: float(mapa.at[sid, k]) if sid in mapa.index and mapa.at[sid, k] == mapa.at[sid, k] else None
                       for k in ["baixo", "médio", "alto"]}
    seg_out.append(r)
por_id = {r["segmento_id"]: r for r in seg_out}
fx = risco.groupby("faixa").agg(n=("n", "sum"), valor=("valor_em_risco_brl", "sum"), contatados=("contatados", "sum"))
RES = {
    "versao": 3,
    "motivo": "feedback do professor (aula de 09/11/2026): persona e segmentação de risco devem ser parecidas",
    "regras": {"nivel1": "4 personas v2 (k-means + Ward, notebook 04)",
               "nivel2": "modalidade principal (mais treinos em 3 meses) dentro de Rotina firme; funcional + HIIT + yoga = estúdio",
               "nivel3": "dentro de corrida: de prova (objetivo com data, por vir ou vencido há até 90 dias); "
                         "longão p95 até 8 km, de 8 a 16 km, acima de 16 km",
               "corte_km": list(S.CORTE_KM), "faixa_alto_lift": ALTO, "faixa_baixo_lift": BAIXO},
    "n_segmentos": len(S.IDS), "n_0731": int(len(s07)), "n_0930": int(len(s09)),
    "lista": seg_out, "por_id": por_id,
    "maior_segmento": {"nome": tam.sort_values("pct_0930").iloc[-1]["segmento"], "pct_0930": float(tam["pct_0930"].max())},
    "nivel2": {m: {"nome": S.NOME_MODALIDADE[m], "n": int(niv2.at[m, "n"]), "pct_da_rotina_firme": float(niv2.at[m, "pct_da_rotina_firme"]),
                   "pct_da_base": float(niv2.at[m, "pct_da_base"]),
                   "pct_treinos_mediana": float(niv2.at[m, "pct_treinos_na_modalidade_mediana"])} for m in S.MODALIDADES},
    "nivel3": {S.IDS[i]: {"nome": S.NOME[S.IDS[i]], "n": int(niv3.at[S.NOME[S.IDS[i]], "n"]),
                          "pct_dos_corredores": float(niv3.at[S.NOME[S.IDS[i]], "pct_dos_corredores"]),
                          "longao_km_mediana": float(niv3.at[S.NOME[S.IDS[i]], "longao_km_mediana"]),
                          "km_semana_mediana": float(niv3.at[S.NOME[S.IDS[i]], "km_semana_mediana"])} for i in range(4)},
    "corredores": {"n": int(len(cor)), "pct_da_rotina_firme": float(len(cor) / len(firme)), "pct_da_base": float(len(cor) / len(s09))},
    "modalidades_por_pessoa_mediana": float(firme["n_modalidades"].median()),
    "churn_publico_hist": {p: float(tx_pub[p]) for p in M.PUBLICOS_RISCO},
    "p_publico_0930": {p: float(ref_pub[p]) for p in M.PUBLICOS_RISCO},
    "independencia": indep, "estabilidade_ranking_P1_spearman": estab,
    "previsto_x_observado_spearman": rho,
    "alinhamento": {"eta2_score": eta, "auc_oot": auc, "concentracao": conc},
    "faixas": {k: {"n": int(v["n"]), "pct_base": float(v["n"] / len(a)), "valor_em_risco_brl": float(v["valor"]),
                   "pct_valor_em_risco": float(v["valor"] / risco["valor_em_risco_brl"].sum()), "contatados": int(v["contatados"]),
                   "segmentos": list(risco.loc[risco["faixa"].eq(k), "segmento"])} for k, v in fx.iterrows()},
    "valor_em_risco_total_brl": float(risco["valor_em_risco_brl"].sum()),
    "esporte_no_modelo": esporte_modelo,
    "campanha_modalidade": {"linhas": _linhas(ef), "n_testes": int(len(ef)),
                            "nota": "exploratório; Holm sobre os testes desta seção; n < 100 por braço = sem leitura"},
    "limitacoes": [
        "Modalidade principal não é modalidade única: ela concentra cerca de 60% dos treinos da pessoa.",
        "O objetivo com data vem de regex sobre o onboarding; não distingue prova de corrida de outro compromisso.",
        "Cortes de 8 e 16 km são escolha de leitura (5 km, 10 km, longa); a árvore de decisão sugere corte próximo de 11 km.",
        "Churn por segmento é descritivo: aponta onde o risco mora, não a causa. Os drivers levam a marca [H].",
        "A resposta à campanha por modalidade é exploratória e fica para o experimento E1 confirmar.",
    ],
}
RES.update(apoio)  # acréscimos da seção 6b
viz.record("segmentos", RES)
viz.merge_results()
print("gravado: outputs/results/segmentos.json;", len(seg_out), "segmentos")
pd.DataFrame(seg_out)[["segmento", "n_0930", "pct_0930", "p_P1", "p_P2", "lift", "faixa", "pct_valor_em_risco"]]

# %% [markdown]
# ## 8. Tempo de casa: ser ativo há duas semanas não é ser ativo há dois anos
#
# Observação do grupo (09/11): o segmento diz **o que** a pessoa faz; falta dizer **há quanto tempo** ela é assinante.
# O tempo de casa já é uma das variáveis mais fortes do modelo de risco (SHAP, notebook 08). Aqui ele entra na
# leitura como uma **fase**, cruzada com o segmento, em vez de mais um nível da árvore (11 × 3 células ficariam
# pequenas demais para ler):
# - **Chegando:** até 6 meses de assinatura vigente;
# - **Firmando:** de 6 a 24 meses;
# - **Veterano:** 24 meses ou mais.
#
# Os cortes de 6 e 24 meses vêm da curva: no mensal a saída fica perto de 22% até os 6 meses e cai a cada faixa depois.

# %%
FASES = ["Chegando (até 6 meses)", "Firmando (6 a 24 meses)", "Veterano (2 anos ou mais)"]
def fase_de(meses):
    return pd.cut(meses, [-1, 6, 24, 1e9], labels=FASES).astype(str)

tc = pd.concat([F.features_em(c)[["user_id", "tempo_casa_meses"]].assign(corte=c) for c in cortes_hist], ignore_index=True)
ht = hist.merge(tc, on=["user_id", "corte"], how="left")
ht["fase"] = fase_de(ht["tempo_casa_meses"])
ORD_FINA = ["até 1 mês", "1 a 3 meses", "3 a 6 meses", "6 a 12 meses", "1 a 2 anos", "2 anos ou mais"]
ht["faixa_fina"] = pd.cut(ht["tempo_casa_meses"], [-1, 1, 3, 6, 12, 24, 1e9], labels=ORD_FINA).astype(str)
curva_tc = {p: [{"faixa": f, **S.taxa_ic(ht.loc[ht.publico.eq(p) & ht.faixa_fina.eq(f), "rotulo"])} for f in ORD_FINA] for p in M.PUBLICOS_RISCO}
fase_pub = {p: {f: S.taxa_ic(ht.loc[ht.publico.eq(p) & ht.fase.eq(f), "rotulo"]) for f in FASES} for p in M.PUBLICOS_RISCO}
pd.DataFrame({p: {r["faixa"]: r["taxa"] for r in curva_tc[p]} for p in M.PUBLICOS_RISCO}).reindex(ORD_FINA)

# %%
# Segmento × fase: saída observada (cortes de jan a mai) e tamanho de cada célula
cel = []
for p in M.PUBLICOS_RISCO:
    for sid in S.IDS:
        for f in FASES:
            x = ht[ht.publico.eq(p) & ht.segmento.astype(str).eq(sid) & ht.fase.eq(f)]
            cel.append({"publico": p, "segmento_id": sid, "segmento": S.NOME[sid], "fase": f, **S.taxa_ic(x["rotulo"])})
cel = pd.DataFrame(cel)
cel["leitura"] = np.where(cel["n"] >= 100, "ok", "sem leitura (n < 100)")
cel[cel.publico.eq("P1")].pivot(index="segmento", columns="fase", values="taxa").reindex(ORDEM)[FASES].round(3)

# %%
# O segmento continua separando o risco DENTRO de cada fase?
dentro = {}
for p in M.PUBLICOS_RISCO:
    geral = ht[ht.publico.eq(p)].groupby(ht["segmento"].astype(str))["rotulo"].mean()
    dentro[p] = {}
    for f in FASES:
        c_ = cel[cel.publico.eq(p) & cel.fase.eq(f) & (cel.n >= 100)].set_index("segmento_id")["taxa"]
        dentro[p][f] = {"spearman_com_o_ranking_geral": float(st.spearmanr(c_, geral.reindex(c_.index))[0]),
                        "segmentos_com_leitura": int(len(c_)), "min": float(c_.min()), "max": float(c_.max())}
# O corredor de prova é quase só gente chegando: o objetivo com data vem do cadastro
prova = ht[ht.segmento.astype(str).eq("corrida_prova")]
prova_fase = prova["fase"].value_counts(normalize=True).reindex(FASES).fillna(0)
comp = {}
for p in M.PUBLICOS_RISCO:
    ch = ht[ht.publico.eq(p) & ht.fase.eq(FASES[0])]
    sg = ch["segmento"].astype(str)
    comp[p] = {"prova_chegando": S.taxa_ic(ch.loc[sg.eq("corrida_prova"), "rotulo"]),
               "demais_corredores_chegando": S.taxa_ic(ch.loc[sg.isin(["corrida_longa", "corrida_10k", "corrida_5k"]), "rotulo"]),
               "todos_chegando": S.taxa_ic(ch["rotulo"])}
print(dentro); print(prova_fase.round(3).to_dict()); print(comp)

# %%
# Hoje (30/09): quanta gente em cada fase, risco previsto e valor em risco; e quanto a fase acrescenta ao segmento
f09 = pd.read_parquet(CACHE / "features_30_09.parquet")[["user_id", "tempo_casa_meses"]]
a2 = a.merge(f09, on="user_id", how="left")
a2["fase"] = fase_de(a2["tempo_casa_meses"])
hoje = {}
for f in FASES:
    x = a2[a2.fase.eq(f)]
    hoje[f] = {"n": int(len(x)), "pct_base": float(len(x) / len(a2)),
               "p_P1": float(x.loc[x.publico.eq("P1"), "p_churn"].mean()), "p_P2": float(x.loc[x.publico.eq("P2"), "p_churn"].mean()),
               "valor_em_risco_brl": float(x["valor_em_risco"].sum()),
               "pct_valor_em_risco": float(x["valor_em_risco"].sum() / a2["valor_em_risco"].sum())}
seg_fase_hoje = a2.groupby([a2["segmento"].astype(str), "fase"]).size().unstack(fill_value=0).reindex(S.IDS)[FASES]
a2["seg_fase"] = a2["segmento"].astype(str) + "|" + a2["fase"]
eta_tc = {p: {"segmento_11": S.eta2(a2.loc[a2.publico.eq(p), "p_churn"], a2.loc[a2.publico.eq(p), "segmento"]),
              "fase_3": S.eta2(a2.loc[a2.publico.eq(p), "p_churn"], a2.loc[a2.publico.eq(p), "fase"]),
              "segmento_x_fase": S.eta2(a2.loc[a2.publico.eq(p), "p_churn"], a2.loc[a2.publico.eq(p), "seg_fase"])} for p in M.PUBLICOS_RISCO}
# AUC fora do tempo com a tabela segmento × fase (taxas de jan a mai aplicadas ao controle de 31/07)
f07t = F.features_em(CORTE_AJUSTE)[["user_id", "tempo_casa_meses"]]
oo = oot.merge(f07t, on="user_id", how="left")
oo["fase"] = fase_de(oo["tempo_casa_meses"])
tx_sf = ht.groupby(["publico", ht["segmento"].astype(str), "fase"])["rotulo"].agg(["mean", "size"])
def _sf(p, s, f):
    k = (p, str(s), f)
    return tx_sf.at[k, "mean"] if k in tx_sf.index and tx_sf.at[k, "size"] >= 100 else np.nan
oo["s_sf"] = [_sf(p, s, f) for p, s, f in zip(oo["publico"], oo["segmento"], oo["fase"])]
oo["s_sf"] = oo["s_sf"].fillna(oo["s_seg"])
tx_f = ht.groupby(["publico", "fase"])["rotulo"].mean()
oo["s_f"] = [tx_f.get((p, f), tx_pub[p]) for p, f in zip(oo["publico"], oo["fase"])]
def _auc(col, n_boot=1000):
    y, s, w = oo["rotulo"].values, oo[col].values, oo["peso_ipw"].values
    rng = np.random.RandomState(M.SEED)
    bs = []
    for _ in range(n_boot):
        i = rng.randint(0, len(y), len(y))
        bs.append(roc_auc_score(y[i], s[i], sample_weight=w[i]))
    return {"auc": float(roc_auc_score(y, s, sample_weight=w)), "ic": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
auc_tc = {"fase_3": _auc("s_f"), "segmento_11": _auc("s_seg"), "segmento_x_fase": _auc("s_sf"), "lightgbm": _auc("p_lgbm_recal")}
print(hoje); print(eta_tc); print(auc_tc)

# %%
d = cel[cel.n >= 100].copy()
d["publico_nome"] = d["publico"].map({"P1": "Mensal (P1)", "P2": "Anual com renovação ligada (P2)"})
d["fase_curta"] = d["fase"].str.replace(r" \(.*", "", regex=True)
hm = alt.Chart(d).encode(y=alt.Y("segmento:N", sort=ORDEM, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=13)),
                         x=alt.X("fase_curta:N", sort=["Chegando", "Firmando", "Veterano"], title="Tempo de casa", axis=alt.Axis(labelAngle=0, labelFontSize=13)))
g = alt.layer(hm.mark_rect().encode(color=alt.Color("taxa:Q", scale=alt.Scale(scheme="orangered", domain=[0.05, 0.42]), legend=None)),
              hm.mark_text(fontSize=14, fontWeight=600).encode(text=alt.Text("taxa:Q", format=".0%"),
                                                              color=alt.condition("datum.taxa > 0.27", alt.value("white"), alt.value(viz.INK)))
              ).properties(width=300, height=340).facet(
    column=alt.Column("publico_nome:N", title=None, sort=["Mensal (P1)", "Anual com renovação ligada (P2)"])).properties(
    title=alt.TitleParams("O tempo de casa corta o risco dentro de cada segmento",
                          subtitle="Saída em 60 dias por segmento e tempo de casa, cortes de jan a mai/26 · células com menos de 100 pessoas ficam em branco"))
viz.save_svg(g, "16_segmento_fase")
display(SVG(filename=str(viz.FIG / "16_segmento_fase.svg")))

# %%
d = pd.DataFrame([{"publico": {"P1": "Mensal (P1)", "P2": "Anual ligado (P2)"}[p], **r} for p in M.PUBLICOS_RISCO for r in curva_tc[p]])
b = alt.Chart(d).encode(x=alt.X("faixa:N", sort=ORD_FINA, title="Tempo de casa no corte", axis=alt.Axis(labelAngle=0, labelFontSize=12)),
                        color=alt.Color("publico:N", scale=alt.Scale(range=[viz.DATA["valor"], viz.DATA["risco"]]), legend=alt.Legend(title=None, orient="top")))
g = (b.mark_line(strokeWidth=3).encode(y=alt.Y("taxa:Q", title="Saída em 60 dias", axis=alt.Axis(format=".0%"), scale=alt.Scale(domain=[0, 0.28])))
     + b.mark_point(filled=True, size=90).encode(y="taxa:Q") + b.mark_rule(strokeWidth=2).encode(y="ic_lo:Q", y2="ic_hi:Q")
     ).properties(width=620, height=300, title=alt.TitleParams("Quem passa dos seis meses sai cada vez menos",
                                                                subtitle="Saída em 60 dias por tempo de casa, cortes de jan a mai/26, IC95%"))
viz.save_svg(g, "16_tempo_de_casa")
display(SVG(filename=str(viz.FIG / "16_tempo_de_casa.svg")))

# %% [markdown]
# **Leitura.** O tempo de casa é um segundo eixo do risco, independente do esporte: dentro de quase todo segmento,
# quem está chegando sai mais que o veterano. O ranking dos segmentos se mantém dentro de cada fase, então as duas
# leituras se somam. Dois cuidados: (1) o **corredor de prova é quase todo de gente chegando**, porque o objetivo com
# data vem do cadastro; parte do risco dele é risco de recém-chegado, e a comparação justa é com os outros corredores
# na mesma fase; (2) tempo de casa é o da assinatura vigente: quem saiu e voltou recomeça a contagem.

# %%
def _cel(p, sid, f):
    r = cel[cel.publico.eq(p) & cel.segmento_id.eq(sid) & cel.fase.eq(f)].iloc[0]
    return {"taxa": None if r["n"] < 100 else float(r["taxa"]), "n": int(r["n"])}

viz.record("segmentos", {"tempo_de_casa": {
    "fases": FASES, "regra": "tempo da assinatura vigente no corte: até 6 meses, de 6 a 24 meses, 24 meses ou mais",
    "curva": curva_tc, "fase_publico": fase_pub,
    "razao_chegando_veterano": {p: fase_pub[p][FASES[0]]["taxa"] / fase_pub[p][FASES[2]]["taxa"] for p in M.PUBLICOS_RISCO},
    "por_segmento": {sid: {p: {f: _cel(p, sid, f) for f in FASES} for p in M.PUBLICOS_RISCO} for sid in S.IDS},
    "ranking_dentro_da_fase": dentro,
    "corredor_de_prova": {"pct_por_fase": {f: float(prova_fase[f]) for f in FASES}, "comparacao_chegando": comp},
    "hoje_0930": hoje, "segmento_x_fase_n_0930": {sid: {f: int(seg_fase_hoje.at[sid, f]) for f in FASES} for sid in S.IDS},
    "eta2_score": eta_tc, "auc_oot": auc_tc,
    "limitacoes": ["Tempo de casa é o da assinatura vigente: quem saiu e voltou recomeça a contagem.",
                   "O corredor de prova é quase todo de assinantes chegando (o objetivo com data vem do cadastro): parte do seu risco é risco de recém-chegado.",
                   "Células segmento × fase com menos de 100 pessoas ficam sem leitura."]}})
viz.merge_results()
print("gravado: segmentos.tempo_de_casa")
