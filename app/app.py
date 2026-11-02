import marimo

app = marimo.App(width="medium", app_title="Vitaliza · Retenção")


@app.cell
def _():
    import marimo as mo
    return (mo,)


@app.cell
def _(mo):
    mo.md(
        """
        # Vitaliza · motor de retenção

        **Versão 0 (hello world do deploy).** Aqui vão entrar a carteira (P1, P2, R e "deixar quieto"),
        a ficha do cliente com a mensagem gerada e o ROI.

        *MBA em IA e Dados · Inteli · Módulo 2 · Semana 10*
        """
    )
    return


if __name__ == "__main__":
    app.run()
