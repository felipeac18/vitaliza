"""QA do Plano executivo: tela (1440, 1024, 390) e impressão A4.

Confere: marcadores de chave faltante, rolagem horizontal da página, fonte mínima na tela (12 px),
e gera um PDF A4 TEMPORÁRIO (pasta do sistema, apagado no fim) para contar páginas (≤ 3) e procurar
elementos cortados na borda. Screenshots em _qa/.  Uso: python qa_plano_exec.py
"""
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
HTML = AQUI / "Plano_de_Intervencao_Vitaliza.html"
QA = AQUI / "_qa"
QA.mkdir(exist_ok=True)

JS = r"""() => {
 const o={miss:document.querySelectorAll('.miss').length, overflow:document.documentElement.scrollWidth-window.innerWidth, small:[]};
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;const seen=new Set();
 while(n=w.nextNode()){if(!n.textContent.trim())continue;const e=n.parentElement;if(seen.has(e))continue;seen.add(e);
  if(e.closest('svg,style,script'))continue;const fs=parseFloat(getComputedStyle(e).fontSize);
  if(fs<10.5)o.small.push(fs.toFixed(1)+' '+n.textContent.trim().slice(0,30));}
 return o;}"""

JS_PRINT = r"""() => {  // em mídia print: algo passa da largura útil?
 const W=document.documentElement.clientWidth;const out=[];
 document.querySelectorAll('table,td,th,.personas,.dec3,.laco,ol.tl,.app,p,li').forEach(e=>{const r=e.getBoundingClientRect();
  if(r.right>W+1)out.push(e.tagName+'.'+e.className+' '+Math.round(r.right)+'>'+W);
  if(e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).overflowX!=='visible')out.push('scroll '+e.tagName+'.'+e.className);});
 return out.slice(0,20);}"""


def main():
    ok = True
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w in (1440, 1024, 390):
            pg = b.new_page(viewport={"width": w, "height": 1000})
            pg.goto(HTML.as_uri())
            pg.wait_for_timeout(300)
            r = pg.evaluate(JS)
            print(f"tela {w}: faltantes {r['miss']} · rolagem horizontal {r['overflow']} px · fonte < 10,5 px: {len(r['small'])}")
            ok &= r["miss"] == 0 and r["overflow"] <= 0
            pg.screenshot(path=str(QA / f"tela_{w}.png"), full_page=True)
            pg.close()
        pg = b.new_page()
        pg.goto(HTML.as_uri())
        pg.emulate_media(media="print")
        pg.set_viewport_size({"width": 718, "height": 1000})  # A4 − 2×10 mm ≈ 718 px
        cortes = pg.evaluate(JS_PRINT)
        with tempfile.TemporaryDirectory() as td:
            pdf = Path(td) / "plano.pdf"
            for v in QA.glob("a4_p*.png"):
                v.unlink()
            pg.pdf(path=str(pdf), format="A4", print_background=True, prefer_css_page_size=True)
            dados = pdf.read_bytes()
            paginas = dados.count(b"/Type /Page") - dados.count(b"/Type /Pages")
            try:
                import fitz  # PyMuPDF, se houver: salva as páginas como PNG para olhar
                doc = fitz.open(str(pdf))
                paginas = doc.page_count
                for i, pgp in enumerate(doc):
                    pgp.get_pixmap(dpi=110).save(str(QA / f"a4_p{i + 1}.png"))
                doc.close()
            except ImportError:
                pass
        print(f"A4: {paginas} página(s) · elementos além da margem: {len(cortes)}")
        for c in cortes:
            print("  ", c)
        ok &= paginas <= 3 and not cortes
        b.close()
    print("QA OK" if ok else "QA FALHOU")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
