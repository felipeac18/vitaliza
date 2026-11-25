"""Captura dos frames de estilo.
  python src/capturar.py olhar A 3000 8000 ...   -> quadros soltos em _qa/ (T em ms) para revisar
  python src/capturar.py pngs A                  -> A_capa.png, A_s2.png, A_s4.png (estado final de cada slide)
  python src/capturar.py video A                 -> A.mp4 (quadro a quadro, 30 qps, H.264)
  python src/capturar.py frames A                -> A_plano.png, A_app.png, A_excel.png"""
import base64, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

EST = Path(__file__).resolve().parents[1]
ARGS = ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-zero-copy", "--force-color-profile=srgb"]
modo, dr, resto = sys.argv[1], sys.argv[2], sys.argv[3:]
FPS = 30

def abre(p, arq, w=1920, h=1080, dsf=1):
    b = p.chromium.launch(headless=True, args=ARGS)
    pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dsf)
    erros = []
    pg.on("console", lambda m: erros.append(m.text) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.goto(arq.as_uri())
    return b, pg, erros

SEEK = "(T)=>new Promise(r=>{DECK.seek(T); requestAnimationFrame(()=>requestAnimationFrame(r));})"
with sync_playwright() as p:
    if modo in ("olhar", "pngs", "video"):
        b, pg, erros = abre(p, EST / f"direcao_{dr}.html")
        try:
            pg.wait_for_function("document.body.classList.contains('pronto')", timeout=30000)
        except Exception as e:
            print("NAO FICOU PRONTO", erros); raise
        pg.add_style_tag(content=".hud-dica{display:none!important}")
        pg.evaluate("document.fonts.ready")
        info = pg.evaluate("({total:DECK.total, stops:DECK.stops, fins:DECK.slides.map(s=>s.T1), ids:DECK.slides.map(s=>s.id)})")
        if modo == "olhar":
            (EST / "_qa").mkdir(exist_ok=True)
            print(info)
            for T in resto:
                T = float(T); pg.evaluate(SEEK, T); pg.wait_for_timeout(120); pg.evaluate(SEEK, T)
                pg.screenshot(path=str(EST / "_qa" / f"{dr}_{int(T):06d}.png"))
        elif modo == "pngs":
            for sid, T in zip(info["ids"], info["fins"]):
                pg.evaluate(SEEK, T - 1); pg.wait_for_timeout(300); pg.evaluate(SEEK, T - 1)
                pg.screenshot(path=str(EST / f"{dr}_{sid}.png")); print(sid, T)
        else:
            out = EST / f"{dr}.mp4"
            cauda = 1200
            N = int((info["total"] + cauda) / 1000 * FPS)
            # PNG sem perda -> H.264 bt709 faixa de TV (cores da marca iguais em qualquer player)
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                                   "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                                   "-c:v", "libx264", "-crf", "17" if dr == "A" else "20", "-preset", "slow", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
            cdp = pg.context.new_cdp_session(pg); t0 = time.time()
            for f in range(N):
                T = min(info["total"] - 1, f * 1000 / FPS)
                pg.evaluate(SEEK, T)
                img = cdp.send("Page.captureScreenshot", {"format": "png"})
                ff.stdin.write(base64.b64decode(img["data"]))
            ff.stdin.close(); ff.wait()
            print(f"{N} quadros em {time.time() - t0:.0f} s · {out} · {out.stat().st_size / 1e6:.1f} MB")
        if erros: print("CONSOLE:", erros[:8])
        b.close()
    elif modo == "frames":
        for nome, w, h in (("plano", 1600, 1000), ("app", 1600, 1000), ("excel", 1600, 1000)):
            if resto and nome not in resto: continue
            arq = EST / "frames" / f"{dr}_{nome}.html"
            if not arq.exists(): continue
            b, pg, erros = abre(p, arq, w, h, 1.5)
            pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
            pg.screenshot(path=str(EST / f"{dr}_{nome}.png"), full_page=True)
            if erros: print(nome, "CONSOLE:", erros[:5])
            b.close(); print(nome, "ok")
