"""Monta o report (A4) e o mini deck (16:9) da S5 a partir de outputs/results.json e outputs/figures/*.svg.

Todo número dos documentos passa por R("secao.chave") -> nada digitado à mão.
Uso: python reports/s5/build.py [--pdf]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import jinja2

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
from vitaliza import viz  # noqa: E402

RESULTS = json.loads(viz.merge_results().read_text(encoding="utf-8"))
USED: set[str] = set()


def R(path: str):
    """Busca 'secao.chave.sub' em results.json; falha alto se não existir."""
    cur = RESULTS
    for part in path.split("."):
        if isinstance(cur, list):
            cur = cur[int(part)]
        elif part in cur:
            cur = cur[part]
        else:
            raise KeyError(f"results.json sem '{path}' (parou em '{part}')")
    USED.add(path)
    return cur


def _br(s: str) -> str:
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def n(x, d=0):
    return _br(f"{x:,.{d}f}")


def pct(x, d=1):
    return _br(f"{x*100:.{d}f}") + "%"


def pp(x, d=1, sign=True):
    v = x * 100
    s = f"{v:+.{d}f}" if sign else f"{v:.{d}f}"
    return _br(s).replace("-", "−") + " p.p."


def ic(lo, hi, d=1):
    return "[" + _br(f"{lo*100:.{d}f}").replace("-", "−") + "; " + _br(f"{hi*100:.{d}f}").replace("-", "−") + "]"


def brl(x, d=0):
    s = "R$ " + _br(f"{abs(x):,.{d}f}")
    return ("−" + s) if x < 0 else s


def num(x, d=1):
    return _br(f"{x:.{d}f}").replace("-", "−")


def svg(name: str, cls: str = "", alvo: float = 657, piso: float = 12) -> str:
    """SVG inline (usa as fontes da página). Remove width/height fixos para escalar.

    `alvo` = largura exibida em px (coluna do report: 657; coluna do deck: 676). Como o SVG é reduzido para
    caber, todo texto é ampliado até que o tamanho exibido respeite o `piso` (12px em eixo e rótulo).
    """
    s = (viz.FIG / f"{name}.svg").read_text(encoding="utf-8")
    s = re.sub(r"<\?xml[^>]*>", "", s)
    m = re.search(r'<svg[^>]*\swidth="([\d.]+)"[^>]*\sheight="([\d.]+)"', s)
    pad = 0.0
    if m:
        w0 = float(m.group(1))
        escala = min(1.0, alvo / w0)
        if escala < 1:
            # texto ampliado cresce para fora da área original: abre uma margem à esquerda e à direita
            pad = w0 * 0.09
            escala = alvo / (w0 + 2 * pad)
        s = re.sub(r'font-size="([\d.]+)px"',
                   lambda f: f'font-size="{max(float(f.group(1)), piso / escala):.1f}px"', s)
    if m:
        w, h = m.group(1), m.group(2)
        s = re.sub(r'(<svg[^>]*?)\swidth="[\d.]+"', r"\1", s, count=1)
        s = re.sub(r'(<svg[^>]*?)\sheight="[\d.]+"', r"\1", s, count=1)
        if "viewBox" not in s[:400]:
            s = s.replace("<svg", f'<svg viewBox="0 0 {w} {h}"', 1)
        if pad:
            s = re.sub(r'viewBox="0 0 ([\d.]+) ([\d.]+)"',
                       lambda v: f'viewBox="{-pad:.1f} 0 {float(v.group(1)) + 2 * pad:.1f} {v.group(2)}"', s, count=1)
    return f'<figure class="{cls}">{s}</figure>'


def dsvg(name: str, cls: str = "") -> str:
    """SVG do deck (outputs/figures/deck), já no tamanho do slide: mantém largura/altura naturais (sem ampliar
    nem reduzir texto); o CSS só reduz se a coluna for menor que o gráfico."""
    s = (viz.FIG / "deck" / f"{name}.svg").read_text(encoding="utf-8")
    s = re.sub(r"<\?xml[^>]*>", "", s)
    m = re.search(r'<svg[^>]*\swidth="([\d.]+)"[^>]*\sheight="([\d.]+)"', s)
    if m and "viewBox" not in s[:400]:
        s = s.replace("<svg", f'<svg viewBox="0 0 {m.group(1)} {m.group(2)}"', 1)
    return f'<figure class="deckfig {cls}">{s}</figure>'


def logo(name: str) -> str:
    s = (HERE / "vendor" / f"{name}.svg").read_text(encoding="utf-8")
    return re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.S)


env = jinja2.Environment(loader=jinja2.FileSystemLoader(HERE), autoescape=False, undefined=jinja2.StrictUndefined)
env.globals.update(R=R, n=n, pct=pct, pp=pp, ic=ic, brl=brl, num=num, svg=svg, dsvg=dsvg, logo=logo)


def render(tpl: str, out: str) -> Path:
    html = env.get_template(tpl).render()
    p = HERE / out
    p.write_text(html, encoding="utf-8")
    return p


def to_pdf(html: Path, pdf: Path, deck: bool = False) -> dict:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1280, "height": 720} if deck else {"width": 794, "height": 1123})
        url = html.as_uri() + ("?static" if deck else "")
        page.goto(url)
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(1500)
        # QA: elementos que estouram a caixa da página/slide
        overflow = page.evaluate("""() => [...document.querySelectorAll('.page, .slides > section')]
            .map((el, i) => ({i: i + 1, over: el.scrollHeight - el.clientHeight}))
            .filter(o => o.over > 2)
            .concat([...document.querySelectorAll('.title, .page h1')]
            .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => ({title: el.textContent.slice(0, 60)})))
            .concat([...document.querySelectorAll('.page, .slides > section')].map((pg, i) => {
                const f = pg.querySelector('footer, .foot'); if (!f) return null;
                const top = f.getBoundingClientRect().top;
                const els = [...pg.querySelectorAll('.body *, .content *')].filter(e => e.getBoundingClientRect().height > 0 && !e.closest('svg'));
                const low = Math.max(0, ...els.map(e => e.getBoundingClientRect().bottom));
                return low > top - 2 ? {pagina: i + 1, encosta_rodape: Math.round(low - top)} : null;
            }).filter(Boolean))
            .concat([...document.querySelectorAll('.page, .slides > section')].map((pg, i) => {
                const fs = [...pg.querySelectorAll('figure svg')].flatMap(v => {
                    const k = v.getBoundingClientRect().width / v.viewBox.baseVal.width;
                    return [...v.querySelectorAll('text')].map(t => parseFloat(t.getAttribute('font-size')) * k);
                });
                const mn = fs.length ? Math.min(...fs) : 99;
                return mn < 11.9 ? {pagina: i + 1, fonte_min_grafico: Math.round(mn * 10) / 10} : null;
            }).filter(Boolean))""")
        if deck:
            page.pdf(path=str(pdf), width="1280px", height="720px", print_background=True)
        else:
            page.pdf(path=str(pdf), format="A4", print_background=True, prefer_css_page_size=True)
        b.close()
    return {"pdf": str(pdf), "overflow": overflow}


if __name__ == "__main__":
    rep = render("report.html.j2", "report_s5.html")
    deck = render("deck.html.j2", "deck_s5.html")
    rev = render("Revisao_Grupo.md.j2", "Revisao_Grupo.md")
    (HERE / "numeros_usados.json").write_text(json.dumps(sorted(USED), ensure_ascii=False, indent=1), encoding="utf-8")
    print("html ok", rep.name, deck.name, "| números citados:", len(USED))
    if "--pdf" in sys.argv:
        print(to_pdf(rep, HERE / "Vitaliza_S5_Customer_Segmentation_Report.pdf"))
        print(to_pdf(deck, HERE / "Vitaliza_S5_EDA_Mini_Deck.pdf", deck=True))
