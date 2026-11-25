"""App Marimo da Vitaliza (v2): orquestrador. A lógica de cada tela vive em `vitaliza/` (ver README.md).

Cinco abas, cada uma com uma pergunta: 1 Carteira · 2 Ficha do cliente · 3 O corte · 4 O modelo · 5 ROI.
Só a aba aberta é calculada; os controles de alta frequência (pelotão, slider do corte) rodam no navegador (anywidget).
"""
import marimo

app = marimo.App(width="full", app_title="Vitaliza · Motor de retenção", css_file="custom.css")


@app.cell
def _():
    import sys
    from pathlib import Path

    import marimo as mo

    BASE = Path(__file__).parent
    sys.path.insert(0, str(BASE))
    from vitaliza import dados, widgets
    from vitaliza.componentes import cabecalho
    from vitaliza.formatos import dec
    from vitaliza.risco import criar_rescore
    from vitaliza.telas import carteira, corte, ficha, modelo, roi, rodape

    D = dados.carregar()  # tudo vem de app/data/ (gerado por tools/export_app_data.py)
    return BASE, D, cabecalho, carteira, corte, criar_rescore, dados, dec, ficha, mo, modelo, roi, rodape, widgets


@app.cell
def _(D, cabecalho, dados, dec, mo):
    _logo = (dados.DATA / "vitaliza-lockup-reverse.svg").read_text(encoding="utf-8")
    _fontes = (dados.DATA / "fontes.css").read_text(encoding="utf-8")
    _auc = D.R["validacao"]["agregado"]["lgbm"]["auc"]
    mo.Html(f"<style>{_fontes}</style>" + cabecalho(_logo, "Quem recebe o quê, por quê e quanto rende · carteira de 30/09/2026",
                                                    [f"Risco: <b>LightGBM</b> · AUC {dec(_auc, 3)}", "Texto: <b>GPT-6 Luna</b> + guardrails", "Dados: <b>results.json</b>"]))
    return


@app.cell
def _(BASE, D, corte, criar_rescore, mo, widgets):
    rescore = criar_rescore(BASE / "data", D.MOD)  # o modelo de produção roda aqui (árvores + Platt)
    painel = mo.ui.anywidget(widgets.pelotao(D, autoplay=True))
    painel_corte = mo.ui.anywidget(widgets.corte(D))
    gerar = mo.ui.run_button(label="Gerar ao vivo com este prompt", kind="success")
    get_n, set_n = mo.state(0)
    return gerar, get_n, painel, painel_corte, rescore, set_n


@app.cell
def _(mo):
    ABAS = ["1 · Carteira", "2 · Ficha do cliente", "3 · O corte", "4 · O modelo", "5 · ROI"]
    aba = mo.ui.tabs({a: "" for a in ABAS}, value=ABAS[0])
    aba
    return ABAS, aba


@app.cell
def _(ABAS, D, aba, carteira, mo, painel):
    mo.stop(aba.value != ABAS[0])
    carteira.vista(D, painel)
    return


@app.cell
def _(ABAS, D, aba, ficha, mo):
    mo.stop(aba.value != ABAS[1])
    f_fio, f_busca, f_tabela, _vista = ficha.seletor(D)
    _vista
    return f_busca, f_fio, f_tabela


@app.cell
def _(D, ficha, f_busca, f_fio, f_tabela):
    cliente_id, aviso_busca = ficha.resolver(D, f_fio, f_busca, f_tabela)
    return aviso_busca, cliente_id


@app.cell
def _(D, aviso_busca, cliente_id, ficha, mo):
    # "Outro cliente" sem escolha (ou id que não existe): não mostra ninguém, só orienta
    mo.stop(cliente_id is None, mo.Html(f'<div class="vz-aviso">{aviso_busca or "Escolha um cliente na lista acima ou busque pelo id para ver o score, o prompt e a mensagem."}</div>'))
    s_dias, s_posts, s_con = ficha.sliders(D, cliente_id)
    return s_con, s_dias, s_posts


@app.cell
def _(D, cliente_id, ficha, rescore, s_con, s_dias, s_posts):
    ctx = ficha.calcular(D, cliente_id, rescore, s_dias, s_posts, s_con)
    return (ctx,)


@app.cell
def _(ctx, gerar, get_n, set_n):
    from vitaliza import genai
    ao_vivo = None
    if gerar.value and ctx["pr"] is not None:
        ao_vivo = genai.gerar(ctx["pr"], ctx["r"], get_n())
        if ao_vivo["status"] in ("ok", "reprovada"):
            set_n(get_n() + 1)
    return (ao_vivo,)


@app.cell
def _(D, ABAS, aba, ao_vivo, aviso_busca, ctx, ficha, gerar, get_n, mo, s_con, s_dias, s_posts):
    mo.stop(aba.value != ABAS[1])
    ficha.detalhe(D, ctx, aviso_busca, ao_vivo, gerar, mo.vstack([s_dias, s_posts, s_con], gap=0.4), get_n())
    return


@app.cell
def _(ABAS, D, aba, corte, mo, painel_corte):
    mo.stop(aba.value != ABAS[2])
    corte.vista(D, painel_corte)
    return


@app.cell
def _(ABAS, D, aba, mo, modelo):
    mo.stop(aba.value != ABAS[3])
    modelo.vista(D)
    return


@app.cell
def _(ABAS, D, aba, mo, roi):
    mo.stop(aba.value != ABAS[4])
    roi.vista(D)
    return


@app.cell
def _(rodape):
    rodape.rodape()
    return


if __name__ == "__main__":
    app.run()
