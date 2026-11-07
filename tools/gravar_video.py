"""Grava o vídeo de demo (~2:30) do app: narração Kokoro local (voz pf_dora, pt-br, offline) + navegação automática
com Playwright + montagem com ffmpeg. Roteiro em docs/roteiro_video.json; números lidos do results.json na hora.

Nenhuma API externa: a voz vem só do Kokoro aprovado em C:\\Users\\Cordeiro\\kokoro-tts, pelo script npm (sem reserva).

Uso, em dois passos:
  1. python tools/gravar_video.py beats
     → escreve outputs/video/_build/s10_kokoro/beats.json e mostra o comando do Kokoro. Rode-o no Git Bash a partir de
       C:\\Users\\Cordeiro\\kokoro-tts e confira as linhas "[verify] ... OK" e "[offline-guard] blocked network attempts: 0".
  2. python tools/gravar_video.py
     → usa <id>.wav + timing.json dessa pasta e grava outputs/video/Vitaliza_S10_Demo.mp4 (+ cópia na pasta de entregáveis).
O app roda local em modo demo (sem chave no processo): mostra as mensagens pré-geradas, sem custo. Não clica em "Gerar de novo".
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import imageio_ffmpeg

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "outputs" / "video"
NARR = OUT / "_build" / "s10_kokoro"
ENTREGA = REPO.parent / "Entregaveis Semana 10" / "Trilha de Tecnologia"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
PORTA = 2731
PAUSA = 0.8  # respiro depois de cada cena (s)

R = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
ROT = json.loads((REPO / "docs" / "roteiro_video.json").read_text(encoding="utf-8"))

# ---- números por extenso (o Kokoro lê mal algarismos, R$, p.p. e siglas)
_UN = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze catorze quinze dezesseis dezessete dezoito dezenove".split()
_DZ = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"]
_CT = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"]


def _ate_mil(n, fem):
    if n == 100:
        return "cem"
    p = []
    c, r = divmod(n, 100)
    if c:
        p.append(_CT[c].replace("entos", "entas") if fem and c > 1 else _CT[c])
    if r:
        if r < 20:
            u = _UN[r]
        else:
            d, un = divmod(r, 10)
            u = _DZ[d] + (" e " + _UN[un] if un else "")
        if fem:
            u = u.replace("um", "uma").replace("dois", "duas")
        p.append(u)
    return " e ".join(p)


def extenso(n, fem=False):
    n = int(round(n))
    if n == 0:
        return "zero"
    m, r = divmod(n, 1000)
    p = []
    if m:
        p.append("mil" if m == 1 else _ate_mil(m, False) + " mil")
    if r:
        p.append(("e " if m and (r < 100 or r % 100 == 0) else "") + _ate_mil(r, fem))
    return " ".join(p)


def decimal(v, casas):
    """3,41 → 'três vírgula quatro' (casas decimais); 0,688 → 'zero vírgula seiscentos e oitenta e oito'."""
    s = f"{abs(v):.{casas}f}"
    i, d = s.split(".")
    return extenso(int(i)) + " vírgula " + extenso(int(d))


cart = R["politica"]["carteira_30_09"]
_to = R["politica"]["trade_off_fila"]["pontos"]["300"]["por_canal"]["ligacao_cs"]
_kp = R["plano_s10"]["kpis_retencao"]
_cs = _to["custo_contato_brl"]
VALORES = {
    "onda": extenso(cart["lucro_realizado_cenarios_brl"]["base"] / 1000) + " mil reais",
    "dano": extenso(R["politica"]["dano_evitado"]["dano_evitado_brl"] / 1000) + " mil reais",
    "auc": decimal(R["backtest"]["teste"]["lgbm"]["ipw"]["total"]["auc"], 3),
    "custo_cs": extenso(int(_cs)) + " reais" + (f" e {extenso(round(_cs % 1 * 100))} centavos" if _cs % 1 else ""),
    "be_cs": extenso(_to["precisao_break_even"] * 100) + " por cento",
    "evitadas": extenso(_kp["total"]["saidas_evitadas"], fem=True),
    "saidas": extenso(_kp["total"]["saidas_sem_contato"], fem=True),
    "uplift_p1": decimal(-_kp["publicos"]["P1_desafio"]["uplift_pp"], 1) + " pontos percentuais",
    "payback": extenso(R["roi"]["payback_meses"]["base"]),
}


def fala(txt):
    for k, v in VALORES.items():
        txt = txt.replace("{{" + k + "}}", v)
    assert "{{" not in txt, txt
    return txt


if len(sys.argv) > 1 and sys.argv[1] == "beats":
    NARR.mkdir(parents=True, exist_ok=True)
    beats = [{"id": c["id"], "text": fala(c["fala"])} for c in ROT["cenas"]]
    (NARR / "beats.json").write_text(json.dumps(beats, ensure_ascii=False, indent=1), encoding="utf-8")
    for b in beats:
        print(f"{b['id']}: {b['text']}\n")
    print("Agora, no Git Bash:\n  cd /c/Users/Cordeiro/kokoro-tts && export PATH=\"/c/Users/Cordeiro/tools/node:$PATH\" && "
          f"npm run narration -- --beats \"{NARR / 'beats.json'}\" --out-dir \"{NARR}\" --voice pf_dora --lang pt-br")
    sys.exit(0)

# 1. narração por cena: só os WAVs do Kokoro (sem reserva de voz)
cenas = []
for c in ROT["cenas"]:
    wav = NARR / f"{c['id']}.wav"
    if not wav.exists():
        sys.exit(f"falta {wav}: rode 'python tools/gravar_video.py beats' e o Kokoro antes (ver docstring)")
    with wave.open(str(wav)) as w:
        dur = w.getnframes() / w.getframerate()
    cenas.append({**c, "wav": wav, "dur": dur + PAUSA})
    print(f"{c['id']}: {dur:.1f}s")

from playwright.sync_api import sync_playwright  # noqa: E402

TMP = Path(tempfile.mkdtemp())

# 2. app local, sem nenhuma chave no ambiente (modo demo)
env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY")}
proc = subprocess.Popen(["marimo", "run", str(REPO / "app" / "app.py"), "--host", "127.0.0.1", "--port", str(PORTA),
                         "--headless", "--no-token"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
time.sleep(10)

LEGENDA = """(t) => { let d = document.getElementById('vz-legenda'); if (!d) { d = document.createElement('div'); d.id = 'vz-legenda';
  d.style.cssText = 'position:fixed;left:24px;bottom:24px;z-index:99999;background:#0D1B2A;color:#fff;padding:10px 18px;' +
  'border-radius:9999px;font:600 18px Archivo,Arial,sans-serif;box-shadow:0 4px 16px rgba(0,0,0,.25)';
  document.body.appendChild(d); } d.textContent = t; }"""
NOTA_IA = """(on) => { let d = document.getElementById('vz-ia'); if (!d) { d = document.createElement('div'); d.id = 'vz-ia';
  d.style.cssText = 'position:fixed;right:24px;top:20px;z-index:99999;background:#FFC83D;color:#0D1B2A;padding:8px 16px;' +
  'border-radius:9999px;font:700 16px Archivo,Arial,sans-serif;box-shadow:0 4px 16px rgba(0,0,0,.25)';
  d.textContent = 'Narração gerada por IA (voz sintética)'; document.body.appendChild(d); } d.style.display = on ? 'block' : 'none'; }"""
TITULOS = {"abertura": "Grupo 13 · Motor de retenção · carteira de 30/09",
           "carteira": "Carteira: um canal por cliente, dentro dos tetos",
           "ficha": "Ficha: persona → briefing → mensagem",
           "mensagem": "Mensagem no formato do canal, com guardrails (modo demo)",
           "modelo": "Modelo de risco: matriz de confusão e trade-off em R$",
           "roi": "ROI: KPIs com meta e gate contra o holdout",
           "torneio": "Motor escolhido por teste, não por marca",
           "fecho": "Grupo 13 · Narração gerada por IA (voz sintética)"}
COM_NOTA_IA = {"abertura", "fecho"}

try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=str(TMP),
                            record_video_size={"width": 1280, "height": 720})
        t_ctx = time.time()
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{PORTA}/")
        pg.wait_for_load_state("networkidle")
        pg.get_by_role("tab", name="Carteira", exact=True).first.wait_for(timeout=60000)
        pg.wait_for_timeout(4000)
        pg.mouse.move(640, 420)
        pg.set_default_timeout(5000)  # ação visual que falha não pode atrasar a narração
        offset = time.time() - t_ctx
        for c in cenas:
            t0 = time.time()
            pg.evaluate(LEGENDA, TITULOS.get(c["id"], ""))
            pg.evaluate(NOTA_IA, c["id"] in COM_NOTA_IA)
            if c["aba"]:
                pg.mouse.wheel(0, -20000)
                tab = pg.get_by_role("tab", name=c["aba"], exact=True).first
                tab.click()
                pg.wait_for_timeout(2500)
                tab.evaluate("e => e.scrollIntoView({block: 'start'})")
            passos = c["acoes"] or []
            fatia = max((c["dur"] - 3) / (len(passos) + 1), 1.5)
            for a in passos:
                pg.wait_for_timeout(int(fatia * 1000))
                try:
                    if a.startswith("fila:") or a.startswith("radio:"):
                        pg.get_by_text(a.split(":", 1)[1], exact=True).first.click()
                    elif a.startswith("linha:"):
                        pg.locator("tbody tr").nth(int(a.split(":", 1)[1])).locator("td").nth(2).click()
                    elif a == "abrir_json":
                        s = pg.locator("summary:visible", has_text="JSON da mensagem").first
                        s.click()
                        s.evaluate("e => e.scrollIntoView({block: 'center'})")
                    elif a == "rolar":
                        pg.mouse.wheel(0, 420)
                    elif a == "ver_msg":
                        pg.get_by_role("tab", name=__import__("re").compile("Canal da regra")).first.evaluate(
                            "e => e.scrollIntoView({block: 'start'})")
                    elif a == "rodape":
                        pg.get_by_text("Grupo 13 · MBA em IA e Dados").first.evaluate("e => e.scrollIntoView({block: 'center'})")
                    elif a == "slider":
                        s = pg.get_by_role("slider").first
                        s.focus()
                        for _ in range(8):
                            s.press("ArrowLeft")
                            pg.wait_for_timeout(120)
                    elif a == "aba_msg":
                        pg.get_by_role("tab", name=__import__("re").compile("alternativa|Prévia")).first.click()
                except Exception as e:  # ação visual opcional: segue a narração
                    print("ação falhou:", a, str(e)[:120])
            resto = c["dur"] - (time.time() - t0)
            if resto > 0:
                pg.wait_for_timeout(int(resto * 1000))
            else:
                print(f"cena {c['id']} passou {-resto:.1f}s do áudio")
        video = pg.video.path()
        ctx.close()
        b.close()
finally:
    proc.terminate()

# 3. montagem: áudio de cada cena + respiro, em sequência; vídeo cortado no início da cena 1
audio = TMP / "narracao.wav"
with wave.open(str(audio), "wb") as out:
    for i, c in enumerate(cenas):
        with wave.open(str(c["wav"])) as w:
            if i == 0:
                out.setparams(w.getparams())
            quadros = w.readframes(w.getnframes())
            alvo = int(round(c["dur"] * w.getframerate())) * w.getsampwidth() * w.getnchannels()
            out.writeframes(quadros + b"\0" * max(alvo - len(quadros), 0))
mp4 = OUT / "Vitaliza_S10_Demo.mp4"
subprocess.run([FFMPEG, "-y", "-ss", f"{offset:.2f}", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-r", "25", "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart", "-shortest", str(mp4)], check=True, capture_output=True)
if ENTREGA.exists():
    shutil.copy2(mp4, ENTREGA / mp4.name)
    print("cópia:", ENTREGA / mp4.name)
print("ok:", mp4, f"{sum(c['dur'] for c in cenas):.0f}s")
