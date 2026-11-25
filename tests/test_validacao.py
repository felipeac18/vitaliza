"""Validação v2 (1.1b), clientes e desafiante (1.1c): dobras sem sobreposição, agregado pré-registrado, grupos do
SHAP, coerência das seções gravadas e tickets sem dado posterior ao corte."""
import json
import re

import numpy as np
import pandas as pd
import pytest

from vitaliza import io, modelo as M, politica as pl, validacao as V

RES = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
CONTRATO = io.REPO / "docs" / "contrato_numeros_s10.md"
CACHE = io.REPO / "outputs" / "cache"


def _chaves():
    txt = CONTRATO.read_text(encoding="utf-8")
    bloco = re.search(r"```chaves-obrigatorias-1-1b\n(.*?)```", txt, re.S)
    assert bloco, "bloco chaves-obrigatorias-1-1b ausente do contrato"
    return [k.strip() for k in bloco.group(1).splitlines() if k.strip()]


def _get(d, caminho):
    for parte in caminho.split("."):
        assert isinstance(d, dict) and parte in d, f"{caminho}: falta '{parte}'"
        d = d[parte]
    return d


@pytest.mark.sem_dados
@pytest.mark.parametrize("chave", _chaves())
def test_contrato_chaves_1_1b(chave):
    assert _get(RES, chave) is not None


@pytest.mark.sem_dados
def test_dobras_sem_sobreposicao_e_sem_julho():
    for k, d in V.DOBRAS.items():
        tr = V.cortes_de_treino(d["corte"])
        assert V.CORTE_CONTAMINADO not in tr
        assert all(M.fim_janela(c) <= pd.Timestamp(d["corte"]) for c in tr), k
    assert V.cortes_de_treino(V.DOBRAS["C"]["corte"]) == M.CORTES_TREINO, "a dobra C é o modelo de produção"
    assert V.cortes_de_treino(V.DOBRAS["A"]["corte"]) == ["2026-02-01", "2026-03-01"]


@pytest.mark.sem_dados
def test_agregado_ponderado_por_positivos():
    assert V.agregar({"A": 0.6, "B": 0.7}, {"A": 100, "B": 300}) == pytest.approx(0.675)


@pytest.mark.sem_dados
def test_grupos_do_shap_cobrem_todas_as_variaveis_do_modelo():
    vs = [v for g in V.GRUPOS_SHAP.values() for v in g]
    assert len(vs) == len(set(vs)), "variável em dois grupos"
    assert set(M.VARS_MODELO) == set(vs)
    sv = pd.DataFrame(np.random.default_rng(0).normal(size=(50, len(M.VARS_MODELO))), columns=M.VARS_MODELO).assign(base=0.0)
    assert V.shap_agrupado(sv).sum() == pytest.approx(1.0)


@pytest.mark.sem_dados
def test_fases_do_tempo_de_casa():
    assert list(V.fase([0, 5.9, 6, 23.9, 24, 60])) == ["Chegando", "Chegando", "Firmando", "Firmando", "Veterano", "Veterano"]


@pytest.mark.sem_dados
def test_lucro_por_linha_cupom_so_no_P1_e_no_percentil():
    rng = np.random.default_rng(1)
    n = 4000
    pub = rng.choice(["P1", "P2"], n)
    p = rng.beta(2, 10, n)
    y = (rng.random(n) < p).astype(int)
    c = pl.cenario(pl.carregar_premissas(), "base")
    V_ = np.full(n, 120.0)
    lp = V.lucro_por_linha(pub, y, p, V_, c, 0.05)
    assert (pub[lp["sel_cupom"]] == "P1").all()
    assert lp["sel_cupom"].sum() == pytest.approx(0.05 * (pub == "P1").sum(), abs=2)
    assert lp["sel_escasso"].sum() == pytest.approx(0.10 * n, abs=2)
    assert (lp["cupom"][~lp["sel_cupom"]] == 0).all()


@pytest.mark.sem_dados
def test_validacao_gravada_coerente():
    v, bt = RES["validacao"], RES["backtest"]
    # a v1 (com lesão) reproduz o backtest; a produção v2 tira a lesão (decisão 107)
    assert v["metricas"]["lgbm_v1_com_lesao"]["C"]["auc"] == pytest.approx(bt["teste"]["lgbm"]["ipw"]["total"]["auc"])
    assert "dauc_v2_menos_v1_agregado" in v["custo_lgpd_sem_lesao"]
    pc = v["precisao_cupom"]
    fold = [pc["dobra_01_05"], pc["dobra_01_06"], pc["dobra_01_08_controle"]]
    assert min(fold) <= pc["manchete"] <= max(fold) and pc["manchete_ic"][0] <= pc["manchete"] <= pc["manchete_ic"][1]
    assert pc["dobra_01_08_controle"] == pytest.approx(RES["threshold"]["cupom"]["precisoes"]["teste_01_08_controle"])
    assert all(x > pc["break_even"] for x in fold)
    ag = v["agregado"]
    assert ag["lgbm"]["auc_ic"][0] <= ag["lgbm"]["auc"] <= ag["lgbm"]["auc_ic"][1]
    assert ag["lgbm"]["auc"] > ag["logistica"]["auc"] > ag["calendario"]["auc"] > 0.5
    pos = {k: d["n_pos"] for k, d in v["dobras"].items()}
    assert ag["lgbm"]["auc"] == pytest.approx(V.agregar({k: v["metricas"]["lgbm"][k]["auc"] for k in pos}, pos))
    for t in v["calibracao"]["transferencias"]:
        assert t["vies_pp_in_sample"] == pytest.approx(0, abs=1e-3)  # o Platt in-sample zera o viés: por isso não vale
    for d in v["cupom_dobras"]["por_dobra"]:
        assert d["break_even"] == pytest.approx(RES["threshold"]["cupom"]["precisao_break_even"])
    for k, m in v["confusao"]["cupom"].items():
        assert sum(m[q]["n"] for q in ["vp", "fp", "fn", "vn"]) == pytest.approx(RES["politica_v2"]["comparacao"]["carteira"]["n"])
        assert sum(m[q]["brl_total"] for q in ["vp", "fp", "fn", "vn"]) == pytest.approx(m["soma_brl"])
    for k, m in v["confusao"]["cobertura"].items():
        assert m["fn"]["brl_total"] == 0 and m["vn"]["brl_total"] == 0  # "não fazer nada" fora da cobertura
    assert RES["threshold"]["cupom"]["t_operacional"] and "break-even" in v["frase_precisao_recall"]


@pytest.mark.sem_dados
def test_clientes_tres_papeis_e_decisao_da_carteira():
    cl = RES["clientes"]["lista"]
    assert [x["papel"] for x in cl] == ["cupom", "só desafio", "silêncio"]
    t = RES["threshold"]["cupom"]["t_operacional"]
    cup, des, sil = cl
    assert cup["decisao"]["oferta"] == "cupom" and cup["score"] >= t
    assert des["decisao"]["oferta"] == "desafio" and des["score"] < t
    assert sil["decisao"]["acao"] == "deixar quieto"
    assert cup["top3_shap"][0]["variavel"] != "lesao_posts_90d", "fator nº 1 do cliente-fio não pode ser dado de saúde"
    for x in cl:
        assert len(x["top3_shap"]) == 3 and x["limite"]
    arq = CACHE / "carteira_v2_30_09.parquet"
    if arq.exists():
        cart = pd.read_parquet(arq).set_index("user_id")
        for x in cl:
            assert cart.loc[x["user_id"], "acao"] == x["decisao"]["acao"]
            assert cart.loc[x["user_id"], "oferta"] == x["decisao"]["oferta"]


@pytest.mark.sem_dados
def test_desafiante_segue_a_regra_pre_registrada():
    d = RES["desafiante"]
    regra = d["lucro"]["agregado"]["delta_politica_v2_ic"][0] > 0 and d["metricas"]["delta_auc_agregado"] >= 0
    assert d["adota"] == regra
    assert d["veredito"].startswith("ADOTA" if regra else "MANTÉM")


def test_tickets_sem_dado_posterior_ao_corte(monkeypatch):
    """Apagar (ou mudar) tickets abertos no corte ou depois não muda as features do corte."""
    corte = "2026-06-01"
    original = io.tabela
    antes = V.tickets_em(corte).set_index("user_id").sort_index()

    def sem_futuro(nome, **kw):
        t = original(nome, **kw)
        if nome == "tickets_suporte":
            ab = pd.to_datetime(t["aberto_em"], errors="coerce")
            futuro = ab >= pd.Timestamp(corte)
            t.loc[futuro, "categoria_atendente"] = "cancelamento"   # o futuro vira "cancelamento" ...
            t = pd.concat([t, t[futuro]])                          # ... e é duplicado
        return t

    monkeypatch.setattr(V.io, "tabela", sem_futuro)
    depois = V.tickets_em(corte).set_index("user_id").sort_index()
    pd.testing.assert_frame_equal(antes, depois)


@pytest.mark.sem_dados
def test_drivers_com_veredito_e_natureza():
    d = RES["drivers"]
    assert set(d["por_segmento"]) == {"estudio", "pedal", "corrida_prova"}
    for k, x in d["por_segmento"].items():
        assert x["veredito"] in {"confirma", "refuta", "inconclusivo"} and "correlacional" in x["natureza"], k


@pytest.mark.sem_dados
def test_numeros_canonicos_batem_com_as_fontes():
    q, k = RES["segmentos"]["quadrante_canonico"], RES["canonicos"]
    vocab = {"Proteger", "Priorizar", "Manter", "Monitorar", "Não acordar", "A validar"}
    assert len(q["lista"]) == 11 and all(r["quadrante_canonico"] in vocab for r in q["lista"])
    for r in q["lista"]:
        if r["zona"] is None:
            alto_r, alto_v = r["lift"] >= 1, r["valor_em_risco_por_pessoa_brl"] >= q["criterio"]["valor_por_pessoa_carteira_brl"]
            assert r["quadrante_canonico"] == {(True, True): "Priorizar", (True, False): "Monitorar",
                                               (False, True): "Proteger", (False, False): "Manter"}[(alto_r, alto_v)]
    assert k["ltv"]["manchete_brl"] == pytest.approx(RES["threshold"]["ltv"]["mensal_mix_brl"])
    assert k["ltv"]["ltv_cac"] == pytest.approx(k["ltv"]["manchete_brl"] / k["ltv"]["cac_brl"])
    tr = {f"{t['de']}->{t['para']}": t for t in RES["validacao"]["calibracao"]["transferencias"]}
    assert k["vies_calibracao"]["manchete_pp"] == pytest.approx(tr["B->C"]["vies_pp_platt_k"])
    tv = k["travas_genai"]
    assert tv["total_checagens"] == tv["deterministicas"] + tv["verificador_llm"]
    rp = k["custo_reposicao"]
    assert rp["manchete_brl_mes"] == pytest.approx(RES["roi_v2"]["dimensionamento"]["saidas_mes_2026"] * rp["cac_brl"])
    tor = {t["premissa"]: t for t in RES["roi_v2"]["sensibilidade"]}
    assert k["sensibilidade_phi"]["mensal_025_brl"] == pytest.approx(tor["Persistência φ do mensal [H]"]["lucro_baixo_brl"])
