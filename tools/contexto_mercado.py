"""Contexto de mercado do report S5: margem, LTV e retenção do mensal da loja, só com números do case.

Entradas: premissas do enunciado (premissas.json: preço, taxa da loja, custo de servir, CAC) e o churn mensal
do plano mensal em 2026 medido no notebook 03 (results.json: churn.media_por_plano.mensal_2026).
Sem benchmark externo (decisão 72). Grava a seção `mercado` em outputs/results/mercado.json.

Conta [H]: LTV = margem mensal ÷ churn mensal (vida média geométrica), sem desconto temporal; o horizonte do
LTV é pergunta ao professor (pergunta 3 do report).
Uso: python tools/contexto_mercado.py
"""
from __future__ import annotations

import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from vitaliza import viz  # noqa: E402

P = json.loads((REPO / "premissas.json").read_text(encoding="utf-8"))["premissas"]
CH = json.loads((viz.RES / "churn.json").read_text(encoding="utf-8"))


def centavos(x: float) -> float:
    return float(Decimal(str(round(x, 6))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


preco = P["preco_mensal"]["valor"]
taxa_loja = P["taxa_canal_app_store"]["valor"]
assert taxa_loja == P["taxa_canal_google_play"]["valor"]
custo = P["custo_servir_mes"]["valor"]
cac = P["cac"]["valor"]
churn = CH["media_por_plano"]["mensal_2026"]

margem = centavos(preco * (1 - taxa_loja) - custo)
ltv = margem / churn
retidos_12m = (1 - churn) ** 12

viz.record("mercado", {
    "preco_mensal": preco, "taxa_loja": taxa_loja, "custo_servir_mes": custo, "cac": cac,
    "margem_mensal_loja": margem,
    "churn_mensal_2026": churn,
    "vida_media_meses": 1 / churn,
    "ltv_mensal_loja": ltv,
    "ltv_sobre_cac": ltv / cac,
    "retidos_12m": retidos_12m,
    "formulas": {"margem": "preço × (1 − taxa da loja) − custo de servir",
                 "ltv": "margem ÷ churn mensal (vida média geométrica)",
                 "retidos_12m": "(1 − churn mensal)^12"},
    "H": "sem desconto temporal; churn constante; o horizonte de LTV é pergunta ao professor",
    "fontes": {"preco_taxa_custo_cac": "enunciado, seção 03 (premissas.json)",
               "churn": "results.json: churn.media_por_plano.mensal_2026 (notebook 03)"},
})
viz.merge_results()
print(f"margem R$ {margem:.2f} | churn {churn:.4f} | LTV R$ {ltv:.2f} | LTV/CAC {ltv / cac:.2f} | retidos 12m {retidos_12m:.3f}")
