# %% [markdown]
# # 09 · Torneio de extração do onboarding (objetivo 5, decisão 31)
# Mesmas 50 respostas do piloto (notebook 07), rotuladas às cegas (decisão 33). Concorrentes:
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
rot = pd.read_csv(PILOTO / "onboarding_50_rotulos_ia.csv", dtype=str)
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
placar = acerto.T.join(custo)
placar = placar.sort_values(["linha_inteira", "usd_por_mil"], ascending=[False, True])
placar.round(4)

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
vencedor = placar.index[0]
viz.record("extracao_torneio", {
    "n": int(len(df)), "rotulo": "cego, IA (decisão 33); Felipe confere 10 no fim",
    "motores": {"regex": "regras (notebook 07)", **{m: llm.MODELOS.get(m, llm.JEV) for m in MOTORES}},
    "acerto": {m: {c: round(float(v), 4) for c, v in acerto[m].items()} for m in acerto.columns},
    "evento_com_prazo": {m: {k: round(float(v), 4) for k, v in r.items()} for m, r in evento.iterrows()},
    "custo": {m: {"usd_por_mil": round(float(r.usd_por_mil), 4), "lat_p50_s": round(float(r.lat_p50), 3),
                  "lat_p95_s": round(float(r.lat_p95), 3), "brl_base_inteira": round(float(r.brl_base_inteira), 2)}
              for m, r in custo.iterrows()},
    "n_onboarding_base": n_base, "cambio_brl_usd": CAMBIO,
    "vencedor_linha_inteira": vencedor,
    "nota": "Jev: categorias por choice com probabilidade; data pelo resolvedor determinístico sobre o tipo do Jev",
})
placar.round(3)
