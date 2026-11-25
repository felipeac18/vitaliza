"""Slot do widget 3D `widget_carteira` do palco (DIRECAO_DE_ARTE §5.1) nas abas 1 e 3.

Como plugar: copie o `widget_carteira.mjs` gerado por `palco/montar.py` para `app/data/widget_carteira.mjs`. Ele deve ser um módulo
ESM com `export default { render({ model, el }) }` e ler os mesmos traitlets do painel 2D: `dados` ({n, score[], flags[], publico[]}),
`textos` (passos e rótulos), `passo` (id do passo corrente; o widget grava de volta) e `autoplay`. Sem o arquivo, o app mostra o
painel 2D animado equivalente (`js/pelotao.js`), que prova as mesmas frases. Nenhuma outra linha do app muda.
"""
import os

from vitaliza.dados import DATA

MJS = DATA / "widget_carteira.mjs"


def tem_3d() -> bool:
    """Há o widget 3D e a pessoa não pediu a vista simples (VITALIZA_2D=1 força o painel 2D)."""
    return MJS.exists() and not os.environ.get("VITALIZA_2D")


def carteira(D, Pelotao, Palco3D, autoplay=False, dados=None, textos=None):
    """Devolve o widget 3D se o arquivo do palco existir; senão, o 2D."""
    if tem_3d():
        classe = type("Palco3DMjs", (Palco3D,), {"_esm": MJS})
        return classe(dados=dados, textos=textos, autoplay=autoplay)
    return Pelotao(dados=dados, textos=textos, autoplay=autoplay)
