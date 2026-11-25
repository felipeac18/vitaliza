"""QA automático do Board Deck (estilo/SISTEMA.md §7). Todos os passos, em 1920, 1366 e 1280, mais o modo sem WebGL.
Checa: erros de console · chaves faltantes · fonte efetiva < 18 px no palco · contraste < 4,5 (3,0 em texto grande) ·
texto fora do palco ou cortado por um recorte · sobreposição de caixas de texto · texto sob o HUD · mapa e notas.
  python estilo/deck/qa.py [board|tec] [--rapido]
     board -> deck/qa_report.json, deck/QA.md, deck/prancha_board*.png, deck/mapa_*.png
     tec   -> deck/qa_report_tec.json, deck/QA_tec.md, deck/prancha_tec*.png, deck/mapa_tec_*.png"""
import io, json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
ALVO = next((a for a in sys.argv[1:] if a in ("board", "tec")), "board")
DECK = AQUI.parents[1] / "saida" / ("Vitaliza_Board_Deck.html" if ALVO == "board" else "Vitaliza_Apresentacao_Tecnologia.html")
SUF = "" if ALVO == "board" else "_tec"
ARGS = ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--force-color-profile=srgb"]
SEEK = "(T)=>new Promise(r=>{DECK.seek(T); requestAnimationFrame(()=>requestAnimationFrame(r));})"

CHECA = r"""
() => {
  const palco = document.getElementById('palco'), pr = palco.getBoundingClientRect(), k = pr.width / 1920, res = {fonte: [], contraste: [], fora: [], cortado: [], sobrepoe: [], hud: [], ponto: [], faltas: 0};
  const lum = c => { const m = (c || '').match(/[\d.]+/g); if (!m) return null; const [r, g, b] = m.slice(0, 3).map(x => { x = +x / 255; return x <= .03928 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4); }); return .2126 * r + .7152 * g + .0722 * b; };
  const hex = h => { const n = parseInt(h.slice(1), 16); return `rgb(${n >> 16},${(n >> 8) & 255},${n & 255})`; };
  const fundo = el => { for (let e = el; e && e !== document.body; e = e.parentElement) { if (e.dataset && e.dataset.fundo) return hex(e.dataset.fundo); const bg = getComputedStyle(e).backgroundColor; if (bg && !/rgba\([^)]*,\s*0\)$/.test(bg) && bg !== 'transparent') return bg; } return 'rgb(245,248,246)'; };
  const visivel = el => { for (let e = el; e && e !== palco; e = e.parentElement) { const s = getComputedStyle(e); if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity < .35) return false; } return true; };
  const bloco = el => { let e = el; while (e && e !== palco && /^inline/.test(getComputedStyle(e).display) && !(e instanceof SVGElement && e.tagName === 'text')) e = e.parentElement; if (e instanceof SVGElement) { const t = e.closest('text'); if (t) e = t; } const h = e && e.closest && e.closest('h1'); return h || e; };
  const sec = [...document.querySelectorAll('section.slide')].filter(s => getComputedStyle(s).visibility !== 'hidden' && +getComputedStyle(s).getPropertyValue('--sai') < .5 && +(getComputedStyle(s).getPropertyValue('--ent') || 1) > .5);
  const linhas = [], hud = document.getElementById('hud').getBoundingClientRect();
  for (const s of sec) {
    res.faltas += s.querySelectorAll('.falta').length;
    const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) {
      const t = w.currentNode, txt = t.textContent.trim(); if (!txt) continue;
      const el = t.parentElement; if (!el || el.closest('aside.notas,script,style') || !visivel(el)) continue;
      const cs = getComputedStyle(el), fs = parseFloat(cs.fontSize), emSvg = !!el.closest('svg');
      let fsPalco = fs; if (emSvg) { const sv = el.closest('svg'), vb = sv.viewBox && sv.viewBox.baseVal; fsPalco = vb && vb.width ? fs * (sv.getBoundingClientRect().width / k) / vb.width : fs; }
      const rot = txt.slice(0, 34);
      if (fsPalco < 17.9) res.fonte.push([rot, +fsPalco.toFixed(1)]);
      const cor = emSvg ? (cs.fill && cs.fill !== 'none' ? cs.fill : cs.color) : cs.color, l1 = lum(cor), l2 = lum(fundo(el));
      if (l1 != null && l2 != null) { const cr = (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05), grande = fsPalco >= 24 || (fsPalco >= 18.6 && +cs.fontWeight >= 700); if (cr < (grande ? 3 : 4.5)) res.contraste.push([rot, +cr.toFixed(2), Math.round(fsPalco)]); }
      const rg = document.createRange(); rg.selectNodeContents(t); const b = bloco(el);
      const bruto = t.textContent; for (let i = bruto.indexOf('·'); i >= 0; i = bruto.indexOf('·', i + 1)) { let j = i + 1; while (j < bruto.length && /\s/.test(bruto[j])) j++; if (j >= bruto.length) continue; const a = document.createRange(); a.setStart(t, i); a.setEnd(t, i + 1); const c = document.createRange(); c.setStart(t, j); c.setEnd(t, j + 1); const ra = a.getBoundingClientRect(), rc = c.getBoundingClientRect(); if (rc.top > ra.top + ra.height * .5) res.ponto.push([rot]); }
      if (/R\$\s*$/.test(bruto.trimEnd() === bruto ? '' : bruto) || /R\$ \d/.test(bruto)) res.ponto.push(['R$ separável: ' + rot]);
      for (const r of rg.getClientRects()) {
        if (r.width < 2 || r.height < 2) continue;
        if (r.left < pr.left - 2 || r.right > pr.right + 2 || r.top < pr.top - 2 || r.bottom > pr.bottom + 2) res.fora.push([rot, Math.round((r.left - pr.left) / k), Math.round((r.top - pr.top) / k)]);
        for (let e = el; e && e !== palco; e = e.parentElement) { const o = getComputedStyle(e); if (/(hidden|clip)/.test(o.overflow + o.overflowX + o.overflowY) && !e.classList.contains('slide') && !e.classList.contains('linha')) { const c = e.getBoundingClientRect(); if (r.left < c.left - 3 || r.right > c.right + 3 || r.top < c.top - 3 || r.bottom > c.bottom + 3) { res.cortado.push([rot, e.className.toString().slice(0, 20)]); break; } } }
        if (!(r.right < hud.left || r.left > hud.right || r.bottom < hud.top || r.top > hud.bottom)) res.hud.push([rot]);
        linhas.push({r, b, rot});
      }
    }
  }
  for (let i = 0; i < linhas.length; i++) for (let j = i + 1; j < linhas.length; j++) {
    const a = linhas[i], c = linhas[j]; if (a.b === c.b || a.b.contains(c.b) || c.b.contains(a.b)) continue;
    const ix = Math.min(a.r.right, c.r.right) - Math.max(a.r.left, c.r.left), iy = Math.min(a.r.bottom, c.r.bottom) - Math.max(a.r.top, c.r.top);
    if (ix > 6 * k && iy > 6 * k && ix * iy > .12 * Math.min(a.r.width * a.r.height, c.r.width * c.r.height)) res.sobrepoe.push([a.rot, c.rot]);
  }
  for (const key of ['fonte', 'contraste', 'fora', 'cortado', 'sobrepoe', 'hud', 'ponto']) res[key] = [...new Set(res[key].map(x => JSON.stringify(x)))].map(x => JSON.parse(x));
  return res;
}"""

def prancha(imgs, saida, cols=4, w=480):
    h = round(w * 9 / 16); linhas = -(-len(imgs) // cols); P = Image.new("RGB", (cols * w, linhas * (h + 26)), (13, 27, 42)); d = ImageDraw.Draw(P)
    fn = ImageFont.truetype(str(AQUI.parents[2] / "assets" / "fonts" / "static" / "Archivo-SemiBold.ttf"), 15)
    for i, (rot, png) in enumerate(imgs):
        x, y = (i % cols) * w, (i // cols) * (h + 26); P.paste(Image.open(io.BytesIO(png)).convert("RGB").resize((w, h), Image.LANCZOS), (x, y + 26)); d.text((x + 8, y + 5), rot, fill=(255, 200, 61), font=fn)
    P.save(saida); return saida

rapido = "--rapido" in sys.argv
rel = {"execucoes": [], "resumo": {}}
with sync_playwright() as p:
    for W, sem in ((1920, False), (1366, False), (1280, False), (1920, True)):
        if rapido and (W != 1920 or sem): continue
        b = p.chromium.launch(headless=True, args=ARGS); pg = b.new_page(viewport={"width": W, "height": round(W * 9 / 16)}); erros = []
        pg.on("console", lambda m: erros.append(m.text[:160]) if m.type in ("error", "warning") else None); pg.on("pageerror", lambda e: erros.append("EXC " + str(e)[:160]))
        pg.goto(DECK.as_uri() + ("#semwebgl" if sem else "")); pg.wait_for_function("document.body.classList.contains('pronto')", timeout=40000); pg.evaluate("document.fonts.ready")
        if not pg.evaluate("!!(window.DECK && window.DECK.slides && window.DECK.seek)"): raise SystemExit(f"{DECK.name} não foi montado pelo motor Papel e Palco (window.DECK ausente): remonte com montar_deck.py")
        info = pg.evaluate("DECK.slides.map(s=>({id:s.id,rot:s.rotulo,T0:s.T0,T1:s.T1,ini:s.ini,passos:s.passos,notas:!!(s.notas&&s.notas.textContent.trim())}))")
        ex = {"largura": W, "sem_webgl": sem, "slides": {}, "extra": []}; imgs = []
        if sem and not pg.evaluate("document.body.classList.contains('sem-webgl')"): ex["extra"].append("modo sem WebGL não ativou")
        for s in info:
            for i, d in enumerate(s["passos"]):
                T = s["T0"] + s["ini"][i] + d - 1
                pg.evaluate(SEEK, T); pg.wait_for_timeout(60); pg.evaluate(SEEK, T)
                r = pg.evaluate(CHECA); achados = {k: v for k, v in r.items() if v}
                if achados: ex["slides"][f'{s["id"]}:p{i + 1}'] = achados
                if i == len(s["passos"]) - 1: imgs.append((s["rot"], pg.screenshot()))
            # notas e mapa
            pg.keyboard.press("n"); pg.wait_for_timeout(40)
            g = pg.evaluate("(()=>{const e=document.getElementById('notas'),c=getComputedStyle(e);return {vis:c.display!=='none',h:e.getBoundingClientRect().height/DECK.k,sw:e.scrollHeight>e.clientHeight+2}})()")
            if s["notas"] and (not g["vis"] or g["h"] > 0.225 * 1080 or g["sw"]): ex["extra"].append(f'{s["id"]}: gaveta de notas {g}')
            if not s["notas"] and g["vis"]: ex["extra"].append(f'{s["id"]}: caixa de notas vazia aberta')
            pg.keyboard.press("n")
        pg.keyboard.press("m"); pg.wait_for_timeout(80)
        m = pg.evaluate("(()=>{const p=document.getElementById('palco').getBoundingClientRect();const cs=[...document.querySelectorAll('.cartao-mapa')].map(c=>c.getBoundingClientRect());return {n:cs.length,fora:cs.filter(r=>r.bottom>p.bottom+1||r.right>p.right+1).length,corta:[...document.querySelectorAll('.cartao-mapa')].filter(c=>c.scrollHeight>c.clientHeight+2).length,opaco:getComputedStyle(document.getElementById('mapa')).backgroundColor}})()")
        if m["fora"] or m["corta"] or m["n"] != len(info): ex["extra"].append(f"mapa: {m}")
        if not sem and W in (1920, 1366): pg.screenshot(path=str(AQUI / f"mapa{SUF}_{W}.png"))
        pg.keyboard.press("Escape")
        # navegação por teclado (todos os passos acessíveis)
        pg.evaluate("DECK.capturando=false; DECK.T=0; DECK.alvo=DECK.stops[0]"); n = 0
        for _ in range(len(pg.evaluate("DECK.stops"))): pg.keyboard.press("ArrowRight"); n += 1
        if abs(pg.evaluate("DECK.alvo") - pg.evaluate("DECK.total")) > 1: ex["extra"].append("setas não chegam ao fim")
        ex["console"] = sorted(set(erros)); rel["execucoes"].append(ex)
        if not sem and W in (1920, 1366): prancha(imgs, AQUI / ((f"prancha{SUF or '_board'}.png") if W == 1920 else f"prancha{SUF or '_board'}_{W}.png"))
        if sem: prancha(imgs, AQUI / f"prancha{SUF or '_board'}_sem_webgl.png")
        b.close()
tot = 0; md = [f"# QA {'do Board Deck' if ALVO == 'board' else 'da Apresentação da Tecnologia'} (Papel e Palco)", ""]
for ex in rel["execucoes"]:
    cont = {k: sum(len(v.get(k, [])) if k != "faltas" else v.get(k, 0) for v in ex["slides"].values()) for k in ("fonte", "contraste", "fora", "cortado", "sobrepoe", "hud", "ponto", "faltas")}
    n = sum(cont.values()) + len(ex["console"]) + len(ex["extra"]); tot += n
    md.append(f"## {ex['largura']} px{' · sem WebGL' if ex['sem_webgl'] else ''}: {n} achado(s)")
    md.append(f"fonte < 18 px: {cont['fonte']} · contraste: {cont['contraste']} · fora do palco: {cont['fora']} · cortado: {cont['cortado']} · sobreposição: {cont['sobrepoe']} · sob o HUD: {cont['hud']} · '·' ou R$ solto no fim da linha: {cont['ponto']} · chaves faltantes: {cont['faltas']} · console: {len(ex['console'])} · outros: {len(ex['extra'])}")
    for sid, v in ex["slides"].items(): md.append(f"- `{sid}` " + " · ".join(f"{k}={json.dumps(x, ensure_ascii=False)[:230]}" for k, x in v.items()))
    for e in ex["console"]: md.append(f"- console: {e}")
    for e in ex["extra"]: md.append(f"- {e}")
    md.append("")
rel["resumo"]["total"] = tot
(AQUI / f"qa_report{SUF}.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8"); (AQUI / f"QA{SUF}.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md)[:6000]); print("TOTAL", tot)
