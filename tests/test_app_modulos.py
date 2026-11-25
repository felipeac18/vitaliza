"""Fumaça dos módulos do app (app/vitaliza): formatadores e telas estáticas com os dados reais de app/data."""
import sys
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
pytest.importorskip("marimo")
if not (APP / "data" / "carteira_app.parquet").exists():
    pytest.skip("rode python tools/export_app_data.py", allow_module_level=True)
sys.path.insert(0, str(APP))
# importa o pacote do app (e não o src/vitaliza) mesmo se ambos estiverem no path
for _m in [m for m in sys.modules if m == "vitaliza" or m.startswith("vitaliza.")]:
    del sys.modules[_m]

from vitaliza import dados, formatos  # noqa: E402
from vitaliza.telas import cabecalho, modelo_risco, roi, segmentos, torneio  # noqa: E402


def test_formatos():
    assert formatos.brl(1234.5, 2) == "R$ 1.234,50"
    assert formatos.pct(0.1234) == "12,3%"
    assert formatos.brl_mil(-31300) == "−R$ 31,3 mil"


def test_dados_e_telas():
    R, CART, MSG, MOD, PREM = dados.carregar()
    SEGS, SEG_ID, SEG_NOMES = dados.segmentos(R)
    assert len(CART) > 0 and len(SEGS) == 11
    for obj in (cabecalho.hero(R, dados.DATA), cabecalho.kpis(R), roi.vista(R), torneio.vista(R),
                segmentos.vista(R, SEGS), modelo_risco.calibracao(R)):
        assert obj is not None
