# %% [markdown]
# # 22 · Quem são os assinantes da Vitaliza (antes de qualquer segmentação)
#
# **Pergunta:** quem são as 14.753 pessoas que pagam a Vitaliza em 30/09/2026? Este notebook descreve a base pelo
# que ela diz sobre as pessoas (idade, sexo, região, como chegaram, relógio, objetivo declarado, plano e tempo de casa)
# **sem olhar quem saiu**. A saída e o risco ficam para depois, como leitura dos segmentos (issue #1).
#
# **Coorte:** assinaturas ativas em 30/09 (`asof.status_em("2026-10-01")`, contas internas fora), uma linha por pessoa.
#
# **O que este notebook não decide.** Três pontos de qualidade aparecem aqui medidos, mas o tratamento é decisão do grupo
# e vai para o `decisoes.md` quando o grupo decidir: datas de nascimento padrão, cobranças duplicadas e a regra das
# contas de teste. Enquanto isso, a idade é mostrada **sem** as datas padrão, com a contagem delas ao lado.

# %%
import sys; sys.path.insert(0, "../src")
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt

from vitaliza import asof, io, viz
from vitaliza import extracao as X

pd.set_option("display.width", 200)
CORTE = pd.Timestamp("2026-10-01")          # convenção do projeto: ativo em 30/09 = status antes de 01/10 00:00
REF_IDADE = pd.Timestamp("2026-09-30")

# %% [markdown]
# ## 1. A coorte

# %%
s = asof.status_em(CORTE).drop_duplicates("user_id", keep="last")
u = io.usuarios()
b = s.merge(u, on="user_id", how="left", suffixes=("", "_u"))
print("Assinantes ativos em 30/09:", len(b))
b["plano"].value_counts().to_frame("n").assign(pct=lambda d: (d.n / d.n.sum()).round(3))

# %% [markdown]
# ## 2. Qualidade das colunas que descrevem pessoas
#
# **Datas de nascimento padrão.** Duas datas se repetem muito além do esperado: 1900-01-01 (idade de 126 anos) e
# 2031-05-12 (data no futuro). São valores-padrão de sistema, não nascimentos. Abaixo, a contagem na base toda e entre
# os assinantes ativos.

# %%
PADRAO = pd.to_datetime(["1900-01-01", "2031-05-12"])
cont_padrao = pd.DataFrame({
    "base toda (64.948 contas)": u["data_nascimento"].isin(PADRAO).groupby(u["data_nascimento"]).sum().reindex(PADRAO),
    "assinantes ativos em 30/09": b["data_nascimento"].isin(PADRAO).groupby(b["data_nascimento"]).sum().reindex(PADRAO),
}).fillna(0).astype(int)
cont_padrao.index = cont_padrao.index.strftime("%Y-%m-%d")
cont_padrao.loc["total"] = cont_padrao.sum()
print("Sem data de nascimento (vazio) entre os ativos:", int(b["data_nascimento"].isna().sum()))
cont_padrao

# %% [markdown]
# **Contas de teste.** O projeto retira as contas do canal de aquisição "interno". Conferência pedida no feedback:
# esse canal e o domínio de e-mail da empresa marcam as mesmas contas?

# %%
dom = set(u.loc[u["email"].str.contains("@vitaliza", case=False, na=False), "user_id"])
intc = set(u.loc[u["canal_aquisicao"].eq("interno"), "user_id"])
conf_internos = {"dominio_vitaliza": len(dom), "canal_interno": len(intc), "nos_dois": len(dom & intc),
                 "so_dominio": len(dom - intc), "so_canal": len(intc - dom),
                 "dominios": u.loc[u["user_id"].isin(dom), "email"].str.split("@").str[1].value_counts().to_dict()}
conf_internos

# %% [markdown]
# **Cobranças duplicadas.** Duas leituras, da mais estrita para a mais larga. Nenhuma é usada nas variáveis de hoje
# (receita por pessoa não entra no agrupamento), mas vira um problema quando receita entrar.

# %%
p = io.pagamentos()
chave_estrita = ["user_id", "data_hora", "valor", "metodo", "status", "tentativa"]
dup_estrita = p.duplicated(chave_estrita, keep="first")
ap = p[p["status"].eq("aprovado")].assign(dia=lambda d: d["data_hora"].dt.date)
dup_dia = ap.duplicated(["user_id", "dia", "valor"], keep="first")
dup_cob = {
    "cobrancas": len(p),
    "linhas_identicas_repetidas": int(dup_estrita.sum()),
    "aprovadas_mesmo_dia_mesmo_valor_repetidas": int(dup_dia.sum()),
    "pessoas_com_aprovada_repetida_no_dia": int(ap.loc[dup_dia, "user_id"].nunique()),
    "valor_repetido_brl": float(ap.loc[dup_dia, "valor"].sum()),
}
dup_cob

# %%
# Exemplos da leitura larga, para o grupo olhar antes de decidir
ap.loc[ap.duplicated(["user_id", "dia", "valor"], keep=False)].sort_values(["user_id", "data_hora"]).head(10)[
    ["pagamento_id", "user_id", "data_hora", "valor", "metodo", "tentativa"]]

# %% [markdown]
# ## 3. Quem são: idade, sexo e região

# %%
valida = b["data_nascimento"].notna() & ~b["data_nascimento"].isin(PADRAO)
b["idade"] = np.where(valida, (REF_IDADE - b["data_nascimento"]).dt.days / 365.25, np.nan)
FAIXAS = [0, 18, 25, 35, 45, 55, 65, 200]
ROT_FAIXA = ["< 18", "18–24", "25–34", "35–44", "45–54", "55–64", "65+"]
b["faixa_idade"] = pd.cut(b["idade"], FAIXAS, right=False, labels=ROT_FAIXA)
print("Idade (só datas válidas, n = %d):" % valida.sum())
b["idade"].describe(percentiles=[.25, .5, .75]).round(1)

# %%
fx = b["faixa_idade"].value_counts().reindex(ROT_FAIXA).rename("n").reset_index().rename(columns={"index": "faixa_idade"})
fx["pct"] = fx["n"] / fx["n"].sum()
alt.Chart(fx).mark_bar(color=viz.DATA["valor"]).encode(
    x=alt.X("faixa_idade:N", sort=ROT_FAIXA, title="Faixa de idade"),
    y=alt.Y("pct:Q", axis=alt.Axis(format="%"), title="% dos assinantes com data válida"),
    tooltip=["faixa_idade", "n", alt.Tooltip("pct:Q", format=".1%")],
).properties(width=520, height=240, title="Idade dos assinantes ativos em 30/09")

# %%
def dist(col, nome=None, top=None):
    v = b[col].astype("object").fillna("(vazio)").value_counts()
    if top:
        v = pd.concat([v.head(top), pd.Series({"(outros)": v.iloc[top:].sum()})]) if len(v) > top else v
    t = v.rename("n").to_frame()
    t["pct"] = (t["n"] / t["n"].sum()).round(3)
    t.index.name = nome or col
    return t

dist("sexo")

# %%
dist("uf")

# %%
b.groupby("uf")["cidade"].agg(lambda s: s.value_counts().head(3).to_dict()).rename("3 cidades mais comuns (texto livre)").to_frame()

# %% [markdown]
# ## 4. Como chegaram, que celular e relógio usam

# %%
dist("canal_aquisicao")

# %%
pd.concat({"sistema (como gravado)": dist("sistema"),
           "sistema (normalizado)": b["sistema"].str.lower().value_counts().rename("n").to_frame().assign(
               pct=lambda d: (d.n / d.n.sum()).round(3))}, axis=0)

# %%
dist("relogio_conectado")

# %% [markdown]
# ## 5. O que declararam no onboarding
#
# Objetivo, como conheceram e dias por semana vêm de texto livre. A categoria usa o extrator por regras que o projeto
# já tem (`extracao.extrair_regex`). Ele foi escolhido no torneio da issue #6, cujos rótulos de referência ainda vão
# ser refeitos à mão pelo grupo, então a categoria é uma leitura aproximada.

# %%
ob = io.tabela("onboarding").drop_duplicates("user_id", keep="last")
ob = ob[ob["user_id"].isin(b["user_id"])]
rx = X.extrair_regex_df(ob)
ob = pd.concat([ob, rx], axis=1)
b = b.merge(ob[["user_id", "nivel", "regex_objetivo_categoria", "regex_canal_conheceu",
                "regex_dias_por_semana_num", "regex_tem_evento_com_prazo", "regex_tipo_evento"]],
            on="user_id", how="left")
print("Ativos com onboarding:", ob["user_id"].nunique(), "de", len(b))
dist("regex_objetivo_categoria", "objetivo (categoria por regras)")

# %%
dist("nivel", "nível autodeclarado")

# %%
dist("regex_dias_por_semana_num", "dias por semana que pretende treinar")

# %%
dist("regex_tipo_evento", "evento com prazo citado no objetivo")

# %% [markdown]
# ## 6. Plano, canal de pagamento e tempo de casa

# %%
pd.crosstab(b["plano"], b["canal_cobranca"], normalize="index").round(3)

# %%
b["faixa_casa"] = pd.cut(b["tempo_casa_meses"], [0, 3, 6, 12, 24, 1e9], right=False,
                         labels=["< 3 m", "3–6 m", "6–12 m", "1–2 anos", "2+ anos"])
pd.crosstab(b["faixa_casa"], b["plano"], margins=True)

# %% [markdown]
# ## 7. Cruzamentos que descrevem pessoas (sem saída)
#
# Três leituras para os cartões de persona: idade × objetivo, relógio × nível e canal de aquisição × idade.

# %%
pd.crosstab(b["faixa_idade"], b["regex_objetivo_categoria"], normalize="index").round(2)

# %%
pd.crosstab(b["relogio_conectado"], b["nivel"], normalize="index").round(2)

# %%
b.groupby("canal_aquisicao")["idade"].median().round(1).sort_values().rename("idade mediana").to_frame()

# %% [markdown]
# ## 8. Registro
#
# Os números deste notebook vão para `outputs/results/perfil_assinantes.json`. O `outputs/results.json` canônico não é
# regerado aqui: isso acontece na integração, depois de o grupo revisar.

# %%
def _dict(col):
    return b[col].astype("object").fillna("(vazio)").value_counts().to_dict()

viz.record("perfil_assinantes", {
    "coorte": {"corte": "2026-10-01", "n": int(len(b)), "plano": _dict("plano")},
    "qualidade": {
        "nascimento_padrao": cont_padrao.to_dict(),
        "nascimento_vazio_ativos": int(b["data_nascimento"].isna().sum()),
        "contas_teste": conf_internos,
        "cobrancas_duplicadas": dup_cob,
    },
    "idade": {"n_validas": int(valida.sum()), "mediana": float(b["idade"].median()),
              "q1": float(b["idade"].quantile(.25)), "q3": float(b["idade"].quantile(.75)),
              "faixas": b["faixa_idade"].value_counts().reindex(ROT_FAIXA).to_dict()},
    "sexo": _dict("sexo"), "uf": _dict("uf"), "canal_aquisicao": _dict("canal_aquisicao"),
    "relogio": _dict("relogio_conectado"), "nivel": _dict("nivel"),
    "objetivo_regex": _dict("regex_objetivo_categoria"),
})
print("ok")
