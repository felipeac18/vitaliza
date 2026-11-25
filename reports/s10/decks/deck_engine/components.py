"""Componentes HTML do motor: slide, KPI, tabela executiva, selos, callout, cartão de persona."""
from __future__ import annotations

import html

MARK = '<svg class="mark" viewBox="1 0 50 47" aria-hidden="true"><use href="#vz-mark"/></svg>'


def e(s: str) -> str:
    return html.escape(s, quote=True)


def slide(n: int, tag: str, title: str, sowhat: str, body: str, source: str, notes: str, *,
          title_plain: str | None = None, bt: int = 300, kicker: str | None = None) -> str:
    """Slide de conteúdo: kicker, título-conclusão, subtítulo 'e daí?', corpo, rodapé de fonte e notas."""
    plain = title_plain or _strip(title)
    return f'''<section class="slide" id="s{n}" data-tag="{e(tag)}" data-title="{e(plain)}" style="--bt:{bt}px">
<header class="hd"><div class="kicker a-fade"><span class="dot"></span>{kicker or e(tag)}</div>
<h1 class="title a-up">{title}</h1><p class="sowhat a-up" style="--d:.12s">{sowhat}</p></header>
<div class="body">{body}</div>
<footer class="ft"><span class="src">{source}</span>{MARK}<span class="pg">{n}</span></footer>
<aside class="notes">{notes}</aside>
</section>'''


def _strip(s: str) -> str:
    import re
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def kpi(num: str, unit: str, cap: str, *, hot: bool = False, delay: float = 0.0, style: str = "") -> str:
    u = f"<small>{unit}</small>" if unit else ""
    return (f'<div class="kpi a-up{" hot" if hot else ""}" style="--d:{delay}s;{style}"><div class="num">{num}{u}</div>'
            f'<div class="cap">{cap}</div></div>')


def table(headers: list[str], rows: list[list[str]], *, cls: str = "", hi: tuple[int, ...] = (), widths: list[str] | None = None,
          keycol: bool = True, delay: float = 0.2) -> str:
    cg = "".join(f'<col style="width:{w}">' for w in widths) if widths else ""
    th = "".join(f'<th class="{"k" if (i == 0 and keycol) else ""}">{h}</th>' for i, h in enumerate(headers))
    trs = []
    for r, row in enumerate(rows):
        tds = "".join(f'<td class="{"k" if (i == 0 and keycol) else ""}">{c}</td>' for i, c in enumerate(row))
        trs.append(f'<tr class="{"hi" if r in hi else ""} a-up" style="--d:{delay + r * 0.07:.2f}s">{tds}</tr>')
    return f'<table class="exec {cls}"><colgroup>{cg}</colgroup><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'


def tag_h() -> str:
    return '<span class="tag-h" title="hipótese do grupo">H</span>'


def tag_ext() -> str:
    return '<span class="tag-ext" title="número externo ao case">ext</span>'


def callout(label: str, big: str, text: str = "", style: str = "") -> str:
    t = f'<div class="t22" style="margin-top:8px">{text}</div>' if text else ""
    return f'<div class="callout a-up" style="{style}"><div class="lbl">{label}</div><div class="big">{big}</div>{t}</div>'


def glyph(kind: str, color: str) -> str:
    shapes = {
        "circle": f'<circle cx="22" cy="22" r="16" fill="{color}"/>',
        "square": f'<rect x="7" y="7" width="30" height="30" rx="5" fill="{color}"/>',
        "triangle": f'<path d="M22 5 L39 37 L5 37 Z" fill="{color}" stroke="{color}" stroke-width="3" stroke-linejoin="round"/>',
        "diamond": f'<path d="M22 4 L40 22 L22 40 L4 22 Z" fill="{color}"/>',
    }
    return f'<svg class="gl" viewBox="0 0 44 44" aria-hidden="true">{shapes[kind]}</svg>'


def persona_card(name: str, glyph_kind: str, color_var: str, line: str, big: str, small: str, delay: float = 0.0) -> str:
    """Persona descrita por comportamento: glifo + rótulo, sem foto, sem biografia."""
    return (f'<div class="persona a-up" style="--pc:var({color_var});--d:{delay}s">{glyph(glyph_kind, f"var({color_var})")}'
            f'<div><div class="nm">{name}</div><div class="sub">{line}</div></div>'
            f'<div class="rk">{big}<small>{small}</small></div></div>')


def figure(svg: str, style: str = "") -> str:
    return f'<figure class="fig" style="{style}">{svg}</figure>'


def chart_placeholder(w: int, h: int, what: str, keys: list[str]) -> str:
    ks = "<br>".join(f"{{{{{k}}}}}" for k in keys[:6])
    return (f'<div class="chart-ph" style="width:{w}px;height:{h}px"><div>gráfico aguardando números<br>'
            f'<span style="font-weight:400;font-size:19px">{e(what)}</span><br><br>{ks}</div></div>')
