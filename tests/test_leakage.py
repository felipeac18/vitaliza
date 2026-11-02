"""Leakage: nada calculado num corte pode depender de dado posterior ao corte; fusos sempre em BRT.

Estratégia: recalcula cada função com as fontes truncadas no corte e exige resultado idêntico.
Rodar: PYTHONPATH=src python -m pytest -q tests
"""
import pandas as pd
import pytest

from vitaliza import asof, io

CORTES = ["2026-05-31", "2026-07-31", "2026-10-01"]


def _truncado(monkeypatch, corte):
    D = pd.Timestamp(corte)
    ev, at, us, pg = io.eventos(), io.atividades(), io.uso_mensal(), io.pagamentos()
    monkeypatch.setattr(io, "eventos", lambda *a, **k: ev[ev.data_hora < D].reset_index(drop=True))
    monkeypatch.setattr(io, "atividades", lambda: at[at.inicio < D].reset_index(drop=True))
    monkeypatch.setattr(io, "uso_mensal", lambda: us[us.mes.dt.end_time < D].reset_index(drop=True))
    monkeypatch.setattr(io, "pagamentos", lambda: pg[pg.data_hora < D].reset_index(drop=True))


@pytest.mark.parametrize("corte", CORTES)
def test_status_nao_olha_o_futuro(monkeypatch, corte):
    cheio = asof.status_em(corte)
    cols = ["assinatura_id", "plano", "renovacao_ligada", "publico"]
    cheio = cheio[cols].sort_values("assinatura_id").reset_index(drop=True)
    _truncado(monkeypatch, corte)
    trunc = asof.status_em(corte)[cols].sort_values("assinatura_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(cheio, trunc)


@pytest.mark.parametrize("corte", ["2026-07-31", "2026-10-01"])
def test_features_nao_olham_o_futuro(monkeypatch, corte):
    features = pytest.importorskip("vitaliza.features")
    cheio = features.features_em(corte).sort_index()
    _truncado(monkeypatch, corte)
    trunc = features.features_em(corte).sort_index()
    pd.testing.assert_frame_equal(cheio, trunc, check_dtype=False)


def test_fusos_em_brt():
    e, raw = io.eventos(), io.eventos(bruto=True)
    virada = ((e.data_hora.dt.strftime("%Y-%m-%d") == "2026-09-30")
              & (raw.data_hora.dt.strftime("%Y-%m-%d") == "2026-10-01")).sum()
    assert virada == 44
    assert e.data_hora.max() < pd.Timestamp("2026-10-01")
    at = io.atividades()
    h = at.inicio.dt.hour + at.inicio.dt.minute / 60
    medias = h.groupby(at.origem).mean()
    assert abs(medias["garmin"] - medias["app"]) < 0.5


def test_base_reconcilia():
    assert len(asof.ativos_em("2026-10-01")) == 14753
    pub = asof.status_em("2026-10-01").publico.value_counts()
    assert (pub["P1"], pub["P2"], pub["R"]) == (6107, 6396, 2250)


# ---------------------------------------------------------------- S10: modelo de risco (src/vitaliza/modelo.py)
@pytest.mark.parametrize("corte", ["2026-06-01", "2026-08-01"])
def test_features_novas_nao_olham_o_futuro(monkeypatch, corte):
    from vitaliza import modelo
    cheio = modelo.extras_em(corte).sort_values("user_id").reset_index(drop=True)
    _truncado(monkeypatch, corte)
    trunc = modelo.extras_em(corte).sort_values("user_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(cheio, trunc, check_dtype=False)


@pytest.mark.parametrize("corte", ["2026-03-01", "2026-06-01", "2026-08-01"])
def test_rotulo_so_olha_a_janela(monkeypatch, corte):
    """O rótulo não muda se apagarmos tudo o que acontece depois do fim da janela (eventos e data_fim)."""
    from vitaliza import modelo
    cols = ["user_id", "publico", "saiu", "desligou", "rotulo"]
    cheio = modelo.rotulos_em(corte)[cols].sort_values("user_id").reset_index(drop=True)
    fim = modelo.fim_janela(corte)
    ev, a = io.eventos(), io.assinaturas()
    a2 = a.copy()
    a2.loc[a2["data_fim"] >= fim, "data_fim"] = pd.NaT
    monkeypatch.setattr(io, "eventos", lambda *x, **k: ev[ev.data_hora < fim].reset_index(drop=True))
    monkeypatch.setattr(io, "assinaturas", lambda *x, **k: a2)
    trunc = modelo.rotulos_em(corte)[cols].sort_values("user_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(cheio, trunc)


def test_rotulo_por_publico():
    """P1 = saiu; P2 = desligou ou saiu; R fica fora (rótulo vazio)."""
    from vitaliza import modelo
    r = modelo.rotulos_em("2026-08-01")
    assert r.loc[r.publico.eq("R"), "rotulo"].isna().all()
    p1, p2 = r[r.publico.eq("P1")], r[r.publico.eq("P2")]
    assert (p1.rotulo == p1.saiu).all()
    assert (p2.rotulo == (p2.saiu | p2.desligou)).all()
    assert modelo.fim_janela("2026-08-01") == pd.Timestamp("2026-10-01")


def test_janelas_de_treino_terminam_antes_do_teste():
    """Nenhum rótulo de treino olha depois do corte de teste; na validação, nenhum rótulo olha depois do corte de validação."""
    from vitaliza import modelo
    assert max(modelo.fim_janela(c) for c in modelo.CORTES_TREINO) <= pd.Timestamp(modelo.CORTE_TESTE)
    assert max(modelo.fim_janela(c) for c in modelo.CORTES_VAL_TREINO) <= pd.Timestamp(modelo.CORTE_VAL)


@pytest.mark.sem_dados
def test_braco_da_campanha_nao_e_feature():
    from vitaliza import modelo
    proib = ("grupo", "braco", "campanha", "oferta", "abriu", "clicou")
    assert not any(p in c for c in modelo.VARS_MODELO for p in proib)
    assert all(c.startswith("x_") for c in modelo.VARS_MODELO)


def test_os_254_nunca_sao_controle():
    """Ativos em 31/07 que saíram antes do disparo de 10/08 não foram sorteados (não têm grupo, logo nunca são controle)."""
    from vitaliza import modelo
    s = asof.status_em(modelo.CORTE_TESTE)
    camp = io.campanha()
    fora = s[~s.user_id.isin(camp.user_id)]
    assert len(fora) == 254
    assert (fora.data_fim <= pd.Timestamp("2026-08-10")).all()
    ctrl = set(camp.loc[camp.grupo.eq("controle"), "user_id"])
    assert not (set(fora.user_id) & ctrl)
