"""Gráficos SVG 2D animados (Python puro, sem internet). Unidades = pixels do palco (1:1), texto >= 18 px.

Animação por classes CSS do motor: a-draw (linha se desenha), a-grow/a-growx (barras crescem), a-pop (bolhas), a-fade.
"""
from __future__ import annotations

import math
import random

from .components import e, chart_placeholder, figure

INK, MUTED, LINE = "#0D1B2A", "#4A5A68", "#DCE3DF"
RET, RISCO, VALOR, NEUTRO = "#00876A", "#C43B15", "#3A5BD9", "#8A939C"
VITAL_S, PULSO, SOL = "#007653", "#FF5A47", "#FFC83D"


def _svg(w, h, inner, label=""):
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{e(label)}">{inner}</svg>'


def _t(x, y, s, size=20, weight=400, fill=INK, anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'


def ph_label(x, y, key, w=None, size=18, anchor="start"):
    """Rótulo-placeholder dentro de SVG (número ausente)."""
    txt = "{{" + key + "}}"
    w = w or (len(txt) * size * 0.62 + 14)
    x0 = x if anchor == "start" else (x - w / 2 if anchor == "middle" else x - w)
    return (f'<rect class="phbox" x="{x0:.1f}" y="{y - size:.1f}" width="{w:.1f}" height="{size + 10}" rx="6"/>'
            f'<text class="ph-t" x="{x0 + 7:.1f}" y="{y - 1:.1f}" font-size="{size}">{e(txt)}</text>')


def _bn(x, d=1):
    return f"{x * 100:.{d}f}".replace(".", ",") + "%"


# ---------------------------------------------------------------- 1. churn mensal
def churn_line(series: list[dict], m25: float, m26: float, w=1040, h=400) -> str:
    L, R_, T, B = 70, 30, 40, 54
    pw, ph = w - L - R_, h - T - B
    ymax = 0.09
    n = len(series)
    X = lambda i: L + pw * i / (n - 1)
    Y = lambda v: T + ph * (1 - v / ymax)
    g = []
    for v in (0.02, 0.04, 0.06, 0.08):
        g.append(f'<line x1="{L}" x2="{w - R_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{LINE}" stroke-width="2"/>')
        g.append(_t(L - 12, Y(v) + 6, f"{int(v * 100)}%", 18, 400, MUTED, "end"))
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    for i, s in enumerate(series):
        yy, mm = s["mes"].split("-")
        if int(mm) in (1, 4, 7, 10) or i == n - 1:
            g.append(_t(X(i), h - 20, f'{meses[int(mm) - 1]}/{yy[2:]}', 18, 400, MUTED, "middle"))
    i25 = [i for i, s in enumerate(series) if s["mes"].startswith("2025")]
    i26 = [i for i, s in enumerate(series) if s["mes"].startswith("2026")]
    lines = []
    for idxs, m, col in ((i25, m25, NEUTRO), (i26, m26, RISCO)):
        lines.append(f'<line x1="{X(idxs[0]):.1f}" x2="{X(idxs[-1]):.1f}" y1="{Y(m):.1f}" y2="{Y(m):.1f}" stroke="{col}" stroke-width="3" stroke-dasharray="10 8" class="a-fade" style="--d:1.2s"/>')
    pts = " ".join(f"{X(i):.1f},{Y(s['churn']):.1f}" for i, s in enumerate(series))
    pk = max(range(n), key=lambda i: series[i]["churn"])
    line = (f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" '
            f'pathLength="1" class="a-draw" style="--d:.2s"/>')
    dots = f'<circle cx="{X(pk):.1f}" cy="{Y(series[pk]["churn"]):.1f}" r="10" fill="{PULSO}" stroke="#fff" stroke-width="3" class="a-pop" style="--d:1.4s"/>'
    lab = (_t(X(pk) - 18, Y(series[pk]["churn"]) - 4, f'pico {_bn(series[pk]["churn"])}', 20, 700, RISCO, "end", 'class="a-fade" style="--d:1.5s"') )
    la = _t(L + 10, Y(0.025), f"- - média 2025 · {_bn(m25)}", 20, 700, MUTED, "start", 'class="a-fade" style="--d:1.3s"')
    lb = _t(w - R_, Y(0.025), f"- - média 2026 · {_bn(m26)}", 20, 700, RISCO, "end", 'class="a-fade" style="--d:1.3s"')
    return figure(_svg(w, h, "".join(g) + "".join(lines) + line + dots + lab + la + lb, "churn mensal jan/25 a set/26"))


# ---------------------------------------------------------------- 2. loja x site
def stacked_split(loja: float, site: float, w=1040, h=190, loja_txt="", site_txt="") -> str:
    tot = loja + site
    pl = loja / tot
    bh = 70
    y = 70
    wl, ws = w * pl, w * (1 - pl)
    inner = (
        f'<rect x="0" y="{y}" width="{wl:.1f}" height="{bh}" fill="{RISCO}" rx="12" class="a-growx" style="--d:.3s"/>'
        f'<rect x="{wl + 4:.1f}" y="{y}" width="{ws - 4:.1f}" height="{bh}" fill="{VITAL_S}" rx="12" class="a-growx" style="--d:.55s"/>'
        + _t(24, y + 46, loja_txt, 34, 800, "#fff", "start", 'data-bg="#C43B15"')
        + _t(wl + 28, y + 46, site_txt, 34, 800, "#fff", "start", 'data-bg="#007653"')
        + _t(0, 40, "Loja (App Store, Google Play): só avisa depois", 22, 700, RISCO)
        + _t(w, 40, "Site: a tela de cancelar vê isto", 22, 700, VITAL_S, "end")
    )
    return figure(_svg(w, h, inner, "saídas pela loja e pelo site"))


# ---------------------------------------------------------------- 3. matriz valor x risco
def bubble_matrix(items: list[dict], x_base: float | None, w=900, h=560, note_ph: str | None = None) -> str:
    """items: name, n, x (risco), y (valor em risco R$), react ('ok'|'bad'), lab ('up'|'down'|'right'). Eixo y em escala log."""
    L, R_, T, B = 90, 30, 30, 70
    pw, ph = w - L - R_, h - T - B
    xs = [i["x"] for i in items]
    ys = [i["y"] for i in items]
    xmin, xmax = min(xs) * 0.55, max(xs) * 1.25
    ymin, ymax = min(ys) / 2.2, max(ys) * 1.8
    X = lambda v: L + pw * (v - xmin) / (xmax - xmin)
    Y = lambda v: T + ph * (1 - (math.log(v) - math.log(ymin)) / (math.log(ymax) - math.log(ymin)))
    sy = sorted(ys)
    ymed = sy[len(sy) // 2] if len(sy) % 2 else math.sqrt(sy[len(sy) // 2 - 1] * sy[len(sy) // 2])
    g = [f'<rect x="{L}" y="{T}" width="{pw}" height="{ph}" fill="#fff" stroke="{LINE}" stroke-width="2" rx="12"/>']
    if x_base is not None:
        g.append(f'<line x1="{X(x_base):.1f}" x2="{X(x_base):.1f}" y1="{T}" y2="{T + ph}" stroke="{MUTED}" stroke-width="2" stroke-dasharray="8 6"/>')
        g.append(_t(X(x_base) + 8, T + 52, "risco médio", 18, 400, MUTED))
    g.append(f'<line x1="{L}" x2="{L + pw}" y1="{Y(ymed):.1f}" y2="{Y(ymed):.1f}" stroke="{MUTED}" stroke-width="2" stroke-dasharray="8 6"/>')
    g.append(_t(L + pw - 10, Y(ymed) - 8, "mediana de valor", 18, 400, MUTED, "end"))
    g.append(_t(L + pw - 14, T + 28, "PRIORIZAR", 18, 800, MUTED, "end"))
    g.append(_t(L + 14, T + 28, "PROTEGER", 18, 800, MUTED))
    g.append(_t(L + pw - 14, T + ph - 12, "MONITORAR", 18, 800, MUTED, "end"))
    g.append(_t(L + 14, T + ph - 12, "MANTER", 18, 800, MUTED))
    g.append(_t(L + pw / 2, h - 18, "risco previsto pelo modelo (saída em 60 dias)", 20, 600, MUTED, "middle"))
    g.append(f'<text x="26" y="{T + ph / 2}" font-size="20" font-weight="600" fill="{MUTED}" text-anchor="middle" transform="rotate(-90 26 {T + ph / 2})">valor em risco (R$, escala log)</text>')
    for k in (1, 2, 3):
        v = xmin + (xmax - xmin) * k / 4
        g.append(_t(X(v), T + ph + 28, f"{v * 100:.0f}%", 18, 400, MUTED, "middle"))
    nmax = max(i["n"] for i in items)
    for k, it in enumerate(items):
        r = 14 + 38 * math.sqrt(it["n"] / nmax)
        col = RISCO if it["react"] == "bad" else RET
        cx, cy = X(it["x"]), Y(it["y"])
        g.append(f'<g class="a-pop" style="--d:{0.4 + 0.25 * k:.2f}s"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}" fill-opacity=".16" stroke="{col}" stroke-width="4"/>'
                 f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="{col}"/></g>')
        lab = it.get("lab", "right")
        if lab == "up":
            tx, ty, ax = cx, cy - r - 34, "middle"
        elif lab == "down":
            tx, ty, ax = cx, cy + r + 24, "middle"
        else:
            ax = "start" if cx + r + 190 < w else "end"
            tx, ty = (cx + r + 10 if ax == "start" else cx - r - 10), cy - 2
        g.append(f'<g class="a-fade" style="--d:{0.7 + 0.25 * k:.2f}s">' + _t(tx, ty, it["name"], 20, 700, INK, ax)
                 + _t(tx, ty + 22, it.get("sub", ""), 18, 400, MUTED, ax) + '</g>')
    return figure(_svg(w, h, "".join(g), "matriz valor por risco"))


# ---------------------------------------------------------------- 4. A x B (intervalos)
def interval_bars(rows: list[dict], w=820, h=360, unit="R$ mil por janela de 2 meses") -> str:
    """rows: label, lo, base, hi (R$), color, tag. Faixa = barra horizontal de lo a hi; ponto = base."""
    L, R_, T, B = 220, 40, 30, 70
    pw = w - L - R_
    vmax = max(r["hi"] for r in rows) * 1.12
    vmin = min(0, min(r["lo"] for r in rows) * 1.1)
    X = lambda v: L + pw * (v - vmin) / (vmax - vmin)
    g = []
    ticks = 4
    for k in range(ticks + 1):
        v = vmin + (vmax - vmin) * k / ticks
        g.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{h - B}" stroke="{LINE}" stroke-width="2"/>')
        g.append(_t(X(v), h - B + 30, f"{v / 1000:.0f}".replace(".", ","), 18, 400, MUTED, "middle"))
    g.append(_t(L + pw / 2, h - 12, unit, 18, 400, MUTED, "middle"))
    rh = (h - T - B) / len(rows)
    for k, r in enumerate(rows):
        cy = T + rh * (k + 0.5)
        g.append(_t(L - 20, cy - 4, r["label"], 24, 800, INK, "end"))
        g.append(_t(L - 20, cy + 22, r.get("tag", ""), 18, 400, MUTED, "end"))
        g.append(f'<rect x="{X(r["lo"]):.1f}" y="{cy - 20:.1f}" width="{X(r["hi"]) - X(r["lo"]):.1f}" height="40" rx="10" fill="{r["color"]}" fill-opacity=".28" stroke="{r["color"]}" stroke-width="3" class="a-growx" style="--d:{0.3 + 0.3 * k}s"/>')
        g.append(f'<circle cx="{X(r["base"]):.1f}" cy="{cy:.1f}" r="12" fill="{r["color"]}" stroke="#fff" stroke-width="3" class="a-pop" style="--d:{0.9 + 0.3 * k}s"/>')
        g.append(f'<g class="a-fade" style="--d:{1.1 + 0.3 * k}s">' + _t(X(r["hi"]) + 10, cy + 7, f'{r["hi"] / 1000:.1f}'.replace(".", ","), 20, 700, INK)
                 + _t(X(r["lo"]) - 10, cy + 7, f'{r["lo"] / 1000:.1f}'.replace(".", ","), 20, 700, INK, "end") + '</g>')
    return figure(_svg(w, h, "".join(g), "A contra B em R$ por janela"))


# ---------------------------------------------------------------- 5. régua do score
def score_ruler(cuts: list[dict], clients: list[dict], w=1090, h=420, xmax=0.7) -> str:
    """cuts: name, x (score ou None), label, sub, pend(key|None). clients: id, x, label, silent(bool), pend."""
    L, R_ = 30, 30
    pw = w - L - R_
    X = lambda v: L + pw * min(v, xmax) / xmax
    by, bh = 150, 40
    xs = [c["x"] for c in cuts]
    p_star, t_star = xs[0], xs[1]
    g = []
    # zonas
    if p_star is not None and t_star is not None:
        z = [(0, p_star, NEUTRO, .45), (p_star, t_star, RET, .35), (t_star, xmax, PULSO, .55)]
        for k, (a, b, col, op) in enumerate(z):
            g.append(f'<rect x="{X(a):.1f}" y="{by}" width="{X(b) - X(a):.1f}" height="{bh}" fill="{col}" fill-opacity="{op}" class="a-growx" style="--d:{0.2 + 0.2 * k}s"/>')
        g.append(_t((X(p_star) + X(t_star)) / 2, by + 27, "desafio grátis", 20, 700, INK, "middle"))
        g.append(_t(X(t_star) + 14, by + 27, "cupom ou desafio", 20, 700, INK, "start"))
    else:
        g.append(f'<rect x="{L}" y="{by}" width="{pw}" height="{bh}" fill="{LINE}" rx="6"/>')
    g.append(f'<rect x="{L}" y="{by}" width="{pw}" height="{bh}" fill="none" stroke="{INK}" stroke-width="3" rx="6"/>')
    for v in (0, 0.2, 0.4, 0.6):
        g.append(_t(X(v), by + bh + 30, f"{v:.1f}".replace(".", ","), 18, 400, MUTED, "middle"))
    g.append(_t(L + pw, by + bh + 58, "score de risco (0 a 1)", 18, 400, MUTED, "end"))
    # cortes (acima da barra)
    for k, c in enumerate(cuts):
        x = c["x"]
        sx = X(x) if x is not None else L + pw * (0.12 + 0.3 * k)
        top = 20 + 0 * k
        col = INK
        g.append(f'<line x1="{sx:.1f}" x2="{sx:.1f}" y1="{by - 70 + 20 * 0}" y2="{by + bh + 8}" stroke="{col}" stroke-width="4" class="a-fade" style="--d:{0.8 + 0.2 * k}s"/>')
        anchor = "start"
        lx = sx + 12
        if k == 0:
            lx = sx + 12
        g.append(f'<g class="a-fade" style="--d:{0.9 + 0.2 * k}s">' + _t(lx, by - 108, c["name"], 22, 800, INK, anchor))
        g.append(_t(lx, by - 82, c["label"], 20, 400, INK, anchor) if not c.get("pend") else ph_label(lx, by - 82, c["pend"], size=20))
        g.append(_t(lx, by - 56, c["sub"], 18, 400, MUTED, anchor) + "</g>")
    # clientes (abaixo da barra)
    for k, c in enumerate(clients):
        x = c["x"]
        sx = X(x) if x is not None else L + pw * (0.35 + 0.22 * k)
        cy = by + bh + 92
        col = RISCO if c.get("silent") else INK
        g.append(f'<g class="a-pop" style="--d:{1.4 + 0.25 * k}s"><circle cx="{sx:.1f}" cy="{by + bh / 2}" r="15" fill="#fff" stroke="{col}" stroke-width="5"/>'
                 f'<circle cx="{sx:.1f}" cy="{by + bh / 2}" r="5" fill="{col}"/></g>')
        g.append(f'<line x1="{sx:.1f}" x2="{sx:.1f}" y1="{by + bh + 40}" y2="{cy - 22}" stroke="{col}" stroke-width="2" class="a-fade" style="--d:{1.5 + 0.25 * k}s"/>')
        lab = c["label"]
        g.append(f'<g class="a-fade" style="--d:{1.6 + 0.25 * k}s">' + _t(sx, cy, c["id"], 20, 800, col, "middle")
                 + (_t(sx, cy + 24, lab, 18, 600, col, "middle") if not c.get("pend") else ph_label(sx, cy + 26, c["pend"], size=18, anchor="middle")) + "</g>")
    return figure(_svg(w, h, "".join(g), "régua do score com três cortes"))


# ---------------------------------------------------------------- 6. linha do tempo
def timeline(marks: list[dict], w=1776, h=130) -> str:
    L, R_ = 40, 40
    pw = w - L - R_
    X = lambda wk: L + pw * wk / 10
    y = 44
    g = [f'<line x1="{L}" x2="{L + pw}" y1="{y}" y2="{y}" stroke="{LINE}" stroke-width="10" stroke-linecap="round"/>',
         f'<line x1="{L}" x2="{L + pw}" y1="{y}" y2="{y}" stroke="{VITAL_S}" stroke-width="10" stroke-linecap="round" pathLength="1" class="a-draw" style="--d:.3s"/>']
    for wk in range(0, 11):
        g.append(_t(X(wk), y - 24, f"S{wk}" if wk else "S0", 18, 400, MUTED, "middle") if wk in (0, 2, 3, 5, 7, 8, 9) else "")
    for k, m in enumerate(marks):
        x = X(m["wk"])
        col = PULSO if m.get("gate") else VITAL_S
        anchor = "start" if m["wk"] < 9 else "end"
        tx = x + (0 if anchor == "start" else 0)
        if m["wk"] >= 9:
            anchor = "end"
        g.append(f'<g class="a-pop" style="--d:{0.8 + 0.2 * k}s"><circle cx="{x:.1f}" cy="{y}" r="17" fill="{col}" stroke="#fff" stroke-width="4"/></g>')
        g.append(f'<g class="a-fade" style="--d:{1.0 + 0.2 * k}s">' + _t(tx - (8 if anchor == "start" else -8) * 0, y + 52, m["title"], 22, 800, INK, anchor)
                 + _t(tx, y + 82, m["text"], 19, 400, MUTED, anchor) + "</g>")
    return figure(_svg(w, h, "".join(g), "marcos das 10 semanas"))


# ---------------------------------------------------------------- 7. conta de 5 linhas + cenários
def flow_strip(steps: list[dict], w=1090, h=170) -> str:
    """Caixas encadeadas: label, value (str html ou None), unit; value None -> placeholder."""
    n = len(steps)
    gap = 44
    bw = (w - gap * (n - 1)) / n
    g = []
    for k, s in enumerate(steps):
        x = k * (bw + gap)
        hot = s.get("hot")
        fill = "#D6F6E9" if hot else "#fff"
        stroke = VITAL_S if hot else LINE
        g.append(f'<g class="a-up" style="--d:{0.2 + 0.18 * k}s"><rect x="{x:.1f}" y="10" width="{bw:.1f}" height="{h - 20}" rx="16" fill="{fill}" stroke="{stroke}" stroke-width="3"/>')
        g.append(_t(x + bw / 2, 52, s["label"], 20, 700, MUTED, "middle"))
        if s.get("pend"):
            g.append(ph_label(x + bw / 2, 112, s["pend"], size=20, anchor="middle"))
        else:
            g.append(_t(x + bw / 2, 118, s["value"], 44 if len(s["value"]) < 9 else 36, 800, INK, "middle", 'font-family="Archivo Cond, Archivo, sans-serif"'))
        g.append("</g>")
        if k < n - 1:
            ax = x + bw + gap / 2
            g.append(f'<path d="M{ax - 12:.1f} {h / 2 - 12} L{ax + 12:.1f} {h / 2} L{ax - 12:.1f} {h / 2 + 12}" fill="none" stroke="{MUTED}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" class="a-fade" style="--d:{0.4 + 0.18 * k}s"/>')
    return figure(_svg(w, h, "".join(g), "conta de cinco linhas"))


def scenario_bars(vals: list[tuple[str, float | None, str | None]], w=640, h=330) -> str:
    """vals: (rótulo, valor R$ ou None, chave-faltante). Três barras verticais."""
    L, R_, T, B = 20, 20, 50, 60
    pw, ph = w - L - R_, h - T - B
    nums = [v for _, v, _ in vals if v is not None]
    vmax = max(nums) * 1.15 if nums else 1
    bw = pw / len(vals) * 0.6
    g = [f'<line x1="{L}" x2="{w - R_}" y1="{T + ph}" y2="{T + ph}" stroke="{INK}" stroke-width="3"/>']
    for k, (lab, v, key) in enumerate(vals):
        cx = L + pw * (k + 0.5) / len(vals)
        col = [RISCO, VITAL_S, VITAL_S][k] if k != 2 else RET
        if v is None:
            g.append(ph_label(cx, T + ph - 40, key, size=18, anchor="middle"))
        else:
            bh = ph * max(v, 0) / vmax
            g.append(f'<rect x="{cx - bw / 2:.1f}" y="{T + ph - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="8" fill="{col}" class="a-grow" style="--d:{0.3 + 0.25 * k}s"/>')
            g.append(f'<g class="a-fade" style="--d:{1.0 + 0.2 * k}s">' + _t(cx, T + ph - bh - 12, f'{v / 1000:.1f}'.replace(".", ","), 28, 800, INK, "middle") + "</g>")
        g.append(_t(cx, h - 22, lab, 20, 700, MUTED, "middle"))
    g.append(_t(L, 28, "R$ mil por onda, só a reversão muda", 18, 400, MUTED))
    return figure(_svg(w, h, "".join(g), "três cenários de reversão"))


# ---------------------------------------------------------------- 8. tornado
def tornado(rows: list[dict], base: float, w=900, h=470) -> str:
    """rows: label, lo, hi (R$ no pior/melhor da premissa), verdict ('segue'|'encolhe'|'para')."""
    L, R_, T, B = 330, 150, 20, 66
    pw = w - L - R_
    vmax = max(r["hi"] for r in rows) * 1.08
    vmin = min(0, min(r["lo"] for r in rows) * 1.1)
    X = lambda v: L + pw * (v - vmin) / (vmax - vmin)
    rh = (h - T - B) / len(rows)
    g = []
    stp = 25000 if vmax > 60000 else 10000
    v = 0.0
    while v <= vmax:
        g.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{h - B}" stroke="{LINE}" stroke-width="2"/>')
        g.append(_t(X(v), h - B + 30, f"{v / 1000:.0f}", 18, 400, MUTED, "middle"))
        v += stp
    g.append(_t(L + pw / 2, h - 2, "R$ mil por onda", 18, 400, MUTED, "middle"))
    vcol = {"segue": VITAL_S, "encolhe": "#9A6B00", "para": RISCO}
    for k, r in enumerate(rows):
        cy = T + rh * (k + 0.5)
        g.append(_t(L - 16, cy + 7, r["label"], 21, 600, INK, "end"))
        g.append(f'<rect x="{X(r["lo"]):.1f}" y="{cy - 17:.1f}" width="{X(base) - X(r["lo"]):.1f}" height="34" fill="{RISCO}" fill-opacity=".85" class="a-growx" style="--d:{0.2 + 0.1 * k}s;transform-origin:100% 50%"/>')
        g.append(f'<rect x="{X(base):.1f}" y="{cy - 17:.1f}" width="{X(r["hi"]) - X(base):.1f}" height="34" fill="{VITAL_S}" fill-opacity=".85" class="a-growx" style="--d:{0.2 + 0.1 * k}s"/>')
        g.append(f'<g class="a-fade" style="--d:{0.9 + 0.1 * k}s">' + _t(X(r["hi"]) + 12, cy + 7, r["verdict"], 20, 800, vcol[r["verdict"]]) + "</g>")
    g.append(f'<line x1="{X(base):.1f}" x2="{X(base):.1f}" y1="{T - 6}" y2="{h - B}" stroke="{INK}" stroke-width="4"/>')
    return figure(_svg(w, h, "".join(g), "tornado de sensibilidade"))


# ---------------------------------------------------------------- capa: nuvem estática (fallback e PDF)
def cloud_fallback(groups: tuple[int, int, int], w=960, h=1080, step=10) -> str:
    """Um ponto por 'step' pagantes. Mesma geometria da versão WebGL: disco, anel pequeno, nuvem apagada."""
    rnd = random.Random(30092026)
    g0, g1, g2 = (max(0, round(x / step)) for x in groups)
    cx, cy, S = w / 2, h / 2, 470
    out = []
    for _ in range(g0):
        a = rnd.random() * 6.2832
        rad = math.sqrt(rnd.random()) * 0.78
        x, y = rad * math.cos(a), rad * math.sin(a) * 0.45 + (rnd.random() - .5) * 0.05
        out.append(f'<circle cx="{cx + x * S:.0f}" cy="{cy + y * S + 40:.0f}" r="{2.6 + rnd.random() * 1.6:.1f}" fill="#FFC83D" fill-opacity=".72"/>')
    for _ in range(g1):
        a = rnd.random() * 6.2832
        rd = 0.2 + (rnd.random() - .5) * 0.03
        out.append(f'<circle cx="{cx + (0.52 + rd * math.cos(a)) * S:.0f}" cy="{cy - (0.50 + rd * math.sin(a) * .9) * S:.0f}" r="5" fill="#FF5A47"/>')
    for _ in range(g2):
        x, y = -0.56 + (rnd.random() + rnd.random() - 1) * 0.16, -0.52 + (rnd.random() + rnd.random() - 1) * 0.1
        out.append(f'<circle cx="{cx + x * S:.0f}" cy="{cy - y * S:.0f}" r="3" fill="#85999F" fill-opacity=".4"/>')
    return f'<svg class="cloud-svg" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{"".join(out)}</svg>'
