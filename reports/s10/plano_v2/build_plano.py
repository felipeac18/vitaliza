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
- Redesign Direção A (25/11): seguir palco/estilo/SISTEMA.md (régua em raiz 0–72%, cascata termina em Sol, azul só
  para o LightGBM). Quadrante com muitos rótulos: posicionar à mão (ROT_FIG2) em escala log; guias em cotovelo na régua.
  QA em 4 larguras (qa_plano.py); figuras rolam na horizontal abaixo de 900 px para manter o piso de fonte.
- Revisão final (25/11): navegação com número sempre e nome que some quando não cabe (JS mede, nada fica cortado);
  todo bloco que rola na horizontal ganha "arraste para o lado →" e um foco inicial (data-foco); links entre
  entregáveis com LK() (relativos, nome legível); manchete de lucro = depois da equipe (EQUIPE()). qa_plano.py agora
  confere navegação e rolagem sem dica: rode-o antes de entregar e só olhe os PNGs que ele aponta.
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
    if abs(v) < 0.005:
        return "R$ 0"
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


def H(antes_de_pontuacao: bool = False) -> str:
    estilo = ' style="margin-right:0"' if antes_de_pontuacao else ""
    return f'<span class="h"{estilo} title="Hipótese ou premissa do grupo, ainda não medida">H</span>'


def seg_idx(sid: str) -> int:
    for i, s in enumerate(D["segmentos"]["lista"]):
        if s.get("segmento_id") == sid:
            return i
    raise KeyError(sid)


def SK(sid: str, campo: str) -> str:
    return f"segmentos.lista[{seg_idx(sid)}].{campo}"


LINKS = {"board": ("Vitaliza_Board_Deck.html", "Board Deck"), "excel": ("Vitaliza_Modelo_de_ROI.xlsx", "Modelo de ROI (Excel)"),
         "card": ("../Trilha de Tecnologia/Vitaliza_Model_Card.html", "Model Card"),
         "tec": ("../Trilha de Tecnologia/Vitaliza_Apresentacao_Tecnologia.html", "Apresentação da Tecnologia")}


def EQUIPE() -> str:
    """Equipe por mês = revisão humana + MLOps (a mesma soma do Board Deck)."""
    return der(lambda a, b: a + b, ["roi_v2.payback_projeto.premissas.revisao_humana_mes_brl", "roi_v2.payback_projeto.premissas.mlops_mes_brl"], lambda v: brl_txt(v, True))


def LK(k: str, txt: str | None = None) -> str:
    """Link relativo para outro entregável da pasta final, com nome legível."""
    href, nome_ = LINKS[k]
    return f'<a class="lk" href="{esc(href)}">{txt or nome_}</a>'


def fonte(*itens: str) -> str:
    return ('<footer class="src"><span><b>Fonte:</b> ' + " · ".join(itens) + "</span>"
            "<span>Vitaliza_Plano_de_Intervencao.html · seção {SEC}</span></footer>")


# ----------------------------------------------------------------------------------------------------------------
# 2. Figuras (SVG inline; a animação é a explicação, nunca enfeite)
# ----------------------------------------------------------------------------------------------------------------
COR = {"vital": "#00C389", "vs": "#007653", "ret": "#00876A", "risco": "#C43B15", "valor": "#3A5BD9",
       "neutro": "#8A939C", "sol": "#FFC83D", "sold": "#9A6A00", "pulso": "#FF5A47", "ink": "#0D1B2A",
       "muted": "#4A5A68", "line": "#DCE3DF", "soft": "#EEF2F0"}


def fig(num: int, titulo: str, proposito: str, svg: str, extra: str = "", cls: str = "", foco: float = 0) -> str:
    return (f'<figure class="fig {cls}" id="fig{num}"><figcaption><span class="fn">Figura {num}</span>{titulo}'
            f'<span class="why">O que o movimento mostra: {proposito}</span></figcaption><div class="sv" data-foco="{foco}">{svg}</div>{extra}</figure>')


def fig_waffle() -> str:
    r = "politica_v2.carteira.resumo"
    grupos = [
        ("Desafio por e-mail + push (cobertura)", dv(lambda a, b, c: a + b - c, [f"{r}.cobertura.P1", f"{r}.cobertura.P2", f"{r}.cupons"]),
         der(lambda a, b, c: a + b - c, [f"{r}.cobertura.P1", f"{r}.cobertura.P2", f"{r}.cupons"], lambda v: fnum(v)), COR["vital"], "full"),
        ("Cupom de 30% × 3 meses (E1-B, acima de t*)", V(f"{r}.cupons"), RN(f"{r}.cupons"), COR["sol"], "full"),
        ("E-mail de religamento (E4, R ativo)", V(f"{r}.e4.E4-e-mail"), RN(f"{r}.e4.E4-e-mail"), COR["ink"], "full"),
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
    cols, cel = 46, 15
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


def CQ(sid: str, campo: str) -> str:
    return f"segmentos.quadrante_canonico.por_id.{sid}.{campo}"


AGLOMERADO = {"estudio", "forca", "companhia"}   # três bolhas no mesmo ponto: rótulo em bloco
# rótulos posicionados à mão (lição 5 do LEIA-ME de estilo): deslocamento do rótulo em relação ao centro da bolha
ROT_FIG2 = {"corrida_prova": (-16, -30, "end"), "perdendo": (-27, -12, "end"), "pedal": (31, -21, "start"),
            "corrida_longa": (28, 8, "start"), "corrida_10k": (30, 52, "start"), "caminhada": (-71, -43, "end"),
            "corrida_5k": (-29, -14, "end"), "estudio": (-65, -59, "start"), "forca": (28, 2, "start"),
            "companhia": (64, 48, "start"), "pausa": (31, 5, "start")}


def fig_quadrante() -> str:
    W, Hh, ml, mr, mt, mb = 1000, 560, 70, 20, 20, 60
    lx0, lx1, ly0, ly1 = math.log(0.7), math.log(2.0), math.log(8), math.log(30)
    sx = lambda v: ml + (math.log(v) - lx0) / (lx1 - lx0) * (W - ml - mr)
    sy = lambda v: Hh - mb - (math.log(v) - ly0) / (ly1 - ly0) * (Hh - mt - mb)
    pid = D["segmentos"]["quadrante_canonico"]["por_id"]
    ids = [x["segmento_id"] for x in D["segmentos"]["quadrante_canonico"]["lista"]]
    lim_v = V("segmentos.quadrante_canonico.criterio.valor_por_pessoa_carteira_brl") or 14
    xm, ym = sx(1.0), sy(lim_v)
    g = [f'<rect x="{xm}" y="{mt}" width="{W - mr - xm}" height="{ym - mt}" fill="#D6F6E9" opacity=".55"/>']
    for txt, x, y, a in [("PROTEGER", ml + 14, mt + 44, "start"), ("PRIORIZAR", W - mr - 12, 205, "end"),
                         ("MANTER", sx(1.0) - 12, sy(lim_v) + 34, "end"), ("MONITORAR", W - mr - 12, Hh - mb - 14, "end")]:
        g.append(f'<text x="{x}" y="{y}" text-anchor="{a}" class="ql">{txt}</text>')
    for t in [0.7, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0]:
        g.append(f'<line x1="{sx(t)}" x2="{sx(t)}" y1="{Hh - mb}" y2="{Hh - mb + 6}" stroke="#4A5A68"/>'
                 f'<text x="{sx(t)}" y="{Hh - mb + 26}" text-anchor="middle" class="ax">{fnum(t, 1)}×</text>')
    for v in [10, 15, 20, 25, 30]:
        g.append(f'<line x1="{ml - 6}" x2="{ml}" y1="{sy(v)}" y2="{sy(v)}" stroke="#4A5A68"/>'
                 f'<text x="{ml - 10}" y="{sy(v) + 5}" text-anchor="end" class="ax">{fnum(v)}</text>')
    g.append(f'<line x1="{ml}" x2="{ml}" y1="{mt}" y2="{Hh - mb}" stroke="#C5CEC9"/><line x1="{ml}" x2="{W - mr}" y1="{Hh - mb}" y2="{Hh - mb}" stroke="#C5CEC9"/>')
    g.append(f'<text x="{W - mr}" y="{Hh - 6}" text-anchor="end" class="axt">lift de risco (segmento ÷ público), escala log →</text>')
    g.append(f'<text x="{ml}" y="{mt - 4}" class="axt">↑ R$ em risco por pessoa (log)</text>')
    g.append(f'<line x1="{xm}" x2="{xm}" y1="{mt}" y2="{Hh - mb}" stroke="#0D1B2A" stroke-width="1.4"/>')
    g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{ym}" y2="{ym}" stroke="#0D1B2A" stroke-width="1.4"/>')
    g.append(f'<text x="{xm + 8}" y="{mt + 18}" class="axs">risco médio = 1,0×</text>')
    g.append(f'<text x="{W - mr - 8}" y="{ym + 22}" text-anchor="end" class="axs">média da carteira · {brl_txt(lim_v, False, 2)}</text>')
    ordem = sorted(ids, key=lambda k: pid[k]["lift"])
    desenho = sorted(ids, key=lambda k: -pid[k]["n_P1_P2"])
    bolhas, rot, agl = [], [], []
    for sid in desenho:
        c = pid[sid]
        cx, cy = sx(c["lift"]), sy(c["valor_em_risco_por_pessoa_brl"])
        rr = 4 + math.sqrt(c["n_P1_P2"]) * 0.5
        q = quadrante_de(sid)
        rank = ordem.index(sid)
        d = f'style="--d:{200 + rank * 130}ms"'
        if c.get("zona"):
            bolhas.append(f'<g class="bub" {d}><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="none" stroke="#FF5A47" stroke-width="5"/></g>')
        else:
            fill, st = ("#00C389", "#007653") if q == "Priorizar" else ("#C5CEC9", "#4A5A68")
            dash = ' stroke-dasharray="4 3"' if c.get("marcador") else ""
            bolhas.append(f'<g class="bub" {d}><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="{fill}" fill-opacity=".38" stroke="{st}" stroke-width="1.8"{dash}/></g>')
        if sid in AGLOMERADO:
            agl.append((sid, cx, cy, rr, c))
            USADAS.update({CQ(sid, k) for k in ("lift", "valor_em_risco_por_pessoa_brl", "n_P1_P2", "valor_em_risco_brl", "quadrante_canonico")})
            continue
        dx, dy, anc = ROT_FIG2.get(sid, (rr + 8, 0, "start"))
        tx, ty = cx + dx, cy + dy
        nome = c["segmento"] + (" · não acordar" if c.get("zona") else "")
        sub = f'{fnum(c["n_P1_P2"])} · {fnum(c["lift"], 2)}×' + (" · a validar" if c.get("marcador") else "") + \
              (f' · {brl_txt(c["valor_em_risco_brl"], True)}' if sid == "estudio" else "")
        w = max(len(nome) * 9.4, len(sub) * 8.6)
        bx0 = tx if anc == "start" else tx - w if anc == "end" else tx - w / 2
        px, py = min(max(cx, bx0), bx0 + w), min(max(cy, ty - 13), ty + 19)
        dist = math.hypot(px - cx, py - cy) or 1
        lead = (f'<line x1="{cx + rr * (px - cx) / dist:.1f}" y1="{cy + rr * (py - cy) / dist:.1f}" x2="{px + (4 if anc == "start" else -4 if anc == "end" else 0):.1f}" y2="{py:.1f}" stroke="#0D1B2A" stroke-width="1"/>'
                if dist > rr + 10 else "")
        marca = ""
        if sid == "perdendo":
            marca = f'<rect x="{tx - len(nome) * 9.6 - 6:.1f}" y="{ty - 17:.1f}" width="{len(nome) * 9.6 + 12:.1f}" height="23" rx="5" fill="#FFC83D"/>'
        cls = ' style="fill:#C43B15"' if c.get("zona") else ""
        rot.append(f'<g class="pin" {d}>{lead}{marca}<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anc}" class="bl"{cls}>{esc(nome)}</text>'
                   f'<text x="{tx:.1f}" y="{ty + 18:.1f}" text-anchor="{anc}" class="bs">{esc(sub)}</text></g>')
        USADAS.update({CQ(sid, k) for k in ("lift", "valor_em_risco_por_pessoa_brl", "n_P1_P2", "valor_em_risco_brl", "quadrante_canonico")})
    if agl:
        # bolhas aninhadas (mesmo ponto do gráfico): um bloco único abaixo do grupo, com um fio curto até o contorno de fora
        big = max(agl, key=lambda a: a[3])
        y0 = big[2] + big[3] + 22
        linhas = []
        for k, (sid, cx, cy, rr, c) in enumerate(sorted(agl, key=lambda a: -a[4]["n_P1_P2"])):
            extra = ""
            linhas.append(f'<text x="{ml + 14}" y="{y0 + 4 + k * 19:.1f}" class="bl" style="font-size:15px">{esc(c["segmento"])}'
                          f'<tspan class="bs" dx="10">{fnum(c["n_P1_P2"])} · {fnum(c["lift"], 2)}×{extra}</tspan></text>')
        rot.append(f'<g class="pin" style="--d:600ms"><line x1="{big[1]:.1f}" y1="{big[2] + big[3]:.1f}" x2="{big[1]:.1f}" y2="{y0 - 12:.1f}" stroke="#0D1B2A"/>{"".join(linhas)}</g>')
    g += bolhas + rot
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Quadrante valor por risco dos 11 segmentos">{"".join(g)}</svg>'
    return fig(2, "Valor × Risco dos 11 segmentos (área = pagantes; tracejado = a validar, menos de 400; anel coral = não acordar)",
               "as bolhas entram em ordem crescente de risco; a maior delas, o Estúdio, fica embaixo à esquerda: muito dinheiro em jogo, pouco por pessoa.",
               svg, foco=1)


def fig_regua() -> str:
    W, Hh, ml, mr = 1000, 360, 30, 30
    TOPO = 0.72   # régua em raiz, 0 a 72% (SISTEMA.md, componente 5: a mesma no deck, no app e no Plano)
    sx = lambda v: ml + math.sqrt(max(min(v, TOPO), 0) / TOPO) * (W - ml - mr)
    base_y = 170
    pc = V("threshold.cobertura.p_star_P1") or 0.0166
    wa = V("threshold.canais.whatsapp.score_min") or 0.167
    ts = V("threshold.cupom.t_operacional") or 0.3
    cs = V("threshold.canais.cs.score_min") or 0.34
    g = []
    # eixo
    g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{base_y}" y2="{base_y}" stroke="{COR["ink"]}" stroke-width="2"/>')
    for t in [0, 0.02, 0.05, 0.1, 0.2, 0.5, 0.72]:     # score sempre em decimal (percentual só para taxas)
        g.append(f'<line x1="{sx(t)}" x2="{sx(t)}" y1="{base_y}" y2="{base_y + 7}" stroke="{COR["ink"]}"/>'
                 f'<text x="{sx(t)}" y="{base_y + 26}" text-anchor="{"start" if t == 0 else "end" if t == 0.72 else "middle"}" class="ax">{fnum(t, 0 if t == 0 else 2)}</text>')
    g.append(f'<text x="{W - mr}" y="{Hh - 6}" text-anchor="end" class="axt">score calibrado (0 a 1: chance de sair em 60 dias), escala raiz →</text>')
    # faixas (crescem da esquerda: cada corte é um plano de vidro que para no break-even do seu canal)
    def zona(x0, x1, y, h, cor, txt1, txt2, d, lado="dentro"):
        if lado == "dentro":
            tx, anc = sx(x0) + 8, "start"
        else:
            tx, anc = sx(x0) - 10, "end"
        return (f'<g class="z" style="--d:{d}ms"><rect x="{sx(x0)}" y="{y}" width="{sx(x1) - sx(x0)}" height="{h}" rx="6" fill="{cor}"/>'
                f'<line x1="{sx(x0)}" x2="{sx(x0)}" y1="{y - 6}" y2="{y + h}" stroke="{COR["ink"]}" stroke-width="1.6"/>'
                f'<line x1="{sx(x0)}" x2="{sx(x0)}" y1="{base_y - 8}" y2="{base_y + 8}" stroke="{COR["ink"]}" stroke-width="2.4"/>'
                f'<text x="{tx}" y="{y + 19}" text-anchor="{anc}" class="zl">{txt1}</text><text x="{tx}" y="{y + 38}" text-anchor="{anc}" class="zs">{txt2}</text></g>')
    g.append(zona(pc, 0.72, 112, 50, "#D6F6E9", f"Cobertura · p ≥ {fnum(pc, 3)} (break-even do mensal)",
                  f"{fnum(V('threshold.cobertura.clientes_ciclo') or 0)} clientes por ciclo · desafio · aqui pesa o recall", 100))
    g.append(zona(wa, cs, 62, 46, "#E6EAED", "E2 · WhatsApp × só e-mail",
                  f"{fnum(V('threshold.canais.whatsapp.n') or 0)} posições seguintes ao topo", 700, "fora"))
    g.append(zona(ts, 0.72, 12, 44, "#FFF1C9", f"Cupom · t* = {fnum(ts, 2)} (só mensal)",
                  f"{fnum(V('threshold.cupom.clientes_ciclo') or 0)} clientes · aqui pesa a precisão", 1300, "fora"))
    g.append(f'<g class="z" style="--d:1700ms"><rect x="{sx(cs)}" y="62" width="{sx(0.72) - sx(cs)}" height="46" rx="6" fill="#EDE7DA"/>'
             f'<text x="{sx(cs) + 8}" y="81" class="zl">E3 · CS</text><text x="{sx(cs) + 8}" y="100" class="zs">topo {fnum(V("threshold.canais.cs.n") or 0)}</text></g>')
    # clientes reais: guias em cotovelo até uma coluna de rótulos à direita (nenhuma guia cruza outra ou um rótulo)
    cl = D.get("clientes", {}).get("lista", [])
    pos = [("C1", 0, "cupom (E1-B)", COR["sold"]), ("C2", 1, "só desafio", COR["vs"]), ("C3", 2, "silêncio: anual parado", COR["risco"])]
    pos = [p_ for p_ in pos if p_[1] < len(cl)]
    pos.sort(key=lambda p_: cl[p_[1]]["score"])           # o mais à esquerda fica na linha de cima: nenhuma guia cruza outra
    xl = sx(0.24)
    for k, (nome, i, papel, cor) in enumerate(pos):
        sc = cl[i]["score"]
        x = sx(sc)
        USADAS.add(f"clientes.lista[{i}].score")
        y = 236 + k * 32
        marca = (f'<circle cx="{x}" cy="{base_y}" r="8" fill="#F5F8F6" stroke="{cor}" stroke-width="3"/>' if i == 2 else
                 f'<circle cx="{x}" cy="{base_y}" r="8" fill="{cor}"/>')
        g.append(f'<g class="pin" style="--d:{2100 + k * 250}ms">{marca}<path d="M{x} {base_y + 9} V{y - 5} H{xl + 8}" fill="none" stroke="{cor}" stroke-width="1.4"/>'
                 f'<text x="{xl}" y="{y}" text-anchor="end" class="pl" fill="{cor}">{nome} · score {fnum(sc, 2)} → {papel}</text></g>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Régua do score com os três cortes">{"".join(g)}</svg>'
    return fig(3, "A régua do score: onde cada canal começa e onde caem os três clientes reais",
               "cada faixa nasce no corte do seu canal; C3 tem score maior que C2 e recebe silêncio: o estrato pesa mais que o score.",
               svg)


def fig_poder() -> str:
    W, Hh, ml, mr, mt, mb = 1000, 360, 64, 150, 34, 56
    x0, x1 = 0.6, 8
    sx = lambda v: ml + (v - x0) / (x1 - x0) * (W - ml - mr)
    sy = lambda v: Hh - mb - (v - 0.5) / 0.58 * (Hh - mt - mb)
    g = [f'<text x="{ml}" y="{mt - 16}" class="axt">↑ chance de adotar um efeito real (efeito de interesse)</text>']
    for v in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        forte = v == 0.8
        g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{"#0D1B2A" if forte else "#DCE3DF"}" stroke-width="{1.4 if forte else 1}"{" stroke-dasharray=\"6 4\"" if forte else ""}/>'
                 f'<text x="{ml - 10}" y="{sy(v) + 5:.1f}" text-anchor="end" class="ax">{fnum(v * 100)}%</text>')
    g.append(f'<text x="{sx(8):.1f}" y="{sy(0.8) - 8:.1f}" text-anchor="end" class="axs">80%: mínimo para concluir</text>')
    for c in range(1, 9):
        g.append(f'<text x="{sx(c):.1f}" y="{Hh - mb + 24}" text-anchor="middle" class="ax">{c}</text>')
    g.append(f'<text x="{W - mr}" y="{Hh - 8}" text-anchor="end" class="axt">ciclos de 60 dias no teste →</text>')
    cores = {"e1": COR["sold"], "e2": COR["muted"], "e3": COR["risco"], "e5": COR["vs"], "holdout": COR["ink"]}
    nomes = {"e1": "E1 · cupom", "e2": "E2 · WhatsApp"}
    for j, e in enumerate(["e1", "e2"]):
        pc = OPT(f"experimentos_v2.{e}.por_ciclo") or []
        cc = V(f"experimentos_v2.{e}.ciclos_para_concluir")
        sem = V(f"experimentos_v2.{e}.semana_conclusao") or 0
        pts = [(p["ciclos"], p["p_adotar_se_interesse"]) for p in pc if p["ciclos"] <= x1]
        if not pts:
            continue
        d = "M" + " L".join(f"{sx(c):.1f} {sy(v):.1f}" for c, v in pts)
        g.append(f'<path class="draw" style="--d:{j * 500}ms" d="{d}" fill="none" stroke="{cores[e]}" stroke-width="3.2"/>')
        cf, vf = pts[-1]
        g.append(f'<text x="{sx(cf) + 10:.1f}" y="{sy(vf) + 5:.1f}" class="pl" fill="{cores[e]}">{nomes[e]}</text>')
        vv = dict(pts).get(cc)
        if cc and vv:
            g.append(f'<g class="pin" style="--d:{1300 + j * 300}ms"><circle cx="{sx(cc):.1f}" cy="{sy(vv):.1f}" r="7.5" fill="#F5F8F6" stroke="{cores[e]}" stroke-width="3"/>'
                     + (f'<text x="{sx(cc) - 14:.1f}" y="{sy(vv) - 14:.1f}" text-anchor="end" class="bs">{cc} ciclos · sem. {fnum(round(sem))}</text></g>' if e == "e2" else
                       f'<text x="{sx(cc):.1f}" y="{sy(vv) + 27:.1f}" text-anchor="middle" class="bs">{cc} ciclos · sem. {fnum(round(sem))}</text></g>'))
    um = [e for e in ("holdout", "e5", "e3") if V(f"experimentos_v2.{e}.ciclos_para_concluir") == 1]
    for k, e in enumerate(um):
        v = V(f"experimentos_v2.{e}.p_adotar_na_conclusao") or 0
        xk = sx(1) + (k - 1) * 22
        g.append(f'<g class="pin" style="--d:{900 + k * 200}ms"><rect x="{xk - 6:.1f}" y="{sy(v) - 6:.1f}" width="12" height="12" fill="{cores[e]}" stroke="#F5F8F6" stroke-width="1.5" transform="rotate(45 {xk:.1f} {sy(v):.1f})"/></g>')
    sem1 = V("experimentos_v2.holdout.semana_conclusao") or 0
    rot = {"holdout": "holdout", "e5": "E5", "e3": "E3"}
    g.append(f'<g class="pin" style="--d:1500ms"><path d="M{sx(1) + 26:.1f} {sy(1.0) - 6:.1f} V{sy(1.05):.1f} H{sx(1.45):.1f}" fill="none" stroke="#0D1B2A"/>'
             f'<text x="{sx(1.5):.1f}" y="{sy(1.05) + 5:.1f}" class="pl">1 ciclo basta: '
             + ", ".join(f'<tspan fill="{cores[e]}">◆ {rot[e]}</tspan>' for e in um)
             + f' decidem na semana {fnum(round(sem1))}</text></g>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Probabilidade de concluir cada teste por ciclo">{"".join(g)}</svg>'
    return fig(4, "Quanto tempo cada teste leva para concluir com 80% de chance (gate pré-registrado: IC80% unilateral)",
               "cada ciclo soma pessoas ao teste e a curva sobe; o anel marca o ciclo em que a chance de adotar um efeito real passa de 80%, que vira a data de decisão.",
               svg)


def fig_cascata() -> str:
    c = "roi_v2.ciclo"
    itens = [("Benefício incremental", V(f"{c}.beneficio_incremental_brl"), "b"),
             ("E-mail + push", -(V(f"{c}.custos_caixa_brl.email_push") or 0), "c"),
             ("WhatsApp (E2)", -(V(f"{c}.custos_caixa_brl.whatsapp") or 0), "c"),
             ("Ligação do CS (E3)", -(V(f"{c}.custos_caixa_brl.ligacao_cs") or 0), "c"),
             ("Cupons resgatados", -(V(f"{c}.custos_caixa_brl.cupom") or 0), "s"),
             ("IA: tokens, infra e reserva", -(V(f"{c}.custos_caixa_brl.ia") or 0), "c"),
             ("Lucro de caixa", V(f"{c}.lucro_caixa_ciclo_brl"), "t"),
             ("Fadiga [H]", -(V(f"{c}.custo_fadiga_brl") or 0), "f"),
             ("Lucro econômico", V(f"{c}.lucro_ciclo_brl"), "z")]
    W, Hh, ml, mr, mt, mb = 1000, 400, 70, 20, 40, 92
    n = len(itens)
    bw = (W - ml - mr) / n
    ymax = 50000
    sy = lambda v: Hh - mb - v / ymax * (Hh - mt - mb)
    g = [f'<text x="{ml}" y="{mt - 20}" class="axt">↑ R$ por ciclo de 60 dias</text>']
    for v in [0, 10000, 20000, 30000, 40000, 50000]:
        g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="#DCE3DF"/><text x="{ml - 8}" y="{sy(v) + 5:.1f}" text-anchor="end" class="ax">{fnum(v / 1000)} mil</text>')
    cor = {"b": "#00C389", "c": "#8A939C", "s": "#FFE08A", "t": "#0D1B2A", "f": "#FF5A47", "z": "#FFC83D"}
    nivel = 0.0
    for i, (lab, v, tipo) in enumerate(itens):
        v = v or 0
        x = ml + i * bw + bw * 0.18
        w = bw * 0.64
        if tipo in ("b", "t", "z"):
            top, bot, nivel = v, 0, v
        else:
            top, bot = nivel, nivel + v
            nivel = bot
        y1, y2 = sy(max(top, bot)), sy(min(top, bot))
        h = max(y2 - y1, 3)
        extra = ' fill-opacity=".35" stroke="#C43B15" stroke-dasharray="4 3"' if tipo == "f" else ""
        g.append(f'<g class="bar" style="--d:{i * 200}ms"><rect x="{x:.1f}" y="{y1:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{cor[tipo]}"{extra}/>'
                 f'<text x="{x + w / 2:.1f}" y="{y1 - 10:.1f}" text-anchor="middle" class="bv">{brl_txt(v, abs(v) >= 1000)}</text></g>')
        if i < n - 1 and tipo not in ("t", "z"):
            g.append(f'<line x1="{x + w:.1f}" x2="{x + bw:.1f}" y1="{sy(nivel):.1f}" y2="{sy(nivel):.1f}" stroke="#4A5A68" stroke-dasharray="2 3"/>')
        for li, t in enumerate(wrap(lab, 12)):
            g.append(f'<text x="{x + w / 2:.1f}" y="{Hh - mb + 24 + li * 18}" text-anchor="middle" class="ax{" axb" if tipo in ("t", "z") else ""}">{esc(t)}</text>')
    reg = V("roi_v2.regime.lucro_mes_brl") or 0
    liq = V("roi_v2.lucro_mes_liquido_revisao_mlops_brl") or 0
    g.append(f'<g class="pin" style="--d:1900ms"><text x="{W - mr}" y="{mt - 20}" text-anchor="end" class="pl">÷ 2 = {brl_txt(reg, True)}/mês; − {brl_txt(reg - liq, True)} de equipe = {brl_txt(liq, True)}/mês</text></g>')
    svg = f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Cascata do lucro de um ciclo">{"".join(g)}</svg>'
    return fig(5, "A conta de um ciclo, do benefício ao lucro: canal e IA são degraus pequenos; o maior desconto é a fadiga, que fica fora do caixa",
               "as barras caem na ordem em que o dinheiro sai: verde é o que a retenção devolve, cinza o custo de canal e IA, Sol o cupom, coral tracejado a fadiga [H].",
               svg)


# ----------------------------------------------------------------------------------------------------------------
# 3. Conteúdo (texto escrito pelo grupo; números por chave)
# ----------------------------------------------------------------------------------------------------------------
SECOES: list[tuple[str, str, str]] = []   # (id, rótulo curto, html)


def secao(sid: str, num: str, curto: str, eyebrow: str, titulo: str, edai: str, corpo: str, pag: int, fontes_: str) -> None:
    h = (f'<section class="sec" id="{sid}"><div class="abre"><div class="num">{int(num):02d}<small>{esc(curto)}</small></div>'
         f'<div><div class="olho"><i></i>{eyebrow.capitalize()}</div><h2>{titulo}</h2>'
         f'<p class="edai"><b>E daí?</b> {edai}</p></div></div>{corpo}{fontes_.replace("{SEC}", num)}</section>')
    SECOES.append((sid, f"{num} · {curto}", h))


def capa() -> str:
    r = "roi_v2.sensibilidade_v2"
    c = "experimentos_v2.cronograma"
    fim = V(f"{c}[7].semana") or 40
    # a rota da marca é o calendário: pino coral na largada, anel na decisão final; cada marco na sua semana real
    W, Y = 1000, 84
    x0, x1 = 40, W - 60
    sx = lambda sem: x0 + sem / fim * (x1 - x0)
    marcos = [(0, "largada", "ciclo 1 · metade A", True), (V(f"{c}[4].semana"), "só segurança", "nenhum teste decide aqui", False),
              (V(f"{c}[5].semana"), "holdout, E3, E5", "1ª leitura de valor", True),
              (V(f"{c}[6].semana"), "WhatsApp (E2)", "decisão", False), (fim, "cupom (E1)", "decisão", True)]
    mk = []
    for j, (sem, lab, sub, cima) in enumerate(marcos):
        if sem is None:
            continue
        x = sx(sem)
        anc = "start" if j == 0 else "end" if j == len(marcos) - 1 else "middle"
        yt, ys = (Y - 40, Y - 22) if cima else (Y + 44, Y + 62)
        if j == 0:
            mark = f'<circle cx="{x}" cy="{Y}" r="11" fill="#FF5A47"/>'
        elif j == len(marcos) - 1:
            mark = f'<circle cx="{x}" cy="{Y}" r="11" fill="#F5F8F6" stroke="#00C389" stroke-width="5"/>'
        else:
            mark = f'<circle cx="{x}" cy="{Y}" r="8" fill="#F5F8F6" stroke="#0D1B2A" stroke-width="3"/>'
        mk.append(f'<g class="cvm" style="transition-delay:{300 + j * 300}ms">{mark}'
                  f'<line x1="{x}" x2="{x}" y1="{Y + (-14 if cima else 14)}" y2="{Y + (-18 if cima else 24)}" stroke="#0D1B2A"/>'
                  f'<text class="cvt" x="{x}" y="{yt}" text-anchor="{anc}">S{fnum(round(sem))} · {lab}</text>'
                  f'<text class="cvs" x="{x}" y="{ys}" text-anchor="{anc}">{sub}</text></g>')
    lista = "".join(f'<li><b>S{fnum(round(sem))}</b> {lab} · <span>{sub}</span></li>' for sem, lab, sub, _ in marcos if sem is not None)
    rota = (f'<ol class="cv-lista" aria-label="Calendário do plano em semanas">{lista}</ol><svg class="cv-rota" viewBox="0 0 {W} 176" aria-label="O plano como rota: da largada à decisão do cupom, em semanas">'
            f'<path class="draw" d="M{x0} {Y} L{x1} {Y}" fill="none" stroke="#00C389" stroke-width="10" stroke-linecap="round"/>'
            f'<rect x="{x0}" y="{Y + 20}" width="{sx(10) - x0}" height="3" fill="#0D1B2A" opacity=".18"/>'
            f'<text class="cvs" x="{x0}" y="{Y + 88}">↑ as 10 semanas do pedido</text>'
            + "".join(mk) + '</svg>')
    return f"""
<header class="capa" id="capa">
  <div class="olho"><i></i>Plano de Intervenção de Risco (Churn) · Trilha de Negócios · S10</div>
  <h1>Quem recebe o quê, quando, e como medimos</h1>
  <p class="sub">Segmentos vindos do modelo, um playbook com drivers que podem ser derrubados, experimentos com poder declarado e o ROI da retenção: <b>o “como” da recomendação ao Conselho</b>.</p>
  <div class="sv">{rota}</div>
  <div class="cv-map"><div><b>{LK("board")}</b>decide: a tese, a objeção e o pedido</div><div class="on"><b>Este Plano</b>executa: quem recebe o quê, quando e como medimos</div><div><b>{LK("excel", "Modelo de ROI")}</b>faz a conta: fórmulas vivas, cenários e checks (Excel)</div></div>
  <div class="cv-meta"><b>Grupo 12</b> · Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião · MBA em IA e Dados, Inteli · dez/2026 · carteira de 30/09/2026, {RN("politica_v2.carteira.resumo.n")} pagantes</div>
  <p class="cv-ver">Versão dos números: enunciado + dados entregues (CAC de {RB(r + ".kpi_cac_base")}; CRM de {RB("roi_v2.orcamento.orcamento_mes_brl")} por mês). Com a régua do “case v2” da Aula 7 (LTV de {RB(r + ".ltv_v2_brl")}, CAC de {RB(r + ".kpi_cac_v2")}), o corte do cupom iria a {RD(r + ".t_star_v2")}, dentro da faixa: a decisão não muda. Passe o mouse num número para ver a chave no results.json; <span class="h">H</span> marca hipótese do grupo.</p>
</header>"""


def s1():
    r = "politica_v2.carteira.resumo"
    tiles = [
        (RN("threshold.cobertura.clientes_ciclo"), "clientes por ciclo recebem o desafio grátis", f"{RP('threshold.cobertura.pct_ativos')} dos ativos"),
        (RN("threshold.cupom.clientes_ciclo"), f"acima de t* = {RD('threshold.cupom.t_operacional')} entram no teste do cupom", f"{RN(r + '.cupons')} recebem o cupom (E1, 50/50)"),
        (RN("politica_v2.silencio.canonico"), "anuais parados ficam em silêncio", "o contato faz esse grupo sair mais"),
        (RB("roi_v2.lucro_mes_liquido_revisao_mlops_brl", True), "de lucro por mês em regime, depois da equipe", f"{RB('roi_v2.regime.lucro_mes_brl', True)} antes − {der(lambda a, b: a + b, ["roi_v2.payback_projeto.premissas.revisao_humana_mes_brl", "roi_v2.payback_projeto.premissas.mlops_mes_brl"], lambda v: brl_txt(v, True))} de equipe · ROI do ciclo {RX('roi_v2.regime.roi_lucro_sobre_custo_total')}"),
        (RB("roi_v2.ciclo.custo_por_retido_caixa_brl", False, 0), "de custo de caixa por retido", f"CAC: {RB('roi_v2.sensibilidade_v2.kpi_cac_base')}"),
    ]
    cls = ["v", "", "c", "s", ""]
    th = "".join(f'<div class="tile {k}"><div class="te">{b}</div><div class="tn">{"<mark>" + a + "</mark>" if k == "s" else a}</div><div class="ts">{c}</div></div>'
                 for (a, b, c), k in zip(tiles, cls))
    corpo = f"""
<div class="tiles">{th}</div>
<div class="grid2">
 <div class="box ask"><h3>O que o Conselho aprova ({LK("board", "Board Deck, slide 4")})</h3>
  <ul class="tight">
   <li><b>CRM em regime:</b> até {RB("roi_v2.orcamento.reservado_mes_brl", True)}/mês ({RP("roi_v2.orcamento.fracao_reservada_mes")} dos {RB("roi_v2.orcamento.orcamento_mes_brl", True)}; esperado {RB("roi_v2.orcamento.esperado_mes_brl", True)}, IA incluída).</li>
   <li><b>Projeto:</b> {RB("roi_v2.payback_projeto.premissas.implantacao_brl", True)} de implantação + {der(lambda a, b: a + b, ["roi_v2.payback_projeto.premissas.revisao_humana_mes_brl", "roi_v2.payback_projeto.premissas.mlops_mes_brl"], lambda v: brl_txt(v, True))}/mês de equipe (revisão humana e MLOps {H(True)}).</li>
   <li><b>10 semanas com gates:</b> segurança na semana {RW("experimentos_v2.cronograma[4].semana")}, valor na {RW("experimentos_v2.holdout.semana_conclusao")} (o cupom segue em teste até a {RW("experimentos_v2.e1.semana_conclusao")}); <b>holdout de 10%</b> e <b>silêncio</b> para o anual parado.</li>
  </ul></div>
 <div class="box honest"><h3>Onde está o valor, sem exagero</h3>
  <p>A <b>regra econômica</b> evita {der(lambda v: -v, ["politica_v2.comparacao.carteira.ingenua_menos_so_estrato_brl"], lambda v: brl_txt(v, True))} por ciclo contra cupom para todo o mensal. O <b>score</b> soma {RB("politica_v2.onde_o_modelo_paga.cupom.delta_brl", False)} por ciclo (IC90 {RIC("politica_v2.onde_o_modelo_paga.cupom.ic90", "brl")}: pode ser zero) e vale até {RB("politica_v2.onde_o_modelo_paga.canal_escasso.delta_brl", True)} se o E2 ou o E3 provarem efeito. Devolve {RP("roi_v2.dimensionamento.pct_churn_devolvido_60d")} do churn da janela: alavanca, não solução.</p></div>
</div>
{fig_waffle()}"""
    secao("s1", "1", "Sumário executivo", "SUMÁRIO EXECUTIVO",
          f"Com {RP('roi_v2.orcamento.fracao_esperada_mes', 0)} do CRM: desafio para quase todos, cupom só no topo do mensal, silêncio para quem o contato acorda",
          f"Cada cliente recebe uma decisão por ciclo de 60 dias; o que ainda não sabemos, os testes respondem nas semanas {RW('experimentos_v2.e3.semana_conclusao')}, {RW('experimentos_v2.e2.semana_conclusao')} e {RW('experimentos_v2.e1.semana_conclusao')}. A tese e a objeção estão no {LK("board")}; a conta, no {LK("excel", "Excel")}.",
          corpo, 1, fonte("results.json → politica_v2.carteira.resumo, threshold.cobertura/cupom, roi_v2.regime/ciclo/orcamento/dimensionamento, politica_v2.comparacao/onde_o_modelo_paga",
                          "notebook 17_politica_v2"))


SEGS = ["perdendo", "corrida_prova", "corrida_longa", "pedal", "corrida_10k", "caminhada", "corrida_5k", "estudio", "forca", "companhia", "pausa"]

# Quadrantes no vocabulário da Aula 7, coerentes com a decisão da célula. Risco "alto" = faixa alta do modelo
# (lift ≥ segmentos.regras.faixa_alto_lift); valor "alto" = acima do valor médio por segmento.
QUAD = {"Priorizar": ("Intervir já: desafio com o gancho do segmento; cupom só acima de t*; topo da fila nos testes de canal", COR["risco"], "q-priorizar", "Intervir já"),
        "Proteger": ("Proteger o valor: desafio com o gancho; cupom só acima de t*", COR["ret"], "q-proteger", "Proteger"),
        "Manter": ("Manter com o desafio barato (e-mail + push); sem desconto fora do topo; vigiar fadiga no holdout", COR["neutro"], "q-manter", "Desafio barato"),
        "Monitorar": ("Desafio leve; observar no holdout antes de gastar mais", "#E3A400", "q-monitorar", "Desafio leve"),
        "Não acordar": ("Silêncio para o anual parado; os ativos do segmento seguem a regra comum", COR["pulso"], "q-naoacordar", "Silêncio nos parados"),
        "A validar": ("Menos de 400 pagantes: a leitura do segmento é sinal até acumular n; no R, teste E4", COR["muted"], "q-validar", "Ler como sinal")}


def quadrante_de(sid):
    """Quadrante canônico (segmentos.quadrante_canonico, o mesmo do Board Deck)."""
    q = V(CQ(sid, "quadrante_canonico"))
    return q if q in QUAD else "Monitorar"


def marcador(sid) -> str:
    return (f" {chip('A validar')}" if OPT(CQ(sid, "marcador")) else "")


def chip(q):
    return f"<span class='q {QUAD[q][2]}'>{q}</span>"


def tabela_quadrantes() -> str:
    tot = dv(lambda *a: sum(a), [CQ(x, "valor_em_risco_brl") for x in SEGS]) or 1
    grupos = {}
    for sid in SEGS:
        grupos.setdefault(quadrante_de(sid), []).append(sid)
    linhas, vazios = [], []
    for q in ["Priorizar", "Proteger", "Monitorar", "Manter", "Não acordar"]:
        sids = grupos.get(q, [])
        if not sids:
            vazios.append(q)
            continue
        ks_n = [CQ(x, "n_P1_P2") for x in sids]
        ks_v = [CQ(x, "valor_em_risco_brl") for x in sids]
        nomes = ", ".join(RT(SK(x, "segmento")) + (" <small>(a validar)</small>" if OPT(CQ(x, "marcador")) else "") for x in sids)
        n = der(lambda *a: sum(a), ks_n, fnum)
        v = der(lambda *a: sum(a), ks_v, lambda x: brl_txt(x, True))
        pv = der(lambda *a: sum(a) / tot, ks_v, lambda x: fnum(x * 100, 1) + "%")
        linhas.append(f"<tr><td>{chip(q)}</td><td>{nomes}</td><td class='r'>{n}</td><td class='r'><b>{v}</b><br><small>{pv}</small></td><td>{QUAD[q][0]}</td></tr>")
    return ("<table class='t sm'><thead><tr><th>Quadrante</th><th>Segmentos</th><th class='r'>Pagantes<br>P1 + P2</th><th class='r'>R$ em risco<br>(% do total)</th><th>Decisão</th></tr></thead>"
            f"<tbody>{''.join(linhas)}</tbody></table>"
            + (f"<p class='note'>{' e '.join(vazios)} sem segmento nesta carteira; as regras valem se algum segmento migrar ({'; '.join(f'{q}: {QUAD[q][0].lower()}' for q in vazios)}).</p>" if vazios else ""))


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
        fases.append(f"<b>{RT(b + '.nome')}</b> ({RT(b + '.faixa_meses')}): {RN(b + '.n')} pagantes, risco {RP(b + '.p_P1')} no mensal, {RP(b + '.pct_top_300', 0)} do topo 300")
    fa = "segmentos.faixas.alto"
    corpo = f"""
<div class="box crit"><h3>Critério de valor (declarado)</h3>
<p><b>R$ em risco</b> = soma, cliente a cliente, de <i>risco previsto × valor de reter</i>; valor de reter = φ {H()} × LTV de 12 meses ({RB("canonicos.ltv.manchete_brl")} no mensal, líquido de taxa e custo de servir; LTV/CAC {RD("canonicos.ltv.ltv_cac", 1)}). <b>Risco alto</b>: {RT("segmentos.quadrante_canonico.criterio.risco")}. <b>Valor alto</b>: {RT("segmentos.quadrante_canonico.criterio.valor")} ({RB("segmentos.quadrante_canonico.criterio.valor_por_pessoa_carteira_brl", False, 2)}). {RT("segmentos.quadrante_canonico.criterio.zonas")}. Idade e gênero não entram.</p></div>
{fig_quadrante()}


{tabela_quadrantes()}
<p class="note">Públicos: <b>P1</b> mensal ativo; <b>P2</b> anual com renovação ligada; <b>parado</b> = anual sem treino há 2 meses; <b>R</b> = renovação já desligada ({der(lambda a, b, c: a + b + c, ['politica_v2.carteira.resumo.por_fila_acao.R | contatar', 'politica_v2.carteira.resumo.por_fila_acao.R | deixar ir', 'politica_v2.carteira.resumo.por_fila_acao.R | holdout'], fnum)}; fora da matriz, {chip("A validar")} pelo E4). A oferta segue o público porque foi o público que reagiu diferente na campanha de agosto (seção 4).</p>
<p class="note"><b>Tempo de casa, o segundo eixo (muda o tom, nunca o incentivo):</b> {" · ".join(fases)}</p>"""
    secao("s2", "2", "Quem é alvo", "QUEM É ALVO",
          f"Por pessoa, o R$ em risco acompanha o risco (Spearman {RD('segmentos.quadrante_canonico.spearman_lift_valor_por_pessoa')}); no total, segue o tamanho do segmento",
          f"Então o risco decide a intensidade e o tamanho não decide nada sozinho: {der(lambda *a: sum(1 for x in a if x == 'Priorizar'), [CQ(x, 'quadrante_canonico') for x in SEGS], fnum)} segmentos vão para Priorizar; o Estúdio, com o maior total ({RB(CQ('estudio', 'valor_em_risco_brl'), True)}), fica em Manter, porque gastar mais onde o risco por pessoa é baixo não se paga. O anual parado sai da matriz.",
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
    if (OPT(CQ(sid, "nao_perturbe_v2")) or 0) > 0:
        fora += f" · silêncio {RN(CQ(sid, 'nao_perturbe_v2'))} (dos {RN('politica_v2.silencio.canonico')} do ciclo)"
    extra = ""
    if sid == "perdendo":
        o = "politica_v2.oferta_pausa_lesao"
        extra = (f'<div class="opt">{H()} Caso lesão: pausa de até 60 dias, não testada; paga se ≥ {RP(o + ".retorno_break_even", 0)} de quem sairia voltar. '
                 f'Lesão não está no score: só a pedido e com consentimento, nunca na mensagem, fora do ROI.</div>')
    oferta = ("nenhuma (silêncio)" if sid == "pausa" else f"{gancho(sid)} Reforço: {canal}.")
    return f"""
<article class="card c-{QUAD[q][2]}" id="seg-{sid}">
 <header><h3>{RT(SK(sid, 'segmento'))}</h3><span>{chip(q)}{marcador(sid)}</span></header>
 <div class="nums"><div><b>{RN(SK(sid, 'n'))}</b>pagantes (todos)</div><div class="dest"><b>{RX(CQ(sid, 'lift'), 2)}</b>lift de risco</div><div><b>{RP(SK(sid, 'p_P1'))}</b>risco no mensal</div><div><b>{RB(CQ(sid, 'valor_em_risco_por_pessoa_brl'), False, 2)}</b>em risco por pessoa</div></div>
 <dl>
  <dt>Driver</dt><dd>{H()} {af}</dd>
  <dt>Métrica</dt><dd>{met}</dd>
  <dt>Refuta se</dt><dd>{ref}</dd>{resultado_driver(sid)}
  <dt>Conteúdo</dt><dd>{oferta}{"" if sid == "pausa" else f" <i>{ex}</i>"}</dd>
  <dt>Fora · KPI</dt><dd>{fora} · KPI: {kpi}; saída 60 d tratado × holdout</dd>
 </dl>{extra}
</article>"""


def s3():
    cards = "".join(card(s) for s in SEGS)
    rq = "politica_v2.quem_fica_de_fora.R_evidencia"
    corpo = f"""
<div class="box rule"><h3>Como ler as fichas</h3>
<ul>
 <li><b>Incentivo (igual para todo segmento):</b> P1 e P2 ativos acima do break-even (score p* = {RD("threshold.cobertura.p_star_P1", 3)} no mensal, {RD("threshold.cobertura.p_star_P2", 3)} no anual) recebem o desafio do mês, uma vez a cada 60 dias; no mensal acima de t* = {RD("threshold.cupom.t_operacional")}, o E1 sorteia cupom × desafio; o topo {RN("threshold.canais.cs.n")} entra no E3 (CS) e os {RN("threshold.canais.whatsapp.n")} seguintes no E2 (WhatsApp). </li>
 <li><b>Conteúdo (muda por segmento):</b> o gancho do desafio, o tom e o reforço de canal (formato e momento do push ou do e-mail, dentro de {RN("politica_v2.carteira.resumo.push_max_por_cliente")} push por semana). Essa personalização é uma hipótese {H()} e é <b>testada no E5</b>: {RT("experimentos_v2.e5.bracos.B")} × {RT("experimentos_v2.e5.bracos.A")}, em {RT("experimentos_v2.e5.populacao")}; decide na semana {RW("experimentos_v2.e5.semana_conclusao")} pela adesão, com a saída como guarda.</li>
 <li><b>Oferta anual excluída, com evidência (sem E6):</b> o mês grátis no anual ativo mudou a saída em {RPP("threshold.oferta_anual.efeito_cupom_anual_ativo_pp", 1, True) if False else _fmt("threshold.oferta_anual.efeito_cupom_anual_ativo_pp", lambda v: ("+" if v > 0 else "") + fnum(v, 1) + " p.p.")} {RIC("threshold.oferta_anual.ic_pp", "num", 1)} contra {_fmt("threshold.oferta_anual.efeito_desafio_anual_ativo_pp", lambda v: fnum(v, 1) + " p.p.")} do desafio; no topo do anual renderia {RB("threshold.oferta_anual.topo_P2_mesmo_percentil.lucro_sobre_desafio_brl", True)} por ciclo contra o desafio.</li>
</ul></div>
<p class="note"><b>Duas bases de “pagantes”:</b> a ficha conta todos os públicos do segmento (P1, P2, parados e R); a Figura 2 e a tabela da seção 2 contam só P1 + P2, os públicos que recebem incentivo. Mensagens ilustrativas; a real é escrita pela IA com os números da pessoa (seção 5). Três drivers já foram testados nos cortes de fev a jun ({RT("drivers.natureza")}): Estúdio <b>{RT("drivers.resumo.estudio")}</b>, Ciclista e Corredor de prova <b>inconclusivos</b>; os demais seguem {H()} até o E1 e o E5.</p>
<div class="cards">{cards}
<article class="card c-q-validar" id="seg-R">
 <header><h3>R · renovação desligada</h3>{chip('A validar')}</header>
 <p class="note">{RN("politica_v2.carteira.resumo.e4.E4-e-mail")} no e-mail (E4) · {RN("politica_v2.carteira.resumo.e4.E4-controle")} no controle · {RN("politica_v2.quem_fica_de_fora.R_parado_deixar_ir")} parados: deixar ir</p>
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


def frase_tradeoff() -> str:
    """Frase do grupo com a precisão canônica na manchete (48,8%, média das três dobras); a da dobra 01/08 vai rotulada."""
    k = "threshold.frase_precisao_recall"
    t = V(k) or ""
    m = re.search(r", onde a precisão observada na dobra 01/08 \(controle\) foi [\d,]+%\.", t)
    if not m:
        return RT(k)
    pc = "validacao.precisao_cupom"
    return (_span(esc(t[:m.start()]), k).replace('class="k"', 'class="k tx"', 1)
            + f", onde a precisão é {RP(pc + '.manchete')} (média das três dobras fora do tempo; {RP(pc + '.dobra_01_08_controle')} na dobra 01/08)."
            + _span(esc(t[m.end():]), k).replace('class="k"', 'class="k tx"', 1))


def s4():
    tc = "threshold.tabela_cortes"
    rows = []
    for i in [0, 1, 5, 8, 10, 9]:
        b = f"{tc}[{i}]"
        lucro = RB(b + ".lucro_esperado_brl", True) if OPT(b + ".lucro_esperado_brl") is not None else "<i>teste</i>"
        pfn = RB(b + ".perda_fn_liquida_brl", True) if OPT(b + ".perda_fn_liquida_brl") is not None else "—"
        hl = " class='hl'" if i == 5 else ""
        man = (f"<small>{RP('validacao.precisao_cupom.manchete')} nas 3 dobras</small>" if i == 5 else "")
        rows.append(f"<tr{hl}><td>{RT(b + '.corte')}</td><td class='r'>{RN(b + '.clientes_ciclo')}</td>"
                    f"<td class='r'>{RP(b + '.precisao')}{man}</td><td class='r'>{RP(b + '.recall', 0)}</td>"
                    f"<td class='r'>{pfn}</td><td class='r'>{lucro}</td></tr>")
    m = "threshold.matriz_confusao_t_star"
    pc = "payoff.criterios"
    pq = "campanha.anual_ligado_parado_qualquer"
    corpo = f"""
{fig_regua()}
<div class="quote"><span class="ql2">A frase do trade-off (do grupo)</span>{frase_tradeoff()}</div>
<table class="t"><thead><tr><th>Corte (um ciclo, fora do holdout)</th><th class='r'>Clientes</th><th class='r'>Precisão<br>(dobra 01/08)</th><th class='r'>Recall<br>(dobra 01/08)</th><th class='r'>Perda por FN<br>(líquida)</th><th class='r'>Lucro<br>esperado</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<ul class="tight note">
 <li><b>Precisão do cupom</b> (manchete canônica): {RP("validacao.precisao_cupom.manchete")} {RIC("validacao.precisao_cupom.manchete_ic")} na média das três dobras fora do tempo; {RP("validacao.precisao_cupom.dobra_01_08_controle")} na dobra 01/08 (controle); {RP("validacao.precisao_cupom.esperada_carteira_30_09")} esperada na carteira de 30/09 (é a meta do KPI); break-even {RP("validacao.precisao_cupom.break_even")}.</li>
 <li><b>Perda por FN</b> = N × churn × (1 − recall) × LTV (Aula 7) × uplift × φ: só o que o contato teria salvo. WhatsApp e CS não têm lucro esperado: nunca testados, entram com efeito zero.</li>
 <li><b>Matriz de confusão em R$ no t*</b>: acerto {RB(m + ".vp.brl_total", True)}, falso positivo {RB(m + ".fp.brl_total", True)} ({RB(m + ".fp.brl_por_cliente", False, 2)} por pessoa), falso negativo {RB(m + ".fn.brl_total", True)} (ainda recebe o desafio), verdadeiro negativo {RB(m + ".vn.brl_total", True)}; soma {RB(m + ".soma_brl", True)} por ciclo. Detalhe no {LK("card")} e no {LK("excel", "Excel")} (aba Cortes).</li>
 <li><b>Payoff</b> (Maximin, Laplace, Maximax, regret): Laplace escolhe {RD("payoff.criterios.laplace.escolha")}; a matriz está no {LK("excel", "Excel")} (aba Payoff) e a leitura no {LK("board")}.</li>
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


def prompt_cor(txt: str) -> str:
    """Prompt em blocos: cada origem com uma cor (regra = Sol, segmentação = verde, modelo = azul, proibido = coral)."""
    out = []
    for ln in txt.split("\n"):
        e = esc(ln)
        cls = ("b1" if "regra" in ln or "dados reais" in ln else "b2" if "segmenta" in ln or "tempo de casa" in ln else
               "b3" if "score" in ln and "NUNCA" not in ln and "Nunca" not in ln or "SHAP" in ln else "b4" if "unca" in ln or "cancelar" in ln else "")
        out.append(f'<span class="{cls}">{e}</span>' if cls else e)
    return "\n".join(out)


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
 <div><h4>Estrutura do prompt (segmento + score + variáveis)</h4><pre class="mono">{prompt_cor(prompt)}</pre></div>
 <div><h4>Exemplo real (prompt → mensagem)</h4>{exemplo}</div>
</div>
<p class="note"><b>Travas e custo:</b> {RN("canonicos.travas_genai.total_checagens")} checagens ({RN("canonicos.travas_genai.deterministicas")} determinísticas + {RN("canonicos.travas_genai.verificador_llm")} do verificador) passam em 100% no lote v2, inclusive a do <b>gancho do segmento</b>; {RP(g + '.taxa_template')} caíram no texto seguro (template); revisão humana planejada de {RP("roi_v2.payback_projeto.premissas.fracao_mensagens_revisadas")} das mensagens. Custo: {RB(g + ".custo_por_mil_brl", False, 2)} por mil mensagens; linha de IA no ROI de {RB("roi_v2.regime.custos_caixa_mes_brl.ia")} por mês (detalhe no Excel). O efeito do texto contra o template é medido no E5.</p>
<div class="box loop"><h3>Como o segmento retroalimenta o modelo (e não o substitui)</h3>
<ul>
 <li><b>Lê o score:</b> explica {RP("segmentos.alinhamento.eta2_score.P1.segmento_11", 0)} da variação do score no mensal e, sozinho, recupera só {RP("segmentos.alinhamento.auc_oot.fracao_do_ganho_do_modelo.segmento_11", 0)} do ganho de ordenação do modelo: diz <i>onde</i>; o modelo diz <i>quem</i> e <i>quando</i>.</li>
 <li><b>Decide o que fica fora do score:</b> o esporte no modelo mudou o AUC em {RD("segmentos.esporte_no_modelo.dif_auc", 3)} (IC {RIC("segmentos.esporte_no_modelo.dif_auc_ic", "num", 3)}): vive no briefing.</li>
 <li><b>Aponta o ponto cego:</b> calendário {RP("validacao.shap_agrupado.participacao.carteira_30_09.calendário", 0)} do SHAP, comportamento {RP("validacao.shap_agrupado.participacao.carteira_30_09.comportamento", 0)}: o Veterano estável escapa do topo e ganha gancho próprio.</li>
 <li><b>Fecha o ciclo:</b> na semana {RW("experimentos_v2.e5.semana_conclusao")}, o E5 e o holdout por segmento dizem que gancho fica; viés de calibração volta ao modelo (seção 8).</li>
</ul></div>"""
    secao("s5", "5", "Mensagem e GenAI", "DO SEGMENTO AO PROMPT",
          "O segmento escreve o briefing; o score escolhe o momento e a oferta; a IA só redige, dentro de travas que ninguém desliga",
          "Modelo, segmento e texto ficam amarrados num prompt auditável: cada mensagem sabe por que foi escrita e o que não pode dizer. O custo é de centavos; o risco é de tom e de dado sensível, e é ali que estão os controles.",
          corpo, 5, fonte("results.json → genai_v2 (guardrails_final, regeracao_gancho, custo), clientes.lista[0], roi_v2.regime, segmentos.alinhamento, segmentos.esporte_no_modelo, validacao.shap_agrupado",
                          "src/vitaliza/mensagens.py (montar_prompt, contexto_modelo, travas)"))


def be_txt(k: str) -> str:
    """Break-even em p.p.; abaixo de 0,05 p.p. vira "≈ 0" (o texto da IA custa centavos), com o valor exato no título."""
    v = V(k)
    if v is not None and abs(v) * 100 < 0.05:
        return f'<span class="k" data-k="{esc(k)}" title="results.json · {esc(k)} = {fnum(v * 100, 4)} p.p.">≈ 0 *</span>'
    return RPP(k)


def s6():
    e = "experimentos_v2"
    def lin(k, nome, hip):
        b = f"{e}.{k}"
        ciclos = RN(b + ".ciclos_para_concluir") if OPT(b + ".ciclos_para_concluir") is not None else "<i>sem poder</i>"
        sem = (RW(b + ".semana_conclusao") if OPT(b + ".semana_conclusao") is not None else
               f"<i>segurança {RW(e + '.cronograma[4].semana')}; leitura {RW(e + '.cronograma[5].semana')}</i>")
        return (f"<tr><td><b>{nome}</b><br><small>{hip}</small></td><td class='r'>{RN(b + '.n_t_por_ciclo')} × {RN(b + '.n_c_por_ciclo')}</td>"
                f"<td class='r'>{RPP(b + '.delta_esperado')}</td><td class='r'>{be_txt(b + '.break_even_reducao')}</td>"
                f"<td class='r'>{_fmt(b + '.mde_pp_1_ciclo', lambda v: fnum(v, 1) + ' p.p.')}</td>"
                f"<td class='r'>{ciclos}</td><td>{sem}</td></tr>")
    tab = (lin("e1", "E1 · cupom × desafio", "mensal acima de t*")
           + lin("e2", "E2 · WhatsApp", f"{RN('threshold.canais.whatsapp.n')} seguintes ao topo")
           + lin("e3", "E3 · ligação do CS", f"topo {RN('threshold.canais.cs.n')}") + lin("e4", "E4 · e-mail de religamento", "R ativo")
           + lin("e5", "E5 · conteúdo por segmento", "texto da IA com gancho × template")
           + lin("holdout", "Holdout 10%", "política inteira × nada"))
    corpo = f"""
<table class="t"><thead><tr><th>Teste</th><th class='r'>n por ciclo<br>(T × C)</th><th class='r'>Efeito<br>esperado</th><th class='r'>Break-<br>even</th><th class='r'>MDE<br>1 ciclo</th><th class='r'>Ciclos</th><th>Decide na<br>semana</th></tr></thead><tbody>{tab}</tbody></table>
<p class="note">* O break-even do E5 é praticamente zero porque trocar o template pelo texto da IA custa centavos por mensagem; o teste decide pela adesão. Pré-registro: α = {RD(e + ".convencoes.alfa")}, poder {RP(e + ".convencoes.poder", 0)}; gates por teste no Excel (aba KPIs e gates). <b>IC80% nos testes, IC95% no holdout:</b> o IC80% unilateral aceita até {RP(e + ".e5.p_falsa_adocao_max", 0)} de adoção por engano quando o efeito é nulo, um risco barato de corrigir num canal; o holdout decide escalar a política inteira e por isso exige IC95% bilateral. O <b>E3</b> conclui com {RP(e + ".e3.p_adotar_na_conclusao", 0)} de chance no efeito de interesse, mas só {RP(e + ".e3.p_adotar_se_esperado_na_conclusao", 0)} no efeito esperado (abaixo do break-even): o mais provável é o CS sair em um ciclo. O E4 mede a fadiga {H(True)}; o <b>E5</b> decide pela adesão, com a saída como guarda.</p>
{fig_poder()}
<p class="note"><b>Regras do desenho:</b> sorteio por hash do ID com sal por teste (reprodutível); E1 balanceado dentro das células E2/E3 ({RN(e + ".e1.estratificacao.n_no_E3")} dos {RN(e + ".e1.estratificacao.n_total")} também estão no E3); reentrada: {RT(e + ".e1.reentrada")}; SRM conferido no dia do envio; futilidade: para se o limite superior do IC80% ficar abaixo do break-even.</p>"""
    secao("s6", "6", "Experimentos", "EXPERIMENTOS E APRENDIZADO",
          f"Testes com poder declarado: holdout, CS (E3) e conteúdo (E5) decidem na semana {RW('experimentos_v2.e3.semana_conclusao')}, o WhatsApp na {RW('experimentos_v2.e2.semana_conclusao')} e o cupom na {RW('experimentos_v2.e1.semana_conclusao')}",
          "Em 10 semanas nenhum teste decide valor, e o plano diz isso antes: a semana 10 só pode parar a operação (descadastro, reclamação, resgate do cupom). Escalar só vem com o holdout, e o cupom é o último a ter resposta.",
          corpo, 6, fonte("results.json → experimentos_v2 (convencoes, e1–e4, holdout, gates, cronograma)", "notebook 17_politica_v2", "Excel: aba KPIs e gates"))


def pb_proj(cen):
    k = f"roi_v2.payback_projeto.{cen}.payback_meses"
    v = OPT(k)
    if v is None:
        return f"não se paga<br><small>em 12 meses ({RB(f'roi_v2.payback_projeto.{cen}.acumulado_12m_brl', True)}) nem em 36</small>"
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
                return _span(brl_txt(v, False, 0), b + "." + campo)
            if un == "meses":
                return _span(f"mês {fnum(v)}", b + "." + campo)
            return _span(fnum(v, 2), b + "." + campo)
        esp = fm('valor_esperado') if OPT(b + '.valor_esperado') is not None else "—"
        nome_k = str(V(b + ".kpi") or "")
        fam = ("var(--vital)" if nome_k.startswith(("Uplift", "Retenção")) else
               "var(--pulso)" if nome_k.startswith(("Descadastro", "Mensagens")) else "var(--sol)")
        kp.append(f"<tr style='--kc:{fam}'><td><b>{RT(b + '.kpi')}</b></td><td class='r'>{esp}</td><td class='r'><b>{fm('meta')}</b></td><td class='r'>{fm('gatilho')}</td><td>{RT(b + '.gatilho_regra')}</td></tr>")
    corpo = f"""
{fig_cascata()}
<table class="t"><thead><tr><th>Um ciclo de 60 dias (o mês em regime é a metade)</th><th class='r'>Pessimista</th><th class='r'>Base</th><th class='r'>Otimista</th></tr></thead><tbody>
 <tr><td>Efeito do desafio no mensal (só a reversão muda)</td>{cl("uplifts.uplift_mensal_desafio", lambda k: RPP(k, 1, True))}</tr>
 <tr><td>Lucro por mês em regime, antes da equipe</td>{cl("lucro_mes_regime_brl", lambda k: RB(k, True))}</tr>
 <tr class="hl"><td><b>Lucro por mês depois da equipe</b> <small>(− {der(lambda a, b: a + b, ["roi_v2.payback_projeto.premissas.revisao_humana_mes_brl", "roi_v2.payback_projeto.premissas.mlops_mes_brl"], lambda v: brl_txt(v, True))}/mês de revisão humana e MLOps {H(True)})</small></td>{cl("lucro_mes_regime_brl", lambda k: der(lambda a, b, c: a - b - c, [k, "roi_v2.payback_projeto.premissas.revisao_humana_mes_brl", "roi_v2.payback_projeto.premissas.mlops_mes_brl"], lambda v: brl_txt(v, True)))}</tr>
 <tr><td>ROI do ciclo (lucro ÷ custo total, com IA e fadiga)</td>{cl("roi_lucro_sobre_custo_total", lambda k: RX(k, 1))}</tr>
 <tr><td>Custo de caixa por retido (CAC {RB("roi_v2.sensibilidade_v2.kpi_cac_base")})</td>{cl("custo_por_retido_caixa_brl", lambda k: RB(k, False, 0))}</tr>
 <tr><td>Payback do ciclo (sem implantação)</td>{cl("payback_ciclo_meses", lambda k: _fmt(k, lambda v: f"mês {fnum(v)}"))}</tr>
 <tr><td>Payback do projeto (implantação + revisão humana + MLOps {H(True)})</td><td class='r'>{pb_proj("pessimista_com_custos")}</td><td class='r'>{pb_proj("com_implantacao_revisao_mlops")}</td><td class='r'>—</td></tr>
</tbody></table>
<p class="note">Só entra receita incremental, líquida de taxa e custo de servir; conversão nunca é 100% (resgate do cupom de {RP("threshold.cupom.resgate_r")}). Custo por retido: {RB("roi_v2.ciclo.custo_por_retido_caixa_brl", False, 0)} só de caixa, {RB("roi_v2.ciclo.custo_por_retido_total_brl", False, 0)} com a fadiga {H(True)}; ambos abaixo do CAC. Sem implantação o projeto se paga no mês {RN("roi_v2.payback_projeto.sem_custos_extras.payback_meses")}; com implantação ({RB("roi_v2.payback_projeto.premissas.implantacao_brl", True)}), revisão humana e MLOps, no mês {RN("roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses")}. Com a incerteza das premissas {H(True)}, o lucro é positivo em {RP("roi_v2.bootstrap.integrado.p_lucro_positivo", 0)} das simulações. Devolve {RP("roi_v2.dimensionamento.pct_churn_devolvido_60d")} do churn da janela; repor quem sai custa {RB("canonicos.custo_reposicao.manchete_brl_mes")} por mês em CAC.</p>
<h3 class="sub">KPIs com meta e gatilho</h3>
<p class="note"><span class="kfam" style="--kc:var(--vital)">retenção</span> <span class="kfam" style="--kc:var(--sol)">dinheiro e cupom</span> <span class="kfam" style="--kc:var(--pulso)">fadiga e qualidade da mensagem</span></p>
<table class="t sm kpi"><thead><tr><th>KPI</th><th class='r'>Esperado<br>(base)</th><th class='r'>Meta<br>(escalar)</th><th class='r'>Gatilho</th><th>Se disparar</th></tr></thead><tbody>{"".join(kp)}</tbody></table>
<p class="note"><b>Como ler:</b> esperado = {RT("roi_v2.kpis_regra.esperado")}; meta = {RT("roi_v2.kpis_regra.meta")} (o uplift pode cair a {RP("roi_v2.kpis_regra.fracao_do_uplift_na_meta", 0)} do esperado e o ciclo ainda rende {RX("roi_v2.kpis_regra.roi_escala", 0)}; zera o lucro a {RP("roi_v2.kpis_regra.fracao_do_uplift_que_zera_o_lucro", 0)}); gatilho = {_fmt("roi_v2.kpis_regra.gatilho", lambda v: esc(str(v).replace("em gatilho_regra", "na coluna “Se disparar”"))).replace('class="k"', 'class="k tx"', 1)}. Na precisão e no resgate do cupom, a meta é uma folga de 50% sobre o break-even, com o critério escrito no {LK("excel", "Excel")} (aba KPIs e gates).</p>
<p class="note warn"><b>O cupom já nasce fora da meta de escala no cenário base:</b> precisão esperada {_fmt(kpi_key("Precisão") + ".valor_esperado", lambda v: fnum(v * 100, 1) + "%")} contra meta de {_fmt(kpi_key("Precisão") + ".meta", lambda v: fnum(v * 100, 1) + "%")}, resgate esperado {_fmt(kpi_key("Resgate") + ".valor_esperado", lambda v: fnum(v * 100, 1) + "%")} contra meta de {_fmt(kpi_key("Resgate") + ".meta", lambda v: fnum(v * 100, 1) + "%")}. Por isso o cupom <b>não escala sem prova</b>: segue em teste acima de t* (paga o resgate acima do break-even de {RP("validacao.precisao_cupom.break_even")}) e o E1 decide na semana {RW("experimentos_v2.e1.semana_conclusao")}.</p>
<div class="box ptr"><b>A conta inteira está no {LK("excel")}</b>: Capa (conta de 5 linhas), Premissas, Cortes, P&amp;L, Cenários, Payoff, KPIs e gates, Fluxo de caixa, Checks.</div>"""
    secao("s7", "7", "ROI resumido", "ROI RESUMIDO",
          f"Em regime, o plano rende {RB('roi_v2.lucro_mes_liquido_revisao_mlops_brl', True)} por mês depois da equipe, gastando {RB('roi_v2.regime.custo_caixa_mes_brl', True)} de caixa; o retido custa um quinto do CAC e a IA cabe na linha de {RB('roi_v2.regime.custos_caixa_mes_brl.ia')}",
          f"{RB('roi_v2.regime.lucro_mes_brl', True)} antes da equipe − {EQUIPE()} de equipe = {RB('roi_v2.lucro_mes_liquido_revisao_mlops_brl', True)} por mês; com a implantação ({RB('roi_v2.payback_projeto.premissas.implantacao_brl', True)}), o projeto se paga no mês {RN('roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses')}. O ciclo fecha até no pessimista ({RB('roi_v2.cenarios.pessimista.lucro_mes_regime_brl', True)} por mês antes da equipe, payback no mês {RN('roi_v2.cenarios.pessimista.payback_ciclo_meses')}); o projeto, não: no pessimista não se paga em 12 meses ({RB('roi_v2.payback_projeto.pessimista_com_custos.acumulado_12m_brl', True)}) nem em 36, e por isso há gates nas semanas {RW('experimentos_v2.cronograma[4].semana')} e {RW('experimentos_v2.holdout.semana_conclusao')}. A maior incerteza é quanto do efeito persiste, e é isso que o holdout mede.",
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
 <p>AUC agregado de {RD("validacao.agregado.lgbm.auc", 3)} {RIC("validacao.agregado.lgbm.auc_ic", "num", 3)} em três dobras fora do tempo: ordena bem e erra o nível quando a estação muda (viés de até {_fmt("canonicos.vies_calibracao.manchete_pp", lambda v: "+" + fnum(v, 1) + " p.p.")} na troca de dobra). Por isso:</p>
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
<p class="note">Riscos de negócio e plano B: {LK("board", "Board Deck, slide 6")}. Limitações técnicas: {LK("card")} e {LK("tec")}. Responsáveis: <a class="lk" href="#s9">seção 9</a>.</p></div>"""
    secao("s8", "8", "Governança e limites", "GOVERNANÇA, RISCOS E LIMITES",
          "Saúde fica fora do score e do texto; toda decisão tem dono, registro e um gatilho para quando o modelo envelhecer",
          "Os controles que importam são três: o que o prompt pode ver, quem confere o que a IA escreveu e quando recalibrar. Estão em código, em trava ou em gatilho com número, não em boa vontade.",
          corpo, 8, fonte("results.json → validacao.custo_lgpd_sem_lesao, genai_v2.guardrails_final, validacao.agregado, validacao.calibracao.gatilho, validacao.precisao_cupom, threshold.valor_reter.phi",
                          "notebook 18_validacao_v2; src/vitaliza/mensagens.py", LK("card")))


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
<p class="note">Jurídico/DPO acompanha todas as etapas (LGPD e consentimento).</p>"""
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
          ("[H]", "hipótese ou premissa do grupo, ainda não medida.")]
    g = "".join(f"<dt>{esc(a)}</dt><dd>{esc(b)}</dd>" for a, b in gl)
    falt = ("" if not FALTANTES else
            "<h3>Chaves faltantes</h3><ul>" + "".join(f"<li><code>{esc(k)}</code></li>" for k in FALTANTES) + "</ul>")
    return f"""
<section class="sec" id="anexo"><div class="abre"><div class="num">A<small>Anexo</small></div><div><div class="olho"><i></i>Glossário e rastreabilidade</div><h2>Os termos do plano e de onde vem cada número</h2></div></div>
<dl class="gloss g2">{g}</dl>
<div class="grid2"><div><p>Nenhum número foi digitado à mão: cada um vem de uma chave do <code>outputs/results.json</code> (código no repositório; decisões em <code>decisoes.md</code>). Passe o mouse sobre um número para ver a chave.</p>
</div><div>{falt}
<p>Demais entregáveis: {LK("board")}, {LK("excel")}, {LK("card")} e {LK("tec")}.</p>
</div></div>
</section>"""


# ----------------------------------------------------------------------------------------------------------------
# 4. Estilo e comportamento
# ----------------------------------------------------------------------------------------------------------------
CSS = r"""
/* Direção A · Papel e Rota (palco/estilo/LEIA-ME.md): papel Névoa, tinta Asfalto, fios, sem caixas */
:root{--bg:#F5F8F6;--raised:#FFFFFF;--ink:#0D1B2A;--muted:#4A5A68;--line:#DCE3DF;--line2:#C5CEC9;--regra:#0D1B2A;
--vital:#00C389;--vt:#007653;--vsoft:#D6F6E9;--pulso:#FF5A47;--pt:#C43B15;--psoft:#FFE3DE;--sol:#FFC83D;--solsoft:#FFF1C9;--neutro:#8A939C;
--valor:#3A5BD9;--f:"Archivo","Helvetica Neue",Arial,sans-serif;--fc:"Archivo Cond","Archivo",sans-serif;--fm:"JetBrains Mono",ui-monospace,Consolas,monospace;
--gut:clamp(16px,5.2vw,96px);color-scheme:light}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;background:var(--bg);color:var(--ink);font:400 17px/1.52 var(--f);-webkit-font-smoothing:antialiased;font-feature-settings:"kern","liga","lnum"}
a{color:inherit}
code{font:400 .9em var(--fm);background:none;padding:0;color:var(--ink);overflow-wrap:anywhere}
a.lk{color:var(--vt);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px}a.lk:hover{color:var(--ink)}
small{font-size:14px;color:var(--muted)}
.pagina{max-width:1600px;margin:0 auto;padding:0 var(--gut) 72px}
/* cabeçalho-fólio fixo: é o sumário clicável */
.topo{position:sticky;top:0;z-index:10;background:rgba(245,248,246,.94);backdrop-filter:blur(6px);border-bottom:1px solid var(--regra)}
.topo .in{max-width:1600px;margin:0 auto;padding:0 var(--gut);height:64px;display:flex;align-items:center;gap:28px;font:400 13px/1 var(--fm);letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
.topo .lock{display:flex;align-items:center;gap:12px;color:var(--ink);white-space:nowrap}.topo .lock svg{height:22px;width:auto;display:block}
.topo nav{display:flex;gap:18px;margin:0 auto;overflow:hidden;min-width:0;flex:0 1 auto}
.topo nav a{text-decoration:none;white-space:nowrap;padding:6px 0;border-bottom:2px solid transparent;letter-spacing:.08em}.topo nav a:hover{color:var(--ink)}
.topo nav a b{font-weight:400;color:var(--ink)}
.topo nav.compacta{gap:14px}.topo nav.compacta a span{display:none}.topo nav.compacta a{min-width:14px;text-align:center}
.topo nav a.on{color:var(--ink);border-bottom-color:var(--vital)}
.topo .ctx{white-space:nowrap}
/* capa */
.capa{padding:40px 0 28px;border-bottom:2px solid var(--regra)}
.capa .olho{margin-bottom:26px}
.capa h1{margin:0;font:italic 800 clamp(44px,6.2vw,96px)/.92 var(--f);letter-spacing:-.045em;max-width:1240px}
.capa .sub{margin:16px 0 0;font:400 clamp(18px,1.7vw,24px)/1.45 var(--f);color:var(--muted);max-width:1020px}
.capa .sub b{color:var(--ink);font-weight:600}
.cv-rota{display:block;width:100%;height:auto;max-width:1180px;margin:22px 0 4px;overflow:visible}
.cvt{font:400 15px var(--fm);letter-spacing:.06em;fill:var(--ink)}.cvs{font:400 14px var(--fm);fill:var(--muted)}
.cvm{opacity:0;transition:opacity .5s ease}.cvm.on{opacity:1}
.cv-map{display:grid;grid-template-columns:repeat(3,1fr);column-gap:40px;margin-top:26px}
.cv-map div{border-top:1px solid var(--line2);padding-top:12px;font-size:16px;color:var(--muted)}
.cv-map b{display:block;color:var(--ink);font-weight:700;font-size:18px}.cv-map .on{border-top:3px solid var(--vital)}
.cv-map code{font-size:13.5px;color:var(--muted)}
.cv-meta{margin-top:22px;font:400 13px/1.7 var(--fm);letter-spacing:.06em;color:var(--muted)}.cv-meta b{color:var(--ink);font-weight:400}
.cv-ver{margin:14px 0 0;font-size:15px;color:var(--muted);max-width:1100px}
/* abertura de seção */
.sec{padding-top:8px}
.abre{display:grid;grid-template-columns:150px 1fr;column-gap:36px;padding:34px 0 14px;align-items:start}
.abre .num{font:800 128px/.78 var(--fc);letter-spacing:-.02em;color:var(--ink)}
.abre .num small{display:block;font:400 13px/1.5 var(--fm);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin-top:22px}
.olho{font:400 14px/1.2 var(--fm);letter-spacing:.16em;text-transform:uppercase;color:var(--vt);display:flex;align-items:center;gap:14px;margin-bottom:16px}
.olho i{width:44px;height:2px;background:var(--vt);flex:none}
h2{margin:0;font:800 clamp(28px,2.8vw,42px)/1.07 var(--f);letter-spacing:-.028em;max-width:1200px;text-wrap:balance}
h2 mark,.edai mark{background:var(--sol);color:var(--ink);padding:0 .12em;border-radius:6px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.edai{margin:12px 0 0;font:400 clamp(17px,1.3vw,19px)/1.45 var(--f);color:var(--muted);max-width:1120px}
.edai b{color:var(--ink);font-weight:600}
h3{margin:0 0 10px;font:700 22px/1.2 var(--f);letter-spacing:-.01em}
h3.sub{font:800 26px/1.1 var(--f);letter-spacing:-.02em;margin:30px 0 10px;padding-top:18px;border-top:2px solid var(--regra)}
h4{margin:0 0 10px;font:400 13px/1.4 var(--fm);letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
p{margin:0 0 14px}.prose{max-width:960px}
.note{font-size:16px;line-height:1.55;color:var(--muted);max-width:1180px}.note b{color:var(--ink);font-weight:600}
.k{border-bottom:1px dotted #A8BDB4;cursor:help;font-variant-numeric:tabular-nums;white-space:nowrap}
.k.d{border-bottom-style:dashed}.k.tx{border-bottom:none;cursor:auto;white-space:normal}
.miss{background:var(--psoft);color:var(--pt);font:400 14px var(--fm);padding:1px 6px;border-radius:4px}
.h{display:inline-block;font:400 12.5px/1 var(--fm);border:1px solid var(--line2);color:var(--muted);border-radius:4px;padding:3px 5px;margin-right:6px;vertical-align:1px;background:var(--raised)}
.rhat{position:relative;display:inline-block}.rhat::after{content:"^";position:absolute;left:.04em;top:-.42em;font-size:.78em;line-height:1}
/* números anotados (sem caixas) */
.tiles{display:grid;grid-template-columns:repeat(5,1fr);column-gap:32px;border-top:2px solid var(--regra);margin:0 0 4px}
.tile{padding:12px 0 4px;border-bottom:1px solid var(--line)}
.tile .te{font:400 12.5px/1.4 var(--fm);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);min-height:36px}
.tn{font:800 clamp(38px,3.6vw,56px)/.95 var(--fc);letter-spacing:-.005em;margin-top:10px;font-feature-settings:"tnum"}
.tn .k{border-bottom:none}
.tile.v .tn{color:var(--vt)}.tile.s .tn mark{background:var(--sol);padding:0 .1em;border-radius:6px}.tile.c .tn{color:var(--pt)}
.tl{font:600 16px/1.35 var(--f);margin-top:10px}.ts{font-size:15px;line-height:1.4;color:var(--muted);margin-top:4px}
/* blocos com fio (sem caixas) */
.grid2{display:grid;grid-template-columns:1fr 1fr;column-gap:56px;align-items:start}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);column-gap:40px}
.grid2>*,.grid3>*,.cards>*,.waffle-wrap>*,.cm>*{min-width:0}
.box{border-top:2px solid var(--regra);padding:14px 0 2px;margin:20px 0 8px}
.box h3{display:block}
.box h3::before{content:"";display:inline-block;width:12px;height:12px;border-radius:50%;background:var(--vital);margin-right:10px;vertical-align:1px;box-sizing:border-box}
.box.honest h3::before{background:none;border:3px solid var(--sol)}
.box.crit h3::before{background:var(--ink)}.box.limits h3::before{background:none;border:3px solid var(--pulso)}
.box.loop h3::before{background:var(--valor)}
.box p,.box li{color:var(--muted)}.box p b,.box li b{color:var(--ink);font-weight:600}
.box ul{margin:0;padding-left:20px}.box li{margin:6px 0}
.box.ptr{border-top:1px solid var(--line2);font-size:16px}.box.ptr::before{display:none}
ul.cols2{columns:2;column-gap:40px}ul.cols2 li{break-inside:avoid}ul.tight li{margin:5px 0}
/* tabelas */
table.t{width:100%;border-collapse:collapse;margin:8px 0 10px;font-size:15.5px;line-height:1.38}
.t th{white-space:nowrap;font:400 12.5px/1.3 var(--fm);letter-spacing:.12em;text-transform:uppercase;color:var(--muted);text-align:left;padding:12px 14px 10px 0;border-bottom:1px solid var(--regra);vertical-align:bottom}
.t td{padding:8px 14px 8px 0;border-bottom:1px solid var(--line);vertical-align:top}
.t .r{text-align:right;font-feature-settings:"tnum"}
.t td.r{font:800 20px/1.15 var(--fc);letter-spacing:.01em;white-space:nowrap}.t td.r small{display:block;font:400 13px/1.3 var(--fm);letter-spacing:.04em;margin-top:3px;white-space:normal}
.tw{overflow-x:auto}
.t td.r i{font:400 15px/1.3 var(--f)}
.t tr.hl td{background:var(--solsoft)}.t.sm{font-size:15px}.t.sm td.r{font-size:18px}
.t.kpi td:first-child{border-left:4px solid var(--kc,var(--line2));padding-left:12px}
.kfam{display:inline-flex;align-items:center;gap:8px;margin-right:18px;font:400 13px var(--fm);letter-spacing:.1em;text-transform:uppercase}.kfam::before{content:"";width:4px;height:16px;background:var(--kc)}
.t tr.res td{border-top:2px solid var(--regra);border-bottom:2px solid var(--regra)}
/* selos de decisão */
.q{display:inline-block;font:400 12.5px/1 var(--fm);letter-spacing:.12em;text-transform:uppercase;padding:6px 10px;border-radius:999px;border:1.5px solid var(--vt);color:var(--vt);white-space:nowrap;background:transparent}
.q-priorizar{border-color:var(--vt);color:var(--vt)}.q-manter{border-color:var(--neutro);color:var(--muted)}
.q-proteger{border-color:var(--ink);color:var(--ink)}.q-monitorar{border-color:#B98A00;color:#7A5A00}
.q-naoacordar{border-color:var(--pulso);color:var(--pt)}.q-validar{border-style:dashed;border-color:var(--line2);color:var(--muted)}
/* cartões de segmento */
.cards{display:grid;grid-template-columns:1fr 1fr;column-gap:48px;row-gap:12px;margin-top:20px}
@media (min-width:1300px){.cards{grid-template-columns:repeat(3,1fr);column-gap:36px}.card dl{grid-template-columns:1fr}.card dt{padding:6px 0 0;border-bottom:none}.card dd{padding:0 0 6px}
.card .nums b{font-size:23px}.card .nums{font-size:11.5px;letter-spacing:.06em}}
.card{border-top:2px solid var(--regra);padding:14px 0 8px}
.card header{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}
.card h3{margin:0;font:800 24px/1.05 var(--f);letter-spacing:-.022em}
.card .nums{display:grid;grid-template-columns:repeat(4,auto);justify-content:space-between;column-gap:14px;margin:10px 0 2px;padding:8px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font:400 12.5px/1.3 var(--fm);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.card .nums b{display:block;font:800 26px/.95 var(--fc);letter-spacing:0;text-transform:none;color:var(--ink);margin-bottom:6px;font-feature-settings:"tnum"}
.card .nums b .k{border-bottom:none}.card .nums .dest b{color:var(--vt)}
.card dl{margin:0;display:grid;grid-template-columns:118px 1fr}
.card dt{font:400 12.5px/1.5 var(--fm);letter-spacing:.12em;text-transform:uppercase;color:var(--muted);padding:8px 8px 8px 0;border-bottom:1px solid var(--line);white-space:nowrap}
.card dd{margin:0;padding:6px 0;border-bottom:1px solid var(--line);font-size:15.5px;line-height:1.42}
.card dd i{font-style:italic;color:var(--ink)}
.res-ref,.res-inc{display:inline-block;font:400 13.5px/1.4 var(--fm);padding:3px 8px;border-radius:5px}
.res-ref{color:#A3290C;background:var(--psoft)}.res-inc{color:#7A5A00;background:var(--solsoft)}
.opt{margin-top:10px;font-size:15px;line-height:1.45;border-left:4px solid var(--sol);padding:6px 12px;color:var(--muted)}
/* figuras */
.fig{margin:24px 0 14px;padding:0;border-top:2px solid var(--regra)}
.fig figcaption{font:700 21px/1.25 var(--f);letter-spacing:-.01em;padding-top:16px;margin-bottom:12px;max-width:1180px}
.fig .fn{display:block;font:400 13px/1.3 var(--fm);letter-spacing:.16em;text-transform:uppercase;color:var(--vt);margin-bottom:8px}
.fig .why{display:block;font:400 16px/1.45 var(--f);color:var(--muted);margin-top:6px}
.fig .sv,.capa .sv{overflow-x:auto}.fig .sv svg{max-width:980px}
.fig svg{width:100%;height:auto;display:block;overflow:visible}
.fig .k{border-bottom:none}
svg text{font-family:var(--f)}
.ax{font:400 14.5px var(--fm);fill:#4A5A68}.axt{font:400 14px var(--fm);letter-spacing:.12em;fill:#4A5A68;text-transform:uppercase}.axs{font:400 14.5px var(--fm);fill:#4A5A68}
.ql{font:800 29px var(--f);letter-spacing:-.02em;fill:#0D1B2A;opacity:.13}
.bl{font-size:17px;font-weight:600;fill:#0D1B2A}.bs{font:400 14px var(--fm);fill:#4A5A68}
.zl{font-size:16px;font-weight:700;fill:#0D1B2A}.zs{font:400 14px var(--fm);fill:#4A5A68}
.pl{font-size:16px;font-weight:700;fill:#0D1B2A}.bv{font:800 19px var(--fc);fill:#0D1B2A}.bvs{font:400 13.5px var(--fm);fill:#4A5A68}
.gl{font-size:15px;fill:#0D1B2A}.axb{font-weight:700;fill:#0D1B2A}
/* waffle */
.waffle-wrap{display:grid;grid-template-columns:1.15fr 1fr;column-gap:48px;align-items:center}
.legend{list-style:none;margin:0;padding:0;font-size:16px}
.legend li{display:grid;grid-template-columns:22px 1fr auto;gap:12px;align-items:center;padding:4px 0;border-bottom:1px solid var(--line)}
.legend b{font:800 20px var(--fc);font-feature-settings:"tnum"}
.sw{width:16px;height:16px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;color:#fff;font:700 14px/1 var(--f);font-style:normal}
.sw.ring{background:transparent;border:3.5px solid}.sw.hold{box-shadow:0 0 0 2px var(--ink) inset}
/* prompt e mensagem */
.prompt{margin-top:10px}
pre.mono{font:400 14.5px/1.6 var(--fm);background:var(--ink);color:#DCE6EC;border-radius:10px;padding:18px 20px;white-space:pre;overflow-x:auto;margin:0 0 10px}
pre.mono .b1{color:#FFC83D}pre.mono .b2{color:#7FE8C4}pre.mono .b3{color:#9DB2FF}pre.mono .b4{color:#FF9B8E}
.mail{border-radius:10px;overflow:hidden;background:var(--raised);box-shadow:0 1px 2px #0D1B2A14,0 4px 12px #0D1B2A0F}
.mail-h{padding:12px 16px;border-bottom:1px solid var(--line);font-weight:700;font-size:16.5px}.mail-h .lab{font:400 12.5px var(--fm);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin-right:10px}
.mail-b{padding:14px 16px 4px;font-size:16.5px;line-height:1.55}
.mail-cta{margin:6px 16px 16px;display:inline-block;background:var(--vital);color:var(--ink);font-weight:700;border-radius:999px;padding:9px 18px;font-size:16px}
.quote{border-top:2px solid var(--regra);border-bottom:1px solid var(--line);padding:18px 0 18px;margin:26px 0;font:400 clamp(18px,1.5vw,21px)/1.5 var(--f);color:var(--ink);max-width:1240px}
.quote .ql2{display:block;font:400 13px/1 var(--fm);letter-spacing:.16em;text-transform:uppercase;color:var(--vt);margin-bottom:12px}
.leg3{list-style:none;margin:14px 0 0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);column-gap:32px;border-top:1px solid var(--line)}
.leg3 li{display:flex;gap:10px;align-items:flex-start;font-size:15px;line-height:1.35;padding:10px 0;border-bottom:1px solid var(--line)}
.leg3 .nb{flex:0 0 26px;height:26px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font:700 14px/1 var(--f)}
.gloss{display:grid;grid-template-columns:120px 1fr;margin:0;font-size:16px;line-height:1.45}
.gloss.g2{grid-template-columns:120px 1fr 120px 1fr;column-gap:24px}
.gloss dt{font:400 13px/1.5 var(--fm);letter-spacing:.08em;color:var(--ink);padding:10px 0;border-bottom:1px solid var(--line)}
.gloss dd{margin:0;color:var(--muted);padding:9px 0;border-bottom:1px solid var(--line)}
.src{overflow-wrap:anywhere;margin-top:16px;padding-top:10px;border-top:1px solid var(--line2);display:flex;justify-content:space-between;gap:40px;font:400 13px/1.6 var(--fm);color:var(--muted)}
.src b{font-weight:400;color:var(--ink)}.src>span:last-child{white-space:nowrap}
.note.warn{border-left:4px solid var(--sol);padding-left:12px}
.arraste{display:none;font:400 13px/1 var(--fm);letter-spacing:.1em;text-transform:uppercase;color:var(--vt);margin:8px 0 0}
.tem-mais+.arraste{display:block}
.cv-lista{display:none;list-style:none;margin:20px 0 4px;padding:0;border-left:4px solid var(--vital)}
.cv-lista li{padding:6px 0 6px 14px;font:400 14px/1.4 var(--fm);color:var(--muted)}.cv-lista b{color:var(--ink);font-weight:400;margin-right:6px}
/* movimento: só com propósito e sempre função do rolar */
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
.fig.in .draw,.capa .draw{stroke-dashoffset:0}
.bar{opacity:0;transition:opacity .45s ease var(--d)}.bar rect{transform:scaleY(0);transform-box:fill-box;transform-origin:bottom;transition:transform .7s cubic-bezier(.16,1,.3,1) var(--d)}
.fig.in .bar{opacity:1}.fig.in .bar rect{transform:none}
.fade{opacity:0;transition:opacity .8s ease var(--d)}.fig.in .fade{opacity:1}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}.w,.bub,.pin,.bar,.fade,.cvm,.z text,.z line{opacity:1!important;transform:none!important}
.z rect,.bar rect{transform:none!important}.draw{stroke-dashoffset:0!important}}
/* larguras: 1024 e 390 */
@media (max-width:1700px){.topo .ctx{display:none}}
@media (max-width:1500px){.topo .lock span{display:none}}
@media (max-width:1100px){pre.mono{font-size:13px;padding:16px 14px}}
@media (max-width:1280px){.topo .in{gap:16px}.topo nav{gap:11px}.topo nav a{letter-spacing:.02em}.t td,.t th{padding-right:10px}.t td.r{font-size:18px}}
@media (max-width:1180px){.tiles{grid-template-columns:repeat(3,1fr)}.abre{grid-template-columns:150px 1fr}.abre .num{font-size:130px}}
@media (max-width:900px){.grid2,.grid3,.cards,.waffle-wrap,.leg3,.cv-map{grid-template-columns:1fr}.gloss.g2{grid-template-columns:120px 1fr}
.abre{grid-template-columns:1fr;padding:40px 0 24px}.abre .num{font-size:92px;margin-bottom:18px}.abre .num small{display:none}
.tiles{grid-template-columns:1fr 1fr}.fig .sv svg,.capa .sv svg{min-width:900px}.fig .sv svg.waffle{min-width:0}ul.cols2{columns:1}
.tw{overflow-x:auto}.tw table.t{min-width:560px}.card .nums{grid-template-columns:1fr 1fr;row-gap:12px}.topo .lock span{display:none}}
@media (max-width:600px){.cv-lista{display:block}.capa .sv svg{display:none}.topo .in{gap:12px}.topo nav.compacta{gap:9px}.topo .lock svg{height:18px}}
@media (max-width:480px){body{font-size:16.5px}.tiles{grid-template-columns:1fr}.card dl{grid-template-columns:1fr}.card dt{padding-bottom:0;border-bottom:none}
.src{flex-direction:column;gap:6px}}
@media print{.topo{position:static}.w,.bub,.pin,.bar,.fade,.cvm,.z text,.z line{opacity:1!important;transform:none!important}.z rect,.bar rect{transform:none!important}.draw{stroke-dashoffset:0!important}.sec{break-before:page}}
"""

JS = r"""
(function(){
  document.querySelectorAll('path.draw').forEach(function(p){try{var L=Math.ceil(p.getTotalLength());p.style.setProperty('--len',L);p.style.strokeDasharray=L;}catch(e){}});
  document.querySelectorAll('.cvm').forEach(function(m){m.classList.add('on')});
  var figs=document.querySelectorAll('.fig');
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}})},{threshold:0.28});
    figs.forEach(function(f){io.observe(f)});
  } else {figs.forEach(function(f){f.classList.add('in')});}
  var links=[].slice.call(document.querySelectorAll('.topo nav a')), secs=links.map(function(a){return document.querySelector(a.getAttribute('href'))});
  function onScroll(){var y=window.scrollY+120, idx=-1;secs.forEach(function(s,i){if(s&&s.offsetTop<=y)idx=i});
    links.forEach(function(a,i){a.classList.toggle('on',i===idx)});}
  window.addEventListener('scroll',onScroll,{passive:true});onScroll();
  if(location.hash==='#estatico'){figs.forEach(function(f){f.classList.add('in')});}
  // navegação: se os nomes não cabem, fica só o número (o nome vai no title); nada some da barra
  var nav=document.querySelector('.topo nav');
  function ajustaNav(){if(!nav)return;nav.classList.remove('compacta');if(nav.scrollWidth>nav.clientWidth)nav.classList.add('compacta');}
  // figuras e tabelas largas: dica de arrastar e rolagem inicial no ponto que importa (data-foco 0 a 1)
  var rol=[].slice.call(document.querySelectorAll('.fig .sv, .capa .sv, .tw, pre.mono'));
  rol.forEach(function(el){var d=document.createElement('div');d.className='arraste';d.textContent='arraste para o lado →';el.parentNode.insertBefore(d,el.nextSibling);});
  function ajustaRol(){rol.forEach(function(el){var mais=el.scrollWidth>el.clientWidth+2;el.classList.toggle('tem-mais',mais);
    if(mais&&!el.dataset.ok){el.dataset.ok=1;var f=parseFloat(el.getAttribute('data-foco')||'0');el.scrollLeft=(el.scrollWidth-el.clientWidth)*f;}});}
  function ajusta(){ajustaNav();ajustaRol();}
  ajusta();window.addEventListener('resize',ajusta);if(document.fonts&&document.fonts.ready)document.fonts.ready.then(ajusta);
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
    curtos = {"s1": "Resumo", "s2": "Segmentos", "s3": "Playbook", "s4": "Cortes", "s5": "IA", "s6": "Testes", "s7": "ROI", "s8": "Governança", "s9": "Cronograma"}
    links = "".join(f'<a href="#{sid}" title="{esc(lab)}"><b>{i + 1}</b><span> {curtos.get(sid, sid)}</span></a>' for i, (sid, lab, _) in enumerate(SECOES)) + '<a href="#anexo" title="Anexo · Glossário"><b>A</b><span> Anexo</span></a>'
    logo = re.sub(r"<\?xml.*?\?>", "", re.sub(r"<metadata>.*?</metadata>", "", LOGO.read_text(encoding="utf-8"), flags=re.S))
    nav = (f'<header class="topo"><div class="in"><span class="lock">{logo}<span>Plano de Intervenção</span></span>'
           f'<nav aria-label="Sumário">{links}</nav><span class="ctx">Grupo 12 · S10</span></div></header>')
    pagina = (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
              f'<title>Plano de Intervenção · Vitaliza</title><meta name="description" content="Plano de Intervenção de Risco (Churn) da Vitaliza: segmentos, playbook, testes, ROI e governança. Grupo 12, Inteli, S10.">'
              f'<style>/*FONTES*/\n{CSS}</style></head><body>{nav}<main class="pagina">{corpo}</main><script>{JS}</script></body></html>')
    pagina = pagina.replace(" r\u0302", " (r)").replace("r\u0302", "r")
    pagina = re.sub(r"\(decisão (\d+)\)", r"(decisoes.md, nº \1)", pagina)
    pagina = re.sub(r"<table class=(['\"])t", r'<div class="tw"><table class=\1t', pagina).replace("</table>", "</table></div>")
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
