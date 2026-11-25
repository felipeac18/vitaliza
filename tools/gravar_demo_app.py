"""Grava a demonstração do app (contingência para quando o Space pedir login).

Uso: com o app no ar (`cd app && marimo run app.py --headless --no-token --port 2721`):
     python tools/gravar_demo_app.py --url http://localhost:2721 --saida <arquivo.mp4> [--trilha <mp3>]
Navega pelas 5 abas como um avaliador, com legendas na tela; não chama a API (mostra a mensagem pré-gerada).
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

LEGENDA_CSS = """
#vz-leg{position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;max-width:1180px;
 background:rgba(13,27,42,.92);color:#fff;font:600 22px/1.35 Archivo,system-ui,sans-serif;padding:14px 26px;
 border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.25);transition:opacity .4s;border-left:6px solid #00C389}
"""


def legenda(pg, texto: str, espera_ms: int) -> None:
    pg.evaluate(
        """([css, t]) => { if (!document.getElementById('vz-leg-css')) { const s = document.createElement('style');
        s.id = 'vz-leg-css'; s.textContent = css; document.head.appendChild(s); }
        let d = document.getElementById('vz-leg'); if (!d) { d = document.createElement('div'); d.id = 'vz-leg';
        document.body.appendChild(d); } d.textContent = t; d.style.opacity = t ? 1 : 0; }""",
        [LEGENDA_CSS, texto],
    )
    pg.wait_for_timeout(espera_ms)


def ler(pg, texto: str, ms: int, px: int = 0) -> None:
    """Mostra a legenda e rola o conteúdo de forma contínua durante `ms` (sem tela parada)."""
    legenda(pg, texto, 0)
    pg.mouse.move(1880, 600)  # cursor fora do canvas 3D; a rolagem é feita no contêiner do marimo
    passos = max(1, ms // 120)
    for _ in range(passos):
        if px:
            pg.evaluate("d => { const e = document.querySelector('.overflow-y-auto') || document.scrollingElement; e.scrollTop += d; }", px / passos)
        pg.wait_for_timeout(120)


def aba(pg, nome: str) -> None:
    pg.get_by_role("tab", name=nome).click()
    pg.wait_for_timeout(1500)
    pg.mouse.move(1880, 600)
    pg.evaluate("() => { const e = document.querySelector('.overflow-y-auto') || document.scrollingElement; e.scrollTop = 0; }")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:2721")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--trilha", default="")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=d3d11", "--ignore-gpu-blocklist"])
        ctx = b.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=tmp,
                            record_video_size={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(a.url)
        pg.wait_for_selector("text=Carteira", timeout=60000)
        pg.wait_for_selector(".vzp, canvas", timeout=60000)
        pg.wait_for_timeout(1500)
        ler(pg, "App Vitaliza: o modelo de churn roda em Python e a GenAI escreve a mensagem. Cinco abas, cinco perguntas.", 4500)
        ler(pg, "1 · Carteira: quem recebe o quê neste ciclo. Um score, três cortes, silêncio e holdout.", 5000)
        ler(pg, "Cada ponto é um assinante. O score ordena; a regra econômica decide a ação de cada um.", 8000, 900)
        aba(pg, "2 · Ficha do cliente")
        pg.locator(".vzl-b").first.wait_for(timeout=30000)
        ler(pg, "2 · Ficha do cliente: o modelo roda ao vivo sobre um cliente real e explica o risco em linguagem simples.", 5500)
        pg.locator(".vzl-b").nth(1).click()
        ler(pg, "Trocar de cliente re-pontua na hora: score, motivos e decisão da regra mudam juntos.", 4500)
        pg.locator(".vzl-b").first.click()
        ler(pg, "O prompt é montado na tela: briefing do segmento + score + variáveis do cliente + oferta + guardrails.", 7000, 900)
        pg.locator(".vz-msgwrap").first.scroll_into_view_if_needed()
        pg.evaluate("() => { const e = document.querySelector('.overflow-y-auto'); const m = document.querySelector('.vz-msgwrap'); "
                    "e.scrollTop += m.getBoundingClientRect().top - 260; }")
        ler(pg, "A mensagem gerada para este cliente passa por checagens automáticas antes de ir ao cliente.", 9000, 350)
        aba(pg, "3 · O corte")
        ler(pg, "3 · O corte: mover o limiar do cupom muda precisão, recall, % de ativos acima do corte e lucro.", 4500)
        sl = pg.locator(".vzc-range").first
        if sl.count():
            caixa = sl.bounding_box()
            if caixa:
                y = caixa["y"] + caixa["height"] / 2
                pg.mouse.move(caixa["x"] + caixa["width"] * 0.30, y)
                pg.mouse.down()
                for f in (0.20, 0.12, 0.25, 0.45, 0.60, 0.35, 0.30):
                    pg.mouse.move(caixa["x"] + caixa["width"] * f, y, steps=25)
                    pg.wait_for_timeout(700)
                pg.mouse.up()
        ler(pg, "Na cobertura (barata) pesa o recall; no cupom (caro) pesa a precisão. O corte sai do preço do erro.", 6500, 900)
        aba(pg, "4 · O modelo")
        ler(pg, "4 · O modelo: validação em dobras fora do tempo, contra baselines, com calibração, SHAP e análise de erros.", 12000, 1800)
        aba(pg, "5 · ROI")
        ler(pg, "5 · ROI: só conta a receita incremental. Custos de oferta, canal, IA e projeto entram na conta.", 7000, 900)
        ler(pg, "KPIs com meta e gatilho; experimentos com holdout decidem antes de escalar.", 8000, 1200)
        legenda(pg, "", 1200)
        video = pg.video.path()
        ctx.close()
        b.close()
        bruto = Path(tmp) / "bruto.webm"
        shutil.copy(video, bruto)
        saida = Path(a.saida)
        if a.trilha:
            dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                 "-of", "csv=p=0", str(bruto)]).decode())
            filtro = f"[1:a]volume=-22dB,afade=t=in:d=2,afade=t=out:st={dur-3:.1f}:d=3[m]"
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(bruto), "-i", a.trilha, "-filter_complex", filtro,
                   "-map", "0:v", "-map", "[m]", "-shortest", "-c:v", "libx264", "-crf", "22", "-preset", "slow",
                   "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(saida)]
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(bruto), "-vf", "fps=30", "-c:v", "libx264", "-crf", "22",
                   "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(saida)]
        subprocess.run(cmd, check=True)
        print(saida, f"{saida.stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    main()
