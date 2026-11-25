"""Ensaio de captura (§7.6): 10 s da cena `regua`, quadro a quadro, 1920×1080 a 30 qps → MP4 (H.264 CRF 16).
Para cada quadro: VTZ.seek(t) → 2 quadros de espera → Page.captureScreenshot (JPEG 92) → ffmpeg por pipe.
  python qa/captura_ensaio.py [--seg 10] [--headful]"""
import argparse, base64, subprocess, time
from pathlib import Path
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(); ap.add_argument("--seg", type=float, default=10); ap.add_argument("--headful", action="store_true")
ap.add_argument("--slide", default="s4"); ap.add_argument("--deck", default="Board_Deck_Vitaliza.html")
a = ap.parse_args()
out = AQUI / "qa" / f"ensaio_{a.slide}.mp4"
FPS, N = 30, int(a.seg * 30)
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                       "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-preset", "medium", str(out)], stdin=subprocess.PIPE)
with sync_playwright() as p:
    args = ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-zero-copy"]
    b = p.chromium.launch(headless=not a.headful, args=args)
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto((AQUI / "saida" / a.deck).as_uri()); pg.wait_for_function("document.body.classList.contains('pronto')", timeout=30000)
    pg.add_style_tag(content=".hud,#dica{display:none!important}")
    T0 = pg.evaluate(f"(()=>{{const i=VTZ.deck.slides.findIndex(s=>s.id==='{a.slide}'); const s=VTZ.deck.slides[i]; VTZ.deck.alvo=1e9; return s.T0-1600;}})()")
    # congela o laço do HUD: o alvo fica onde a captura manda
    pg.evaluate("VTZ.deck.T=0; window.__cap=true;")
    cdp = pg.context.new_cdp_session(pg)
    t0 = time.time()
    for f in range(N):
        t = T0 + f * 1000 / FPS
        pg.evaluate(f"""new Promise(r=>{{VTZ.deck.relogioFixo={t}; VTZ.deck.T=VTZ.deck.alvo={t}; VTZ.seek({t});
            requestAnimationFrame(()=>requestAnimationFrame(r));}})""")
        img = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 92})
        ff.stdin.write(base64.b64decode(img["data"]))
    dt = time.time() - t0
    b.close()
ff.stdin.close(); ff.wait()
print(f"{N} quadros em {dt:.1f} s = {N / dt:.1f} quadros capturados/s · {out}")
