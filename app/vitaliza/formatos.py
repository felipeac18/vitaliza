"""Formatadores de números em pt-BR (R$, %, milhares)."""


def brl(v, casas=0):
    s = f"{abs(v):,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return ("−" if v < 0 else "") + "R$ " + s

def brl_mil(v):
    return ("−" if v < 0 else "") + "R$ " + f"{abs(v) / 1000:,.1f}".replace(".", ",") + " mil"

def pct(v, casas=1):
    return f"{v * 100:.{casas}f}".replace(".", ",") + "%"

def num(v, casas=0):
    return f"{v:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")
