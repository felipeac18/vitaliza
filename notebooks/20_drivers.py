# %% [markdown]
# # 20 · Drivers por segmento: o que dá para testar hoje
# **S10 · banca de Negócios.** Cada segmento tem uma hipótese de driver [H] (`segmentos.FICHA`). Três delas já podem ser
# confrontadas com o dado que temos, sem esperar os experimentos:
# - **Estúdio** — "a renomeação do funcional para HIIT em abr/26 coincide com a mudança de catálogo": diferença em
#   diferenças da saída do Estúdio contra as demais modalidades, antes × depois de abril/26.
# - **Ciclista** — "sazonalidade e clima: o uso cai fora da temporada": uso de pedal por mês contra as demais
#   modalidades e saída no inverno (janela jun–jul) contra o verão (fev–mar), também em diferença em diferenças.
# - **Corredor de prova** — "passada a prova, some o motivo para pagar": saída de quem já passou do evento-alvo do
#   onboarding contra quem ainda vai correr, com ajuste de calendário.
#
# **Regra do veredito (declarada antes de rodar):** *confirma* se o efeito vai na direção da hipótese e o IC95% exclui
# zero; *refuta* se o IC95% exclui efeitos na direção da hipótese; *inconclusivo* no resto. Nenhum desses testes é
# sorteio: são **correlacionais** (o Estúdio e o Ciclista, quase-experimentais por diferença em diferenças). Usamos só
# os cortes de 2026 antes da campanha (01/02 a 01/06): nada vem de braço tratado.

# %%
import sys; sys.path.insert(0, "../src")
import json
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import statsmodels.api as sm
from vitaliza import io, segmentos as S, viz

CACHE = io.REPO / "outputs" / "cache"
SEMENTE, B = 42, 1000
CORTES = ["2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01", "2026-06-01"]


def pct(x, d=1):
    return viz.pct(x, d)


def pp(x):
    return f"{100 * x:+.1f}".replace(".", ",") + " p.p."


base = pd.read_parquet(CACHE / "base_empilhada_v2.parquet")
base = base[base["corte"].isin(CORTES)].reset_index(drop=True)
mods = pd.concat([S.esporte_em(cc)[["user_id", "modalidade"]].assign(corte=cc) for cc in CORTES], ignore_index=True)
b = base.merge(mods, on=["user_id", "corte"], how="left")
b = b[b["modalidade"].notna()].reset_index(drop=True)
print(b.groupby(["corte", "modalidade"]).size().unstack().fillna(0).astype(int))


def did(df, grupo, pos, B=B, semente=SEMENTE):
    """(grupo pós − grupo pré) − (outros pós − outros pré) na taxa de saída em 60 dias; IC por bootstrap de usuários
    (vetorizado: somas e contagens por usuário × célula, reamostradas com pesos multinomiais)."""
    cel = df[grupo].astype(int) * 2 + df[pos].astype(int)            # 0 outros-pré, 1 outros-pós, 2 grupo-pré, 3 grupo-pós
    u, iu = np.unique(df["user_id"], return_inverse=True)
    Sm, Nm = np.zeros((len(u), 4)), np.zeros((len(u), 4))
    np.add.at(Sm, (iu, cel.to_numpy()), df["rotulo"].to_numpy(float))
    np.add.at(Nm, (iu, cel.to_numpy()), 1.0)

    def est(k):
        t = (k @ Sm) / (k @ Nm)
        return (t[3] - t[2]) - (t[1] - t[0])
    pt = est(np.ones(len(u)))
    rng = np.random.default_rng(semente)
    bs = [est(np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u)).astype(float)) for _ in range(B)]
    return float(pt), [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def veredito(ic, sinal=+1):
    lo, hi = ic
    if sinal * lo > 0 and sinal * hi > 0:
        return "confirma"
    if (sinal > 0 and hi < 0) or (sinal < 0 and lo > 0):
        return "refuta"
    return "inconclusivo"

# %% [markdown]
# ## Estúdio: a troca de catálogo de abril/26 aumentou a saída?
# Pré = corte de 01/02 (janela fev–mar, antes da troca); pós = cortes de 01/04 a 01/06 (janelas de abril em diante).
# O corte de 01/03 (janela mar–abr) atravessa a troca e fica fora da conta principal (entra na sensibilidade).
# O reajuste do mensal (01/03/2026) bate em todos: a diferença em diferenças o desconta se ele afetou as modalidades
# por igual. Com um único corte pré, a tendência paralela não é testável: declarado.

# %%
e = b[b["corte"].isin(["2026-02-01", "2026-04-01", "2026-05-01", "2026-06-01"])].copy()
e["estudio"], e["pos"] = e["modalidade"].eq("estudio"), e["corte"].ge("2026-04-01")
did_est, ic_est = did(e, "estudio", "pos")
e2 = b.copy()
e2["estudio"], e2["pos"] = e2["modalidade"].eq("estudio"), e2["corte"].ge("2026-04-01")
did_est2, ic_est2 = did(e2, "estudio", "pos")
taxas_est = e.groupby(["estudio", "pos"])["rotulo"].mean().unstack()
estudio = {"segmento": "estudio", "hipotese": S.FICHA["estudio"]["driver"],
           "teste": "diferença em diferenças da saída em 60 dias: Estúdio × demais modalidades, pós × pré abr/26",
           "pre": ["2026-02-01"], "pos": ["2026-04-01", "2026-05-01", "2026-06-01"],
           "efeito_pp": 100 * did_est, "ic_pp": [100 * ic_est[0], 100 * ic_est[1]],
           "sensibilidade_com_marco_como_pre": {"efeito_pp": 100 * did_est2, "ic_pp": [100 * ic_est2[0], 100 * ic_est2[1]]},
           "taxas": {f"{'estudio' if g else 'demais'}_{'pos' if t else 'pre'}": float(taxas_est.loc[g, t]) for g in (True, False) for t in (False, True)},
           "n_linhas": int(len(e)), "veredito": veredito(ic_est, +1),
           "natureza": "quase-experimental (DiD), correlacional; um corte pré: tendência paralela não testável"}
print(estudio["veredito"], pp(did_est), [pp(x) for x in ic_est])

# %% [markdown]
# ## Ciclista: o pedal é mais sazonal que as outras modalidades?
# O data room só tem o tipo de atividade de 2026 (jan a set): **não dá para olhar 2025 por modalidade**. Testamos o que
# 2026 permite: (1) uso — atividades de pedal por mês, contra as demais, normalizadas por janeiro; (2) saída — inverno
# (corte de 01/06, janela jun–jul) contra verão (corte de 01/02, janela fev–mar), em diferença em diferenças.

# %%
at = io.atividades()
at["mes"] = at["inicio"].dt.to_period("M").astype(str)
uso = at.assign(pedal=at["tipo"].eq("pedal")).groupby(["mes", "pedal"]).size().unstack()
indice = (uso / uso.iloc[0]).rename(columns={True: "pedal", False: "demais"})
queda_inverno = {k: float(indice.loc[["2026-06", "2026-07"], k].mean() - 1) for k in ["pedal", "demais"]}
c2 = b[b["corte"].isin(["2026-02-01", "2026-06-01"])].copy()
c2["pedal"], c2["inverno"] = c2["modalidade"].eq("pedal"), c2["corte"].eq("2026-06-01")
did_ped, ic_ped = did(c2, "pedal", "inverno")
ciclista = {"segmento": "pedal", "hipotese": S.FICHA["pedal"]["driver"],
            "limite": "atividades por tipo só existem de jan a set/2026; a sazonalidade de 2025 por modalidade não é observável",
            "uso_indice_mensal": indice.round(4).to_dict(), "queda_uso_jun_jul_vs_jan": queda_inverno,
            "teste": "DiD da saída em 60 dias: pedal × demais, inverno (01/06) × verão (01/02)",
            "efeito_pp": 100 * did_ped, "ic_pp": [100 * ic_ped[0], 100 * ic_ped[1]], "n_linhas": int(len(c2)),
            "veredito": veredito(ic_ped, +1),
            "leitura_uso": ("o uso do pedal cai no inverno " + ("mais" if queda_inverno["pedal"] < queda_inverno["demais"] else "menos")
                            + " que o das demais modalidades"),
            "natureza": "quase-experimental (DiD), correlacional; um inverno só"}
print(ciclista["veredito"], pp(did_ped), [pp(x) for x in ic_ped], queda_inverno)

# %% [markdown]
# ## Corredor de prova: passada a prova, a saída sobe?
# Entre quem corre e tem evento-alvo no onboarding: saída de quem já passou do evento (nos 90 dias antes do corte)
# contra quem ainda vai correr. Ajuste de calendário (tempo de casa, dias até a cobrança, plano), erro-padrão agrupado
# por usuário (a mesma pessoa aparece em vários cortes).

# %%
cp = b[b["modalidade"].eq("corrida") & (b["evento_futuro"].eq(1) | b["evento_passou_90d"].eq(1))].copy()
cp["passou"] = cp["evento_passou_90d"].eq(1) & cp["evento_futuro"].eq(0)
tx = cp.groupby("passou")["rotulo"].agg(["mean", "size"])
X = pd.DataFrame({"passou": cp["passou"].astype(float), "log_tempo_casa": np.log1p(cp["tempo_casa_meses"]),
                  "log_dias_renov": np.log1p(cp["dias_ate_renovacao"].clip(lower=0)), "P2": cp["publico"].eq("P2").astype(float)})
X = sm.add_constant(X)
glm = sm.GLM(cp["rotulo"].astype(float), X, family=sm.families.Binomial()).fit(
    cov_type="cluster", cov_kwds={"groups": pd.factorize(cp["user_id"])[0]})
coef, se = float(glm.params["passou"]), float(glm.bse["passou"])
or_ic = [float(np.exp(coef - 1.96 * se)), float(np.exp(coef + 1.96 * se))]
dif = float(tx.loc[True, "mean"] - tx.loc[False, "mean"])
corredor = {"segmento": "corrida_prova", "hipotese": S.FICHA["corrida_prova"]["driver"],
            "teste": "saída em 60 dias: evento já passou × evento por vir (corredores), logística com ajuste de calendário",
            "taxa_passou": float(tx.loc[True, "mean"]), "n_passou": int(tx.loc[True, "size"]),
            "taxa_por_vir": float(tx.loc[False, "mean"]), "n_por_vir": int(tx.loc[False, "size"]),
            "diferenca_bruta_pp": 100 * dif, "odds_ratio_ajustado": float(np.exp(coef)), "odds_ratio_ic": or_ic,
            "veredito": veredito([np.log(or_ic[0]), np.log(or_ic[1])], +1),
            "natureza": "correlacional (sem sorteio; ajuste de calendário, erro agrupado por usuário)"}
print(corredor["veredito"], pct(corredor["taxa_passou"]), "×", pct(corredor["taxa_por_vir"]), or_ic)

# %%
drivers = {"fonte": "notebooks/20_drivers.py (cortes de 01/02 a 01/06/2026, P1 e P2, rótulo de 60 dias)",
           "regra_veredito": "confirma: efeito na direção da hipótese com IC95% excluindo zero; refuta: IC95% exclui a direção "
                             "da hipótese; inconclusivo: o resto",
           "natureza": "todos correlacionais (nenhum vem de sorteio nem de braço tratado); DiD = quase-experimental",
           "por_segmento": {"estudio": estudio, "pedal": ciclista, "corrida_prova": corredor},
           "demais_segmentos": "drivers seguem [H]; leitura por segmento no E1 e no E5 (teste do conteúdo)"}
drivers["resumo"] = {k: v["veredito"] for k, v in drivers["por_segmento"].items()}
viz.record("drivers", drivers)
viz.merge_results()
drivers["resumo"]
