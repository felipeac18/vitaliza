"""Grava o vídeo de demo (~3 min) do app: narração TTS local (voz Maria, pt-BR) + navegação automática com Playwright
+ montagem com ffmpeg. Roteiro em docs/roteiro_video.json; números lidos do results.json na hora.
Uso: python tools/gravar_video.py   → outputs/video/Vitaliza_S10_Demo.mp4
O app roda local em modo demo (sem chave no processo): mostra as mensagens pré-geradas, sem custo.
"""
import json
import re
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "outputs" / "video"
OUT.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
PORTA = 2731
TMP = Path(tempfile.mkdtemp())

R = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
ROT = json.loads((REPO / "docs" / "roteiro_video.json").read_text(encoding="utf-8"))
cart = R["politica"]["carteira_30_09"]


def mil_reais(v):
    return f"{round(v / 1000)} mil reais"


VALORES = {
    "onda": mil_reais(cart["lucro_realizado_cenarios_brl"]["base"]),
    "lucro_politica": mil_reais(cart["lucro_politica_cenarios_brl"]["base"]),
    "dano": mil_reais(R["politica"]["dano_evitado"]["dano_evitado_brl"]),
    "p_base": f'{R["roi"]["p_lucro_positivo"]["base"] * 100:.2f}'.replace(".", ",") + " por cento",
    "auc": f'{R["backtest"]["teste"]["lgbm"]["ipw"]["total"]["auc"]:.3f}'.replace(".", ","),
}


def fala(txt):
    for k, v in VALORES.items():
        txt = txt.replace("{{" + k + "}}", v)
    return txt


def tts(txt, destino: Path) -> float:
    ps = (f"Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          f"$s.SelectVoice('Microsoft Maria Desktop'); $s.Rate = 0; $s.SetOutputToWaveFile('{destino}'); "
          f"$s.Speak([IO.File]::ReadAllText('{destino.with_suffix('.txt')}', [Text.Encoding]::UTF8)); $s.Dispose()")
    destino.with_suffix(".txt").write_text(txt, encoding="utf-8")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    with wave.open(str(destino)) as w:
        return w.getnframes() / w.getframerate()


# 1. narração por cena
cenas = []
for c in ROT["cenas"]:
    wav = TMP / f"{c['id']}.wav"
    dur = tts(fala(c["fala"]), wav)
    cenas.append({**c, "wav": wav, "dur": dur + 0.8})
    print(f"{c['id']}: {dur:.1f}s")

# 2. app local
proc = subprocess.Popen(["marimo", "run", str(REPO / "app" / "app.py"), "--host", "127.0.0.1", "--port", str(PORTA),
                         "--headless", "--no-token"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(8)

LEGENDA = """(t) => { let d = document.getElementById('vz-legenda'); if (!d) { d = document.createElement('div'); d.id = 'vz-legenda';
  d.style.cssText = 'position:fixed;left:24px;bottom:24px;z-index:99999;background:#0D1B2A;color:#fff;padding:10px 18px;' +
  'border-radius:9999px;font:600 18px Archivo,Arial,sans-serif;box-shadow:0 4px 16px rgba(0,0,0,.25)';
  document.body.appendChild(d); } d.textContent = t; }"""
TITULOS = {"abertura": "Motor de retenção · carteira de 30/09", "carteira": "Carteira: um canal por cliente, dentro dos tetos",
           "mensagem": "Mensagem no formato do canal, com guardrails",
           "ficha": "Ficha: risco → regra π → mensagem com guardrails", "roi": "ROI: política × custo de aprender",
           "torneio": "Motor escolhido por teste, não por marca", "fecho": "Tudo sai do mesmo results.json"}

try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=str(TMP),
                            record_video_size={"width": 1280, "height": 720})
        t_ctx = time.time()
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{PORTA}/")
        pg.wait_for_load_state("networkidle")
        pg.wait_for_timeout(4000)
        offset = time.time() - t_ctx
        for c in cenas:
            t0 = time.time()
            pg.evaluate(LEGENDA, TITULOS.get(c["id"], ""))
            if c["aba"]:
                pg.get_by_role("tab", name=c["aba"], exact=True).first.click()
                pg.wait_for_timeout(2500)
                pg.mouse.wheel(0, 380)
            passos = c["acoes"] or []
            fatia = max((c["dur"] - 3) / (len(passos) + 1), 1.5)
            for a in passos:
                pg.wait_for_timeout(int(fatia * 1000))
                try:
                    if a.startswith("fila:"):
                        pg.get_by_text(a.split(":", 1)[1], exact=True).first.click()
                    elif a == "toggle_risco":
                        pg.get_by_role("switch").first.click()
                    elif a == "abrir_json":
                        pg.get_by_text("JSON da mensagem").first.click()
                    elif a == "rolar":
                        pg.mouse.wheel(0, 420)
                    elif a == "slider":
                        s = pg.get_by_role("slider").first
                        s.focus()
                        for _ in range(8):
                            s.press("ArrowLeft")
                            pg.wait_for_timeout(120)
                    elif a == "aba_msg":
                        pg.get_by_role("tab", name=re.compile("alternativa|Prévia")).first.click()
                except Exception as e:  # ação visual opcional: segue a narração
                    print("ação falhou:", a, str(e)[:80])
            resto = c["dur"] - (time.time() - t0)
            if resto > 0:
                pg.wait_for_timeout(int(resto * 1000))
            if c["aba"]:
                pg.mouse.wheel(0, -3000)
        video = pg.video.path()
        ctx.close()
        b.close()
finally:
    proc.terminate()

# 3. montagem: áudio concatenado + vídeo cortado no início da cena 1
lista = TMP / "audios.txt"
lista.write_text("".join(f"file '{c['wav'].as_posix()}'\nduration {c['dur']:.3f}\n" for c in cenas), encoding="utf-8")
audio = TMP / "narracao.wav"
subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-af", "apad", "-t",
                f"{sum(c['dur'] for c in cenas):.2f}", str(audio)], check=True, capture_output=True)
mp4 = OUT / "Vitaliza_S10_Demo.mp4"
subprocess.run([FFMPEG, "-y", "-ss", f"{offset:.2f}", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-shortest",
                str(mp4)], check=True, capture_output=True)
print("ok:", mp4, f"{sum(c['dur'] for c in cenas):.0f}s")
