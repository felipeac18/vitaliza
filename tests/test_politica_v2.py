"""Política v2 ("um score, três cortes"), roi.py v2 e o contrato de números da S10 (tarefa 1.1a).

Roda sem o data room: carteira sintética + premissas.json + outputs/results.json. Os testes que leem a carteira real de
30/09 (cache) são pulados se o cache não existir.
"""
import json
import re

import numpy as np
import pandas as pd
import pytest

from vitaliza import io, politica as pl, politica_v2 as pv, roi

pytestmark = pytest.mark.sem_dados

RES = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
CONTRATO = io.REPO / "docs" / "contrato_numeros_s10.md"
CACHE = io.REPO / "outputs" / "cache"
PERSONAS = list(pl.BRIEFING_PERSONA)
CANAIS = ["app_store", "google_play", "web_cartao", "web_pix"]


def _carteira(n=6000, semente=11):
    rng = np.random.default_rng(semente)
    pub = rng.choice(["P1", "P2", "R"], n, p=[0.42, 0.43, 0.15])
    plano = np.where(pub == "P1", "mensal", np.where(pub == "P2", "anual", rng.choice(["mensal", "anual"], n, p=[.1, .9])))
    return pd.DataFrame({
        "user_id": [f"u_{i:05d}" for i in range(n)], "publico": pub, "plano": plano,
        "p_churn": np.where(pub == "R", np.nan, rng.beta(2, 11, n)), "persona": rng.choice(PERSONAS, n),
        "zero_treino_2m": (rng.random(n) < 0.08).astype(int), "dias_ate_renovacao": rng.integers(0, 365, n).astype(float),
        "canal_cobranca": rng.choice(CANAIS, n)})


@pytest.fixture(scope="module")
def c():
    return pl.cenario(pl.carregar_premissas(), "base")


@pytest.fixture(scope="module")
def cart():
    return _carteira()


@pytest.fixture(scope="module")
def t_star(c):
    return round(float(pv.p_star_cupom(pv.valor_reter(["mensal"], [None], c)[0], c)), 2)


@pytest.fixture(scope="module")
def saida(cart, c, t_star):
    return pv.decidir_v2(cart, c, t_star)


# --------------------------------------------------------------------------------------------- valor e break-evens
def test_ltv_vezes_phi_e_o_valor_de_reter_da_v1(c):
    for plano in ["mensal", "anual"]:
        for canal in CANAIS + [None]:
            v1 = pl.valor_retencao([plano], pl.receita_liquida_mensal([plano], [canal], c), c)[0]
            assert pv.valor_reter([plano], [canal], c)[0] == pytest.approx(v1)
            assert pv.ltv([plano], [canal], c)[0] == pytest.approx(v1 / c["persistencia_phi"])


def test_t_star_pela_formula_e_tres_cortes_ordenados(c):
    V = pv.valor_reter(["mensal"], [None], c)[0]
    du = pv.uplift_rel_extra_cupom(c)
    t = pv.p_star_cupom(V, c)
    assert t == pytest.approx(c["resgate_r"] * c["custo_cupom_mensal"] / (du * V))
    # no t*, o ganho do cupom sobre o desafio é zero; acima, positivo
    assert pv.ganho_cupom_extra(t, V, c) == pytest.approx(0, abs=1e-9)
    assert pv.ganho_cupom_extra(t + 0.05, V, c) > 0 > pv.ganho_cupom_extra(t - 0.05, V, c)
    p_cob = pv.p_star_cobertura(V, pv.uplift_rel(c, "uplift_mensal_desafio"), c)
    assert p_cob < 0.05 < t, "o corte da cobertura (barato) fica muito abaixo do corte do cupom (caro)"


# --------------------------------------------------------------------------------------------- regra por cliente
def test_cobertura_e_quem_tem_ganho_positivo(saida, cart, c):
    d = pl.preparar(cart, c)
    ativo = d["publico"].isin(["P1", "P2"]) & ~d["parado"]
    g = pv.ganho_desafio(d["publico"], d["p_churn"].fillna(0), d["valor_retencao_brl"], c)
    esperado = ativo & (g > 0) & ~saida["holdout"]
    assert (saida["camada"].eq("cobertura") == esperado).all()
    assert saida.loc[saida.acao.eq("contatar"), "canal"].eq("e-mail").all()


def test_ninguem_parado_contatado_e_R_so_no_E4(saida):
    ct = saida["acao"].eq("contatar")
    assert not (ct & saida["parado"]).any()
    assert saida.loc[ct & saida["publico"].eq("R"), "e4"].eq("E4-e-mail").all()
    e4 = saida[saida.e4.ne("")]
    assert e4["publico"].eq("R").all() and not e4["holdout"].any() and not e4["parado"].any()
    assert 0.4 < e4["e4"].eq("E4-e-mail").mean() < 0.6
    assert saida.loc[saida.publico.eq("P2") & saida.parado & ~saida.holdout, "acao"].eq("deixar quieto").all()


def test_cupom_so_no_P1_acima_de_t_e_no_braco_B(saida, t_star):
    cup = saida["oferta"].eq("cupom")
    assert cup.any()
    assert saida.loc[cup, "publico"].eq("P1").all() and (saida.loc[cup, "p_churn"] >= t_star).all()
    assert saida.loc[cup, "e1"].eq("E1-B").all()
    e1 = saida[saida.e1.ne("")]
    assert (e1["p_churn"] >= t_star).all() and e1["publico"].eq("P1").all()
    assert 0.35 < (e1["e1"] == "E1-B").mean() < 0.65


def test_canais_top_n_exclusivos_e_dentro_dos_tetos(saida, c):
    assert saida["canal_extra"].eq("ligacao_cs").sum() <= c["teto_cs_mes"]
    assert saida["canal_extra"].eq("whatsapp").sum() <= c["teto_whatsapp_mes"]
    assert not (saida["e2"].ne("") & saida["e3"].ne("")).any()
    r_e3 = saida.loc[saida.e3.ne(""), "rank_score"]
    r_e2 = saida.loc[saida.e2.ne(""), "rank_score"]
    assert r_e3.max() < r_e2.min(), "o CS fica com o topo e o WhatsApp com os seguintes"
    assert not (saida["canal_extra"].ne("nenhum") & saida["acao"].ne("contatar")).any()


def test_holdout_e_o_mesmo_da_v1(cart, c, saida):
    v1 = pl.decidir(cart, c)
    assert (saida["holdout"].to_numpy() == v1["braco"].eq("holdout").to_numpy()).all()


def test_orcamento_reservado_cabe(saida, c):
    r = pv.resumo_v2(saida, c)
    assert r["custo_reservado_mes_brl"] <= c["orcamento_crm_mes"] + 1e-6
    assert r["custo_reservado_mes_brl"] == pytest.approx(r["custo_reservado_ciclo_brl"] / pv.MESES_POR_CICLO)


def test_orcamento_apertado_encolhe_so_o_braco_cupom(cart, c, t_star, saida):
    fixo = (c["custo_email"] * saida.acao.eq("contatar").sum() + c["custo_cs"] * saida.canal_extra.eq("ligacao_cs").sum()
            + c["custo_whatsapp"] * saida.canal_extra.eq("whatsapp").sum())
    reserva_b = c["custo_cupom_mensal"] * saida.oferta.eq("cupom").sum()
    orc = c["genai_mes"] + (fixo + 0.4 * reserva_b) / pv.MESES_POR_CICLO  # o ciclo usa 2 meses de orçamento
    s = pv.decidir_v2(cart, c, t_star, orcamento=orc)
    assert s["fracao_e1_efetiva"].iloc[0] < 0.5
    assert pv.resumo_v2(s, dict(c, orcamento_crm_mes=orc))["custo_reservado_mes_brl"] <= orc + 1e-6
    assert (s["acao"] == saida["acao"]).all(), "ninguém da cobertura perde o contato por orçamento"


def test_deterministica_e_sem_rotulo(cart, c, t_star, saida):
    # a decisão não pode depender de nenhum desfecho: colunas de rótulo na entrada não mudam nada
    rng = np.random.default_rng(3)
    com_rotulo = cart.assign(rotulo=rng.integers(0, 2, len(cart)), saiu=rng.integers(0, 2, len(cart)))
    s2 = pv.decidir_v2(com_rotulo, c, t_star)
    cols = ["acao", "oferta", "canal", "canal_extra", "e1", "e2", "e3", "e4", "e5", "ganho_esperado_brl"]
    pd.testing.assert_frame_equal(s2[cols], saida[cols])


def test_persona_nao_muda_ganho(cart, c, t_star, saida):
    s2 = pv.decidir_v2(cart.assign(persona=PERSONAS[0]), c, t_star)
    assert np.allclose(s2["ganho_esperado_brl"], saida["ganho_esperado_brl"])


# --------------------------------------------------------------------------------------------- roi.py v2
def test_pnl_v2_bate_com_a_carteira_e_o_caixa_soma_o_lucro(saida, cart, c):
    g = roi.agregar_v2(saida, cart)
    pn = roi.pnl_v2(g, c)
    assert pn["lucro_ciclo_brl"] == pytest.approx(saida["ganho_esperado_brl"].sum() - 2 * c["genai_mes"], abs=0.01)
    # o fluxo de caixa não leva a fadiga (não é caixa): soma = lucro de caixa
    assert roi.fluxo_caixa_v2(g, c)["caixa"].sum() == pytest.approx(pn["lucro_caixa_ciclo_brl"], abs=0.01)
    assert pn["lucro_caixa_ciclo_brl"] - pn["custo_fadiga_brl"] == pytest.approx(pn["lucro_ciclo_brl"])
    rg = roi.regime_v2(pn)
    assert rg["lucro_mes_brl"] == pytest.approx(pn["lucro_ciclo_brl"] / 2)
    assert rg["roi_lucro_sobre_custo_total"] == pytest.approx(pn["roi_lucro_sobre_custo_total"])
    ap = pn["custo_aprendizado_brl"]
    assert pn["lucro_alvo_brl"] == pytest.approx(pn["lucro_ciclo_brl"] + ap["total"], abs=0.01)
    assert pn["custo_caixa_total_brl"] == pytest.approx(sum(pn["custos_caixa_brl"].values()))


def test_cenario_reversao_muda_so_o_uplift(c):
    prem = pl.carregar_premissas()
    pess = roi.cenario_reversao(prem, "pessimista")
    for k in ["persistencia_phi", "resgate_r", "custo_fadiga_contato", "churn_pos_retencao_k"]:
        assert pess[k] == c[k]
    assert abs(pess["uplift_mensal_desafio"]) < abs(c["uplift_mensal_desafio"])
    base = roi.cenario_reversao(prem, "base")
    assert base["uplift_mensal_cupom"] == pytest.approx(c["uplift_mensal_cupom"])


def test_custo_ia_soma(c):
    ia = roi.custo_ia_mes(10000, c, 0.00025, 0.03, 730)
    assert ia["total_brl"] == pytest.approx(ia["tokens_brl"] + ia["infraestrutura_brl"] + ia["inferencia_score_brl"]
                                            + ia["reserva_brl"])
    assert ia["total_brl"] >= c["genai_mes"]


# --------------------------------------------------------------------------------------------- payoff e poder
def test_criterios_de_decisao_numa_matriz_conhecida():
    M = pd.DataFrame({"s1": [10, 4, 0], "s2": [-6, 2, 1], "s3": [3, 3, 1]}, index=["a", "b", "c"])
    cr = pv.criterios_decisao(M)["escolha"]
    assert cr["maximin"] == "b" and cr["maximax"] == "a" and cr["laplace"] == "b"
    # regret: a = max(0, 8, 0) = 8; b = max(6, 0, 0) = 6; c = max(10, 1, 2) = 10 → b
    assert cr["minimax_regret"] == "b"


def test_payoff_no_estado_base_e_o_lucro_do_cupom(c):
    camp = RES["campanha"]
    est = pv.estados_payoff(c, camp)
    assert len(est) == 27 and est[["origem_r", "origem_phi", "origem_du"]].notna().all().all()
    rng = np.random.default_rng(1)
    p = rng.beta(2, 8, 500)
    L = np.full(500, pv.ltv(["mensal"], [None], c)[0])
    M = pv.matriz_payoff(p, L, [0.3], est, c)
    i = est.index[(est.resgate_r == c["resgate_r"]) & (est.phi == c["persistencia_phi"])
                  & np.isclose(est.du_rel, pv.uplift_rel_extra_cupom(c))][0]
    esperado = pv.ganho_cupom_extra(p[p >= 0.3], L[p >= 0.3] * c["persistencia_phi"], c).sum()
    assert M.loc[0.3].iloc[i] == pytest.approx(esperado)


def test_calendario_da_cadencia_de_60_dias():
    assert pv.semana_conclusao(1) == pytest.approx(30.44 / 7 + 68 / 7)
    assert pv.semana_conclusao(4) > pv.semana_conclusao(2) > pv.semana_conclusao(1)


def test_e1_estratificado_por_e2_e3(saida):
    e1 = saida[saida.e1.ne("")]
    cel = e1["e2"] + "|" + e1["e3"]
    tab = e1.groupby([cel, "e1"]).size().unstack(fill_value=0)
    assert (tab.max(axis=1) - tab.min(axis=1)).le(1).all()


def test_mde_tem_80pct_de_poder_e_gate_limita_falsa_adocao():
    p0, n = 0.3, 400
    m = pv.mde(p0, n, n)
    assert pv.poder(p0, -m, n, n) == pytest.approx(0.8, abs=1e-3)
    for k in [1, 3, 10]:
        assert pv.prob_gate(p0, 0.0, 0.01, k * n, k * n)["p_adotar"] <= 0.2 + 1e-9


# --------------------------------------------------------------------------------------------- contrato e results.json
def _chaves_contrato():
    txt = CONTRATO.read_text(encoding="utf-8")
    bloco = re.search(r"```chaves-obrigatorias\n(.*?)```", txt, re.S)
    assert bloco, "bloco chaves-obrigatorias ausente do contrato"
    return [k.strip() for k in bloco.group(1).splitlines() if k.strip()]


def _get(d, caminho):
    for parte in caminho.split("."):
        assert isinstance(d, dict) and parte in d, f"{caminho}: falta '{parte}'"
        d = d[parte]
    return d


@pytest.mark.parametrize("chave", _chaves_contrato())
def test_contrato_chaves(chave):
    v = _get(RES, chave)
    assert v is not None, chave


def test_numeros_batem_entre_secoes():
    th, pv2, r2, ex = RES["threshold"], RES["politica_v2"], RES["roi_v2"], RES["experimentos_v2"]
    res = pv2["carteira"]["resumo"]
    n_at = RES["base"]["ativos_30_09"]
    assert res["cobertura"]["P1"] + res["cobertura"]["P2"] == th["cobertura"]["clientes_ciclo"]
    assert res["contatados"] == th["cobertura"]["clientes_ciclo"] + res["e4"]["E4-e-mail"]
    assert r2["ciclo"]["lucro_ciclo_brl"] == pytest.approx(res["lucro_esperado_ciclo_brl"], abs=1.0)
    assert r2["regime"]["lucro_mes_brl"] == pytest.approx(r2["ciclo"]["lucro_ciclo_brl"] / 2)
    assert th["cupom"]["faixa"]["lo"] <= th["cupom"]["t_operacional"] <= th["cupom"]["faixa"]["hi"]
    assert sum(res["e1"].values()) == th["cupom"]["clientes_ciclo"]
    # bases de %: o % que acompanha um número usa a mesma base do número
    assert th["cobertura"]["pct_ativos"] == pytest.approx(th["cobertura"]["clientes_ciclo"] / n_at)
    assert th["cupom"]["pct_ativos"] == pytest.approx(th["cupom"]["clientes_ciclo"] / n_at)
    for linha in th["tabela_cortes"]:
        assert linha["pct_ativos"] == pytest.approx(linha["clientes_ciclo"] / n_at), linha["corte"]
    assert res["custo_reservado_mes_brl"] <= res["orcamento_mes_brl"]
    assert r2["orcamento"]["reservado_mes_brl"] == pytest.approx(res["custo_reservado_mes_brl"])
    assert RES["payoff"]["recomendacao"]["corte"] == th["cupom"]["t_operacional"]
    assert ex["e1"]["n_t_por_ciclo"] == res["e1"]["E1-B"]
    assert r2["cenarios"]["pessimista"]["lucro_ciclo_brl"] < r2["cenarios"]["base"]["lucro_ciclo_brl"] \
        < r2["cenarios"]["otimista"]["lucro_ciclo_brl"]
    dm = r2["dimensionamento"]  # % do churn devolvido na MESMA janela (60 dias)
    assert dm["pct_churn_devolvido_60d"] == pytest.approx(dm["retidos_persistentes_ciclo"] / dm["saidas_60d_base"])
    mc = th["matriz_confusao_t_star"]  # matriz de confusão em R$ fecha com o lucro realizado
    assert sum(mc[k]["brl_total"] for k in ["vp", "fp", "fn", "vn"]) == pytest.approx(
        pv2["comparacao"]["arena"]["politica_v2_brl"], abs=1.0)
    assert "7.047" not in pv2["tese"]  # a tese não usa o número da v1
    assert f"{pv2['comparacao']['carteira']['v2_menos_so_estrato_brl']:,.0f}".replace(",", ".") in pv2["tese"]
    # a frase do grupo usa os números gravados (nada digitado à mão)
    assert f"{th['cupom']['t_operacional']:.2f}".replace(".", ",") in th["frase_precisao_recall"]


@pytest.mark.parametrize("cen", pl.CENARIOS)
def test_roi_v2_refeito_da_carteira_agregada(cen):
    """O Excel (C2) refaz a conta da tabela agregada: Python sobre a tabela = número gravado."""
    g = pd.DataFrame(RES["roi_v2"]["carteira_agregada"])
    pm = {x["nome"]: x for x in RES["roi_v2"]["premissas"]}
    extra = {"persistencia_phi_anual": pm["persistencia_phi_anual"]["valor"],
             "uplift_email_R": dict(zip(pl.CENARIOS, [pm["uplift_email_R"]["faixa"][0], pm["uplift_email_R"]["valor"],
                                                      pm["uplift_email_R"]["faixa"][1]]))}
    c = roi.cenario_reversao(pl.carregar_premissas(), cen, extra)
    ia = RES["roi_v2"]["ia"]["total_brl"]
    assert roi.pnl_v2(g, c, ia)["lucro_ciclo_brl"] == pytest.approx(RES["roi_v2"]["cenarios"][cen]["lucro_ciclo_brl"], abs=1.0)
    assert roi.payback_v2(g, c, ia) == RES["roi_v2"]["cenarios"][cen]["payback_ciclo_meses"]


def test_carteira_v2_gravada_bate_com_a_regra():
    arq, base = CACHE / "carteira_v2_30_09.parquet", CACHE / "base_v2_30_09.parquet"
    if not (arq.exists() and base.exists()):
        pytest.skip("cache da carteira v2 ausente (rode notebooks/17_politica_v2.py)")
    c = pl.cenario(pl.carregar_premissas(), "base")
    t = RES["threshold"]["cupom"]["t_operacional"]
    s = pv.decidir_v2(pd.read_parquet(base), c, t)
    gravada = pd.read_parquet(arq)
    for col in ["acao", "oferta", "canal_extra", "e1", "e2", "e3", "e4"]:
        assert (s[col].to_numpy() == gravada[col].to_numpy()).all(), col
    assert len(gravada) == RES["base"]["ativos_30_09"]


def test_e5_so_na_cobertura_e_50_50(saida):
    e5 = saida[saida.e5.ne("")]
    assert e5["camada"].eq("cobertura").all() and (saida.loc[saida.camada.eq("cobertura"), "e5"] != "").all()
    assert 0.45 < e5["e5"].eq("E5-IA").mean() < 0.55


def test_gancho_do_segmento_obrigatorio():
    from vitaliza import mensagens as Mg
    ok = {"assunto": "Série nova de aulas", "texto": "Bora pra aula de 20 minutos?", "cta": "Ver aulas"}
    rota = {"assunto": "Nova rota", "texto": "Uma rota de 5 km para hoje", "cta": "Ver rota"}
    assert Mg.checar_gancho_segmento(ok, "estudio")[0] is True
    assert Mg.checar_gancho_segmento(rota, "estudio")[0] is False          # Estúdio treina em casa: nada de rota
    assert Mg.checar_gancho_segmento(rota, "pedal")[0] is True
    assert Mg.checar_gancho_segmento(ok, "segmento_que_nao_existe") == (None, None)
    from vitaliza import segmentos as Sg
    assert set(Mg.GANCHO_LEXICO) == set(Sg.FICHA)
    assert "não perturbe" not in Sg.FICHA["pausa"]["gancho"].lower()


def test_revisao_da_banca_gravada():
    th, pv2, ex, r2 = RES["threshold"], RES["politica_v2"], RES["experimentos_v2"], RES["roi_v2"]
    oa = th["oferta_anual"]  # oferta anual: efeito extra negativo, sem break-even, excluída
    assert oa["du_rel_extra_sobre_desafio"] < 0 and oa["break_even_p"] is None and oa["decisao"] == "excluída"
    assert all(k["meta"] != k["gatilho"] for k in r2["kpis"]), "meta e gatilho não podem ser iguais"
    assert all(k["meta"] != k["valor_esperado"] for k in r2["kpis"] if k["valor_esperado"] is not None), "meta = alvo de escala"
    assert all(k.get("criterio_meta") for k in r2["kpis"]) and "roi_escala" in r2["kpis_regra"]
    assert any("template" in k["kpi"] for k in r2["kpis"])
    si = pv2["silencio"]
    assert si["canonico"] + si["no_holdout"] == si["com_holdout"] == RES["politica_v2"]["carteira"]["resumo"]["deixar_quieto"] + si["no_holdout"]
    assert {"teste_01_08_controle", "esperada_carteira_30_09"} <= set(th["cupom"]["precisoes"])
    for k in ["e1", "e2", "e3", "e4", "e5"]:
        assert "criterio_gate" in ex[k] and "p_adotar_se_esperado_na_conclusao" in ex[k], k
    assert ex["holdout"]["criterio_gate"] != ex["e1"]["criterio_gate"]
    pp = r2["payback_projeto"]
    assert pp["sem_custos_extras"]["payback_meses"] <= pp["com_implantacao_revisao_mlops"]["payback_meses"]
    assert r2["ciclo"]["custo_por_retido_total_brl"] > r2["ciclo"]["custo_por_retido_caixa_brl"]
    assert "lesao" not in json.dumps(pv2["oferta_pausa_lesao"]["publico"])
