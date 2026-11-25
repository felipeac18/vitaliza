"""Olhada rápida de desenvolvimento: abre o deck offline e salva o repouso de cada plano (ou de slides escolhidos).
  python qa/olhar.py board [slide ...] [--todos-planos] [--w 1920 --h 1080] [--saida pasta]
Imprime erros de console e requisições externas."""
import sys, argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parents[1]
ARQ = {"board": "Vitaliza_Board_Deck.html", "tec": "Vitaliza_Apresentacao_Tecnologia.html"}
ap = argparse.ArgumentParser(); ap.add_argument("deck"); ap.add_argument("slides", nargs="*")
ap.add_argument("--todos-planos", action="store_true"); ap.add_argument("--w", type=int, default=1920); ap.add_argument("--h", type=int, default=1080)
ap.add_argument("--saida", default=str(AQUI / "qa" / "_olhar")); ap.add_argument("--t", type=float, default=None)
a = ap.parse_args()
out = Path(a.saida); out.mkdir(parents=True, exist_ok=True)
html = AQUI / "saida" / ARQ[a.deck]
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])
    ctx = b.new_context(viewport={"width": a.w, "height": a.h}, offline=True)
    pg = ctx.new_page()
    erros, ext = [], []
    pg.on("console", lambda m: erros.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: erros.append(f"pageerror: {e}"))
    pg.on("request", lambda r: ext.append(r.url) if not r.url.startswith(("file:", "data:", "blob:")) else None)
    pg.goto(html.as_uri()); pg.wait_for_function("document.body.classList.contains('pronto')", timeout=30000)
    pg.evaluate("VTZ.deck.relogioFixo=0; document.body.classList.add('sem-dica')")
    ids = pg.evaluate("VTZ.deck.slides.map(s=>[s.id, s.cena.passos.length])")
    for i, (sid, np) in enumerate(ids):
        if a.slides and sid not in a.slides:
            continue
        planos = range(np) if a.todos_planos else [np - 1]
        for k in planos:
            if a.t is not None:
                pg.evaluate(f"VTZ.deck.T=VTZ.deck.alvo=VTZ.deck.slides[{i}].T0+{a.t}; VTZ.seek(VTZ.deck.T)")
            else:
                pg.evaluate(f"VTZ.deck.irPara({i},{k}); VTZ.seek(VTZ.deck.T)")
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(out / f"{a.deck}_{sid}_{k + 1}_{a.w}.png"))
    print("erros:", erros[:20]); print("externas:", ext[:10])
    b.close()
