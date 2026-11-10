"""Segmentação v3 (decisões 78 a 82): regra de atribuição, segmento no prompt da GenAI, guardrail dos nomes de
segmento, chave do cache das mensagens intacta e `esporte_em` sem dado posterior ao corte.

Rodar: PYTHONPATH=src python -m pytest -q tests
"""
import json
import re

import pandas as pd
import pytest

from vitaliza import mensagens as M
from vitaliza import segmentos as S

FATOS = {"treinos nos últimos 3 meses": 24, "dias ativos por mês (média de 3 meses)": 8, "meses de Vitaliza": 14}


def _linha(**kw):
    base = {"persona": "Rotina firme", "modalidade": "corrida", "corrida_longao_km": 10.0,
            "evento_futuro": 0, "evento_passou_90d": 0}
    base.update(kw)
    return base


# ------------------------------------------------------------------------------------------- regra de atribuição
@pytest.mark.sem_dados
def test_catalogo_tem_11_segmentos_com_ficha_completa():
    assert len(S.IDS) == 11 and len(set(S.IDS)) == 11
    assert set(S.FICHA) == set(S.IDS) == set(S.NOME) == set(S.COR)
    for sid, f in S.FICHA.items():
        assert set(f) == {"quem", "driver", "gancho", "tom", "teste"}, sid
        assert all(isinstance(v, str) and v.strip() for v in f.values()), sid


@pytest.mark.sem_dados
@pytest.mark.parametrize("campos, esperado", [
    (dict(evento_futuro=1), "corrida_prova"),
    (dict(evento_passou_90d=1, corrida_longao_km=25.0), "corrida_prova"),  # o objetivo com data vence a distância
    (dict(corrida_longao_km=16.1), "corrida_longa"),
    (dict(corrida_longao_km=16.0), "corrida_10k"),                        # cortes: > 16 longa; > 8 e <= 16 = 10 km
    (dict(corrida_longao_km=8.1), "corrida_10k"),
    (dict(corrida_longao_km=8.0), "corrida_5k"),
    (dict(corrida_longao_km=float("nan")), "corrida_5k"),
    (dict(modalidade="pedal"), "pedal"),
    (dict(modalidade="caminhada"), "caminhada"),
    (dict(modalidade="forca"), "forca"),
    (dict(modalidade="estudio"), "estudio"),
    (dict(modalidade=None), "estudio"),                                   # Rotina firme sem treino na janela
    (dict(persona="Treina em companhia", evento_futuro=1), "companhia"),  # a persona do nível 1 vence o esporte
    (dict(persona="Perdendo o ritmo", corrida_longao_km=30.0), "perdendo"),
    (dict(persona="Em pausa", modalidade="pedal"), "pausa"),
])
def test_atribuir_segue_a_arvore(campos, esperado):
    seg = S.atribuir(pd.DataFrame([_linha(**campos)]))
    assert str(seg.iloc[0]) == esperado


@pytest.mark.sem_dados
def test_atribuir_devolve_categoria_fechada_e_um_segmento_por_pessoa():
    df = pd.DataFrame([_linha(), _linha(persona="Em pausa"), _linha(modalidade="pedal"),
                       _linha(evento_futuro=None, evento_passou_90d=None)])
    seg = S.atribuir(df)
    assert list(seg.cat.categories) == S.IDS and seg.notna().all() and len(seg) == len(df)
    assert list(seg.astype(str)) == ["corrida_10k", "pausa", "pedal", "corrida_10k"]


@pytest.mark.sem_dados
def test_eta2_e_taxa_ic():
    v = pd.Series([0.0, 0.0, 1.0, 1.0])
    assert S.eta2(v, pd.Series(["a", "a", "b", "b"])) == pytest.approx(1.0)
    assert S.eta2(v, pd.Series(["a", "b", "a", "b"])) == pytest.approx(0.0)
    t = S.taxa_ic(pd.Series([1] * 20 + [0] * 80))
    assert t["n"] == 100 and t["taxa"] == pytest.approx(0.2) and t["ic_lo"] < 0.2 < t["ic_hi"]


# ------------------------------------------------------------------------------------------- prompt e guardrails
@pytest.mark.sem_dados
def test_segmento_e_gancho_entram_no_prompt_como_contexto():
    linha = {"fila": "P1", "persona": "Rotina firme", "faixa_risco": "alta", "segmento": "corrida_10k",
             "fator1_var": "tendencia", "direcao1": "aumenta risco"}
    ctx = M.contexto_modelo(linha)
    assert ctx["segmento_v3"] == S.NOME["corrida_10k"]
    assert ctx["gancho_do_segmento"] == S.FICHA["corrida_10k"]["gancho"]
    assert ctx["segmento"] == "P1"  # a fila segue na chave antiga, como nas mensagens pré-geradas
    assert "NUNCA" in ctx["uso"] and "segmento" in ctx["uso"]
    msgs = M.montar_prompt("Rotina firme", next(iter(M.VARIANTES["Rotina firme"])), "desafio", "email", "mensal",
                           FATOS, ctx_modelo=ctx)
    usuario = json.loads(msgs[1]["content"])
    assert usuario["contexto_do_modelo"]["segmento_v3"] == "Corredor de 10 km"
    assert usuario["contexto_do_modelo"]["gancho_do_segmento"] == S.FICHA["corrida_10k"]["gancho"]
    sistema = msgs[0]["content"]
    assert "nome do segmento" in sistema and "NUNCA" in sistema


@pytest.mark.sem_dados
def test_contexto_usa_as_colunas_do_app_e_muda_com_o_cliente():
    """No app a linha traz segmento_nome e segmento_gancho: o prompt muda de cliente para cliente."""
    a = M.contexto_modelo({"fila": "P1", "persona": "Rotina firme", "segmento_nome": "Ciclista",
                           "segmento_gancho": "Desafio de quilometragem do mês e rotas do fim de semana."})
    b = M.contexto_modelo({"fila": "P1", "persona": "Rotina firme", "segmento": "caminhada"})
    assert a["segmento_v3"] == "Ciclista" and b["segmento_v3"] == "Caminhante"
    assert a["gancho_do_segmento"] != b["gancho_do_segmento"]


@pytest.mark.sem_dados
def test_sem_segmento_o_contexto_e_o_das_mensagens_pre_geradas():
    ctx = M.contexto_modelo({"fila": "P1", "persona": "Rotina firme", "faixa_risco": "alta"})
    assert "segmento_v3" not in ctx and "gancho_do_segmento" not in ctx
    assert ctx["uso"] == "contexto para escolher o foco e o tom: NUNCA citar no texto (nem risco, nem faixa, nem fatores)"


@pytest.mark.sem_dados
@pytest.mark.parametrize("frase", [
    "{nome}, você é Corredor de prova: o desafio do mês começou!",
    "{nome}, como corredora de longa distância, o desafio do mês é seu.",
    "{nome}, para um corredor de 10 km o desafio do mês cai bem.",
    "{nome}, corredores de 5km também entram no desafio do mês.",
    "{nome}, você treina em companhia: chame a turma para o desafio do mês.",
    "{nome}, seu perfil de ciclista combina com o desafio do mês.",
    "{nome}, você está no grupo Estúdio: desafio do mês liberado.",
    "{nome}, sua categoria é Rotina firme. Bora para o desafio do mês?",
    "{nome}, sua modalidade principal pede o desafio do mês.",
])
def test_guardrail_bloqueia_nome_de_segmento(frase):
    g, motivos = M.checar_deterministico({"canal": "push", "assunto": "", "texto": frase, "oferta": "desafio",
                                          "cta": "Bora treinar"}, "desafio", "push", FATOS, "mensal")
    assert g["proibido_jargao_dados"] is False, frase
    assert any("jargao dados" in m for m in motivos)


@pytest.mark.sem_dados
@pytest.mark.parametrize("frase", [
    "{nome}, 24 treinos em 3 meses! O desafio do mês começou. Bora?",
    "{nome}, sua rotina firme rendeu 24 treinos. Bora pro desafio do mês?",
    "{nome}, bora de treino de força no desafio do mês?",
    "{nome}, cada corrida conta no desafio do mês. Bora?",
])
def test_guardrail_nao_barra_fala_comum_de_treino(frase):
    g, motivos = M.checar_deterministico({"canal": "push", "assunto": "", "texto": frase, "oferta": "desafio",
                                          "cta": "Bora treinar"}, "desafio", "push", FATOS, "mensal")
    assert g["proibido_jargao_dados"] is True, motivos


@pytest.mark.sem_dados
def test_chave_do_cache_das_mensagens_nao_mudou():
    """As 6.056 mensagens pré-geradas não podem ser regeradas (decisão 82): a chave e a versão do prompt ficam."""
    r = {"user_id": "u_teste", "persona": "Rotina firme", "plano": "mensal", "oferta": "desafio", "canal": "email",
         "modelo": "openai/gpt-6-luna", "rodada": "principal"}
    assert M.VERSAO_PROMPT == "v3"
    assert M.chave_cache(r) == M.chave_cache({**r, "segmento": "corrida_10k", "segmento_nome": "Corredor de 10 km"})
    import hashlib
    base = json.dumps([r["user_id"], r["persona"], r["plano"], r["oferta"], r["canal"], r["modelo"], r["rodada"], "v3"],
                      ensure_ascii=False)
    assert M.chave_cache(r) == hashlib.sha1(base.encode()).hexdigest()[:16]


def test_mensagens_pre_geradas_continuam_passando_no_guardrail_de_jargao():
    """Os padrões novos não reprovam, de trás para frente, nenhuma mensagem já aprovada."""
    p = M.CACHE_DIR / "mensagens_30_09_v2.parquet"
    if not p.exists():
        pytest.skip("cache das mensagens ausente")
    d = pd.read_parquet(p)
    tx = (d["assunto"].fillna("") + " " + d["texto"].fillna("") + " " + d["cta"].fillna("")).map(M._norm)
    novos = [x for x in M.PROIBIDAS["jargao_dados"] if "corredor" in x or "companhia" in x or "modalidade" in x
             or "perfil" in x]
    assert len(novos) >= 5
    for pad in novos:
        assert not tx.map(lambda t, _p=pad: bool(re.search(_p, t))).any(), pad


# ------------------------------------------------------------------------------------------- sem vazamento
@pytest.mark.parametrize("corte", ["2026-07-31", "2026-10-01"])
def test_esporte_nao_olha_o_futuro(monkeypatch, corte):
    """Mesmo padrão de tests/test_leakage.py: apagar o dado posterior ao corte não muda a modalidade nem o longão."""
    from test_leakage import _truncado
    cheio = S.esporte_em(corte).sort_values("user_id").reset_index(drop=True)
    _truncado(monkeypatch, corte)
    trunc = S.esporte_em(corte).sort_values("user_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(cheio, trunc, check_dtype=False)


def test_esporte_usa_so_a_janela_de_3_meses_antes_do_corte():
    from vitaliza import io
    corte = pd.Timestamp("2026-10-01")
    ini, fim = S._janela(corte)
    assert ini == pd.Timestamp("2026-07-01") and fim == corte
    e = S.esporte_em(corte)
    at = io.atividades()
    na_janela = set(at[(at["inicio"] >= ini) & (at["inicio"] < corte)]["user_id"])
    com_mod = e[e["modalidade"].notna()]
    assert len(com_mod) > 0 and set(com_mod["user_id"]) <= na_janela
    assert e["user_id"].is_unique and set(com_mod["modalidade"]) <= set(S.MODALIDADES)


def test_cache_de_segmentos_bate_com_a_regra():
    p = M.CACHE_DIR / "segmentos_0930.parquet"
    if not p.exists():
        pytest.skip("cache de segmentos ausente")
    d = pd.read_parquet(p)
    assert d["user_id"].is_unique and set(d["segmento"].astype(str)) <= set(S.IDS)
    assert (S.atribuir(d).astype(str).values == d["segmento"].astype(str).values).all()
    assert (d["segmento"].astype(str).map(S.NOME).values == d["segmento_nome"].values).all()


# ------------------------------------------------------------------------------------------- fase de tempo de casa
@pytest.mark.sem_dados
@pytest.mark.parametrize("meses, esperado", [(0.5, 0), (6.0, 0), (6.01, 1), (24.0, 1), (24.01, 2), (60, 2)])
def test_fase_de_tempo_de_casa_segue_os_cortes_do_notebook_16(meses, esperado):
    assert M.fase_tempo_de_casa(meses) == M.FASES[esperado]
    # mesma regra do notebook 16: pd.cut(meses, [-1, 6, 24, 1e9])
    assert str(pd.cut(pd.Series([meses]), [-1, 6, 24, 1e9], labels=M.FASES).iloc[0]) == M.FASES[esperado]


@pytest.mark.sem_dados
def test_fase_sem_dado_fica_vazia_e_briefing_cobre_as_tres():
    assert M.fase_tempo_de_casa(None) is None and M.fase_tempo_de_casa(float("nan")) is None
    assert set(M.BRIEFING_FASE) == set(M.FASES)
    assert all(set(v) == {"gancho", "tom", "frequencia"} for v in M.BRIEFING_FASE.values())


@pytest.mark.sem_dados
def test_fase_entra_no_prompt_como_contexto_que_nao_se_cita():
    base = {"fila": "P1", "persona": "Rotina firme", "segmento": "corrida_10k"}
    novo = M.contexto_modelo({**base, "tempo_casa_meses": 0.5})
    vet = M.contexto_modelo({**base, "tempo_casa_meses": 40})
    assert novo["fase_tempo_de_casa"] == M.FASES[0] and vet["fase_tempo_de_casa"] == M.FASES[2]
    assert novo["orientacao_da_fase"] != vet["orientacao_da_fase"]
    assert "fase" in novo["uso"] and "NUNCA" in novo["uso"]
    # a coluna `fase` da carteira do app vale mais que o recálculo
    assert M.contexto_modelo({**base, "fase": M.FASES[1], "tempo_casa_meses": 40})["fase_tempo_de_casa"] == M.FASES[1]
    msgs = M.montar_prompt("Rotina firme", next(iter(M.VARIANTES["Rotina firme"])), "desafio", "email", "mensal",
                           FATOS, ctx_modelo=vet)
    assert json.loads(msgs[1]["content"])["contexto_do_modelo"]["fase_tempo_de_casa"] == M.FASES[2]
    assert "nome da fase" in msgs[0]["content"]
    # sem segmento (mensagens pré-geradas), a fase não entra e o contexto fica igual ao antigo
    antigo = M.contexto_modelo({"fila": "P1", "persona": "Rotina firme", "tempo_casa_meses": 40})
    assert "fase_tempo_de_casa" not in antigo and "segmento_v3" not in antigo
    assert M.VERSAO_PROMPT == "v3"


@pytest.mark.sem_dados
@pytest.mark.parametrize("frase, passa", [
    ("{nome}, você está na fase Chegando: o desafio do mês começou!", False),
    ("{nome}, na sua fase de tempo de casa o desafio do mês cai bem.", False),
    ("{nome}, seu perfil veterano merece o desafio do mês.", False),
    ("{nome}, 14 meses de Vitaliza e 24 treinos! Bora pro desafio do mês?", True),   # citar o tempo de casa segue permitido
    ("{nome}, você está chegando perto da meta. Bora pro desafio do mês?", True),
])
def test_guardrail_bloqueia_fase_como_rotulo_e_deixa_o_tempo_de_casa(frase, passa):
    g, motivos = M.checar_deterministico({"canal": "push", "assunto": "", "texto": frase, "oferta": "desafio",
                                          "cta": "Bora treinar"}, "desafio", "push", FATOS, "mensal")
    assert g["proibido_jargao_dados"] is passa, (frase, motivos)


def test_fase_da_carteira_bate_com_results():
    """A fase calculada para o app e para o Plano dá os mesmos n do notebook 16 (segmentos.tempo_de_casa.hoje_0930)."""
    from vitaliza import io
    res = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
    tc = (res.get("segmentos") or {}).get("tempo_de_casa")
    p = M.CACHE_DIR / "features_30_09.parquet"
    if not tc or not p.exists():
        pytest.skip("results sem tempo_de_casa ou cache ausente")
    assert tc["fases"] == M.FASES
    f = pd.read_parquet(p)["tempo_casa_meses"].map(M.fase_tempo_de_casa).value_counts()
    for fase in M.FASES:
        assert int(f[fase]) == tc["hoje_0930"][fase]["n"], fase
