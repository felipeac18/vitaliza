"""Renderiza SVGs com as fontes da marca para PNG (QA visual). Uso: python tools/snap_svg.py nome1 nome2 ... -> scratch dir"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
REPO = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
css = (REPO / "reports/s5/vitaliza-doc.css").as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 900, "height": 600}, device_scale_factor=1)
    for n in sys.argv[2:]:
        svg = (REPO / "outputs/figures" / f"{n}.svg").read_text(encoding="utf-8")
        html = REPO / "reports/s5/_snap.html"
        html.write_text(f'<html><head><meta charset="utf-8"><link rel="stylesheet" href="{css}"></head><body style="background:#fff;margin:0">{svg}</body></html>', encoding="utf-8")
        pg.goto(html.as_uri()); pg.wait_for_timeout(400)
        pg.locator("svg").first.screenshot(path=str(out / f"{n}.png"))
    b.close()
