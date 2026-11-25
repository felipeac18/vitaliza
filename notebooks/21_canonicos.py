# %% [markdown]
# # 21 · Números canônicos: uma fonte para o Board Deck, o Plano, o Excel e o app
# **S10 · revisão final.** Deck e Plano divergiam porque cada um fazia a sua conta. Aqui cada número disputado vira UMA
# chave, com a definição e a frase que os entregáveis copiam (decisões 118–123):
# 1. `segmentos.quadrante_canonico` — quadrante A7 de cada segmento (valor × risco), com critério escrito;
# 2. `canonicos.ltv` — LTV de manchete e variantes nomeadas, cada uma com a razão LTV/CAC;
# 3. `canonicos.vies_calibracao` — o viés de calibração que se cita, e de onde vêm os outros;
# 4. `canonicos.travas_genai` — quantas checagens a mensagem passa, e quais;
# 5. `canonicos.custo_reposicao` — o R$ por mês para repor quem sai, com a fórmula;
# 6. `canonicos.sensibilidade_phi` — o lucro com φ = 0,25, com a regra de arredondamento.

# %%
import sys; sys.path.insert(0, "../src")
import json
import numpy as np
import pandas as pd
from scipy import stats
from vitaliza import io, politica as pl, politica_v2 as pv, segmentos as S, viz

CACHE = io.REPO / "outputs" / "cache"
R = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
c = pl.cenario(pl.carregar_premissas(), "base")


def brl(x, d=0):
    return f"R$ {x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def sc(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")

# %% [markdown]
# ## 1. Quadrante A7 de cada segmento (carteira v2 de 30/09, score de produção v2)
# - **Risco** = lift do segmento: p médio do segmento ÷ p médio do seu público, ponderado por P1 e P2 (a mesma conta do
#   notebook 16). Risco alto se lift ≥ 1 (acima da média).
# - **Valor** = R$ em risco por pessoa: Σ p × V ÷ pagantes P1 + P2 do segmento (V = valor de reter, φ × LTV). Valor alto
#   se ≥ o R$ em risco por pessoa da carteira.
# - **Quadrante:** Priorizar (valor alto · risco alto), Proteger (valor alto · risco baixo), Monitorar (valor baixo · risco
#   alto), Manter (valor baixo · risco baixo).
# - **Zona fora da matriz:** "Não acordar" se metade ou mais dos pagantes P1 + P2 do segmento está parada (o contato faz
#   sair): substitui o quadrante. **Marcador "a validar"** (não substitui o quadrante): menos de 400 pagantes P1 + P2 [H],
#   leitura por segmento sem n no E1. A decisão de cada cliente continua sendo a da regra (notebook 17).

# %%
cart = pd.read_parquet(CACHE / "carteira_v2_30_09.parquet")
a = cart[cart["publico"].isin(["P1", "P2"])].copy()
a["valor_em_risco"] = a["p_churn"] * a["valor_retencao_brl"]
ref = a.groupby("publico")["p_churn"].mean()
base_pp = float(a["valor_em_risco"].sum() / len(a))
linhas = []
for sid in S.IDS:
    x = a[a["segmento"].astype(str).eq(sid)]
    n = len(x)
    lift = float(sum((x["publico"] == pub).sum() * x.loc[x["publico"].eq(pub), "p_churn"].mean() / ref[pub]
                     for pub in ["P1", "P2"] if (x["publico"] == pub).any()) / n)
    vr = float(x["valor_em_risco"].sum())
    pp = vr / n
    risco_alto, valor_alto = lift >= 1.0, pp >= base_pp
    quad = ("Priorizar" if valor_alto and risco_alto else "Proteger" if valor_alto else
            "Monitorar" if risco_alto else "Manter")
    parado = float(x["parado"].mean())
    zona = "Não acordar" if parado >= 0.5 else None
    marcador = "a validar (menos de 400 pagantes P1 + P2)" if n < 400 else None
    linhas.append({"segmento_id": sid, "segmento": S.NOME[sid], "n_P1_P2": n, "lift": lift, "risco": "alto" if risco_alto else "baixo",
                   "valor_em_risco_brl": vr, "valor_em_risco_por_pessoa_brl": pp, "valor": "alto" if valor_alto else "baixo",
                   "quadrante": quad, "zona": zona, "quadrante_canonico": zona or quad, "marcador": marcador, "fracao_parada": parado,
                   "contatados_v2": int(x["acao"].eq("contatar").sum()), "nao_perturbe_v2": int(x["acao"].eq("deixar quieto").sum())})
q = pd.DataFrame(linhas)
rho = float(stats.spearmanr(q["lift"], q["valor_em_risco_por_pessoa_brl"]).statistic)
rho_tot = float(stats.spearmanr(q["lift"], q["valor_em_risco_brl"]).statistic)
maior = q.loc[q["valor_em_risco_brl"].idxmax()]
frase_valor = (f"Por pessoa, o R$ em risco acompanha o risco (Spearman {sc(rho)} entre o lift e o R$ por pessoa nos 11 "
               f"segmentos); no total, não: o total segue o tamanho (Spearman {sc(rho_tot)}). O maior R$ em risco total é o do "
               f"{maior['segmento']} ({brl(maior['valor_em_risco_brl'])}), com lift de {sc(maior['lift'])}×.")
quadrante = {"criterio": {"risco": "lift = p médio do segmento ÷ p médio do público (P1 e P2 ponderados); alto se ≥ 1",
                          "valor": "R$ em risco por pessoa = Σ p × V ÷ pagantes P1 + P2; alto se ≥ o da carteira",
                          "valor_por_pessoa_carteira_brl": base_pp,
                          "zonas": "Não acordar (substitui o quadrante): ≥ 50% parados; marcador 'a validar': < 400 pagantes P1 + P2 [H]",
                          "fonte": "carteira_v2_30_09 (score de produção v2), mesmas contas do notebook 16"},
             "lista": q.to_dict(orient="records"), "por_id": {r["segmento_id"]: r for r in q.to_dict(orient="records")},
             "spearman_lift_valor_por_pessoa": rho, "spearman_lift_valor_total": rho_tot, "frase": frase_valor,
             "nota": "segmentos.lista (notebook 16) traz 'contatados' e 'nao_perturbe' da carteira v1; use os campos _v2 daqui"}
print(frase_valor)
q[["segmento", "n_P1_P2", "lift", "valor_em_risco_por_pessoa_brl", "valor_em_risco_brl", "quadrante_canonico"]].round(2)

# %% [markdown]
# ## 2. LTV de manchete e variantes nomeadas
# A manchete é o LTV de 12 meses do **mensal no mix de canais da base** (`threshold.ltv.mensal_mix_brl`), o mesmo que entra
# no valor de reter e no t\*. As variantes ficam nomeadas, com a sua razão LTV/CAC; nenhuma substitui a manchete.

# %%
TH = R["threshold"]
d = pl.preparar(pd.read_parquet(CACHE / "base_v2_30_09.parquet"), dict(c, persistencia_phi_anual=c["persistencia_phi"]))
d["LTV"] = pv.ltv(d["plano"], d["canal_cobranca"], c)
cac = c["cac"]
ltv_man = TH["ltv"]["mensal_mix_brl"]
K_2025 = pl.carregar_premissas()["churn_pos_retencao_k"]["faixa"]["otimista"]  # churn médio de 2025 (premissas)
variantes = {"mensal_por_canal": {k: {"ltv_brl": v, "ltv_cac": v / cac} for k, v in TH["ltv"]["mensal_por_canal_brl"].items()},
             "mensal_ponderado_carteira_P1": {"ltv_brl": float(d.loc[d["publico"].eq("P1"), "LTV"].mean())},
             "carteira_P1_P2_mix_de_planos": {"ltv_brl": float(d.loc[d["publico"].isin(["P1", "P2"]), "LTV"].mean())},
             "anual_mix": {"ltv_brl": TH["ltv"]["anual_mix_brl"]},
             "mensal_com_churn_de_2025": {"ltv_brl": float(pv.ltv(["mensal"], [None], dict(c, churn_pos_retencao_k=K_2025))[0])},
             "case_v2": {"ltv_brl": R["roi_v2"]["sensibilidade_v2"]["ltv_v2_brl"], "cac_brl": R["roi_v2"]["sensibilidade_v2"]["cac_v2_brl"]}}
for k, v in variantes.items():
    if "ltv_brl" in v:
        v["ltv_cac"] = v["ltv_brl"] / v.get("cac_brl", cac)
ltv = {"manchete_brl": ltv_man, "cac_brl": cac, "ltv_cac": ltv_man / cac,
       "definicao": "LTV de 12 meses do mensal, mix de canais da base, líquido de taxa e de R$ 4,20/mês, sem φ",
       "variantes": variantes,
       "frase": (f"LTV de 12 meses do mensal: {brl(ltv_man)}; contra o CAC de {brl(cac)}, LTV/CAC = {sc(ltv_man / cac, 1)}. "
                 f"No case v2 da Aula 7, {brl(variantes['case_v2']['ltv_brl'])} ÷ {brl(variantes['case_v2']['cac_brl'])} = "
                 f"{sc(variantes['case_v2']['ltv_cac'], 1)}."),
       "nota": "R$ 274 não é uma variante desta conta (a mais próxima é o mensal com o churn de 2025); não usar"}
print(ltv["frase"], {k: round(v["ltv_brl"], 1) for k, v in variantes.items() if "ltv_brl" in v})

# %% [markdown]
# ## 3. Viés de calibração: qual número se cita
# Dois números verdadeiros, de coisas diferentes: o Platt ajustado no TREINO superestimava a saída na dobra 01/08
# (controle) — é o motivo de recalibrar —; e, recalibrando no ciclo anterior (k → k+1), o viés que sobra é menor e é
# o que vale para a operação. A manchete é o segundo.

# %%
tr = {f"{t['de']}->{t['para']}": t for t in R["validacao"]["calibracao"]["transferencias"]}
bt = R["backtest"]["calibracao_producao"]["antes"]["total"]["vies_pp"]
vies = {"manchete_pp": tr["B->C"]["vies_pp_platt_k"],
        "definicao_manchete": "viés do Platt refeito na dobra anterior e aplicado na seguinte (01/06 → 01/08 (controle)), score v2",
        "variantes_pp": {"k_k1_01_05_para_01_06": tr["A->B"]["vies_pp_platt_k"], "k_k1_01_06_para_01_08": tr["B->C"]["vies_pp_platt_k"],
                         "platt_do_treino_01_08_v1_backtest": bt, "platt_do_treino_01_06_para_01_08_v2": tr["B->C"]["vies_pp_platt_treino"],
                         "mensal_k_k1_01_06_para_01_08": tr["B->C"]["vies_pp_platt_k_P1"]},
        "gatilho_pp": R["validacao"]["calibracao"]["gatilho"]["limiar_vies_pp"]}
vies["frase"] = (f"Recalibrado no ciclo anterior, o score superestima a saída em até +{sc(vies['manchete_pp'], 1)} p.p. "
                 f"(+{sc(vies['variantes_pp']['mensal_k_k1_01_06_para_01_08'], 1)} no mensal); sem recalibrar, o Platt do treino "
                 f"chegava a +{sc(bt, 1)} p.p. no backtest. Acima de {sc(vies['gatilho_pp'], 0)} p.p., o gatilho manda recalibrar.")
print(vies["frase"])

# %% [markdown]
# ## 4. Travas da GenAI: o número que se cita
# Contadas no próprio arquivo de mensagens (as chaves de guardrail que cada mensagem carrega).

# %%
msgs = pd.read_parquet(CACHE / "mensagens_30_09_v2.parquet")
chaves = sorted({k for r in msgs["resultado"] for k in (json.loads(r).get("guardrails") or {})})
verif = [k for k in chaves if k.startswith("verif_")]
determ = [k for k in chaves if k not in verif]
so_cs = ["roteiro_estrutura"]
travas = {"total_checagens": len(chaves), "deterministicas": len(determ), "verificador_llm": len(verif),
          "deterministicas_lista": determ, "verificador_lista": verif, "so_no_roteiro_do_cs": so_cs,
          "roteamento": "confiança do verificador < 0,65 → revisão humana (trava de roteamento, não é checagem)",
          "frase": (f"Cada mensagem passa por {len(chaves)} checagens: {len(determ)} determinísticas "
                    f"({len(determ) - len(so_cs)} em todo canal e {len(so_cs)} só no roteiro do CS) e {len(verif)} do verificador; "
                    f"reprovou duas vezes, vai o template seguro"),
          "nota": "o '15' antigo contava 14 regras + JSON, antes do gancho do segmento, do roteiro do CS e do verificador"}
print(travas["frase"])

# %% [markdown]
# ## 5. Quanto custa repor quem sai, por mês
# Saídas observadas por mês em 2026 (média de jan a set) × CAC do enunciado. A conta "ativos × churn médio × CAC" usa
# outra base (os ativos de 30/09) e fica registrada como variante.

# %%
dim = R["roi_v2"]["dimensionamento"]
rep = {"manchete_brl_mes": dim["saidas_mes_2026"] * cac,
       "formula": "saídas por mês (média jan–set/2026, churn.serie_mensal) × CAC (R$ 118, enunciado)",
       "saidas_mes": dim["saidas_mes_2026"], "cac_brl": cac,
       "variante_ativos_x_churn": {"valor_brl_mes": R["base"]["ativos_30_09"] * R["base"]["churn_medio_2026"] * cac,
                                   "formula": "14.753 ativos em 30/09 × churn médio de 2026 × CAC"}}
rep["frase"] = (f"Repor quem sai custa {brl(rep['manchete_brl_mes'])} por mês ({sc(rep['saidas_mes'], 0)} saídas × {brl(cac)} de CAC).")
print(rep["frase"])

# %% [markdown]
# ## 6. Sensibilidade a φ = 0,25: fonte única e arredondamento
# O número é o do tornado (`roi_v2.sensibilidade`), φ do mensal em 0,25 com o resto no base. Regra: R$ em mil com uma
# casa, arredondando o valor exato (não um valor já arredondado).

# %%
tor = {t["premissa"]: t for t in R["roi_v2"]["sensibilidade"]}
phi_m, phi_a = tor["Persistência φ do mensal [H]"], tor["Persistência φ do anual [H]"]
sens_phi = {"mensal_025_brl": phi_m["lucro_baixo_brl"], "anual_pessimista_brl": phi_a["lucro_baixo_brl"],
            "valor_anual_pessimista": phi_a["baixo"], "fonte": "roi_v2.sensibilidade (tornado)",
            "arredondamento": "R$ mil com 1 casa, a partir do valor exato"}
sens_phi["frase"] = (f"Com φ do mensal em 0,25, o lucro do ciclo cai para R$ {sc(phi_m['lucro_baixo_brl'] / 1000, 1)} mil.")
print(sens_phi["frase"])

# %%
viz.record("segmentos", {"quadrante_canonico": quadrante})
viz.record("canonicos", {"fonte": "notebooks/21_canonicos.py", "ltv": ltv, "vies_calibracao": vies, "travas_genai": travas,
                         "custo_reposicao": rep, "sensibilidade_phi": sens_phi,
                         "regra": "Deck, Plano, Excel, app e model card citam estas chaves; variantes só com o nome da variante"})
viz.merge_results()
print("gravado: segmentos.quadrante_canonico e canonicos")
