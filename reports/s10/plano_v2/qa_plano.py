"""QA visual do Plano: Playwright a 1440 px, screenshot por seção, overflow, piso de fonte, contraste,
sobreposição de rótulos em SVG e marcadores de chave faltante. Saída em _qa/."""
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
HTML = AQUI / "Plano_de_Intervencao_Vitaliza.html"
QA = AQUI / "_qa"
QA.mkdir(exist_ok=True)

JS_CHECK = r"""
() => {
  const out = {overflowDoc: document.documentElement.scrollWidth - window.innerWidth, small: [], bodySmall: [], overflow: [], contrast: [], overlaps: [], miss: document.querySelectorAll('.miss').length};
  function lum(c){const m=c.match(/[\d.]+/g).map(Number);const a=m.slice(0,3).map(v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)});return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2];}
  function bg(el){while(el){const c=getComputedStyle(el).backgroundColor;const m=c.match(/[\d.]+/g);if(m&&(m.length<4||+m[3]>0.5))return c;el=el.parentElement;}return 'rgb(255,255,255)';}
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;const seen=new Set();
  while(n=walker.nextNode()){
    if(!n.textContent.trim())continue;const el=n.parentElement;if(seen.has(el))continue;seen.add(el);
    if(el.closest('svg')||el.closest('.toc')||el.closest('script')||el.closest('style'))continue;
    const cs=getComputedStyle(el);if(cs.display==='none'||cs.visibility==='hidden')continue;
    const fs=parseFloat(cs.fontSize);
    if(fs<14)out.small.push(fs+'px · '+el.tagName+'.'+el.className+' · '+n.textContent.trim().slice(0,50));
    if(el.closest('p')&&!el.closest('.note,.src,.cv-ver,.ts,.tl,.card,.opt,.leg2,.legend,.cm,.mail,.fig,.gloss,.box,.quote')&&fs<16)out.bodySmall.push(fs+'px · '+n.textContent.trim().slice(0,50));
    const r=lum(cs.color),b=lum(bg(el));const ratio=(Math.max(r,b)+0.05)/(Math.min(r,b)+0.05);
    if(ratio<4.5&&!el.closest('.cover'))out.contrast.push(ratio.toFixed(2)+' · '+n.textContent.trim().slice(0,40));
  }
  document.querySelectorAll('.sheet,.cover').forEach(s=>{const R=s.getBoundingClientRect();
    s.querySelectorAll('*').forEach(e=>{const r=e.getBoundingClientRect();if(r.width>0&&(r.right>R.right+1||r.left<R.left-1))out.overflow.push((s.id||'?')+' · '+e.tagName+'.'+(e.className.baseVal!==undefined?e.className.baseVal:e.className)+' · '+Math.round(r.right-R.right));});});
  document.querySelectorAll('svg').forEach((svg,si)=>{const ts=[...svg.querySelectorAll('text')].filter(t=>t.textContent.trim()).map(t=>({t:t.textContent.trim().slice(0,30),r:t.getBoundingClientRect()}));
    const f=svg.closest('figure');const id=f?f.id:'svg'+si;
    const S=svg.getBoundingClientRect();
    ts.forEach(a=>{if(a.r.right>S.right+2||a.r.left<S.left-2)out.overlaps.push(id+' · FORA DO SVG · '+a.t);
      const sz=parseFloat(getComputedStyle(svg.querySelector('text')).fontSize);});
    for(let i=0;i<ts.length;i++)for(let j=i+1;j<ts.length;j++){const a=ts[i].r,b=ts[j].r;
      const ox=Math.min(a.right,b.right)-Math.max(a.left,b.left),oy=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);
      if(ox>2&&oy>3)out.overlaps.push(id+' · "'+ts[i].t+'" × "'+ts[j].t+'"');}
    // piso de fonte renderizado no SVG
    svg.querySelectorAll('text').forEach(t=>{const h=t.getBoundingClientRect().height;const fs=parseFloat(getComputedStyle(t).fontSize)*(S.width/svg.viewBox.baseVal.width);if(fs<13.5)out.small.push('SVG '+id+' '+fs.toFixed(1)+'px · '+t.textContent.trim().slice(0,30));});
  });
  return out;
}
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    pg.goto(HTML.as_uri() + "#estatico")
    pg.wait_for_timeout(4500)
    res = pg.evaluate(JS_CHECK)
    ids = pg.evaluate("() => [...document.querySelectorAll('.cover,.sheet')].map(e=>e.id)")
    for i, sid in enumerate(ids):
        el = pg.locator(f"#{sid}")
        el.screenshot(path=str(QA / f"{i:02d}_{sid}.png"))
    pg.screenshot(path=str(QA / "viewport_topo.png"))
    total_h = pg.evaluate("document.documentElement.scrollHeight")
    pg.set_viewport_size({"width": 1280, "height": 800})
    pg.wait_for_timeout(400)
    h1280 = pg.evaluate("document.documentElement.scrollHeight")
    palavras = pg.evaluate("document.querySelector('main').innerText.split(/\s+/).length")
    # tela estreita (overflow horizontal)
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.wait_for_timeout(400)
    narrow = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    pg.screenshot(path=str(QA / "mobile_topo.png"))
    b.close()

linhas = [f"altura total a 1440 px: {total_h} px · a 1280×800: {h1280} px = {h1280 / 800:.1f} telas · {palavras} palavras",
          f"overflow horizontal do documento (1440): {res['overflowDoc']} px · (390): {narrow} px",
          f"marcadores de chave faltante: {res['miss']}",
          f"textos < 14 px: {len(res['small'])}", *res["small"][:40],
          f"parágrafos de corpo < 16 px: {len(res['bodySmall'])}", *res["bodySmall"][:20],
          f"contraste < 4,5: {len(res['contrast'])}", *res["contrast"][:30],
          f"elementos que vazam da folha: {len(res['overflow'])}", *res["overflow"][:30],
          f"rótulos SVG sobrepostos/fora: {len(res['overlaps'])}", *res["overlaps"][:60]]
(QA / "qa_report.txt").write_text("\n".join(linhas), encoding="utf-8")
print("\n".join(linhas))
