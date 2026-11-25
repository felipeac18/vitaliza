"""QA visual dos decks (§8). Offline (rede bloqueada), 1920×1080 e 1366×768, cada repouso de plano.
Checa: erros de console, requisições externas, 1º quadro, tamanho ≤ 6 MB, chaves faltantes (âmbar), piso de fonte (20 px no palco),
contraste AA do texto, texto fora do palco, sobreposição de rótulos, determinismo do seek, modo estático (sem WebGL).
Saídas: qa/capturas/<deck>/..., qa/prancha_<deck>_<w>.png, qa/qa_report.json, qa/QA.md
  python qa/qa_visual.py [--deck board|tec] [--rapido]"""
import argparse, hashlib, io, json, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parents[1]
DECKS = {"board": "Vitaliza_Board_Deck.html", "tec": "Vitaliza_Apresentacao_Tecnologia.html"}
ap = argparse.ArgumentParser(); ap.add_argument("--deck", default="all"); ap.add_argument("--rapido", action="store_true")
a = ap.parse_args()
CAP = AQUI / "qa" / "capturas"

CHECAGEM_JS = r"""
() => {
  const palco = document.getElementById('palco'), esc = palco.getBoundingClientRect().width / 1920;
  const ativo = [...document.querySelectorAll('section.slide.ativo')];
  const lum = (c) => { const m = c.match(/[\d.]+/g); if (!m) return null; const [r, g, b] = m.slice(0, 3).map((x) => { x = +x / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const fundo = (el) => { while (el && el !== palco) { const s = getComputedStyle(el); const bg = s.backgroundColor; if (bg && !/rgba\(.*,\s*0\)$/.test(bg) && bg !== 'transparent') { const m = bg.match(/[\d.]+/g); if (m && (m.length < 4 || +m[3] > 0.5)) return bg; } el = el.parentElement; } return 'rgb(11,22,34)'; };
  const pr = palco.getBoundingClientRect();
  const res = { fonte: [], contraste: [], fora: [], sobrepoe: [], faltas: 0, palavras: 0 };
  const visivel = (el) => { const s = getComputedStyle(el); if (s.visibility === 'hidden' || s.display === 'none') return false; let e = el; while (e && e !== palco) { if (+getComputedStyle(e).opacity < 0.05) return false; e = e.parentElement; } const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  for (const sec of ativo) {
    res.faltas += sec.querySelectorAll('.falta').length;
    const walker = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT);
    const vistos = new Set();
    while (walker.nextNode()) {
      const t = walker.currentNode; if (!t.textContent.trim()) continue;
      const el = t.parentElement; if (!el || vistos.has(el) || el.closest('aside.notas')) continue; vistos.add(el);
      if (!visivel(el)) continue;
      const s = getComputedStyle(el), fs = parseFloat(s.fontSize);
      let fsPalco = fs; if (el.closest('svg')) { const sv = el.closest('svg'); const vb = sv.viewBox && sv.viewBox.baseVal; if (vb && vb.width) fsPalco = fs * (sv.getBoundingClientRect().width / esc) / vb.width; }
      if (fsPalco < 19.5) res.fonte.push([el.tagName, t.textContent.trim().slice(0, 40), Math.round(fsPalco)]);
      const cor = el.closest('svg') ? (s.fill || s.color) : s.color, l1 = lum(cor), l2 = lum(fundo(el));
      if (l1 != null && l2 != null) { const cr = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); if (cr < 4.5) res.contraste.push([t.textContent.trim().slice(0, 40), +cr.toFixed(2)]); }
      const r = el.getBoundingClientRect();
      if ([el, el.parentElement, el.parentElement && el.parentElement.parentElement].some((x) => x && getComputedStyle(x).webkitLineClamp && getComputedStyle(x).webkitLineClamp !== 'none')) { /* texto recortado de propósito (line-clamp) */ } else if (r.left < pr.left - 2 || r.right > pr.right + 2 || r.top < pr.top - 2 || r.bottom > pr.bottom + 2) res.fora.push(t.textContent.trim().slice(0, 40));
      if (!el.closest('.rodape,.cab')) res.palavras += t.textContent.trim().split(/\s+/).length;
    }
    // rótulos presos à cena × blocos de texto
    const rot = [...sec.querySelectorAll('[data-ancora]')].filter(visivel).map((e) => [e, e.getBoundingClientRect()]);
    const blocos = [...sec.querySelectorAll('.cab,.cartao,.tabela,.chips,.bloco,.rodape,[data-ancora]')].filter(visivel).map((e) => [e, e.getBoundingClientRect()]);
    for (const [e, r] of rot) for (const [f, q] of blocos) {
      if (e === f || f.contains(e) || e.contains(f)) continue;
      const ix = Math.min(r.right, q.right) - Math.max(r.left, q.left), iy = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top);
      if (ix > 8 && iy > 8 && ix * iy > 0.15 * r.width * r.height) res.sobrepoe.push([e.textContent.trim().slice(0, 30), (f.className || f.tagName).toString().slice(0, 20)]);
    }
  }
  res.sobrepoe = [...new Set(res.sobrepoe.map(JSON.stringify))].map(JSON.parse);
  return res;
}
"""


def prancha(imgs, saida, cols=4, w=480):
    h = int(w * 9 / 16)
    pr = Image.new("RGB", (cols * w, ((len(imgs) + cols - 1) // cols) * (h + 24)), (7, 17, 28)); dr = ImageDraw.Draw(pr)
    fn = ImageFont.truetype(str(AQUI.parent / 'assets' / 'fonts' / 'static' / 'Archivo-SemiBold.ttf'), 16)
    for i, (rot, png) in enumerate(imgs):
        x, y = (i % cols) * w, (i // cols) * (h + 24)
        pr.paste(Image.open(io.BytesIO(png)).convert("RGB").resize((w, h)), (x, y + 24)); dr.text((x + 6, y + 3), rot, fill=(255, 210, 94), font=fn)
    pr.save(saida)


relatorio = {}
alvos = list(DECKS) if a.deck == "all" else [a.deck]
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])
    for dk in alvos:
        html = AQUI / "saida" / DECKS[dk]
        R = {"arquivo": str(html), "mb": round(html.stat().st_size / 1e6, 2), "resolucoes": {}}
        for (W, H) in ((1920, 1080), (1366, 768)):
            ctx = b.new_context(viewport={"width": W, "height": H}, offline=True)
            pg = ctx.new_page(); erros, ext = [], []
            pg.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.on("request", lambda r: ext.append(r.url) if not r.url.startswith(("file:", "data:", "blob:")) else None)
            t0 = time.time(); pg.goto(html.as_uri()); pg.wait_for_function("window.__pronto", timeout=30000)
            pronto = pg.evaluate("window.__pronto")
            pg.evaluate("VTZ.deck.relogioFixo=0; VTZ.deck.travado=true; document.body.classList.add('sem-dica')")
            res_nivel = pg.evaluate('VTZ.deck.nivel')
            ids = pg.evaluate("VTZ.deck.slides.map(s=>[s.id, s.cena.passos.length, s.el.dataset.rotulo||s.id])")
            res = {"nivel_queda": res_nivel, "primeiro_quadro_ms": round(pronto), "erros": erros, "externas": ext, "slides": {}}
            imgs, pasta = [], CAP / dk / str(W)
            pasta.mkdir(parents=True, exist_ok=True)
            for i, (sid, np, rot) in enumerate(ids):
                planos = [np - 1] if (a.rapido or W != 1920) else range(np)
                for k in planos:
                    pg.evaluate(f"VTZ.deck.irPara({i},{k}); VTZ.seek(VTZ.deck.T)"); pg.wait_for_timeout(120)
                    png = pg.screenshot(); (pasta / f"{sid}_{k + 1}.png").write_bytes(png)
                    if k == np - 1:
                        imgs.append((f"{rot}", png))
                        res["slides"][sid] = pg.evaluate(CHECAGEM_JS)
            prancha(imgs, AQUI / "qa" / f"prancha_{dk}_{W}.png")
            if W == 1920:
                # determinismo: seek duas vezes no mesmo instante → mesma imagem (5 instantes do slide do meio)
                det = []
                mid = next((j for j, x in enumerate(ids) if x[0] in ('s4', 't3')), len(ids) // 2)
                for f in (0.1, 0.3, 0.5, 0.7, 0.9):
                    js = f"(()=>{{const s=VTZ.deck.slides[{mid}]; const T=s.T0+s.dur*{f}; VTZ.deck.T=VTZ.deck.alvo=T; VTZ.seek(T); return T}})()"
                    # hash dos pixels do canvas logo após seek+render (sem depender do compositor)
                    hjs = js.replace("return T", "const gl=VTZ.deck.mundo.renderer.getContext(); const w=gl.drawingBufferWidth, h=gl.drawingBufferHeight; const px=new Uint8Array(4*w*h); gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,px); const a=window.__ant; window.__ant=px; if(!a||a.length!==px.length) return -1; let mx=0; for(let i=0;i<px.length;i++){ const d=Math.abs(px[i]-a[i]); if(d>mx) mx=d; } return mx")
                    pg.evaluate(hjs)  # aquecimento: 1ª visita sobe buffers e programas
                    pg.wait_for_timeout(50); pg.evaluate(hjs); pg.wait_for_timeout(50); det.append(0 <= pg.evaluate(hjs) <= 2)  # tolerância de 2/255 (arredondamento do driver)
                res["determinismo"] = det
            ctx.close()
            R["resolucoes"][f"{W}x{H}"] = res
        # modo estático (sem WebGL → pôsteres + DOM vivo)
        ctx = b.new_context(viewport={"width": 1366, "height": 768}, offline=True); pg = ctx.new_page()
        pg.goto(html.as_uri() + "?nivel=3"); pg.wait_for_function("window.__pronto", timeout=30000)
        pg.evaluate("VTZ.deck.irPara(1); VTZ.seek(VTZ.deck.T)"); pg.wait_for_timeout(200)
        (CAP / dk / "estatico_1366.png").write_bytes(pg.screenshot())
        R["estatico_tem_poster"] = pg.evaluate("Object.keys(window.VTZ_POSTERS||{}).length")
        ctx.close()
        relatorio[dk] = R
    b.close()

(AQUI / "qa" / "qa_report.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=1), encoding="utf-8")
md = ["# QA visual dos decks", ""]
for dk, R in relatorio.items():
    md.append(f"## {dk} · {R['mb']} MB · pôsteres embutidos: {R['estatico_tem_poster']}")
    for res_k, res in R["resolucoes"].items():
        tot = {k: sum(len(v[k]) for v in res["slides"].values()) for k in ("fonte", "contraste", "fora", "sobrepoe")}
        md.append(f"- {res_k}: 1º quadro {res['primeiro_quadro_ms']} ms · erros {len(res['erros'])} · externas {len(res['externas'])} · "
                  f"fonte < 20 px: {tot['fonte']} · contraste < 4,5: {tot['contraste']} · fora do palco: {tot['fora']} · sobreposições: {tot['sobrepoe']}"
                  + (f" · determinismo {sum(res['determinismo'])}/5" if 'determinismo' in res else ""))
        for sid, v in res["slides"].items():
            pr = [f"{k}={v[k][:3]}" for k in ("fonte", "contraste", "fora", "sobrepoe") if v[k]]
            if pr or v["faltas"]:
                md.append(f"  - {sid}: faltas {v['faltas']} · palavras {v['palavras']} · " + " · ".join(pr))
    md.append("")
(AQUI / "qa" / "QA.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
