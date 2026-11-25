"""Teste do slider do t4 (Tecnologia): arrastar muda a leitura, solta o foco (blur) e as setas voltam a navegar o deck.
   python estilo/deck/foco.py"""
from pathlib import Path
from playwright.sync_api import sync_playwright
D = Path(__file__).resolve().parents[2] / "saida" / "Vitaliza_Apresentacao_Tecnologia.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1366, "height": 768})
    pg.goto(D.as_uri(), timeout=90000); pg.wait_for_function("document.body.classList.contains('pronto')", timeout=60000)
    s = pg.evaluate("DECK.slides.find(x=>x.id==='t4')"); T = s["T0"] + s["ini"][3] + 400
    pg.evaluate("T=>{DECK.capturando=false; DECK.T=T; DECK.alvo=T}", T); pg.wait_for_timeout(500)
    antes = pg.text_content("#l4-luc"); bx = pg.locator("#corte4").bounding_box()
    pg.mouse.move(bx["x"] + bx["width"] * .5, bx["y"] + bx["height"] / 2); pg.mouse.down(); pg.mouse.move(bx["x"] + bx["width"] * .15, bx["y"] + bx["height"] / 2, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    depois = pg.text_content("#l4-luc"); foco = pg.evaluate("document.activeElement && document.activeElement.id"); alvo0 = pg.evaluate("DECK.alvo")
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(200); alvo1 = pg.evaluate("DECK.alvo")
    ok = antes != depois and foco != "corte4" and alvo1 > alvo0
    print({"leitura_antes": antes, "leitura_depois": depois, "foco_apos_soltar": foco, "seta_avanca": alvo1 > alvo0, "ok": ok})
    b.close()
