"""Plano de Intervenção de Risco (Churn) · Vitaliza · S10 (trilha de Negócios).

Gera `Plano_de_Intervencao_Vitaliza.html`, autocontido e offline (fontes subset em base64, SVG inline, zero CDN).
Regra de ouro: nenhum número digitado à mão. Todo número sai de `outputs/results.json` por chave (`R*`), ou é
derivado de chaves na hora (`der`), com a chave no atributo `data-k` (passe o mouse no número para ver a origem).
Chave faltante vira marcador visível ⟨falta: chave⟩ e é listada em `_qa/chaves_faltantes.txt` e no anexo.

Uso: python build_plano.py   (Python 3.13; fontTools) · QA: python qa_plano.py (Playwright, 1440 px → _qa/)

Lições (25/11, para o próximo documento):
- `plano_s10.segmentos.por_id.*` (contatados, cupom_e1b, ganho) é da política v1; da v2 só usar o que não depende da
  regra (n, risco, valor em risco, holdout, topo da fila). Contagens v2 por segmento não existem no results.json.
- Rótulos de bolha: posicionar por busca de caixa livre, da borda mais apertada para fora (ver fig_quadrante);
  o QA de sobreposição só pega texto × texto, então olhar a figura recortada mesmo com o QA limpo.
- `R$` sempre com espaço não separável; texto de chave (RT) sem sublinhado, só número tem.
"""
from __future__ import annotations

import base64
import html
import io
import json
import math
import re
from pathlib import Path

from fontTools import subset as ft_subset
from fontTools.ttLib import TTFont

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[2]                                   # ...\Suporte\vitaliza
RESULTS = REPO / "outputs" / "results.json"
FONTES = AQUI.parent / "decks" / "deck_engine" / "fonts"
LOGO = REPO.parent / "Marca Vitaliza" / "logos" / "vitaliza-lockup-color.svg"
SAIDA = AQUI / "Plano_de_Intervencao_Vitaliza.html"
QA = AQUI / "_qa"

D = json.loads(RESULTS.read_text(encoding="utf-8"))
FALTANTES: list[str] = []
USADAS: set[str] = set()
_MISS = object()


# ----------------------------------------------------------------------------------------------------------------
# 1. Leitura por chave
# ----------------------------------------------------------------------------------------------------------------
def _resolve(obj, toks):
    if not toks:
        return obj
    for j in range(len(toks), 0, -1):                     # guloso: aceita chaves com ponto ("0.3")
        cand = ".".join(toks[:j])
        m = re.fullmatch(r"(.*?)((?:\[\d+\])*)", cand)
        base, idx = m.group(1), [int(i) for i in re.findall(r"\[(\d+)\]", m.group(2))]
        if isinstance(obj, dict) and base in obj:
            v = obj[base]
            try:
                for i in idx:
                    v = v[i]
            except (IndexError, TypeError, KeyError):
                continue
            r = _resolve(v, toks[j:])
            if r is not _MISS:
                return r
    return _MISS


def V(key: str):
    """Valor cru da chave (ou None, registrando a falta)."""
    v = _resolve(D, key.split("."))
    if v is _MISS or v is None:
        if key not in FALTANTES:
            FALTANTES.append(key)
        return None
    USADAS.add(key)
    return v


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def fnum(v: float, d: int = 0) -> str:
    s = f"{abs(v):,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if v < 0 and round(abs(v), d) != 0 else "") + s


def _span(txt: str, key: str) -> str:
    return f'<span class="k" data-k="{esc(key)}" title="results.json · {esc(key)}">{txt}</span>'


def _miss(key: str) -> str:
    return f'<span class="miss">⟨falta: {esc(key)}⟩</span>'


def _fmt(key, f):
    v = V(key)
    if v is None:
        return _miss(key)
    return _span(f(v), key)


def brl_txt(v: float, mil: bool | None = None, d: int = 0) -> str:
    if mil is None:
        mil = abs(v) >= 10000
    if mil:
        s = fnum(abs(v) / 1000, 0 if abs(v) % 1000 == 0 else 1) + " mil"
    else:
        s = fnum(abs(v), d)
    return ("−" if v < 0 else "") + "R$ " + s.replace(" mil", " mil")


def RN(key, d=0):            # número
    return _fmt(key, lambda v: fnum(v, d))


def RB(key, mil=None, d=0):  # reais
    return _fmt(key, lambda v: brl_txt(v, mil, d))


def RP(key, d=1):            # fração → %
    return _fmt(key, lambda v: fnum(v * 100, d) + "%")


def RPP(key, d=1, sinal=False):  # fração → p.p.
    return _fmt(key, lambda v: (("+" if v > 0 else "") if sinal else "") + fnum(v * 100 if sinal else abs(v) * 100, d) + " p.p.")


def RD(key, d=2):            # decimal
    return _fmt(key, lambda v: fnum(v, d))


def RX(key, d=1):            # múltiplo
    return _fmt(key, lambda v: fnum(v, d) + "×")


def RW(key):                 # semana
    return _fmt(key, lambda v: fnum(round(v), 0))


def RT(key):                 # texto (sem sublinhado de número)
    return _fmt(key, lambda v: esc(v)).replace('class="k"', 'class="k tx"', 1)


def RIC(key, f="pct", d=1):  # intervalo [a; b]
    def g(v):
        a, b = v
        if f == "pct":
            return f"[{fnum(a * 100, d)}%; {fnum(b * 100, d)}%]"
        if f == "pp":
            return f"[{fnum(a * 100, d)}; {fnum(b * 100, d)}] p.p."
        if f == "brl":
            return f"[{brl_txt(a, True)}; {brl_txt(b, True)}]"
        return f"[{fnum(a, d)}; {fnum(b, d)}]"
    return _fmt(key, g)


def der(fn, keys: list[str], fmt) -> str:
    """Número derivado de chaves (soma, razão…). Mostra as chaves no data-k."""
    vals = [V(k) for k in keys]
    if any(v is None for v in vals):
        return _miss(" + ".join(k for k, v in zip(keys, vals) if v is None))
    v = fn(*vals)
    lab = "derivado de " + " , ".join(keys)
    return f'<span class="k d" data-k="{esc(lab)}" title="{esc(lab)}">{fmt(v)}</span>'


def OPT(key):
    """Leitura opcional: devolve None sem registrar falta (para campos que só alguns itens têm)."""
    v = _resolve(D, key.split("."))
    if v is _MISS or v is None:
        return None
    USADAS.add(key)
    return v


def RL(key, sep=", "):       # lista de textos
    return _fmt(key, lambda v: esc(sep.join(str(x) for x in v))).replace('class="k"', 'class="k tx"', 1)


def wrap(txt: str, n: int = 12) -> list[str]:
    out, cur = [], ""
    for w in txt.split(" "):
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])


def dv(fn, keys):
    vals = [V(k) for k in keys]
    return None if any(v is None for v in vals) else fn(*vals)


def H() -> str:
    return '<span class="h" title="Hipótese ou premissa do grupo, ainda não medida">H</span>'


def seg_idx(sid: str) -> int:
    for i, s in enumerate(D["segmentos"]["lista"]):
        if s.get("segmento_id") == sid:
            return i
    raise KeyError(sid)


def SK(sid: str, campo: str) -> str:
    return f"segmentos.lista[{seg_idx(sid)}].{campo}"


def fonte(*itens: str) -> str:
    return '<footer class="src"><b>Fonte</b> · ' + " · ".join(itens) + "</footer>"


# ----------------------------------------------------------------------------------------------------------------
# 2. Figuras (SVG inline; a animação é a explicação, nunca enfeite)
# ----------------------------------------------------------------------------------------------------------------
COR = {"vital": "#00C389", "vs": "#007653", "ret": "#00876A", "risco": "#C43B15", "valor": "#3A5BD9",
       "neutro": "#8A939C", "sol": "#FFC83D", "sold": "#9A6A00", "pulso": "#FF5A47", "ink": "#0D1B2A",
       "muted": "#4A5A68", "line": "#DCE3DF", "soft": "#EEF2F0"}


def fig(num: int, titulo: str, proposito: str, svg: str, extra: str = "", cls: str = "") -> str:
    return (f'<figure class="fig {cls}" id="fig{num}"><figcaption><span class="fn">Figura {num}</span> {titulo}'
            f'<span class="why">O que o movimento mostra: {proposito}</span></figcaption>{svg}{extra}</figure>')


def fig_waffle() -> str:
    r = "politica_v2.carteira.resumo"
    grupos = [
        ("Desafio por e-mail + push (cobertura)", dv(lambda a, b, c: a + b - c, [f"{r}.cobertura.P1", f"{r}.cobertura.P2", f"{r}.cupons"]),
         der(lambda a, b, c: a + b - c, [f"{r}.cobertura.P1", f"{r}.cobertura.P2", f"{r}.cupons"], lambda v: fnum(v)), COR["vital"], "full"),
        ("Cupom de 30% × 3 meses (E1-B, acima de t*)", V(f"{r}.cupons"), RN(f"{r}.cupons"), COR["sol"], "full"),
        ("E-mail de religamento (E4, R ativo)", V(f"{r}.e4.E4-e-mail"), RN(f"{r}.e4.E4-e-mail"), COR["valor"], "full"),
        ("Holdout de 10% (mede tudo)", V(f"{r}.holdout"), RN(f"{r}.holdout"), COR["neutro"], "hold"),
        ("Silêncio: anual parado ('não perturbe')", V(f"{r}.deixar_quieto"), RN(f"{r}.deixar_quieto"), COR["pulso"], "ring"),
        ("Deixar ir: R parado e controle do E4", V(f"{r}.deixar_ir_R"), RN(f"{r}.deixar_ir_R"), "#B9C3CB", "full"),
        ("Não contatar: abaixo do break-even e P1 parado", V(f"{r}.por_acao.não contatar"), RN(f"{r}.por_acao.não contatar"), "#5C7183", "x"),
    ]
    total = V(f"{r}.n") or 1
    por = 50
    alvo = round(total / por)
    brutos = [(g[1] or 0) / por for g in grupos]
    base = [int(b) for b in brutos]
    resto = alvo - sum(base)
    for i in sorted(range(len(brutos)), key=lambda i: -(brutos[i] - base[i]))[:max(resto, 0)]:
        base[i] += 1
    cols, cel = 25, 25
    pts, k = [], 0
    for gi, nc in enumerate(base):
        cor, forma = grupos[gi][3], grupos[gi][4]
        for _ in range(nc):
            x, y = 14 + (k % cols) * cel, 14 + (k // cols) * cel
            dl = f'style="--d:{k * 9}ms"'
            if forma == "ring":
                pts.append(f'<circle class="w" {dl} cx="{x}" cy="{y}" r="7.6" fill="none" stroke="{cor}" stroke-width="2.6"/>')
            elif forma == "hold":
                pts.append(f'<circle class="w" {dl} cx="{x}" cy="{y}" r="9" fill="{cor}" stroke="{COR["ink"]}" stroke-width="1.6"/>')
            elif forma == "x":
                pts.append(f'<g class="w" {dl}><circle cx="{x}" cy="{y}" r="9" fill="{cor}"/><path d="M{x-3.5} {y-3.5}l7 7m0-7l-7 7" stroke="#fff" stroke-width="1.8"/></g>')
            else:
                pts.append(f'<circle class="w" {dl} cx="{x}" cy="{y}" r="9" fill="{cor}"/>')
            k += 1
    linhas = (k + cols - 1) // cols
    hgt = 14 + linhas * cel
    svg = (f'<svg class="waffle" viewBox="0 0 {cols * cel + 8} {hgt}" role="img" aria-label="Distribuição dos 14.753 pagantes por ação">'
           + "".join(pts) + "</svg>")
    leg = ['<ul class="legend">']
    for (lab, _, num, cor, forma), nc in zip(grupos, base):
        sw = {"ring": f'<i class="sw ring" style="border-color:{cor}"></i>', "hold": f'<i class="sw hold" style="background:{cor}"></i>',
              "x": f'<i class="sw" style="background:{cor}">×</i>'}.get(forma, f'<i class="sw" style="background:{cor}"></i>')
        leg.append(f"<li>{sw}<span>{esc(lab)}</span><b>{num}</b></li>")
    leg.append("</ul>")
    corpo = f'<div class="waffle-wrap">{svg}{"".join(leg)}</div>'
    return fig(1, f"Para onde vai cada um dos {RN(r + '.n')} pagantes num ciclo de 60 dias (1 ponto ≈ {por} pessoas)",
               "os pontos se acendem grupo a grupo, na ordem da regra: primeiro quem recebe a ação barata, depois o cupom, os testes, quem mede e, por último, quem fica de fora de propósito.",
               corpo)


def fig_quadrante() -> str:
    W, Hh, ml, mr, mt, mb = 940, 620, 78, 16, 20, 64
    x0, x1, y0, y1 = 0.7, 1.95, -12000, 50000
    sx = lambda v: ml + (v - x0) / (x1 - x0) * (W - ml - mr)
    sy = lambda v: Hh - mb - (v - y0) / (y1 - y0) * (Hh - mt - mb)
    lst = D["segmentos"]["lista"]
    media = dv(lambda t, n: t / n, ["segmentos.valor_em_risco_total_brl", "segmentos.n_segmentos"]) or 0
    ordem = sorted(range(len(lst)), key=lambda i: lst[i]["lift"])
    g = []
    xm, ym = sx(1.0), sy(media)
    g.append(f'<rect x="{xm}" y="{mt}" width="{W - mr - xm}" height="{ym - mt}" fill="#FFF6DB"/>')
    g.append(f'<rect x="{ml}" y="{mt}" width="{xm - ml}" height="{ym - mt}" fill="#EAF6F1"/>')
    g.append(f'<rect x="{xm}" y="{ym}" width="{W - mr - xm}" height="{Hh - mb - ym}" fill="#FDEEEA"/>')
    g.append(f'<rect x="{ml}" y="{ym}" width="{xm - ml}" height="{Hh - mb - ym}" fill="#F3F5F4"/>')
    ocup = []   # caixas ocupadas (x0, y0, x1, y1)
    for txt, x, y, a in [("PRIORIZAR · risco e valor acima da média", W - mr - 10, mt + 22, "end"),
                         ("PROTEGER · valor alto", xm - 10, ym - 10, "end"),
                         ("MONITORAR · risco alto, valor menor", W - mr - 10, Hh - mb - 12, "end"),
                         ("MANTER", ml + 10, Hh - mb - 12, "start")]:
        w = len(txt) * 8.6
        bx = x - w if a == "end" else x
        ocup.append((bx, y - 14, bx + w, y + 3))
        g.append(f'<text x="{x}" y="{y}" text-anchor="{a}" class="ql">{txt}</text>')
    for t in [0.8, 1.0, 1.2, 1.4, 1.6, 1.8]:
        g.append(f'<line x1="{sx(t)}" x2="{sx(t)}" y1="{Hh - mb}" y2="{Hh - mb + 6}" stroke="{COR["muted"]}"/>'
                 f'<text x="{sx(t)}" y="{Hh - mb + 24}" text-anchor="middle" class="ax">{fnum(t, 1)}×</text>')
    for v in [0, 10000, 20000, 30000, 40000, 50000]:
        g.append(f'<line x1="{ml - 6}" x2="{W - mr}" y1="{sy(v)}" y2="{sy(v)}" stroke="#E4E9E6" stroke-width="1"/>'
                 f'<text x="{ml - 10}" y="{sy(v) + 5}" text-anchor="end" class="ax">{fnum(v / 1000)} mil</text>')
    g.append(f'<text x="{(ml + W - mr) / 2}" y="{Hh - 12}" text-anchor="middle" class="axt">Risco previsto pelo modelo, relativo à média do público (lift)</text>')
    g.append(f'<text transform="translate(16 {(mt + Hh - mb) / 2}) rotate(-90)" text-anchor="middle" class="axt">Valor em risco do segmento (R$)</text>')
    g.append(f'<line x1="{xm}" x2="{xm}" y1="{mt}" y2="{Hh - mb}" stroke="{COR["ink"]}" stroke-dasharray="5 4" stroke-width="1.4"/>')
    g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{ym}" y2="{ym}" stroke="{COR["ink"]}" stroke-dasharray="5 4" stroke-width="1.4"/>')
    lab_media = f"valor médio por segmento: {brl_txt(media, True)}"
    ocup.append((W - mr - 10 - len(lab_media) * 7.6, ym - 22, W - mr - 10, ym - 4))
    g.append(f'<text x="{W - mr - 10}" y="{ym - 8}" text-anchor="end" class="axs">{lab_media}</text>')
    ocup.append((xm + 4, Hh - mb - 48, xm + 120, Hh - mb - 30))
    g.append(f'<text x="{xm + 6}" y="{Hh - mb - 34}" class="axs">média do público</text>')
    bolhas = []
    for i in range(len(lst)):
        s = lst[i]
        cx, cy = sx(s["lift"]), sy(s["valor_em_risco_brl"])
        rr = 6 + math.sqrt(s["n"]) * 0.45 + (7 if s["segmento_id"] == "pausa" else 0)
        bolhas.append((cx, cy, rr))
        ocup.append((cx - rr, cy - rr, cx + rr, cy + rr))

    def livre(b):
        if b[0] < ml + 2 or b[2] > W - 2 or b[1] < mt or b[3] > Hh - mb - 2:
            return False
        return all(b[2] <= o[0] or b[0] >= o[2] or b[3] <= o[1] or b[1] >= o[3] for o in ocup)

    rot = {}
    for i in sorted(range(len(lst)), key=lambda i: lst[i]["lift"]):  # da borda esquerda (mais apertada) para a direita
        s = lst[i]
        cx, cy, rr = bolhas[i]
        l1, l2 = s["segmento"], f'{fnum(s["n"])} · {brl_txt(s["valor_em_risco_brl"], True)}'
        w = max(len(l1) * 9.7, len(l2) * 8.3)
        escolha = None
        for ext in (6, 18, 32, 48, 66, 86, 108):
            d = rr + ext
            for dx, dy, anc in [(d, 0, "start"), (-d, 0, "end"), (0, -(rr + ext + 20), "middle"), (0, rr + ext + 16, "middle"),
                                (d * .75, -d * .75, "start"), (-d * .75, -d * .75, "end"), (d * .75, d * .75, "start"), (-d * .75, d * .75, "end"),
                                (-rr, rr + ext + 16, "start"), (-rr, -(rr + ext + 20), "start")]:
                tx, ty = cx + dx, cy + dy
                bx = tx if anc == "start" else tx - w if anc == "end" else tx - w / 2
                box = (bx - 2, ty - 14, bx + w + 2, ty + 22)
                if livre(box):
                    escolha = (tx, ty, anc, box, ext)
                    break
            if escolha:
                break
        if not escolha:
            print("  aviso: rótulo sem lugar livre na figura 2:", l1)
            escolha = (cx + rr + 6, cy, "start", (0, 0, 0, 0), 6)
        tx, ty, anc, box, ext = escolha
        ocup.append(box)
        rot[i] = (tx, ty, anc, ext, l1, l2)
    for rank, i in enumerate(ordem):
        s = lst[i]
        cx, cy, rr = bolhas[i]
        if s["segmento_id"] == "pausa":
            rr -= 7
        q = ("#E3A400" if s["lift"] >= 1 and s["valor_em_risco_brl"] >= media else
             COR["ret"] if s["valor_em_risco_brl"] >= media else COR["risco"] if s["lift"] >= 1 else COR["neutro"])
        tx, ty, anc, ext, l1, l2 = rot[i]
        dl = f'style="--d:{200 + rank * 140}ms"'
        ring = (f'<circle cx="{cx}" cy="{cy}" r="{rr + 6}" fill="none" stroke="{COR["pulso"]}" stroke-width="2.4" stroke-dasharray="4 3"/>'
                if s["segmento_id"] == "pausa" else "")
        lead = ""
        if ext > 6:
            ang = math.atan2(ty - 5 - cy, tx - cx)
            lead = (f'<line x1="{cx + rr * math.cos(ang):.1f}" y1="{cy + rr * math.sin(ang):.1f}" x2="{tx - 4 * math.cos(ang):.1f}" '
                    f'y2="{ty - 5 - 4 * math.sin(ang):.1f}" stroke="{COR["muted"]}" stroke-width="1"/>')
        g.append(f'<g class="bub" {dl}>{ring}<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="{q}" fill-opacity=".75" stroke="#fff" stroke-width="1.5"/>{lead}'
                 f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anc}" class="bl">{esc(l1)}</text>'
                 f'<text x="{tx:.1f}" y="{ty + 18:.1f}" text-anchor="{anc}" class="bs">{esc(l2)}</text></g>')
    for j in range(len(lst)):
        USADAS.update({SK(lst[j]["segmento_id"], c) for c in ("lift", "valor_em_risco_brl", "n", "segmento")})
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Quadrante valor por risco dos 11 segmentos">{"".join(g)}</svg>'
    return fig(2, "Valor × Risco dos 11 segmentos do modelo (bolha = número de pagantes; anel tracejado = contém os anuais parados em silêncio)",
               "as bolhas entram na ordem do risco previsto, do menor para o maior: quem chega por último é onde o modelo vê mais risco; a altura mostra que o valor em risco não acompanha o risco.",
               svg)


def fig_regua() -> str:
    W, Hh, ml, mr = 940, 350, 40, 30
    a, b = math.log10(0.005), math.log10(0.8)
    sx = lambda v: ml + (math.log10(v) - a) / (b - a) * (W - ml - mr)
    base_y = 170
    pc = V("threshold.cobertura.p_star_P1") or 0.0166
    wa = V("threshold.canais.whatsapp.score_min") or 0.167
    ts = V("threshold.cupom.t_operacional") or 0.3
    cs = V("threshold.canais.cs.score_min") or 0.34
    g = []
    # eixo
    g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{base_y}" y2="{base_y}" stroke="{COR["ink"]}" stroke-width="2"/>')
    for t in [0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8]:
        g.append(f'<line x1="{sx(t)}" x2="{sx(t)}" y1="{base_y}" y2="{base_y + 7}" stroke="{COR["ink"]}"/>'
                 f'<text x="{sx(t)}" y="{base_y + 26}" text-anchor="middle" class="ax">{fnum(t, 3 if t < 0.01 else 2)}</text>')
    g.append(f'<text x="{(ml + W - mr) / 2}" y="{Hh - 6}" text-anchor="middle" class="axt">Score calibrado do cliente (probabilidade de sair em 60 dias, escala log)</text>')
    # faixas (crescem da esquerda: cada corte é um plano de vidro que para no break-even do seu canal)
    def zona(x0, x1, y, h, cor, txt1, txt2, d, lado="dentro"):
        if lado == "dentro":
            tx, anc = sx(x0) + 8, "start"
        else:
            tx, anc = sx(x0) - 10, "end"
        return (f'<g class="z" style="--d:{d}ms"><rect x="{sx(x0)}" y="{y}" width="{sx(x1) - sx(x0)}" height="{h}" rx="6" fill="{cor}"/>'
                f'<line x1="{sx(x0)}" x2="{sx(x0)}" y1="{y - 6}" y2="{base_y}" stroke="{COR["ink"]}" stroke-width="1.6"/>'
                f'<text x="{tx}" y="{y + 19}" text-anchor="{anc}" class="zl">{txt1}</text><text x="{tx}" y="{y + 38}" text-anchor="{anc}" class="zs">{txt2}</text></g>')
    g.append(zona(pc, 0.8, 112, 50, "#CFF3E5", f"Cobertura · p ≥ {fnum(pc, 3)} (break-even do mensal)",
                  f"{fnum(V('threshold.cobertura.clientes_ciclo') or 0)} clientes por ciclo · desafio · aqui pesa o recall", 100))
    g.append(zona(wa, cs, 62, 46, "#DDE4FB", "E2 · WhatsApp × só e-mail",
                  f"{fnum(V('threshold.canais.whatsapp.n') or 0)} posições seguintes ao topo", 700, "fora"))
    g.append(zona(ts, 0.8, 12, 44, "#FFE9A8", f"Cupom · t* = {fnum(ts, 2)} (só mensal)",
                  f"{fnum(V('threshold.cupom.clientes_ciclo') or 0)} clientes · aqui pesa a precisão", 1300, "fora"))
    g.append(f'<g class="z" style="--d:1700ms"><rect x="{sx(cs)}" y="62" width="{sx(0.8) - sx(cs)}" height="46" rx="6" fill="#F7D3CB"/>'
             f'<text x="{sx(cs) + 8}" y="81" class="zl">E3 · CS</text><text x="{sx(cs) + 8}" y="100" class="zs">topo {fnum(V("threshold.canais.cs.n") or 0)}</text></g>')
    # clientes reais
    cl = D.get("clientes", {}).get("lista", [])
    pos = [("C1", 0, "cupom (E1-B)", COR["sold"]), ("C2", 1, "só desafio", COR["vs"]), ("C3", 2, "silêncio: anual parado", COR["risco"])]
    ys = {1: 236, 0: 270, 2: 304}
    for nome, i, papel, cor in pos:
        if i >= len(cl):
            continue
        sc = cl[i]["score"]
        x = sx(sc)
        USADAS.add(f"clientes.lista[{i}].score")
        y = ys[i]
        marca = (f'<circle cx="{x}" cy="{base_y}" r="8" fill="#fff" stroke="{cor}" stroke-width="3"/>' if i == 2 else
                 f'<circle cx="{x}" cy="{base_y}" r="8" fill="{cor}"/>')
        g.append(f'<g class="pin" style="--d:{2100 + i * 250}ms">{marca}<line x1="{x}" x2="{x}" y1="{base_y + 9}" y2="{y + 4}" stroke="{cor}" stroke-width="1.6"/>'
                 f'<text x="{x - 10}" y="{y}" text-anchor="end" class="pl" fill="{cor}">{nome} · score {fnum(sc, 2)} → {papel}</text></g>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Régua do score com os três cortes">{"".join(g)}</svg>'
    return fig(3, "Um score, três cortes: cada canal para no ponto em que o acerto paga o erro",
               "cada faixa nasce no corte do seu canal e cresce para a direita: o desafio começa quase no zero, o WhatsApp e o CS só no topo, o cupom só a partir de t*. Os três clientes reais caem na régua; C3 tem score maior que C2 e recebe silêncio.",
               svg)


def fig_curva_cupom() -> str:
    cur = V("threshold.cupom.curva") or []
    W, Hh, ml, mr, mt, mb = 940, 380, 112, 24, 30, 62
    x0, x1, y0, y1 = 0.15, 0.6, -2000, 1200
    sx = lambda v: ml + (v - x0) / (x1 - x0) * (W - ml - mr)
    sy = lambda v: Hh - mb - (max(min(v, y1), y0) - y0) / (y1 - y0) * (Hh - mt - mb)
    pts = [(p["t"], p["lucro_brl"]) for p in cur if x0 <= p["t"] <= x1]
    d = "M" + " L".join(f"{sx(t):.1f} {sy(l):.1f}" for t, l in pts)
    lo, hi = V("threshold.cupom.faixa.lo") or 0.255, V("threshold.cupom.faixa.hi") or 0.39
    ts = V("threshold.cupom.t_operacional") or 0.3
    lt = V("threshold.cupom.lucro_no_t_star_brl") or 0
    g = [f'<rect x="{sx(lo)}" y="{mt}" width="{sx(hi) - sx(lo)}" height="{Hh - mt - mb}" fill="#FFF3CF"/>',
         f'<text x="{sx(hi) + 10}" y="{sy(-900)}" class="axs">← faixa com lucro ≥ 90% do máximo</text>',
         f'<text x="{sx(hi) + 10}" y="{sy(-900) + 19}" class="axs">({fnum(lo, 3)} a {fnum(hi, 2)}): o corte exato pesa pouco</text>']
    for v in [-2000, -1000, 0, 1000]:
        g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{sy(v)}" y2="{sy(v)}" stroke="{"#9AA6AF" if v == 0 else "#E4E9E6"}" stroke-width="{1.4 if v == 0 else 1}"/>'
                 f'<text x="{ml - 10}" y="{sy(v) + 5}" text-anchor="end" class="ax">{brl_txt(v)}</text>')
    for t in [0.2, 0.3, 0.4, 0.5, 0.6]:
        g.append(f'<text x="{sx(t)}" y="{Hh - mb + 24}" text-anchor="middle" class="ax">{fnum(t, 2)}</text>')
    g.append(f'<text x="{(ml + W - mr) / 2}" y="{Hh - 12}" text-anchor="middle" class="axt">Corte do cupom no score (t)</text>')
    g.append(f'<text transform="translate(20 {(mt + Hh - mb) / 2}) rotate(-90)" text-anchor="middle" class="axt">Lucro do cupom sobre o desafio, por ciclo</text>')
    g.append(f'<path class="draw" d="{d}" fill="none" stroke="{COR["sold"]}" stroke-width="3.2" stroke-linejoin="round"/>')
    g.append(f'<g class="pin" style="--d:1500ms"><line x1="{sx(ts)}" x2="{sx(ts)}" y1="{sy(lt)}" y2="{sy(0)}" stroke="{COR["ink"]}" stroke-width="1.8" stroke-dasharray="4 3"/>'
             f'<circle cx="{sx(ts)}" cy="{sy(lt)}" r="6.5" fill="{COR["ink"]}"/>'
             f'<text x="{sx(ts) + 10}" y="{sy(lt) - 12}" class="pl">t* = {fnum(ts, 2)} · {brl_txt(lt)} por ciclo</text></g>')
    zero = next((p["t"] for p in cur if p["lucro_brl"] >= 0), None)
    if zero is not None:
        g.append(f'<g class="pin" style="--d:1900ms"><line x1="{sx(zero)}" x2="{sx(zero)}" y1="{sy(0) - 8}" y2="{sy(0) + 8}" stroke="{COR["risco"]}" stroke-width="2.4"/>'
                 f'<text x="{sx(zero) + 10}" y="{sy(0) + 30}" class="axs">abaixo de {fnum(zero, 2)} o cupom dá prejuízo; dado a todo o mensal, '
                 f'{brl_txt(V("politica_v2.comparacao.carteira.ingenua_menos_so_estrato_brl") or 0, True)} por ciclo</text></g>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Curva de lucro do cupom por corte">{"".join(g)}</svg>'
    return fig(4, "A curva do cupom é chata no topo: o corte da fórmula (0,30) e o pico coincidem, e a faixa vizinha rende quase o mesmo",
               "a linha se desenha da esquerda para a direita, como quem sobe o corte: o lucro sai do vermelho, achata perto de 0,30 e volta a cair quando o cupom deixa gente de fora demais.",
               svg)


def fig_confusao() -> str:
    m = "threshold.matriz_confusao_t_star"
    cel = [("vp", "Sairia · recebeu cupom", "acerto do cupom"), ("fn", "Sairia · recebeu só o desafio", "falso negativo do cupom"),
           ("fp", "Ficaria · recebeu cupom", "falso positivo: cupom queimado"), ("vn", "Ficaria · recebeu só o desafio", "custo do e-mail e da fadiga")]
    vals = {c: (V(f"{m}.{c}.n"), V(f"{m}.{c}.brl_total"), V(f"{m}.{c}.brl_por_cliente")) for c, _, _ in cel}
    mx = max(abs(v[1] or 0) for v in vals.values()) or 1
    out = ['<div class="cm"><div class="cm-h"></div><div class="cm-h">Decisão: cupom (acima de t*)</div><div class="cm-h">Decisão: só desafio (abaixo de t*)</div>']
    linhas = [("Na realidade: sairia em 60 dias", ["vp", "fn"]), ("Na realidade: ficaria", ["fp", "vn"])]
    for i, (rot, cs) in enumerate(linhas):
        out.append(f'<div class="cm-r">{rot}</div>')
        for c in cs:
            n, tot, pc = vals[c]
            lab = next(x for x in cel if x[0] == c)
            w = abs(tot or 0) / mx * 100
            cor = COR["vs"] if (tot or 0) >= 0 else COR["risco"]
            out.append(f'<div class="cm-c"><div class="cm-t">{lab[1]}</div><div class="cm-n">{RN(f"{m}.{c}.n")} <small>pessoas</small></div>'
                       f'<div class="cm-v" style="color:{cor}">{RB(f"{m}.{c}.brl_total", False)} <small>no total · {RB(f"{m}.{c}.brl_por_cliente", False, 2)} por pessoa</small></div>'
                       f'<div class="cm-bar"><i style="--w:{w:.1f}%;background:{cor}"></i></div><div class="cm-s">{lab[2]}</div></div>')
    out.append("</div>")
    out.append(f'<p class="cm-sum">Soma das quatro células = {RB(m + ".soma_brl", False)} por ciclo: o lucro realizado do mensal (P1) na política, contra não fazer nada. '
               f'Base: {RT(m + ".base")}.</p>')
    return fig(5, "Matriz de confusão em reais no corte t* do cupom (dobra rotulada de 31/07, reescalada para o mensal operado)",
               "as barras crescem até o valor em reais de cada célula: o falso positivo é pequeno e vermelho (cupom queimado), e o falso negativo continua verde porque quem fica abaixo do corte ainda recebe o desafio.",
               "".join(out), cls="fig-html")


def fig_loop() -> str:
    W, Hh = 940, 430
    nseg = V("segmentos.n_segmentos") or 0
    nfas = len(V("plano_s10.segmentos.fases.ordem") or [])
    ntr = len(V("genai.pregeracao.guardrails_final") or {})
    nos = [("modelo", 120, 110, "1 · Modelo", "score + top-3 fatores", "ordena e diz QUANDO"),
           ("seg", 470, 60, "2 · Segmento × fase", f"{nseg} segmentos × {nfas} fases", "diz ONDE mora o risco"),
           ("brief", 820, 110, "3 · Briefing", "gancho, tom, o que não dizer", "vira o prompt"),
           ("msg", 690, 330, "4 · Mensagem", f"GenAI + {ntr} travas + revisão", "e-mail, push, WhatsApp, CS"),
           ("leit", 250, 330, "5 · Leitura", "holdout e E1 por segmento", "sinal, não decisão")]
    pos = {k: (x, y) for k, x, y, *_ in nos}
    g = []
    caminho = "M120 110 C 260 40, 330 50, 470 60 C 610 70, 700 60, 820 110 C 900 180, 800 300, 690 330 C 560 370, 380 370, 250 330 C 120 300, 60 200, 120 110 Z"
    g.append(f'<path id="lp" d="{caminho}" fill="none" stroke="#CFE9DF" stroke-width="16" stroke-linecap="round"/>')
    g.append(f'<path class="draw" d="{caminho}" fill="none" stroke="{COR["vital"]}" stroke-width="3" stroke-dasharray="1 0"/>')
    g.append(f'<path d="M300 290 C 450 230, 640 210, 790 152" fill="none" stroke="{COR["valor"]}" stroke-width="2.4" stroke-dasharray="6 5" class="fade" style="--d:1600ms"/>')
    g.append(f'<text x="430" y="270" class="axs fade" style="--d:1700ms" fill="{COR["valor"]}">volta ao briefing: troca o gancho que não move</text>')
    for txt, x, y, anc in [("contexto do cliente", 215, 46, "middle"), ("gancho e tom", 650, 48, "middle"), ("prompt", 884, 236, "start"),
                           ("envio e desfecho", 470, 396, "middle"), ("recalibra o score", 150, 236, "start")]:
        g.append(f'<text x="{x}" y="{y}" text-anchor="{anc}" class="axs fade" style="--d:1200ms">{txt}</text>')
    g.append(f'<circle r="9" fill="{COR["pulso"]}" class="runner"><animateMotion dur="9s" repeatCount="indefinite" rotate="auto"><mpath href="#lp"/></animateMotion></circle>')
    for k, x, y, t1, t2, t3 in nos:
        g.append(f'<g class="node"><rect x="{x - 112}" y="{y - 40}" width="224" height="82" rx="14" fill="#fff" stroke="{COR["ink"]}" stroke-width="1.6"/>'
                 f'<text x="{x}" y="{y - 14}" text-anchor="middle" class="nt">{t1}</text>'
                 f'<text x="{x}" y="{y + 8}" text-anchor="middle" class="ns">{t2}</text>'
                 f'<text x="{x}" y="{y + 28}" text-anchor="middle" class="ns2">{t3}</text></g>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Ciclo modelo, segmento, briefing, mensagem e leitura">{"".join(g)}</svg>'
    return fig(6, "O segmento fecha o circuito: entra como contexto do prompt e volta como leitura do modelo e do briefing",
               "o ponto coral percorre o caminho de um cliente: sai do score, ganha o contexto do segmento, vira briefing e mensagem e volta como leitura; a seta tracejada é a correção que a leitura faz no briefing a cada ciclo.",
               svg)


def fig_poder() -> str:
    W, Hh, ml, mr, mt, mb = 940, 360, 70, 30, 24, 60
    x0, x1 = 1, 8
    sx = lambda v: ml + (v - x0) / (x1 - x0) * (W - ml - mr)
    sy = lambda v: Hh - mb - (v - 0.5) / 0.5 * (Hh - mt - mb)
    g = []
    for v in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{sy(v)}" y2="{sy(v)}" stroke="{"#9AA6AF" if v == 0.8 else "#E4E9E6"}" stroke-width="{1.6 if v == 0.8 else 1}" {"stroke-dasharray=" + chr(34) + "6 4" + chr(34) if v == 0.8 else ""}/>'
                 f'<text x="{ml - 10}" y="{sy(v) + 5}" text-anchor="end" class="ax">{fnum(v * 100)}%</text>')
    g.append(f'<text x="{W - mr - 4}" y="{sy(0.8) + 22}" text-anchor="end" class="axs">80%: chance mínima de adotar quando o efeito existe</text>')
    for c in range(1, 9):
        g.append(f'<text x="{sx(c)}" y="{Hh - mb + 24}" text-anchor="middle" class="ax">{c}</text>')
    g.append(f'<text x="{(ml + W - mr) / 2}" y="{Hh - 12}" text-anchor="middle" class="axt">Ciclos de 60 dias acumulados no teste</text>')
    g.append(f'<text transform="translate(18 {(mt + Hh - mb) / 2}) rotate(-90)" text-anchor="middle" class="axt">P(adotar | efeito de interesse)</text>')
    series = [("e1", "E1", "cupom × desafio (mensal acima de t*)", COR["sold"]), ("e2", "E2", "WhatsApp × só e-mail", COR["valor"]),
              ("e3", "E3", "ligação do CS × só e-mail", COR["risco"]), ("holdout", "H", "holdout: política × nada", COR["ink"])]
    leg = []
    for j, (e, tag, nome, cor) in enumerate(series):
        pc = OPT(f"experimentos_v2.{e}.por_ciclo") or []
        cc = V(f"experimentos_v2.{e}.ciclos_para_concluir")
        sem = V(f"experimentos_v2.{e}.semana_conclusao")
        pad = V(f"experimentos_v2.{e}.p_adotar_na_conclusao")
        if pc:
            pts = [(p["ciclos"], p["p_adotar_se_interesse"]) for p in pc if p["ciclos"] <= x1]
            d = "M" + " L".join(f"{sx(c):.1f} {sy(v):.1f}" for c, v in pts)
            g.append(f'<path class="draw" style="--d:{j * 500}ms" d="{d}" fill="none" stroke="{cor}" stroke-width="3.2"/>')
            vv = dict(pts).get(cc, pad or 0)
        else:
            vv = pad or 0
        if cc:
            dy = {"e1": 26, "e2": 26, "e3": 24, "holdout": -12}[e]
            g.append(f'<g class="pin" style="--d:{1300 + j * 300}ms"><circle cx="{sx(cc)}" cy="{sy(vv)}" r="8" fill="{cor}"/>'
                     f'<text x="{sx(cc)}" y="{sy(vv) + dy}" text-anchor="middle" class="pl" fill="{cor}">{tag}</text></g>')
        ciclos = RN(f"experimentos_v2.{e}.ciclos_para_concluir")
        leg.append(f'<li><i style="background:{cor}"></i><div><b>{tag}</b> · {nome}<br><span>{ciclos} ciclo(s) · semana {RW(f"experimentos_v2.{e}.semana_conclusao")} · P(adotar) {RP(f"experimentos_v2.{e}.p_adotar_na_conclusao", 0)}</span></div></li>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Probabilidade de concluir cada teste por ciclo">{"".join(g)}</svg>'
    legenda = '<ul class="leg2">' + "".join(leg) + "</ul>"
    return fig(7, "Quanto tempo cada teste leva para concluir com 80% de chance (gate pré-registrado: IC80% unilateral)",
               "as curvas sobem ciclo a ciclo, porque cada ciclo soma pessoas ao teste; o ponto marcado é onde a chance de adotar um efeito real passa de 80%, e vira a data de decisão no calendário.",
               svg, legenda)


def fig_cascata() -> str:
    c = "roi_v2.ciclo"
    itens = [("Benefício incremental", V(f"{c}.beneficio_incremental_brl"), "b", f"{c}.beneficio_incremental_brl"),
             ("E-mail + push", -(V(f"{c}.custos_caixa_brl.email_push") or 0), "c", f"{c}.custos_caixa_brl.email_push"),
             ("WhatsApp (E2)", -(V(f"{c}.custos_caixa_brl.whatsapp") or 0), "c", f"{c}.custos_caixa_brl.whatsapp"),
             ("Ligação do CS (E3)", -(V(f"{c}.custos_caixa_brl.ligacao_cs") or 0), "c", f"{c}.custos_caixa_brl.ligacao_cs"),
             ("Cupons resgatados", -(V(f"{c}.custos_caixa_brl.cupom") or 0), "c", f"{c}.custos_caixa_brl.cupom"),
             ("IA (tokens + infra + reserva)", -(V(f"{c}.custos_caixa_brl.ia") or 0), "c", f"{c}.custos_caixa_brl.ia"),
             ("Lucro de caixa", V(f"{c}.lucro_caixa_ciclo_brl"), "t", f"{c}.lucro_caixa_ciclo_brl"),
             ("Fadiga [H]", -(V(f"{c}.custo_fadiga_brl") or 0), "f", f"{c}.custo_fadiga_brl"),
             ("Lucro econômico", V(f"{c}.lucro_ciclo_brl"), "t", f"{c}.lucro_ciclo_brl")]
    W, Hh, ml, mr, mt, mb = 940, 420, 64, 10, 30, 104
    n = len(itens)
    bw = (W - ml - mr) / n
    ymax = 50000
    sy = lambda v: Hh - mb - v / ymax * (Hh - mt - mb)
    g = []
    for v in [0, 10000, 20000, 30000, 40000, 50000]:
        g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{sy(v)}" y2="{sy(v)}" stroke="#E4E9E6"/><text x="{ml - 8}" y="{sy(v) + 5}" text-anchor="end" class="ax">{fnum(v / 1000)} mil</text>')
    nivel = 0.0
    for i, (lab, v, tipo, key) in enumerate(itens):
        v = v or 0
        x = ml + i * bw + bw * 0.16
        w = bw * 0.68
        if tipo == "b":
            top, bot, nivel = v, 0, v
            cor = COR["ret"]
        elif tipo == "t":
            top, bot, nivel = v, 0, v
            cor = COR["valor"]
        else:
            top, bot = nivel, nivel + v
            nivel = bot
            cor = COR["risco"] if tipo == "c" else "#D98C78"
        y1, y2 = sy(max(top, bot)), sy(min(top, bot))
        h = max(y2 - y1, 2.5)
        g.append(f'<g class="bar" style="--d:{i * 230}ms"><rect x="{x:.1f}" y="{y1:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="{cor}"/>'
                 f'<text x="{x + w / 2:.1f}" y="{y1 - 8:.1f}" text-anchor="middle" class="bv">{brl_txt(v, abs(v) >= 1000)}</text></g>')
        if i < n - 1 and tipo != "t":
            g.append(f'<line x1="{x + w:.1f}" x2="{x + bw:.1f}" y1="{sy(nivel):.1f}" y2="{sy(nivel):.1f}" stroke="#9AA6AF" stroke-dasharray="3 3"/>')
        for li, t in enumerate(wrap(lab, 11)):
            g.append(f'<text x="{x + w / 2:.1f}" y="{Hh - mb + 22 + li * 18}" text-anchor="middle" class="ax{" axb" if tipo == "t" else ""}">{esc(t)}</text>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Cascata do lucro de um ciclo">{"".join(g)}</svg>'
    return fig(8, "A conta de um ciclo de 60 dias, do benefício incremental ao lucro econômico (o mês em regime é a metade)",
               "as barras caem uma a uma, na ordem em que o dinheiro sai: os custos de canal e de IA são degraus pequenos; o maior desconto é a fadiga, uma premissa [H] que fica fora do caixa.",
               svg)


def fig_cronograma() -> str:
    c = "experimentos_v2.cronograma"
    s_ = lambda i: V(f"{c}[{i}].semana") or 0
    W, Hh, ml, mr, mt = 940, 470, 320, 16, 56
    tot = 10 + 30 * 0.25
    sx = lambda s: ml + (s if s <= 10 else 10 + (s - 10) * 0.25) / tot * (W - ml - mr)
    linhas = [
        ("Preparar sorteio, SRM e briefing", -1, s_(0), COR["neutro"]),
        ("Metade A · ciclo 1", s_(0), s_(2), COR["vital"]),
        ("Ligações do CS (E3)", s_(0), s_(1), COR["risco"]),
        ("Guardrails diários", s_(0), s_(4) + 0.3, "#B9C3CB"),
        ("Metade B · ciclo 1 + resgate do cupom", s_(2), s_(3), COR["vital"]),
        ("Metade A · ciclo 2", s_(3), 10, COR["vital"]),
        ("Gate de segurança", s_(4), s_(4) + 0.45, COR["pulso"]),
    ]
    g = [f'<rect x="{sx(0)}" y="{mt - 34}" width="{sx(10) - sx(0)}" height="{Hh - mt - 20}" fill="#F3FBF7"/>',
         f'<text x="{sx(0) + 6}" y="{mt - 14}" class="axs">as 10 semanas do pedido</text>']
    for s in range(0, 11, 2):
        g.append(f'<line x1="{sx(s)}" x2="{sx(s)}" y1="{mt - 4}" y2="{Hh - 44}" stroke="#E4E9E6"/><text x="{sx(s)}" y="{Hh - 22}" text-anchor="middle" class="ax">S{s}</text>')
    for i in (5, 6, 7):
        s = s_(i)
        g.append(f'<line x1="{sx(s)}" x2="{sx(s)}" y1="{mt - 4}" y2="{Hh - 44}" stroke="#D5DCD8" stroke-dasharray="3 3"/><text x="{sx(s)}" y="{Hh - 22}" text-anchor="middle" class="ax">S{fnum(round(s))}</text>')
    g.append(f'<text x="{sx(10) + 8}" y="{mt - 14}" class="axs">depois (comprimido)</text>')
    rowh = 38
    for i, (lab, a, b, cor) in enumerate(linhas):
        y = mt + 6 + i * rowh
        g.append(f'<text x="{ml - 40}" y="{y + 18}" text-anchor="end" class="gl">{esc(lab)}</text>')
        x0 = sx(a) if a >= 0 else sx(0) - 30
        g.append(f'<g class="gbar" style="--d:{i * 180}ms"><rect x="{x0:.1f}" y="{y}" width="{max(sx(b) - x0, 10):.1f}" height="24" rx="6" fill="{cor}"/></g>')
    y = mt + 6 + len(linhas) * rowh + 10
    g.append(f'<text x="{ml - 40}" y="{y + 18}" text-anchor="end" class="gl" font-weight="700">Decisões de valor</text>')
    marcos = [(s_(5), "Holdout + E3 + E4", COR["ink"], "end", 6), (s_(6), "E2 + E1 interino", COR["valor"], "middle", 50),
              (s_(7), "E1 decide", COR["sold"], "end", 6)]
    for j, (s, lab, cor, anc, dy) in enumerate(marcos):
        x = sx(s)
        tx = x - 14 if anc == "end" else x
        g.append(f'<g class="pin" style="--d:{1500 + j * 300}ms"><path d="M{x} {y} l10 12 l-10 12 l-10 -12 Z" fill="{cor}"/>'
                 f'<text x="{tx}" y="{y + 12 + dy}" text-anchor="{anc}" class="pl" fill="{cor}">{esc(lab)}</text></g>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Cronograma das 10 semanas e das decisões">{"".join(g)}</svg>'
    return fig(9, "Cronograma real na cadência de 60 dias: dez semanas de operação e três datas de decisão já marcadas",
               "as barras avançam na ordem do calendário: nas 10 semanas a operação roda e só a segurança é lida; os losangos depois da S10 são as decisões de valor, quando os dados existem.",
               svg)


# ----------------------------------------------------------------------------------------------------------------
# 3. Conteúdo (texto escrito pelo grupo; números por chave)
# ----------------------------------------------------------------------------------------------------------------
SECOES: list[tuple[str, str, str]] = []   # (id, rótulo curto, html)


def secao(sid: str, num: str, curto: str, eyebrow: str, titulo: str, edai: str, corpo: str, pag: int, fontes_: str) -> None:
    h = (f'<section class="sheet" id="{sid}"><div class="pg">p. {pag}</div>'
         f'<div class="eyebrow">{num} · {eyebrow}</div><h2>{titulo}</h2>'
         f'<p class="edai"><b>E daí?</b> {edai}</p>{corpo}{fontes_}</section>')
    SECOES.append((sid, f"{num} · {curto}", h))


def capa() -> str:
    logo = LOGO.read_text(encoding="utf-8")
    logo = re.sub(r"<metadata>.*?</metadata>", "", logo, flags=re.S)
    logo = re.sub(r"<\?xml.*?\?>", "", logo)
    r = "roi_v2.sensibilidade_v2"
    c = "experimentos_v2.cronograma"
    fim = V(f"{c}[7].semana") or 40
    marcos = [(0, "largada", "S0"), (V(f"{c}[4].semana"), "gate de segurança", None), (V(f"{c}[5].semana"), "holdout e CS", None),
              (V(f"{c}[6].semana"), "WhatsApp", None), (fim, "cupom", None)]
    mk = []
    for j, (sem, lab, _) in enumerate(marcos):
        if sem is None:
            continue
        up = j % 2 == 1
        mk.append(f'<g class="cvm" data-f="{sem / fim:.4f}" data-up="{1 if up else 0}"><circle r="7" fill="#0D1B2A" stroke="#FFC83D" stroke-width="3"/>'
                  f'<text class="cvt" text-anchor="middle" y="{-20 if up else 34}">S{fnum(round(sem))} · {lab}</text></g>')
    rota = ('<svg class="cv-rota" viewBox="0 0 900 140" aria-label="O plano como rota: da largada à decisão do cupom">'
            '<path id="cvpath" class="draw" d="M70 80 C 200 80, 240 40, 360 50 S 560 100, 680 80 S 800 50, 830 60" fill="none" stroke="#00C389" stroke-width="10" stroke-linecap="round"/>'
            + "".join(mk) + '</svg>')
    return f"""
<header class="cover" id="capa">
  <div class="cv-logo">{logo}</div>
  <div class="cv-eyebrow">Plano de Intervenção de Risco (Churn) · Trilha de Negócios · Entrega final S10</div>
  <h1>Quem recebe o quê, quando, e como medimos</h1>
  <p class="cv-sub">O “como” da recomendação ao Conselho: segmentos vindos do modelo, playbook por segmento com drivers testáveis, experimentos com poder declarado e o ROI da campanha de retenção.</p>
  {rota}
  <div class="cv-meta">
    <div><b>Grupo 12</b> · Felipe Cordeiro, Luca Gatti, João Henrique Leão, Allan Serapião</div>
    <div>MBA em IA e Dados · Inteli · dezembro de 2026 · carteira de 30/09/2026, {RN("politica_v2.carteira.resumo.n")} pagantes</div>
  </div>
  <div class="cv-map">
    <div><b>Board Deck</b><span>decide: tese, pedido, riscos</span></div>
    <div class="on"><b>Este Plano</b><span>executa: playbook, testes, governança</span></div>
    <div><b>Excel de ROI</b><span>faz a conta, com fórmulas</span></div>
  </div>
  <p class="cv-ver">Versão dos números: enunciado + dados entregues (CAC de {RB(r + ".kpi_cac_base")}; CRM de {RB("roi_v2.orcamento.orcamento_mes_brl")} por mês). Com a régua do “case v2” da Aula 7 (LTV de {RB(r + ".ltv_v2_brl")}, CAC de {RB(r + ".kpi_cac_v2")}), o corte do cupom iria a {RD(r + ".t_star_v2")}, dentro da faixa: a decisão não muda. Passe o mouse sobre qualquer número para ver a chave de origem no <code>results.json</code>.</p>
</header>"""


def s1():
    r = "politica_v2.carteira.resumo"
    tiles = [
        (RN("threshold.cobertura.clientes_ciclo"), "clientes por ciclo recebem o desafio grátis", f"{RP('threshold.cobertura.pct_ativos')} dos ativos · e-mail no dia 0, push no dia 3"),
        (RN("threshold.cupom.clientes_ciclo"), f"acima de t* = {RD('threshold.cupom.t_operacional')} entram no teste do cupom",f"{RN(r + '.cupons')} recebem o cupom; os demais, o desafio (E1, 50/50)"),
        (RN("politica_v2.quem_fica_de_fora.nao_perturbe_P2_parado"), "anuais parados ficam em silêncio", "o contato faz esse grupo sair mais, não menos"),
        (RB("roi_v2.regime.lucro_mes_brl", True), "de lucro econômico por mês em regime", f"ROI de {RX('roi_v2.regime.roi_lucro_sobre_custo_total')} sobre o custo total"),
        (RB("roi_v2.ciclo.custo_por_retido_caixa_brl", False, 2), "de custo de caixa por cliente retido", f"contra CAC de {RB('roi_v2.sensibilidade_v2.kpi_cac_base')} para repor quem sai"),
    ]
    th = "".join(f'<div class="tile"><div class="tn">{a}</div><div class="tl">{b}</div><div class="ts">{c}</div></div>' for a, b, c in tiles)
    corpo = f"""
<div class="tiles">{th}</div>
<div class="grid2">
 <div class="box ask"><h3>O que o Conselho aprova (Board Deck, slide 4)</h3>
  <p>Operar a política por <b>10 semanas</b>, com reserva de até {RB("roi_v2.orcamento.reservado_mes_brl")} por mês ({RP("roi_v2.orcamento.fracao_reservada_mes")} do CRM de {RB("roi_v2.orcamento.orcamento_mes_brl")}; custo esperado {RB("roi_v2.orcamento.esperado_mes_brl")}, já com IA), <b>holdout permanente de 10%</b> e o <b>silêncio deliberado</b> para os anuais parados. Na semana 10 há só um gate de segurança; a primeira leitura de valor vem na semana {RW("experimentos_v2.holdout.semana_conclusao")}.</p></div>
 <div class="box honest"><h3>Onde está o valor, sem exagero</h3>
  <p>A <b>regra econômica</b> (estrato da campanha + break-even do cupom) evita {der(lambda v: -v, ["politica_v2.comparacao.carteira.ingenua_menos_so_estrato_brl"], lambda v: brl_txt(v, True))} por ciclo contra dar cupom a todo o mensal. O <b>score</b> soma {RB("politica_v2.onde_o_modelo_paga.cupom.delta_brl", False)} por ciclo ao escolher quem recebe o cupom (IC90 {RIC("politica_v2.onde_o_modelo_paga.cupom.ic90", "brl")}: pode ser zero) e vale até {RB("politica_v2.onde_o_modelo_paga.canal_escasso.delta_brl", True)} se o E2 ou o E3 provarem que um canal escasso funciona. O plano devolve {RP("roi_v2.dimensionamento.pct_churn_devolvido_60d")} do churn da janela: é alavanca, não solução.</p></div>
</div>
{fig_waffle()}
<p class="prose">A regra é uma só para todo cliente, uma vez a cada 60 dias, e roda metade da carteira por mês. Cada número desta página reaparece adiante com o seu “como”: os segmentos na seção 2, a conversa de cada um na 3, os cortes na 4, a mensagem na 5, os testes na 6, a conta na 7, os controles na 8 e o calendário na 9. A tese e a objeção ficam no Board Deck; a conta com fórmulas, no Excel.</p>"""
    secao("s1", "1", "Sumário executivo", "SUMÁRIO EXECUTIVO",
          f"O plano opera a recomendação com {RP('roi_v2.orcamento.fracao_esperada_mes', 0)} do CRM: desafio para quase todos, cupom só no topo do mensal e silêncio para quem o contato acorda",
          f"Cada cliente recebe uma decisão por ciclo, e o que ainda não sabemos (se o cupom, o WhatsApp e o CS pagam) quatro testes respondem nas semanas {RW('experimentos_v2.e3.semana_conclusao')}, {RW('experimentos_v2.e2.semana_conclusao')} e {RW('experimentos_v2.e1.semana_conclusao')}. Pedimos para gastar o CRM de outro jeito, não dinheiro novo.",
          corpo, 1, fonte("results.json → politica_v2.carteira.resumo, threshold.cobertura/cupom, roi_v2.regime/ciclo/orcamento/dimensionamento, politica_v2.comparacao e onde_o_modelo_paga",
                          "notebook 17_politica_v2", "conta completa: Vitaliza_S10_Modelo_ROI.xlsx (abas Capa e P&L)"))


SEGS = ["perdendo", "corrida_prova", "corrida_longa", "pedal", "corrida_10k", "caminhada", "corrida_5k", "estudio", "forca", "companhia", "pausa"]


def quadrante_de(sid):
    s = D["segmentos"]["lista"][seg_idx(sid)]
    media = D["segmentos"]["valor_em_risco_total_brl"] / D["segmentos"]["n_segmentos"]
    alto_r, alto_v = s["lift"] >= 1, s["valor_em_risco_brl"] >= media
    return ("Priorizar" if alto_r and alto_v else "Proteger" if alto_v else "Monitorar" if alto_r else "Manter")


DECISAO = {"perdendo": "Intervir já", "corrida_prova": "Intervir já", "corrida_longa": "Intervir", "pedal": "Intervir",
           "corrida_10k": "Intervir", "caminhada": "Intervir", "corrida_5k": "Intervir", "estudio": "Intervir barato, vigiar fadiga",
           "forca": "Intervir barato, vigiar fadiga", "companhia": "Monitorar: desafio em grupo, sem desconto",
           "pausa": "Silêncio nos parados; deixar ir no R"}


def s2():
    linhas = []
    for sid in SEGS:
        q = quadrante_de(sid)
        s_ = D["segmentos"]["lista"][seg_idx(sid)]
        pers = f"<br><small>persona {RT(SK(sid, 'nivel1'))}</small>" if s_["nivel1"] != s_["segmento"] else ""
        linhas.append(f"<tr><td><b>{RT(SK(sid, 'segmento'))}</b>{pers}</td>"
                      f"<td class='r'>{RN(SK(sid, 'n'))}<br><small>{RP(SK(sid, 'pct_base'))}</small></td>"
                      f"<td class='r'>{RP(SK(sid, 'p_P1'))}</td><td class='r'>{RP(SK(sid, 'p_P2'))}</td><td class='r'>{RX(SK(sid, 'lift'), 2)}</td>"
                      f"<td class='r'>{RN(SK(sid, 'n_R'))}</td><td class='r'>{RB(SK(sid, 'valor_em_risco_brl'), False)}</td>"
                      f"<td><span class='q q-{q.lower()}'>{q}</span></td><td class='dec'>{DECISAO[sid]}</td></tr>")
    fases = []
    for f in ["Chegando (até 6 meses)", "Firmando (6 a 24 meses)", "Veterano (2 anos ou mais)"]:
        b = f"plano_s10.segmentos.fases.por_fase.{f}"
        fases.append(f"<tr><td><b>{RT(b + '.nome')}</b> <small>({RT(b + '.faixa_meses')})</small></td><td class='r'>{RN(b + '.n')}</td>"
                     f"<td class='r'>{RP(b + '.pct_base')}</td><td class='r'>{RP(b + '.p_P1')}</td><td class='r'>{RP(b + '.p_P2')}</td>"
                     f"<td class='r'>{RP(b + '.pct_top_300', 0)}</td><td>{RT(b + '.gancho')}</td></tr>")
    pf = "politica_v2.carteira.resumo.por_fila_acao"
    corpo = f"""
<div class="box crit"><h3>Critério de valor (declarado)</h3>
<p><b>Valor em risco</b> de um segmento = soma, cliente a cliente, de <i>risco previsto pelo modelo × valor de reter</i>. O valor de reter é a fração φ {H()} do LTV de 12 meses, líquido da taxa da loja e do custo de servir: {RB("threshold.valor_reter.P1_mix_brl", False, 2)} no mensal e {RB("threshold.valor_reter.P2_mix_brl", False, 2)} no anual (φ = {RD("threshold.valor_reter.phi", 1)}). Na base, o valor em risco soma {RB("segmentos.valor_em_risco_total_brl", True)}. Idade e gênero não entram no valor nem no gatilho.</p></div>
{fig_quadrante()}
<table class="t"><thead><tr><th>Segmento</th><th class='r'>Pagantes<br>(% base)</th><th class='r'>Risco<br>mensal</th><th class='r'>Risco<br>anual</th><th class='r'>Lift</th><th class='r'>Renov.<br>desligada</th><th class='r'>Valor<br>em risco</th><th>Quadrante</th><th>Decisão</th></tr></thead><tbody>{"".join(linhas)}</tbody></table>
<p class="note">Os 11 segmentos vêm do modelo e da segmentação v3 (persona → modalidade → distância), feita a pedido do professor para que persona e risco conversem. Risco = probabilidade calibrada de sair em 60 dias, média do grupo; lift = risco do segmento ÷ risco médio do seu público. Faixa “alta” (lift ≥ {RD("segmentos.regras.faixa_alto_lift")}): {RL("segmentos.faixas.alto.segmentos")} somam {RP("segmentos.faixas.alto.pct_base")} da base e {RP("segmentos.faixas.alto.pct_valor_em_risco")} do valor em risco.</p>
<div class="grid2 g-s2">
 <div><h3>Três públicos decidem a oferta</h3>
 <table class="t sm"><thead><tr><th>Público</th><th>Quem é</th><th class='r'>Contatados</th><th class='r'>Holdout</th><th class='r'>Fora</th></tr></thead><tbody>
 <tr><td><b>P1</b></td><td>mensal ativo</td><td class='r'>{RN(pf + ".P1 | contatar")}</td><td class='r'>{RN(pf + ".P1 | holdout")}</td><td class='r'>{RN(pf + ".P1 | não contatar")}</td></tr>
 <tr><td><b>P2</b></td><td>anual com renovação ligada e uso</td><td class='r'>{RN(pf + ".P2 | contatar")}</td><td class='r'>{RN(pf + ".P2 | holdout")}</td><td class='r'>{RN(pf + ".P2 | não contatar")}</td></tr>
 <tr><td><b>Parado</b></td><td>anual sem treino há 2 meses</td><td class='r'>{RN("plano_s10.fila.quieto.contatados")}</td><td class='r'>{RN(pf + ".deixar quieto | holdout")}</td><td class='r'>{RN(pf + ".deixar quieto | deixar quieto")}</td></tr>
 <tr><td><b>R</b></td><td>anual com renovação já desligada</td><td class='r'>{RN(pf + ".R | contatar")}</td><td class='r'>{RN(pf + ".R | holdout")}</td><td class='r'>{RN(pf + ".R | deixar ir")}</td></tr>
 </tbody></table>
 <p class="note">A oferta segue o público porque foi o público que reagiu diferente em agosto: desafio −{RPP("campanha.mensal_desafio.efeito")} no mensal, −{RPP("campanha.anual_ligado_ativo_desafio.efeito")} no anual ativo e <b>+{RPP("campanha.anual_ligado_parado_qualquer.efeito")}</b> no anual parado.</p></div>
 <div><h3>Tempo de casa é o segundo eixo</h3>
 <table class="t sm"><thead><tr><th>Fase</th><th class='r'>n</th><th class='r'>% base</th><th class='r'>P1</th><th class='r'>P2</th><th class='r'>% do topo 300</th><th>Gancho</th></tr></thead><tbody>{"".join(fases)}</tbody></table>
 <p class="note">Quem chegou há até 6 meses concentra o topo da fila: o calendário é o fator nº 1 do modelo. A fase muda o tom e o gancho, nunca a oferta.</p></div>
</div>"""
    secao("s2", "2", "Quem é alvo", "QUEM É ALVO",
          f"O alvo vem do modelo: {der(len, ['segmentos.faixas.alto.segmentos'], lambda v: fnum(v))} segmentos concentram o risco, mas o valor em risco está espalhado pela base, por isso a ação barata cobre quase todos",
          "O risco previsto diz onde agir com mais força; o valor em risco mora sobretudo nos grupos grandes (Estúdio, Corredor de 10 km). A oferta não segue a persona: segue o público, o score e a reação medida em agosto. A persona e o segmento escolhem a conversa.",
          corpo, 2, fonte("results.json → segmentos.lista, segmentos.faixas, segmentos.valor_em_risco_total_brl, threshold.valor_reter, plano_s10.segmentos.fases, politica_v2.carteira.resumo.por_fila_acao, campanha.*",
                          "notebooks 16_segmentos_risco e 17_politica_v2"))


# Drivers [H]: afirmação · métrica · refuta se (o Plano é o dono desta explicação)
DRIVERS = {
    "perdendo": ("Quebra de rotina (lesão, viagem, fim de ciclo) tira o motivo de pagar; sem retomada em 2 a 3 semanas, a pessoa sai.",
                 "tendência de treino (último mês × média) e retomada de 2 treinos em 14 dias após o contato",
                 "o tratado não sai menos que o holdout do segmento e quem retoma 2 treinos sai tanto quanto quem não retoma"),
    "corrida_prova": ("Passada a prova, some o motivo para pagar.",
                      "saída em 60 dias de quem teve o evento-alvo há até 90 dias × quem tem prova por vir",
                      "no holdout, quem já passou da prova não sai mais do que quem tem prova por vir (IC95% inclui zero)"),
    "corrida_longa": ("Quer evolução e métrica; compara com apps de corrida dedicados.",
                      "renovação nos 60 dias após o pico de volume; adesão ao longão guiado",
                      "quem completa o desafio de volume sai tanto quanto quem não completa, dentro do braço tratado"),
    "pedal": ("Sazonalidade: o uso cai fora da temporada e o app compete com o ciclocomputador.",
              "uso e saída por mês do ano (2025) contra os demais segmentos",
              "a saída do ciclista não varia com a estação mais do que a dos outros segmentos"),
    "corrida_10k": ("Platô: corre sempre o mesmo, perde a novidade e fica sensível a preço no mensal.",
                    "variação de ritmo e volume em 3 meses; resposta ao cupom no E1 (maior n do teste)",
                    "quem evolui sai tanto quanto quem está em platô, e o E1 aqui não difere do E1 geral"),
    "caminhada": ("Valor percebido baixo: para caminhar, um app gratuito parece bastar.",
                  "uso de recursos pagos (vídeo, plano) nos 60 dias",
                  "quem usa recurso pago sai tanto quanto quem não usa"),
    "corrida_5k": ("Hábito frágil: poucas sessões por semana, fácil de trocar por outra rotina.",
                   "sessões por semana nas 4 semanas após o contato",
                   "aumentar as sessões não reduz a saída (tratados que sobem de patamar × os que não sobem)"),
    "estudio": ("Conteúdo e novidade: a mudança de catálogo de abr/26 (funcional → HIIT) coincide com a alta do risco.",
                "saída antes × depois de abr/26 contra os outros segmentos (diferença em diferenças)",
                "a diferença em diferenças é zero, com IC"),
    "forca": ("Conteúdo repetido: sai quando a biblioteca de treinos se repete.",
              "saída antes × depois de um ciclo novo de treinos; repetição de vídeos nos 60 dias",
              "a saída não muda depois do lançamento do ciclo novo (diferença em diferenças ≈ 0)"),
    "companhia": ("Rede: fica enquanto o grupo fica; o risco é o grupo migrar junto.",
                  "saída de um parceiro de treino nos 30 dias anteriores",
                  "a saída do parceiro não eleva a saída da pessoa"),
    "pausa": ("Esquecimento: paga sem usar, e qualquer mensagem lembra a cobrança.",
              "desligamento da renovação depois do contato (medido em agosto)",
              "os 60 parados do holdout desligam tanto quanto os contatados de agosto: o efeito era sazonal e o silêncio pode ser revisto"),
}
MSG = {
    "perdendo": ("Leve, sem cobrança, sem citar ausência", "“Bora fechar a semana com dois treinos curtos, no seu ritmo?”"),
    "corrida_prova": ("Parceria de treinador: reconhecer a preparação e propor o ciclo seguinte", "“A prova passou, o preparo ficou. Qual é a próxima meta?”"),
    "corrida_longa": ("Técnico e direto: números do próprio treino", "“Seu volume pede o próximo degrau: o longão guiado desta semana.”"),
    "pedal": ("Rota e quilômetros, sem tom de academia", "“Rotas do fim de semana prontas: bora somar quilômetros no desafio do mês?”"),
    "corrida_10k": ("Parceria: reconhecer a constância e propor o próximo passo", "“Quatro semanas para baixar o seu tempo nos 10 km. Bora?”"),
    "caminhada": ("Acolhedor e simples: celebrar a sequência de dias", "“Sua sequência de caminhadas merece uma meta nova: dias seguidos, no seu passo.”"),
    "corrida_5k": ("Leve e encorajador, sem cobrar desempenho", "“Três corridas curtas por semana, durante um mês. Topa?”"),
    "estudio": ("Leve e prático: aula curta, resultado da semana", "“Série nova no app: aulas curtas para fechar a semana em casa.”"),
    "forca": ("Objetivo: o que há de novo e quanto tempo leva", "“Ciclo novo de força, seis semanas, direto no app.”"),
    "companhia": ("Social: convite para fazer junto", "“Desafio em dupla: chame alguém e bora treinar junto nesta semana.”"),
    "pausa": ("Só quando a regra libera o contato (P1 e P2 ativos)", "Anual parado: nenhuma mensagem. Não existe mensagem-tipo para quem não deve ser acordado."),
}


def gancho(sid: str) -> str:
    """Gancho do segmento (segmentos.lista); em Em pausa o texto de origem ainda cita o desenho v1 do R, então vale a regra v2."""
    if sid == "pausa":
        return "Nenhum para o anual parado (silêncio). Os ativos do segmento recebem o desafio padrão, com recomeço de 10 a 15 minutos."
    return RT(SK(sid, "gancho"))


def card(sid: str) -> str:
    q = quadrante_de(sid)
    af, met, ref = DRIVERS[sid]
    tom, ex = MSG[sid]
    p = f"plano_s10.segmentos.por_id.{sid}"
    fora = [f"holdout {RN(p + '.holdout')}"]
    if (V(SK(sid, "nao_perturbe")) or 0) > 0:
        fora.append(f"silêncio {RN(SK(sid, 'nao_perturbe'))}")
    extra = ""
    if sid == "perdendo":
        o = "politica_v2.oferta_pausa_lesao"
        extra = (f'<div class="opt">{H()} <b>Opção para o caso lesão, não testada:</b> pausa de até 60 dias. Alcança {RN(o + ".n_ciclo")} clientes por ciclo; '
                 f'só se paga se ao menos {RP(o + ".retorno_break_even", 0)} de quem sairia voltar. Só por consentimento (dado de saúde, LGPD art. 11), nunca citada na mensagem, fora do score e do ROI.</div>')
    if sid == "pausa":
        extra = (f'<div class="opt"><b>Regra operacional do “parado”:</b> anual com renovação ligada e zero atividade em todas as origens nos 2 meses antes do corte. '
                 f'São {RN("politica_v2.quem_fica_de_fora.nao_perturbe_P2_parado")} em silêncio e {RN("politica_v2.carteira.resumo.por_fila_acao.deixar quieto | holdout")} no holdout, que testa o próprio silêncio.</div>')
    top = V(f"plano_s10.segmentos.topo_fila.300.por_segmento.{sid}")
    topt = f" · {RP(f'plano_s10.segmentos.topo_fila.300.por_segmento.{sid}', 0)} do topo 300" if top is not None else ""
    return f"""
<article class="card c-{q.lower()}" id="seg-{sid}">
 <header><h3>{RT(SK(sid, 'segmento'))}</h3><span class="q q-{q.lower()}">{q}</span></header>
 <p class="who">{RT(SK(sid, 'quem'))}</p>
 <p class="nums">{RN(SK(sid, 'n'))} pagantes · risco {RP(SK(sid, 'p_P1'))} no mensal e {RP(SK(sid, 'p_P2'))} no anual · {RB(SK(sid, 'valor_em_risco_brl'), True)} em risco{topt}</p>
 <dl>
  <dt>Driver {H()}</dt><dd>{af}</dd>
  <dt>Métrica</dt><dd>{met}</dd>
  <dt>Refuta se</dt><dd>{ref}</dd>
  <dt>Gancho</dt><dd>{gancho(sid)}</dd>
  <dt>Tom</dt><dd>{tom}. {ex}</dd>
  <dt>Fica de fora</dt><dd>{" · ".join(fora)}</dd>
 </dl>{extra}
</article>"""


def s3():
    mestra = []
    for sid in SEGS:
        q = quadrante_de(sid)
        p_ = f"plano_s10.segmentos.por_id.{sid}"
        fora = f"holdout {RN(p_ + '.holdout')}" + (f" · silêncio {RN(SK(sid, 'nao_perturbe'))}" if (V(SK(sid, 'nao_perturbe')) or 0) > 0 else "")
        mestra.append(f"<tr><td><a href='#seg-{sid}'><b>{RT(SK(sid, 'segmento'))}</b></a></td><td><span class='q q-{q.lower()}'>{q}</span></td><td>{gancho(sid)}</td>"
                      f"<td>{fora}</td><td>{DECISAO[sid]}</td></tr>")
    mestra.append(f"<tr><td><a href='#seg-R'><b>R · renovação desligada</b></a></td><td><span class='q q-manter'>Testar</span></td><td>e-mail de religamento (E4) no R ativo</td><td>controle do E4 {RN('politica_v2.carteira.resumo.e4.E4-controle')} · parados {RN('politica_v2.quem_fica_de_fora.R_parado_deixar_ir')}</td><td>Testar no ativo; deixar ir o parado</td></tr>")
    cards = "".join(card(s) for s in SEGS)
    rq = "politica_v2.quem_fica_de_fora.R_evidencia"
    corpo = f"""
<div class="box rule"><h3>Regra comum a todos os cartões (a oferta não muda por segmento)</h3>
<ul>
 <li><b>Cobertura:</b> P1 e P2 ativos com risco acima do break-even ({RP("threshold.cobertura.p_star_P1")} no mensal, {RP("threshold.cobertura.p_star_P2")} no anual) recebem o <b>desafio do mês</b> com o gancho do segmento: e-mail no dia 0 e 1 push no dia 3, uma vez a cada 60 dias (push no máximo {RN("politica_v2.carteira.resumo.push_max_por_cliente")} por semana).</li>
 <li><b>Acima de t* = {RD("threshold.cupom.t_operacional")} (só mensal):</b> E1, sorteio 50/50 entre cupom de 30% por 3 meses e desafio; cupom no máximo uma vez a cada 12 meses.</li>
 <li><b>Topo da fila:</b> os {RN("threshold.canais.cs.n")} primeiros entram no E3 (ligação do CS × só e-mail); os {RN("threshold.canais.whatsapp.n")} seguintes, no E2 (WhatsApp × só e-mail). Teto do enunciado é limite, não meta.</li>
 <li><b>Fica de fora em todo segmento:</b> holdout de 10% sorteado por hash; quem está abaixo do break-even; anuais parados.</li>
</ul></div>
<table class="t"><thead><tr><th>Segmento (link para o cartão)</th><th>Quadrante</th><th>Gancho do desafio (cobertura)</th><th>Fica de fora</th><th>Decisão</th></tr></thead><tbody>{"".join(mestra)}</tbody></table>
<h3 class="sub">Um cartão por segmento: driver testável, conversa e quem fica de fora</h3>
<p class="prose">Cada driver é uma afirmação que pode ser derrubada. A métrica diz o que olhar; o “refuta se” diz o que nos faria trocar o gancho. A leitura por segmento é <b>sinal</b>, não decisão: o n por segmento não tem poder para concluir sozinho, e a decisão continua no holdout e no E1 (seção 6). As frases de tom são ilustrativas; a mensagem real é escrita pela IA com os números da própria pessoa (seção 5).</p>
<div class="cards">{cards}
<article class="card c-r" id="seg-R">
 <header><h3>R · renovação desligada</h3><span class="q q-manter">Testar / deixar ir</span></header>
 <p class="who">Anual que já desligou a renovação; a loja avisa depois, e a saída acontece no fim do ciclo.</p>
 <p class="nums">{RN("politica_v2.carteira.resumo.e4.E4-e-mail")} recebem o e-mail (E4) · {RN("politica_v2.carteira.resumo.e4.E4-controle")} no controle · {RN("politica_v2.quem_fica_de_fora.R_parado_deixar_ir")} parados: deixar ir</p>
 <dl>
  <dt>Driver {H()}</dt><dd>A decisão já foi tomada; um contato barato não reverte.</dd>
  <dt>Métrica</dt><dd>religamento em 60 dias; descadastro do e-mail (mede a fadiga)</dd>
  <dt>Evidência</dt><dd>em agosto, {RPP(rq + ".efeito_religamento_email_agosto", 2, True)} {RIC(rq + ".ic", "pp")}, abaixo do break-even de {RPP(rq + ".break_even_com_fadiga", 2)} com fadiga {H()}</dd>
  <dt>Refuta se</dt><dd>o E4 passa do break-even com IC80% unilateral acima de zero: aí o R ativo entra na cobertura</dd>
  <dt>Tom</dt><dd>convite para seguir no plano; nunca citar renovação, desligamento nem cancelamento</dd>
 </dl>
</article>
</div>"""
    secao("s3", "3", "Playbook por segmento", "PLAYBOOK POR SEGMENTO",
          "Uma regra de oferta para todos; o segmento muda o gancho, o tom e o que medir, e cada driver vem com o critério que o derruba",
          "O playbook não cria onze promoções, cria onze conversas sobre o mesmo desafio. O cupom só entra acima de t*, qualquer que seja o segmento, porque o efeito do cupom foi medido por público e não por segmento. Os drivers são hipóteses: cada uma tem métrica e regra de refutação.",
          corpo, 3, fonte("results.json → segmentos.lista (quem, gancho, n, risco, valor), plano_s10.segmentos.por_id.*.holdout e topo_fila, threshold.cobertura/cupom/canais, politica_v2.oferta_pausa_lesao e quem_fica_de_fora",
                          "notebooks 16 e 17; briefing em src/vitaliza/mensagens.py e segmentos.py"))


def s4():
    tc = "threshold.tabela_cortes"
    rows = []
    for i in [0, 1, 3, 4, 5, 6, 7, 8, 10, 9]:
        b = f"{tc}[{i}]"
        lucro = RB(b + ".lucro_esperado_brl", False) if OPT(b + ".lucro_esperado_brl") is not None else "<i>teste</i>"
        pfn = RB(b + ".perda_fn_liquida_brl", False) if OPT(b + ".perda_fn_liquida_brl") is not None else "—"
        destaque = " class='hl'" if i == 5 else ""
        rows.append(f"<tr{destaque}><td>{RT(b + '.corte')}</td><td class='r'>{RN(b + '.clientes_ciclo')}</td><td class='r'>{RP(b + '.pct_ativos')}</td>"
                    f"<td class='r'>{RP(b + '.precisao')}</td><td class='r'>{RP(b + '.recall', 0)}</td><td class='r'>{RB(b + '.custo_brl', False)}</td>"
                    f"<td class='r'>{pfn}</td><td class='r'>{lucro}</td></tr>")
    pay = "payoff.criterios"
    crit = [("Maximin (pessimista)", "maximin"), ("Laplace (estados equiprováveis)", "laplace"), ("Maximax (otimista)", "maximax"), ("Minimax regret", "minimax_regret")]
    prow = "".join(f"<tr><td>{a}</td><td class='r'><b>{RD(pay + '.' + k + '.escolha')}</b></td><td class='r'>{RB(pay + '.' + k + '.valor', False)}</td>"
                   f"<td>{_fmt('payoff.com_sem_cupom.escolha.' + k, lambda v: fnum(v, 2) if isinstance(v, (int, float)) else esc(v))}</td></tr>" for a, k in crit)
    cl = "clientes.lista"
    def cli(i, cor):
        b = f"{cl}[{i}]"
        fat = "; ".join(f"{esc(f['fator'])}" for f in (V(b + '.top3_shap') or []))
        sens = ""
        if OPT(b + ".fatores_sensiveis"):
            sens = f"<br><span class='warn'>fator sensível: {RL(b + '.fatores_sensiveis')}. Fica no score, nunca no texto.</span>"
        return (f"<tr><td><b style='color:{cor}'>C{i + 1}</b> <code>{RT(b + '.user_id')}</code><br><small>{RT(b + '.plano')} · {RT(b + '.segmento')} · {RT(b + '.fase')}</small></td>"
                f"<td class='r'>{RD(b + '.score')}<br><small>percentil {RP(b + '.percentil_publico', 1)}</small></td><td>{fat}{sens}</td>"
                f"<td><b>{RT(b + '.papel')}</b><br><small>{RT(b + '.motivo')}</small></td></tr>")
    corpo = f"""
{fig_regua()}
<div class="quote"><span class="ql2">A frase do trade-off (do grupo)</span>{RT("threshold.frase_precisao_recall")}</div>
<table class="t"><thead><tr><th>Corte (um ciclo, fora do holdout)</th><th class='r'>Clientes</th><th class='r'>% ativos</th><th class='r'>Precisão</th><th class='r'>Recall</th><th class='r'>Custo</th><th class='r'>Perda por FN líquida</th><th class='r'>Lucro esperado</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<p class="note">Perda por falso negativo = N × churn × (1 − recall) × LTV (fórmula da Aula 7) × uplift × φ: só a parte que o contato teria salvo. Na cobertura, com recall de 100%, ela é zero; cortar a cobertura no topo de 10% deixaria {RB(tc + "[1].perda_fn_liquida_brl", True)} na mesa. WhatsApp e CS não têm lucro esperado porque nunca foram testados: entram com efeito zero no base e custo inteiro como aprendizado.</p>
{fig_curva_cupom()}
{fig_confusao()}
<div class="grid2">
 <div><h3>Payoff: quatro critérios, um corte</h3>
 <table class="t sm"><thead><tr><th>Critério</th><th class='r'>Escolhe</th><th class='r'>Valor (R$/ciclo)</th><th>Com “sem cupom” na mesa</th></tr></thead><tbody>{prow}</tbody></table>
 <p class="note">{RT("payoff.recomendacao.texto")}</p></div>
 <div><h3>O silêncio também é um corte</h3>
 <p>O anual parado tem o mesmo risco do anual ativo, mas reage ao contrário: qualquer mensagem levou a saída de {RP("campanha.anual_ligado_parado_qualquer.p_c")} para {RP("campanha.anual_ligado_parado_qualquer.p_t")} (+{RPP("campanha.anual_ligado_parado_qualquer.efeito")}, IC95% {der(lambda a, b: (a, b), ["campanha.anual_ligado_parado_qualquer.ic_lo", "campanha.anual_ligado_parado_qualquer.ic_hi"], lambda v: f"[{fnum(v[0] * 100, 1)}; {fnum(v[1] * 100, 1)}] p.p.")}); no anual ativo, o desafio reduziu a saída em {RPP("campanha.anual_ligado_ativo_desafio.efeito")}. Calar os {RN("politica_v2.quem_fica_de_fora.nao_perturbe_P2_parado")} evita cerca de {RB("politica.dano_evitado.dano_evitado_brl", True)} de dano (faixa {RB("politica.dano_evitado.faixa_brl.baixa", True)} a {RB("politica.dano_evitado.faixa_brl.alta", True)}). Score sem contexto engana: C3 tem score maior que C2 e recebe silêncio.</p></div>
</div>
<h3 class="sub">Três clientes reais, três decisões do mesmo score</h3>
<table class="t"><thead><tr><th>Cliente</th><th class='r'>Score</th><th>Top-3 fatores do modelo</th><th>Decisão e motivo</th></tr></thead><tbody>{cli(0, COR["sold"])}{cli(1, COR["vs"])}{cli(2, COR["risco"])}</tbody></table>"""
    secao("s4", "4", "Um score, três cortes", "UM SCORE, TRÊS CORTES E O SILÊNCIO",
          f"O mesmo score faz três cortes: cobre quase todos onde errar custa {RB('threshold.cobertura.custo_falso_positivo_brl', False, 2)}, filtra o cupom onde cada erro queima {RB('threshold.cupom.custo_falso_positivo_brl', False, 2)} e cala quem o contato acorda",
          "O corte não é um número só: é o preço do erro em cada canal. Por isso o cupom opera por percentil (o topo de " + RP("threshold.cupom.percentil_operacao_P1") + " do mensal por score), que sobrevive à calibração que envelhece, e o silêncio é decidido pelo estrato, não pelo score.",
          corpo, 4, fonte("results.json → threshold.tabela_cortes, threshold.cupom (curva, faixa, t*), threshold.matriz_confusao_t_star, threshold.frase_precisao_recall, payoff.*, clientes.lista, campanha.anual_ligado_parado_qualquer, politica.dano_evitado",
                          "notebooks 17_politica_v2 e 18_validacao_v2", "Excel: abas Cortes e Payoff"))


def s5():
    c = "clientes.lista[1]"
    ex = "genai.exemplos_reais.P1_desafio"
    fase = f"plano_s10.segmentos.fases.por_fase.Chegando (até 6 meses)"
    fat = V(ex + ".contexto_modelo.fatores_comportamento") or []
    fat_js = ",\n    ".join('{"fator": "%s", "direcao": "%s"}' % (esc(f["fator"]), esc(f["direcao"])) for f in fat)
    prompt = f"""{{
  "persona": "{RT(ex + '.persona')}",
  "plano": "{RT(ex + '.plano')}",  "canal": "{RT(ex + '.canal')}",  "oferta": "{RT(ex + '.oferta')}",
  "variante_de_tom": "{RT(ex + '.tom')}",
  "fatos_do_treino": {{ "treinos_3m": …, "dias_ativos_mes": …, "minutos_mes": … }},
  "contexto_do_modelo": {{
    "segmento": "{RT(c + '.publico')}",  "faixa_risco": "{RT(ex + '.contexto_modelo.faixa_risco')}",
    "segmento_v3": "{RT(c + '.segmento')}",
    "gancho_do_segmento": "{RT(SK('estudio', 'gancho'))}",
    "fase_tempo_de_casa": "{RT(c + '.fase')}",
    "orientacao_da_fase": "{RT(fase + '.gancho')} {RT(fase + '.tom')}",
    "fatores_comportamento": [
    {fat_js}],
    "uso": "contexto para escolher o foco e o tom: NUNCA citar no texto"
  }}
}}"""
    texto = esc(V(ex + ".texto") or "").replace("\n\n", "</p><p>")
    g = "genai.pregeracao"
    gf = V(g + ".guardrails_final") or {}
    regras = len(gf)
    ok = sum(1 for v in gf.values() if v == 1.0)
    ia = "roi_v2.ia"
    corpo = f"""
<div class="grid3 flow">
 <div class="col"><h4>Do modelo</h4><ul><li>público e faixa de risco (tercil dentro do público)</li><li>top-3 fatores de <b>comportamento</b> (sem pagamento, saúde, evento pessoal ou canal)</li><li>oferta e canal já decididos pela regra</li></ul></div>
 <div class="col"><h4>Do segmento e da fase</h4><ul><li>nome do segmento e o <b>gancho</b> do desafio</li><li>fase de tempo de casa e a orientação de tom</li><li>persona: quem é, o que valorizar, o que evitar</li></ul></div>
 <div class="col no"><h4>Nunca entra no texto</h4><ul><li>score, risco, faixa, fator, nome do segmento ou da fase</li><li>qualquer termo de saúde, lesão, peso ou corpo</li><li>“cancelar”, “inativo”, culpa, urgência falsa, promessa de resultado</li></ul></div>
</div>
<div class="grid2 prompt">
 <div><h4>Prompt montado para C2 (<code>{RT(c + '.user_id')}</code>)</h4><pre class="mono">{prompt}</pre>
 <p class="note">Estrutura de <code>mensagens.montar_prompt</code> e <code>contexto_modelo</code>; valores de <code>clientes.lista[1]</code>, <code>segmentos.lista</code> e do lote real. Os fatos do treino são os números reais da pessoa, que a IA é obrigada a usar sem inventar.</p></div>
 <div><h4>Mensagem gerada (lote real de 30/09, e-mail)</h4>
 <div class="mail"><div class="mail-h"><span class="lab">Assunto</span> {RT(ex + '.assunto')}</div><div class="mail-b"><p>{texto}</p></div><div class="mail-cta">{RT(ex + '.cta')}</div></div>
 <p class="note">A mensagem fala de treinos, dias e minutos, celebra a constância e oferece o desafio. Não diz “risco”, nem “Estúdio”, nem “Chegando”: o contexto escolheu o foco, não o vocabulário.</p></div>
</div>
<div class="grid2">
 <div><h3>As travas e quem confere</h3>
 <table class="t sm"><tbody>
 <tr><td>Travas determinísticas no lote final (aprovação)</td><td class='r'><b>{ok} de {regras}</b> em 100%</td></tr>
 <tr><td>Aprovadas na 1ª tentativa</td><td class='r'>{RP(g + '.aprovacao_1a')}</td></tr>
 <tr><td>Marcadas para revisão humana (verificador abaixo de {RP("genai.guardrails.jev.limiar", 0)} de confiança)</td><td class='r'>{RP(g + '.revisar_humano')}</td></tr>
 <tr><td>Caíram no texto-padrão (template)</td><td class='r'>{RP(g + '.taxa_template')}</td></tr>
 <tr><td>Juiz cego: nota média LLM × template (1–5)</td><td class='r'>{RD("genai.juiz.notas.llm.media")} × {RD("genai.juiz.notas.template.media")}</td></tr>
 </tbody></table>
 <p class="note">Modelo de texto: {RT("genai.modelo.vencedor")}, escolhido por teste ({RT("genai.modelo.motivo")}). Lacuna declarada: ainda não testamos se o texto da IA retém mais que o template; a mensagem entra com o efeito do desafio medido em agosto, e um braço template × IA pode entrar num ciclo futuro.</p></div>
 <div><h3>Quanto custa escrever</h3>
 <table class="t sm"><tbody>
 <tr><td>Tokens por mil mensagens</td><td class='r'>{RB("genai.custo.por_mil_brl", False, 2)} (US$ {RD("genai.custo.por_mil_usd", 3)})</td></tr>
 <tr><td>Mensagens por ciclo (principal + alternativa)</td><td class='r'>{RN(ia + '.n_mensagens')}</td></tr>
 <tr><td>Tokens no ciclo</td><td class='r'>{RB(ia + '.tokens_brl')}</td></tr>
 <tr><td>Inferência do score (CPU, já no app)</td><td class='r'>{RB(ia + '.inferencia_score_brl')}</td></tr>
 <tr><td>Infraestrutura do app no ciclo {H()}</td><td class='r'>{RB(ia + '.infraestrutura_brl')}</td></tr>
 <tr><td>Reserva da linha de IA</td><td class='r'>{RB(ia + '.reserva_brl')}</td></tr>
 <tr class="hl"><td><b>Total de IA no ciclo de 60 dias</b></td><td class='r'><b>{RB(ia + '.total_brl')}</b></td></tr>
 </tbody></table>
 <p class="note">O custo calculado é {RB(ia + '.calculado_brl')} por ciclo; a linha de {RB("roi_v2.regime.custos_caixa_mes_brl.ia")} por mês é conservadora de propósito e entra inteira no ROI.</p></div>
</div>
{fig_loop()}
<div class="box loop"><h3>Como o segmento retroalimenta o modelo (e não o substitui)</h3>
<ul>
 <li><b>Lê o score:</b> o segmento explica {RP("segmentos.alinhamento.eta2_score.P1.segmento_11", 0)} da variação do score no mensal e ordena sozinho com AUC de {RD("segmentos.alinhamento.auc_oot.segmento_11.auc", 3)}, contra {RD("segmentos.alinhamento.auc_oot.lightgbm.auc", 3)} do modelo no mesmo teste: o segmento diz <i>onde</i> o risco mora; o modelo, <i>quem</i> e <i>quando</i>.</li>
 <li><b>Decide o que fica fora do score:</b> colocar o esporte no modelo mudou o AUC em {RD("segmentos.esporte_no_modelo.dif_auc", 3)} (IC {RIC("segmentos.esporte_no_modelo.dif_auc_ic", "num", 3)}): o modelo já o captura; o esporte vive no briefing.</li>
 <li><b>Aponta o ponto cego:</b> o calendário pesa {RP("validacao.shap_agrupado.participacao.carteira_30_09.calendário", 0)} do SHAP e o comportamento {RP("validacao.shap_agrupado.participacao.carteira_30_09.comportamento", 0)}; quem sai com uso estável e muito tempo de casa escapa do topo. Por isso o Veterano ganha um gancho próprio de novidade e é lido no holdout, não no cupom.</li>
 <li><b>Fecha o ciclo:</b> a cada leitura (semana {RW("experimentos_v2.holdout.semana_conclusao")} em diante), o gancho de um segmento cujo tratado não sai menos que o holdout é trocado no briefing; um viés de calibração acima do gatilho volta ao modelo (seção 8).</li>
</ul></div>"""
    secao("s5", "5", "Mensagem e GenAI", "DO SEGMENTO AO PROMPT",
          "O segmento escreve o briefing; o score escolhe o momento e a oferta; a IA só redige, dentro de travas que ninguém desliga",
          "Modelo, segmento e texto ficam amarrados num prompt auditável: cada mensagem sabe por que foi escrita e o que não pode dizer. O custo é irrelevante (centavos por mil mensagens); o risco é de tom e de dado sensível, e é ali que estão os controles.",
          corpo, 5, fonte("results.json → clientes.lista[1], genai.exemplos_reais.P1_desafio, genai.pregeracao, genai.custo, genai.juiz, roi_v2.ia, segmentos.alinhamento, segmentos.esporte_no_modelo, validacao.shap_agrupado",
                          "src/vitaliza/mensagens.py (montar_prompt, contexto_modelo, travas)", "notebooks 13 (GenAI), 16, 18"))


def s6():
    e = "experimentos_v2"
    def lin(k, nome, hip):
        b = f"{e}.{k}"
        ciclos = RN(b + ".ciclos_para_concluir") if OPT(b + ".ciclos_para_concluir") is not None else "<i>sem poder</i>"
        sem = (RW(b + ".semana_conclusao") if OPT(b + ".semana_conclusao") is not None else
               f"<i>segurança na {RW(e + '.cronograma[4].semana')}; leitura na {RW(e + '.cronograma[5].semana')}</i>")
        return (f"<tr><td><b>{nome}</b><br><small>{hip}</small></td><td class='r'>{RN(b + '.n_t_por_ciclo')} × {RN(b + '.n_c_por_ciclo')}</td>"
                f"<td class='r'>{RP(b + '.p0')}</td><td class='r'>{RPP(b + '.delta_esperado')}</td><td class='r'>{RPP(b + '.break_even_reducao')}</td>"
                f"<td class='r'>{_fmt(b + '.mde_pp_1_ciclo', lambda v: fnum(v, 1) + ' p.p.')}</td>"
                f"<td class='r'>{ciclos}</td><td>{sem}</td></tr>")
    tab = (lin("e1", "E1 · cupom × desafio", "mensal acima de t*")
           + lin("e2", "E2 · WhatsApp", f"as {RN('threshold.canais.whatsapp.n')} posições seguintes ao topo")
           + lin("e3", "E3 · ligação do CS", f"topo {RN('threshold.canais.cs.n')} da cobertura") + lin("e4", "E4 · e-mail de religamento", "R ativo")
           + lin("holdout", "Holdout 10%", "a política inteira × nada"))
    gates = "".join(f"<tr><td><b>{RT(f'{e}.gates[{i}].teste')}</b></td><td>{RT(f'{e}.gates[{i}].adotar_se')}</td><td>{RT(f'{e}.gates[{i}].abandonar_se')}</td><td>{RT(f'{e}.gates[{i}].decisao')}</td></tr>" for i in range(5))
    corpo = f"""
<table class="t"><thead><tr><th>Teste</th><th class='r'>n por ciclo<br>(T × C)</th><th class='r'>Saída<br>sem ação</th><th class='r'>Efeito<br>esperado</th><th class='r'>Break-<br>even</th><th class='r'>MDE<br>1 ciclo</th><th class='r'>Ciclos</th><th>Decide na<br>semana</th></tr></thead><tbody>{tab}</tbody></table>
<p class="note">Convenções pré-registradas: α = {RD(e + ".convencoes.alfa")}, poder {RP(e + ".convencoes.poder", 0)}, {RT(e + ".convencoes.teste")}. Gate: {RT(e + ".convencoes.gate")}. MDE = menor efeito detectável com esse n. O E3 tem efeito esperado abaixo do break-even: a pergunta é se a ligação surpreende; sem isso, o CS sai em um ciclo e o custo fica como aprendizado. O E4 não tem poder para o break-even com fadiga e existe para medir o descadastro, isto é, a própria fadiga {H()}.</p>
{fig_poder()}
<table class="t"><thead><tr><th>Teste</th><th>Adota se</th><th>Abandona se</th><th>O que vira política</th></tr></thead><tbody>{gates}</tbody></table>
<div class="grid2">
 <div class="box rule"><h3>Regras do desenho</h3><ul>
  <li><b>Sorteio por hash</b> do ID com sal por teste: reprodutível, auditável e estável entre ciclos.</li>
  <li><b>Estratificação:</b> o E1 é balanceado dentro das células do E2/E3 ({RN(e + ".e1.estratificacao.n_no_E3")} dos {RN(e + ".e1.estratificacao.n_total")} do E1 também estão no E3); análise fatorial.</li>
  <li><b>Reentrada:</b> {RT(e + ".e1.reentrada")}.</li>
  <li><b>SRM:</b> conferir a proporção de cada braço no dia do envio; desvio significativo suspende a leitura até achar a causa.</li>
  <li><b>Futilidade:</b> se o limite superior do IC80% ficar abaixo do break-even, o teste para antes.</li>
 </ul></div>
 <div class="box"><h3>O que a semana 10 decide (e o que não decide)</h3>
  <p>{RT(e + ".convencoes.semana_10")}. Nenhum teste de valor fecha em 10 semanas na cadência de 60 dias, e dizer isso antes protege a decisão: o gate da semana 10 só <b>para</b> a operação se o descadastro, as reclamações ou o resgate do cupom passarem do gatilho. O efeito da política aparece no holdout na semana {RW(e + ".holdout.semana_conclusao")}, com MDE de {_fmt(e + ".holdout.mde_pp_1_ciclo", lambda v: fnum(v, 1) + " p.p.")} contra efeito esperado de {RPP(e + ".holdout.delta_esperado")}.</p>
  <p class="note">Antes (Artefato 1), o gate do E1 passava com {RP(e + ".antes_depois[0].v1_poder_gate_no_ref", 0)} de chance no efeito de agosto; agora o E1 testa só acima de t*, onde o efeito esperado ({RPP(e + ".e1.delta_esperado")}) supera o break-even ({RPP(e + ".e1.break_even_reducao")}).</p></div>
</div>"""
    secao("s6", "6", "Experimentos", "EXPERIMENTOS E APRENDIZADO",
          f"Quatro testes e um holdout com poder declarado: holdout e CS decidem na semana {RW('experimentos_v2.e3.semana_conclusao')}, o WhatsApp na {RW('experimentos_v2.e2.semana_conclusao')} e o cupom na {RW('experimentos_v2.e1.semana_conclusao')}",
          "Em 10 semanas nenhum teste decide valor, e o plano diz isso antes: a semana 10 só pode parar a operação por segurança. O teste embutido não é enfeite: cada um tem n, efeito esperado, break-even, regra de adoção e data, e a decisão de escalar só vem com o holdout.",
          corpo, 6, fonte("results.json → experimentos_v2 (convencoes, e1–e4, holdout, gates, antes_depois, cronograma)", "notebook 17_politica_v2 (poder, mde, prob_gate, semana_conclusao)", "Excel: aba KPIs e gates"))


def s7():
    cen = "roi_v2.cenarios"
    def cl(campo, f):
        return "".join(f"<td class='r'>{f(f'{cen}.{c}.{campo}')}</td>" for c in ["pessimista", "base", "otimista"])
    kp = []
    for i in range(8):
        b = f"roi_v2.kpis[{i}]"
        un = V(b + ".unidade") or ""
        def fm(campo, b=b, un=un):
            v = _resolve(D, (b + "." + campo).split("."))
            if v is _MISS or v is None:
                return "<i>após a 1ª metade</i>" if campo != "valor_esperado" else "—"
            USADAS.add(b + "." + campo)
            if un.startswith("fração"):
                return _span(fnum(v * 100, 1) + ("%" if "p.p." not in un else " p.p."), b + "." + campo)
            if un == "R$":
                return _span(brl_txt(v, False, 2), b + "." + campo)
            if un == "meses":
                return _span(f"mês {fnum(v)}", b + "." + campo)
            return _span(fnum(v, 2), b + "." + campo)
        kp.append(f"<tr><td><b>{RT(b + '.kpi')}</b><br><small>{RT(b + '.definicao')}</small></td><td class='r'>{fm('meta')}</td>"
                  f"<td class='r'>{fm('gatilho')}</td><td>{RT(b + '.gatilho_regra')}</td><td><small>{RT(b + '.frequencia')}</small></td></tr>")
    rg = "roi_v2.regime"
    corpo = f"""
{fig_cascata()}
<div class="grid2">
 <div><h3>Três cenários: muda só a reversão</h3>
 <table class="t sm"><thead><tr><th></th><th class='r'>Pessimista</th><th class='r'>Base</th><th class='r'>Otimista</th></tr></thead><tbody>
 <tr><td>Desafio no mensal (efeito)</td>{cl("uplifts.uplift_mensal_desafio", lambda k: RPP(k, 1, True))}</tr>
 <tr><td>Saídas evitadas no ciclo</td>{cl("saidas_evitadas_60d", RN)}</tr>
 <tr><td>Lucro econômico do ciclo</td>{cl("lucro_ciclo_brl", lambda k: RB(k, True))}</tr>
 <tr><td>Lucro por mês em regime</td>{cl("lucro_mes_regime_brl", lambda k: RB(k, True))}</tr>
 <tr><td>ROI (lucro ÷ custo total)</td>{cl("roi_lucro_sobre_custo_total", lambda k: RX(k, 2))}</tr>
 <tr><td>Custo de caixa por retido</td>{cl("custo_por_retido_caixa_brl", lambda k: RB(k, False, 2))}</tr>
 <tr><td>Payback do ciclo</td>{cl("payback_ciclo_meses", lambda k: _fmt(k, lambda v: f"mês {fnum(v)}"))}</tr>
 </tbody></table>
 <p class="note">Pessimista e otimista nas pontas do IC95% dos efeitos de agosto; persistência φ, churn do retido e resgate fixos no base. Somando a incerteza das premissas {H()}, o lucro do ciclo é positivo em {RP("roi_v2.bootstrap.integrado.p_lucro_positivo", 0)} das simulações (IC90 {RIC("roi_v2.bootstrap.integrado.ic90_brl", "brl")}). A premissa que mais move o lucro é a persistência φ do mensal ({RB("roi_v2.sensibilidade[0].lucro_baixo_brl", True)} a {RB("roi_v2.sensibilidade[0].lucro_alto_brl", True)}).</p></div>
 <div><h3>O mês em regime e o tamanho do problema</h3>
 <table class="t sm"><tbody>
 <tr><td>Contatados por mês</td><td class='r'>{RN(rg + '.contatados_mes')}</td></tr>
 <tr><td>Benefício incremental por mês</td><td class='r'>{RB(rg + '.beneficio_mes_brl', True)}</td></tr>
 <tr><td>Custo de caixa por mês (com IA)</td><td class='r'>{RB(rg + '.custo_caixa_mes_brl')}</td></tr>
 <tr><td>Fadiga por mês {H()}</td><td class='r'>{RB(rg + '.custo_fadiga_mes_brl')}</td></tr>
 <tr class="hl"><td><b>Lucro econômico por mês</b></td><td class='r'><b>{RB(rg + '.lucro_mes_brl', True)}</b></td></tr>
 <tr><td>Retidos persistentes por mês</td><td class='r'>{RN(rg + '.retidos_persistentes_mes')}</td></tr>
 <tr><td>Saídas da base por mês (2026)</td><td class='r'>{RN("roi_v2.dimensionamento.saidas_mes_2026")}</td></tr>
 <tr><td>% do churn devolvido (mesma janela de 60 dias)</td><td class='r'>{RP("roi_v2.dimensionamento.pct_churn_devolvido_60d")}</td></tr>
 <tr><td>IA no custo de caixa do ciclo</td><td class='r'>{der(lambda a, b: a / b, ["roi_v2.ciclo.custos_caixa_brl.ia", "roi_v2.ciclo.custo_caixa_total_brl"], lambda v: fnum(v * 100, 0) + "%")}</td></tr>
 </tbody></table>
 <p class="note">Só entra receita de quem ficou por causa do contato (uplift de agosto), líquida da taxa do canal e do custo de servir; a conversão nunca é 100%: o efeito é relativo ao risco e o cupom conta o resgate esperado de {RP("threshold.cupom.resgate_r")}. A IA pesa no caixa porque o resto é barato, não porque seja cara.</p></div>
</div>
<h3 class="sub">KPIs com meta e gatilho</h3>
<table class="t kpi"><colgroup><col style="width:34%"><col style="width:12%"><col style="width:12%"><col style="width:26%"><col style="width:16%"></colgroup><thead><tr><th>KPI</th><th class='r'>Meta</th><th class='r'>Gatilho</th><th>Se disparar</th><th>Quando</th></tr></thead><tbody>{"".join(kp)}</tbody></table>
<div class="box ptr"><b>A conta inteira está no Excel</b> <code>Vitaliza_S10_Modelo_ROI.xlsx</code>: Capa (conta de 5 linhas) · Premissas (fonte de cada uma) · Cortes · P&amp;L · Cenários · Payoff · KPIs e gates · Fluxo de caixa · Checks (o Excel confere cada número contra o Python). Este resumo não repete a explicação; mostra o resultado.</div>"""
    secao("s7", "7", "ROI resumido", "ROI RESUMIDO",
          f"Em regime, o plano rende {RB('roi_v2.regime.lucro_mes_brl', True)} por mês com {RB('roi_v2.regime.custo_caixa_mes_brl', True)} de caixa; o retido custa um quinto do CAC e a IA cabe na linha de {RB('roi_v2.regime.custos_caixa_mes_brl.ia')}",
          f"A conta fecha até no pessimista (lucro de {RB('roi_v2.cenarios.pessimista.lucro_mes_regime_brl')} por mês, payback no mês {RN('roi_v2.cenarios.pessimista.payback_ciclo_meses')}), mas devolve {RP('roi_v2.dimensionamento.pct_churn_devolvido_60d', 0)} do churn da janela: retenção por CRM é uma alavanca, não a solução. A maior incerteza não é o custo, é quanto do efeito persiste, e é isso que o holdout mede.",
          corpo, 7, fonte("results.json → roi_v2.ciclo, roi_v2.regime, roi_v2.cenarios, roi_v2.kpis, roi_v2.bootstrap, roi_v2.sensibilidade, roi_v2.dimensionamento, threshold.cupom.resgate_r",
                          "src/vitaliza/roi.py (bloco v2); notebook 17", "Excel: Vitaliza_S10_Modelo_ROI.xlsx"))


def s8():
    cg = "validacao.calibracao.gatilho"
    corpo = f"""
<div class="grid2">
 <div><h3>Dados pessoais e LGPD</h3>
 <table class="t sm"><tbody>
 <tr><td><b>Saúde é feature, nunca texto</b></td><td>Posts sobre lesão entram no score como sinal; ficam fora do prompt e uma trava barra qualquer termo de saúde ({RP("genai.pregeracao.guardrails_final.proibido_saude_lesao", 0)} no lote final). Exemplo: C3 tem lesão entre os 3 fatores e recebe silêncio.</td></tr>
 <tr><td><b>Minimização no prompt</b></td><td>Só fatores de comportamento e fatos de treino; pagamento, evento pessoal e canal de cobrança não entram; nenhum nome, e-mail ou ID (o texto usa {{nome}}).</td></tr>
 <tr><td><b>Idade e gênero</b></td><td>Fora do modelo, do gatilho e do valor; personas sem foto nem biografia.</td></tr>
 <tr><td><b>Base legal e opt-out</b></td><td>Comunicação de relacionamento com o assinante, com descadastro em todo e-mail; a pausa por lesão só por consentimento explícito (art. 11).</td></tr>
 <tr><td><b>Provedor de IA</b></td><td>Retenção zero de dados no provedor; custo e chamadas registrados por tarefa.</td></tr>
 </tbody></table></div>
 <div><h3>IA sob conferência humana</h3>
 <table class="t sm"><tbody>
 <tr><td><b>Mensagens</b></td><td>Travas determinísticas + verificador; {RP("genai.pregeracao.revisar_humano")} vão para revisão humana antes do envio; amostra semanal lida pelo CRM.</td></tr>
 <tr><td><b>Rótulos de extração</b></td><td>A referência de texto e imagem foi gerada por IA; a conferência humana de uma amostra está pendente e é condição para usar a extração como verdade.</td></tr>
 <tr><td><b>Dedup de mensagens</b></td><td>{RN("plano_s10.mensagens_dedup.afetadas")} mensagens com número alterado após a deduplicação seguem para revisão humana no app.</td></tr>
 </tbody></table>
 <h3>“O modelo é foto, não filme”</h3>
 <p>AUC agregado de {RD("validacao.agregado.lgbm.auc", 3)} {RIC("validacao.agregado.lgbm.auc_ic", "num", 3)} em três dobras fora do tempo: ordena bem, prevê o nível mal quando a estação muda. Na troca de dobra, o viés da calibração chegou a {der(lambda v: v, [cg + ".vies_k_k1_max_observado_pp"], lambda v: "+" + fnum(v, 1) + " p.p.")}. Por isso:</p>
 <ul class="tight"><li><b>gatilho de recalibração:</b> |viés| &gt; {RD(cg + ".limiar_vies_pp", 0)} p.p. ou taxa-base mudando &gt; {RD(cg + ".limiar_drift_pp", 0)} p.p. entre ciclos → refazer o Platt no último ciclo rotulado (o holdout);</li>
 <li><b>cupom por percentil</b> (topo {RP("threshold.cupom.percentil_operacao_P1")} do mensal): precisão do topo de {RP("validacao.cupom_dobras.agregado.precisao")} nas dobras, acima do break-even de {RP("validacao.cupom_dobras.agregado.break_even")}; abaixo dele por 2 ciclos → subir o percentil;</li>
 <li><b>re-treino trimestral</b> com o rótulo novo e o desafiante de sempre; adota só se ganhar no lucro com IC.</li></ul></div>
</div>
<h3 class="sub">Quem faz o quê (RACI)</h3>
<table class="t"><thead><tr><th>Atividade</th><th>Responsável</th><th>Aprova</th><th>Consultado</th><th>Informado</th></tr></thead><tbody>
<tr><td>Rodar a regra por ciclo, sorteios e holdout</td><td>Cientista de dados</td><td>Head de CRM</td><td>Produto</td><td>Financeiro</td></tr>
<tr><td>Briefing por segmento e revisão das mensagens</td><td>CRM (redação)</td><td>Head de CRM</td><td>Jurídico/DPO</td><td>CS</td></tr>
<tr><td>Ligações do E3 com roteiro</td><td>Coordenação de CS</td><td>Head de CRM</td><td>CRM</td><td>Dados</td></tr>
<tr><td>Desafio, cupom e descadastro no app</td><td>Produto</td><td>Head de Produto</td><td>CRM</td><td>CS</td></tr>
<tr><td>Gates, KPIs e leitura dos testes</td><td>Cientista de dados</td><td>Comitê de retenção</td><td>Financeiro</td><td>Conselho</td></tr>
<tr><td>LGPD, consentimento e retenção de dados</td><td>Jurídico/DPO</td><td>Jurídico/DPO</td><td>Dados, CRM</td><td>Conselho</td></tr>
<tr><td>Orçamento e reserva de cupons</td><td>Financeiro</td><td>CFO</td><td>CRM</td><td>Conselho</td></tr>
</tbody></table>
<div class="box limits"><h3>Limites: o que este plano não afirma</h3>
<ul class="cols2">
 <li>{H()} <b>Persistência φ</b> = {RD("threshold.valor_reter.phi", 1)}: quanto do efeito de 51 dias vira retenção real; é a premissa que mais move o lucro.</li>
 <li>{H()} <b>Fadiga</b>: custo por contato sem linha de base; o E4 e o descadastro diário a medem.</li>
 <li>{H()} <b>“p em nível”</b>: o efeito relativo do estrato vale para todo nível de risco; o E1 confirma no topo.</li>
 <li>{H()} <b>Janela 51 × 60 dias</b>: o efeito medido em 51 dias aplicado ao risco de 60.</li>
 <li><b>Uplift por segmento</b> foi exploratório (sem correção múltipla): a leitura por segmento é sinal.</li>
 <li><b>GenAI sem teste de efeito</b>: o texto da IA ainda não foi comparado ao template em retenção.</li>
</ul>
<p class="note">Os riscos de negócio, com sinal precoce e plano B, ficam no Board Deck (slide 6). As limitações técnicas do modelo ficam no Model Card.</p></div>"""
    secao("s8", "8", "Governança e limites", "GOVERNANÇA, RISCOS E LIMITES",
          "Saúde entra no score e nunca no texto; toda decisão tem dono, registro e um gatilho para quando o modelo envelhecer",
          "Os controles que importam são três: o que o prompt pode ver, quem confere o que a IA escreveu e quando recalibrar. Eles cabem na operação de rotina e não dependem de boa vontade: estão em código, em trava ou em gatilho com número.",
          corpo, 8, fonte("results.json → genai.pregeracao, plano_s10.mensagens_dedup, validacao.agregado, validacao.calibracao.gatilho, validacao.cupom_dobras, threshold.cupom.percentil_operacao_P1, threshold.valor_reter.phi",
                          "notebooks 13 e 18_validacao_v2; src/vitaliza/mensagens.py (PROIBIDAS, contexto_modelo)", "Model Card (trilha de Tecnologia)"))


def s9():
    cro = "experimentos_v2.cronograma"
    S = lambda i: "S" + RW(f"{cro}[{i}].semana")
    lin = [
        (S(0), "Sortear holdout e braços por hash; checar SRM; carregar briefing por segmento no app; metade A recebe o ciclo 1", "Dados · CRM · Produto", "Carteira do ciclo e registro do sorteio"),
        (S(1), "Ligações do E3 até o dia 7; guardrails diários (descadastro, reclamação)", "CS · CRM", "Painel diário de segurança"),
        (S(2), f"Metade B recebe o ciclo 1; resgate do cupom da metade A medido na 1ª cobrança com desconto", "CRM · Financeiro", "resgate contra o gatilho de " + RP("roi_v2.kpis[5].gatilho")),
        (S(3), "Metade A recebe o ciclo 2 (o E1 acumula n; cupom só uma vez em 12 meses)", "CRM · Dados", "Carteira do ciclo 2"),
        (S(4), "Gate de segurança: só pode parar (descadastro, reclamação, resgate do cupom); nenhum teste decide valor", "Comitê de retenção", "Ata do gate"),
        (S(5), "Ciclo 1 completo: holdout (lucro), decisão do E3, segurança do E4; recalibração se o viés passar do gatilho", "Dados → Conselho", "1ª leitura de valor"),
        (S(6), "Decisão do E2; leitura interina do E1", "Dados · CRM", "WhatsApp vira regra ou sai"),
        (S(7), "Decisão do E1 (4 ciclos); recalibrar t* com o resgate medido", "Dados · Financeiro", "Cupom vira padrão acima de t* ou sai"),
    ]
    tr = "".join(f"<tr><td class='r'><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in lin)
    corpo = f"""
{fig_cronograma()}
<table class="t"><thead><tr><th class='r'>Semana</th><th>O que acontece</th><th>Quem</th><th>Entregável / gate</th></tr></thead><tbody>{tr}</tbody></table>
<p class="note">Semanas derivadas da cadência de 60 dias: K ciclos = 2K meses de envios, leitura 60 dias + 1 semana depois do último envio (marcos em {"; ".join(f"S{fnum(round(V(f'{cro}[{i}].semana') or 0))}" for i in range(8))}). As semanas 14, 23 e 40 já estão no calendário do Conselho antes de o primeiro e-mail sair.</p>"""
    secao("s9", "9", "Cronograma", "CRONOGRAMA DE 10 SEMANAS E RESPONSÁVEIS",
          "Dez semanas de operação, um gate de segurança e três datas de decisão de valor já marcadas",
          "O Conselho sabe desde o início quando cada pergunta será respondida, e por quem. Nada escala antes do holdout; nada para por ansiedade antes da semana 10, a menos que a segurança dispare.",
          corpo, 9, fonte("results.json → experimentos_v2.cronograma, experimentos_v2.convencoes.calendario, roi_v2.kpis", "notebook 17_politica_v2"))


def anexo():
    gl = [("Ciclo", "60 dias em que cada cliente elegível recebe a ação uma vez; a carteira roda em duas metades mensais. Mês em regime = ciclo ÷ 2."),
          ("Público P1 / P2 / R", "mensal ativo / anual com renovação ligada / anual com renovação já desligada. O “parado” é o anual sem treino há 2 meses."),
          ("Score", "probabilidade calibrada de sair em 60 dias, dada pelo LightGBM."),
          ("LTV de 12 meses", "margem líquida de taxa de canal e de custo de servir em 12 meses, sem desconto temporal."),
          ("φ (persistência)", "fração do efeito medido em 51 dias que vira retenção real [H]. Valor de reter V = φ × LTV."),
          ("Uplift", "diferença de saída entre quem recebeu a ação e o controle sorteado; só ele entra na receita."),
          ("p*", "break-even da cobertura: o risco a partir do qual o desafio se paga."),
          ("t*", "break-even do cupom: resgate × R$ 35,91 ÷ (efeito extra do cupom × V)."),
          ("Holdout", "10% sorteados que não recebem nada; é a régua de toda a política."),
          ("MDE", "menor efeito que o teste consegue detectar com o n disponível."),
          ("Gate", "regra pré-registrada de adotar, abandonar ou continuar; IC80% unilateral."),
          ("SRM", "desvio da proporção sorteada entre braços; sinal de erro de execução."),
          ("Fadiga", "custo de incomodar (descadastro, desgaste) por contato [H]; fica fora do caixa."),
          ("[H]", "hipótese ou premissa do grupo, ainda não medida.")]
    g = "".join(f"<dt>{esc(a)}</dt><dd>{esc(b)}</dd>" for a, b in gl)
    falt = ("<p>Nenhuma chave faltante: todo número do documento foi lido do <code>results.json</code>.</p>" if not FALTANTES else
            "<ul>" + "".join(f"<li><code>{esc(k)}</code></li>" for k in FALTANTES) + "</ul>")
    return f"""
<section class="sheet" id="anexo"><div class="pg">anexo</div><div class="eyebrow">ANEXO</div><h2>Glossário curto e rastreabilidade</h2>
<div class="grid2"><dl class="gloss">{g}</dl>
<div><h3>Rastreabilidade</h3><p>Todo número deste plano é inserido pelo <code>build_plano.py</code> a partir de chaves do <code>outputs/results.json</code> (contrato em <code>docs/contrato_numeros_s10.md</code>). Passe o mouse sobre um número para ver a chave; números derivados mostram as chaves de origem. O texto (drivers, ganchos, tom) é do grupo.</p>
<p>Chaves lidas neste build: <b>{{N_USADAS}}</b>.</p>
<h3>Chaves faltantes</h3>{falt}
<h3>Documentos irmãos</h3><ul><li><b>Board Deck</b> (decisão, tese, pedido, riscos e plano B)</li><li><b>Vitaliza_S10_Modelo_ROI.xlsx</b> (conta, cenários, sensibilidade, checks)</li><li><b>Model Card</b> e apresentação de Tecnologia (validação, erros, ética do modelo)</li><li><b>App</b> (score, prompt montado e mensagem ao vivo)</li></ul></div></div>
</section>"""


# ----------------------------------------------------------------------------------------------------------------
# 4. Estilo e comportamento
# ----------------------------------------------------------------------------------------------------------------
CSS = r"""
:root{--surface:#F5F8F6;--raised:#FFFFFF;--line:#DCE3DF;--ink:#0D1B2A;--muted:#4A5A68;--vital:#00C389;--vs:#007653;--vsoft:#D6F6E9;
--pulso:#FF5A47;--sol:#FFC83D;--solsoft:#FFF3CF;--ret:#00876A;--risco:#C43B15;--valor:#3A5BD9;--neutro:#8A939C;--asfalto:#0D1B2A;
--sans:"Archivo","Helvetica Neue",Arial,sans-serif;--mono:"JetBrains Mono",ui-monospace,Consolas,monospace;color-scheme:light}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}
body{margin:0;background:var(--surface);color:var(--ink);font:400 17px/1.6 var(--sans);-webkit-font-smoothing:antialiased;font-kerning:normal}
a{color:var(--vs)}code{font:400 max(14px,.92em) var(--mono);background:#EEF2F0;padding:1px 5px;border-radius:4px}
small{font-size:14px;color:var(--muted)}
/* sumário fixo */
.toc{position:fixed;inset:0 auto 0 0;width:276px;background:var(--asfalto);color:#fff;padding:28px 20px 20px;overflow-y:auto;z-index:5}
.toc .brand{display:flex;align-items:center;gap:10px;font:800 italic 20px/1 var(--sans);margin-bottom:6px}
.toc .brand i{width:12px;height:12px;border-radius:50%;background:var(--pulso)}
.toc .tsub{font-size:14px;color:#A9B8C4;margin:0 0 20px;line-height:1.4}
.toc ol{list-style:none;margin:0;padding:0}
.toc a{display:block;color:#DCE6EC;text-decoration:none;font:500 15px/1.35 var(--sans);padding:9px 12px;border-radius:10px;border-left:3px solid transparent}
.toc a:hover{background:#1B2E44}.toc a.on{background:#13212F;color:#fff;border-left-color:var(--vital);font-weight:600}
.toc .prog{height:4px;background:#24364A;border-radius:4px;margin:18px 4px 0;overflow:hidden}.toc .prog i{display:block;height:100%;width:0;background:var(--vital)}
.toc .legenda{margin-top:18px;font-size:14px;color:#A9B8C4;line-height:1.5}
main{margin-left:276px;padding:36px 44px 80px}
/* capa */
.cover{max-width:1060px;margin:0 auto 36px;background:var(--asfalto);color:#fff;border-radius:24px;padding:48px 60px 40px;position:relative;overflow:hidden}
.cv-logo{width:200px;background:#fff;border-radius:12px;padding:10px 14px}.cv-logo svg{width:100%;height:auto;display:block}
.cv-eyebrow{margin-top:28px;font:600 14px/1.4 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:#7FE8C4}
.cover h1{font:italic 800 56px/1.04 var(--sans);letter-spacing:-.02em;margin:12px 0 14px;max-width:880px}
.cv-sub{font-size:20px;line-height:1.5;color:#C9D6DE;max-width:820px;margin:0}
.cv-rota{width:100%;height:auto;margin:18px 0 6px;overflow:visible}.cvt{font:600 15px var(--sans);fill:#DCE6EC}
.cvm{opacity:0;transition:opacity .5s ease}.cvm.on{opacity:1}
.cv-meta{font-size:16px;color:#C9D6DE;line-height:1.6}.cv-meta b{color:#fff}
.cv-map{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:22px 0 16px}
.cv-map div{border:1px solid #2C4157;border-radius:14px;padding:12px 16px}.cv-map b{display:block;font-size:17px}.cv-map span{font-size:15px;color:#A9B8C4}
.cv-map .on{background:#00C389;border-color:#00C389;color:var(--ink)}.cv-map .on span{color:#0D1B2A}
.cv-ver{font-size:15px;color:#A9B8C4;margin:0;line-height:1.5}.cv-ver code{background:#1B2E44;color:#DCE6EC}
.cover .k{border-bottom-color:#4E6A84}
/* folhas */
.sheet{max-width:1060px;margin:0 auto 36px;background:var(--raised);border:1px solid var(--line);border-radius:22px;padding:52px 60px 30px;position:relative;box-shadow:0 1px 2px rgba(13,27,42,.04)}
.pg{position:absolute;top:22px;right:28px;font:600 14px/1 var(--sans);color:var(--muted);background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:6px 12px}
.eyebrow{font:600 14px/1.3 var(--sans);letter-spacing:.09em;text-transform:uppercase;color:var(--vs)}
h2{font:700 31px/1.22 var(--sans);letter-spacing:-.012em;margin:10px 0 14px;max-width:920px}
.edai{font-size:18px;line-height:1.6;color:var(--muted);margin:0 0 26px;max-width:880px;padding-left:16px;border-left:4px solid var(--vital)}
.edai b{color:var(--ink)}
h3{font:700 19px/1.3 var(--sans);margin:22px 0 10px}h3.sub{font-size:21px;margin-top:34px}
h4{font:700 16px/1.3 var(--sans);margin:0 0 8px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}h4 code{text-transform:none;letter-spacing:0}
p{margin:0 0 14px}.prose{max-width:820px}
.note{font-size:15.5px;line-height:1.55;color:var(--muted);max-width:920px}
.k{border-bottom:1px dotted #9AB3A9;cursor:help;font-variant-numeric:tabular-nums}
.k.d{border-bottom-style:dashed}.k.tx{border-bottom:none;cursor:auto}
.miss{background:#FFE2DC;color:#8A1C08;font:600 14px var(--mono);padding:1px 6px;border-radius:4px}
.h{display:inline-flex;align-items:center;justify-content:center;font:800 14px/1 var(--sans);color:#5A3E00;background:var(--sol);border-radius:999px;min-width:22px;height:21px;padding:0 6px;vertical-align:2px;letter-spacing:.02em}
.h::before{content:"["}.h::after{content:"]"}
/* tiles */
.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:4px 0 22px}
.tile{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:16px 16px 14px}
.tn{font:800 34px/1.05 var(--sans);font-family:"Archivo Cond",var(--sans);letter-spacing:-.01em;color:var(--ink)}
.tile:first-child .tn{color:var(--vs)}.tile:nth-child(2) .tn{color:#8A5D00}.tile:nth-child(3) .tn{color:var(--risco)}.tile:nth-child(4) .tn{color:var(--valor)}
.tl{font:600 15px/1.35 var(--sans);margin-top:8px}.ts{font-size:14px;line-height:1.4;color:var(--muted);margin-top:6px}
.tile .k{border-bottom:none}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:start}.grid2>div:only-child{grid-column:1/-1}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.g-s2{grid-template-columns:.85fr 1.15fr;gap:22px}.g-s2 .t.sm{font-size:14px}.g-s2 .t td,.g-s2 .t th{padding:7px 5px}
.grid2>*,.grid3>*,.cards>*,.waffle-wrap>*,.cm>*{min-width:0}
.box{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px 22px;margin:14px 0}
.box h3{margin-top:0}.box p:last-child{margin-bottom:0}
.box.ask{background:#EAF8F2;border-color:#BDE9D6}.box.honest{background:#FFF8E3;border-color:#F3DE9C}
.box.crit{border-left:5px solid var(--valor)}.box.rule{border-left:5px solid var(--vital)}.box.loop{border-left:5px solid var(--valor)}
.box.limits{border-left:5px solid var(--sol)}.box.ptr{border-left:5px solid var(--ink);font-size:16px}
.box ul{margin:0;padding-left:20px}.box li{margin:6px 0}
ul.cols2{columns:2;column-gap:28px}ul.cols2 li{break-inside:avoid}ul.tight li{margin:4px 0}
/* tabelas */
table.t{width:100%;border-collapse:collapse;margin:10px 0 14px;font-size:15px;line-height:1.4}
.t th{font:600 14px/1.3 var(--sans);text-align:left;color:var(--muted);border-bottom:2px solid var(--ink);padding:9px 8px;vertical-align:bottom}
.t td{padding:9px 8px;border-bottom:1px solid var(--line);vertical-align:top}
.t .r{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.t tr.hl td{background:#FFF6DA}.t.kpi .r{white-space:normal}.t.sm{font-size:14.5px}.t.sm td{padding:7px 8px}
.t small{font-size:14px}
.q{display:inline-block;font:700 14px/1 var(--sans);letter-spacing:.04em;text-transform:uppercase;padding:6px 9px;border-radius:999px;white-space:nowrap}
.q-priorizar{background:#FFE7A3;color:#6B4A00}.q-proteger{background:#CFF3E5;color:#00573E}.q-monitorar{background:#FBD6CC;color:#8A2A0E}.q-manter{background:#E6EAED;color:#3A4955}
/* cartões */
.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:14px}
.card{border:1px solid var(--line);border-radius:16px;padding:18px 20px 14px;background:#fff;border-top:5px solid var(--neutro)}
.card.c-priorizar{border-top-color:#E3A400}.card.c-proteger{border-top-color:var(--ret)}.card.c-monitorar{border-top-color:var(--risco)}.card.c-r{border-top-color:var(--valor)}
.card header{display:flex;justify-content:space-between;align-items:center;gap:10px}.card h3{margin:0;font-size:19px}
.card .who{font-size:15.5px;color:var(--muted);margin:8px 0 6px;line-height:1.45}
.card .nums{font:600 14.5px/1.45 var(--sans);margin:0 0 10px;color:var(--ink)}
.card dl{display:grid;grid-template-columns:116px 1fr;gap:6px 12px;margin:0;font-size:15px;line-height:1.45}
.card dt{font:700 14px/1.45 var(--sans);text-transform:uppercase;letter-spacing:.04em;color:var(--muted);padding-top:1px}
.card dd{margin:0}
.opt{margin-top:10px;font-size:14.5px;line-height:1.45;background:var(--solsoft);border-radius:10px;padding:9px 12px}
/* figuras */
.fig{margin:22px 0 22px;padding:18px 20px 14px;border:1px solid var(--line);border-radius:18px;background:#FBFCFB}
.fig figcaption{font:600 16.5px/1.4 var(--sans);margin-bottom:10px}
.fig .fn{display:inline-block;font:700 14px/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;background:var(--ink);color:#fff;border-radius:6px;padding:5px 8px;margin-right:6px;vertical-align:2px}
.fig .why{display:block;font:400 14.5px/1.45 var(--sans);color:var(--muted);margin-top:6px}
.fig svg{width:100%;height:auto;display:block;overflow:visible}
.fig .k{border-bottom:none}
svg text{font-family:var(--sans)}
.ax{font-size:15px;fill:#4A5A68}.axt{font-size:15.5px;fill:#0D1B2A;font-weight:600}.axs{font-size:15px;fill:#4A5A68}
.ql{font-size:14.5px;font-weight:700;letter-spacing:.06em;fill:#4A5A68}
.bl{font-size:15.5px;font-weight:700;fill:#0D1B2A}.bs{font-size:14.5px;fill:#4A5A68}
.zl{font-size:15.5px;font-weight:700;fill:#0D1B2A}.zs{font-size:14.5px;fill:#0D1B2A}
.pl{font-size:15.5px;font-weight:700;fill:#0D1B2A}.bv{font-size:15px;font-weight:700;fill:#0D1B2A}
.nt{font-size:17px;font-weight:700;fill:#0D1B2A}.ns{font-size:15px;fill:#0D1B2A}.ns2{font-size:14.5px;fill:#4A5A68;font-style:italic}
.gl{font-size:15px;fill:#0D1B2A}.axb{font-weight:700;fill:#0D1B2A}
.leg2{list-style:none;margin:8px 0 0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:6px 22px;font-size:15px}
.leg2 li{display:flex;gap:10px;align-items:flex-start}.leg2 i{flex:0 0 12px;width:12px;height:12px;border-radius:50%;margin-top:6px}
.leg2 span{color:var(--muted);font-size:14.5px}
/* waffle */
.waffle-wrap{display:grid;grid-template-columns:1.1fr 1fr;gap:20px;align-items:center}
.legend{list-style:none;margin:0;padding:0;font-size:15px}
.legend li{display:grid;grid-template-columns:22px 1fr auto;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--line)}
.legend b{font-variant-numeric:tabular-nums}
.sw{width:16px;height:16px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;color:#fff;font:700 14px/1 var(--sans);font-style:normal}
.sw.ring{background:transparent;border:3px solid}.sw.hold{box-shadow:0 0 0 2px var(--ink) inset}
/* matriz de confusão */
.cm{display:grid;grid-template-columns:170px 1fr 1fr;gap:10px}
.cm-h{font:700 14.5px/1.3 var(--sans);color:var(--muted);text-align:center;align-self:end}
.cm-r{font:700 15px/1.35 var(--sans);align-self:center;color:var(--ink)}
.cm-c{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.cm-t{font:600 14.5px/1.3 var(--sans);color:var(--muted)}.cm-n{font:800 26px/1.2 "Archivo Cond",var(--sans);margin-top:4px}.cm-n small{font:400 14px var(--sans)}
.cm-v{font:700 18px/1.3 var(--sans);margin-top:2px}.cm-v small{font:400 14px var(--sans);color:var(--muted)}
.cm-bar{height:8px;background:#EEF2F0;border-radius:6px;margin-top:8px;overflow:hidden}.cm-bar i{display:block;height:100%;width:0;border-radius:6px;transition:width 1.1s cubic-bezier(.16,1,.3,1) .3s}
.fig.in .cm-bar i{width:var(--w)}
.cm-s{font-size:14px;color:var(--muted);margin-top:6px}.cm-sum{font-size:15px;color:var(--muted);margin:12px 0 0}
/* prompt e mensagem */
.flow .col{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px}.flow .col.no{background:#FDEEEA;border-color:#F3C6BA}
.flow ul{margin:0;padding-left:18px;font-size:15.5px}.flow li{margin:4px 0}
.prompt{margin-top:18px}
pre.mono{font:400 14px/1.55 var(--mono);background:#0D1B2A;color:#DCE6EC;border-radius:14px;padding:16px 18px;white-space:pre-wrap;word-break:break-word;margin:0 0 8px}
pre.mono .k{border-bottom-color:#4E6A84;color:#7FE8C4}
.mail{border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#fff}
.mail-h{padding:12px 16px;border-bottom:1px solid var(--line);font-weight:700;font-size:16px}.mail-h .lab{font:600 14px var(--sans);text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-right:8px}
.mail-b{padding:14px 16px 4px;font-size:15.5px;line-height:1.55}
.mail-cta{margin:6px 16px 16px;display:inline-block;background:var(--vital);color:var(--ink);font-weight:700;border-radius:999px;padding:9px 18px;font-size:15.5px}
.quote{background:var(--ink);color:#EEF3F1;border-radius:16px;padding:20px 24px;font-size:17px;line-height:1.6;margin:18px 0}
.quote .ql2{display:block;font:700 14px/1 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:#7FE8C4;margin-bottom:10px}
.quote .k{border-bottom-color:#4E6A84}
.warn{color:var(--risco);font-weight:600;font-size:14px}
.gloss{display:grid;grid-template-columns:150px 1fr;gap:8px 14px;margin:0;font-size:15.5px;line-height:1.45}.gloss dt{font-weight:700}.gloss dd{margin:0;color:var(--muted)}
.src{margin-top:26px;padding-top:12px;border-top:1px solid var(--line);font-size:14px;line-height:1.5;color:var(--muted)}.src b{color:var(--ink)}
/* animação: só com propósito, sempre função do rolar */
.w{opacity:0;transform:scale(.3);transform-box:fill-box;transform-origin:center;transition:opacity .35s ease var(--d),transform .45s cubic-bezier(.16,1,.3,1) var(--d)}
.fig.in .w{opacity:1;transform:none}
.bub{opacity:0;transform:scale(.2);transform-box:fill-box;transform-origin:center;transition:opacity .5s ease var(--d),transform .8s cubic-bezier(.16,1,.3,1) var(--d)}
.fig.in .bub{opacity:1;transform:none}
.z rect{transform:scaleX(0);transform-box:fill-box;transform-origin:left;transition:transform 1.2s cubic-bezier(.65,0,.35,1) var(--d)}
.z text,.z line{opacity:0;transition:opacity .5s ease calc(var(--d) + .7s)}
.fig.in .z rect{transform:none}.fig.in .z text,.fig.in .z line{opacity:1}
.pin{opacity:0;transform:translateY(-14px);transition:opacity .5s ease var(--d),transform .7s cubic-bezier(.16,1,.3,1) var(--d)}
.fig.in .pin{opacity:1;transform:none}
.draw{stroke-dasharray:var(--len,3000);stroke-dashoffset:var(--len,3000);transition:stroke-dashoffset 1.8s cubic-bezier(.65,0,.35,1) var(--d,0ms)}
.fig.in .draw,.cover .draw{stroke-dashoffset:0}
.bar{opacity:0;transition:opacity .45s ease var(--d)}.bar rect{transform:scaleY(0);transform-box:fill-box;transform-origin:bottom;transition:transform .7s cubic-bezier(.16,1,.3,1) var(--d)}
.fig.in .bar{opacity:1}.fig.in .bar rect{transform:none}
.gbar rect{transform:scaleX(0);transform-box:fill-box;transform-origin:left;transition:transform .9s cubic-bezier(.65,0,.35,1) var(--d)}
.fig.in .gbar rect{transform:none}
.fade{opacity:0;transition:opacity .8s ease var(--d)}.fig.in .fade{opacity:1}
.runner{opacity:0;transition:opacity .4s ease 1.6s}.fig.in .runner{opacity:1}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}.w,.bub,.pin,.bar,.fade,.runner,.z text,.z line{opacity:1!important;transform:none!important}
.z rect,.bar rect,.gbar rect{transform:none!important}.draw{stroke-dashoffset:0!important}.cm-bar i{width:var(--w)!important}.runner{display:none}}
@media (max-width:1100px){.toc{display:none}main{margin-left:0;padding:16px}.sheet,.cover{padding:28px 20px}.tiles{grid-template-columns:repeat(2,1fr)}
.grid2,.grid3,.cards,.waffle-wrap,.cm,.leg2,.gloss{grid-template-columns:1fr}ul.cols2{columns:1}.cm-h:first-child{display:none}.cv-logo{width:150px}h2{font-size:24px}.cv-map{grid-template-columns:1fr}.cover h1{font-size:38px}table.t{display:block;overflow-x:auto}}
@media print{.toc{display:none}main{margin:0;padding:0}.sheet,.cover{break-before:page;box-shadow:none;border:none}.w,.bub,.pin,.bar,.fade,.z text,.z line{opacity:1!important;transform:none!important}.z rect,.bar rect,.gbar rect{transform:none!important}.draw{stroke-dashoffset:0!important}.cm-bar i{width:var(--w)!important}}
"""

JS = r"""
(function(){
  document.querySelectorAll('path.draw').forEach(function(p){try{var L=Math.ceil(p.getTotalLength());p.style.setProperty('--len',L);p.style.strokeDasharray=L;}catch(e){}});
  var cp=document.getElementById('cvpath');
  if(cp){var L=cp.getTotalLength();document.querySelectorAll('.cvm').forEach(function(m,i){var pt=cp.getPointAtLength(L*parseFloat(m.dataset.f));
    m.setAttribute('transform','translate('+pt.x+' '+pt.y+')');setTimeout(function(){m.classList.add('on')},300+i*350);});}
  var figs=document.querySelectorAll('.fig');
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}})},{threshold:0.28});
    figs.forEach(function(f){io.observe(f)});
  } else {figs.forEach(function(f){f.classList.add('in')});}
  var links=[].slice.call(document.querySelectorAll('.toc a')), secs=links.map(function(a){return document.querySelector(a.getAttribute('href'))});
  var bar=document.querySelector('.toc .prog i');
  function onScroll(){var y=window.scrollY+140, idx=0;secs.forEach(function(s,i){if(s&&s.offsetTop<=y)idx=i});
    links.forEach(function(a,i){a.classList.toggle('on',i===idx)});
    var h=document.documentElement.scrollHeight-window.innerHeight; if(bar)bar.style.width=(h>0?Math.min(100,window.scrollY/h*100):0)+'%';}
  window.addEventListener('scroll',onScroll,{passive:true});onScroll();
  if(location.hash==='#estatico'){figs.forEach(function(f){f.classList.add('in')});}
})();
"""


# ----------------------------------------------------------------------------------------------------------------
# 5. Fontes subset em base64 (offline)
# ----------------------------------------------------------------------------------------------------------------
FACES = [("Archivo", 400, "normal", "Archivo-Regular.ttf"), ("Archivo", 600, "normal", "Archivo-SemiBold.ttf"),
         ("Archivo", 700, "normal", "Archivo-Bold.ttf"), ("Archivo", 800, "normal", "Archivo-ExtraBold.ttf"),
         ("Archivo", 800, "italic", "Archivo-ExtraBoldItalic.ttf"), ("Archivo Cond", 800, "normal", "Archivo-ExtraBoldCond.ttf"),
         ("JetBrains Mono", 400, "normal", "JetBrainsMono-Regular.ttf")]


def fontes_css(texto: str) -> str:
    chars = set(texto) | set("0123456789.,;:%R$−-–—×·()[]{}/+*=<>≥≤→←…“”‘’'\"?!ªºáàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ ")
    uni = sorted({ord(c) for c in chars if ord(c) >= 32})
    out = []
    for fam, w, st, arq in FACES:
        p = FONTES / arq
        if not p.exists():
            continue
        f = TTFont(str(p))
        opt = ft_subset.Options()
        opt.flavor = "woff"
        opt.layout_features = ["kern", "liga", "tnum", "lnum", "calt"]
        opt.name_IDs = ["*"]
        opt.notdef_outline = True
        s = ft_subset.Subsetter(opt)
        s.populate(unicodes=uni)
        s.subset(f)
        buf = io.BytesIO()
        f.flavor = "woff"
        f.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        out.append(f'@font-face{{font-family:"{fam}";font-weight:{w};font-style:{st};font-display:block;'
                   f'src:url(data:font/woff;base64,{b64}) format("woff")}}')
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------------------
# 6. Montagem
# ----------------------------------------------------------------------------------------------------------------
def main() -> None:
    cap = capa()
    for f in (s1, s2, s3, s4, s5, s6, s7, s8, s9):
        f()
    anx = anexo()
    toc = "".join(f'<li><a href="#{sid}">{esc(lab)}</a></li>' for sid, lab, _ in SECOES) + '<li><a href="#anexo">Anexo · Glossário</a></li>'
    corpo = cap + "".join(h for _, _, h in SECOES) + anx
    corpo = corpo.replace("{N_USADAS}", fnum(len(USADAS)))
    nav = (f'<nav class="toc" aria-label="Sumário"><div class="brand"><i></i>Vitaliza</div>'
           f'<p class="tsub">Plano de Intervenção de Risco (Churn) · Grupo 12 · S10</p><ol>{toc}</ol>'
           f'<div class="prog"><i></i></div><p class="legenda"><span class="h">H</span> = hipótese do grupo. Números com sublinhado pontilhado: passe o mouse para ver a chave do results.json.</p></nav>')
    pagina = (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
              f'<title>Plano de Intervenção · Vitaliza</title><meta name="description" content="Plano de Intervenção de Risco (Churn) da Vitaliza: segmentos, playbook, testes, ROI e governança. Grupo 12, Inteli, S10.">'
              f'<style>/*FONTES*/\n{CSS}</style></head><body>{nav}<main>{corpo}</main><script>{JS}</script></body></html>')
    pagina = pagina.replace("/*FONTES*/", fontes_css(pagina))
    SAIDA.write_text(pagina, encoding="utf-8")
    QA.mkdir(exist_ok=True)
    (QA / "chaves_faltantes.txt").write_text("\n".join(FALTANTES) + ("\n" if FALTANTES else ""), encoding="utf-8")
    (QA / "chaves_usadas.txt").write_text("\n".join(sorted(USADAS)) + "\n", encoding="utf-8")
    print(f"OK {SAIDA.name}: {SAIDA.stat().st_size / 1024:.0f} KB · seções {len(SECOES)} · chaves usadas {len(USADAS)} · faltantes {len(FALTANTES)}")
    for k in FALTANTES:
        print("  FALTA", k)


if __name__ == "__main__":
    main()
