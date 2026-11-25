"""QA do Plano (Direção A): Playwright em 1440, 1280, 1024 e 390 px. Confere overflow horizontal, piso de fonte
(texto 14 px; SVG renderizado 12,5 px), contraste, elementos que vazam da seção, rótulos de SVG sobrepostos ou fora do
viewBox e marcadores de chave faltante. Screenshots por seção a 1440 e amostras a 1024 e 390 em _qa/."""
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
HTML = AQUI / "Plano_de_Intervencao_Vitaliza.html"
QA = AQUI / "_qa"
QA.mkdir(exist_ok=True)

JS_CHECK = r"""
() => {
  const out = {overflowDoc: document.documentElement.scrollWidth - window.innerWidth, small: [], contrast: [], overflow: [], overlaps: [], miss: document.querySelectorAll('.miss').length};
  function lum(c){const m=c.match(/[\d.]+/g).map(Number);const a=m.slice(0,3).map(v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)});return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2];}
  function bg(el){while(el){const c=getComputedStyle(el).backgroundColor;const m=c.match(/[\d.]+/g);if(m&&(m.length<4||+m[3]>0.5))return c;el=el.parentElement;}return 'rgb(245,248,246)';}
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;const seen=new Set();
  while(n=walker.nextNode()){
    if(!n.textContent.trim())continue;const el=n.parentElement;if(seen.has(el))continue;seen.add(el);
    if(el.closest('svg')||el.closest('script')||el.closest('style'))continue;
    const cs=getComputedStyle(el);if(cs.display==='none'||cs.visibility==='hidden')continue;
    const r0=el.getBoundingClientRect();if(r0.width===0)continue;
    const fs=parseFloat(cs.fontSize);
    const mono=cs.fontFamily.indexOf('JetBrains')>=0;
    if(fs<12.5||(fs<14&&!mono))out.small.push(fs.toFixed(1)+'px · '+el.tagName+'.'+el.className+' · '+n.textContent.trim().slice(0,40));
    const r=lum(cs.color),b=lum(bg(el));const ratio=(Math.max(r,b)+0.05)/(Math.min(r,b)+0.05);
    if(ratio<4.5)out.contrast.push(ratio.toFixed(2)+' · '+n.textContent.trim().slice(0,40));
  }
  const W=document.documentElement.clientWidth;
  document.querySelectorAll('main *').forEach(e=>{if(e.closest('svg')||e.closest('.sv')||e.closest('table.t')||e.closest('pre'))return;const r=e.getBoundingClientRect();if(r.width>0&&(r.right>W+1||r.left<-1))out.overflow.push(e.tagName+'.'+e.className+' · '+Math.round(r.right-W));});
  document.querySelectorAll('svg').forEach((svg,si)=>{
    if(!svg.viewBox||!svg.viewBox.baseVal||!svg.viewBox.baseVal.width)return;
    const S=svg.getBoundingClientRect();if(S.width===0)return;
    const f=svg.closest('figure');const id=f?f.id:(svg.closest('header')?'capa':'svg'+si);
    const ts=[...svg.querySelectorAll('text')].filter(t=>t.textContent.trim()&&getComputedStyle(t).opacity!=='0').map(t=>({t:t.textContent.trim().slice(0,28),r:t.getBoundingClientRect(),el:t}));
    const esc=S.width/svg.viewBox.baseVal.width;
    ts.forEach(a=>{if(a.r.right>S.right+2||a.r.left<S.left-2||a.r.top<S.top-4||a.r.bottom>S.bottom+4)out.overlaps.push(id+' · FORA DO SVG · '+a.t);
      const fs=parseFloat(getComputedStyle(a.el).fontSize)*esc;if(fs<12.5)out.small.push('SVG '+id+' '+fs.toFixed(1)+'px · '+a.t);});
    for(let i=0;i<ts.length;i++)for(let j=i+1;j<ts.length;j++){const a=ts[i].r,b=ts[j].r;
      const ox=Math.min(a.right,b.right)-Math.max(a.left,b.left),oy=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);
      if(ox>2&&oy>3)out.overlaps.push(id+' · "'+ts[i].t+'" × "'+ts[j].t+'"');}
  });
  return out;
}
"""

relatorio = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in [(1440, 900), (1280, 800), (1024, 768), (390, 844)]:
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        pg.goto(HTML.as_uri() + "#estatico")
        pg.wait_for_timeout(3500)
        res = pg.evaluate(JS_CHECK)
        alt = pg.evaluate("document.documentElement.scrollHeight")
        palavras = pg.evaluate("document.querySelector('main').innerText.split(/\\s+/).length")
        relatorio += [f"== {w} px · altura {alt} px = {alt / h:.1f} telas · {palavras} palavras",
                      f"overflow horizontal: {res['overflowDoc']} px · chaves faltantes: {res['miss']}",
                      f"textos abaixo do piso: {len(res['small'])}", *res["small"][:25],
                      f"contraste < 4,5: {len(res['contrast'])}", *res["contrast"][:15],
                      f"vazam da página: {len(res['overflow'])}", *res["overflow"][:15],
                      f"rótulos SVG sobrepostos/fora: {len(res['overlaps'])}", *res["overlaps"][:40]]
        pg.add_style_tag(content=".topo{position:static!important}")
        if w == 1440:
            ids = pg.evaluate("() => [...document.querySelectorAll('.capa,.sec')].map(e=>e.id)")
            for i, sid in enumerate(ids):   # recorte com a página inteira na largura: as margens aparecem na captura
                bb = pg.locator(f"#{sid}").bounding_box()
                y = pg.evaluate("window.scrollY")
                pg.screenshot(path=str(QA / f"{i:02d}_{sid}.png"), full_page=True, clip={"x": 0, "y": bb["y"] + y, "width": w, "height": bb["height"]})
        if w in (1024, 390):
            for sid in ("capa", "s2", "s3", "s5"):
                bb = pg.locator(f"#{sid}").bounding_box()
                y = pg.evaluate("window.scrollY")
                pg.screenshot(path=str(QA / f"w{w}_{sid}.png"), full_page=True, clip={"x": 0, "y": bb["y"] + y, "width": w, "height": bb["height"]})
        pg.close()
    b.close()
(QA / "qa_report.txt").write_text("\n".join(relatorio), encoding="utf-8")
print("\n".join(relatorio))
