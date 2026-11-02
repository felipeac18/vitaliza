# %% [markdown]
# # 04 · Clusters de comportamento e personas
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
# - k-means k = 4–6 (random_state = 42, n_init = 20), log1p nas contagens + padronização.

# %%
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt
from IPython.display import SVG, display

from vitaliza import io, viz
from vitaliza import features as F
from vitaliza import clusters as C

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
f0[F.KMEANS_VARS + ["relogio", "tempo_casa_meses", "zero_treino_2m"]].describe().T.round(2)

# %%
X0, _ = F.matriz(f0)
X0.corr().round(2)

# %% [markdown]
# Escolha das 8 variáveis: frequência (dias ativos/mês), tendência (último mês vs. média de 3 meses), minutos/mês,
# % ao ar livre (corrida, caminhada, pedal; o resto é vídeo/indoor), sessões no app/mês, conexões (seguidores + seguindo
# com `desde` < corte), posts no feed (3 meses) e treinos com companhia (3 meses, contagem: a proporção é 0 em 93% e
# distorce a padronização). Relógio fica de fora do k-means: é binário, dominaria a distância e é equipamento, não
# comportamento; entra como descritivo. Sem treino, o % ao ar livre recebe a média da coorte (a ausência já está nas contagens).

# %% [markdown]
# ## 2. k-means, k = 4 a 6

# %%
fit = C.ajustar(f0, ks=(4, 5, 6))
sil = pd.Series(fit["silhueta"], name="silhueta")
sil.round(3)

# %%
def perfil(km, f):
    t = pd.DataFrame(km.cluster_centers_, columns=fit["vars"]).round(2)
    g = f.assign(c=km.labels_).groupby("c")
    t["n"] = g.size()
    t["% anual"] = g["plano"].apply(lambda s: (s == "anual").mean()).round(2)
    t["tempo casa (m)"] = g["tempo_casa_meses"].mean().round(1)
    t["zero treino jun–jul"] = g["zero_treino_2m"].mean().round(2)
    return t

for k in (4, 5, 6):
    print(f"k = {k} · silhueta {fit['silhueta'][k]:.3f}")
    display(perfil(fit["modelos"][k], f0))

# %% [markdown]
# **Escolha: k = 6.** Maior silhueta das três (as silhuetas são baixas, ~0,22–0,24, como é normal em comportamento
# contínuo) e é o único k que separa dois grupos de risco distintos: **parados** (quase zero treino) e **em queda**
# (treinavam e caíram no último mês). Com k = 4 os dois se fundem num grupo só, e com k = 5 a queda some.
#
# **De 6 grupos para 4 personas:** os três grupos de uso regular (vídeo/indoor, ao ar livre, treino com companhia) saem
# no mesmo ritmo e respondem à campanha na mesma direção (validação na seção 4). A diferença entre eles é de tom
# (o que treinam e com quem), então vira "sotaque" dentro da mesma persona, não persona nova.
# O mapeamento é por regra sobre os centróides, não por número de cluster:
# menor frequência → *Em pausa*; menor tendência → *Perdendo o ritmo*; maior tendência → *Começando agora*; resto → *Rotina firme*.

# %%
K = 6
km = fit["modelos"][K]
cen = pd.DataFrame(km.cluster_centers_, columns=fit["vars"])
NOMES = ["Rotina firme", "Começando agora", "Perdendo o ritmo", "Em pausa"]
c_pausa = int(cen["dias_ativos_mes"].idxmin())
resto = cen.drop(index=c_pausa)
c_queda = int(resto["tendencia"].idxmin())
c_novo = int(resto.drop(index=c_queda)["tendencia"].idxmax())
mapa = {c: 0 for c in range(K)}
mapa.update({c_novo: 1, c_queda: 2, c_pausa: 3})
# sotaque dos grupos de Rotina firme (descritivo)
sot = {}
for c in [c for c in range(K) if mapa[c] == 0]:
    r = cen.loc[c]
    sot[c] = ("treina com companhia" if r["treinos_companhia_3m"] > 1 else
              "mais vídeo/indoor" if r["pct_ar_livre"] < 0 else "mais ao ar livre")
print({c: NOMES[p] + (f" ({sot[c]})" if c in sot else "") for c, p in mapa.items()})

f0["cluster"] = km.labels_
f0["persona_id"] = f0["cluster"].map(mapa)
f0["persona"] = f0["persona_id"].map(dict(enumerate(NOMES)))

# %% [markdown]
# ## 3. Árvore rasa que explica as personas (max_depth = 3)

# %%
tree, acc, regras = C.arvore(f0, f0["persona_id"], fit["vars"], max_depth=3, nomes=NOMES)
print(f"Acurácia de reprodução: {acc:.3f}")
print(regras)
imp = pd.Series(tree.feature_importances_, index=[F.ROTULO[v] for v in fit["vars"]]).sort_values(ascending=False)
imp.round(3)

# %% [markdown]
# ## 4. Validação: churn depois do corte e resposta à campanha de 10/08
#
# - **Churn (01/08–30/09):** mensal = saiu; anual = desligou a renovação ou saiu. Plano em 31/07.
# - **Campanha:** desfecho de 10/08 10h a 30/09. Mensal: todos; anual: só quem estava com renovação **ligada** em 31/07
#   (o anual já desligado não tem como "desligar" de novo; a saída dele é no aniversário e não depende da mensagem).
#   Diferença braço − controle em p.p., IC95% de Wald. Célula com menos de 100 por braço = **[H] hipótese**.

# %%
f0["y_churn"] = C.desfecho(f0, "2026-08-01", "2026-10-01")
f0["y_camp"] = C.desfecho(f0, "2026-08-10 10:00", "2026-10-01")
f0 = f0.merge(io.campanha()[["user_id", "grupo"]], on="user_id", how="left")
print("Na campanha:", f0["grupo"].notna().sum(), "de", len(f0))

churn = (f0.groupby(["persona_id", "persona", "plano"])["y_churn"].agg(taxa="mean", n="size").reset_index())
churn.pivot(index="persona", columns="plano", values=["taxa", "n"]).round(3)

# %%
# Os 6 grupos originais: mostra que os 3 de uso regular se comportam igual (justifica a fusão)
f0.groupby(["cluster", "plano"])["y_churn"].mean().unstack().round(3).assign(
    persona=lambda d: d.index.map(lambda c: NOMES[mapa[c]] + (f" · {sot[c]}" if c in sot else "")))

# %%
camp = f0[f0["grupo"].notna() & (f0["plano"].eq("mensal") | f0["renovacao_ligada"])].copy()
camp["plano_camp"] = camp["plano"].map({"mensal": "mensal", "anual": "anual ligado"})
ef = C.efeitos_campanha(camp, por=("persona_id", "plano_camp"))
ef["persona"] = ef["persona_id"].map(dict(enumerate(NOMES)))
ef["H"] = ef["n_braco"] < 100
ef_show = ef.assign(**{c: ef[c].round(1) for c in ["dif_pp", "ic_lo_pp", "ic_hi_pp"]},
                    taxa_controle=ef["taxa_controle"].round(3))
ef_show[["persona", "plano_camp", "braco", "n_braco", "n_controle", "taxa_controle", "dif_pp", "ic_lo_pp", "ic_hi_pp", "H"]]

# %%
# Mesma leitura nos 6 grupos originais (resposta a "qualquer mensagem")
ef6 = C.efeitos_campanha(camp, por=("cluster", "plano_camp"))
ef6[ef6["braco"].isin(["qualquer", "cupom"])].pivot(index="cluster", columns=["plano_camp", "braco"],
                                                     values="dif_pp").round(1)

# %% [markdown]
# **Checagem com o plano:** anual com zero treino em jun–jul e renovação ligada; o plano espera ~+21 p.p. com qualquer mensagem.

# %%
z = camp[camp["plano"].eq("anual") & camp["zero_treino_2m"].eq(1)]
chk_plano = C.diff_ic(z.loc[z["grupo"] != "controle", "y_camp"], z.loc[z["grupo"] == "controle", "y_camp"])
print({k: round(v, 3) for k, v in chk_plano.items()})
print("Desses, % na persona Em pausa:", round((z["persona"] == "Em pausa").mean(), 3))

# %% [markdown]
# ### Selo de Siegel (hipótese)
# Regra por plano, a partir da campanha: "qualquer mensagem" com IC inteiro acima de zero → **não perturbe**;
# algum braço com IC inteiro abaixo de zero e saída no controle > 10% → **persuadível** (com saída ≤ 10% há pouco a
# ganhar: um efeito de −3 p.p. sobre 8% é ganho pequeno e sem correção para 3 braços);
# senão, saída no controle ≤ 12% → **garantido**; > 12% → **perdido**. Todos os selos são **[H]**: a campanha não foi desenhada por persona.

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

selos = ef.groupby(["persona_id", "plano_camp"]).apply(selo).unstack()
selos.index = selos.index.map(dict(enumerate(NOMES)))
selos

# %% [markdown]
# ## 5. Aplicação aos ativos em 30/09 (mesmo scaler e centróides)

# %%
f1 = F.features_em(CORTE_ATUAL)
f1["cluster"] = C.aplicar(f1, fit, km)
f1["persona_id"] = f1["cluster"].map(mapa)
f1["persona"] = f1["persona_id"].map(dict(enumerate(NOMES)))
tam = pd.DataFrame({
    "n_0731": f0["persona"].value_counts(), "pct_0731": f0["persona"].value_counts(normalize=True),
    "n_0930": f1["persona"].value_counts(), "pct_0930": f1["persona"].value_counts(normalize=True)}).reindex(NOMES)
tam["anual_0930"] = f1.groupby("persona")["plano"].apply(lambda s: (s == "anual").mean())
print("Ativos em 30/09:", len(f1))
tam.round(3)

# %%
f0[["user_id", "persona"]].to_parquet(CACHE / "personas_0731.parquet", index=False)
f1[["user_id", "persona"]].to_parquet(CACHE / "personas_0930.parquet", index=False)

# %% [markdown]
# ## 6. Gráficos

# %%
COR = {n: viz.PERSONAS[i] for i, n in enumerate(NOMES)}
esc_cor = alt.Scale(domain=NOMES, range=[COR[n] for n in NOMES])
Zdf = pd.DataFrame(fit["Z"], columns=fit["vars"]).assign(persona=f0["persona"].values)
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
    base.mark_text(align="left", dx=3, fontSize=11, color=viz.INK).encode(
        text=alt.Text("z:Q", format="+.1f"), x=alt.X("zpos:Q")).transform_calculate(zpos="max(datum.z, 0)"),
    data=pf).properties(width=112, height=230).facet(
    column=alt.Column("persona:N", sort=NOMES, title=None,
                      header=alt.Header(labelFontSize=13, labelFontWeight=700, labelColor=viz.INK)))
p = viz.save_svg(ch_perfil, "04_perfil_personas")
display(SVG(p.read_text(encoding="utf-8")))

# %%
ch = churn.copy()
ch["plano_rot"] = ch["plano"].map({"mensal": "Mensal (saiu)", "anual": "Anual (desligou ou saiu)"})
ch["rot"] = ch.apply(lambda r: f"{viz.pct(r['taxa'], 0)} · n={r['n']:,}".replace(",", "."), axis=1)
b = alt.Chart(ch).encode(
    y=alt.Y("persona:N", sort=NOMES, title=None, axis=alt.Axis(labelFontSize=12)),
    x=alt.X("taxa:Q", title="Saída de 01/08 a 30/09", axis=alt.Axis(format="%", labelFontSize=12, titleFontSize=12),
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
    bf.mark_text(align="left", dx=5, fontSize=11, color=viz.MUTED).encode(x="ic_hi_c:Q", text="n_txt:N"),
    data=fp).properties(width=270, height=330).facet(
    column=alt.Column("plano_rot:N", sort=["Mensal", "Anual com renovação ligada"], title=None,
                      header=alt.Header(labelFontSize=13, labelFontWeight=700)))
p = viz.save_svg(ch_camp, "04_campanha_personas")
display(SVG(p.read_text(encoding="utf-8")))

# %% [markdown]
# Triângulo = célula com menos de 100 por braço ([H]). IC cortado em −35 / +45 p.p.; n = braço/controle para leitura.

# %% [markdown]
# ## 7. Cartões das personas (quem é · quanto sai · como responde)
#
# | Persona | 30/09 | Quem é | Saída 01/08–30/09 | Campanha (vs. controle) | Selo [H] |
# |---|---|---|---|---|---|
# | **Rotina firme** | 9.243 (62,7%) | ~9 dias de treino/mês, estável; 3 sotaques: mais vídeo, mais ao ar livre, treina com companhia | mensal 12,9% · anual 9,0% | mensal: cupom −4,9 p.p. [−7,5; −2,3], desafio −2,7; anual ligado: desafio −3,2 sobre base de 8% | mensal persuadível · anual garantido |
# | **Começando agora** | 2.634 (17,9%) | entrou há ~6 meses (mediana 1,5), uso subindo, ainda sem rede no app | mensal 14,8% · anual 13,2% | responde a tudo: mensal −6,5 p.p. (qualquer), anual ligado desafio −9,0 [−14,3; −3,7] | persuadível nos dois planos |
# | **Perdendo o ritmo** | 913 (6,2%) | treinava ~4 dias/mês e caiu no último mês; 3/4 anual | mensal 44,4% · anual 17,4% | anual ligado: qualquer mensagem +9,7 p.p. [+2,2; +17,2]; mensal n ≈ 55/braço [H] | anual não perturbe · mensal perdido [H] |
# | **Em pausa** | 1.963 (13,3%) | quase zero treino há meses (o "assinante fantasma"); 98% anual | anual 33,1% · mensal 30,8% (n = 39) | anual ligado: qualquer mensagem +24,0 p.p. [+18,4; +29,7] (de 9,6% para ~34%) | anual não perturbe · mensal [H] (n = 39) |
#
# **Leitura:** as duas personas de baixa atividade são justamente as que pioram quando recebem mensagem no anual
# (o efeito do plano, +21 p.p., aparece aqui como +24 p.p. no *Em pausa* e +10 p.p. no *Perdendo o ritmo*).
# As de uso ativo respondem a desafio e cupom. Isso não decide oferta (é o estrato que decide), mas confirma que a persona
# carrega informação de "como falar": com *Em pausa* e *Perdendo o ritmo* no anual, o tom certo é o silêncio.
# A árvore de profundidade 3 reproduz 87% das personas só com frequência e tendência: são personas legíveis por regra.

# % [markdown]
# ## 8. Registro

# %%
med = f0.groupby("persona")[fit["vars"] + ["relogio", "tempo_casa_meses", "zero_treino_2m", "pct_companhia"]].mean()
mix0 = f0.groupby("persona")["plano"].value_counts(normalize=True).unstack()
mix1 = f1.groupby("persona")["plano"].value_counts(normalize=True).unstack()
personas = []
for i, n in enumerate(NOMES):
    efp = ef[ef["persona_id"] == i]
    personas.append({
        "id": i, "nome": n, "cor": COR[n],
        "clusters_k6": [c for c, p_ in mapa.items() if p_ == i],
        "sotaques": [sot[c] for c, p_ in mapa.items() if p_ == i and c in sot],
        "n_0731": tam.loc[n, "n_0731"], "pct_0731": tam.loc[n, "pct_0731"],
        "n_0930": tam.loc[n, "n_0930"], "pct_0930": tam.loc[n, "pct_0930"],
        "mix_plano_0731": mix0.loc[n].to_dict(), "mix_plano_0930": mix1.loc[n].to_dict(),
        "medias_features_0731": med.loc[n].to_dict(),
        "medias_z_0731": Zdf.groupby("persona")[fit["vars"]].mean().loc[n].to_dict(),
        "churn_0801_0930": {r["plano"]: {"taxa": r["taxa"], "n": r["n"]} for _, r in churn[churn["persona"] == n].iterrows()},
        "campanha": {pl: {r["braco"]: {k: r[k] for k in ["n_braco", "n_controle", "taxa_braco", "taxa_controle",
                                                       "dif_pp", "ic_lo_pp", "ic_hi_pp", "z", "H"]}
                          for _, r in g.iterrows()} for pl, g in efp.groupby("plano_camp")},
        "selo": selos.loc[n].to_dict(),
    })

viz.record("clusters", {
    "coorte_ajuste": "ativos em 31/07/2026 (corte 2026-08-01 00:00)", "n_ajuste": len(f0),
    "coorte_atual": "ativos em 30/09/2026 (corte 2026-10-01 00:00)", "n_atual": len(f1),
    "variaveis": fit["vars"], "log1p": [v for v in F.LOG_VARS if v in fit["vars"]],
    "preenchimento_sem_treino": fit["fill"],
    "nota_qualidade": "uso_mensal conta só treinos do app; frequência/minutos/mix vêm de atividades.parquet",
    "qualidade_treinos_3m_por_relogio": qual.to_dict(orient="index"),
    "k_testados": [4, 5, 6], "silhuetas": fit["silhueta"], "k_escolhido": K,
    "mapa_cluster_persona": mapa,
    "arvore": {"max_depth": 3, "acuracia": acc, "regras": regras, "importancia": imp.to_dict()},
    "desfechos": {"churn": "01/08–30/09; mensal saiu; anual desligou ou saiu; plano em 31/07",
                  "campanha": "10/08 10h–30/09; mensal todos; anual só renovação ligada em 31/07; IC95% Wald; [H] se n_braco < 100"},
    "checagem_anual_zero_treino_jun_jul": chk_plano,
    "personas": personas,
})
print("ok")

# %% [markdown]
# ## Revisão (ponto de aprovação 1)
# 1. **Churn sem a campanha.** Quase toda a coorte de 31/07 foi sorteada em 10/08, então o churn de 01/08–30/09 mistura
#    o comportamento da persona com o efeito da mensagem. A taxa limpa é a do **grupo controle**.
# 2. **Holm nas células persona × plano × braço**, como no notebook 05: a tabela por persona é exploratória.
# 3. **Selo revisto:** persuadível quando algum braço tem IC inteiro abaixo de zero (sem o corte de 10% no controle);
#    "sem leitura" quando todo braço tem n < 100.
# 4. **Tempo de casa:** a tendência de quem chegou há menos de 3 meses é inflada, porque a média de 3 meses conta como
#    zero os meses antes da assinatura. "Começando agora" é descrita como persona de recém-chegados.

# %%
ctrl = f0[f0["grupo"].eq("controle")]
churn_ctrl = ctrl.groupby(["persona_id", "plano"])["y_churn"].agg(taxa="mean", n="size").reset_index()
churn_ctrl.pivot(index="persona_id", columns="plano", values=["taxa", "n"]).round(3)

# %%
from scipy import stats as _st
from vitaliza.campaign import holm
efh = ef[ef["braco"] != "qualquer"].copy()
efh["p"] = 2 * _st.norm.sf(efh["z"].abs())
efh["p_holm"] = holm(efh["p"].values)
efh["sig_holm"] = efh["p_holm"] < 0.05
efq = ef[ef["braco"] == "qualquer"].copy()
efq["p"] = 2 * _st.norm.sf(efq["z"].abs())
efq["p_holm"] = holm(efq["p"].values)
efq["sig_holm"] = efq["p_holm"] < 0.05
efall = pd.concat([efh, efq])
efall[["persona", "plano_camp", "braco", "dif_pp", "ic_lo_pp", "ic_hi_pp", "p", "p_holm", "sig_holm"]].round(3)

# %%
def selo_v2(g):
    q = g[g["braco"] == "qualquer"].iloc[0]
    br = g[g["braco"] != "qualquer"]
    if (br["n_braco"] < 100).all():
        return "[H] sem leitura (n pequeno)"
    if q["ic_lo_pp"] > 0:
        return "[H] não perturbe"
    if (br["ic_hi_pp"] < 0).any():
        return "[H] persuadível"
    return "[H] garantido" if q["taxa_controle"] <= 0.12 else "[H] perdido"

selos2 = ef.groupby(["persona_id", "plano_camp"]).apply(selo_v2).unstack()
selos2

# %%
casa = f0.groupby("persona_id")["tempo_casa_meses"].agg(mediana="median", media="mean")
casa["pct_menos_3m"] = f0.assign(n3=f0["tempo_casa_meses"] < 3).groupby("persona_id")["n3"].mean()
casa

# %% [markdown]
# Sinal de lesão por persona (regex do notebook 06, posts nos 90 dias até 31/07): apoia a hipótese de driver
# "quebra de rotina" em Perdendo o ritmo. Cruzamento, não causa.

# %%
LES = r"les[aã]o|lesion|machuc|fisio|tor[cç]i|doendo|joelho|tornozelo|panturrilha|fascite|repouso|vou ter que dar uma pausa"
fp_ = io.tabela("feed_posts"); fp_["data_hora"] = pd.to_datetime(fp_["data_hora"])
fp_ = fp_[(fp_["data_hora"] >= "2026-05-03") & (fp_["data_hora"] < "2026-08-01")]
les_users = set(fp_.loc[fp_["texto"].str.contains(LES, case=False), "user_id"])
les_persona = f0.assign(lesao=f0["user_id"].isin(les_users)).groupby("persona_id")["lesao"].mean()
les_persona

# %%
rev = {}
for i, nome in enumerate(NOMES):
    rev[nome] = {
        "churn_controle": {pl: {"taxa": float(r.taxa), "n": int(r.n)} for pl, r in
                           churn_ctrl[churn_ctrl.persona_id == i].set_index("plano").iterrows()},
        "holm": {f"{r.plano_camp}|{r.braco}": {"p": float(r.p), "p_holm": float(r.p_holm), "sig_holm": bool(r.sig_holm)}
                 for r in efall[efall.persona_id == i].itertuples()},
        "selo_v2": {k: v for k, v in selos2.loc[i].items()},
        "tempo_casa_mediana": float(casa.loc[i, "mediana"]), "tempo_casa_media": float(casa.loc[i, "media"]),
        "pct_menos_3m_casa": float(casa.loc[i, "pct_menos_3m"]),
        "pct_post_lesao_90d": float(les_persona.loc[i]),
    }
viz.record("clusters", {"revisao": rev, "n_testes_holm_personas": int(len(efall)),
                        "nota_tendencia": "tendência inflada para quem tem < 3 meses de casa (meses antes da assinatura contam como zero)"})
rev
