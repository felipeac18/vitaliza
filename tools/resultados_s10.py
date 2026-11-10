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

# ---- KPIs de retenção da onda (base): saídas evitadas, uplift, LTV de 12 meses e payback (revisão do Grupo 12)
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

# ---- segmentação v3 (decisão 78): as três camadas por segmento. O estrato (fila) decide a oferta, o score ordena
# dentro do segmento, o segmento diz onde o risco mora. Lê outputs/cache/segmentos_0930.parquet (notebook 16).
segmentos_plano = None
_sg = CACHE / "segmentos_0930.parquet"
if _sg.exists():
    from scipy.stats import norm  # noqa: E402
    from vitaliza import segmentos as sgm  # noqa: E402

    def _poder(p0, delta, n_t, n_c, alfa=0.05):
        """Mesmo teste do notebook 14: z bicaudal para diferença de proporções."""
        p1 = p0 + delta
        pb = (n_t * p1 + n_c * p0) / (n_t + n_c)
        se0 = np.sqrt(pb * (1 - pb) * (1 / n_t + 1 / n_c))
        se1 = np.sqrt(p1 * (1 - p1) / n_t + p0 * (1 - p0) / n_c)
        z = norm.ppf(1 - alfa / 2)
        return float(norm.cdf((abs(delta) - z * se0) / se1) + norm.cdf((-abs(delta) - z * se0) / se1))

    def _mde(p0, n_t, n_c, alvo=0.80):
        lo, hi = 1e-6, p0 - 1e-6
        for _ in range(80):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if _poder(p0, -m, n_t, n_c) < alvo else (lo, m)
        return float(hi)

    from vitaliza import mensagens as _msg  # noqa: E402

    def _fases(d):
        """Segundo eixo (notebook 16, seção 8): fase de tempo de casa na carteira de 30/09. A π não muda (o tempo de
        casa já está no score); a fase muda a leitura, a prioridade dentro do segmento e o tom [H]."""
        ct_all = d[d.acao.eq("contatar")]
        gp_all = ct_all[ct_all.fila.isin(["P1", "P2"])]
        fq = d[d.fila.isin(["P1", "P2"])].sort_values("p_churn", ascending=False)
        out = {"ordem": _msg.FASES, "por_fase": {}, "segmento_x_fase": {}}
        for f in _msg.FASES:
            g = d[d.fase.eq(f)]
            ct = g[g.acao.eq("contatar")]
            p1 = g[g.fila.eq("P1")]
            na, nb = int(p1.experimento.eq("E1-A").sum()), int(p1.experimento.eq("E1-B").sum())
            lift = float(p1.p_churn.mean() / d.loc[d.fila.eq("P1"), "p_churn"].mean())
            gh = g[g.fila.isin(["P1", "P2"])]
            nt, nc = int(gh.acao.eq("contatar").sum()), int(gh.acao.eq("holdout").sum())
            out["por_fase"][f] = {
                "nome": f.split(" (")[0], "faixa_meses": f.split("(")[1].rstrip(")"),
                "n": int(len(g)), "pct_base": float(len(g) / len(d)), "contatados": int(len(ct)),
                "pct_dos_contatos": float(len(ct) / len(ct_all)), "nao_perturbe": int(g.acao.eq("deixar quieto").sum()),
                "holdout": int(g.acao.eq("holdout").sum()),
                "p_P1": float(p1.p_churn.mean()), "p_P2": float(g.loc[g.fila.eq("P2"), "p_churn"].mean()),
                "ganho_total_brl": float(ct.ganho_esperado_brl.sum()),
                "ganho_p1_p2_brl": float(ct.loc[ct.fila.isin(["P1", "P2"]), "ganho_esperado_brl"].sum()),
                "pct_do_ganho_p1_p2": float(ct.loc[ct.fila.isin(["P1", "P2"]), "ganho_esperado_brl"].sum()
                                            / gp_all.ganho_esperado_brl.sum()),
                "ganho_medio_contato_p1_p2_brl": float(ct.loc[ct.fila.isin(["P1", "P2"]), "ganho_esperado_brl"].mean()),
                "pct_top_300": float(fq.head(300).fase.eq(f).mean()), "pct_top_1500": float(fq.head(1500).fase.eq(f).mean()),
                "pct_fila_p1_p2": float(fq.fase.eq(f).mean()),
                "tempo_casa_mediana_meses": float(g.tempo_casa_meses.median()),
                "e1_a": na, "e1_b": nb, "e1_taxa_base": float(min(_p0_e1 * lift, 0.9)),
                "e1_mde_pp": 100 * _mde(min(_p0_e1 * lift, 0.9), nb, na) if na >= 30 and nb >= 30 and _p0_e1 else None,
                "holdout_p1_p2": {"tratados": nt, "holdout": nc,
                                  "mde_pp": 100 * _mde(float(gh.p_churn.mean()), nt, nc) if nt >= 30 and nc >= 30 else None},
                **_msg.BRIEFING_FASE[f]}
        for sid in sgm.IDS:
            g = d[d.segmento.eq(sid)]
            out["segmento_x_fase"][sid] = {f: {"n": int(g.fase.eq(f).sum()),
                                               "contatados": int((g.fase.eq(f) & g.acao.eq("contatar")).sum()),
                                               "p_P1": (float(g.loc[g.fase.eq(f) & g.fila.eq("P1"), "p_churn"].mean())
                                                        if (g.fase.eq(f) & g.fila.eq("P1")).sum() >= 30 else None)}
                                           for f in _msg.FASES}
        out["nota"] = ("fase = tempo da assinatura vigente em 30/09 (até 6, de 6 a 24, acima de 24 meses); gancho, tom e "
                       "frequência por fase são hipóteses [H] para o E1 lido por fase; MDE com taxa-base do E1 × lift da fase [H]")
        return out

    sg = pd.read_parquet(_sg)[["user_id", "segmento", "segmento_nome", "modalidade"]]
    d = carteira.merge(sg, on="user_id", how="left")
    _tc = pd.read_parquet(CACHE / "features_30_09.parquet")[["user_id", "tempo_casa_meses"]]
    d = d.merge(_tc, on="user_id", how="left")
    d["fase"] = d["tempo_casa_meses"].map(_msg.fase_tempo_de_casa)
    d["segmento"] = d["segmento"].astype(str)
    assert d["segmento_nome"].notna().all(), "carteira e segmentos_0930 não casam"
    _e1 = _res.get("experimentos", {}).get("e1", {})
    _p0_e1 = float(_e1.get("taxa_base") or 0)
    _p_pub = {f: float(d.loc[d.fila.eq(f), "p_churn"].mean()) for f in ["P1", "P2"]}
    ct_all = d[d.acao.eq("contatar")]
    por_id = {}
    for sid in sgm.IDS:
        g = d[d.segmento.eq(sid)]
        ct = g[g.acao.eq("contatar")]
        linha = {"segmento": sgm.NOME[sid], "n": int(len(g)), "contatados": int(len(ct)),
                 "desafio": int(ct.oferta.eq("desafio").sum()), "cupom_e1b": int(g.experimento.eq("E1-B").sum()),
                 "whatsapp_e2": int(ct.canal.eq("whatsapp").sum()), "ligacao_e3": int(ct.canal.eq("ligacao_cs").sum()),
                 "holdout": int(g.acao.eq("holdout").sum()), "nao_perturbe": int(g.acao.eq("deixar quieto").sum()),
                 "controle_e2_e3": int(g.acao.isin(["controle E2", "controle E3"]).sum()),
                 "ganho_total_brl": float(ct.ganho_esperado_brl.sum()),
                 "pct_dos_contatos": float(len(ct) / len(ct_all)),
                 "pct_do_ganho_p1_p2": float(ct.loc[ct.fila.isin(["P1", "P2"]), "ganho_esperado_brl"].sum()
                                             / ct_all.loc[ct_all.fila.isin(["P1", "P2"]), "ganho_esperado_brl"].sum())}
        for chave, f in [("P1", "P1"), ("P2_ativo", "P2"), ("R", "R"), ("quieto", "deixar quieto")]:
            gf = g[g.fila.eq(f)]
            cf = gf[gf.acao.eq("contatar")]
            x = {"n": int(len(gf)), "contatados": int(len(cf)), "holdout": int(gf.acao.eq("holdout").sum())}
            if f in ("P1", "P2") and len(gf):
                p = gf.p_churn
                ter = pd.qcut(p.rank(method="first"), 3, labels=["baixo", "medio", "alto"]) if len(gf) >= 30 else None
                x.update({"p_medio": float(p.mean()), "p10": float(p.quantile(.10)), "p90": float(p.quantile(.90)),
                          "lift": float(p.mean() / _p_pub[f]),
                          "ganho_total_brl": float(cf.ganho_esperado_brl.sum()),
                          "ganho_medio_contato_brl": float(cf.ganho_esperado_brl.mean()) if len(cf) else None})
                if ter is not None:  # o score ordena dentro do segmento: ganho por contato no terço de cima e no de baixo
                    gm = gf.groupby(ter, observed=True).ganho_se_contatar_brl.mean()
                    x["ganho_contato_terco_alto_brl"] = float(gm["alto"])
                    x["ganho_contato_terco_baixo_brl"] = float(gm["baixo"])
                    x["razao_terco_alto_baixo"] = float(gm["alto"] / gm["baixo"]) if gm["baixo"] > 0 else None
            if f == "P1":  # E1 lido por segmento: n por braço e menor efeito detectável (taxa-base × lift do segmento [H])
                na, nb = int(gf.experimento.eq("E1-A").sum()), int(gf.experimento.eq("E1-B").sum())
                x["e1_a"], x["e1_b"] = na, nb
                if na >= 30 and nb >= 30 and _p0_e1:
                    p0s = min(_p0_e1 * x["lift"], 0.9)
                    x["e1_taxa_base"] = float(p0s)
                    x["e1_mde_pp"] = 100 * _mde(p0s, nb, na)
                    x["e1_leitura"] = "principal" if nb >= 100 else "sinal"
                else:
                    x["e1_mde_pp"], x["e1_leitura"] = None, "sem leitura"
            linha[chave] = x
        # holdout por segmento (P1 + P2 ativo): tratados × holdout e menor efeito detectável por onda
        gh = g[g.fila.isin(["P1", "P2"])]
        nt, nc = int(gh.acao.eq("contatar").sum()), int(gh.acao.eq("holdout").sum())
        linha["holdout_p1_p2"] = {"tratados": nt, "holdout": nc,
                                  "mde_pp": 100 * _mde(float(gh.p_churn.mean()), nt, nc) if nt >= 30 and nc >= 30 else None}
        por_id[sid] = linha

    # onde o risco mora: composição da ponta da fila única P1 + P2 (ordem por p̂) contra a base contatável
    fq = d[d.fila.isin(["P1", "P2"])].sort_values("p_churn", ascending=False)
    _faixa = {x["segmento_id"]: x["faixa"] for x in _res["segmentos"]["lista"]}
    fq = fq.assign(faixa_seg=fq.segmento.map(_faixa))
    topo = {}
    for kq in (300, 1500, 3000):
        t = fq.head(kq)
        topo[str(kq)] = {"por_faixa": {fx: float(t.faixa_seg.eq(fx).mean()) for fx in ["alto", "médio", "baixo"]},
                         "por_segmento": {sid: float(t.segmento.eq(sid).mean()) for sid in sgm.IDS}}
    topo["base_p1_p2"] = {"por_faixa": {fx: float(fq.faixa_seg.eq(fx).mean()) for fx in ["alto", "médio", "baixo"]},
                          "por_segmento": {sid: float(fq.segmento.eq(sid).mean()) for sid in sgm.IDS}, "n": int(len(fq))}
    # por faixa de risco do segmento: quantos, p̂ médio e ganho (camadas 2 e 3 juntas)
    por_faixa = {}
    for fx in ["alto", "médio", "baixo"]:
        g = d[d.segmento.map(_faixa).eq(fx)]
        ct = g[g.acao.eq("contatar")]
        gp = g[g.fila.isin(["P1", "P2"])]
        por_faixa[fx] = {"n": int(len(g)), "contatados": int(len(ct)), "nao_perturbe": int(g.acao.eq("deixar quieto").sum()),
                         "p_medio_p1_p2": float(gp.p_churn.mean()), "ganho_total_brl": float(ct.ganho_esperado_brl.sum()),
                         "ganho_medio_contato_p1_p2_brl": float(ct.loc[ct.fila.isin(["P1", "P2"]), "ganho_esperado_brl"].mean())}
    _rz = [v[k]["razao_terco_alto_baixo"] for v in por_id.values() for k in ("P1", "P2_ativo")
           if v[k].get("razao_terco_alto_baixo")]
    segmentos_plano = {
        "por_id": por_id, "topo_fila": topo, "por_faixa": por_faixa,
        "razao_terco_min": float(min(_rz)), "razao_terco_max": float(max(_rz)), "razao_terco_mediana": float(np.median(_rz)),
        "total_contatados": int(len(ct_all)), "total_nao_perturbe": int(d.acao.eq("deixar quieto").sum()),
        "e1_taxa_base": _p0_e1,
        "exemplo_prompt": (lambda u: None if u is None or not d.user_id.eq(u).any() else (lambda r: {
            "user_id": u, "segmento": r.segmento_nome, "gancho": sgm.FICHA[r.segmento]["gancho"],
            "driver": sgm.FICHA[r.segmento]["driver"]})(d[d.user_id.eq(u)].iloc[0]))(
            _res.get("genai", {}).get("exemplos_reais", {}).get("P1_desafio", {}).get("user_id")),
        "fases": _fases(d),
        "nota": ("carteira de 30/09 × segmentos v3 (decisão 78); a oferta vem do estrato (fila), não do segmento; "
                 "MDE do E1 por segmento com taxa-base do E1 × lift do segmento [H], α 5% e poder 80%; "
                 "razão dos terços = ganho por contato do terço de maior p̂ ÷ terço de menor p̂ dentro do segmento e do público"),
        "fonte": "tools/resultados_s10.py: carteira_30_09.parquet × segmentos_0930.parquet"}

viz.record("plano_s10", {"segmentos": segmentos_plano, "faixas_risco": faixas, "fila": fila, "persona_fila": persona_fila, "canal_economia": canal_economia, "peso_morto": peso_morto,
                         "kpis_retencao": kpis, "mensagens_dedup": mensagens_dedup,
                         "fonte": "tools/resultados_s10.py: carteira_30_09.parquet, score_30_09.parquet, premissas.json (base)"})
viz.merge_results()
print("plano_s10 gravado:", {k: fila[k]["n"] for k in fila}, "| peso morto", round(peso_morto["total_peso_morto_brl"]))
