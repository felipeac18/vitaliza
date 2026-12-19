# %% [markdown]
# # 09 · Torneio de extração do onboarding (objetivo 5, decisão 31)
# Mesmas 50 respostas do piloto (notebook 07). Referência: rótulos feitos à mão por um integrante, só pelo texto
# (decisão 137); antes dela, rótulos de um rotulador por IA às cegas (decisão 33). Concorrentes:
# regex (baseline grátis), Jev (Decisions API: escolhe categorias com probabilidade; a data vem do resolvedor
# determinístico sobre o tipo que o Jev escolheu) e três LLMs gerais baratos com o prompt do piloto (system + 3
# few-shot, JSON estruturado). Vence quem tiver o maior acerto com o menor custo; custo projetado na base inteira.
#
# As respostas ficam em cache (`outputs/piloto/torneio_extracao_respostas.csv`): rodar de novo não gasta.

# %%
import sys; sys.path.insert(0, "../src")
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from vitaliza import io, llm, viz
from vitaliza import extracao as ex

PILOTO = io.REPO / "outputs" / "piloto"
CACHE = PILOTO / "torneio_extracao_respostas.csv"
MOTORES = ["jev", "gpt", "gemini", "haiku"]
CAMBIO = 5.50  # R$/US$, mesma premissa ilustrativa do notebook 07

base = pd.read_csv(PILOTO / "onboarding_50_para_rotular.csv", dtype=str)
# Referência: os rótulos feitos à mão pelo grupo (issue #6) quando existirem; senão, os do rotulador por IA.
ROT_GRUPO = PILOTO / "onboarding_50_rotulos_grupo.csv"
ROT_REF = ROT_GRUPO if ROT_GRUPO.exists() else PILOTO / "onboarding_50_rotulos_ia.csv"
print("Rótulos de referência:", ROT_REF.name)
rot = pd.read_csv(ROT_REF, dtype=str)
df = base[["onboarding_id", "respondido_em", "objetivo_texto", "como_conheceu", "dias_por_semana"]
          + [f"regex_{c}" for c in ex.CAMPOS]].merge(rot, on="onboarding_id")
len(df)

# %% [markdown]
# ## Rodar os motores (com cache)

# %%
def _rodar(args):
    motor, linha = args
    try:
        out = ex.extrair_jev(linha) if motor == "jev" else ex.extrair_llm(linha, motor)
        return {"onboarding_id": linha["onboarding_id"], "motor": motor, **out, "erro": None}
    except Exception as e:
        return {"onboarding_id": linha["onboarding_id"], "motor": motor, "erro": str(e)[:200]}

cache = pd.read_csv(CACHE, dtype={"onboarding_id": str}) if CACHE.exists() else pd.DataFrame(columns=["onboarding_id", "motor"])
feitos = set(zip(cache.onboarding_id, cache.motor))
tarefas = [(m, r) for m in MOTORES for _, r in df.iterrows() if (r["onboarding_id"], m) not in feitos]
with ThreadPoolExecutor(8) as pool:
    novos = list(pool.map(_rodar, tarefas))
resp = pd.concat([cache, pd.DataFrame(novos)], ignore_index=True) if novos else cache
# resposta sem JSON válido (categoria é obrigatória no esquema) = falha do motor, separada do acerto
resp["erro"] = resp["erro"].astype(object)
resp.loc[resp.erro.isna() & resp.objetivo_categoria.isna(), "erro"] = "json_invalido"
resp.to_csv(CACHE, index=False)
resp.groupby("motor").agg(n=("onboarding_id", "size"), erros=("erro", lambda s: s.notna().sum()),
                          custo_usd=("custo_usd", "sum"), latencia_med=("latencia_s", "median"))

# %% [markdown]
# ## Acerto por campo contra o rótulo cego

# %%
tabelas = {"regex": ex.avaliar(df, "regex", "manual")}
for m in MOTORES:
    r = resp[resp.motor == m].set_index("onboarding_id")[ex.CAMPOS].add_prefix(f"{m}_")
    tabelas[m] = ex.avaliar(df.join(r, on="onboarding_id"), m, "manual")
acerto = pd.concat({k: v.set_index("campo")["acerto"] for k, v in tabelas.items()}, axis=1)
acerto.round(3)

# %%
custo = resp.groupby("motor").agg(usd_por_mil=("custo_usd", lambda s: s.mean() * 1000),
                                  lat_p50=("latencia_s", "median"), lat_p95=("latencia_s", lambda s: s.quantile(.95)))
custo.loc["regex"] = [0.0, 0.0, 0.0]
n_base = int(len(io.tabela("onboarding")))
custo["usd_base_inteira"] = custo["usd_por_mil"] * n_base / 1000
custo["brl_base_inteira"] = custo["usd_base_inteira"] * CAMBIO
from statsmodels.stats.proportion import proportion_confint
n = len(df)
falha = resp.groupby("motor").erro.apply(lambda s: s.notna().mean()).reindex(acerto.columns).fillna(0.0)
ic = {m: proportion_confint(round(acerto.loc["linha_inteira", m] * n), n, method="wilson") for m in acerto.columns}
placar = acerto.T.join(custo)
placar["falha_formato"] = falha
placar["ic_lo"], placar["ic_hi"] = [ic[m][0] for m in placar.index], [ic[m][1] for m in placar.index]
placar = placar.sort_values(["linha_inteira", "usd_por_mil"], ascending=[False, True])
placar.round(4)

# %% [markdown]
# ## Regra do vencedor (decisão 31)
# Empatados = motores sem diferença pareada significativa contra o melhor na linha inteira (McNemar exato, p > 0,05,
# nos mesmos 50 casos); entre os empatados, vence o mais barato. Com 50 rótulos, 1 caso não separa motores.

# %%
from statsmodels.stats.contingency_tables import mcnemar

def _linha_ok(m):
    if m == "regex":
        pred = df[[f"regex_{c}" for c in ex.CAMPOS]].set_axis(ex.CAMPOS, axis=1)
    else:
        pred = df[["onboarding_id"]].join(resp[resp.motor == m].set_index("onboarding_id")[ex.CAMPOS], on="onboarding_id")
    ok = pd.Series(True, index=df.index)
    for c in ex.CAMPOS:
        nul = "false" if c == "tem_evento_com_prazo" else "∅"
        ok &= pred[c].map(ex._norm_val).fillna(nul).eq(df[f"manual_{c}"].map(ex._norm_val).fillna(nul))
    return ok

oks = {m: _linha_ok(m) for m in placar.index}
melhor_m = placar.index[0]
p_mcnemar = {}
for m in placar.index:
    a, b = oks[melhor_m], oks[m]
    tab = [[int((a & b).sum()), int((a & ~b).sum())], [int((~a & b).sum()), int((~a & ~b).sum())]]
    p_mcnemar[m] = 1.0 if m == melhor_m else float(mcnemar(tab, exact=True).pvalue)
empatados = placar[[p_mcnemar[m] > 0.05 for m in placar.index]]
vencedor = empatados.sort_values(["usd_por_mil", "lat_p50"]).index[0]
vencedor, list(empatados.index), {m: round(v, 4) for m, v in p_mcnemar.items()}

# %% [markdown]
# ## Estabilidade do rótulo
# A rotulagem foi refeita (v3) com um arquivo só de texto, sem a coluna `estrato` (que revelava o regex). Concordância
# por campo entre v2 e v3 mostra quanto o rótulo depende da ancoragem.

# %%
v2p = PILOTO / "onboarding_50_rotulos_ia_v2_viu_estrato.csv"
concord = None
if v2p.exists():
    v2 = pd.read_csv(v2p, dtype=str).set_index("onboarding_id")
    v3 = rot.set_index("onboarding_id")
    concord = {c: float((v2[f"manual_{c}"].map(ex._norm_val).fillna("∅")
                         == v3.loc[v2.index, f"manual_{c}"].map(ex._norm_val).fillna("∅")).mean()) for c in ex.CAMPOS}
concord

# %% [markdown]
# ## O que pesa para o modelo de churn: "tem evento com prazo"
# É o campo que vira feature (evento perto → motivo para ficar; evento passado → risco). Precisão e recall
# contra o rótulo cego, por motor.

# %%
def _pr(m):
    if m == "regex":
        a = df["regex_tem_evento_com_prazo"].map(ex._norm_val).fillna("false").eq("true")
    else:
        r = resp[resp.motor == m].set_index("onboarding_id")["tem_evento_com_prazo"]
        a = df["onboarding_id"].map(r).map(ex._norm_val).fillna("false").eq("true")
    b = df["manual_tem_evento_com_prazo"].map(ex._norm_val).fillna("false").eq("true")
    tp = int((a & b).sum())
    return {"precisao": tp / max(int(a.sum()), 1), "recall": tp / max(int(b.sum()), 1), "positivos_rotulo": int(b.sum())}

evento = pd.DataFrame({m: _pr(m) for m in ["regex"] + MOTORES}).T
evento.round(3)

# %%
viz.record("extracao_torneio", {
    "n": int(len(df)), "rotulo": ("humano: um integrante, só pelo texto, sem ver IA nem regex (decisão 137)" if ROT_REF == ROT_GRUPO
           else "cego, IA (decisão 33)"),
    "motores": {"regex": "regras (notebook 07)", **{m: llm.MODELOS.get(m, llm.JEV) for m in MOTORES}},
    "acerto": {m: {c: round(float(v), 4) for c, v in acerto[m].items()} for m in acerto.columns},
    "evento_com_prazo": {m: {k: round(float(v), 4) for k, v in r.items()} for m, r in evento.iterrows()},
    "custo": {m: {"usd_por_mil": round(float(r.usd_por_mil), 4), "lat_p50_s": round(float(r.lat_p50), 3),
                  "lat_p95_s": round(float(r.lat_p95), 3), "brl_base_inteira": round(float(r.brl_base_inteira), 2)}
              for m, r in custo.iterrows()},
    "n_onboarding_base": n_base, "cambio_brl_usd": CAMBIO,
    "vencedor": vencedor, "empatados": list(empatados.index),
    "regra_vencedor": "McNemar exato pareado contra o melhor (p > 0,05) = empate; vence o mais barato",
    "p_mcnemar_vs_melhor": p_mcnemar,
    "linha_inteira_ic_wilson": {m: [round(float(r.ic_lo), 4), round(float(r.ic_hi), 4)] for m, r in placar.iterrows()},
    "falha_formato": {m: round(float(v), 4) for m, v in falha.items()},
    "concordancia_rotulo_v2_v3": concord,
    "rotulador_viu": "outputs/piloto/onboarding_50_visto_pelo_rotulador.csv (só texto; sem regex, sem estrato)",
    "amostra": "estratificada pelo regex (20 com evento, 30 sem) no notebook 07: desenho amostral, não visível ao rotulador",
    "nota": "Jev: categorias por choice com probabilidade; data pelo resolvedor determinístico sobre o tipo do Jev",
})
placar.round(3)
