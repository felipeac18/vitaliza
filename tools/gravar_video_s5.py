"""Grava os dois vídeos explicativos da Semana 5 (Negócios e Tecnologia), ~3 min cada, em motion graphics da marca.

Fluxo (reprodutível):
  1. lê docs/roteiro_video_s5_<video>.json; cada {{chave|formato}} sai de outputs/results.json e é formatado em pt-BR
     (tela: algarismos; fala: por extenso). Nada de número digitado à mão;
  2. narração por cena: Kokoro LOCAL e offline (voz pf_dora, pt-br), só pelo script aprovado
     `npm run narration -- --beats ...` em C:/Users/Cordeiro/kokoro-tts. Nenhuma API externa, nenhuma chave.
     Cada rodada exige as linhas `[verify] ... OK` e a última linha `[offline-guard] blocked network attempts: 0`;
     sem isso o áudio é descartado e o script para. Cache por texto em outputs/cache/video_s5_kokoro/
     (não regenera áudio sem mudança), com o log de cada rodada. Siglas e termos em inglês são reescritos
     só no texto falado (PRONUNCIA); números saem por extenso;
  3. duração da cena = áudio + 0,6 s; as marcas [[nome]] da fala viram instantes de animação;
  4. cenas em HTML + SVG animadas por código (reports/s5/video/video.js), sem rede; o tempo é controlado por
     window.seek(t), então cada quadro é determinístico. Playwright tira um quadro a cada 1/30 s;
  5. ffmpeg monta H.264 + AAC sincronizado.

Uso:
  python tools/gravar_video_s5.py                      # os dois vídeos
  python tools/gravar_video_s5.py negocios             # só um
  python tools/gravar_video_s5.py negocios --quadros 5,30,61   # PNGs de conferência, sem gravar
  python tools/gravar_video_s5.py --so-audio           # só narração e roteiro final
A tela leva o rótulo "Narração gerada por IA (voz sintética)" na abertura e no fechamento.
Saídas: Entregaveis Semana 5/Trilha de .../Vitaliza_S5_Video_*.mp4 e cópia em outputs/video/ (ignorado pelo git).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

import imageio_ffmpeg

REPO = Path(__file__).resolve().parents[1]
RAIZ = REPO.parent
VID = REPO / "reports" / "s5" / "video"
CACHE = REPO / "outputs" / "cache" / "video_s5_kokoro"
KOKORO = Path(r"C:\Users\Cordeiro\kokoro-tts")
NODE = Path(r"C:\Users\Cordeiro\tools\node")
OUTV = REPO / "outputs" / "video"
BUILD = OUTV / "_build"
ENTREGA = RAIZ / "Entregaveis Semana 5"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 30
LEAD, FOLGA = 0.30, 0.60          # áudio entra 0,3 s depois do início da cena; cena = áudio + 0,6 s
VOZ, LINGUA, VELOC = "pf_dora", "pt-br", 1.0   # Kokoro local (escolha do Felipe)
ROTULO_IA = "Narração gerada por IA (voz sintética)"

RES = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
SECOES = ["base", "churn", "campanha", "clusters", "extracao", "texto", "qualidade", "mercado"]


# ---------- números por extenso (pt-BR) ----------
_UNI = ["zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze",
        "catorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]
_DEZ = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"]
_CEN = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos",
        "novecentos"]


def _u(n, fem):
    s = _UNI[n]
    if fem and n in (1, 2):
        s = "uma" if n == 1 else "duas"
    return s


def _ate999(n, fem=False):
    if n == 100:
        return "cem"
    c, r = divmod(n, 100)
    partes = []
    if c:
        partes.append(_CEN[c][:-2] + "as" if fem and c > 1 else _CEN[c])
    if r:
        if r < 20:
            partes.append(_u(r, fem))
        else:
            d, u = divmod(r, 10)
            partes.append(_DEZ[d] + (" e " + _u(u, fem) if u else ""))
    return " e ".join(partes)


def extenso(n: int, fem=False) -> str:
    n = int(n)
    if n < 0:
        return "menos " + extenso(-n, fem)
    if n == 0:
        return "zero"
    mi, resto = divmod(n, 1_000_000)
    mil, r = divmod(resto, 1000)
    out = ""
    if mi:
        out = "um milhão" if mi == 1 else _ate999(mi) + " milhões"
    if mil:
        out += (" " if out else "") + ("mil" if mil == 1 else _ate999(mil, fem) + " mil")
    if r:
        out += ((" e " if (r < 100 or r % 100 == 0) else " ") if out else "") + _ate999(r, fem)
    return out


def decimal_extenso(x: float, d: int, fem=False) -> str:
    s = f"{abs(x):.{d}f}"
    i, _, f = s.partition(".")
    txt = extenso(int(i), fem)
    if d and int(f):
        f = f.rstrip("0")
        txt += " vírgula " + (extenso(int(f)) if not f.startswith("0") else " ".join(_UNI[int(ch)] for ch in f))
    return ("menos " if x < 0 and float(s) != 0 else "") + txt


def _br(s: str) -> str:
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def _hora(h):
    hh, mm = int(h), int(round((h - int(h)) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    return hh, mm


# formato: (tela, fala)
FMT = {
    "int": (lambda v: _br(f"{v:,.0f}"), lambda v: extenso(round(v))),
    "intf": (lambda v: _br(f"{v:,.0f}"), lambda v: extenso(round(v), fem=True)),
    "pct0": (lambda v: _br(f"{v*100:.0f}") + "%", lambda v: extenso(round(v * 100)) + " por cento"),
    "pct1": (lambda v: _br(f"{v*100:.1f}") + "%", lambda v: decimal_extenso(round(v * 100, 1), 1) + " por cento"),
    "ppabs0": (lambda v: _br(f"{abs(v)*100:.0f}") + " p.p.", lambda v: extenso(round(abs(v) * 100)) + " pontos percentuais"),
    "ppabs1": (lambda v: _br(f"{abs(v)*100:.1f}") + " p.p.",
               lambda v: decimal_extenso(round(abs(v) * 100, 1), 1) + " pontos percentuais"),
    "ppabs2": (lambda v: _br(f"{abs(v)*100:.2f}") + " p.p.",
               lambda v: decimal_extenso(round(abs(v) * 100, 2), 2) + " ponto percentual"
               if abs(v) * 100 < 2 else decimal_extenso(round(abs(v) * 100, 2), 2) + " pontos percentuais"),
    "ppn0": (lambda v: _br(f"{abs(v):.0f}") + " p.p.", lambda v: extenso(round(abs(v))) + " pontos percentuais"),
    "dec1": (lambda v: _br(f"{v:.1f}"), lambda v: decimal_extenso(round(v, 1), 1)),
    "dec2": (lambda v: _br(f"{v:.2f}"), lambda v: decimal_extenso(round(v, 2), 2)),
    "hora": (lambda v: "{}h{:02d}".format(*_hora(v)),
             lambda v: (lambda h, m: f"{extenso(h, fem=True)} e {extenso(m)}" if m else extenso(h, fem=True))(*_hora(v))),
    "brl2": (lambda v: "R$ " + _br(f"{v:,.2f}"),
             lambda v: f"{extenso(int(v))} reais" + (f" e {extenso(round((v - int(v)) * 100))} centavos"
                                                      if round((v - int(v)) * 100) else "")),
    "brlmil": (lambda v: "R$ " + _br(f"{v/1000:.1f}") + " mil", lambda v: extenso(round(v / 1000)) + " mil reais"),
    "usd": (lambda v: "US$ " + _br(f"{v:.2f}"),
            lambda v: f"{extenso(int(v))} dólares" + (f" e {extenso(round((v - int(v)) * 100))} centavos"
                                                       if round((v - int(v)) * 100) else "")),
    "len": (lambda v: str(len(v)), lambda v: extenso(len(v))),
    "lenf": (lambda v: str(len(v)), lambda v: extenso(len(v), fem=True)),
    "lenn": (lambda v: str(len([k for k in v if str(k) != "nan"])),
             lambda v: extenso(len([k for k in v if str(k) != "nan"]), fem=True)),
}


def busca(caminho: str):
    cur = RES
    for parte in caminho.split("."):
        if isinstance(cur, list):
            cur = cur[int(parte)]
        elif parte in cur:
            cur = cur[parte]
        else:
            raise KeyError(f"results.json sem '{caminho}' (parou em '{parte}')")
    return cur


_PH = re.compile(r"\{\{([^}|]+)\|(\w+)\}\}")


def resolver(s: str, modo: str) -> str:
    i = 0 if modo == "tela" else 1
    return _PH.sub(lambda m: FMT[m.group(2)][i](busca(m.group(1).strip())), s)


# Só no texto falado: o Kokoro (pt-br) lê siglas e termos em inglês com regras do português.
PRONUNCIA = [
    (r"results\.json", "rizâlts ponto jêisson"),
    (r"\bGitHub Actions\b", "Guít-Râb Éctions"),
    (r"\b[Kk]-means\b", "cá-mins"),
    (r"\bk igual\b", "cá igual"),
    (r"\bk de\b", "cá de"),
    (r"\bchurn\b", "tchârn"),
    (r"\bapp\b", "ép"),
    (r"\be-mail\b", "imêiu"),
    (r"\bfeed\b", "fíd"),
    (r"\bGarmin\b", "Gármin"),
    (r"\bUTC\b", "u tê cê"),
    (r"\bo Z\b", "o zê"),
    (r"\bz de\b", "zê de"),
    (r"\bp igual\b", "pê igual"),
    (r"\bHolm\b", "Rôlm"),
    (r"\bMBA\b", "ême bê á"),
    (r"\bIA\b", "i á"),
    (r"\bInteli\b", "Intéli"),
]


def _digitos(txt: str) -> str:
    """Algarismos que sobraram no texto falado (Semana 5, Grupo 13, 2025) saem por extenso."""
    return re.sub(r"\d+", lambda m: extenso(int(m.group())), txt)


def para_voz(txt: str) -> str:
    partes = re.split(r"(\[\[\w+\]\])", txt)          # marcas [[p1]] ficam intactas
    for i in range(0, len(partes), 2):
        for pad, novo in PRONUNCIA:
            partes[i] = re.sub(pad, novo, partes[i])
        partes[i] = _digitos(partes[i])
    return "".join(partes)


def preparar_fala(modelo: str):
    """Devolve (texto para a voz, texto de tela, {marca: fração da fala})."""
    audio = para_voz(resolver(modelo, "fala"))
    audio = re.sub(r"\s*(?<!\[)\[[a-z ]+\](?!\])\s*", " ", audio)   # tags de entrega (ex.: [pause]) não valem no Kokoro
    limpo, marcas = "", {}
    for tok in re.split(r"(\[\[\w+\]\])", audio):
        m = re.fullmatch(r"\[\[(\w+)\]\]", tok)
        if m:
            marcas[m.group(1)] = len(re.sub(r"\s+", " ", limpo).lstrip())
        else:
            limpo += tok
    limpo = re.sub(r"\s+", " ", limpo).strip()
    total = max(len(limpo), 1)
    tela = re.sub(r"\s*\[\[\w+\]\]\s*", " ", resolver(modelo, "tela"))
    tela = re.sub(r"\s*\[[a-z ]+\]\s*", " ", tela).strip()
    return limpo, tela, {k: min(1.0, v / total) for k, v in marcas.items()}


# ---------- narração (Kokoro local, offline) ----------
def _wav_dur(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def _chave(texto: str) -> str:
    return hashlib.sha1(f"kokoro|{VOZ}|{LINGUA}|{VELOC}|{texto}".encode("utf-8")).hexdigest()[:16]


def _conferir_log(log: str, rc: int):
    """Regras do Felipe: todas as linhas [verify] OK e a última linha com 0 tentativas de rede bloqueadas."""
    esperados = set(json.loads((KOKORO / "models.lock.json").read_text(encoding="utf-8"))["files"])
    ok = set(re.findall(r"^\[verify\] (\S+): OK", log, flags=re.M))
    linhas = [ln.strip() for ln in log.splitlines() if ln.strip()]
    ultima = linhas[-1] if linhas else ""
    if rc != 0 or ok != esperados or ultima != "[offline-guard] blocked network attempts: 0":
        raise RuntimeError(f"Kokoro reprovado (rc={rc}, verify OK={sorted(ok)}, última linha={ultima!r}); "
                           "áudio descartado")
    return [ln for ln in linhas if ln.startswith("[verify]")] + [ultima]


def narrar_lote(video: str, textos: list[str]) -> dict[str, Path]:
    """Gera, numa rodada só do script aprovado, as falas que ainda não estão no cache. Devolve {texto: WAV 48 kHz}."""
    CACHE.mkdir(parents=True, exist_ok=True)
    falta = {}
    for tx in textos:
        k = _chave(tx)
        if not (CACHE / f"{k}.wav").exists():
            falta[k] = tx
    if falta:
        tmp = KOKORO / "output" / f"vitaliza_s5_{video}"          # caminho sem espaços para o npm
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        beats = tmp / "beats.json"
        beats.write_text(json.dumps([{"id": k, "text": tx} for k, tx in falta.items()], ensure_ascii=False, indent=1),
                         encoding="utf-8")
        env = dict(os.environ, PATH=str(NODE) + os.pathsep + os.environ.get("PATH", ""))
        cmd = [str(NODE / "npm.cmd"), "run", "narration", "--", "--beats", str(beats), "--out-dir", str(tmp),
               "--voice", VOZ, "--lang", LINGUA]
        print("kokoro: npm", " ".join(cmd[1:]), flush=True)
        r = subprocess.run(cmd, cwd=KOKORO, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        log = (r.stdout or "") + ("\n[stderr]\n" + r.stderr if (r.stderr or "").strip() else "")
        carimbo = time.strftime("%Y%m%d-%H%M%S")
        (CACHE / f"kokoro_{video}_{carimbo}.log").write_text(log, encoding="utf-8")
        conf = _conferir_log(r.stdout or "", r.returncode)
        for ln in conf:
            print("  " + ln)
        for k in falta:
            src = tmp / f"{k}.wav"
            if not src.exists():
                raise RuntimeError(f"Kokoro não gerou {src}")
            subprocess.run([FFMPEG, "-y", "-i", str(src), "-ar", "48000", "-ac", "1", "-sample_fmt", "s16",
                            str(CACHE / f"{k}.wav")], check=True, capture_output=True)
            (CACHE / f"{k}.txt").write_text(falta[k] + "\n", encoding="utf-8")
    else:
        print("kokoro: todas as falas já estão no cache (nenhuma rodada nova)")
    return {tx: CACHE / f"{_chave(tx)}.wav" for tx in textos}


# ---------- roteiro ----------
def carregar(video: str) -> dict:
    p = REPO / "docs" / f"roteiro_video_s5_{video}.json"
    rot = json.loads(p.read_text(encoding="utf-8"))
    t = 0.0
    prep = [preparar_fala(c["fala"]) for c in rot["cenas"]]
    wavs = narrar_lote(video, [a for a, _, _ in prep])
    for c, (audio, tela, fr) in zip(rot["cenas"], prep):
        wav = wavs[audio]
        da = _wav_dur(wav)
        c["fala_audio"], c["fala_tela"] = audio, tela
        c["duracao_s"] = round(da + FOLGA, 3)
        c["marcas_s"] = {k: round(LEAD + f * da, 2) for k, f in fr.items()}
        c["_wav"], c["inicio"], c["dur"], c["audio_dur"] = str(wav), round(t, 3), da + FOLGA, da
        t += da + FOLGA
    rot["duracao_total_s"] = round(t, 2)
    # grava o roteiro final (modelo + texto resolvido + tempos), sem caminhos locais
    final = json.loads(json.dumps(rot))
    for c in final["cenas"]:
        for k in ("_wav", "inicio", "dur", "audio_dur"):
            c.pop(k, None)
    p.write_text(json.dumps(final, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return rot


def textos_tela(c: dict) -> dict:
    """Campos de tela da cena com {{chave|fmt}} resolvidos."""
    out = {}
    for k, v in c.items():
        if k.startswith("_") or k in ("fala", "fala_audio"):
            continue
        if isinstance(v, str):
            out[k] = resolver(v, "tela")
        elif isinstance(v, list):
            out[k] = [resolver(x, "tela") if isinstance(x, str) else x for x in v]
        else:
            out[k] = v
    return out


def montar_html(video: str, rot: dict) -> Path:
    BUILD.mkdir(parents=True, exist_ok=True)
    fontes = REPO / "assets" / "fonts" / "static"
    logos = RAIZ / "Marca Vitaliza" / "logos"
    ff = "\n".join(
        f'@font-face{{font-family:"{fam}";src:url("{(fontes / arq).as_uri()}");font-weight:{w};font-style:{st};}}'
        for fam, arq, w, st in [("Archivo", "Archivo-Regular.ttf", 400, "normal"),
                                ("Archivo", "Archivo-SemiBold.ttf", 600, "normal"),
                                ("Archivo", "Archivo-Bold.ttf", 700, "normal"),
                                ("Archivo", "Archivo-ExtraBold.ttf", 800, "normal"),
                                ("Archivo", "Archivo-Italic.ttf", 400, "italic"),
                                ("Archivo", "Archivo-ExtraBoldItalic.ttf", 800, "italic"),
                                ("Archivo Cond", "Archivo-ExtraBoldCond.ttf", 800, "normal"),
                                ("JetBrains Mono", "JetBrainsMono-Regular.ttf", 400, "normal")])
    dados = {
        "video": video,
        "total": rot["duracao_total_s"],
        "rotulo_ia": ROTULO_IA,
        "cenas": [{**textos_tela(c), "inicio": c["inicio"], "dur": c["dur"], "marcas": c["marcas_s"]}
                  for c in rot["cenas"]],
    }
    res = {k: RES[k] for k in SECOES}
    res["politica"] = {"dano_evitado": RES["politica"]["dano_evitado"]}
    assets = {k: (logos / f"vitaliza-{k}.svg").as_uri() for k in ("lockup-reverse", "lockup-color", "mark-color", "mark")}
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Vitaliza S5 · {video}</title>
<style>{ff}</style><link rel="stylesheet" href="{(VID / 'video.css').as_uri()}"></head>
<body><div id="stage"></div>
<script>window.ROTEIRO={json.dumps(dados, ensure_ascii=False)};window.RES={json.dumps(res, ensure_ascii=False)};
window.ASSETS={json.dumps(assets)};</script>
<script src="{(VID / 'video.js').as_uri()}"></script></body></html>"""
    p = BUILD / f"{video}.html"
    p.write_text(html, encoding="utf-8")
    return p


def montar_audio(rot: dict, destino: Path):
    sr = 48000
    with wave.open(str(destino), "wb") as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(sr)
        for c in rot["cenas"]:
            n_total = round(c["dur"] * sr)
            with wave.open(c["_wav"]) as w:
                pcm = w.readframes(w.getnframes())
            lead = round(LEAD * sr)
            corpo = pcm[: (n_total - lead) * 2]
            out.writeframes(b"\x00\x00" * lead + corpo + b"\x00\x00" * max(0, n_total - lead - len(corpo) // 2))


def abrir_pagina(pw, html: Path):
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    pg.goto(html.as_uri())
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(600)
    if erros:
        raise RuntimeError("erro na página: " + " | ".join(erros[:5]))
    return b, pg


def quadros(video: str, html: Path, tempos: list[float]):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b, pg = abrir_pagina(pw, html)
        for t in tempos:
            pg.evaluate(f"window.seek({t})")
            f = BUILD / f"q_{video}_{t:06.2f}.png"
            pg.screenshot(path=str(f))
            print(f)
        b.close()


def gravar(video: str, rot: dict, html: Path) -> Path:
    from playwright.sync_api import sync_playwright
    narr = BUILD / f"{video}_narracao.wav"
    montar_audio(rot, narr)
    total = rot["duracao_total_s"]
    n = int(round(total * FPS))
    mp4 = OUTV / Path(rot["saida"]).name
    cmd = [FFMPEG, "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-", "-i", str(narr),
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p", "-color_range", "tv",
           "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    t0 = time.time()
    with sync_playwright() as pw:
        b, pg = abrir_pagina(pw, html)
        for i in range(n):
            pg.evaluate(f"window.seek({i / FPS:.5f})")
            proc.stdin.write(pg.screenshot(type="jpeg", quality=92))
            if i % 300 == 0:
                print(f"{video}: quadro {i}/{n} ({time.time() - t0:.0f}s)", flush=True)
        b.close()
    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", "ignore")
    if proc.wait() != 0:
        raise RuntimeError(err[-2000:])
    destino = ENTREGA / rot["saida"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mp4, destino)
    print(f"ok: {destino} ({total:.1f}s, {time.time() - t0:.0f}s de render)")
    return destino


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="*", default=["negocios", "tecnologia"])
    ap.add_argument("--quadros", default="")
    ap.add_argument("--so-audio", action="store_true")
    a = ap.parse_args()
    for v in a.videos:
        rot = carregar(v)
        print(f"{v}: {len(rot['cenas'])} cenas, {rot['duracao_total_s']:.1f}s; "
              + ", ".join(f"{c['id']} {c['duracao_s']:.1f}s" for c in rot["cenas"]))
        if a.so_audio:
            continue
        html = montar_html(v, rot)
        if a.quadros:
            quadros(v, html, [float(x) for x in a.quadros.split(",")])
        else:
            gravar(v, rot, html)


if __name__ == "__main__":
    main()
