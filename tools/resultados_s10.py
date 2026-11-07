"""Números do Plano de Intervenção (S10) que não estavam em results.json: grava a seção `plano_s10`.

Lê só artefatos já gerados (carteira_30_09, score_30_09, premissas.json) e funções de src/vitaliza; não treina nada.
Uso: python tools/resultados_s10.py   (depois: python reports/s10/build.py --pdf)

Seções gravadas:
- fila: P1, P2 ativo, R e "deixar quieto" (n, contatados, holdout, abaixo do corte, p̂ médio, ganho esperado)
- persona_fila: n e p̂ médio por persona × fila
- canal_economia: receita líquida e valor de retenção por canal (cenário base)
- peso_morto: custo pago a quem ficaria de qualquer jeito, por linha do P&L (cenário base) [H: resgate independe do risco]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from vitaliza import politica as pl, roi, viz  # noqa: E402

CACHE = REPO / "outputs" / "cache"
carteira = pd.read_parquet(CACHE / "carteira_30_09.parquet")
score = pd.read_parquet(CACHE / "score_30_09.parquet")
prem = pl.carregar_premissas()
c = pl.cenario(prem, "base")


def _fila(d: pd.DataFrame) -> dict:
    ct = d[d.acao.eq("contatar")]
    return {"n": int(len(d)), "contatados": int(len(ct)), "holdout": int(d.acao.eq("holdout").sum()),
            "controle_e2": int(d.acao.eq("controle E2").sum()), "controle_e3": int(d.acao.eq("controle E3").sum()),
            "abaixo_corte": int(d.acao.eq("não contatar").sum()),
            "p_medio_contatados": float(ct.p_churn.mean()) if len(ct) else None,
            "p_medio": float(d.p_churn.mean()),
            "ganho_total_brl": float(ct.ganho_se_contatar_brl.sum()) if len(ct) else 0.0,
            "ganho_medio_contato_brl": float(ct.ganho_se_contatar_brl.mean()) if len(ct) else None}


filas = {"P1": carteira[carteira.fila.eq("P1")],
         "P2_ativo": carteira[carteira.fila.eq("P2")],
         "R": carteira[carteira.fila.eq("R")],
         "quieto": carteira[carteira.fila.eq("deixar quieto")]}
fila = {k: _fila(v) for k, v in filas.items()}
p1 = filas["P1"]
fila["P1"]["cupom_E1B"] = int(p1.braco.eq("teste cupom").sum())
fila["P1"]["desafio"] = int((p1.acao.eq("contatar") & p1.oferta.eq("desafio")).sum())

persona_fila = {}
for nome, g in carteira.groupby("persona"):
    persona_fila[nome] = {k: {"n": int(len(g[g.fila.eq(f)])),
                              "p_medio": float(g[g.fila.eq(f)].p_churn.mean()) if g.fila.eq(f).any() else None}
                          for k, f in [("P1", "P1"), ("P2_ativo", "P2"), ("R", "R"), ("quieto", "deixar quieto")]}
    persona_fila[nome]["n"] = int(len(g))
    persona_fila[nome]["pct_da_base"] = float(len(g) / len(carteira))

# ---- economia por canal (base): receita líquida, margem e valor de retenção (12 meses)
canal_economia = {}
for canal in pl.CANAIS:
    rec_m = float(pl.receita_liquida_mensal(["mensal"], [canal], c)[0])
    rec_a = float(pl.receita_liquida_mensal(["anual"], [canal], c)[0]) * 12
    v_m = float(pl.valor_retencao(["mensal"], [rec_m], c)[0])
    v_a = float(pl.valor_retencao(["anual"], [rec_a / 12], c)[0])
    canal_economia[canal] = {
        "taxa": float(c[f"taxa_canal_{canal}"]), "receita_liquida_mensal_brl": rec_m, "margem_mensal_brl": rec_m - c["custo_servir_mes"],
        "receita_liquida_anual_brl": rec_a, "margem_anual_ciclo_brl": rec_a - 12 * c["custo_servir_mes"],
        "valor_retencao_mensal_brl": v_m, "valor_retencao_anual_brl": v_a,
        "n_P1": int(((score.publico == "P1") & (score.canal_cobranca == canal)).sum()),
        "n_P2": int(((score.publico == "P2") & (score.canal_cobranca == canal)).sum()),
        "pct_base": float((score.canal_cobranca == canal).mean())}
canal_economia["meses_equivalentes_mensal"] = float(roi.meses_mensal(c))

# ---- custo de quem ficaria de qualquer jeito (cenário base): custo × (1 − p̂ médio do grupo) [H: o resgate não depende do risco]
g = roi.ganho_grupos(roi.agregar_carteira(carteira, score), c)
g = g[g.bloco.isin(roi.CONTATADOS)].copy()
g["custo_cupom_real"] = np.where(g.bloco.eq("P1c"), g.custo_cupom, 0.0)
g["custo_total"] = g.custo_contato + g.custo_fadiga + g.custo_cupom_real
g["p_grupo"] = g.soma_p / g.n
g["peso_morto"] = np.where(g.bloco.isin(["Rm", "Ra"]), g.custo_total, g.custo_total * (1 - g.p_grupo))
nomes = {"P1d": "P1 · desafio", "P1c": "E1 · cupom no P1", "P2": "P2 ativo · desafio", "Rm": "E2 · WhatsApp em R", "Ra": "E2 · WhatsApp em R"}
g["linha"] = g.bloco.map(nomes)
pm = g.groupby("linha", sort=False).agg(n=("n", "sum"), custo_total=("custo_total", "sum"), soma_p=("soma_p", "sum"),
                                         peso_morto=("peso_morto", "sum"), custo_cupom=("custo_cupom_real", "sum")).reset_index()
peso_morto = {"linhas": [{"linha": r.linha, "n": int(r.n), "custo_total_brl": float(r.custo_total),
                          "custo_cupom_brl": float(r.custo_cupom), "p_medio": float(r.soma_p / r.n),
                          "peso_morto_brl": float(r.peso_morto),
                          "fracao": float(r.peso_morto / r.custo_total) if r.custo_total else None} for r in pm.itertuples()],
              "total_custo_brl": float(pm.custo_total.sum()), "total_peso_morto_brl": float(pm.peso_morto.sum()),
              "cupom_peso_morto_brl": float(g.loc[g.bloco.eq("P1c"), "peso_morto"].sum()),
              "nota": "custo (contato + fadiga [H] + cupom) × (1 − p̂ médio do grupo); no WhatsApp do E2 e na ligação do E3 (uplift zero no base) todo o custo é peso morto. Hipótese [H]: o resgate não depende do risco"}

# E3 (ligação do CS) não está nos blocos agregados: vem de roi.por_linha (uplift zero no base, todo o custo é peso morto)
_res = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
_e3 = next((l for l in _res.get("roi", {}).get("por_linha", {}).get("base", []) if l["linha"].startswith("E3")), None)
if _e3:
    _c = _e3["custo_contato"] + _e3["custo_fadiga"]
    peso_morto["linhas"].append({"linha": _e3["linha"], "n": int(_e3["n"]), "custo_total_brl": float(_c), "custo_cupom_brl": 0.0,
                                 "p_medio": 0.0, "peso_morto_brl": float(_c), "fracao": 1.0})
    peso_morto["total_custo_brl"] += float(_c)
    peso_morto["total_peso_morto_brl"] += float(_c)

# ---- faixas de risco dentro do estrato (tercis de p̂ em P1 e P2 ativo): onde o modelo decide a ordem da fila
faixas = {}
for chave, f in [("P1", "P1"), ("P2_ativo", "P2")]:
    d = carteira[carteira.fila.eq(f)].copy()
    d["faixa"] = pd.qcut(d.p_churn.rank(method="first"), 3, labels=["baixo", "médio", "alto"])
    faixas[chave] = {}
    for fx, g in d.groupby("faixa", observed=True):
        ct = g[g.acao.eq("contatar")]
        faixas[chave][str(fx)] = {"n": int(len(g)), "p_medio": float(g.p_churn.mean()),
                                  "contatados": int(len(ct)), "abaixo_corte": int(g.acao.eq("não contatar").sum()),
                                  "ganho_medio_contato_brl": float(g.ganho_se_contatar_brl.mean()),
                                  "ganho_total_brl": float(ct.ganho_se_contatar_brl.sum()),
                                  "canal": "e-mail dia 0 + push dia 3"}

# ---- KPIs de retenção da onda (base): saídas evitadas, uplift, LTV de 12 meses e payback (revisão do Grupo 13)
# saídas evitadas = Σ p̂ × uplift relativo do estrato (p em nível [H]); retidos em 12 meses = × φ; R tem uplift zero no base
gg = roi.ganho_grupos(roi.agregar_carteira(carteira, score), c)
_ct = gg[gg.bloco.isin(roi.CONTATADOS)]
kpis = {"publicos": {}}
for chave, blocos, up in [("P1_desafio", ["P1d"], "uplift_mensal_desafio"), ("P1_cupom_E1B", ["P1c"], "uplift_mensal_cupom"),
                          ("P2_ativo", ["P2"], "uplift_anual_ativo_desafio")]:
    d = _ct[_ct.bloco.isin(blocos)]
    u = pl.uplift_relativo(c, up)
    n_, sp = float(d.n.sum()), float(d.soma_p.sum())
    kpis["publicos"][chave] = {"n": int(n_), "saidas_sem_contato": sp, "saidas_evitadas": u * sp,
                               "taxa_sem_contato": sp / n_, "taxa_com_contato": sp / n_ * (1 - u),
                               "uplift_pp": -u * sp / n_ * 100, "uplift_relativo": u,
                               "retidos_12m": u * sp * c["persistencia_phi"],
                               "ltv_12m_brl": float((d.valor_retencao * d.n).sum() / n_)}
_pub = kpis["publicos"].values()
kpis["total"] = {"contatados_com_efeito": int(sum(x["n"] for x in _pub)),
                 "saidas_sem_contato": sum(x["saidas_sem_contato"] for x in _pub),
                 "saidas_evitadas": sum(x["saidas_evitadas"] for x in _pub),
                 "retidos_12m": sum(x["retidos_12m"] for x in _pub)}
kpis["total"]["uplift_pp"] = -kpis["total"]["saidas_evitadas"] / kpis["total"]["contatados_com_efeito"] * 100
kpis["nota"] = ("cenário base, carteira de 30/09; saídas evitadas na janela de 2 meses = p̂ × uplift relativo do estrato [H]; "
                "retidos em 12 meses = × φ; R (WhatsApp e CS) com efeito zero no base; LTV de 12 meses = valor de reter")

# ---- decisão 74: mensagens pré-geradas que citam nº de treinos anterior à dedup (vão para revisão humana no app)
_af = CACHE / "mensagens_afetadas_dedup.csv"
if _af.exists():
    a = pd.read_csv(_af)
    m = a["cita_numero_que_muda"].astype(str).str.lower().eq("true")
    mensagens_dedup = {"n_mensagens": int(len(a)), "afetadas": int(m.sum()), "clientes_afetados": int(a.loc[m, "user_id"].nunique()),
                       "fatos_mudam": int(a["fatos_mudam"].astype(str).str.lower().eq("true").sum()),
                       "acao": "revisão humana no app, com o motivo (decisão 74)",
                       "fonte": "outputs/cache/mensagens_afetadas_dedup.csv"}
else:
    mensagens_dedup = None

viz.record("plano_s10", {"faixas_risco": faixas, "fila": fila, "persona_fila": persona_fila, "canal_economia": canal_economia, "peso_morto": peso_morto,
                         "kpis_retencao": kpis, "mensagens_dedup": mensagens_dedup,
                         "fonte": "tools/resultados_s10.py: carteira_30_09.parquet, score_30_09.parquet, premissas.json (base)"})
viz.merge_results()
print("plano_s10 gravado:", {k: fila[k]["n"] for k in fila}, "| peso morto", round(peso_morto["total_peso_morto_brl"]))
