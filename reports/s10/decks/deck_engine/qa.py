"""QA automático do deck: overflow, piso de fonte, contraste AA, nº de slides, screenshots e prancha-resumo."""
from __future__ import annotations

import json
from pathlib import Path

CHECK_JS = r"""
(i) => {
  const sl = document.querySelectorAll('.slide')[i];
  const out = {overflow: [], fonte_pequena: [], contraste: [], colisao: [], titulo: []};
  const sr = sl.getBoundingClientRect();
  const lum = (c) => { const f = v => { v/=255; return v<=0.03928? v/12.92 : Math.pow((v+0.055)/1.055,2.4); }; return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2]); };
  const parse = (s) => { const m = s.match(/rgba?\(([^)]+)\)/); if(!m) return null; const p = m[1].split(',').map(x=>parseFloat(x)); return {c:[p[0],p[1],p[2]], a: p.length>3? p[3] : 1}; };
  const hex = (h) => { h=h.replace('#',''); return [parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16)]; };
  const bgOf = (el) => { for (let e=el; e && e!==document.documentElement; e=e.parentElement) {
      const db = e.getAttribute && e.getAttribute('data-bg'); if (db) return hex(db);
      const cs = getComputedStyle(e); if (cs.backgroundImage && cs.backgroundImage!=='none') return null;
      const p = parse(cs.backgroundColor); if (p && p.a>0.9) return p.c; }
    return [245,248,246]; };
  const ratio = (a,b) => { const l1=lum(a), l2=lum(b); return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05); };
  const footer = sl.querySelector('.ft'); const ftop = footer ? footer.getBoundingClientRect().top : 9999;
  const seen = new Set();
  const tw = document.createTreeWalker(sl, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = tw.nextNode())) {
    const t = n.textContent.trim(); if (!t) continue;
    const el = n.parentElement; if (!el || el.closest('.notes') || el.closest('canvas')) continue;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect(); if (r.width === 0 || r.height === 0) continue;
    const fs = parseFloat(cs.fontSize);
    if (fs < 17.9) out.fonte_pequena.push({txt: t.slice(0,40), px: fs});
    const col = parse(el instanceof SVGElement ? cs.fill : cs.color);
    const bg = bgOf(el);
    if (col && bg && !el.closest('.chart-ph')) {
      const cr = ratio(col.c, bg);
      const bold = parseInt(cs.fontWeight) >= 700;
      const need = (fs >= 24 || (fs >= 18.66 && bold)) ? 3 : 4.5;
      if (cr < need) out.contraste.push({txt: t.slice(0,40), cr: Math.round(cr*100)/100, need});
    }
    // fora do palco
    if (r.right > sr.right + 1 || r.left < sr.left - 1 || r.bottom > sr.bottom + 1 || r.top < sr.top - 1) out.overflow.push({txt: t.slice(0,40), onde: 'fora do palco'});
    // texto dentro do corpo encosta no rodapé
    if (!el.closest('.ft') && !el.closest('.cover') && r.bottom > ftop - 1 && el.closest('.body')) out.colisao.push({txt: t.slice(0,40), sobra: Math.round(r.bottom - ftop)});
  }
  // caixas com texto clipado/estourado
  sl.querySelectorAll('*').forEach(el => {
    if (el.closest('.notes') || el instanceof SVGElement || el.closest('svg')) return;
    const cs = getComputedStyle(el);
    if (el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0 && cs.display !== 'inline' && !el.matches('.ph')) out.overflow.push({el: el.className || el.tagName, w: el.scrollWidth - el.clientWidth});
    if (el.scrollHeight > el.clientHeight + 2 && el.clientHeight > 0 && cs.display !== 'inline' && cs.overflow !== 'visible') out.overflow.push({el: el.className || el.tagName, h: el.scrollHeight - el.clientHeight});
  });
  // blocos que se sobrepõem (filhos diretos posicionados do corpo)
  const kids = [...sl.querySelectorAll('.body > *')].map(e => e.getBoundingClientRect());
  for (let a = 0; a < kids.length; a++) for (let b = a + 1; b < kids.length; b++) {
    const A = kids[a], B = kids[b];
    const ox = Math.min(A.right, B.right) - Math.max(A.left, B.left), oy = Math.min(A.bottom, B.bottom) - Math.max(A.top, B.top);
    if (ox > 4 && oy > 4) out.colisao.push({blocos: [a, b], ox: Math.round(ox), oy: Math.round(oy)});
  }
  const h1 = sl.querySelector('.title'), sw = sl.querySelector('.sowhat');
  if (h1) { const lines = Math.round(h1.getBoundingClientRect().height / 60); if (lines > 2) out.titulo.push({titulo_linhas: lines}); }
  if (sw) { const lines = Math.round(sw.getBoundingClientRect().height / 36); if (lines > 3) out.titulo.push({sowhat_linhas: lines}); }
  const body = sl.querySelector('.body'); const hd = sl.querySelector('.hd');
  if (hd && body && hd.getBoundingClientRect().bottom > body.getBoundingClientRect().top + 2) out.colisao.push({cabecalho_invade_corpo: Math.round(hd.getBoundingClientRect().bottom - body.getBoundingClientRect().top)});
  out.phs = sl.querySelectorAll('.ph, .ph-t').length;
  return out;
}
"""


def run_qa(html_path: Path, outdir: Path, expected_slides: int) -> dict:
    from playwright.sync_api import sync_playwright
    outdir.mkdir(parents=True, exist_ok=True)
    for f in outdir.glob("slide_*.png"):
        f.unlink()
    rep = {"slides": 0, "esperado": expected_slides, "por_slide": {}, "ok": True}
    shots = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        ctx = b.new_context(viewport={"width": 1920, "height": 1080}, reduced_motion="reduce")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("request", lambda r: errs.append("REDE: " + r.url) if r.url.startswith("http") else None)
        pg.goto(html_path.as_uri() + "?qa")
        pg.wait_for_selector("body[data-ready='1']", timeout=30000)
        n = pg.evaluate("document.querySelectorAll('.slide').length")
        rep["slides"] = n
        rep["webgl"] = pg.evaluate("!document.documentElement.classList.contains('nowebgl')")
        for i in range(n):
            pg.evaluate(f"window.__go({i})")
            pg.wait_for_timeout(450 if i == 0 else 150)
            iss = pg.evaluate(CHECK_JS, i)
            rep["por_slide"][i] = iss
            p = outdir / f"slide_{i:02d}.png"
            pg.screenshot(path=str(p))
            shots.append(p)
        rep["erros_pagina"] = errs
        b.close()
    bad = 0
    for i, iss in rep["por_slide"].items():
        for k in ("overflow", "fonte_pequena", "contraste", "colisao", "titulo"):
            bad += len(iss[k])
    rep["problemas"] = bad
    rep["ok"] = bad == 0 and rep["slides"] == expected_slides and not rep["erros_pagina"]
    _sheet(shots, outdir / "prancha_resumo.png")
    (outdir / "qa_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return rep


def _sheet(shots: list[Path], out: Path, cols: int = 4, tw: int = 640):
    from PIL import Image, ImageDraw, ImageFont
    th = tw * 9 // 16
    rows = (len(shots) + cols - 1) // cols
    gap, cap = 24, 34
    W, H = cols * tw + (cols + 1) * gap, rows * (th + cap) + (rows + 1) * gap
    sheet = Image.new("RGB", (W, H), "#E9EEEB")
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(str(Path(__file__).parent / "fonts" / "Archivo-Bold.ttf"), 22)
    except Exception:
        f = ImageFont.load_default()
    for i, p in enumerate(shots):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = gap + (i % cols) * (tw + gap), gap + (i // cols) * (th + cap + gap)
        sheet.paste(im, (x, y + cap))
        d.rectangle([x - 1, y + cap - 1, x + tw, y + cap + th], outline="#9AA9A2", width=2)
        d.text((x, y + 4), f"{i}", fill="#0D1B2A", font=f)
    sheet.save(out)


def summarize(rep: dict) -> str:
    lines = [f"slides: {rep['slides']} (esperado {rep['esperado']}) · WebGL na capa: {rep.get('webgl')} · problemas: {rep['problemas']}"]
    for i, iss in rep["por_slide"].items():
        for k in ("overflow", "fonte_pequena", "contraste", "colisao", "titulo"):
            if iss[k]:
                lines.append(f"  slide {i} · {k}: {json.dumps(iss[k][:4], ensure_ascii=False)}{' …' if len(iss[k]) > 4 else ''}")
    if rep["erros_pagina"]:
        lines.append(f"  erros de página/rede: {rep['erros_pagina'][:5]}")
    return "\n".join(lines)
