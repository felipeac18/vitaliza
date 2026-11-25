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
    cols, cel = 40, 17
    pts, k = [], 0
    for gi, nc in enumerate(base):
        cor, forma = grupos[gi][3], grupos[gi][4]
        for _ in range(nc):
            x, y = 14 + (k % cols) * cel, 14 + (k // cols) * cel
            dl = f'style="--d:{k * 9}ms"'
            if forma == "ring":
                pts.append(f'<circle class="w" {dl} cx="{x}" cy="{y}" r="6.2" fill="none" stroke="{cor}" stroke-width="2.6"/>')
            elif forma == "hold":
                pts.append(f'<circle class="w" {dl} cx="{x}" cy="{y}" r="7.4" fill="{cor}" stroke="{COR["ink"]}" stroke-width="1.6"/>')
            elif forma == "x":
                pts.append(f'<g class="w" {dl}><circle cx="{x}" cy="{y}" r="7.4" fill="{cor}"/><path d="M{x-3.5} {y-3.5}l7 7m0-7l-7 7" stroke="#fff" stroke-width="1.8"/></g>')
            else:
                pts.append(f'<circle class="w" {dl} cx="{x}" cy="{y}" r="7.4" fill="{cor}"/>')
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
               "os pontos se acendem na ordem da regra: ação barata, cupom, testes, quem mede e, por último, quem fica de fora de propósito.",
               corpo)


def fig_quadrante() -> str:
    W, Hh, ml, mr, mt, mb = 940, 520, 78, 16, 14, 58
    x0, x1, y0, y1 = 0.7, 2.0, -11000, 50000
    sx = lambda v: ml + (v - x0) / (x1 - x0) * (W - ml - mr)
    sy = lambda v: Hh - mb - (v - y0) / (y1 - y0) * (Hh - mt - mb)
    lst = D["segmentos"]["lista"]
    media = dv(lambda t, n: t / n, ["segmentos.valor_em_risco_total_brl", "segmentos.n_segmentos"]) or 0
    ordem = sorted(range(len(lst)), key=lambda i: lst[i]["lift"])
    g = []
    fx = V("segmentos.regras.faixa_alto_lift") or 1.15
    xm, ym, x1m = sx(fx), sy(media), sx(1.0)
    g.append(f'<rect x="{xm}" y="{mt}" width="{W - mr - xm}" height="{Hh - mb - mt}" fill="#FDEEEA"/>')
    g.append(f'<rect x="{ml}" y="{mt}" width="{xm - ml}" height="{ym - mt}" fill="#EAF6F1"/>')
    g.append(f'<rect x="{x1m}" y="{ym}" width="{xm - x1m}" height="{Hh - mb - ym}" fill="#FFF6DB"/>')
    g.append(f'<rect x="{ml}" y="{ym}" width="{x1m - ml}" height="{Hh - mb - ym}" fill="#F3F5F4"/>')
    g.append(f'<line x1="{x1m}" x2="{x1m}" y1="{ym}" y2="{Hh - mb}" stroke="{COR["muted"]}" stroke-dasharray="3 4"/>')
    ocup = []   # caixas ocupadas (x0, y0, x1, y1)
    for txt, x, y, a in [("PRIORIZAR · faixa alta: intervir já", W - mr - 10, mt + 22, "end"),
                         ("PROTEGER · valor alto", ml + 10, ym - 10, "start"),
                         ("MANTER", (x1m + xm) / 2 + 30, Hh - mb - 12, "middle"),
                         ("MONITORAR", ml + 10, Hh - mb - 12, "start")]:
        w = len(txt) * 8.6
        bx = x - w if a == "end" else x - w / 2 if a == "middle" else x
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
    lab_fx = f"faixa alta do modelo (lift ≥ {fnum(fx, 2)})"
    ocup.append((xm + 4, Hh - mb - 48, xm + 12 + len(lab_fx) * 7.6, Hh - mb - 30))
    g.append(f'<text x="{xm + 6}" y="{Hh - mb - 34}" class="axs">{lab_fx}</text>')
    # linhas de referência também são obstáculos: rótulo nenhum fica cortado por elas
    ocup += [(xm - 3, mt, xm + 3, Hh - mb), (xm, ym - 3, W - mr, ym + 3)]
    bolhas = []
    for i in range(len(lst)):
        s = lst[i]
        cx, cy = sx(s["lift"]), sy(s["valor_em_risco_brl"])
        rr = 6 + math.sqrt(s["n"]) * 0.45 + (7 if s["segmento_id"] == "pausa" else 0)
        bolhas.append((cx, cy, rr))
        ocup.append((cx - rr - 2, cy - rr - 2, cx + rr + 2, cy + rr + 2))

    def livre(b):
        if b[0] < ml + 2 or b[2] > W - 2 or b[1] < mt or b[3] > Hh - mb - 2:
            return False
        return all(b[2] <= o[0] or b[0] >= o[2] or b[3] <= o[1] or b[1] >= o[3] for o in ocup)

    rot = {}
    for i in sorted(range(len(lst)), key=lambda i: (lst[i]["segmento_id"] not in ("pausa", "corrida_5k"), lst[i]["lift"])):  # aglomerado primeiro, depois da esquerda para a direita
        s = lst[i]
        cx, cy, rr = bolhas[i]
        l1, l2 = s["segmento"], f'{fnum(s["n"])} · {brl_txt(s["valor_em_risco_brl"], True)}'
        w = max(len(l1) * 9.7, len(l2) * 8.3)
        escolha = None
        for ext in (12, 20, 30, 42, 56, 72, 90, 110):
            d = rr + ext
            cands = [(d, 0, "start"), (-d, 0, "end"), (0, -(rr + ext + 20), "middle"), (0, rr + ext + 16, "middle"),
                     (d * .75, -d * .75, "start"), (-d * .75, -d * .75, "end"), (d * .75, d * .75, "start"), (-d * .75, d * .75, "end"),
                     (-rr, rr + ext + 16, "start"), (-rr, -(rr + ext + 20), "start"), (rr, -(rr + ext + 20), "end"), (rr, rr + ext + 16, "end")]
            pref = {"pausa": [3, 7, 6], "corrida_5k": [5, 1, 2]}.get(s["segmento_id"], [])
            cands = [cands[j] for j in pref] + [c for j, c in enumerate(cands) if j not in pref]
            for dx, dy, anc in cands:
                tx, ty = cx + dx, cy + dy
                bx = tx if anc == "start" else tx - w if anc == "end" else tx - w / 2
                box = (bx - 4, ty - 16, bx + w + 4, ty + 24)
                if livre(box):
                    escolha = (tx, ty, anc, box, ext)
                    break
            if escolha:
                break
        if not escolha:
            print("  aviso: rótulo sem lugar livre na figura 2:", l1)
            tx = cx + rr + 10
            if tx + w > W - 4:
                escolha = (cx - rr - 10, cy + 5, "end", (cx - rr - 12 - w, cy - 11, cx - rr - 8, cy + 27), 12)
            else:
                escolha = (tx, cy + 5, "start", (tx - 2, cy - 11, tx + w + 2, cy + 27), 12)
        tx, ty, anc, box, ext = escolha
        ocup.append(box)
        rot[i] = (tx, ty, anc, ext, l1, l2, box)
    for rank, i in enumerate(ordem):
        s = lst[i]
        cx, cy, rr = bolhas[i]
        if s["segmento_id"] == "pausa":
            rr -= 7
        q = QUAD[quadrante_de(s["segmento_id"])][1]
        tx, ty, anc, ext, l1, l2, bxx = rot[i]
        dl = f'style="--d:{200 + rank * 140}ms"'
        ring = (f'<circle cx="{cx}" cy="{cy}" r="{rr + 6}" fill="none" stroke="{COR["pulso"]}" stroke-width="2.4" stroke-dasharray="4 3"/>'
                if s["segmento_id"] == "pausa" else "")
        lead = ""
        if ext > 12:
            # a linha guia termina na borda da caixa do rótulo, nunca atravessa o texto
            px = min(max(cx, bxx[0] + 4), bxx[2] - 4)
            py = min(max(cy, bxx[1] + 4), bxx[3] - 4)
            dx_, dy_ = px - cx, py - cy
            dist = math.hypot(dx_, dy_) or 1
            if dist > rr + 6:
                lead = (f'<line x1="{cx + rr * dx_ / dist:.1f}" y1="{cy + rr * dy_ / dist:.1f}" x2="{px:.1f}" y2="{py:.1f}" '
                        f'stroke="{COR["muted"]}" stroke-width="1"/>')
        g.append(f'<g class="bub" {dl}>{ring}<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="{q}" fill-opacity=".75" stroke="#fff" stroke-width="1.5"/>{lead}'
                 f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anc}" class="bl">{esc(l1)}</text>'
                 f'<text x="{tx:.1f}" y="{ty + 18:.1f}" text-anchor="{anc}" class="bs">{esc(l2)}</text></g>')
    for j in range(len(lst)):
        USADAS.update({SK(lst[j]["segmento_id"], c) for c in ("lift", "valor_em_risco_brl", "n", "segmento")})
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Quadrante valor por risco dos 11 segmentos">{"".join(g)}</svg>'
    return fig(2, "Valor × Risco dos 11 segmentos do modelo (bolha = pagantes; anel tracejado = Em pausa, cujos anuais parados ficam em silêncio: “Não acordar”)",
               "as bolhas entram em ordem crescente de risco previsto; a altura mostra que o valor em risco não acompanha o risco.",
               svg)


def fig_regua() -> str:
    W, Hh, ml, mr = 940, 326, 40, 40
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
    ys = {1: 224, 0: 252, 2: 280}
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
               "cada faixa nasce no corte do seu canal; C3 tem score maior que C2 e recebe silêncio: score sem contexto engana.",
               svg)


def fig_poder() -> str:
    W, Hh, ml, mr, mt, mb = 940, 282, 70, 30, 16, 54
    x0, x1 = 1, 8
    sx = lambda v: ml + (v - x0) / (x1 - x0) * (W - ml - mr)
    sy = lambda v: Hh - mb - (v - 0.5) / 0.5 * (Hh - mt - mb)
    g = []
    for v in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{sy(v)}" y2="{sy(v)}" stroke="{"#9AA6AF" if v == 0.8 else "#E4E9E6"}" stroke-width="{1.6 if v == 0.8 else 1}" {"stroke-dasharray=" + chr(34) + "6 4" + chr(34) if v == 0.8 else ""}/>'
                 f'<text x="{ml - 10}" y="{sy(v) + 5}" text-anchor="end" class="ax">{fnum(v * 100)}%</text>')
    g.append(f'<text x="{sx(2.6)}" y="{sy(0.8) - 8}" class="axs">80%: mínimo para concluir</text>')
    for c in range(1, 9):
        g.append(f'<text x="{sx(c)}" y="{Hh - mb + 24}" text-anchor="middle" class="ax">{c}</text>')
    g.append(f'<text x="{(ml + W - mr) / 2}" y="{Hh - 12}" text-anchor="middle" class="axt">Ciclos de 60 dias acumulados no teste</text>')
    g.append(f'<text transform="translate(18 {(mt + Hh - mb) / 2}) rotate(-90)" text-anchor="middle" class="axt">P(adotar | efeito de interesse)</text>')
    series = [("e1", "E1", "cupom × desafio (mensal acima de t*)", COR["sold"]), ("e2", "E2", "WhatsApp × só e-mail", COR["valor"]),
              ("e3", "E3", "ligação do CS × só e-mail", COR["risco"]), ("e5", "E5", "conteúdo por segmento", COR["vs"]), ("holdout", "H", "holdout: política × nada", COR["ink"])]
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
            dy = {"e1": 26, "e2": 26, "e3": 24, "e5": -14, "holdout": -12}[e]
            dx = {"e5": 26}.get(e, 0)
            g.append(f'<g class="pin" style="--d:{1300 + j * 300}ms"><circle cx="{sx(cc)}" cy="{sy(vv)}" r="8" fill="{cor}"/>'
                     f'<text x="{sx(cc) + dx}" y="{sy(vv) + dy}" text-anchor="middle" class="pl" fill="{cor}">{tag}</text></g>')
        ciclos = RN(f"experimentos_v2.{e}.ciclos_para_concluir")
        leg.append(f'<li><i style="background:{cor}"></i><div><b>{tag}</b><br><span>{ciclos} ciclo(s) · semana {RW(f"experimentos_v2.{e}.semana_conclusao")} · P(adotar) {RP(f"experimentos_v2.{e}.p_adotar_na_conclusao", 0)}</span></div></li>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Probabilidade de concluir cada teste por ciclo">{"".join(g)}</svg>'
    legenda = ""
    return fig(4, "Quanto tempo cada teste leva para concluir com 80% de chance (gate pré-registrado: IC80% unilateral)",
               "cada ciclo soma pessoas ao teste; o ponto marcado é onde a chance de adotar um efeito real passa de 80%.",
               svg, legenda)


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
  <div class="cv-top"><div class="cv-logo">{logo}</div><div class="cv-meta"><b>Grupo 12</b> · Felipe Cordeiro, Luca Gatti, João Henrique Leão, Allan Serapião<br>MBA em IA e Dados · Inteli · dez/2026 · carteira de 30/09/2026, {RN("politica_v2.carteira.resumo.n")} pagantes</div></div>
  <div class="cv-eyebrow">Plano de Intervenção de Risco (Churn) · Trilha de Negócios · Entrega final S10</div>
  <h1>Quem recebe o quê, quando, e como medimos</h1>
  <p class="cv-sub">Segmentos vindos do modelo, playbook com drivers testáveis, experimentos com poder declarado e o ROI da retenção.</p>
  {rota}
  <div class="cv-map"><div><b>Board Deck</b> decide<br><code>Vitaliza_Board_Deck.html</code></div><div class="on"><b>Este Plano</b> executa<br><code>Vitaliza_Plano_de_Intervencao.html</code></div><div><b>Excel</b> faz a conta<br><code>Vitaliza_Modelo_de_ROI.xlsx</code></div></div>
  <p class="cv-ver">Versão dos números: enunciado + dados entregues (CAC de {RB(r + ".kpi_cac_base")}; CRM de {RB("roi_v2.orcamento.orcamento_mes_brl")} por mês). Com a régua do “case v2” da Aula 7 (LTV de {RB(r + ".ltv_v2_brl")}, CAC de {RB(r + ".kpi_cac_v2")}), o corte do cupom iria a {RD(r + ".t_star_v2")}, dentro da faixa: a decisão não muda. Passe o mouse num número para ver a chave no <code>results.json</code>.</p>
</header>"""


def s1():
    r = "politica_v2.carteira.resumo"
    tiles = [
        (RN("threshold.cobertura.clientes_ciclo"), "clientes por ciclo recebem o desafio grátis", f"{RP('threshold.cobertura.pct_ativos')} dos ativos"),
        (RN("threshold.cupom.clientes_ciclo"), f"acima de t* = {RD('threshold.cupom.t_operacional')} entram no teste do cupom", f"{RN(r + '.cupons')} recebem o cupom (E1, 50/50)"),
        (RN("politica_v2.silencio.canonico"), "anuais parados ficam em silêncio", "o contato faz esse grupo sair mais"),
        (RB("roi_v2.regime.lucro_mes_brl", True), "de lucro econômico por mês em regime", f"ROI de {RX('roi_v2.regime.roi_lucro_sobre_custo_total')}"),
        (RB("roi_v2.ciclo.custo_por_retido_caixa_brl", False, 2), "de custo de caixa por retido", f"CAC: {RB('roi_v2.sensibilidade_v2.kpi_cac_base')}"),
    ]
    th = "".join(f'<div class="tile"><div class="tn">{a}</div><div class="tl">{b}</div><div class="ts">{c}</div></div>' for a, b, c in tiles)
    corpo = f"""
<div class="tiles">{th}</div>
<div class="grid2">
 <div class="box ask"><h3>O que o Conselho aprova (<code>Vitaliza_Board_Deck.html</code>, slide 4)</h3>
  <p><b>10 semanas</b> com reserva de até {RB("roi_v2.orcamento.reservado_mes_brl")}/mês ({RP("roi_v2.orcamento.fracao_reservada_mes")} do CRM; esperado {RB("roi_v2.orcamento.esperado_mes_brl")}, com IA), <b>holdout de 10%</b> e <b>silêncio</b> para o anual parado. Semana 10: gate de segurança; valor na semana {RW("experimentos_v2.holdout.semana_conclusao")}.</p></div>
 <div class="box honest"><h3>Onde está o valor, sem exagero</h3>
  <p>A <b>regra econômica</b> evita {der(lambda v: -v, ["politica_v2.comparacao.carteira.ingenua_menos_so_estrato_brl"], lambda v: brl_txt(v, True))} por ciclo contra cupom para todo o mensal. O <b>score</b> soma {RB("politica_v2.onde_o_modelo_paga.cupom.delta_brl", False)} por ciclo (IC90 {RIC("politica_v2.onde_o_modelo_paga.cupom.ic90", "brl")}: pode ser zero) e vale até {RB("politica_v2.onde_o_modelo_paga.canal_escasso.delta_brl", True)} se o E2 ou o E3 provarem efeito. Devolve {RP("roi_v2.dimensionamento.pct_churn_devolvido_60d")} do churn da janela: alavanca, não solução.</p></div>
</div>
{fig_waffle()}"""
    secao("s1", "1", "Sumário executivo", "SUMÁRIO EXECUTIVO",
          f"Com {RP('roi_v2.orcamento.fracao_esperada_mes', 0)} do CRM: desafio para quase todos, cupom só no topo do mensal, silêncio para quem o contato acorda",
          f"Cada cliente recebe uma decisão por ciclo de 60 dias; o que ainda não sabemos, os testes respondem nas semanas {RW('experimentos_v2.e3.semana_conclusao')}, {RW('experimentos_v2.e2.semana_conclusao')} e {RW('experimentos_v2.e1.semana_conclusao')}. A tese e a objeção estão no Board Deck; a conta, no Excel.",
          corpo, 1, fonte("results.json → politica_v2.carteira.resumo, threshold.cobertura/cupom, roi_v2.regime/ciclo/orcamento/dimensionamento, politica_v2.comparacao/onde_o_modelo_paga",
                          "notebook 17_politica_v2"))


SEGS = ["perdendo", "corrida_prova", "corrida_longa", "pedal", "corrida_10k", "caminhada", "corrida_5k", "estudio", "forca", "companhia", "pausa"]

# Quadrantes no vocabulário da Aula 7, coerentes com a decisão da célula. Risco "alto" = faixa alta do modelo
# (lift ≥ segmentos.regras.faixa_alto_lift); valor "alto" = acima do valor médio por segmento.
QUAD = {"Priorizar": ("Intervir já: desafio de retomada; cupom só acima de t*; topo da fila nos testes de canal", COR["risco"], "q-priorizar", "Intervir já"),
        "Proteger": ("Proteger o valor: desafio com o gancho do segmento; cupom só acima de t*; vigiar fadiga", COR["ret"], "q-proteger", "Intervir barato"),
        "Manter": ("Desafio padrão por e-mail + push", "#E3A400", "q-manter", "Desafio padrão"),
        "Monitorar": ("Desafio leve; observar no holdout antes de gastar mais", COR["neutro"], "q-monitorar", "Desafio leve"),
        "Não acordar": ("Silêncio para o anual parado; os ativos do segmento seguem a regra comum", COR["pulso"], "q-naoacordar", "Silêncio nos parados"),
        "A validar": ("Teste E4 no R ativo; deixar ir o R parado", COR["valor"], "q-validar", "Teste E4")}


def quadrante_de(sid):
    if sid == "pausa":
        return "Não acordar"
    s = D["segmentos"]["lista"][seg_idx(sid)]
    media = D["segmentos"]["valor_em_risco_total_brl"] / D["segmentos"]["n_segmentos"]
    # risco manda: a faixa alta do modelo é Priorizar qualquer que seja o valor; abaixo dela, o valor separa
    # Proteger (valor alto) de Manter (risco ≥ média) e Monitorar (risco abaixo da média)
    if s["lift"] >= D["segmentos"]["regras"]["faixa_alto_lift"]:
        return "Priorizar"
    if s["valor_em_risco_brl"] >= media:
        return "Proteger"
    return "Manter" if s["lift"] >= 1 else "Monitorar"


def chip(q):
    return f"<span class='q {QUAD[q][2]}'>{q}</span>"


def tabela_quadrantes() -> str:
    lst = D["segmentos"]["lista"]
    tot = V("segmentos.valor_em_risco_total_brl") or 1
    grupos = {}
    for sid in SEGS:
        grupos.setdefault(quadrante_de(sid), []).append(sid)
    linhas = []
    for q in ["Priorizar", "Proteger", "Manter", "Monitorar", "Não acordar"]:
        sids = grupos.get(q, [])
        if not sids:
            continue
        ks_n = [SK(x, "n") for x in sids]
        ks_v = [SK(x, "valor_em_risco_brl") for x in sids]
        nomes = ", ".join(RT(SK(x, "segmento")) for x in sids)
        n = der(lambda *a: sum(a), ks_n, fnum)
        v = der(lambda *a: sum(a), ks_v, lambda x: brl_txt(x, True))
        pv = der(lambda *a: sum(a) / tot, ks_v, lambda x: fnum(x * 100, 1) + "%")
        linhas.append(f"<tr><td>{chip(q)}</td><td>{nomes}</td><td class='r'>{n}</td><td class='r'><b>{v}</b><br><small>{pv}</small></td><td>{QUAD[q][0]}</td></tr>")
    return ("<table class='t sm'><thead><tr><th>Quadrante</th><th>Segmentos</th><th class='r'>Pagantes</th><th class='r'>R$ em risco<br>(% do total)</th><th>Decisão</th></tr></thead>"
            f"<tbody>{''.join(linhas)}</tbody></table>")


def s2():
    linhas = []
    for sid in SEGS:
        q = quadrante_de(sid)
        linhas.append(f"<tr><td><a href='#seg-{sid}'><b>{RT(SK(sid, 'segmento'))}</b></a></td>"
                      f"<td class='r'>{RN(SK(sid, 'n'))}</td><td class='r'>{RP(SK(sid, 'p_P1'))}</td><td class='r'>{RP(SK(sid, 'p_P2'))}</td>"
                      f"<td class='r'>{RX(SK(sid, 'lift'), 2)}</td><td class='r'>{RB(SK(sid, 'valor_em_risco_brl'), True)}</td>"
                      f"<td>{chip(q)}</td><td class='dec'>{QUAD[q][3]}</td></tr>")
    linhas.append(f"<tr><td><a href='#seg-R'><b>R · renovação desligada</b></a></td><td class='r'>{der(lambda a, b, c: a + b + c, ['politica_v2.carteira.resumo.por_fila_acao.R | contatar', 'politica_v2.carteira.resumo.por_fila_acao.R | deixar ir', 'politica_v2.carteira.resumo.por_fila_acao.R | holdout'], fnum)}</td>"
                  f"<td class='r'>—</td><td class='r'>—</td><td class='r'>—</td><td class='r'>—</td><td>{chip('A validar')}</td><td class='dec'>{QUAD['A validar'][3]}</td></tr>")
    fases = []
    for f in ["Chegando (até 6 meses)", "Firmando (6 a 24 meses)", "Veterano (2 anos ou mais)"]:
        b = f"plano_s10.segmentos.fases.por_fase.{f}"
        fases.append(f"<b>{RT(b + '.nome')}</b> ({RT(b + '.faixa_meses')}): {RN(b + '.n')} pagantes, risco {RP(b + '.p_P1')} no mensal, {RP(b + '.pct_top_300', 0)} do topo 300; {RT(b + '.gancho')}")
    fa = "segmentos.faixas.alto"
    corpo = f"""
<div class="box crit"><h3>Critério de valor (declarado)</h3>
<p><b>Valor em risco</b> = soma, cliente a cliente, de <i>risco previsto × valor de reter</i>; valor de reter = φ {H()} × LTV de 12 meses líquido de taxa e custo de servir ({RB("threshold.valor_reter.P1_mix_brl", False, 2)} no mensal, {RB("threshold.valor_reter.P2_mix_brl", False, 2)} no anual). <b>Risco alto</b> = faixa alta do modelo (lift ≥ {RD("segmentos.regras.faixa_alto_lift")}); <b>valor alto</b> = acima da média por segmento. Idade e gênero não entram.</p></div>
{fig_quadrante()}


{tabela_quadrantes()}
<p class="note">Públicos: <b>P1</b> mensal ativo; <b>P2</b> anual com renovação ligada; <b>parado</b> = anual sem treino há 2 meses; <b>R</b> = renovação já desligada ({der(lambda a, b, c: a + b + c, ['politica_v2.carteira.resumo.por_fila_acao.R | contatar', 'politica_v2.carteira.resumo.por_fila_acao.R | deixar ir', 'politica_v2.carteira.resumo.por_fila_acao.R | holdout'], fnum)}; fora da matriz, {chip("A validar")} pelo E4). A oferta segue o público porque foi ele que reagiu diferente em agosto: desafio −{RPP("campanha.mensal_desafio.efeito")} no mensal, −{RPP("campanha.anual_ligado_ativo_desafio.efeito")} no anual ativo e <b>+{RPP("campanha.anual_ligado_parado_qualquer.efeito")}</b> no anual parado.</p>
<p class="note"><b>Tempo de casa, o segundo eixo (muda o tom, nunca o incentivo):</b> {" · ".join(fases)}</p>"""
    secao("s2", "2", "Quem é alvo", "QUEM É ALVO",
          f"A faixa alta de risco reúne {RP(fa + '.pct_base', 0)} da base e {RP(fa + '.pct_valor_em_risco')} do valor em risco; o resto está espalhado, então a ação barata cobre quase todos",
          "O risco previsto diz onde agir com mais força; o valor em risco mora sobretudo nos grupos grandes (Estúdio, Corredor de 10 km). Cada célula do quadrante tem uma decisão, e o anual parado sai da matriz: ele não se intervém, se deixa quieto.",
          corpo, 2, fonte("results.json → segmentos.lista/faixas/regras/valor_em_risco_total_brl, threshold.valor_reter, plano_s10.segmentos.fases, politica_v2.carteira.resumo, campanha.*",
                          "notebooks 16_segmentos_risco e 17_politica_v2"))


# Drivers [H] em 1 frase · métrica · refuta se (o Plano é o dono desta explicação)
DRIVERS = {
    "perdendo": ("Uma quebra de rotina (lesão, viagem, fim de ciclo) sem retomada em 2 a 3 semanas leva à saída.",
                 "tendência de treino; retomada de 2 treinos em 14 dias após o contato",
                 "quem retoma 2 treinos sai tanto quanto quem não retoma"),
    "corrida_prova": ("Passada a prova, some o motivo para pagar.",
                      "saída em 60 dias após a prova × quem tem prova por vir",
                      "quem já passou da prova não sai mais (IC95% inclui zero)"),
    "corrida_longa": ("Quer evolução e métrica e compara com apps de corrida dedicados.",
                      "renovação após o pico de volume; adesão ao longão guiado",
                      "quem completa o desafio de volume sai tanto quanto quem não completa"),
    "pedal": ("O uso cai fora da temporada e o app compete com o ciclocomputador.",
              "uso e saída por mês do ano contra os demais segmentos",
              "a saída do ciclista não varia com a estação mais que a dos outros"),
    "corrida_10k": ("Platô: corre sempre o mesmo, perde a novidade e fica sensível a preço no mensal.",
                    "variação de ritmo e volume em 3 meses; resposta ao cupom no E1",
                    "quem evolui sai tanto quanto quem está em platô"),
    "caminhada": ("Para caminhar, um app gratuito parece bastar.",
                  "uso de recursos pagos (vídeo, plano) em 60 dias",
                  "quem usa recurso pago sai tanto quanto quem não usa"),
    "corrida_5k": ("Hábito frágil: poucas sessões por semana, fácil de trocar.",
                   "sessões por semana nas 4 semanas após o contato",
                   "subir de patamar não reduz a saída"),
    "estudio": ("A mudança de catálogo de abr/26 (funcional → HIIT) tirou novidade de quem treina em casa.",
                "saída antes × depois de abr/26 contra os outros segmentos (diferença em diferenças)",
                "a diferença em diferenças é zero, com IC"),
    "forca": ("Sai quando a biblioteca de treinos se repete.",
              "saída antes × depois de um ciclo novo de treinos",
              "a saída não muda após o ciclo novo"),
    "companhia": ("Fica enquanto o grupo fica; o risco é o grupo migrar junto.",
                  "saída de um parceiro de treino nos 30 dias anteriores",
                  "a saída do parceiro não eleva a saída da pessoa"),
    "pausa": ("Paga sem usar, e qualquer mensagem lembra a cobrança.",
              "desligamento da renovação após contato (agosto)",
              "os 60 parados do holdout desligam tanto quanto os contatados de agosto"),
}
# Conteúdo por segmento: reforço de canal/formato dentro do teto (push 1/semana) e mensagem-tipo ilustrativa
CONTEUDO = {
    "perdendo": ("push curto no dia 3 com um treino de 15 min", "“Bora fechar a semana com dois treinos curtos, no seu ritmo?”", "% que retoma 2 treinos em 14 dias"),
    "corrida_prova": ("e-mail logo após a data da prova", "“A prova passou, o preparo ficou. Qual é a próxima meta?”", "renovação nos 60 dias pós-prova"),
    "corrida_longa": ("e-mail com a progressão da semana", "“Seu volume pede o próximo degrau: o longão guiado desta semana.”", "adesão ao longão guiado"),
    "pedal": ("push na sexta, com as rotas do fim de semana", "“Rotas do fim de semana prontas: bora somar quilômetros?”", "quilômetros no mês do contato"),
    "corrida_10k": ("e-mail com o plano de 4 semanas", "“Quatro semanas para baixar o seu tempo nos 10 km. Bora?”", "conclusão do desafio de 4 semanas"),
    "caminhada": ("push de sequência de dias", "“Sua sequência merece uma meta nova: dias seguidos, no seu passo.”", "dias seguidos ativos"),
    "corrida_5k": ("push semanal de constância", "“Três corridas curtas por semana, durante um mês. Topa?”", "sessões por semana"),
    "estudio": ("e-mail com a série nova de aulas em casa", "“Série nova no app: aulas curtas para fechar a semana em casa.”", "aulas da série nova concluídas"),
    "forca": ("e-mail do ciclo novo de 6 semanas", "“Ciclo novo de força, seis semanas, direto no app.”", "início do ciclo novo"),
    "companhia": ("convite compartilhável no app para treinar em dupla", "“Desafio em dupla: chame alguém e bora treinar junto.”", "desafios em dupla iniciados"),
    "pausa": ("nenhum para o parado", "Anual parado: nenhuma mensagem.", "desligamento no holdout de parados"),
}


def gancho(sid: str) -> str:
    """Gancho do segmento (segmentos.lista); em Em pausa o texto de origem ainda cita o desenho v1 do R, então vale a regra v2."""
    if sid == "pausa":
        return "nenhum para o anual parado; os ativos recebem o desafio padrão"
    return RT(SK(sid, "gancho"))


def resultado_driver(sid: str) -> str:
    b = f"drivers.por_segmento.{sid}"
    if OPT(b + ".veredito") is None:
        return ""
    ver = V(b + ".veredito")
    if sid == "corrida_prova":
        num = f"razão de chances {RD(b + '.odds_ratio_ajustado')} {RIC(b + '.odds_ratio_ic', 'num', 2)}"
    else:
        num = f"DiD {_fmt(b + '.efeito_pp', lambda v: ('+' if v > 0 else '') + fnum(v, 1) + ' p.p.')} {RIC(b + '.ic_pp', 'num', 1)}"
    leitura = {"refuta": "a hipótese cai; o gancho de novidade segue só como teste no E5",
               "inconclusivo": "segue [H]; o E5 lê o gancho"}.get(ver, "")
    cls = "res-ref" if ver == "refuta" else "res-inc"
    return f"<dt>Testado</dt><dd><span class='{cls}'>{esc(ver)}</span> · {num} (correlacional): {esc(leitura)}</dd>"


def card(sid: str) -> str:
    q = quadrante_de(sid)
    af, met, ref = DRIVERS[sid]
    canal, ex, kpi = CONTEUDO[sid]
    p = f"plano_s10.segmentos.por_id.{sid}"
    fora = f"holdout {RN(p + '.holdout')}"
    if (V(SK(sid, "nao_perturbe")) or 0) > 0:
        fora += (f" · silêncio: os {RN('politica_v2.silencio.canonico')} anuais parados do ciclo" if sid == "pausa"
                 else " · anuais parados do segmento entram no silêncio")
    extra = ""
    if sid == "perdendo":
        o = "politica_v2.oferta_pausa_lesao"
        extra = (f'<div class="opt">{H()} Caso lesão: pausa de até 60 dias, não testada; paga se ≥ {RP(o + ".retorno_break_even", 0)} de quem sairia voltar. '
                 f'Lesão não está no score: só a pedido e com consentimento, nunca na mensagem, fora do ROI.</div>')
    oferta = ("nenhuma (silêncio)" if sid == "pausa" else f"{gancho(sid)} Reforço: {canal}.")
    return f"""
<article class="card c-{QUAD[q][2]}" id="seg-{sid}">
 <header><h3>{RT(SK(sid, 'segmento'))}</h3>{chip(q)}</header>
 <p class="nums">{RN(SK(sid, 'n'))} pagantes · risco {RP(SK(sid, 'p_P1'))} mensal, {RP(SK(sid, 'p_P2'))} anual · lift {RX(SK(sid, 'lift'), 2)} · {RB(SK(sid, 'valor_em_risco_brl'), True)} em risco</p>
 <dl>
  <dt>Driver</dt><dd>{H()} {af}</dd>
  <dt>Métrica</dt><dd>{met}</dd>
  <dt>Refuta se</dt><dd>{ref}</dd>{resultado_driver(sid)}
  <dt>Conteúdo</dt><dd>{oferta} <i>Ex.: {ex}</i></dd>
  <dt>Fora · KPI</dt><dd>{fora} · KPI: {kpi}; saída 60 d tratado × holdout</dd>
 </dl>{extra}
</article>"""


def s3():
    cards = "".join(card(s) for s in SEGS)
    rq = "politica_v2.quem_fica_de_fora.R_evidencia"
    corpo = f"""
<div class="box rule"><h3>A regra: o incentivo segue o público e o score; o conteúdo segue o segmento</h3>
<ul>
 <li><b>Incentivo (igual para todo segmento):</b> P1 e P2 ativos acima do break-even ({RP("threshold.cobertura.p_star_P1")} no mensal, {RP("threshold.cobertura.p_star_P2")} no anual) recebem o desafio do mês, uma vez a cada 60 dias; no mensal acima de t* = {RD("threshold.cupom.t_operacional")}, o E1 sorteia cupom × desafio; o topo {RN("threshold.canais.cs.n")} entra no E3 (CS) e os {RN("threshold.canais.whatsapp.n")} seguintes no E2 (WhatsApp). </li>
 <li><b>Conteúdo (muda por segmento):</b> o gancho do desafio, o tom e o reforço de canal (formato e momento do push ou do e-mail, dentro de {RN("politica_v2.carteira.resumo.push_max_por_cliente")} push por semana). Essa personalização é uma hipótese {H()} e é <b>testada no E5</b>: {RT("experimentos_v2.e5.bracos.B")} × {RT("experimentos_v2.e5.bracos.A")}, em {RT("experimentos_v2.e5.populacao")}; decide na semana {RW("experimentos_v2.e5.semana_conclusao")} pela adesão, com a saída como guarda.</li>
 <li><b>Oferta anual excluída, com evidência (sem E6):</b> o mês grátis no anual ativo mudou a saída em {RPP("threshold.oferta_anual.efeito_cupom_anual_ativo_pp", 1, True) if False else _fmt("threshold.oferta_anual.efeito_cupom_anual_ativo_pp", lambda v: ("+" if v > 0 else "") + fnum(v, 1) + " p.p.")} {RIC("threshold.oferta_anual.ic_pp", "num", 1)} contra {_fmt("threshold.oferta_anual.efeito_desafio_anual_ativo_pp", lambda v: fnum(v, 1) + " p.p.")} do desafio; no topo do anual renderia {RB("threshold.oferta_anual.topo_P2_mesmo_percentil.lucro_sobre_desafio_brl", True)} por ciclo contra o desafio.</li>
</ul></div>
<p class="note">Mensagens ilustrativas; a real é escrita pela IA com os números da pessoa (seção 5). Três drivers já foram testados nos cortes de fev a jun ({RT("drivers.natureza")}): Estúdio <b>{RT("drivers.resumo.estudio")}</b>, Ciclista e Corredor de prova <b>inconclusivos</b>; os demais seguem {H()} até o E1 e o E5.</p>
<div class="cards">{cards}
<article class="card c-q-validar" id="seg-R">
 <header><h3>R · renovação desligada</h3>{chip('A validar')}</header>
 <p class="nums">{RN("politica_v2.carteira.resumo.e4.E4-e-mail")} no e-mail (E4) · {RN("politica_v2.carteira.resumo.e4.E4-controle")} no controle · {RN("politica_v2.quem_fica_de_fora.R_parado_deixar_ir")} parados: deixar ir</p>
 <dl>
  <dt>Driver</dt><dd>{H()} A decisão já foi tomada; contato barato não reverte.</dd>
  <dt>Métrica</dt><dd>religamento em 60 dias; descadastro (mede a fadiga)</dd>
  <dt>Refuta se</dt><dd>o E4 passa do break-even de {RPP(rq + ".break_even_com_fadiga", 2)} com IC80% acima de zero (agosto: {RPP(rq + ".efeito_religamento_email_agosto", 2, True)})</dd>
  <dt>Conteúdo</dt><dd>e-mail de religamento + push; nunca citar renovação nem cancelamento</dd>
  <dt>Fora · KPI</dt><dd>controle do E4 e R parado · KPI: religamento tratado × controle</dd>
 </dl>
</article>
</div>"""
    secao("s3", "3", "Playbook por segmento", "PLAYBOOK POR SEGMENTO",
          "O incentivo segue o público e o score; o segmento muda o conteúdo do desafio, e cada driver vem com o critério que o derruba",
          "O playbook não cria onze promoções, cria onze conversas sobre o mesmo incentivo. Dar cupom por segmento exigiria um efeito medido por segmento, que não temos; personalizar o conteúdo custa centavos e é testado antes de virar regra.",
          corpo, 3, fonte("results.json → segmentos.lista (gancho, n, risco, valor), plano_s10.segmentos.por_id.*.holdout, threshold.cobertura/cupom/canais, politica_v2.oferta_pausa_lesao, politica_v2.quem_fica_de_fora",
                          "notebooks 16 e 17; briefing em src/vitaliza/mensagens.py"))


def s4():
    tc = "threshold.tabela_cortes"
    rows = []
    for i in [0, 1, 5, 8, 10, 9]:
        b = f"{tc}[{i}]"
        lucro = RB(b + ".lucro_esperado_brl", True) if OPT(b + ".lucro_esperado_brl") is not None else "<i>teste</i>"
        pfn = RB(b + ".perda_fn_liquida_brl", True) if OPT(b + ".perda_fn_liquida_brl") is not None else "—"
        hl = " class='hl'" if i == 5 else ""
        rows.append(f"<tr{hl}><td>{RT(b + '.corte')}</td><td class='r'>{RN(b + '.clientes_ciclo')}</td>"
                    f"<td class='r'>{RP(b + '.precisao')}</td><td class='r'>{RP(b + '.recall', 0)}</td>"
                    f"<td class='r'>{pfn}</td><td class='r'>{lucro}</td></tr>")
    m = "threshold.matriz_confusao_t_star"
    pc = "payoff.criterios"
    pq = "campanha.anual_ligado_parado_qualquer"
    corpo = f"""
{fig_regua()}
<div class="quote"><span class="ql2">A frase do trade-off (do grupo)</span>{RT("threshold.frase_precisao_recall")}</div>
<table class="t"><thead><tr><th>Corte (um ciclo, fora do holdout)</th><th class='r'>Clientes</th><th class='r'>Precisão</th><th class='r'>Recall</th><th class='r'>Perda por FN<br>(líquida)</th><th class='r'>Lucro<br>esperado</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<ul class="tight note">
 <li><b>Precisão do cupom</b> (manchete canônica): {RP("validacao.precisao_cupom.manchete")} {RIC("validacao.precisao_cupom.manchete_ic")} na média das três dobras fora do tempo; {RP("validacao.precisao_cupom.dobra_01_08_controle")} na dobra 01/08 (controle); {RP("validacao.precisao_cupom.esperada_carteira_30_09")} esperada na carteira de 30/09 (é a meta do KPI); break-even {RP("validacao.precisao_cupom.break_even")}.</li>
 <li><b>Perda por FN</b> = N × churn × (1 − recall) × LTV (Aula 7) × uplift × φ: só o que o contato teria salvo. WhatsApp e CS não têm lucro esperado: nunca testados, entram com efeito zero.</li>
 <li><b>Matriz de confusão em R$ no t*</b>: acerto {RB(m + ".vp.brl_total", True)}, falso positivo {RB(m + ".fp.brl_total", True)} ({RB(m + ".fp.brl_por_cliente", False, 2)} por pessoa), falso negativo {RB(m + ".fn.brl_total", True)} (ainda recebe o desafio), verdadeiro negativo {RB(m + ".vn.brl_total", True)}; soma {RB(m + ".soma_brl", True)} por ciclo. Detalhe no Model Card e no Excel (aba Cortes).</li>
 <li><b>Payoff</b>: Laplace escolhe {RD(pc + ".laplace.escolha")}, minimax regret {RD(pc + ".minimax_regret.escolha")}, Maximax {RD(pc + ".maximax.escolha")}, Maximin {RD(pc + ".maximin.escolha")}; com “sem cupom” na mesa, o Maximin escolhe {RT("payoff.com_sem_cupom.escolha.maximin")}: por isso o cupom entra como teste (E1). Matriz no Excel (aba Payoff) e no Board Deck.</li>
<li><b>O silêncio também é um corte.</b> O anual parado tem o mesmo risco do anual ativo e reage ao contrário: qualquer mensagem levou a saída de {RP(pq + ".p_c")} para {RP(pq + ".p_t")} ({RPP(pq + ".efeito", 1, True)}). Calar os {RN("politica_v2.silencio.canonico")} do ciclo (mais {RN("politica_v2.silencio.no_holdout")} no holdout) evita cerca de {RB("politica.dano_evitado.dano_evitado_brl", True)} de dano. </li>
</ul>"""
    secao("s4", "4", "Um score, três cortes", "UM SCORE, TRÊS CORTES E O SILÊNCIO",
          f"Um score, três cortes: cobre onde errar custa {RB('threshold.cobertura.custo_falso_positivo_brl', False, 2)}, filtra o cupom onde o erro queima {RB('threshold.cupom.custo_falso_positivo_brl', False, 2)}, cala quem o contato acorda",
          "O corte é o preço do erro em cada canal. O cupom opera por percentil (topo de " + RP("threshold.cupom.percentil_operacao_P1") + " do mensal), que sobrevive à calibração que envelhece; o silêncio é decidido pelo estrato, não pelo score.",
          corpo, 4, fonte("results.json → threshold.tabela_cortes, threshold.cupom, threshold.matriz_confusao_t_star, threshold.frase_precisao_recall, payoff.*, clientes.lista, campanha.anual_ligado_parado_qualquer, politica.dano_evitado",
                          "notebooks 17 e 18", "Excel: abas Cortes e Payoff"))


# Exemplo real: mensagem do lote v2 (regerado pelo guardrail do gancho, decisão 112) para o cliente-fio C1.
MSGS_V2 = REPO / "outputs" / "cache" / "mensagens_30_09_v2.parquet"


def exemplo_real() -> str:
    c = "clientes.lista[0]"
    uid = V(c + ".user_id")
    try:
        import pandas as pd
        m = pd.read_parquet(MSGS_V2)
        r = m[(m.user_id == uid) & (m.canal == "email") & (m.versao == "principal")].iloc[0]
    except Exception:
        chave = f"{MSGS_V2.name} (mensagem de {uid})"
        if chave not in FALTANTES:
            FALTANTES.append(chave)
        return _miss(chave)
    texto = esc(r["texto"]).replace("\n\n", "</p><p>")
    cab = (f'<p class="note"><b>C1</b> <code>{RT(c + ".user_id")}</code> · {RT(c + ".segmento")} · {RT(c + ".fase")} · score {RD(c + ".score")} · oferta {esc(r["oferta"])} (E1-B). '
           f'Gancho do segmento: <i>{RT(SK("companhia", "gancho"))}</i></p>')
    return (cab + f'<div class="mail"><div class="mail-h"><span class="lab">Assunto</span> {esc(r["assunto"])}</div>'
            f'<div class="mail-b"><p>{texto}</p></div><div class="mail-cta">{esc(r["cta"])}</div></div>'
            f'<p class="note">Lote v2 de 30/09 (<code>{MSGS_V2.name}</code>), regerado quando a trava do gancho falhava ({RN("genai_v2.regeracao_gancho.n_refeitas")} refeitas). '
            f'O texto convida a chamar a turma, sem citar risco, segmento ou score.</p>')


def s5():
    g = "genai_v2"
    gf = V(g + ".guardrails_final") or {}
    exemplo = exemplo_real()
    prompt = """persona, plano, canal, oferta  ← regra (seção 4)
fatos_do_treino                 ← dados reais
contexto_do_modelo {
  publico, faixa_risco          ← score
  segmento, gancho_do_segmento  ← segmentação
  fase, orientacao_da_fase      ← tempo de casa
  fatores_comportamento         ← top-3 SHAP
  uso: escolher foco e tom; NUNCA citar }
Nunca no texto: score, risco, segmento,
saúde, lesão, "cancelar", culpa"""
    corpo = f"""
<div class="grid2 prompt">
 <div><h4>Estrutura do prompt (segmento + score + variáveis)</h4><pre class="mono">{esc(prompt)}</pre></div>
 <div><h4>Exemplo real (prompt → mensagem)</h4>{exemplo}</div>
</div>
<p class="note"><b>Travas e custo:</b> {sum(1 for v in gf.values() if v == 1.0)} de {len(gf)} travas em 100% no lote v2, inclusive a do <b>gancho do segmento</b>; {RP(g + '.taxa_template')} caíram no texto seguro (template); revisão humana planejada de {RP("roi_v2.payback_projeto.premissas.fracao_mensagens_revisadas")} das mensagens. Custo: {RB(g + ".custo_por_mil_brl", False, 2)} por mil mensagens; linha de IA no ROI de {RB("roi_v2.regime.custos_caixa_mes_brl.ia")} por mês (detalhe no Excel). O efeito do texto contra o template é medido no E5.</p>
<div class="box loop"><h3>Como o segmento retroalimenta o modelo (e não o substitui)</h3>
<ul>
 <li><b>Lê o score:</b> explica {RP("segmentos.alinhamento.eta2_score.P1.segmento_11", 0)} da variação do score no mensal (AUC sozinho {RD("segmentos.alinhamento.auc_oot.segmento_11.auc", 3)} contra {RD("segmentos.alinhamento.auc_oot.lightgbm.auc", 3)} do modelo): diz <i>onde</i>; o modelo diz <i>quem</i> e <i>quando</i>.</li>
 <li><b>Decide o que fica fora do score:</b> o esporte no modelo mudou o AUC em {RD("segmentos.esporte_no_modelo.dif_auc", 3)} (IC {RIC("segmentos.esporte_no_modelo.dif_auc_ic", "num", 3)}): vive no briefing.</li>
 <li><b>Aponta o ponto cego:</b> calendário {RP("validacao.shap_agrupado.participacao.carteira_30_09.calendário", 0)} do SHAP, comportamento {RP("validacao.shap_agrupado.participacao.carteira_30_09.comportamento", 0)}: o Veterano estável escapa do topo e ganha gancho próprio.</li>
 <li><b>Fecha o ciclo:</b> na semana {RW("experimentos_v2.e5.semana_conclusao")}, o E5 e o holdout por segmento dizem que gancho fica; viés de calibração volta ao modelo (seção 8).</li>
</ul></div>"""
    secao("s5", "5", "Mensagem e GenAI", "DO SEGMENTO AO PROMPT",
          "O segmento escreve o briefing; o score escolhe o momento e a oferta; a IA só redige, dentro de travas que ninguém desliga",
          "Modelo, segmento e texto ficam amarrados num prompt auditável: cada mensagem sabe por que foi escrita e o que não pode dizer. O custo é de centavos; o risco é de tom e de dado sensível, e é ali que estão os controles.",
          corpo, 5, fonte("results.json → genai_v2 (guardrails_final, regeracao_gancho, custo), clientes.lista[0], roi_v2.regime, segmentos.alinhamento, segmentos.esporte_no_modelo, validacao.shap_agrupado",
                          "src/vitaliza/mensagens.py (montar_prompt, contexto_modelo, travas)"))


def s6():
    e = "experimentos_v2"
    def lin(k, nome, hip):
        b = f"{e}.{k}"
        ciclos = RN(b + ".ciclos_para_concluir") if OPT(b + ".ciclos_para_concluir") is not None else "<i>sem poder</i>"
        sem = (RW(b + ".semana_conclusao") if OPT(b + ".semana_conclusao") is not None else
               f"<i>segurança {RW(e + '.cronograma[4].semana')}; leitura {RW(e + '.cronograma[5].semana')}</i>")
        return (f"<tr><td><b>{nome}</b><br><small>{hip}</small></td><td class='r'>{RN(b + '.n_t_por_ciclo')} × {RN(b + '.n_c_por_ciclo')}</td>"
                f"<td class='r'>{RPP(b + '.delta_esperado')}</td><td class='r'>{RPP(b + '.break_even_reducao')}</td>"
                f"<td class='r'>{_fmt(b + '.mde_pp_1_ciclo', lambda v: fnum(v, 1) + ' p.p.')}</td>"
                f"<td class='r'>{ciclos}</td><td>{sem}</td></tr>")
    tab = (lin("e1", "E1 · cupom × desafio", "mensal acima de t*")
           + lin("e2", "E2 · WhatsApp", f"{RN('threshold.canais.whatsapp.n')} seguintes ao topo")
           + lin("e3", "E3 · ligação do CS", f"topo {RN('threshold.canais.cs.n')}") + lin("e4", "E4 · e-mail de religamento", "R ativo")
           + lin("e5", "E5 · conteúdo por segmento", "texto da IA com gancho × template")
           + lin("holdout", "Holdout 10%", "política inteira × nada"))
    corpo = f"""
<table class="t"><thead><tr><th>Teste</th><th class='r'>n por ciclo<br>(T × C)</th><th class='r'>Efeito<br>esperado</th><th class='r'>Break-<br>even</th><th class='r'>MDE<br>1 ciclo</th><th class='r'>Ciclos</th><th>Decide na<br>semana</th></tr></thead><tbody>{tab}</tbody></table>
<p class="note">Gates por teste (adota/abandona, com o break-even de cada canal): Excel, aba KPIs e gates. Pré-registro: α = {RD(e + ".convencoes.alfa")}, poder {RP(e + ".convencoes.poder", 0)}; gate: {RT(e + ".convencoes.gate")}. <b>Por que IC80% nos testes e IC95% no holdout:</b> o IC80% unilateral aceita até {RP(e + ".e5.p_falsa_adocao_max", 0)} de adoção por engano quando o efeito é nulo, um risco barato de corrigir num canal; o holdout decide escalar a política inteira e por isso exige IC95% bilateral. O <b>E3</b> conclui com {RP(e + ".e3.p_adotar_na_conclusao", 0)} de chance no efeito de interesse, mas só {RP(e + ".e3.p_adotar_se_esperado_na_conclusao", 0)} no efeito esperado (abaixo do break-even): o mais provável é o CS sair em um ciclo. O E4 não tem poder para o break-even e mede o descadastro, isto é, a fadiga {H()}. O <b>E5</b> decide pela adesão em 14 dias (MDE {_fmt(e + ".e5.mde_pp_1_ciclo", lambda v: fnum(v, 1) + " p.p.")}), com a saída em 60 dias como guarda (MDE {_fmt(e + ".e5.mde_saida_pp_1_ciclo", lambda v: fnum(v, 1) + " p.p.")}).</p>
{fig_poder()}
<p class="note"><b>Regras do desenho:</b> sorteio por hash do ID com sal por teste (reprodutível); E1 balanceado dentro das células E2/E3 ({RN(e + ".e1.estratificacao.n_no_E3")} dos {RN(e + ".e1.estratificacao.n_total")} também estão no E3); reentrada: {RT(e + ".e1.reentrada")}; SRM conferido no dia do envio; futilidade: para se o limite superior do IC80% ficar abaixo do break-even.</p>"""
    secao("s6", "6", "Experimentos", "EXPERIMENTOS E APRENDIZADO",
          f"Testes com poder declarado: holdout e CS decidem na semana {RW('experimentos_v2.e3.semana_conclusao')}, o WhatsApp na {RW('experimentos_v2.e2.semana_conclusao')} e o cupom na {RW('experimentos_v2.e1.semana_conclusao')}",
          f"Em 10 semanas nenhum teste decide valor, e o plano diz isso antes: a semana 10 só pode parar a operação por segurança ({RT('experimentos_v2.convencoes.semana_10')}). Escalar só vem com o holdout.",
          corpo, 6, fonte("results.json → experimentos_v2 (convencoes, e1–e4, holdout, gates, cronograma)", "notebook 17_politica_v2", "Excel: aba KPIs e gates"))


def pb_proj(cen):
    k = f"roi_v2.payback_projeto.{cen}.payback_meses"
    v = OPT(k)
    if v is None:
        return "não se paga<br><small>em 36 meses</small>"
    return _span(f"mês {fnum(v)}", k)


def s7():
    cen = "roi_v2.cenarios"
    def cl(campo, f):
        return "".join(f"<td class='r'>{f(f'{cen}.{c}.{campo}')}</td>" for c in ["pessimista", "base", "otimista"])
    kp = []
    for i in range(len(V("roi_v2.kpis") or [])):
        b = f"roi_v2.kpis[{i}]"
        un = V(b + ".unidade") or ""
        def fm(campo, b=b, un=un):
            v = _resolve(D, (b + "." + campo).split("."))
            if v is _MISS or v is None:
                return "<i>após a 1ª metade</i>"
            USADAS.add(b + "." + campo)
            if un.startswith("fração"):
                return _span(fnum(v * 100, 1) + ("%" if "p.p." not in un else " p.p."), b + "." + campo)
            if un == "R$":
                return _span(brl_txt(v, False, 2), b + "." + campo)
            if un == "meses":
                return _span(f"mês {fnum(v)}", b + "." + campo)
            return _span(fnum(v, 2), b + "." + campo)
        esp = fm('valor_esperado') if OPT(b + '.valor_esperado') is not None else "—"
        kp.append(f"<tr><td><b>{RT(b + '.kpi')}</b></td><td class='r'>{esp}</td><td class='r'><b>{fm('meta')}</b></td><td class='r'>{fm('gatilho')}</td><td>{RT(b + '.gatilho_regra')}</td></tr>")
    corpo = f"""
<table class="t"><thead><tr><th>Um ciclo de 60 dias (o mês em regime é a metade)</th><th class='r'>Pessimista</th><th class='r'>Base</th><th class='r'>Otimista</th></tr></thead><tbody>
 <tr><td>Efeito do desafio no mensal (só a reversão muda)</td>{cl("uplifts.uplift_mensal_desafio", lambda k: RPP(k, 1, True))}</tr>
 <tr class="hl"><td><b>Lucro por mês em regime</b></td>{cl("lucro_mes_regime_brl", lambda k: RB(k, True))}</tr>
 <tr><td>ROI (lucro ÷ custo total, com IA e fadiga)</td>{cl("roi_lucro_sobre_custo_total", lambda k: RX(k, 2))}</tr>
 <tr><td>Custo de caixa por retido (CAC {RB("roi_v2.sensibilidade_v2.kpi_cac_base")})</td>{cl("custo_por_retido_caixa_brl", lambda k: RB(k, False, 2))}</tr>
 <tr><td>Payback do ciclo (sem implantação)</td>{cl("payback_ciclo_meses", lambda k: _fmt(k, lambda v: f"mês {fnum(v)}"))}</tr>
 <tr><td>Payback do projeto (implantação + revisão humana + MLOps {H()})</td><td class='r'>{pb_proj("pessimista_com_custos")}</td><td class='r'>{pb_proj("com_implantacao_revisao_mlops")}</td><td class='r'>—</td></tr>
</tbody></table>
<p class="note">Só entra receita de quem ficou por causa do contato, líquida de taxa e custo de servir; conversão nunca é 100% (efeito relativo ao risco; resgate do cupom de {RP("threshold.cupom.resgate_r")}). Custo por retido: {RB("roi_v2.ciclo.custo_por_retido_caixa_brl", False, 0)} só de caixa, {RB("roi_v2.ciclo.custo_por_retido_total_brl", False, 0)} com a fadiga {H()}; ambos abaixo do CAC. Sem implantação o projeto se paga no mês {RN("roi_v2.payback_projeto.sem_custos_extras.payback_meses")}; com implantação ({RB("roi_v2.payback_projeto.premissas.implantacao_brl", True)}), revisão humana e MLOps, no mês {RN("roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses")}. IA (tokens + infra + reserva): {RB("roi_v2.ciclo.custos_caixa_brl.ia")} por ciclo, já no custo. Com a incerteza das premissas {H()}, o lucro é positivo em {RP("roi_v2.bootstrap.integrado.p_lucro_positivo", 0)} das simulações; a premissa que mais pesa é a persistência φ. Devolve {RP("roi_v2.dimensionamento.pct_churn_devolvido_60d")} do churn da janela.</p>
<h3 class="sub">KPIs com meta e gatilho</h3>
<table class="t sm"><thead><tr><th>KPI</th><th class='r'>Esperado<br>(base)</th><th class='r'>Meta<br>(escalar)</th><th class='r'>Gatilho</th><th>Se disparar</th></tr></thead><tbody>{"".join(kp)}</tbody></table>
<p class="note"><b>Como ler:</b> esperado = {RT("roi_v2.kpis_regra.esperado")}; meta = {RT("roi_v2.kpis_regra.meta")} (o uplift pode cair a {RP("roi_v2.kpis_regra.fracao_do_uplift_na_meta", 0)} do esperado e o ciclo ainda rende {RX("roi_v2.kpis_regra.roi_escala", 0)}; zera o lucro a {RP("roi_v2.kpis_regra.fracao_do_uplift_que_zera_o_lucro", 0)}); gatilho = {RT("roi_v2.kpis_regra.gatilho")}. Na precisão e no resgate do cupom, a meta é uma folga sobre o break-even, com o critério escrito no Excel (aba KPIs e gates).</p>
<div class="box ptr"><b>A conta inteira está no Excel</b> <code>Vitaliza_Modelo_de_ROI.xlsx</code>: Capa (conta de 5 linhas), Premissas, Cortes, P&amp;L, Cenários, Payoff, KPIs e gates, Fluxo de caixa, Checks.</div>"""
    secao("s7", "7", "ROI resumido", "ROI RESUMIDO",
          f"Em regime, o plano rende {RB('roi_v2.regime.lucro_mes_brl', True)} por mês com {RB('roi_v2.regime.custo_caixa_mes_brl', True)} de caixa; o retido custa um quinto do CAC e a IA cabe na linha de {RB('roi_v2.regime.custos_caixa_mes_brl.ia')}",
          f"A conta fecha até no pessimista ({RB('roi_v2.cenarios.pessimista.lucro_mes_regime_brl')} por mês, payback no mês {RN('roi_v2.cenarios.pessimista.payback_ciclo_meses')}). A maior incerteza não é o custo, é quanto do efeito persiste, e é isso que o holdout mede.",
          corpo, 7, fonte("results.json → roi_v2.cenarios, roi_v2.kpis, roi_v2.bootstrap, roi_v2.ciclo, roi_v2.regime, roi_v2.dimensionamento", "src/vitaliza/roi.py (bloco v2)", "Excel: Vitaliza_Modelo_de_ROI.xlsx"))




def s8():
    cg = "validacao.calibracao.gatilho"
    corpo = f"""
<div class="grid2">
 <div><h3>Dados pessoais e LGPD</h3>
 <table class="t sm"><tbody>
 <tr><td><b>Saúde fora do score e do texto</b></td><td>{RT("validacao.custo_lgpd_sem_lesao.decisao")}: custa {_fmt("validacao.custo_lgpd_sem_lesao.dauc_v2_menos_v1_agregado", lambda v: fnum(v, 4))} de AUC {RIC("validacao.custo_lgpd_sem_lesao.dauc_ic", "num", 4)}, praticamente nada. Uma trava barra termos de saúde no texto ({RP("genai_v2.guardrails_final.proibido_saude_lesao", 0)}). A pausa por lesão só existe a pedido, com consentimento.</td></tr>
 <tr><td><b>Minimização</b></td><td>Prompt só com comportamento e fatos de treino; nenhum nome, e-mail ou ID.</td></tr>
 <tr><td><b>Idade e gênero</b></td><td>Fora do modelo, do gatilho e do valor.</td></tr>
 <tr><td><b>Opt-out</b></td><td>Descadastro em todo e-mail; pausa por lesão só com consentimento.</td></tr>
 <tr><td><b>Provedor de IA</b></td><td>Retenção zero de dados; custo e chamadas registrados.</td></tr>
 </tbody></table>
 <h3>IA sob conferência humana</h3>
 <p class="note">{RP("genai.pregeracao.revisar_humano")} das mensagens vão a revisão humana antes do envio; amostra semanal lida pelo CRM. A referência de extração de texto e imagem foi gerada por IA: a conferência humana de uma amostra está pendente e é condição para usá-la como verdade.</p></div>
 <div><h3>“O modelo é foto, não filme”</h3>
 <p>AUC agregado de {RD("validacao.agregado.lgbm.auc", 3)} {RIC("validacao.agregado.lgbm.auc_ic", "num", 3)} em três dobras fora do tempo: ordena bem e erra o nível quando a estação muda (viés de até {der(lambda v: v, [cg + ".vies_k_k1_max_observado_pp"], lambda v: "+" + fnum(v, 1) + " p.p.")} na troca de dobra). Por isso:</p>
 <ul class="tight"><li><b>recalibrar</b> quando |viés| &gt; {RD(cg + ".limiar_vies_pp", 0)} p.p. ou a taxa-base mudar &gt; {RD(cg + ".limiar_drift_pp", 0)} p.p. entre ciclos (Platt no último ciclo rotulado);</li>
 <li><b>cupom por percentil</b>: precisão de {RP("validacao.precisao_cupom.manchete")} nas dobras contra break-even de {RP("validacao.precisao_cupom.break_even")}; abaixo dele por 2 ciclos, subir o percentil;</li>
 <li><b>re-treino trimestral</b> com o rótulo novo; adota o desafiante só se ganhar no lucro com IC.</li></ul></div>
</div>
<div class="box limits"><h3>Limites: o que este plano não afirma</h3>
<ul class="cols2">
 <li>{H()} <b>Persistência φ</b> = {RD("threshold.valor_reter.phi", 1)}: a premissa que mais move o lucro.</li>
 <li>{H()} <b>Fadiga</b> e <b>“p em nível”</b>: medidas pelo E4, pelo descadastro e pelo E1.</li>
 <li>{H()} <b>Janela 51 × 60 dias</b> do efeito medido em agosto.</li>
 <li><b>Drivers</b>: correlacionais; leitura por segmento é sinal.</li>
</ul>
<p class="note">Riscos de negócio e plano B: <code>Vitaliza_Board_Deck.html</code>, slide 6. Limitações técnicas: <code>Vitaliza_Model_Card.html</code> e <code>Vitaliza_Apresentacao_Tecnologia.html</code>. Responsáveis: seção 9.</p></div>"""
    secao("s8", "8", "Governança e limites", "GOVERNANÇA, RISCOS E LIMITES",
          "Saúde fica fora do score e do texto; toda decisão tem dono, registro e um gatilho para quando o modelo envelhecer",
          "Os controles que importam são três: o que o prompt pode ver, quem confere o que a IA escreveu e quando recalibrar. Estão em código, em trava ou em gatilho com número, não em boa vontade.",
          corpo, 8, fonte("results.json → validacao.custo_lgpd_sem_lesao, genai_v2.guardrails_final, validacao.agregado, validacao.calibracao.gatilho, validacao.precisao_cupom, threshold.valor_reter.phi",
                          "notebook 18_validacao_v2; src/vitaliza/mensagens.py", "Vitaliza_Model_Card.html"))


def kpi_key(prefixo: str) -> str:
    for i, k in enumerate(V("roi_v2.kpis") or []):
        if str(k.get("kpi", "")).startswith(prefixo):
            return f"roi_v2.kpis[{i}]"
    return f"roi_v2.kpis[?{prefixo}]"


def s9():
    cro = "experimentos_v2.cronograma"
    S = lambda i: "S" + RW(f"{cro}[{i}].semana")
    lin = [
        (S(0), "Sorteio por hash, SRM, briefing no app; metade A recebe o ciclo 1", "Dados (R) · CRM (A) · Produto", "Registro do sorteio"),
        (S(1), "Ligações do E3 até o dia 7; guardrails diários", "CS (R) · CRM (A)", "Painel de segurança"),
        (S(2), "Metade B recebe o ciclo 1; resgate do cupom medido", "CRM (R) · Financeiro (A)", "Resgate × gatilho de " + RP(kpi_key("Resgate") + ".gatilho")),
        (S(3), "Metade A recebe o ciclo 2 (o E1 acumula n)", "CRM (R) · Dados", "Carteira do ciclo 2"),
        (S(4), "Gate de segurança: só pode parar; nenhum teste decide valor", "Comitê de retenção (A)", "Ata do gate"),
        (S(5), "Holdout (lucro), E3 decide, E4 segurança; recalibrar se preciso", "Dados (R) → Conselho", "1ª leitura de valor"),
        (S(6), "Decisão do E2; leitura interina do E1", "Dados (R) · CRM (A)", "WhatsApp vira regra ou sai"),
        (S(7), "Decisão do E1; recalibrar t* com o resgate medido", "Dados (R) · Financeiro (A)", "Cupom vira padrão acima de t* ou sai"),
    ]
    tr = "".join(f"<tr><td class='r'><b>{a}</b></td><td>{b} → <i>{d}</i></td><td>{c}</td></tr>" for a, b, c, d in lin)
    corpo = f"""
<table class="t sm"><thead><tr><th class='r'>Semana</th><th>O que acontece → entregável</th><th>Quem (R = responsável, A = aprova)</th></tr></thead><tbody>{tr}</tbody></table>
<p class="note">LGPD, consentimento e retenção de dados: Jurídico/DPO em todas as etapas. Semanas derivadas da cadência de 60 dias (K ciclos = 2K meses de envios; leitura 60 dias + 1 semana depois do último envio).</p>"""
    secao("s9", "9", "Cronograma", "CRONOGRAMA DE 10 SEMANAS E RESPONSÁVEIS",
          "Dez semanas de operação, um gate de segurança e três datas de decisão de valor já marcadas",
          "O Conselho sabe desde o início quando cada pergunta será respondida e por quem. Nada escala antes do holdout; nada para antes da semana 10, a menos que a segurança dispare.",
          corpo, 9, fonte("results.json → experimentos_v2.cronograma, experimentos_v2.convencoes, roi_v2.kpis", "notebook 17_politica_v2"))


def anexo():
    gl = [("Ciclo", "60 dias em que cada cliente elegível recebe a ação uma vez; mês em regime = ciclo ÷ 2."),
          ("P1 / P2 / R", "mensal ativo / anual com renovação ligada / renovação já desligada."),
          ("Score", "probabilidade calibrada de sair em 60 dias (LightGBM)."),
          ("φ", "fração do efeito de 51 dias que vira retenção real [H]; V = φ × LTV."),
          ("Uplift", "saída do tratado − saída do controle sorteado; só ele entra na receita."),
          ("p* / t*", "break-even da cobertura / do cupom."),
          ("Holdout", "10% sorteados sem contato; régua da política."),
          ("MDE", "menor efeito detectável com o n disponível."),
          ("Fadiga", "custo de incomodar por contato [H]; fora do caixa."),
          ("[H]", "hipótese ou premissa do grupo, ainda não medida.")]
    g = "".join(f"<dt>{esc(a)}</dt><dd>{esc(b)}</dd>" for a, b in gl)
    falt = ("<p>Nenhuma chave faltante.</p>" if not FALTANTES else
            "<ul>" + "".join(f"<li><code>{esc(k)}</code></li>" for k in FALTANTES) + "</ul>")
    return f"""
<section class="sheet" id="anexo"><div class="pg">anexo</div><div class="eyebrow">ANEXO</div><h2>Glossário curto e rastreabilidade</h2>
<dl class="gloss g2">{g}</dl>
<div class="grid2"><div><p>Todo número é inserido pelo <code>build_plano.py</code> a partir de chaves do <code>outputs/results.json</code> (contrato em <code>docs/contrato_numeros_s10.md</code>); passe o mouse sobre um número para ver a chave. Chaves lidas: <b>{{N_USADAS}}</b>.</p>
</div><div><h3>Chaves faltantes</h3>{falt}
<h3>Arquivos da entrega</h3><p><code>Vitaliza_Board_Deck.html</code> · <code>Vitaliza_Plano_de_Intervencao.html</code> · <code>Vitaliza_Modelo_de_ROI.xlsx</code> · <code>Vitaliza_Apresentacao_Tecnologia.html</code> · <code>Vitaliza_Model_Card.html</code></p>
</div></div>
</section>"""


# ----------------------------------------------------------------------------------------------------------------
# 4. Estilo e comportamento
# ----------------------------------------------------------------------------------------------------------------
CSS = r"""
:root{--surface:#F5F8F6;--raised:#FFFFFF;--line:#DCE3DF;--ink:#0D1B2A;--muted:#4A5A68;--vital:#00C389;--vs:#007653;--vsoft:#D6F6E9;
--pulso:#FF5A47;--sol:#FFC83D;--solsoft:#FFF3CF;--ret:#00876A;--risco:#C43B15;--valor:#3A5BD9;--neutro:#8A939C;--asfalto:#0D1B2A;
--sans:"Archivo","Helvetica Neue",Arial,sans-serif;--mono:"JetBrains Mono",ui-monospace,Consolas,monospace;color-scheme:light}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}
body{margin:0;background:var(--surface);color:var(--ink);font:400 16px/1.5 var(--sans);-webkit-font-smoothing:antialiased;font-kerning:normal}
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
main{margin-left:276px;padding:24px 28px 60px}
/* capa */
.cover{max-width:1060px;margin:0 auto 24px;background:var(--asfalto);color:#fff;border-radius:24px;padding:32px 44px 28px;position:relative;overflow:hidden}
.cv-logo{width:160px;background:#fff;border-radius:12px;padding:10px 14px}.cv-logo svg{width:100%;height:auto;display:block}
.cv-eyebrow{margin-top:18px;font:600 14px/1.4 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:#7FE8C4}
.cover h1{font:italic 800 44px/1.05 var(--sans);letter-spacing:-.02em;margin:10px 0 10px;max-width:880px}
.cv-sub{font-size:18px;line-height:1.45;color:#C9D6DE;max-width:820px;margin:0}
.cv-rota{width:100%;height:auto;max-height:96px;margin:8px 0 2px;overflow:visible}.cvt{font:600 15px var(--sans);fill:#DCE6EC}
.cvm{opacity:0;transition:opacity .5s ease}.cvm.on{opacity:1}
.cv-top{display:flex;justify-content:space-between;align-items:center;gap:20px}.cv-meta{font-size:15px;color:#C9D6DE;line-height:1.5;text-align:right}.cv-meta b{color:#fff}
.cv-map{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0 12px}
.cv-map code{background:transparent;color:inherit;font-size:14px;padding:0}.cv-map div{border:1px solid #2C4157;border-radius:12px;padding:7px 14px;font-size:15px;color:#A9B8C4}.cv-map b{font-size:16px;color:#fff}.cv-map .on b{color:var(--ink)}.cv-map span{font-size:15px;color:#A9B8C4}
.cv-map .on{background:#00C389;border-color:#00C389;color:var(--ink)}.cv-map .on span{color:#0D1B2A}
.cv-ver{font-size:15px;color:#A9B8C4;margin:0;line-height:1.5}.cv-ver code{background:#1B2E44;color:#DCE6EC}
.cover .k{border-bottom-color:#4E6A84}
/* folhas */
.sheet{max-width:1060px;margin:0 auto 16px;background:var(--raised);border:1px solid var(--line);border-radius:22px;padding:30px 40px 18px;position:relative;box-shadow:0 1px 2px rgba(13,27,42,.04)}
.pg{position:absolute;top:22px;right:28px;font:600 14px/1 var(--sans);color:var(--muted);background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:6px 12px}
.eyebrow{font:600 14px/1.3 var(--sans);letter-spacing:.09em;text-transform:uppercase;color:var(--vs)}
h2{font:700 25px/1.2 var(--sans);letter-spacing:-.012em;margin:6px 0 8px;max-width:980px}
.edai{font-size:16px;line-height:1.45;color:var(--muted);margin:0 0 12px;max-width:880px;padding-left:16px;border-left:4px solid var(--vital)}
.edai b{color:var(--ink)}
h3{font:700 18px/1.3 var(--sans);margin:16px 0 8px}h3.sub{font-size:19px;margin-top:22px}
h4{font:700 16px/1.3 var(--sans);margin:0 0 8px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}h4 code{text-transform:none;letter-spacing:0}
p{margin:0 0 14px}.prose{max-width:820px}
.note{font-size:15px;line-height:1.48;color:var(--muted);max-width:920px}
.k{border-bottom:1px dotted #9AB3A9;cursor:help;font-variant-numeric:tabular-nums}
.k.d{border-bottom-style:dashed}.k.tx{border-bottom:none;cursor:auto}
.miss{background:#FFE2DC;color:#8A1C08;font:600 14px var(--mono);padding:1px 6px;border-radius:4px}
.h{display:inline-flex;align-items:center;justify-content:center;font:800 14px/1 var(--sans);color:#5A3E00;background:var(--sol);border-radius:999px;min-width:22px;height:21px;padding:0 6px;vertical-align:2px;letter-spacing:.02em}
.h::before{content:"["}.h::after{content:"]"}
/* tiles */
.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:2px 0 12px}
.tile{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:12px 14px 10px}
.tn{font:800 34px/1.05 var(--sans);font-family:"Archivo Cond",var(--sans);letter-spacing:-.01em;color:var(--ink)}
.tile:first-child .tn{color:var(--vs)}.tile:nth-child(2) .tn{color:#8A5D00}.tile:nth-child(3) .tn{color:var(--risco)}.tile:nth-child(4) .tn{color:var(--valor)}
.tl{font:600 15px/1.35 var(--sans);margin-top:8px}.ts{font-size:14px;line-height:1.4;color:var(--muted);margin-top:6px}
.tile .k{border-bottom:none}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:start}.grid2>div:only-child{grid-column:1/-1}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.g-s2{grid-template-columns:.85fr 1.15fr;gap:22px}.g-s2 .t.sm{font-size:14px}.g-s2 .t td,.g-s2 .t th{padding:7px 5px}
.grid2>*,.grid3>*,.cards>*,.waffle-wrap>*,.cm>*{min-width:0}
.box{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:14px 18px;margin:10px 0}
.box h3{margin-top:0}.box p:last-child{margin-bottom:0}
.box.ask{background:#EAF8F2;border-color:#BDE9D6}.box.honest{background:#FFF8E3;border-color:#F3DE9C}
.box.crit{border-left:5px solid var(--valor)}.box.rule{border-left:5px solid var(--vital)}.box.loop{border-left:5px solid var(--valor)}
.box.limits{border-left:5px solid var(--sol)}.box.ptr{border-left:5px solid var(--ink);font-size:16px}
.box ul{margin:0;padding-left:20px}.box li{margin:6px 0}
ul.cols2{columns:2;column-gap:28px}ul.cols2 li{break-inside:avoid}ul.tight li{margin:4px 0}
/* tabelas */
table.t{width:100%;border-collapse:collapse;margin:8px 0 10px;font-size:14px;line-height:1.33}
.t th{font:600 14px/1.25 var(--sans);text-align:left;color:var(--muted);border-bottom:2px solid var(--ink);padding:6px 7px;vertical-align:bottom}
.t td{padding:6px 7px;border-bottom:1px solid var(--line);vertical-align:top}
.t .r{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.t tr.hl td{background:#FFF6DA}.t.kpi .r{white-space:normal}.t.sm{font-size:14px}.t.sm td{padding:5px 7px}
.t small{font-size:14px}
.q{display:inline-block;font:700 14px/1 var(--sans);letter-spacing:.04em;text-transform:uppercase;padding:6px 9px;border-radius:999px;white-space:nowrap}
.q-priorizar{background:#FBD6CC;color:#8A2A0E}.q-proteger{background:#CFF3E5;color:#00573E}.q-manter{background:#FFE7A3;color:#6B4A00}.q-monitorar{background:#E6EAED;color:#3A4955}.q-naoacordar{background:#FFE2DC;color:#9A1F0B;border:1.5px dashed #FF5A47}.q-validar{background:#DDE4FB;color:#23379A}
/* cartões */
.cards{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:8px}
.card{border:1px solid var(--line);border-radius:14px;padding:10px 12px 8px;background:#fff;border-top:5px solid var(--neutro)}
.card.c-q-priorizar{border-top-color:var(--risco)}.card.c-q-proteger{border-top-color:var(--ret)}.card.c-q-manter{border-top-color:#E3A400}.card.c-q-naoacordar{border-top-color:var(--pulso)}.card.c-q-validar{border-top-color:var(--valor)}
.mail.pend{background:#FFF8E3;border-style:dashed}.res-ref{font-weight:700;color:var(--risco)}.res-inc{font-weight:700;color:#6B4A00}
.card header{display:flex;justify-content:space-between;align-items:center;gap:10px}.card h3{margin:0;font-size:17px}
.card .who{font-size:15.5px;color:var(--muted);margin:8px 0 6px;line-height:1.45}
.card .nums{font:600 14px/1.35 var(--sans);margin:4px 0 6px;color:var(--ink)}
.card dl{display:grid;grid-template-columns:80px 1fr;gap:2px 8px;margin:0;font-size:14px;line-height:1.32}
.card dt{font:700 14px/1.38 var(--sans);text-transform:uppercase;letter-spacing:.04em;color:var(--muted);padding-top:1px}
.card dd{margin:0}
.opt{margin-top:6px;font-size:14px;line-height:1.38;background:var(--solsoft);border-radius:10px;padding:6px 10px}
/* figuras */
.fig{margin:14px 0;padding:14px 18px 10px;border:1px solid var(--line);border-radius:18px;background:#FBFCFB}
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
.leg2{list-style:none;margin:6px 0 0;padding:0;display:grid;grid-template-columns:repeat(4,1fr);gap:4px 14px;font-size:14px}
.leg2 li{display:flex;gap:10px;align-items:flex-start}.leg2 i{flex:0 0 12px;width:12px;height:12px;border-radius:50%;margin-top:6px}
.leg2 span{color:var(--muted);font-size:14px}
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
pre.mono{font:400 14px/1.4 var(--mono);background:#0D1B2A;color:#DCE6EC;border-radius:14px;padding:16px 18px;white-space:pre-wrap;word-break:break-word;margin:0 0 8px}
pre.mono .k{border-bottom-color:#4E6A84;color:#7FE8C4}
.mail{border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#fff}
.mail-h{padding:12px 16px;border-bottom:1px solid var(--line);font-weight:700;font-size:16px}.mail-h .lab{font:600 14px var(--sans);text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-right:8px}
.mail-b{padding:14px 16px 4px;font-size:15.5px;line-height:1.55}
.mail-cta{margin:6px 16px 16px;display:inline-block;background:var(--vital);color:var(--ink);font-weight:700;border-radius:999px;padding:9px 18px;font-size:15.5px}
.quote{background:var(--ink);color:#EEF3F1;border-radius:16px;padding:14px 20px;font-size:16px;line-height:1.5;margin:12px 0}
.quote .ql2{display:block;font:700 14px/1 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:#7FE8C4;margin-bottom:10px}
.quote .k{border-bottom-color:#4E6A84}
.warn{color:var(--risco);font-weight:600;font-size:14px}
.gloss.g2{grid-template-columns:90px 1fr 90px 1fr}.gloss{display:grid;grid-template-columns:110px 1fr;gap:4px 12px;margin:0;font-size:14.5px;line-height:1.38}.gloss dt{font-weight:700}.gloss dd{margin:0;color:var(--muted)}
.src{margin-top:10px;padding-top:8px;line-height:1.35;border-top:1px solid var(--line);font-size:14px;line-height:1.5;color:var(--muted)}.src b{color:var(--ink)}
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
.grid2,.grid3,.cards,.waffle-wrap,.cm,.leg2,.gloss,.gloss.g2{grid-template-columns:1fr}ul.cols2{columns:1}.cm-h:first-child{display:none}.cv-logo{width:150px}h2{font-size:24px}.cv-map{grid-template-columns:1fr}.cover h1{font-size:38px}table.t{display:block;overflow-x:auto}}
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
