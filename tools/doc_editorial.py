"""Template editorial "Papel e Rota" para as páginas de documentação (model card, LEIA-ME, índice dos notebooks).

Tokens e tipografia de palco/estilo/SISTEMA.md: papel #F5F8F6, tinta #0D1B2A, verde #00C389 (texto #007653), Sol #FFC83D
(um marca-texto por página), coral #FF5A47; Archivo + JetBrains Mono embutidas em base64; sem caixas, fio de 2 px no topo
de cada bloco. Tudo autocontido (abre offline) e sem rolagem horizontal da página em 390 px (tabelas rolam dentro de
um contêiner).

Uso: pagina_md(md_texto, titulo, topo, kpis=None) -> html;  pagina(corpo_html, ...) para HTML já pronto.
"""
from __future__ import annotations

import base64
import html as _html
import re
from pathlib import Path

import markdown

REPO = Path(__file__).resolve().parents[1]
FONTES = REPO / "assets" / "fonts" / "static"
LOGO = REPO / "reports" / "s10" / "vendor" / "vitaliza-lockup-color.svg"


def _b64(nome: str) -> str:
    return base64.b64encode((FONTES / nome).read_bytes()).decode()


def fontes_css(pesos: tuple[str, ...] = ("Regular", "SemiBold", "Bold", "ExtraBold")) -> str:
    peso = {"Regular": 400, "SemiBold": 600, "Bold": 700, "ExtraBold": 800}
    out = [f'@font-face{{font-family:Archivo;src:url(data:font/ttf;base64,{_b64(f"Archivo-{p}.ttf")}) format("truetype");'
           f"font-weight:{peso[p]};font-style:normal;font-display:swap}}" for p in pesos]
    out.append(f'@font-face{{font-family:"JetBrains Mono";src:url(data:font/ttf;base64,{_b64("JetBrainsMono-Regular.ttf")}) '
               'format("truetype");font-weight:400;font-display:swap}')
    return "\n".join(out)


def logo_svg() -> str:
    svg = LOGO.read_text(encoding="utf-8")
    return re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)


CSS_BASE = """
:root{--fundo:#F5F8F6;--elevado:#FFFFFF;--tinta:#0D1B2A;--sec:#4A5A68;--fio:#DCE3DF;--fio-forte:#C5CEC9;
--verde:#00C389;--verde-txt:#007653;--verde-suave:#D6F6E9;--sol:#FFC83D;--sol-suave:#FFF1C9;--coral:#FF5A47;--coral-txt:#C43B15;
--sans:Archivo,"Helvetica Neue",Helvetica,Arial,"Segoe UI",system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,Consolas,monospace}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:72px}
body{margin:0;background:var(--fundo);color:var(--tinta);font:400 17px/1.62 var(--sans);-webkit-text-size-adjust:100%;overflow-wrap:break-word}
a{color:var(--verde-txt);text-underline-offset:3px}
a:focus-visible,summary:focus-visible{outline:3px solid var(--sol);outline-offset:2px}
.folio{position:sticky;top:0;z-index:20;background:var(--fundo);border-bottom:1px solid var(--fio)}
.folio .in{max-width:1320px;margin:0 auto;padding:12px 24px;display:flex;align-items:center;gap:20px;font:400 12.5px/1 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--sec)}
.folio svg{height:24px;width:auto;flex:none}
.folio .ctx{margin-left:auto;text-align:right}
.wrap{max-width:1320px;margin:0 auto;padding:0 24px;display:grid;grid-template-columns:236px minmax(0,1fr);gap:56px}
.sem-toc .wrap{grid-template-columns:minmax(0,1fr)}
nav.toc{position:sticky;top:64px;align-self:start;padding:40px 0;max-height:calc(100vh - 64px);overflow:auto;font:400 13.5px/1.35 var(--sans)}
nav.toc summary{font:400 12px/1 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--sec);cursor:pointer;list-style:none;margin-bottom:14px}
nav.toc summary::-webkit-details-marker{display:none}
nav.toc ol{list-style:none;margin:0;padding:0;border-top:2px solid var(--tinta)}
nav.toc li{border-bottom:1px solid var(--fio)}
nav.toc a{display:flex;gap:10px;padding:8px 0;text-decoration:none;color:var(--tinta)}
nav.toc a:hover{color:var(--verde-txt)}
nav.toc a.on{color:var(--verde-txt);font-weight:700}
nav.toc .n{font:400 12px/1.6 var(--mono);color:var(--sec);min-width:1.6em}
main{padding:56px 0 120px;min-width:0;max-width:820px}
.olho{font:400 12.5px/1 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--verde-txt);display:flex;align-items:center;gap:12px;margin:0 0 20px}
.olho:before{content:"";width:32px;height:2px;background:var(--verde)}
h1{font:800 clamp(34px,5.4vw,56px)/1.02 var(--sans);letter-spacing:-.035em;margin:0 0 22px}
h2{font:800 clamp(24px,3.2vw,32px)/1.12 var(--sans);letter-spacing:-.025em;margin:68px 0 18px;padding-top:18px;border-top:2px solid var(--tinta);display:flex;gap:16px;align-items:baseline}
h2 .n{font:800 clamp(30px,4vw,44px)/1 var(--sans);letter-spacing:-.03em;color:var(--verde-txt);font-variant-numeric:tabular-nums;min-width:1.2em}
h3{font:700 18px/1.3 var(--sans);margin:32px 0 8px}
p{margin:0 0 14px}
ul,ol{padding-left:1.25em;margin:0 0 16px}
li{margin:0 0 6px}
li::marker{color:var(--verde-txt)}
strong{font-weight:700}
.lead{font-size:18px;line-height:1.55;color:var(--sec)}
.lead strong{color:var(--tinta)}
blockquote{margin:22px 0;padding:14px 20px;background:var(--elevado);border-left:4px solid var(--verde);box-shadow:0 1px 2px #0D1B2A14,0 4px 12px #0D1B2A0F}
blockquote p:last-child{margin:0}
code{font:400 .86em/1.4 var(--mono);background:#E9EFEC;padding:.08em .35em;border-radius:4px;overflow-wrap:anywhere}
pre{background:var(--elevado);border:1px solid var(--fio);padding:14px 16px;overflow-x:auto;border-radius:6px;font-size:13.5px}
pre code{background:none;padding:0;overflow-wrap:normal}
.tw{overflow-x:auto;margin:20px 0;-webkit-overflow-scrolling:touch;border-top:2px solid var(--tinta)}
table{border-collapse:collapse;width:100%;font-size:14.5px;font-variant-numeric:tabular-nums}
th{font:400 11.5px/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--sec);text-align:left;padding:10px 12px 8px;border-bottom:1px solid var(--fio-forte);vertical-align:bottom}
td{padding:9px 12px;border-bottom:1px solid var(--fio);vertical-align:top}
tbody tr:hover td{background:#EDF3F0}
td strong{font-weight:800}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:0;margin:34px 0 8px;border-top:2px solid var(--tinta)}
.kpi{padding:16px 18px 14px 0;border-bottom:1px solid var(--fio)}
.kpi .v{white-space:nowrap;font:800 clamp(34px,4.4vw,48px)/1 var(--sans);letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.kpi .v mark{background:var(--sol);padding:0 .12em;border-radius:6px}
.kpi .t{font:400 11.5px/1.35 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--sec);margin-top:8px}
.kpi .ic{font:400 12.5px/1.3 var(--mono);color:var(--sec);margin-top:2px}
footer{margin-top:80px;padding-top:14px;border-top:1px solid var(--fio);font:400 12px/1.5 var(--mono);letter-spacing:.06em;color:var(--sec);text-transform:uppercase}
@media (max-width:960px){
 .wrap{grid-template-columns:minmax(0,1fr);gap:0;padding:0 16px}
 nav.toc{position:static;padding:20px 0 0;max-height:none}
 main{padding-top:28px}
 .folio .in{padding:10px 16px;gap:12px}.folio .ctx{display:none}
 h2{margin-top:52px}
 body{font-size:16.5px}
}
@media (max-width:640px){
 .tw table{min-width:600px;font-size:14px}
 .tw{background:linear-gradient(90deg,var(--fundo) 30%,rgba(245,248,246,0)) left/36px 100% no-repeat local,linear-gradient(270deg,var(--fundo) 30%,rgba(245,248,246,0)) right/36px 100% no-repeat local,radial-gradient(farthest-side at 0 50%,rgba(13,27,42,.22),transparent) left/14px 100% no-repeat scroll,radial-gradient(farthest-side at 100% 50%,rgba(13,27,42,.22),transparent) right/14px 100% no-repeat scroll}
 tbody tr:hover td{background:transparent}
}
@media print{.folio,nav.toc{display:none}.wrap{display:block}}
"""

JS = """
(function(){
 var d=document.querySelector('nav.toc details');
 if(d&&window.matchMedia('(min-width:961px)').matches)d.open=true;
 var links=[].slice.call(document.querySelectorAll('nav.toc a'));
 var alvos=links.map(function(a){return document.getElementById(a.getAttribute('href').slice(1))});
 function marca(){var y=window.scrollY+110,at=0;alvos.forEach(function(e,i){if(e&&e.offsetTop<=y)at=i});
  links.forEach(function(a,i){a.classList.toggle('on',i===at)})}
 if(links.length){window.addEventListener('scroll',marca,{passive:true});marca()}
})();
"""


def _h2_com_numero(corpo: str) -> str:
    """<h2 id="x">3. Título</h2> → número grande + título."""
    return re.sub(r'<h2 id="([^"]+)">(\d+)\.\s*(.*?)</h2>', r'<h2 id="\1"><span class="n">\2</span><span>\3</span></h2>', corpo, flags=re.S)


def _tabelas(corpo: str) -> str:
    return re.sub(r"<table>(.*?)</table>", r'<div class="tw" tabindex="0"><table>\1</table></div>', corpo, flags=re.S)


def _toc(tokens: list[dict]) -> str:
    itens = []
    for t in tokens:
        for h in ([t] if t["level"] == 2 else [c for c in t.get("children", []) if c["level"] == 2]):
            m = re.match(r"(\d+)\.\s*(.*)", h["name"])
            n, nome = (m.group(1), m.group(2)) if m else ("·", h["name"])
            itens.append(f'<li><a href="#{h["id"]}"><span class="n">{n}</span><span>{_html.escape(nome)}</span></a></li>')
    if len(itens) < 3:
        return ""
    return f'<nav class="toc" aria-label="Sumário"><details><summary>Sumário</summary><ol>{"".join(itens)}</ol></details></nav>'


def _kpis(kpis: list[dict] | None) -> str:
    if not kpis:
        return ""
    cel = []
    for i, k in enumerate(kpis):
        v = f"<mark>{k['v']}</mark>" if i == 0 else k["v"]
        ic = f'<div class="ic">{k["ic"]}</div>' if k.get("ic") else ""
        cel.append(f'<div class="kpi"><div class="v">{v}</div><div class="t">{k["t"]}</div>{ic}</div>')
    return f'<div class="kpis">{"".join(cel)}</div>'


def pagina(corpo: str, titulo: str, topo: str, secao: str = "", toc: str = "", kpis: list[dict] | None = None,
           olho: str = "", rodape: str = "") -> str:
    classe = "" if toc else "sem-toc"
    kp = _kpis(kpis)
    # o KPI fica logo depois do lead (primeiro parágrafo depois do h1); se não houver, depois do h1
    if kp:
        corpo, n = re.subn(r"(</h1>\s*(?:<p[^>]*>.*?</p>\s*){1,3})", lambda m: m.group(1) + kp, corpo, count=1, flags=re.S)
        if not n:
            corpo = kp + corpo
    corpo = corpo.replace("<h1", f'<div class="olho">{_html.escape(olho or topo)}</div><h1', 1)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{_html.escape(titulo)}</title>
<style>{fontes_css()}{CSS_BASE}</style></head><body class="{classe}">
<header class="folio"><div class="in">{logo_svg()}<span>{_html.escape(secao or "Documentação")}</span><span class="ctx">{_html.escape(topo)}</span></div></header>
<div class="wrap">{toc}<main>{corpo}<footer>{_html.escape(rodape or "Grupo 12 · MBA em IA e Dados · Inteli · S10")}</footer></main></div>
<script>{JS}</script></body></html>"""


def pagina_md(texto: str, titulo: str, topo: str, secao: str = "", kpis: list[dict] | None = None, olho: str = "",
              rodape: str = "") -> str:
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists", "attr_list"])
    corpo = md.convert(texto)
    toc = _toc(md.toc_tokens)
    corpo = _tabelas(_h2_com_numero(corpo))
    # o primeiro parágrafo depois do h1 vira lead
    corpo = re.sub(r"(</h1>\s*)<p>", r'\1<p class="lead">', corpo, count=1)
    return pagina(corpo, titulo, topo, secao, toc, kpis, olho, rodape)
