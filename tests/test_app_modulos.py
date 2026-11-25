"""Fumaça dos módulos do app (app/vitaliza): formatadores e telas estáticas com os dados reais de app/data.

O app tem um pacote próprio chamado `vitaliza`, homônimo de `src/vitaliza`. Para não sombrear o pacote dos outros
testes, o pacote do app só existe dentro de uma fixture (por teste): ela guarda `sys.path` e os módulos `vitaliza*`
já carregados, importa os do app e, no fim, devolve tudo como estava. Nada muda na coleta.
"""
import importlib
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
pytest.importorskip("marimo")
if not (APP / "data" / "carteira_app.parquet").exists():
    pytest.skip("rode python tools/export_app_data.py", allow_module_level=True)

MODULOS = ["dados", "formatos", "telas.cabecalho", "telas.modelo_risco", "telas.roi", "telas.segmentos", "telas.torneio"]


def _do_pacote(nome: str) -> bool:
    return nome == "vitaliza" or nome.startswith("vitaliza.")


@contextmanager
def pacote_do_app():
    """Troca temporariamente `vitaliza` (src) pelo `vitaliza` do app e restaura no fim."""
    path_salvo = list(sys.path)
    mods_salvos = {m: sys.modules.pop(m) for m in [m for m in sys.modules if _do_pacote(m)]}
    sys.path.insert(0, str(APP))
    try:
        yield
    finally:
        for m in [m for m in sys.modules if _do_pacote(m)]:
            del sys.modules[m]
        sys.modules.update(mods_salvos)
        sys.path[:] = path_salvo


@pytest.fixture
def app():
    with pacote_do_app():
        mods = {n.split(".")[-1]: importlib.import_module(f"vitaliza.{n}") for n in MODULOS}
        assert Path(mods["dados"].__file__).resolve().is_relative_to(APP), "importou o pacote errado"
        yield SimpleNamespace(**mods)


def test_formatos(app):
    f = app.formatos
    assert f.brl(1234.5, 2) == "R$ 1.234,50"
    assert f.pct(0.1234) == "12,3%"
    assert f.brl_mil(-31300) == "−R$ 31,3 mil"


def test_dados_e_telas(app):
    R, CART, MSG, MOD, PREM = app.dados.carregar()
    SEGS, SEG_ID, SEG_NOMES = app.dados.segmentos(R)
    assert len(CART) > 0 and len(SEGS) == 11
    for obj in (app.cabecalho.hero(R, app.dados.DATA), app.cabecalho.kpis(R), app.roi.vista(R), app.torneio.vista(R),
                app.segmentos.vista(R, SEGS), app.modelo_risco.calibracao(R)):
        assert obj is not None


def test_pacote_de_src_intacto_depois():
    """Depois do módulo, `vitaliza` volta a ser o de src (os outros testes dependem disso)."""
    import vitaliza
    assert not Path(vitaliza.__file__).resolve().is_relative_to(APP)
