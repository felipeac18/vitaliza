"""Formatadores de números em pt-BR (R$, %, milhares, pontos percentuais, escore)."""
import re


def _milhar(s: str) -> str:
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def brl(v, casas=0):
    """R$ 1.234 (sinal de menos tipográfico; espaço inseparável depois de R$)."""
    return ("−" if round(v, casas) < 0 else "") + "R$ " + _milhar(f"{abs(v):,.{casas}f}")


def brl_mil(v):
    """R$ 31,3 mil."""
    return ("−" if round(v / 1000, 1) < 0 else "") + "R$ " + _milhar(f"{abs(v) / 1000:,.1f}") + " mil"


def pct(v, casas=1):
    """12,3% a partir de uma fração."""
    v = 0.0 if round(v * 100, casas) == 0 else v
    return f"{v * 100:.{casas}f}".replace(".", ",") + "%"


def pp(v, casas=1):
    """+3,4 p.p. a partir de uma fração (diferença de taxas)."""
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v) * 100:.{casas}f}".replace(".", ",") + " p.p."


def num(v, casas=0):
    """14.753 (ou 1.234,5)."""
    return _milhar(f"{v:,.{casas}f}")


def dec(v, casas=2):
    """0,30 (escore ou razão); sinal de menos tipográfico e sem zero negativo."""
    v = 0.0 if round(v, casas) == 0 else v
    return f"{v:.{casas}f}".replace(".", ",").replace("-", "−")


def usd_brl(usd, cambio, casas=2, casas_usd=None):
    """Custo de IA: R$ na frente e US$ entre parênteses (câmbio da chave `genai.custo.cambio`)."""
    return f"{brl(usd * cambio, casas)} (US$ {num(usd, casas if casas_usd is None else casas_usd)})"


_TROCAS = [
    (re.compile(r"R\$ (\d+)\.(\d{1,2})\b"), r"R$ \1,\2"),          # "R$ 0.51" (texto pronto do results.json) -> "R$ 0,51"
    (re.compile(r"[−-](0,0+)(?!\d)"), r"\1"),                       # "−0,00" -> "0,00" (sem zero negativo)
    (re.compile(r"(?<![\w/])-(?=\d)"), "−"),                        # hífen antes de número -> menos tipográfico
    (re.compile(r"acima de (\d),(\d)% de risco"), lambda m: f"com score a partir de 0,0{m.group(1)}{m.group(2)}"),  # score em decimal
    (re.compile(r"\bPor fase: "), "Ainda no contato escasso, por fase: "),  # a frase anterior é do contato escasso (não do cupom)
]


def texto(s) -> str:
    """Normaliza um texto pronto do results.json para pt-BR: vírgula decimal, menos tipográfico, sem "−0,00" e score em decimal."""
    s = str(s)
    for padrao, troca in _TROCAS:
        s = padrao.sub(troca, s)
    return s


def pl(n, singular: str, plural: str, casas: int = 0) -> str:
    """'1 mês' / '3 meses' (o número já formatado em pt-BR)."""
    return f"{num(n, casas)} {singular if round(float(n), casas) == 1 else plural}"
