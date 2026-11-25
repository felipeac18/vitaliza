"""App Marimo da Vitaliza: orquestrador. A lógica de cada tela vive em `vitaliza/` (ver README.md)."""
import marimo

app = marimo.App(width="full", app_title="Vitaliza · Motor de retenção", css_file="custom.css")


@app.cell
def _():
    import sys
    from pathlib import Path

    import marimo as mo

    BASE = Path(__file__).parent
    sys.path.insert(0, str(BASE))
    from vitaliza import dados, tema
    from vitaliza.componentes import ESTILO
    from vitaliza.risco import criar_rescore
    from vitaliza.telas import carteira, cabecalho, ficha, modelo_risco, roi, rodape, segmentos, torneio

    tema.registrar()
    R, CART, MSG, MOD, PREM = dados.carregar()
    SEGS, SEG_ID, SEG_NOMES = dados.segmentos(R)
    return (BASE, CART, ESTILO, MOD, MSG, PREM, R, SEGS, SEG_ID, SEG_NOMES, cabecalho, carteira, criar_rescore,
            dados, ficha, mo, modelo_risco, roi, rodape, segmentos, torneio)


@app.cell
def _(R, cabecalho, dados):
    cabecalho.hero(R, dados.DATA)
    return


@app.cell
def _(R, cabecalho):
    cabecalho.kpis(R)
    return


@app.cell
def _(ESTILO, mo):
    aba = mo.ui.tabs({"Carteira": "", "Ficha do cliente": "", "Segmentos de risco": "", "ROI": "", "Torneio de motores": "",
                      "Modelo de risco": ""},
                     value="Carteira")
    mo.vstack([ESTILO, aba])  # estilos das telas ficam sempre carregados
    return (aba,)


@app.cell
def _(SEG_NOMES, aba, carteira, mo):
    mo.stop(aba.value != "Carteira")
    fila, ordem, c_seg, _controles = carteira.controles(SEG_NOMES)
    _controles
    return c_seg, fila, ordem


@app.cell
def _(CART, PREM, R, aba, c_seg, carteira, fila, mo, ordem):
    mo.stop(aba.value != "Carteira")
    carteira.vista(CART, PREM, R, c_seg, fila, ordem)
    return


@app.cell
def _(CART, SEG_NOMES, aba, ficha, mo):
    mo.stop(aba.value != "Ficha do cliente")
    f_ctrl, f_fila, f_persona, f_seg, _filtros = ficha.filtros(CART, SEG_NOMES)
    _filtros
    return f_ctrl, f_fila, f_persona, f_seg


@app.cell
def _(CART, MSG, aba, f_ctrl, f_fila, f_persona, f_seg, ficha, mo):
    mo.stop(aba.value != "Ficha do cliente")
    cliente, _lista = ficha.lista_clientes(CART, MSG, f_ctrl, f_fila, f_persona, f_seg)
    _lista
    return (cliente,)


@app.cell
def _(aba, cliente, mo):
    mo.stop(aba.value != "Ficha do cliente")
    _sel = cliente.value
    cliente_id = None if _sel is None or len(_sel) == 0 else str(_sel["Cliente"].iloc[0])
    return (cliente_id,)


@app.cell
def _(CART, aba, cliente_id, ficha, mo):
    mo.stop(aba.value != "Ficha do cliente" or cliente_id is None)
    s_con, s_dias, s_posts = ficha.sliders(CART, cliente_id)
    return s_con, s_dias, s_posts


@app.cell
def _(MOD, BASE, criar_rescore):
    rescore = criar_rescore(BASE / "data", MOD)
    return (rescore,)


@app.cell
def _(mo):
    gerar = mo.ui.run_button(label="Gerar de novo ao vivo (GPT-6 Luna + Jev)", kind="success")
    get_n, set_n = mo.state(0)
    return gerar, get_n, set_n


@app.cell
def _(BASE, CART, MSG, R, SEG_ID, aba, cliente_id, ficha, gerar, get_n, mo, rescore, s_con, s_dias, s_posts, set_n):
    mo.stop(aba.value != "Ficha do cliente" or cliente_id is None)
    ficha.detalhe(BASE, CART, MSG, R, SEG_ID, cliente_id, gerar, get_n, rescore, s_con, s_dias, s_posts, set_n)
    return


@app.cell
def _(R, SEGS, aba, mo, segmentos):
    mo.stop(aba.value != "Segmentos de risco")
    mo.stop(not SEGS, mo.md("Segmentos indisponíveis neste pacote de dados. Rode `python tools/export_app_data.py`."))
    segmentos.vista(R, SEGS)
    return


@app.cell
def _(R, aba, mo, roi):
    mo.stop(aba.value != "ROI")
    roi.vista(R)
    return


@app.cell
def _(R, aba, mo, torneio):
    mo.stop(aba.value != "Torneio de motores")
    torneio.vista(R)
    return


@app.cell
def _(aba, mo, modelo_risco):
    mo.stop(aba.value != "Modelo de risco")
    fila_k, canal_k, _controles = modelo_risco.controles()
    _controles
    return canal_k, fila_k


@app.cell
def _(R, aba, canal_k, fila_k, mo, modelo_risco):
    mo.stop(aba.value != "Modelo de risco")
    modelo_risco.matriz(R, canal_k, fila_k)
    return


@app.cell
def _(R, aba, mo, modelo_risco):
    mo.stop(aba.value != "Modelo de risco")
    modelo_risco.calibracao(R)
    return


@app.cell
def _(rodape):
    rodape.rodape()
    return


if __name__ == "__main__":
    app.run()
