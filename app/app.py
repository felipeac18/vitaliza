"""App Marimo da Vitaliza: orquestrador. A lógica de cada tela vive em `vitaliza/` (ver README.md).

Duas abas: "Capa" (o que o app faz e como usar) e "Cliente" (escolher um assinante, ver o resumo e gerar a mensagem ao vivo).
Só a aba aberta é calculada; a escolha do cliente e do canal roda no navegador (anywidget).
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
    from vitaliza.telas import capa, ficha, rodape

    D = dados.carregar()  # tudo vem de app/data/ (gerado por tools/export_app_data.py)
    return BASE, D, cabecalho, capa, criar_rescore, dados, dec, ficha, mo, rodape, widgets


@app.cell
def _(D, cabecalho, dados, dec, mo):
    _logo = (dados.DATA / "vitaliza-lockup-color.svg").read_text(encoding="utf-8")
    _fontes = (dados.DATA / "fontes.css").read_text(encoding="utf-8")
    _auc = D.R["validacao"]["agregado"]["lgbm"]["auc"]
    mo.Html(f"<style>{_fontes}</style>" + cabecalho(_logo, 'do risco de sair à mensagem certa · <span class="vz-nw">carteira de 30/09/2026</span>',
                                                    [f"<b>LightGBM</b> · AUC {dec(_auc, 3)}", "<b>GPT-6 Luna</b> escreve · <b>Gemini</b> revisa", "Grupo <b>12</b>"]))
    return


@app.cell
def _(BASE, D, criar_rescore, mo, widgets):
    rescore = criar_rescore(BASE / "data", D.MOD)  # o modelo de produção roda aqui (árvores + Platt)
    gerar = mo.ui.run_button(label="Gerar mensagem ao vivo", kind="success")
    ir = mo.ui.anywidget(widgets.Ir(rotulo="Abrir a ficha de um cliente", aba="Cliente"))
    _n = f"{len(D.CART):,}".replace(",", ".")
    g_capa = mo.ui.anywidget(widgets.carteira(D, f"A carteira inteira: {_n} assinantes, um quadradinho cada",
                                                 "Quanto mais à direita, maior a chance de sair em 60 dias. A cor é o que a regra decidiu para cada pessoa; as duas linhas tracejadas são os cortes do desafio e do cupom."))
    w_carteira = widgets.carteira(D, "Onde este cliente está na carteira", "O marcador mostra a posição dele entre todos os assinantes: o que vale é em que lado de cada corte ele cai.", 280)
    g_cliente = mo.ui.anywidget(w_carteira)
    get_n, set_n = mo.state(0)
    return gerar, get_n, ir, g_capa, g_cliente, rescore, set_n, w_carteira


@app.cell
def _(mo):
    ABAS = ["Capa", "Cliente"]
    aba = mo.ui.tabs({a: "" for a in ABAS}, value=ABAS[0])
    aba
    return ABAS, aba


@app.cell
def _(ABAS, D, aba, capa, ir, mo, g_capa):
    mo.stop(aba.value != ABAS[0])
    capa.vista(D, ir, g_capa)
    return


@app.cell
def _(ABAS, D, aba, ficha, mo):
    mo.stop(aba.value != ABAS[1])
    f_lista, _vista = ficha.seletor(D)
    _vista
    return (f_lista,)


@app.cell
def _(D, f_lista, ficha):
    cliente_id, aviso_busca = ficha.resolver(D, f_lista)
    return aviso_busca, cliente_id


@app.cell
def _(D, aviso_busca, cliente_id, ficha, mo):
    mo.stop(cliente_id is None, mo.Html(f'<div class="vz-aviso">{aviso_busca or "Escolha um cliente acima para ver o resumo e gerar a mensagem."}</div>'))
    s_dias, s_posts, s_con = ficha.sliders(D, cliente_id)
    f_canal = ficha.seletor_canal(D, cliente_id)
    return f_canal, s_con, s_dias, s_posts


@app.cell
def _(D, cliente_id, f_canal, ficha, rescore, s_con, s_dias, s_posts):
    ctx = ficha.calcular(D, cliente_id, rescore, s_dias, s_posts, s_con, (f_canal.value or {}).get("canal"))
    return (ctx,)


@app.cell
def _(ABAS, D, aba, aviso_busca, cliente_id, ctx, f_canal, ficha, gerar, get_n, mo, g_cliente, s_con, s_dias, s_posts, w_carteira, widgets):
    mo.stop(aba.value != ABAS[1])
    w_carteira.rotulo_destaque = "este cliente" + ("" if ctx["p"] is None else " · score " + f"{ctx['p']:.2f}".replace(".", ","))
    w_carteira.destaque = widgets.posicao(D, cliente_id)  # o marcador do gráfico acompanha o cliente escolhido
    ficha.detalhe(D, ctx, aviso_busca, gerar, mo.vstack([s_dias, s_posts, s_con], gap=0.4), get_n(), f_canal, g_cliente)
    return


@app.cell
def _(ctx, gerar, get_n, mo, set_n):
    from vitaliza import genai
    ao_vivo = None
    if gerar.value and ctx["pr"] is not None:  # o aviso de progresso aparece aqui, logo abaixo do botão
        with mo.status.spinner(title="A IA está escrevendo dois rascunhos…", subtitle="depois vêm a conferência automática e o revisor (10 a 20 segundos)"):
            ao_vivo = genai.gerar(ctx["pr"], ctx["r"], get_n())
        if ao_vivo.get("mensagem") is not None:
            set_n(get_n() + 1)
    return (ao_vivo,)


@app.cell
def _(ABAS, D, aba, ao_vivo, ctx, ficha, mo):
    mo.stop(aba.value != ABAS[1])
    ficha.mensagem(D, ctx, ao_vivo)
    return


@app.cell
def _(rodape):
    rodape.rodape()
    return


if __name__ == "__main__":
    app.run()
