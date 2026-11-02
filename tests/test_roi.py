"""ROI do Python = ROI do Excel = results.json: politica (plano elevado, CI de 4 testes).

Roda sem o data room: usa a carteira já agregada em results.json (roi.carteira_agregada), premissas.json e o xlsx
gerado por tools/gerar_excel.py. A parte que lê os valores calculados do Excel exige o arquivo recalculado (o gerador
recalcula no Excel ou no LibreOffice); sem cache, ela é pulada e a conta em Python segue valendo.
"""
import json

import pandas as pd
import pytest
from openpyxl import load_workbook

from vitaliza import io, politica as pl, roi

pytestmark = pytest.mark.sem_dados

RES = json.loads((io.REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
CART = RES["politica"]["carteira_30_09"]
XLSX = io.REPO / "reports" / "s10" / "Vitaliza_ROI_S10.xlsx"
TOL = 1.0  # R$


@pytest.fixture(scope="module")
def g():
    return pd.DataFrame(RES["roi"]["carteira_agregada"])


@pytest.fixture(scope="module")
def prem():
    return pl.carregar_premissas()


@pytest.mark.parametrize("cen", pl.CENARIOS)
def test_python_bate_com_politica(g, prem, cen):
    pn = roi.pnl(g, pl.cenario(prem, cen))
    assert pn["lucro_realizado_brl"] == pytest.approx(CART["lucro_realizado_cenarios_brl"][cen], abs=TOL)
    assert pn["lucro_politica_brl"] == pytest.approx(CART["lucro_politica_cenarios_brl"][cen], abs=TOL)
    for k, v in CART["custo_aprendizado_brl"][cen].items():
        assert pn["custo_aprendizado_brl"][k] == pytest.approx(v, abs=TOL), k


@pytest.mark.parametrize("cen", pl.CENARIOS)
def test_fluxo_de_caixa_soma_o_valor_da_onda(g, prem, cen):
    c = pl.cenario(prem, cen)
    assert roi.pl_mensal(g, c)["caixa"].sum() == pytest.approx(roi.lucro(g, c), abs=0.01)


def test_bootstrap_gravado_para_o_app():
    p = RES["roi"]["p_lucro_positivo"]
    assert {"pessimista", "base", "otimista"} <= set(p) and all(0 <= p[k] <= 1 for k in pl.CENARIOS)
    assert {"pessimista", "base", "otimista"} <= set(RES["roi"]["p_lucro_positivo_politica"])


def _linha(ws, texto):
    for r in range(1, ws.max_row + 1):
        if ws[f"B{r}"].value == texto:
            return r
    raise AssertionError(f"linha '{texto}' não encontrada em {ws.title}")


def test_excel_tem_formulas_vivas():
    wb = load_workbook(XLSX)
    for aba in ["Economia unitária", "Break-even", "P&L e payback", "Sensibilidade", "Checks"]:
        ws = wb[aba]
        n = sum(isinstance(c.value, str) and c.value.startswith("=") for row in ws.iter_rows() for c in row)
        assert n > 20, f"{aba} sem fórmulas"
    ws = wb["P&L e payback"]
    r = _linha(ws, "VALOR DE UMA ONDA (política − aprendizado)")
    assert all(str(ws[f"{c}{r}"].value).startswith("=") for c in "CDEF")


def test_excel_bate_com_python_e_politica(g, prem):
    wb = load_workbook(XLSX, data_only=True)
    if wb["Checks"]["C4"].value is None:
        pytest.skip("xlsx sem valores calculados: rode tools/gerar_excel.py com Excel ou LibreOffice")
    assert wb["Checks"]["C4"].value == "OK", wb["Checks"]["D4"].value
    ws = wb["P&L e payback"]
    r_tot = _linha(ws, "VALOR DE UMA ONDA (política − aprendizado)")
    r_pol = _linha(ws, "Lucro da política")
    for col, cen in zip("CDE", pl.CENARIOS):
        pn = roi.pnl(g, pl.cenario(prem, cen))
        assert ws[f"{col}{r_tot}"].value == pytest.approx(pn["lucro_realizado_brl"], abs=TOL)
        assert ws[f"{col}{r_tot}"].value == pytest.approx(CART["lucro_realizado_cenarios_brl"][cen], abs=TOL)
        assert ws[f"{col}{r_pol}"].value == pytest.approx(CART["lucro_politica_cenarios_brl"][cen], abs=TOL)
