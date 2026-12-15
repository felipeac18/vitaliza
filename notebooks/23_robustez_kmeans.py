# %% [markdown]
# # 23 · Robustez do k-means: variáveis, caudas e escolha do k
#
# **Pergunta:** as 4 personas do notebook 04 se sustentam quando mudamos as escolhas que o feedback da parcial
# questionou? Este notebook **produz evidência e não escolhe**: a decisão sobre qual segmentação fica é do grupo e vai
# para o `decisoes.md` (issue #2).
#
# **O que é testado**
# 1. Distribuição de cada variável antes de agrupar: caudas e variáveis quase sempre zeradas.
# 2. Correlação entre as variáveis de intensidade (dias ativos, minutos e sessões no app).
# 3. Quatro versões do agrupamento, de k = 2 a 8, com inércia (cotovelo) e silhueta:
#    - **A · atual:** as 8 variáveis do notebook 04;
#    - **B · uma medida de intensidade:** sem minutos e sem sessões (fica dias ativos);
#    - **C · sem companhia:** sem treinos com companhia;
#    - **D · B e C juntas.**
# 4. Para cada versão: com o mesmo caminho do notebook 04 (k = 5 e fusão em 4 por Ward) e com o k de maior silhueta,
#    quanto a partição concorda com as personas atuais (ARI) e para onde vai cada persona.
# 5. A fusão de ar livre e indoor dentro da Rotina firme.
#
# **Coorte:** ativos em 31/07 (corte 01/08 00:00), a mesma de ajuste do notebook 04.

# %%
import sys; sys.path.insert(0, "../src")
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

from vitaliza import viz
from vitaliza import features as F
from vitaliza import clusters as C

pd.set_option("display.width", 200)
CORTE_AJUSTE = "2026-08-01"
KS = list(range(2, 9))

f0 = F.features_em(CORTE_AJUSTE)
atual = C.personas_v2(CORTE_AJUSTE, cortes=())[str(pd.Timestamp(CORTE_AJUSTE).date())]
f0 = f0.merge(atual[["user_id", "cluster", "persona"]], on="user_id", how="left")
print("Ativos em 31/07:", len(f0))
f0["persona"].value_counts()

# %% [markdown]
# ## 1. Distribuição de cada variável, antes de agrupar
#
# Quartis, percentis altos, máximo e a fração de zeros, na escala original.

# %%
V = F.KMEANS_VARS
q = f0[V].quantile([0, .25, .5, .75, .95, .99, 1]).T
q.columns = ["mín", "Q1", "mediana", "Q3", "p95", "p99", "máx"]
q["% zero"] = (f0[V] == 0).mean()
q["% vazio"] = f0[V].isna().mean()
q["máx ÷ p99"] = q["máx"] / q["p99"].replace(0, np.nan)
q.round(2)

# %%
def hist_long(df, cols, log=False, bins=30):
    out = []
    for c in cols:
        x = df[c].dropna().astype(float)
        if log and c in F.LOG_VARS:
            x = np.log1p(x)
        cnt, ed = np.histogram(x, bins=bins)
        out.append(pd.DataFrame({"variavel": F.ROTULO.get(c, c), "ini": ed[:-1], "fim": ed[1:], "n": cnt}))
    return pd.concat(out, ignore_index=True)

def grade(h, titulo):
    return alt.Chart(h).mark_bar(color=viz.DATA["valor"]).encode(
        x=alt.X("ini:Q", title=None), x2="fim:Q", y=alt.Y("n:Q", title="pessoas"),
    ).properties(width=200, height=110).facet(facet=alt.Facet("variavel:N", title=None), columns=4).resolve_scale(
        x="independent", y="independent").properties(title=titulo)

grade(hist_long(f0, V), "Escala original: caudas longas e muitos zeros")

# %%
grade(hist_long(f0, V, log=True), "Depois do log1p nas contagens (como entra no k-means)")

# %% [markdown]
# ## 2. Correlação entre as variáveis, na escala em que entram no k-means

# %%
X0, _ = F.matriz(f0)
corr = X0.corr()
corr.round(2)

# %%
par = [("dias_ativos_mes", "minutos_mes"), ("dias_ativos_mes", "sessoes_app_mes"), ("minutos_mes", "sessoes_app_mes")]
pd.Series({f"{a} × {b}": corr.loc[a, b] for a, b in par}, name="correlação").round(2).to_frame()

# %% [markdown]
# ## 3. Quatro versões, k = 2 a 8: cotovelo e silhueta
#
# Mesmo método do notebook 04: log1p nas contagens, padronização, k-means com 20 inicializações e semente 42,
# silhueta numa amostra fixa de 6.000 pessoas.

# %%
VERSOES = {
    "A · atual": V,
    "B · uma medida de intensidade": [v for v in V if v not in ("minutos_mes", "sessoes_app_mes")],
    "C · sem companhia": [v for v in V if v != "treinos_companhia_3m"],
    "D · B e C": [v for v in V if v not in ("minutos_mes", "sessoes_app_mes", "treinos_companhia_3m")],
}
fits, linhas = {}, []
for nome, vs in VERSOES.items():
    fit = C.ajustar(f0, ks=KS, vars=vs)
    fits[nome] = fit
    for k in KS:
        linhas.append({"versao": nome, "k": k, "inercia": float(fit["modelos"][k].inertia_), "silhueta": fit["silhueta"][k]})
grade_k = pd.DataFrame(linhas)
grade_k["queda_inercia_pct"] = grade_k.groupby("versao")["inercia"].pct_change().mul(-1)
grade_k.pivot(index="k", columns="versao", values="silhueta").round(3)

# %%
base = alt.Chart(grade_k).encode(x=alt.X("k:O", title="k"), color=alt.Color("versao:N", title="versão"))
cot = base.mark_line(point=True).encode(y=alt.Y("queda_inercia_pct:Q", axis=alt.Axis(format="%"),
                                                 title="queda da inércia ao somar 1 grupo")).properties(
    width=300, height=220, title="Cotovelo")
sil = base.mark_line(point=True).encode(y=alt.Y("silhueta:Q", title="silhueta")).properties(
    width=300, height=220, title="Silhueta")
cot | sil

# %%
k_sil = grade_k.loc[grade_k.groupby("versao")["silhueta"].idxmax(), ["versao", "k", "silhueta"]].set_index("versao")
k_sil.rename(columns={"k": "k de maior silhueta"}).round(3)

# %% [markdown]
# ## 4. As personas aparecem nas outras versões?
#
# Duas leituras por versão:
# - **caminho do notebook 04:** k = 5 e fusão dos centróides em 4 grupos por Ward;
# - **k de maior silhueta**, sem fusão.
#
# O ARI compara cada partição com as personas atuais (1 = mesma partição, 0 = acaso). A tabela de cruzamento mostra
# para onde vai cada persona. A média de treinos com companhia por grupo diz se um grupo "de companhia" aparece mesmo
# quando a variável não entra no agrupamento.

# %%
def particoes(nome):
    fit = fits[nome]
    km5 = fit["modelos"][5]
    fus, _ = C.fundir_ward(km5.cluster_centers_, 4)
    p_ward = fus[km5.labels_]
    k_best = int(k_sil.loc[nome, "k"])
    p_best = fit["modelos"][k_best].labels_
    return {"k=5 + Ward": p_ward, f"k={k_best} (maior silhueta)": p_best}

ari, cruz = {}, {}
for nome in VERSOES:
    for tipo, p in particoes(nome).items():
        ari[(nome, tipo)] = adjusted_rand_score(f0["persona"], p)
        t = pd.crosstab(f0["persona"], pd.Series(p, name="grupo", index=f0.index))
        t.loc["média treinos com companhia (3m)"] = f0.groupby(p)["treinos_companhia_3m"].mean().round(2)
        t.loc["tamanho do grupo (%)"] = (pd.Series(p).value_counts(normalize=True).sort_index() * 100).round(1).values
        cruz[(nome, tipo)] = t
pd.Series(ari, name="ARI contra as personas atuais").round(3).to_frame()

# %%
for chave, t in cruz.items():
    print(" · ".join(chave))
    display(t)

# %% [markdown]
# ## 5. Rotina firme: ar livre e indoor
#
# No notebook 04, o k = 5 tem dois grupos que a Ward junta em "Rotina firme". A tabela mostra os centróides dos 5
# grupos (em desvios-padrão) e em qual persona cada um termina.

# %%
fitA = fits["A · atual"]
cent = pd.DataFrame(fitA["modelos"][5].cluster_centers_, columns=fitA["vars"]).round(2)
cent["n"] = pd.Series(fitA["modelos"][5].labels_).value_counts().sort_index()
cent["persona"] = f0.groupby("cluster")["persona"].agg(lambda s: s.mode().iat[0])
cent

# %%
rot = f0[f0["persona"].eq("Rotina firme")]
print("Rotina firme:", len(rot), "pessoas,", viz.pct(len(rot) / len(f0)), "da coorte")
rot.groupby("cluster")[["pct_ar_livre", "dias_ativos_mes", "minutos_mes", "relogio"]].median().round(2).assign(
    n=rot.groupby("cluster").size())

# %% [markdown]
# ## Leitura (fatos, sem escolha)
#
# - **Caudas e zeros.** Minutos/mês vai de mediana 370 a máximo 3.311; treinos com companhia é zero para 93% da coorte
#   (mediana e Q3 iguais a zero, máximo 23). O log1p encurta as caudas, mas não muda o fato de a variável de companhia
#   ser quase sempre zero.
# - **Intensidade.** Dias ativos e minutos têm correlação de 0,93; com sessões, 0,72 e 0,64. Tirar minutos e sessões
#   (versão B) mantém as personas quase iguais pelo caminho do notebook 04 (ARI 0,90).
# - **Treina em companhia depende de uma variável.** Sem a variável de companhia (versões C e D), nenhum grupo fica
#   com média alta de treinos com companhia: as 732 pessoas se espalham pelos grupos de rotina (ARI 0,51 e 0,45).
# - **Em pausa aparece em todas as versões**, com 95% ou mais das pessoas no mesmo grupo, inclusive quando o k sai da
#   silhueta (2.046 pessoas juntas com k = 3 e com k = 2).
# - **Perdendo o ritmo depende de k ≥ 5.** Pelo caminho do notebook 04 (k = 5 e Ward) ele aparece com 81% (versão D)
#   a 95% (versão C) das pessoas juntas. Quando o k sai da silhueta, é absorvido: na versão atual com k = 3, 1.033 das
#   1.388 pessoas (74%) vão para o grupo da Rotina firme; na versão C com k = 2, 1.043 (75%).
# - **Rotina firme.** Nas versões C e D, ela se divide em dois grupos (cerca de 57% e 19% da coorte). Essa divisão não
#   foi caracterizada aqui (não é o corte ar livre × indoor da versão atual, de 40% e 31%).
# - **Escolha do k.** A maior silhueta muda com a versão: k = 3 na atual (0,337), 2 sem companhia (0,348, a maior de
#   todas), 8 com uma medida de intensidade e 7 nas duas mudanças juntas. Nas versões B e D o "k de maior silhueta" é
#   um empate: de k = 5 a 8 (B) e de 4 a 7 (D) a silhueta varia 0,003 a 0,005, com uma semente e amostra de 6.000.
#   É um platô, não um vencedor. As silhuetas ficam entre 0,19 e 0,35: fronteiras suaves em todas as versões.
# - **Limite desta análise.** As versões B, C e D não passaram pela estabilidade do notebook 04 (sementes e
#   reamostras); os números delas valem para uma semente.

# %% [markdown]
# ## 6. O que o grupo decidiu
#
# Decisão 126 do `decisoes.md` (15/12), com os números acima:
#
# 1. **Intensidade:** ficam as três medidas. A versão com uma só dá quase as mesmas personas (ARI 0,90), então trocar
#    não muda a decisão e mexeria em política, mensagens e ROI.
# 2. **Companhia:** a variável fica. "Treina em companhia" passa a ser descrito como **regra declarada** (quem tem
#    treino acompanhado), não como descoberta estatística, porque some quando a variável sai.
# 3. **k ≥ 4:** mantido como restrição de negócio declarada (4 personas), não como achado dos dados.
# 4. **Ar livre e indoor:** continuam fundidos na Rotina firme; a abertura por modalidade é feita pelos segmentos de
#    risco (notebook 16).
# 5. **Caudas:** log1p mantido.
#
# "Perdendo o ritmo" passa a ser lido como **alerta** (queda de tendência antes da saída), porque só se separa com
# k ≥ 5. Ninguém muda de grupo e nenhum número da entrega muda.

# %%
viz.record("robustez_kmeans", {
    "coorte": {"corte": CORTE_AJUSTE, "n": int(len(f0))},
    "distribuicao": q.round(4).to_dict(orient="index"),
    "correlacao_intensidade": {f"{a}|{b}": float(corr.loc[a, b]) for a, b in par},
    "grade_k": grade_k.round(4).to_dict(orient="records"),
    "k_maior_silhueta": {n: int(r["k"]) for n, r in k_sil.iterrows()},
    "ari_vs_personas": {" | ".join(k): float(v) for k, v in ari.items()},
})
print("ok")
