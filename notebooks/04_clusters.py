# %% [markdown]
# # 04 · Clusters de comportamento e personas (v2)
#
# **Pergunta:** existem grupos de comportamento que mudam *como* falar com o assinante, e que não são genéricos?
# Uma persona só vale se (a) sai em ritmo diferente e (b) responde de forma diferente à campanha de 10/08.
#
# **Papel no plano (seções 1, 2 e 6):** a persona é a camada "como falar". Quem decide **se** contatar e **qual oferta**
# é o estrato plano × uso; o risco ordena a fila. "Mensalista de olho no preço" é rótulo de público, não persona.
#
# **Desenho**
# - Coorte de ajuste: ativos em 31/07/2026 (corte 01/08 00:00, pré-campanha), features só com dados < corte.
# - Mesmo scaler + centróides aplicados aos ativos em 30/09 (corte 01/10 00:00) para o tamanho atual.
# - Features de comportamento, sem plano e sem canal de cobrança; tempo de casa e relógio só descritivos.
# - k-means k = 3–8 (random_state = 42, n_init = 20), log1p nas contagens + padronização.
#
# **O que muda na v2 (resposta aos dois revisores)**
# 1. **Tendência corrigida:** média e tendência usam só o tempo em que a pessoa já era assinante, proporcional aos dias
#    do mês (`features.py`). Na v1 os meses antes da assinatura contavam como zero e inflavam a tendência de quem chegou há pouco.
# 2. **Grade de k de 3 a 8**, com silhueta e estabilidade (ARI entre 10 sementes e em 20 reamostragens de 80%).
# 3. **Fusão só por comportamento:** de k grupos para 4 personas por aglomeração hierárquica (Ward) dos centróides.
#    Churn e campanha entram **só depois**, como validação.
# 4. **Árvore rasa** com acurácia em holdout (30%, estratificado) e validação cruzada de 5 folds.
# 5. Subgrupos ("sotaques") da Rotina firme, cartões no mesmo padrão e sinal de lesão com a ressalva de viés de quem posta.

# %%
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt
from IPython.display import SVG, display
from scipy import stats as _st
from sklearn.metrics import adjusted_rand_score

from vitaliza import asof, io, viz
from vitaliza import features as F
from vitaliza import clusters as C
from vitaliza.campaign import holm

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 40)
CACHE = viz.REPO / "outputs" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
CORTE_AJUSTE, CORTE_ATUAL = "2026-08-01", "2026-10-01"

# %% [markdown]
# ## 1. Features na data de corte
#
# Achado de qualidade que muda a feature de frequência: `uso_mensal.csv` conta só treinos gravados **no app**.
# Quem tem Garmin ou Apple Watch aparece quase parado ali, mas treina normalmente no `atividades.parquet`.
# Por isso frequência, minutos, mix e companhia vêm do parquet (todas as origens); do `uso_mensal` só sai `sessoes_app`.

# %%
f0 = F.features_em(CORTE_AJUSTE)
um = io.uso_mensal()
um3 = um[um["mes"].isin(pd.period_range("2026-05", "2026-07", freq="M"))].groupby("user_id")["atividades"].sum()
chk = f0.assign(atividades_uso_mensal=f0["user_id"].map(um3).fillna(0))
qual = chk.groupby("relogio_tipo")[["atividades_uso_mensal", "treinos_3m"]].mean().round(1)
qual

# %%
print("Ativos em 31/07:", len(f0), "| variáveis do k-means:", F.KMEANS_VARS)
f0[F.KMEANS_VARS + ["meses_assinante_3m", "relogio", "tempo_casa_meses", "zero_treino_2m"]].describe().T.round(2)

# %% [markdown]
# **Checagem da correção da tendência.** Com a média proporcional ao tempo de assinante, a tendência de quem tem
# menos de 3 meses de casa deixa de ser sistematicamente positiva: quem entrou no último mês tem tendência 0 por construção
# (média = último mês). Tabela: tendência média por faixa de tempo de casa.

# %%
faixa = pd.cut(f0["tempo_casa_meses"], [0, 1, 2, 3, 6, 12, 1e9], right=False,
               labels=["< 1 m", "1–2 m", "2–3 m", "3–6 m", "6–12 m", "12+ m"])
tend_casa = f0.groupby(faixa)[["tendencia", "dias_ativos_mes", "meses_assinante_3m"]].mean().assign(
    n=f0.groupby(faixa).size()).round(3)
tend_casa

# %%
X0, _ = F.matriz(f0)
X0.corr().round(2)

# %% [markdown]
# Escolha das 8 variáveis (igual à v1): frequência (dias ativos/mês), tendência (último mês vs. média do período como
# assinante), minutos/mês, % ao ar livre (corrida, caminhada, pedal; o resto é vídeo/indoor), sessões no app/mês,
# conexões (seguidores + seguindo com `desde` < corte), posts no feed (3 meses) e treinos com companhia (3 meses, contagem).
# Relógio fica de fora do k-means (binário, equipamento, não comportamento). Sem treino, o % ao ar livre recebe a média da coorte.

# %% [markdown]
# ## 2. k-means, k = 3 a 8: silhueta e estabilidade
#
# - **Silhueta** numa amostra fixa de 6.000 linhas.
# - **ARI entre sementes:** 10 ajustes com random_state 0–9 (n_init = 20), ARI médio entre os 45 pares.
# - **ARI bootstrap:** 20 subamostras de 80% da coorte (sem reposição); cada uma é reajustada e comparada ao ajuste
#   cheio nas linhas comuns. Reporto média e percentil 10 (o p10 pega instabilidade que a média esconde).
#
# **Regra de escolha.** A regra fixada antes de olhar os grupos era: entre os k estáveis (ARI entre sementes ≥ 0,95 e
# p10 do bootstrap ≥ 0,90), o de maior silhueta. A exigência de **k ≥ 4** entrou **depois** (decisão 70, 07/11),
# quando a remoção dos treinos duplicados deixou k = 3 estável e a regra original passaria a escolhê-lo. É uma
# restrição de negócio (4 personas), declarada, e não um achado dos dados (ver a leitura do cotovelo abaixo e o
# notebook 23).

# %%
KS = list(range(3, 9))
fit = C.ajustar(f0, ks=KS)
est = pd.DataFrame({k: C.estabilidade(fit["Z"], k) for k in KS}).T
est.insert(0, "silhueta", pd.Series(fit["silhueta"]))
est["estavel"] = (est["ari_sementes_media"] >= 0.95) & (est["ari_boot_p10"] >= 0.90)
est.round(3)

# %%
# k < 4 não é elegível: a fusão vai de k grupos para 4 personas (decisão 70). Com a dedup de atividades (decisão 69),
# o p10 do bootstrap de k = 3 passou de 0,35 para 0,93 (1 de 20 reamostras ainda cai para ARI 0,35): k = 3 não muda.
K = int(est.loc[est["estavel"] & (est.index >= 4), "silhueta"].idxmax())
print("k escolhido:", K)

# %% [markdown]
# ### Cotovelo e silhueta lado a lado (k = 2 a 8)
#
# O método da aula: **inércia** (soma das distâncias ao centróide; o "cotovelo" é onde ela para de cair rápido) e
# **silhueta** (quão separados estão os grupos), de k = 2 a 8. k = 2 entra só nesta leitura (mesma semente, mesmo
# n_init e a mesma amostra de 6.000 linhas da silhueta); a grade de estabilidade continua em k = 3 a 8.

# %%
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_samples, silhouette_score
KS_COT = list(range(2, 9))
km2 = KMeans(n_clusters=2, random_state=C.SEED, n_init=20).fit(fit["Z"])
_idx_sil = np.random.RandomState(C.SEED).choice(len(fit["Z"]), size=min(6000, len(fit["Z"])), replace=False)
cot = pd.DataFrame({
    "inercia": {2: float(km2.inertia_), **{k: float(fit["modelos"][k].inertia_) for k in KS}},
    "silhueta": {2: float(silhouette_score(fit["Z"][_idx_sil], km2.labels_[_idx_sil])), **{k: fit["silhueta"][k] for k in KS}},
}).sort_index()
cot["queda_inercia_pct"] = -cot["inercia"].pct_change()   # quanto a inércia cai ao somar 1 grupo
cot["estavel"] = est["estavel"].reindex(cot.index)
K_SIL_MAX = int(cot["silhueta"].idxmax())
print("maior silhueta em k =", K_SIL_MAX, "| escolhido (k ≥ 4, estável):", K)
cot.round(3)

# %% [markdown]
# **Leitura.** O cotovelo não é nítido: cada grupo a mais tira 13–14% da inércia até k = 5 e só 10% e 7% depois,
# então a curva começa a achatar em k = 5. A silhueta é maior em k = 3 (0,34) e k = 2 (0,31), mas 2 ou 3 grupos não
# se dividem em 4 personas. Antes da remoção dos treinos duplicados (decisão 69), k = 3 era instável e saía sozinho
# da regra; depois dela, ficou estável e a regra antiga o escolheria. Por isso a regra passou a exigir k ≥ 4
# (decisão 70): é uma restrição de negócio (4 personas operáveis), declarada, não um achado dos dados. Entre 4 e 8,
# k = 5 tem a maior silhueta e é estável.

# %%
def perfil(km, f):
    t = pd.DataFrame(km.cluster_centers_, columns=fit["vars"]).round(2)
    g = f.assign(c=km.labels_).groupby("c")
    t["n"] = g.size()
    t["% anual"] = g["plano"].apply(lambda s: (s == "anual").mean()).round(2)
    t["tempo casa mediana (m)"] = g["tempo_casa_meses"].median().round(1)
    t["zero treino jun–jul"] = g["zero_treino_2m"].mean().round(2)
    return t

for k in KS:
    print(f"k = {k} · silhueta {fit['silhueta'][k]:.3f}")
    display(perfil(fit["modelos"][k], f0))

# %% [markdown]
# ## 3. De k grupos para 4 personas, só por comportamento
#
# Aglomeração hierárquica de Ward sobre os centróides padronizados do k escolhido, cortada em 4 grupos.
# Nada de churn nem de campanha neste passo. Duas checagens de robustez: (a) a mesma fusão a partir de k = 5, 6 e 7;
# (b) a alternativa "k = 4 direto".
#
# **Nomes por regra sobre os centróides fundidos (média ponderada pelo tamanho):** menor frequência → *Em pausa*;
# menor tendência → *Perdendo o ritmo*; dos dois restantes, o que se destaca por treino com companhia (z > 1) →
# *Treina em companhia*; se em vez disso um deles se destacar por tendência alta → *Começando agora*; o outro → *Rotina firme*.

# %%
km = fit["modelos"][K]
Zdf = pd.DataFrame(fit["Z"], columns=fit["vars"])
fus, L = C.fundir_ward(km.cluster_centers_, 4)
print("Ward (cluster → grupo fundido):", dict(enumerate(fus)))

lab_fus = pd.Series(fus[km.labels_])
cen_f = Zdf.groupby(lab_fus.values).mean()
g_pausa = int(cen_f["dias_ativos_mes"].idxmin())
resto = cen_f.drop(index=g_pausa)
g_queda = int(resto["tendencia"].idxmin())
resto = resto.drop(index=g_queda)
if resto["treinos_companhia_3m"].max() > 1:
    g_1 = int(resto["treinos_companhia_3m"].idxmax()); NOME_1 = "Treina em companhia"
else:
    g_1 = int(resto["tendencia"].idxmax()); NOME_1 = "Começando agora"
g_rot = int(resto.drop(index=g_1).index[0])
NOMES = ["Rotina firme", NOME_1, "Perdendo o ritmo", "Em pausa"]
fus_para_persona = {g_rot: 0, g_1: 1, g_queda: 2, g_pausa: 3}
mapa = {c: fus_para_persona[int(fus[c])] for c in range(K)}
print({c: NOMES[p] for c, p in mapa.items()})
cen_f.rename(index={g: NOMES[p] for g, p in fus_para_persona.items()}).round(2)

# %%
# Robustez (a): Ward a partir de outros k dá a mesma partição em 4?
pid = pd.Series(km.labels_).map(mapa).values
rob = {}
for k in KS:
    if k <= 4:
        continue
    kmk = fit["modelos"][k]
    fk, _ = C.fundir_ward(kmk.cluster_centers_, 4)
    rob[k] = adjusted_rand_score(pid, fk[kmk.labels_])
# Robustez (b): k = 4 direto
rob["k=4 direto"] = adjusted_rand_score(pid, fit["modelos"][4].labels_)
rob = pd.Series(rob, name="ARI vs. personas v2")
rob.round(3)

# %%
pd.crosstab(pd.Series(fit["modelos"][4].labels_, name="k=4 direto"), pd.Series(pid, name="persona v2").map(dict(enumerate(NOMES))))

# %% [markdown]
# **Leitura da fusão.** A Ward a partir de k = 6 e 7 chega praticamente à mesma partição (ARI 0,97 e 0,94; com k = 8,
# 0,86), então as 4 personas não dependem do k exato. O "k = 4 direto" é estável, mas corta por **tipo de treino**
# (ar livre × vídeo) e não separa quem está **caindo** de quem está parado (ARI 0,38 contra as personas); por isso a
# fusão por Ward dos centróides é a escolha.
#
# **A fusão por comportamento não reproduz a v1.** Três personas se mantêm (Rotina firme, Perdendo o ritmo, Em pausa).
# "Começando agora" **some**: com a tendência corrigida, os recém-chegados não formam um grupo de comportamento próprio;
# na v1 eles se separavam porque a média de 3 meses contava como zero os meses antes da assinatura. Quase todos
# (~88%) treinam no ritmo da Rotina firme; o resto está parado desde o início (Em pausa). No lugar dela entra o grupo
# que a Ward mantém separado de todos os outros: **Treina em companhia** (≈ 4 desvios-padrão acima em treinos com
# companhia), que na v1 era um "sotaque" da Rotina firme. Mantém o id 1 e a cor 1 de `viz.PERSONAS`.

# %% [markdown]
# ### v1 × v2 na coorte de 31/07

# %%
f0["cluster"] = km.labels_
f0["persona_id"] = f0["cluster"].map(mapa)
f0["persona"] = f0["persona_id"].map(dict(enumerate(NOMES)))
v1 = pd.read_parquet(CACHE / "personas_0731_v1.parquet").set_index("user_id")["persona"]
NOMES_V1 = ["Rotina firme", "Começando agora", "Perdendo o ritmo", "Em pausa"]
cruz = pd.crosstab(f0["user_id"].map(v1).rename("v1"), f0["persona"].rename("v2")).reindex(
    index=NOMES_V1, columns=NOMES, fill_value=0)
print("ARI v1 × v2:", round(adjusted_rand_score(f0["user_id"].map(v1).fillna("?"), f0["persona"]), 3))
cruz

# %%
# O que aconteceu com quem a v1 chamava de "Começando agora": tendência v2 e tempo de casa
cv = f0.assign(v1=f0["user_id"].map(v1))
cv.groupby("v1")[["tendencia", "dias_ativos_mes", "tempo_casa_meses"]].median().reindex(NOMES_V1).round(2)

# %% [markdown]
# ## 4. Árvore rasa que explica as personas (max_depth = 3)

# %%
tree, acc, regras = C.arvore(f0, f0["persona_id"], fit["vars"], max_depth=3, nomes=NOMES)
val_arv = C.arvore_validacao(f0, f0["persona_id"], fit["vars"], max_depth=3)
print(f"Acurácia no treino (ajuste cheio): {acc:.3f}")
print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in val_arv.items()})
print(regras)
imp = pd.Series(tree.feature_importances_, index=[F.ROTULO[v] for v in fit["vars"]]).sort_values(ascending=False)
imp.round(3)

# %% [markdown]
# ## 5. Validação (depois da fusão): churn no grupo controle e resposta à campanha de 10/08
#
# - **Churn (01/08–30/09):** mensal = saiu; anual = desligou a renovação ou saiu. Plano em 31/07.
#   A taxa limpa é a do **grupo controle** (quase toda a coorte foi sorteada em 10/08).
# - **Campanha:** desfecho de 10/08 10h a 30/09. Mensal: todos; anual: só quem estava com renovação **ligada** em 31/07.
#   Diferença braço − controle em p.p., IC95% de Wald. Célula com menos de 100 por braço = **[H] hipótese**.

# %%
f0["y_churn"] = C.desfecho(f0, "2026-08-01", "2026-10-01")
f0["y_camp"] = C.desfecho(f0, "2026-08-10 10:00", "2026-10-01")
f0 = f0.merge(io.campanha()[["user_id", "grupo"]], on="user_id", how="left")
print("Na campanha:", f0["grupo"].notna().sum(), "de", len(f0))

churn = (f0.groupby(["persona_id", "persona", "plano"])["y_churn"].agg(taxa="mean", n="size").reset_index())
ctrl = f0[f0["grupo"].eq("controle")]
churn_ctrl = ctrl.groupby(["persona_id", "persona", "plano"])["y_churn"].agg(taxa="mean", n="size").reset_index()
churn_ctrl.pivot(index="persona", columns="plano", values=["taxa", "n"]).reindex(NOMES).round(3)

# %%
# Os K grupos originais no controle (descrição; não usada na fusão)
ctrl.groupby(["cluster", "plano"])["y_churn"].agg(["mean", "size"]).unstack().round(3).assign(
    persona=lambda d: d.index.map(lambda c: NOMES[mapa[c]]))

# %%
camp = f0[f0["grupo"].notna() & (f0["plano"].eq("mensal") | f0["renovacao_ligada"])].copy()
camp["plano_camp"] = camp["plano"].map({"mensal": "mensal", "anual": "anual ligado"})
ef = C.efeitos_campanha(camp, por=("persona_id", "plano_camp"))
ef["persona"] = ef["persona_id"].map(dict(enumerate(NOMES)))
ef["H"] = ef["n_braco"] < 100
ef_show = ef.assign(**{c: ef[c].round(1) for c in ["dif_pp", "ic_lo_pp", "ic_hi_pp"]},
                    taxa_controle=ef["taxa_controle"].round(3))
ef_show[["persona", "plano_camp", "braco", "n_braco", "n_controle", "taxa_controle", "dif_pp", "ic_lo_pp", "ic_hi_pp", "H"]]

# %% [markdown]
# **Checagem com o plano:** anual com zero treino em jun–jul e renovação ligada; o plano espera ~+21 p.p. com qualquer mensagem.

# %%
z = camp[camp["plano"].eq("anual") & camp["zero_treino_2m"].eq(1)]
chk_plano = C.diff_ic(z.loc[z["grupo"] != "controle", "y_camp"], z.loc[z["grupo"] == "controle", "y_camp"])
print({k: round(v, 3) for k, v in chk_plano.items()})
print("Desses, % na persona Em pausa:", round((z["persona"] == "Em pausa").mean(), 3))

# %% [markdown]
# ### Holm e selos de Siegel (hipótese)
# Holm nas comparações persona × plano × braço (braços e "qualquer" em famílias separadas, como na v1).
# **Selo (regra v1, `selo`):** "qualquer mensagem" com IC inteiro acima de zero → não perturbe; algum braço com IC inteiro
# abaixo de zero e saída no controle > 10% → persuadível; senão ≤ 12% → garantido; > 12% → perdido.
# **Selo revisto (`selo_v2`):** persuadível quando algum braço tem IC inteiro abaixo de zero; "sem leitura" quando todo braço tem n < 100.
# Todos os selos são **[H]**: a campanha não foi desenhada por persona.

# %%
efh = ef[ef["braco"] != "qualquer"].copy()
efh["p"] = 2 * _st.norm.sf(efh["z"].abs())
efh["p_holm"] = holm(efh["p"].values)
efq = ef[ef["braco"] == "qualquer"].copy()
efq["p"] = 2 * _st.norm.sf(efq["z"].abs())
efq["p_holm"] = holm(efq["p"].values)
efall = pd.concat([efh, efq])
efall["sig_holm"] = efall["p_holm"] < 0.05
efall[["persona", "plano_camp", "braco", "dif_pp", "ic_lo_pp", "ic_hi_pp", "p", "p_holm", "sig_holm"]].round(3)

# %%
def selo(g):
    q = g[g["braco"] == "qualquer"].iloc[0]
    br = g[g["braco"] != "qualquer"]
    if q["ic_lo_pp"] > 0:
        s = "não perturbe"
    elif (br["ic_hi_pp"] < 0).any() and q["taxa_controle"] > 0.10:
        s = "persuadível"
    elif q["taxa_controle"] <= 0.12:
        s = "garantido"
    else:
        s = "perdido"
    return "[H] " + s


def selo_v2(g):
    q = g[g["braco"] == "qualquer"].iloc[0]
    br = g[g["braco"] != "qualquer"]
    # "qualquer mensagem" soma os 3 braços: com n ≥ 100 e IC acima de zero, o sinal de "não perturbe" vale
    # mesmo quando cada braço sozinho tem menos de 100 pessoas
    if q["ic_lo_pp"] > 0 and q["n_braco"] >= 100:
        return "[H] não perturbe"
    if (br["n_braco"] < 100).all():
        return "[H] sem leitura (n pequeno)"
    if (br["ic_hi_pp"] < 0).any():
        return "[H] persuadível"
    return "[H] garantido" if q["taxa_controle"] <= 0.12 else "[H] perdido"

selos = ef.groupby(["persona_id", "plano_camp"]).apply(selo).unstack()
selos2 = ef.groupby(["persona_id", "plano_camp"]).apply(selo_v2).unstack()
pd.concat({"selo": selos, "selo_v2": selos2}, axis=1).rename(index=dict(enumerate(NOMES)))

# %% [markdown]
# ### Campanha v1 × v2 ("qualquer mensagem" e melhor braço, por persona e plano)

# %%
import json
_v1 = json.loads((CACHE / "clusters_v1.json").read_text(encoding="utf-8"))  # cópia do clusters.json da v1
v1_camp = {}
for p_ in _v1.get("personas", []):
    if "Começando" in p_["nome"] or p_["nome"] in NOMES:
        for pl, d in p_["campanha"].items():
            for br in ["conteudo", "desafio", "cupom", "qualquer"]:
                v1_camp[(p_["nome"], pl, br)] = (d[br]["dif_pp"], d[br]["ic_lo_pp"], d[br]["ic_hi_pp"])
comp = ef[["persona", "plano_camp", "braco", "dif_pp", "ic_lo_pp", "ic_hi_pp"]].copy()
comp["v1_dif_pp"] = [v1_camp.get((r.persona, r.plano_camp, r.braco), (np.nan,) * 3)[0] for r in comp.itertuples()]
comp.round(1)

# %% [markdown]
# ## 6. Rotina firme: subgrupos ("variações de tom")
#
# Os clusters do k escolhido que caem em *Rotina firme* são **sotaques**: mesmo ritmo de treino, outro tipo de treino
# ou outra relação com o app. Servem para o tom da mensagem (vídeo, ar livre, comunidade), não para decidir oferta.
# Distinção = features com maior diferença (em desvios-padrão) contra a média da Rotina firme. Churn do controle é
# **só descrição** (não entrou na fusão; n pequeno por célula).

# %%
rot = f0[f0["persona_id"].eq(0)]
Zr = Zdf.loc[f0["persona_id"].eq(0).values]
base_rot = Zr.mean()
sub = []
for c in sorted(rot["cluster"].unique()):
    zc = Zdf.loc[(f0["cluster"] == c).values].mean() - base_rot
    top = zc.abs().sort_values(ascending=False).index[:3]
    r_ = pd.Series(km.cluster_centers_[c], index=fit["vars"])
    if r_["treinos_companhia_3m"] > 1:
        sot = "treina com companhia"
    elif r_["conexoes"] < -1:
        sot = "sem rede no app"
    elif r_["pct_ar_livre"] < 0:
        sot = "mais vídeo/indoor"
    else:
        sot = "mais ao ar livre"
    g = rot[rot["cluster"] == c]
    gc = g[g["grupo"].eq("controle")]
    sub.append({
        "cluster": int(c), "sotaque": sot, "n_0731": len(g), "pct_da_persona": len(g) / len(rot),
        "pct_da_base": len(g) / len(f0),
        "distingue": {F.ROTULO[v]: float(zc[v]) for v in top},
        "medias": {v: float(g[v].mean()) for v in fit["vars"]},
        "tempo_casa_mediana": float(g["tempo_casa_meses"].median()),
        "churn_controle": {pl: {"taxa": float(x["y_churn"].mean()), "n": int(len(x))} for pl, x in gc.groupby("plano")},
    })
sub_df = pd.DataFrame([{**{k: v for k, v in s_.items() if k not in ("medias", "churn_controle", "distingue")},
                        "distingue": "; ".join(f"{k} {v:+.1f}" for k, v in s_["distingue"].items()),
                        **{f"churn_ctrl_{pl}": f"{d['taxa']:.1%} (n={d['n']})" for pl, d in s_["churn_controle"].items()}}
                       for s_ in sub])
sub_df.round(3)

# %%
rot.groupby("cluster")[["dias_ativos_mes", "pct_ar_livre", "pct_companhia", "minutos_mes", "sessoes_app_mes",
                        "conexoes", "posts_3m", "relogio"]].mean().round(2)

# %% [markdown]
# ## 7. Aplicação aos ativos em 30/09 (mesmo scaler e centróides) e cartões padronizados
#
# Cartão de cada persona, no mesmo padrão: tamanho em 30/09, mix de plano e de canal de cobrança em 30/09,
# mediana de tempo de casa e média de dias ativos/mês (coorte de 31/07).

# %%
f1 = F.features_em(CORTE_ATUAL)
f1["cluster"] = C.aplicar(f1, fit, km)
f1["persona_id"] = f1["cluster"].map(mapa)
f1["persona"] = f1["persona_id"].map(dict(enumerate(NOMES)))
canal0 = asof.status_em(CORTE_AJUSTE).drop_duplicates("user_id", keep="last").set_index("user_id")["canal_cobranca"]
canal1 = asof.status_em(CORTE_ATUAL).drop_duplicates("user_id", keep="last").set_index("user_id")["canal_cobranca"]
f0["canal_cobranca"] = f0["user_id"].map(canal0)
f1["canal_cobranca"] = f1["user_id"].map(canal1)
tam = pd.DataFrame({
    "n_0731": f0["persona"].value_counts(), "pct_0731": f0["persona"].value_counts(normalize=True),
    "n_0930": f1["persona"].value_counts(), "pct_0930": f1["persona"].value_counts(normalize=True)}).reindex(NOMES)
tam["anual_0930"] = f1.groupby("persona")["plano"].apply(lambda s: (s == "anual").mean())
print("Ativos em 30/09:", len(f1))
tam.round(3)

# %%
CANAIS = ["app_store", "google_play", "web_cartao", "web_pix"]
mix0 = f0.groupby("persona")["plano"].value_counts(normalize=True).unstack().reindex(NOMES).fillna(0)
mix1 = f1.groupby("persona")["plano"].value_counts(normalize=True).unstack().reindex(NOMES).fillna(0)
can1 = f1.groupby("persona")["canal_cobranca"].value_counts(normalize=True).unstack().reindex(
    index=NOMES, columns=CANAIS).fillna(0)
can0 = f0.groupby("persona")["canal_cobranca"].value_counts(normalize=True).unstack().reindex(
    index=NOMES, columns=CANAIS).fillna(0)
casa = f0.groupby("persona")["tempo_casa_meses"].agg(mediana="median", media="mean").reindex(NOMES)
casa["pct_menos_3m"] = f0.assign(n3=f0["tempo_casa_meses"] < 3).groupby("persona")["n3"].mean()
casa["mediana_0930"] = f1.groupby("persona")["tempo_casa_meses"].median()
dias_m = f0.groupby("persona")["dias_ativos_mes"].mean().reindex(NOMES)
cartoes = pd.concat([tam[["n_0930", "pct_0930"]], mix1.add_prefix("plano_"), can1.add_prefix("canal_"),
                     casa[["mediana"]].rename(columns={"mediana": "tempo_casa_mediana_m"}),
                     dias_m.rename("dias_ativos_mes_0731")], axis=1)
cartoes.round(3)

# %%
f0[["user_id", "persona"]].to_parquet(CACHE / "personas_0731.parquet", index=False)
f1[["user_id", "persona"]].to_parquet(CACHE / "personas_0930.parquet", index=False)

# %% [markdown]
# ## 8. Sinal de lesão por persona (com ressalva)
#
# Regex do notebook 06 sobre posts nos 90 dias até 31/07. **Viés de quem posta:** só quem posta pode entrar no
# numerador, então uma persona que posta pouco aparece com menos "lesão" sem necessariamente ter menos lesão.
# Por isso reporto três números: % com post de lesão (sobre a persona toda), % que postou qualquer coisa e
# % de lesão entre quem postou. Cruzamento, não causa.

# %%
LES = r"les[aã]o|lesion|machuc|fisio|tor[cç]i|doendo|joelho|tornozelo|panturrilha|fascite|repouso|vou ter que dar uma pausa"
fp_ = io.tabela("feed_posts")
fp_["data_hora"] = io.to_brt(fp_["data_hora"])
fp_ = fp_[(fp_["data_hora"] >= "2026-05-03") & (fp_["data_hora"] < "2026-08-01")]
les_users = set(fp_.loc[fp_["texto"].str.contains(LES, case=False, na=False), "user_id"])
post_users = set(fp_["user_id"])
les = f0.assign(lesao=f0["user_id"].isin(les_users), postou=f0["user_id"].isin(post_users)).groupby("persona")[
    ["lesao", "postou"]].mean().reindex(NOMES)
les["lesao_entre_quem_postou"] = les["lesao"] / les["postou"]
les.round(3)

# %% [markdown]
# ## 8b. Distribuição das 8 variáveis por persona (quartis e sobreposição)
#
# A média padronizada do perfil esconde a dispersão. Aqui: p10, p25, mediana, p75 e p90 de cada variável, na escala
# original, por persona (coorte de 31/07). Duas medidas de sobreposição explicam a silhueta baixa:
# (a) para cada variável, quantos dos 6 pares de personas têm intervalos interquartis (p25–p75) que se cruzam;
# (b) a silhueta das próprias 4 personas, geral e por persona, na mesma amostra de 6.000 linhas.

# %%
QS = {"p10": 0.10, "p25": 0.25, "p50": 0.50, "p75": 0.75, "p90": 0.90}
quartis = {n: {v: {q: float(f0.loc[f0["persona"].eq(n), v].quantile(x)) for q, x in QS.items()}
               for v in fit["vars"]} for n in NOMES}
pares_iqr = {}
for v in fit["vars"]:
    k_ = 0
    for i_ in range(4):
        for j_ in range(i_ + 1, 4):
            a_, b_ = quartis[NOMES[i_]][v], quartis[NOMES[j_]][v]
            k_ += int(a_["p25"] <= b_["p75"] and b_["p25"] <= a_["p75"])
    pares_iqr[v] = k_
sil_pid = silhouette_samples(fit["Z"][_idx_sil], f0["persona_id"].values[_idx_sil])
sil_personas = {"geral": float(sil_pid.mean()),
                **{NOMES[p_]: float(sil_pid[f0["persona_id"].values[_idx_sil] == p_].mean()) for p_ in range(4)},
                "pct_negativa": float((sil_pid < 0).mean())}
print("pares de personas com IQR sobreposto (de 6):", pares_iqr)
print("silhueta das 4 personas:", {k: round(v, 3) for k, v in sil_personas.items()})
pd.DataFrame({(n, v): quartis[n][v] for n in NOMES for v in fit["vars"]}).T.round(1)

# %% [markdown]
# ## 8c. As personas são segmentos úteis? (mensurável, substancial, diferenciável, acessível, acionável)
#
# Regra fixa, aplicada igual às quatro:
# - **Mensurável:** a árvore rasa reconhece a persona (sensibilidade por persona na validação cruzada de 5 folds ≥ 80%).
# - **Substancial:** pelo menos 5% dos pagantes em 30/09.
# - **Diferenciável:** a reação à campanha tem leitura em pelo menos um plano (selo diferente de "sem leitura").
# - **Acessível:** todo pagante recebe e-mail e push; registra-se a % que abriu o app nos 3 meses até 31/07.
# - **Acionável:** existe uma ação própria sustentada pelo sorteio (selo persuadível ou não perturbe em algum plano).

# %%
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.tree import DecisionTreeClassifier
_Xa = C._x_arvore(f0, fit["vars"])
_pred = cross_val_predict(DecisionTreeClassifier(max_depth=3, random_state=C.SEED, min_samples_leaf=50), _Xa,
                          f0["persona_id"].values, cv=StratifiedKFold(5, shuffle=True, random_state=C.SEED))
recall_arv = {NOMES[p_]: float((_pred[f0["persona_id"].values == p_] == p_).mean()) for p_ in range(4)}
usa_app = f0.assign(u=f0["sessoes_app_mes"] > 0).groupby("persona")["u"].mean()
seg_util = {}
for i, n in enumerate(NOMES):
    s_ = selos2.loc[i]
    seg_util[n] = {
        "mensuravel": {"ok": recall_arv[n] >= 0.80, "recall_arvore_cv5": recall_arv[n]},
        "substancial": {"ok": float(tam.loc[n, "pct_0930"]) >= 0.05, "n_0930": int(tam.loc[n, "n_0930"]),
                        "pct_0930": float(tam.loc[n, "pct_0930"])},
        "diferenciavel": {"ok": any("sem leitura" not in v for v in s_.values), "selos": s_.to_dict()},
        "acessivel": {"ok": True, "pct_abriu_app_3m": float(usa_app.loc[n])},
        "acionavel": {"ok": any(("persuad" in v) or ("não perturbe" in v) for v in s_.values)},
    }
    seg_util[n]["n_ok"] = sum(int(seg_util[n][c]["ok"]) for c in ["mensuravel", "substancial", "diferenciavel", "acessivel", "acionavel"])
pd.DataFrame({n: {c: ("✓" if d[c]["ok"] else "✗") for c in ["mensuravel", "substancial", "diferenciavel", "acessivel", "acionavel"]}
              for n, d in seg_util.items()})

# %% [markdown]
# ## 8d. Cartões com rosto: frase real, anonimizada, e "que progresso busca"
#
# Uma frase em 1ª pessoa por persona, escolhida por regra (sem leitura manual de perfis):
# - fontes: `objetivo_texto` do onboarding e posts do feed dos 90 dias até 31/07, de assinantes da persona em 31/07;
# - fora: tema de saúde (médico, dor, lesão, peso, exames etc.), frases com menos de 4 palavras ou mais de 70
#   caracteres e frases com erro de digitação (palavra rara no corpus, ou variante de uma frase quase igual
#   que tem 3× mais autores);
# - a frase precisa aparecer para pelo menos 10 autores diferentes da persona (é recorrente, não individual);
# - vence a de maior **lift** (fatia da persona entre os autores da frase ÷ fatia da persona na base).
# Emojis saem; nada de `user_id`. A frase é **ilustrativa e anonimizada**. Nome fictício e "que progresso busca"
# (Jobs-to-be-Done) são hipóteses [H] de redação, apoiadas no perfil e na frase.

# %%
import re as _re
SAUDE = (r"m[eé]dic|colesterol|\bdor\b|dores|les[aã]o|fisio|joelho|tornozelo|panturrilha|ombro|canela|lombar|fascite|"
         r"repouso|machuc|doendo|peso|emagrec|gordur|press[aã]o|diabet|ansiedad|depress|gr[aá]vid|cirurgi|sa[uú]de|"
         r"rem[eé]dio|exame|cora[cç][aã]o|corpo destru|terapi|insônia|ins[oô]nia")
_EMO = _re.compile(r"[^\w\s,.!?/'’:;()%+-]")
_fp = io.tabela("feed_posts")
_fp["data_hora"] = io.to_brt(_fp["data_hora"])
_fp = _fp[(_fp["data_hora"] >= "2026-05-03") & (_fp["data_hora"] < "2026-08-01")][["user_id", "texto"]].assign(fonte="post")
_ob = io.tabela("onboarding")[["user_id", "objetivo_texto"]].rename(columns={"objetivo_texto": "texto"}).assign(fonte="onboarding")
corpus = pd.concat([_fp, _ob]).dropna(subset=["texto"])
corpus["frase"] = corpus["texto"].map(lambda s: _re.sub(r"\s+", " ", _EMO.sub("", str(s))).strip(" ,"))
_tok = corpus["frase"].str.lower().str.findall(r"\w+").explode().value_counts()
_ok_tok = lambda s: all(_tok.get(t, 0) >= 30 for t in _re.findall(r"\w+", s.lower()))
cand = corpus.merge(f0[["user_id", "persona"]], on="user_id")
cand = cand[~cand["frase"].str.contains(SAUDE, case=False) & cand["frase"].str.split().str.len().ge(4)
            & cand["frase"].str.len().le(70)]
cand = cand[cand["frase"].map(_ok_tok)]
aut = cand.drop_duplicates(["fonte", "frase", "user_id"])
cnt_f = aut.groupby(["fonte", "persona", "frase"])["user_id"].nunique().rename("autores").reset_index()
tot_f = aut.groupby(["fonte", "frase"])["user_id"].nunique()
cnt_f["lift"] = (cnt_f["autores"] / cnt_f.set_index(["fonte", "frase"]).index.map(tot_f).values) / cnt_f["persona"].map(
    f0["persona"].value_counts(normalize=True))
cnt_f = cnt_f[cnt_f["autores"] >= 10]
# variante com erro de digitação: há uma frase quase igual (similaridade ≥ 0,9) com 3× mais autores no corpus
from difflib import SequenceMatcher as _SM
_aut_tot = corpus.drop_duplicates(["frase", "user_id"]).groupby("frase")["user_id"].nunique()
_freq = _aut_tot[_aut_tot >= 30]
def _typo(s):
    return any(f_ != s and c_ > 3 * _aut_tot.get(s, 0) and abs(len(f_) - len(s)) <= 3
               and _SM(None, f_.lower(), s.lower()).ratio() >= 0.9 for f_, c_ in _freq.items())
cnt_f = cnt_f[~cnt_f["frase"].map(_typo)].sort_values(["persona", "lift", "autores"], ascending=[True, False, False])
top_f = cnt_f.groupby("persona").head(1).set_index("persona").reindex(NOMES)
print(cnt_f.groupby("persona").head(3).to_string())

NOME_FICT = {"Rotina firme": "Carla", "Treina em companhia": "Diego", "Perdendo o ritmo": "Marina", "Em pausa": "Paulo"}
JTBD = {"Rotina firme": "Manter o hábito de treinar sem esforço de decisão, vendo que está evoluindo.",
        "Treina em companhia": "Treinar junto com quem gosta; o app é o ponto de encontro do grupo.",
        "Perdendo o ritmo": "Voltar à rotina depois de uma pausa (lesão, viagem, prazo cumprido) sem recomeçar do zero.",
        "Em pausa": "Chegar a uma meta pontual (prova, viagem, verão); cumprida a meta, o app perde a função."}
rostos = {n: {"nome_ficticio": NOME_FICT[n], "frase": str(top_f.loc[n, "frase"]), "fonte": str(top_f.loc[n, "fonte"]),
              "autores_na_persona": int(top_f.loc[n, "autores"]), "lift": float(top_f.loc[n, "lift"]),
              "jtbd": JTBD[n]} for n in NOMES}
pd.DataFrame(rostos).T

# %% [markdown]
# ## 9. Gráficos

# %%
COR = {n: viz.PERSONAS[i] for i, n in enumerate(NOMES)}
esc_cor = alt.Scale(domain=NOMES, range=[COR[n] for n in NOMES])
Zdf["persona"] = f0["persona"].values
pf = Zdf.groupby("persona")[fit["vars"]].mean().reindex(NOMES).reset_index().melt(
    id_vars="persona", var_name="var", value_name="z")
pf["variavel"] = pf["var"].map(F.ROTULO)
ordem_var = [F.ROTULO[v] for v in fit["vars"]]

base = alt.Chart().encode(
    y=alt.Y("variavel:N", sort=ordem_var, title=None, axis=alt.Axis(labelFontSize=12, labelLimit=230)),
    x=alt.X("z:Q", title="Desvios-padrão", scale=alt.Scale(domain=[-2.5, 4.5]),
            axis=alt.Axis(values=[-2, 0, 2, 4], labelFontSize=12, titleFontSize=12)))
ch_perfil = alt.layer(
    base.mark_bar(height=14).encode(color=alt.Color("persona:N", scale=esc_cor, legend=None)),
    alt.Chart().mark_rule(color=viz.MUTED, strokeWidth=1).encode(x=alt.datum(0)),
    base.mark_text(align="left", dx=3, fontSize=12, color=viz.INK).encode(
        text=alt.Text("z:Q", format="+.1f"), x=alt.X("zpos:Q")).transform_calculate(zpos="max(datum.z, 0)"),
    data=pf).properties(width=112, height=230).facet(
    column=alt.Column("persona:N", sort=NOMES, title=None,
                      header=alt.Header(labelFontSize=13, labelFontWeight=700, labelColor=viz.INK,
                                        labelExpr="datum.value == 'Treina em companhia' ? ['Treina em', 'companhia'] : datum.value == 'Perdendo o ritmo' ? ['Perdendo', 'o ritmo'] : datum.value")),  # nome em linhas: não colide
    spacing=18)
p = viz.save_svg(ch_perfil, "04_perfil_personas")
display(SVG(p.read_text(encoding="utf-8")))

# %%
ch = churn_ctrl.copy()
ch["plano_rot"] = ch["plano"].map({"mensal": "Mensal (saiu)", "anual": "Anual (desligou ou saiu)"})
ch["rot"] = ch.apply(lambda r: f"{viz.pct(r['taxa'], 0)} · n={r['n']:,}".replace(",", ".")
                     + (" [H]" if r["n"] < 100 else ""), axis=1)
b = alt.Chart(ch).encode(
    y=alt.Y("persona:N", sort=NOMES, title=None, axis=alt.Axis(labelFontSize=12)),
    x=alt.X("taxa:Q", title="Saída de 01/08 a 30/09 · grupo controle", axis=alt.Axis(format="%", labelFontSize=12, titleFontSize=12),
            scale=alt.Scale(domain=[0, 0.5])))
ch_churn = alt.layer(
    b.mark_bar(height=18).encode(color=alt.Color("persona:N", scale=esc_cor, legend=None)),
    b.mark_text(align="left", dx=4, fontSize=12, color=viz.INK).encode(text="rot:N")
).properties(width=260, height=150).facet(
    column=alt.Column("plano_rot:N", sort=["Mensal (saiu)", "Anual (desligou ou saiu)"], title=None,
                      header=alt.Header(labelFontSize=13, labelFontWeight=700)))
p = viz.save_svg(ch_churn, "04_churn_personas")
display(SVG(p.read_text(encoding="utf-8")))

# %%
BR = {"conteudo": "Conteúdo", "desafio": "Desafio", "cupom": "Cupom"}
fp = ef[ef["braco"].isin(BR)].copy()
fp["braço"] = fp["braco"].map(BR)
fp["plano_rot"] = fp["plano_camp"].map({"mensal": "Mensal", "anual ligado": "Anual com renovação ligada"})
fp["linha"] = fp["persona"] + " · " + fp["braço"]
fp["n_txt"] = fp.apply(lambda r: f"n={int(r['n_braco'])}/{int(r['n_controle'])}" + (" [H]" if r["H"] else ""), axis=1)
ordem_l = [f"{p_} · {b_}" for p_ in NOMES for b_ in BR.values()]
fp["ic_lo_c"] = fp["ic_lo_pp"].clip(-35, 45)
fp["ic_hi_c"] = fp["ic_hi_pp"].clip(-35, 45)
bf = alt.Chart(fp).encode(y=alt.Y("linha:N", sort=ordem_l, title=None, axis=alt.Axis(labelFontSize=12, labelLimit=240)))
XS = alt.Scale(domain=[-35, 60])
XAX = alt.Axis(values=[-30, -15, 0, 15, 30, 45], labelFontSize=12, titleFontSize=12)
XT = "Diferença vs. controle (p.p.); < 0 = menos saída"
cor_p = alt.Color("persona:N", scale=esc_cor, legend=None)
ch_camp = alt.layer(
    alt.Chart().mark_rule(color=viz.MUTED).encode(x=alt.datum(0)),
    bf.mark_rule(strokeWidth=2).encode(x=alt.X("ic_lo_c:Q", scale=XS, axis=XAX, title=XT), x2="ic_hi_c:Q", color=cor_p),
    bf.mark_point(filled=True, size=60, opacity=1).encode(
        x="dif_pp:Q", color=cor_p,
        shape=alt.Shape("H:N", scale=alt.Scale(domain=[False, True], range=["circle", "triangle"]), legend=None)),
    bf.mark_text(align="left", dx=5, fontSize=12, color=viz.MUTED).encode(x="ic_hi_c:Q", text="n_txt:N"),
    data=fp).properties(width=270, height=330).facet(
    column=alt.Column("plano_rot:N", sort=["Mensal", "Anual com renovação ligada"], title=None,
                      header=alt.Header(labelFontSize=13, labelFontWeight=700)))
p = viz.save_svg(ch_camp, "04_campanha_personas")
display(SVG(p.read_text(encoding="utf-8")))

# %% [markdown]
# Triângulo = célula com menos de 100 por braço ([H]). IC cortado em −35 / +45 p.p.; n = braço/controle para leitura.

# %%
# Estabilidade por k (silhueta e ARI) — gráfico de apoio
ek = est.reset_index().rename(columns={"index": "k"}).melt(
    id_vars="k", value_vars=["silhueta", "ari_sementes_media", "ari_boot_media", "ari_boot_p10"], var_name="m", value_name="v")
ek["métrica"] = ek["m"].map({"silhueta": "Silhueta", "ari_sementes_media": "ARI entre sementes (média)",
                             "ari_boot_media": "ARI bootstrap 80% (média)", "ari_boot_p10": "ARI bootstrap 80% (p10)"})
ordem_m = ["Silhueta", "ARI entre sementes (média)", "ARI bootstrap 80% (média)", "ARI bootstrap 80% (p10)"]
ch_k = alt.layer(
    alt.Chart(ek).mark_line(point=True, strokeWidth=2).encode(
        x=alt.X("k:O", title="Número de grupos (k)", axis=alt.Axis(labelAngle=0, labelFontSize=12, titleFontSize=12)),
        y=alt.Y("v:Q", title="Valor", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(labelFontSize=12, titleFontSize=12)),
        color=alt.Color("métrica:N", sort=ordem_m, scale=alt.Scale(domain=ordem_m, range=[viz.INK, viz.DATA["valor"], viz.DATA["retencao"], viz.DATA["neutro"]]),
                        legend=alt.Legend(orient="bottom", columns=2, title=None, labelFontSize=12))),
    alt.Chart(pd.DataFrame({"k": [K]})).mark_rule(color=viz.MUTED, strokeDash=[4, 3]).encode(x="k:O"),
).properties(width=420, height=220)
p = viz.save_svg(ch_k, "04_estabilidade_k")
display(SVG(p.read_text(encoding="utf-8")))

# %%
# Cotovelo (inércia) e silhueta lado a lado, k = 2 a 8; linha tracejada = k escolhido
dc = cot.reset_index().rename(columns={"index": "k"})
dc["inercia_mil"] = dc["inercia"] / 1000
dc["rot_sil"] = np.where(dc["k"].isin([K, K_SIL_MAX]), dc["silhueta"].map(lambda v: f"{v:.2f}".replace(".", ",")), "")  # rótulo só no k escolhido e no de maior silhueta
dc["cor"] = np.where(dc["k"] == K, "escolhido", np.where(dc["k"] < 4, "fora", "elegivel"))
_xk = alt.X("k:O", title="Número de grupos (k)", axis=alt.Axis(labelAngle=0, labelFontSize=12, titleFontSize=12))
_cor_k = alt.Color("cor:N", scale=alt.Scale(domain=["escolhido", "elegivel", "fora"],
                                            range=[viz.DATA["valor"], viz.INK, viz.DATA["neutro"]]), legend=None)
_rule = alt.Chart(pd.DataFrame({"k": [K]})).mark_rule(color=viz.MUTED, strokeDash=[4, 3]).encode(x="k:O")
ch_ine = alt.layer(
    alt.Chart(dc).mark_line(color=viz.INK, strokeWidth=2).encode(x=_xk, y=alt.Y("inercia_mil:Q", title="Inércia (mil)",
        scale=alt.Scale(zero=False), axis=alt.Axis(labelFontSize=12, titleFontSize=12))),
    alt.Chart(dc).mark_point(filled=True, size=70, opacity=1).encode(x=_xk, y="inercia_mil:Q", color=_cor_k),
    _rule).properties(width=250, height=190, title=alt.Title("Cotovelo: inércia", fontSize=13, anchor="start"))
ch_sil = alt.layer(
    alt.Chart(dc).mark_line(color=viz.INK, strokeWidth=2).encode(x=_xk, y=alt.Y("silhueta:Q", title="Silhueta",
        scale=alt.Scale(domain=[0, 0.4]), axis=alt.Axis(labelFontSize=12, titleFontSize=12, format=".1f"))),
    alt.Chart(dc).mark_point(filled=True, size=70, opacity=1).encode(x=_xk, y="silhueta:Q", color=_cor_k),
    alt.Chart(dc).mark_text(dy=-13, dx=4, fontSize=12, color=viz.INK).encode(x=_xk, y="silhueta:Q", text="rot_sil:N"),
    _rule).properties(width=250, height=190, title=alt.Title("Silhueta", fontSize=13, anchor="start"))
ch_cot = alt.hconcat(ch_ine, ch_sil, spacing=40)
p = viz.save_svg(ch_cot, "04_cotovelo_silhueta")
display(SVG(p.read_text(encoding="utf-8")))

# %%
# Distribuição das 8 variáveis por persona: barra = p25–p75, traço = mediana, linha fina = p10–p90 (escala original)
UNID = {"dias_ativos_mes": "dias/mês", "tendencia": "log, último mês × média", "minutos_mes": "min/mês",
        "pct_ar_livre": "% dos treinos", "sessoes_app_mes": "sessões/mês", "conexoes": "conexões",
        "posts_3m": "posts em 3 meses", "treinos_companhia_3m": "treinos em 3 meses"}
bx = pd.DataFrame([{"persona": n, "var": v, **quartis[n][v]} for n in NOMES for v in fit["vars"]])
if bx.loc[bx["var"].eq("pct_ar_livre"), "p90"].max() <= 1:
    for q in QS:
        bx.loc[bx["var"].eq("pct_ar_livre"), q] *= 100
paineis = []
for iv, v in enumerate(fit["vars"]):
    d_ = bx[bx["var"].eq(v)]
    hi = float(d_["p90"].max()) * 1.05 if d_["p90"].max() > 0 else 1.0
    lo = min(0.0, float(d_["p10"].min()) * 1.05)
    xs = alt.Scale(domain=[lo, hi], nice=False)
    b_ = alt.Chart(d_).encode(y=alt.Y("persona:N", sort=NOMES, title=None,
                                      axis=alt.Axis(labelFontSize=12, labelLimit=150, labels=iv % 2 == 0, ticks=iv % 2 == 0)))
    paineis.append(alt.layer(
        b_.mark_rule(color=viz.MUTED, strokeWidth=1.5).encode(
            x=alt.X("p10:Q", scale=xs, title=UNID[v], axis=alt.Axis(labelFontSize=12, titleFontSize=12, tickCount=4)), x2="p90:Q"),
        b_.mark_bar(height=13).encode(x="p25:Q", x2="p75:Q", color=alt.Color("persona:N", scale=esc_cor, legend=None)),
        b_.mark_tick(color=viz.INK, thickness=2.5, size=17).encode(x="p50:Q"),
    ).properties(width=200, height=92, title=alt.Title(F.ROTULO[v], fontSize=13, anchor="start")))
ch_box = alt.vconcat(*[alt.hconcat(paineis[i], paineis[i + 1], spacing=24) for i in range(0, 8, 2)], spacing=14)
p = viz.save_svg(ch_box, "04_boxplots_personas")
display(SVG(p.read_text(encoding="utf-8")))

# %% [markdown]
# ## 10. Registro (esquema da v1 mantido; novidades em `v2`)

# %%
med = f0.groupby("persona")[fit["vars"] + ["relogio", "tempo_casa_meses", "zero_treino_2m", "pct_companhia"]].mean()
Zmed = Zdf.groupby("persona")[fit["vars"]].mean()
personas = []
for i, n in enumerate(NOMES):
    efp = ef[ef["persona_id"] == i]
    personas.append({
        "id": i, "nome": n, "cor": COR[n],
        "clusters_k": [c for c, p_ in mapa.items() if p_ == i],
        "sotaques": [s_["sotaque"] for s_ in sub] if i == 0 else [],
        "n_0731": tam.loc[n, "n_0731"], "pct_0731": tam.loc[n, "pct_0731"],
        "n_0930": tam.loc[n, "n_0930"], "pct_0930": tam.loc[n, "pct_0930"],
        "mix_plano_0731": mix0.loc[n].to_dict(), "mix_plano_0930": mix1.loc[n].to_dict(),
        "mix_canal_0930": can1.loc[n].to_dict(),
        "medias_features_0731": med.loc[n].to_dict(),
        "medias_z_0731": Zmed.loc[n].to_dict(),
        "churn_0801_0930": {r["plano"]: {"taxa": r["taxa"], "n": r["n"]} for _, r in churn[churn["persona"] == n].iterrows()},
        "campanha": {pl: {r["braco"]: {k: r[k] for k in ["n_braco", "n_controle", "taxa_braco", "taxa_controle",
                                                       "dif_pp", "ic_lo_pp", "ic_hi_pp", "z", "H"]}
                          for _, r in g.iterrows()} for pl, g in efp.groupby("plano_camp")},
        "selo": {k: v for k, v in selos2.loc[i].items()},  # regra vigente (v2), a mesma do relatório
        "selo_v1": selos.loc[i].to_dict(),
    })

rev = {}
for i, nome in enumerate(NOMES):
    rev[nome] = {
        "churn_controle": {pl: {"taxa": float(r.taxa), "n": int(r.n)} for pl, r in
                           churn_ctrl[churn_ctrl.persona_id == i].set_index("plano").iterrows()},
        "holm": {f"{r.plano_camp}|{r.braco}": {"p": float(r.p), "p_holm": float(r.p_holm), "sig_holm": bool(r.sig_holm)}
                 for r in efall[efall.persona_id == i].itertuples()},
        "selo_v2": {k: v for k, v in selos2.loc[i].items()},
        "tempo_casa_mediana": float(casa.loc[nome, "mediana"]), "tempo_casa_media": float(casa.loc[nome, "media"]),
        "pct_menos_3m_casa": float(casa.loc[nome, "pct_menos_3m"]),
        "pct_post_lesao_90d": float(les.loc[nome, "lesao"]),
    }

v2 = {
    "mudancas": ["tendência e médias mensais proporcionais ao tempo de assinante (features.py)",
                 "k de 3 a 8 com silhueta e estabilidade (ARI sementes e bootstrap 80%)",
                 "fusão k→4 por Ward dos centróides, sem churn nem campanha; validação depois",
                 "árvore com holdout 30% estratificado e CV 5 folds",
                 "subgrupos da Rotina firme, cartões padronizados, lesão com ressalva de viés de quem posta"],
    "features": {"regra_tendencia": "média = dias ativos / meses como assinante (proporcional, piso de "
                                    f"{F.EXPO_MIN} mês); tendência = log((taxa do último mês + 1) / (média + 1)); "
                                    "treinos antes do início da assinatura vigente não entram",
                 "tendencia_por_tempo_casa": tend_casa.reset_index().astype({"tempo_casa_meses": str}).to_dict(orient="records")},
    "estabilidade": {"regra": "entre k ≥ 4 com ARI sementes ≥ 0,95 e p10 do bootstrap ≥ 0,90, maior silhueta",
                     "n_sementes": 10, "n_bootstrap": 20, "frac_bootstrap": 0.8,
                     "por_k": {int(k): r.to_dict() for k, r in est.iterrows()}, "k_escolhido": K},
    "fusao": {"metodo": "Ward sobre os centróides padronizados do k escolhido, corte em 4; nomes por regra sobre os centróides fundidos",
              "cluster_para_persona": mapa, "reproduziu_v1": NOME_1 == "Começando agora",
              "robustez_ari": {str(k): float(v) for k, v in rob.items()},
              "centroides_fundidos_z": cen_f.rename(index={g: NOMES[p] for g, p in fus_para_persona.items()}).to_dict(orient="index"),
              "cruzamento_v1_v2_0731": {r: cruz.loc[r].to_dict() for r in cruz.index},
              "ari_v1_v2": float(adjusted_rand_score(f0["user_id"].map(v1).fillna("?"), f0["persona"]))},
    "arvore_validacao": val_arv,
    "subgrupos_rotina_firme": sub,
    "cartoes": {n: {"n_0930": tam.loc[n, "n_0930"], "pct_0930": tam.loc[n, "pct_0930"],
                    "mix_plano_0930": mix1.loc[n].to_dict(), "mix_canal_0930": can1.loc[n].to_dict(),
                    "mix_plano_0731": mix0.loc[n].to_dict(), "mix_canal_0731": can0.loc[n].to_dict(),
                    "tempo_casa_mediana_0731": float(casa.loc[n, "mediana"]),
                    "tempo_casa_mediana_0930": float(casa.loc[n, "mediana_0930"]),
                    "dias_ativos_mes_media_0731": float(dias_m.loc[n])} for n in NOMES},
    "lesao": {"ressalva": "viés de quem posta: só quem posta entra no numerador; regex do notebook 06, posts 03/05–31/07",
              "por_persona": {n: {"pct_post_lesao_90d": float(les.loc[n, "lesao"]),
                                  "pct_postou_90d": float(les.loc[n, "postou"]),
                                  "pct_lesao_entre_quem_postou": float(les.loc[n, "lesao_entre_quem_postou"])}
                              for n in NOMES}},
    "campanha_v1_v2": comp.assign(chave=comp["persona"] + "|" + comp["plano_camp"] + "|" + comp["braco"]).set_index(
        "chave")[["dif_pp", "ic_lo_pp", "ic_hi_pp", "v1_dif_pp"]].to_dict(orient="index"),
}

out = viz.RES / "clusters.json"
if out.exists():
    out.unlink()  # regrava do zero (sem chaves velhas da v1)
viz.record("clusters", {
    "versao": 2,
    "coorte_ajuste": "ativos em 31/07/2026 (corte 2026-08-01 00:00)", "n_ajuste": len(f0),
    "coorte_atual": "ativos em 30/09/2026 (corte 2026-10-01 00:00)", "n_atual": len(f1),
    "variaveis": fit["vars"], "log1p": [v for v in F.LOG_VARS if v in fit["vars"]],
    "preenchimento_sem_treino": fit["fill"],
    "nota_qualidade": "uso_mensal conta só treinos do app; frequência/minutos/mix vêm de atividades.parquet",
    "qualidade_treinos_3m_por_relogio": qual.to_dict(orient="index"),
    "k_testados": KS, "silhuetas": fit["silhueta"], "k_escolhido": K,
    "mapa_cluster_persona": mapa,
    "arvore": {"max_depth": 3, "acuracia": acc, "acuracia_holdout_30": val_arv["acuracia_holdout_30"],
               "acuracia_cv5": val_arv["cv5_media"], "regras": regras, "importancia": imp.to_dict()},
    "desfechos": {"churn": "01/08–30/09; mensal saiu; anual desligou ou saiu; plano em 31/07",
                  "campanha": "10/08 10h–30/09; mensal todos; anual só renovação ligada em 31/07; IC95% Wald; [H] se n_braco < 100"},
    "checagem_anual_zero_treino_jun_jul": chk_plano,
    "personas": personas,
    "revisao": rev, "n_testes_holm_personas": int(len(efall)),
    "nota_tendencia": "corrigida na v2: média e tendência só com o tempo como assinante (proporcional)",
    "v2": v2,
    "cotovelo": {"k": KS_COT, "inercia": {int(k): float(v) for k, v in cot["inercia"].items()},
                 "silhueta": {int(k): float(v) for k, v in cot["silhueta"].items()},
                 "queda_inercia_pct": {int(k): float(v) for k, v in cot["queda_inercia_pct"].dropna().items()},
                 "k_maior_silhueta": K_SIL_MAX, "k_escolhido": K,
                 "regra": "k ≥ 4 (fusão em 4 personas; decisão 70), estável (ARI sementes ≥ 0,95 e p10 bootstrap ≥ 0,90), maior silhueta",
                 "nota": "k = 2 só nesta leitura (mesma semente, n_init e amostra de silhueta); estabilidade em k = 3 a 8"},
    "distribuicao": {"quantis_0731": quartis, "pares_iqr_sobreposto_de_6": pares_iqr,
                     "silhueta_4_personas": sil_personas,
                     "nota": "escala original; pct_ar_livre sem treino fica de fora; coorte de 31/07"},
    "segmento_util": seg_util,
    "rostos": {"regra": "frase de onboarding (objetivo_texto) ou post do feed (90 dias até 31/07) de assinantes da persona; "
                        "sem tema de saúde, 4+ palavras, até 70 caracteres, sem erro de digitação, 10+ autores na persona; "
                        "maior lift; emojis removidos; ilustrativa e anonimizada, sem user_id. Nome fictício e JTBD = [H]",
               "por_persona": rostos},
})
print("ok")

# %% [markdown]
# ## 11. Leitura (v2)
#
# Tabela-resumo montada a partir do `results.json` (não digitada), para não sair de sincronia com a base deduplicada.
# Saída no controle = braço controle da campanha, 01/08–30/09; selo v2 = regra vigente, sempre **[H]**.

# %%
import json as _json
_res = _json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))["clusters"]
_lin = []
for _p in _res["personas"]:
    _cc = _res["revisao"][_p["nome"]]["churn_controle"]
    _taxa = lambda pl: (f"{_cc[pl]['taxa']:.1%} (n = {_cc[pl]['n']})" if pl in _cc else "—")
    _lin.append({"Persona": _p["nome"], "30/09": f"{_p['n_0930']:,}".replace(",", "."),
                 "% da base": f"{_p['pct_0930']:.1%}", "Saída no controle · mensal": _taxa("mensal"),
                 "Saída no controle · anual": _taxa("anual"),
                 "Selo v2 · mensal": _p["selo"].get("mensal"), "Selo v2 · anual ligado": _p["selo"].get("anual ligado")})
pd.DataFrame(_lin)

# %% [markdown]
#
# - A **árvore** de profundidade 3 reproduz 96% das personas no holdout (CV 5 folds também 96%): as personas seguem legíveis por regra.
# - As duas personas de baixa atividade continuam sendo as que pioram quando recebem mensagem no anual; a conclusão
#   "com Em pausa e Perdendo o ritmo no anual, o tom certo é o silêncio" não muda.
# - Sinal de lesão: 9,7% de Perdendo o ritmo tem post de lesão em 90 dias (12% entre quem postou), contra 1–3% nas demais.
#   Em pausa posta menos (45% postaram algo), então o número dela está subestimado pelo viés de quem posta.

# %% [markdown]
# ## Revisão v2: composição do anual
# No anual, quem já tinha desligado a renovação em 31/07 só pode "sair", e sai quase mecanicamente. O churn do controle
# por persona mistura isso. Aqui separamos: (a) % dos anuais de cada persona já desligados em 31/07 e (b) saída do
# controle só entre anuais com a renovação ligada (a mesma base da leitura da campanha).

# %%
an = f0[f0["plano"].eq("anual")]
ja_desl = an.groupby("persona")["renovacao_ligada"].apply(lambda s: float((~s.astype(bool)).mean()))
ctrl_lig = f0[f0["grupo"].eq("controle") & f0["plano"].eq("anual") & f0["renovacao_ligada"].astype(bool)]
churn_lig = ctrl_lig.groupby("persona")["y_churn"].agg(taxa="mean", n="size")
comp = pd.DataFrame({"pct_anual_ja_desligado_0731": ja_desl, "taxa_ligado": churn_lig["taxa"], "n_ligado": churn_lig["n"]}).reindex(NOMES)
comp

# %%
cl = viz.RES / "clusters.json"
import json as _json
_d = _json.loads(cl.read_text(encoding="utf-8"))
for nome in NOMES:
    _d["revisao"][nome]["pct_anual_ja_desligado_0731"] = float(comp.loc[nome, "pct_anual_ja_desligado_0731"])
    _d["revisao"][nome]["churn_controle_anual_ligado"] = {"taxa": float(comp.loc[nome, "taxa_ligado"]), "n": int(comp.loc[nome, "n_ligado"])}
_d["nota_composicao"] = ("churn do controle no anual por persona mistura quem já tinha desligado a renovação em 31/07; "
                         "com renovação ligada, as personas saem em ritmo parecido")
cl.write_text(_json.dumps(_d, ensure_ascii=False, indent=2), encoding="utf-8")
