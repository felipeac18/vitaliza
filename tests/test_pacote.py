"""Roda em qualquer lugar, com ou sem dados: o pacote importa e as regras puras funcionam."""
import pandas as pd
import pytest

pytestmark = pytest.mark.sem_dados


def test_importa_modulos():
    import vitaliza.asof, vitaliza.campaign, vitaliza.clusters, vitaliza.extracao, vitaliza.features, vitaliza.io, vitaliza.modelo, vitaliza.viz  # noqa: F401


def test_fuso_e_valor():
    from vitaliza import io
    s = io.to_brt(pd.Series(["2026-10-01T02:00:00Z", "2026-09-30 23:00:00"]))
    assert list(s.dt.strftime("%Y-%m-%d %H")) == ["2026-09-30 23", "2026-09-30 23"]
    assert list(io.parse_valor(pd.Series(["34.90", "R$ 34,90", "-39.9"]))) == [34.9, 34.9, -39.9]


def test_holm_monotonico():
    from vitaliza.campaign import holm
    adj = holm([0.01, 0.04, 0.03])
    assert all(a <= 1 for a in adj) and adj[0] == pytest.approx(0.03)
