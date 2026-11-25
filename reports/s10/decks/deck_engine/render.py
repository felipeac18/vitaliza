"""Monta o HTML autocontido (CSS, fontes base64, JS, logos inline) e exporta PDF via Playwright."""
from __future__ import annotations

import base64
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONTS = [  # arquivo, família, peso, estilo
    ("Archivo-Regular.ttf", "Archivo", 400, "normal"),
    ("Archivo-SemiBold.ttf", "Archivo", 600, "normal"),
    ("Archivo-Bold.ttf", "Archivo", 700, "normal"),
    ("Archivo-ExtraBold.ttf", "Archivo", 800, "normal"),
    ("Archivo-ExtraBoldItalic.ttf", "Archivo", 800, "italic"),
    ("Archivo-ExtraBoldCond.ttf", "Archivo Cond", 800, "normal"),
    ("JetBrainsMono-Regular.ttf", "JetBrains Mono", 400, "normal"),
]


def _font_css() -> str:
    out = []
    for f, fam, w, st in FONTS:
        b64 = base64.b64encode((HERE / "fonts" / f).read_bytes()).decode()
        out.append(f'@font-face{{font-family:"{fam}";font-weight:{w};font-style:{st};src:url(data:font/ttf;base64,{b64}) format("truetype");}}')
    # JetBrains Mono também em 600 (usa o mesmo arquivo; sintetiza o peso)
    return "\n".join(out)


def _logo(name: str) -> str:
    s = (HERE / "logos" / name).read_text(encoding="utf-8")
    s = re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.S)
    s = re.sub(r'\sxmlns:c2pa="[^"]*"', "", s)
    return s


def _mark_symbol() -> str:
    s = _logo("vitaliza-mark.svg")
    inner = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", s.strip())
    return f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><symbol id="vz-mark" viewBox="1 0 50 47">{inner}</symbol></svg>'


def page(title: str, slides_html: str, cloud: dict | None = None, lang="pt-BR") -> str:
    css = (HERE / "static" / "deck.css").read_text(encoding="utf-8")
    js = (HERE / "static" / "deck.js").read_text(encoding="utf-8")
    cloud_js = f"window.__CLOUD={json.dumps(cloud)};" if cloud else ""
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>{_font_css()}</style><style>{css}</style></head>
<body>{_mark_symbol()}
<div id="viewport"><div id="stage">{slides_html}</div></div>
<div id="hud"><i></i></div><div id="counter"></div>
<div id="help">← → navegar · N notas · O índice · F tela cheia</div>
<div id="index"><h2>Índice</h2><div class="grid"></div></div>
<div id="presenter"><div class="t pn"></div><div class="clk">00:00</div><div class="t">Notas</div><div class="nt"></div><div class="nx"></div></div>
<script>{cloud_js}</script><script>{js}</script>
</body></html>'''


def lockup_reverse() -> str:
    return _logo("vitaliza-lockup-reverse.svg")


def export_pdf(html_path: Path, pdf_path: Path, n_expected: int | None = None) -> dict:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(html_path.as_uri() + "?print")
        pg.wait_for_selector("body[data-ready='1']", timeout=30000)
        pg.wait_for_timeout(400)
        pg.emulate_media(media="print")
        pg.pdf(path=str(pdf_path), width="1920px", height="1080px", print_background=True, prefer_css_page_size=True,
               margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        b.close()
    try:
        from pypdf import PdfReader
        n = len(PdfReader(str(pdf_path)).pages)
    except Exception:
        txt = pdf_path.read_bytes()
        n = len(re.findall(rb"/Type\s*/Page[^s]", txt))
    return {"pdf": str(pdf_path), "paginas": n, "esperado": n_expected}
