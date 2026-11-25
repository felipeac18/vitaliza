"""Quadros soltos do deck para revisar.  python olhar.py s4:fim s5:2 capa:3000 [--w 1366] [--semwebgl] [--folha]
   alvo = id:fim | id:N (fim do passo N) | id:ms (tempo no slide)."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
AQUI = Path(__file__).resolve().parent; DECK = AQUI.parents[1] / "saida" / ("Vitaliza_Apresentacao_Tecnologia.html" if "--tec" in sys.argv else "Vitaliza_Board_Deck.html"); OUT = AQUI / "_qa"; OUT.mkdir(exist_ok=True)
arg = [a for a in sys.argv[1:] if not a.startswith("--")]; W = int(sys.argv[sys.argv.index("--w") + 1]) if "--w" in sys.argv else 1920
sem = "--semwebgl" in sys.argv
SEEK = "(T)=>new Promise(r=>{DECK.seek(T); requestAnimationFrame(()=>requestAnimationFrame(r));})"
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--force-color-profile=srgb"])
    pg = b.new_page(viewport={"width": W, "height": round(W * 9 / 16)}); erros = []
    pg.on("console", lambda m: erros.append(m.text) if m.type in ("error", "warning") else None); pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.goto(DECK.as_uri() + ("#semwebgl" if sem else ""))
    try: pg.wait_for_function("document.body.classList.contains('pronto')", timeout=30000)
    except Exception: print("NAO FICOU PRONTO", erros); raise
    info = pg.evaluate("DECK.slides.map(s=>({id:s.id,T0:s.T0,T1:s.T1,ini:s.ini,passos:s.passos}))"); S = {s["id"]: s for s in info}
    nomes = []
    for a in arg:
        sid, q = a.split(":"); s = S[sid]
        T = s["T1"] - 1 if q == "fim" else (s["T0"] + s["ini"][int(q) - 1] + s["passos"][int(q) - 1] - 1 if len(q) < 3 else s["T0"] + float(q))
        pg.evaluate(SEEK, T); pg.wait_for_timeout(150); pg.evaluate(SEEK, T)
        nome = OUT / f"{sid}_{q}{'_sem' if sem else ''}{'_' + str(W) if W != 1920 else ''}.png"; pg.screenshot(path=str(nome)); nomes.append(nome)
    if erros: print("CONSOLE:", erros[:6])
    b.close()
if "--folha" in sys.argv:
    from PIL import Image
    cols = 2 if len(nomes) > 1 else 1; w = 1200; h = 675; rows = -(-len(nomes) // cols); F = Image.new("RGB", (cols * w, rows * h), "#888")
    for i, n in enumerate(nomes): F.paste(Image.open(n).resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
    F.save(OUT / "folha.png"); print("folha:", OUT / "folha.png")
print([n.name for n in nomes])
