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
