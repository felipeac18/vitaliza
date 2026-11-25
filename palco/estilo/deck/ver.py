"""Capturas de conferência do HUD em 1366: notas (N), origem (?), mapa (M), transições e um meio de passo.
   python estilo/deck/ver.py  ->  deck/_qa/ver.png"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image

A = Path(__file__).resolve().parent
D = A.parents[1] / "saida" / ("Vitaliza_Apresentacao_Tecnologia.html" if "--tec" in sys.argv else "Vitaliza_Board_Deck.html")
(A / "_qa").mkdir(exist_ok=True)
SEEK = "(T)=>new Promise(r=>{DECK.seek(T); requestAnimationFrame(()=>requestAnimationFrame(r));})"
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": 1366, "height": 768})
    pg.goto(D.as_uri())
    pg.wait_for_function("document.body.classList.contains('pronto')")
    S = {s["id"]: s for s in pg.evaluate("DECK.slides.map(s=>({id:s.id,T0:s.T0,T1:s.T1,ini:s.ini}))")}
    sh = []

    def cap(n):
        f = A / "_qa" / f"v_{n}.png"
        pg.screenshot(path=str(f))
        sh.append(f)

    pg.evaluate(SEEK, S["s4"]["T1"] - 1); pg.keyboard.press("n"); pg.wait_for_timeout(100); cap("notas"); pg.keyboard.press("n")
    pg.evaluate(SEEK, S["s5"]["T1"] - 1); pg.keyboard.press("?"); pg.wait_for_timeout(100); cap("origem"); pg.keyboard.press("?")
    pg.keyboard.press("m"); pg.wait_for_timeout(100); cap("mapa"); pg.keyboard.press("Escape")
    pg.evaluate(SEEK, S["s1"]["T0"] + 420); pg.wait_for_timeout(100); cap("trans1")
    pg.evaluate(SEEK, S["s4"]["T0"] + 420); pg.wait_for_timeout(100); cap("trans4")
    pg.evaluate(SEEK, S["s4"]["T0"] + S["s4"]["ini"][2] + 1500); pg.wait_for_timeout(100); cap("s4mid")
    b.close()
F = Image.new("RGB", (1366 * 2, 768 * 3))
for i, f in enumerate(sh):
    F.paste(Image.open(f), ((i % 2) * 1366, (i // 2) * 768))
F.save(A / "_qa" / "ver.png")
print("ok")
