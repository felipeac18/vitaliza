"""Grava a demonstração do app de duas abas (Capa e Cliente), para quando o Space pedir login.

Uso: com o app no ar (`cd app && marimo run app.py --headless --no-token --port 2719`; para a geração ao vivo, o app precisa
     ter OPENROUTER_API_KEY no ambiente, e cada geração custa cerca de US$ 0,001):
     python tools/gravar_demo_app.py [--url http://localhost:2719] [--saida tools/Vitaliza_App_Demonstracao.mp4] [--trilha <mp3>]
Roteiro: capa -> girar a carteira em 3D -> abrir o cliente 1 -> resumo (risco, fatores, decisão) -> canal WhatsApp ->
"Gerar mensagem ao vivo" (uma geração) -> rastro das quatro etapas -> cliente "Fica em silêncio". Legendas na tela; 1080p30.
A cópia entregue fica em `Entregaveis Semana 10/Trilha de Tecnologia/Vitaliza_App_Demonstracao.mp4` (use --copiar-entrega).
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
ENTREGA = REPO.parents[1] / "Entregaveis Semana 10" / "Trilha de Tecnologia" / "Vitaliza_App_Demonstracao.mp4"
ROLA = "(document.querySelector('.overflow-y-auto') || document.scrollingElement)"
LEGENDA_CSS = """
#vz-leg{position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;max-width:1180px;
 background:rgba(13,27,42,.92);color:#fff;font:600 22px/1.35 Archivo,system-ui,sans-serif;padding:14px 26px;
 border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.25);transition:opacity .4s;border-left:6px solid #00C389}
[data-testid=notebook-actions-dropdown],div.fixed.right-8{display:none!important}
"""


def legenda(pg, texto: str, espera_ms: int = 0) -> None:
    pg.evaluate(
        """([css, t]) => { if (!document.getElementById('vz-leg-css')) { const s = document.createElement('style');
        s.id = 'vz-leg-css'; s.textContent = css; document.head.appendChild(s); }
        let d = document.getElementById('vz-leg'); if (!d) { d = document.createElement('div'); d.id = 'vz-leg';
        document.body.appendChild(d); } d.textContent = t; d.style.opacity = t ? 1 : 0; }""",
        [LEGENDA_CSS, texto],
    )
    pg.wait_for_timeout(espera_ms)


def rolar_ate(pg, seletor: str, folga: int = 90, ms: int = 1400, texto: str | None = None) -> None:
    """Rolagem suave até o elemento ficar a `folga` px do alto (o locator enxerga dentro dos painéis anywidget).
    `texto` troca a legenda antes de rolar, para a legenda anterior não ficar sobre a tela seguinte."""
    if texto is not None:
        legenda(pg, texto)
    bx = pg.locator(seletor).first.bounding_box()
    if not bx:
        return
    delta, passos = bx["y"] - folga, max(1, ms // 30)
    for i in range(passos):
        pg.evaluate(f"d => {{ {ROLA}.scrollTop += d; }}", delta / passos)
        pg.wait_for_timeout(30)


def ler(pg, texto: str, ms: int, px: int = 0) -> None:
    """Legenda na tela por `ms`, rolando `px` de forma contínua (sem tela parada)."""
    legenda(pg, texto)
    passos = max(1, ms // 60)
    for _ in range(passos):
        if px:
            pg.evaluate(f"d => {{ {ROLA}.scrollTop += d; }}", px / passos)
        pg.wait_for_timeout(60)


def girar(pg, seletor: str = ".vz3-c") -> None:
    """Arrasta a carteira em 3D devagar, para um lado e para o outro."""
    bx = pg.locator(seletor).first.bounding_box()
    if not bx:
        return
    y = bx["y"] + bx["height"] * 0.55
    x0 = bx["x"] + bx["width"] * 0.40
    pg.mouse.move(x0, y)
    pg.mouse.down()
    pg.mouse.move(x0 + bx["width"] * 0.25, y - 40, steps=90)
    pg.mouse.move(x0 - bx["width"] * 0.10, y + 10, steps=110)
    pg.mouse.up()
    pg.mouse.move(1900, 540)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:2719")
    ap.add_argument("--saida", default=str(REPO / "tools" / "Vitaliza_App_Demonstracao.mp4"))
    ap.add_argument("--trilha", default="")
    ap.add_argument("--copiar-entrega", action="store_true", help="copia o mp4 para a pasta de entrega da S10")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=d3d11", "--ignore-gpu-blocklist"])
        ctx = b.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=tmp,
                            record_video_size={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(a.url)
        pg.wait_for_selector(".vz-capa", timeout=60000)
        pg.wait_for_selector(".vz3-c", timeout=60000)
        pg.mouse.move(1900, 540)
        pg.wait_for_timeout(2500)
        t_ini = pg.evaluate("performance.now()")  # o começo do vídeo (carga da página) é cortado na montagem

        # capa
        ler(pg, "App Vitaliza: o modelo de churn aponta o risco, a regra decide a ação e a IA escreve a mensagem.", 5000)
        ler(pg, "Duas abas. A Capa explica o que o app faz e como usar, em três passos.", 4000)
        rolar_ate(pg, ".vz3", 60, 1600, "")
        ler(pg, "A carteira inteira em 3D: um ponto por assinante; a cor é a decisão da regra, as paredes são os cortes.", 1500)
        girar(pg)
        ler(pg, "Arraste para girar: à direita, mais chance de sair em 60 dias.", 2500)
        ler(pg, "Por trás: dado → modelo → regra → IA → mensagem. A IA não decide nada.", 5500, 900)

        # cliente 1
        rolar_ate(pg, ".vzgo, .vz-capa", 300, 900, "")
        pg.get_by_role("button", name="Abrir a ficha de um cliente").click()
        pg.wait_for_selector(".vzl-f", timeout=30000)
        pg.evaluate(f"() => {{ {ROLA}.scrollTop = 0; }}")
        ler(pg, "Aba Cliente, passo 1: três clientes em destaque, busca, filtros e sorteio entre todos os assinantes.", 5000)
        pg.locator(".vzl-f").first.click()
        pg.wait_for_selector(".vz-pass", timeout=30000)
        rolar_ate(pg, ".vz-pass", 40, 1600, "")
        ler(pg, "Passo 2: o resumo. O cliente 1 treina em companhia e acabou de chegar.", 4500)
        ler(pg, "O farol mostra onde ele está na carteira: de que lado de cada corte ele cai.", 5000, 500)
        rolar_ate(pg, ".vz-tres", 60, 1400, "")
        ler(pg, "O risco (score do LightGBM, rodando aqui), os três fatores que mais pesam e a decisão da regra: cupom.", 7000)

        # canal e geração ao vivo
        rolar_ate(pg, ".vzk", 260, 1400, "")
        ler(pg, "Passo 3: a regra escolheu a oferta. Você escolhe o canal; vamos ver no WhatsApp.", 3500)
        pg.locator(".vzk button", has_text="WhatsApp").first.click()
        pg.wait_for_timeout(1500)
        pg.get_by_role("button", name="Gerar mensagem ao vivo").click()
        legenda(pg, "Gerando agora: a IA escreve dois rascunhos, as regras conferem e outra IA revisa (10 a 20 s).")
        pg.wait_for_function("() => document.querySelector('.vz-rastro') || [...document.querySelectorAll('.vz-aviso')].some(e => /demonstração|Limite|Teto|não respondeu/.test(e.textContent))",
                             timeout=90000)
        legenda(pg, "Pronto: a mensagem saiu agora, escrita para este cliente.", 1500)
        rolar_ate(pg, ".vz-duo", 30, 1600)
        ler(pg, "À esquerda, o que o cliente recebe. À direita, o prompt dinâmico: segmento + score + variáveis + oferta + limites.", 8000)
        ler(pg, "O score orienta o tom e nunca aparece no texto. [NOME CLIENTE] marca o primeiro nome: o data room não traz nomes.", 7000, 700)
        if pg.locator(".vz-rastro").count():
            rolar_ate(pg, ".vz-rastro", 380, 1600, "")
            ler(pg, "O rastro da geração: rascunhos, conferência automática, nota do revisor e a entrega do melhor texto.", 8000)

        # cliente em silêncio
        rolar_ate(pg, ".vzl", 120, 2000, "")
        ler(pg, "E quando calar? O cliente 3 é anual e está parado.", 3000)
        pg.locator(".vzl-f", has_text="Fica em silêncio").first.click()
        pg.wait_for_selector(".vz-silencio", timeout=30000)
        rolar_ate(pg, ".vz-tres", 60, 2000, "")
        ler(pg, "Risco alto, mas em agosto qualquer mensagem aumentou o desligamento desse grupo: a regra decide não contatar.", 7000)
        rolar_ate(pg, ".vz-silencio", 200, 1500, "")
        ler(pg, "Sem prompt e sem IA. Calar também é uma decisão do modelo.", 5000)
        legenda(pg, "", 1200)
        t_fim = pg.evaluate("performance.now()")
        video = pg.video.path()
        ctx.close()
        b.close()
        bruto = Path(tmp) / "bruto.webm"
        shutil.copy(video, bruto)
        dur_total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(bruto)]).decode())
        ini = max(0.0, dur_total - (t_fim - t_ini) / 1000)  # corta a carga inicial da página
        saida = Path(a.saida)
        v = ["-ss", f"{ini:.2f}", "-i", str(bruto)]
        enc = ["-vf", "fps=30", "-c:v", "libx264", "-crf", "21", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        if a.trilha:
            dur = dur_total - ini
            filtro = f"[1:a]volume=-22dB,afade=t=in:d=2,afade=t=out:st={dur - 3:.1f}:d=3[m]"
            cmd = ["ffmpeg", "-y", "-loglevel", "error", *v, "-i", a.trilha, "-filter_complex", filtro, "-map", "0:v", "-map", "[m]",
                   "-shortest", *enc, "-c:a", "aac", "-b:a", "160k", str(saida)]
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", *v, *enc, str(saida)]
        subprocess.run(cmd, check=True)
        print(saida, f"{saida.stat().st_size / 1e6:.1f} MB")
        if a.copiar_entrega and ENTREGA.parent.exists():
            shutil.copy2(saida, ENTREGA)
            print("copiado para", ENTREGA)


if __name__ == "__main__":
    main()
