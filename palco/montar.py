"""Monta os decks em HTML autocontido (abre com duplo clique, offline; §7.2).

  python montar.py               -> saida/Board_Deck_Vitaliza.html e saida/Tecnologia_Vitaliza.html
  python montar.py --posters     -> idem + captura os pôsteres (repouso de cada slide) e remonta com eles embutidos
  python montar.py --deck board  -> só um deck
Antes: dados/montar_dados.py (re-rodável). Números: {{chave|formato}} nos parciais; faltante = âmbar visível e listado.
"""
import argparse, base64, io, json, re, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SUP = AQUI.parents[1]                      # Resolução\Suporte
THREE = SUP / "vendor_js" / "package" / "build" / "three.module.min.js"
FONTES = AQUI.parent / "assets" / "fonts" / "static"
LOGOS = SUP / "Marca Vitaliza" / "logos"
DADOS = AQUI / "dados"
SAIDA = AQUI / "saida"
NUCLEO = ["ease.js", "tl.js", "mundo.js", "pelotao.js", "solidos.js", "deck.js", "hud.js", "queda.js"]

DECKS = {
    "board": {"cfg": "board.json", "arquivo": "Vitaliza_Board_Deck.html"},
    "tec": {"cfg": "tecnologia.json", "arquivo": "Vitaliza_Apresentacao_Tecnologia.html"},
}

# ---------------------------------------------------------------- números
N = json.loads((DADOS / "numeros.json").read_text(encoding="utf-8"))
FORM = N.get("_formulas", {})
faltas, usadas = set(), set()


def br(v, d=0, sep=True):
    s = f"{abs(v):,.{d}f}" if sep else f"{abs(v):.{d}f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if v < 0 and float(s.replace(".", "").replace(",", ".")) != 0 else "") + s


def formatar(v, fmt):
    """devolve (texto, atributos de contagem)"""
    if isinstance(v, str) or fmt == "raw":
        return re.sub(r"[-−]0,0+(?![0-9])", lambda m: m.group(0)[1:], str(v)), None  # "-0,000" arredondado vira "0,000"
    if isinstance(v, bool):
        return ("sim" if v else "não"), None
    f = fmt or "auto"
    sinal = ""
    if f.startswith("+"):
        f = f[1:]; sinal = "+" if v > 0 else ""
    tab = {
        "int": (v, 0, "", "", 1), "pct": (v * 100, 1, "", "%", 1), "pct0": (v * 100, 0, "", "%", 1), "pct2": (v * 100, 2, "", "%", 1),
        "pp": (v * 100, 1, "", " p.p.", 1), "pp2": (v * 100, 2, "", " p.p.", 1), "brl": (v, 0, "R$ ", "", 1), "brl2": (v, 2, "R$ ", "", 1),
        "mil": (v / 1000, 1, "", " mil", 1000), "brlmil": (v / 1000, 1, "R$ ", " mil", 1000), "brlmil0": (v / 1000, 0, "R$ ", " mil", 1000),
        "dec1": (v, 1, "", "", 1), "dec2": (v, 2, "", "", 1), "dec3": (v, 3, "", "", 1), "x": (v, 1, "", "×", 1), "x2": (v, 2, "", "×", 1),
        "n1": (v, 1, "", "", 1), "n0": (v, 0, "", "", 1), "pctl": (v * 100, 0, "", "", 1), "auto": (v, 0 if float(v).is_integer() else 2, "", "", 1),
    }
    if f not in tab:
        f = "auto"
    x, d, pre, suf, div = tab[f]
    txt = (("−" + pre + br(abs(x), d)) if (x < 0 and pre) else (pre + sinal + br(x, d))) + suf
    mult = 100 if f in ("pct", "pct0", "pct2", "pp", "pp2") else 1
    conta = {"v": v * mult / (1 if div == 1 else 1), "dec": d, "pre": pre + sinal, "suf": suf, "div": div}
    return txt, conta


RX = re.compile(r"\{\{\s*([\w.\-À-ú ]+?)\s*(?:\|\s*([+\w]+))?\s*(?:\|\s*(conta|svg))?\s*\}\}")


def resolver(html):
    def sub(m):
        k, fmt, conta = m.group(1).strip(), m.group(2), m.group(3)
        usadas.add(k)
        if k not in N:
            faltas.add(k)
            return f'<span class="n falta" data-n="{k}">⟨{k}⟩</span>'
        txt, c = formatar(N[k], fmt)
        if conta == 'svg':
            return txt
        attrs = f'class="n" data-n="{k}"'
        if conta == 'conta' and c:
            attrs += f' data-conta data-v="{c["v"]}" data-dec="{c["dec"]}" data-pre="{c["pre"]}" data-suf="{c["suf"]}"'
            if c["div"] != 1:
                attrs += f' data-div="{c["div"]}"'
        return f"<span {attrs}>{txt}</span>"
    return RX.sub(sub, html)


SERIES = json.loads((DADOS / "series.json").read_text(encoding="utf-8"))


def grafico(m):
    import graficos
    svg, ks = graficos.FUNCOES[m.group(1)](N, SERIES, m.group(2))
    for k in ks:
        usadas.add(k)
        if k not in N and not k.startswith("backtest.erros"):
            faltas.add(k)
    return svg


# ---------------------------------------------------------------- ativos
def three_classico():
    src = THREE.read_text(encoding="utf-8")
    i = src.rfind("export{")
    corpo, exp = src[:i], src[i + 7:src.rfind("}")]
    pares = []
    for item in exp.split(","):
        item = item.strip()
        if not item:
            continue
        if " as " in item:
            a, b = [x.strip() for x in item.split(" as ")]
        else:
            a = b = item
        pares.append(f"{b}:{a}")
    return "(function(){" + corpo + ";window.THREE={" + ",".join(pares) + "};})();"


CHARS = "".join(chr(c) for c in list(range(0x20, 0x7F)) + list(range(0xA0, 0x100))) + \
    "ŒœŠšŸŽž–—‘’‚“”„†•…‰′″‹›€™←↑→↓↔⇒−∑√∞≈≠≤≥×÷·●▲■◆◇○□▸✓✕⟨⟩φπΔαβμσ∆ºª"


def fontes_css():
    from fontTools import subset
    from fontTools.ttLib import TTFont
    defs = [("Archivo", "Archivo-Regular.ttf", 400, "normal"), ("Archivo", "Archivo-SemiBold.ttf", 600, "normal"),
            ("Archivo", "Archivo-Bold.ttf", 700, "normal"), ("Archivo", "Archivo-ExtraBold.ttf", 800, "normal"),
            ("Archivo Cond", "Archivo-ExtraBoldCond.ttf", 800, "normal"), ("Archivo Italic", "Archivo-ExtraBoldItalic.ttf", 800, "italic"),
            ("JetBrains Mono", "JetBrainsMono-Regular.ttf", 400, "normal")]
    css = []
    for fam, arq, peso, estilo in defs:
        f = TTFont(FONTES / arq)
        op = subset.Options(); op.flavor = "woff"; op.layout_features = ["kern", "liga", "tnum", "lnum"]; op.name_IDs = []
        s = subset.Subsetter(op); s.populate(text=CHARS); s.subset(f)
        b = io.BytesIO(); f.flavor = "woff"; f.save(b)
        css.append(f"@font-face{{font-family:'{fam}';src:url(data:font/woff;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff');"
                   f"font-weight:{peso};font-style:{estilo};font-display:block}}")
    return "\n".join(css)


def svg_limpo(nome):
    s = (LOGOS / nome).read_text(encoding="utf-8")
    s = re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.S)
    return re.sub(r'\s*xmlns:c2pa="[^"]+"', "", s)


def marca_reversa():
    s = svg_limpo("vitaliza-lockup-reverse.svg")
    g = re.search(r"<g transform=.*?</g>", s, flags=re.S).group(0)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="1 0 50 47" role="img" aria-label="Vitaliza">{g}</svg>'


def b64arq(p):
    return base64.b64encode(Path(p).read_bytes()).decode()


# ---------------------------------------------------------------- montagem
def montar(chave, posters=None):
    cfg = json.loads((AQUI / "conteudo" / DECKS[chave]["cfg"]).read_text(encoding="utf-8"))
    pasta = AQUI / "conteudo" / cfg["pasta"]
    secoes, cenas = [], []
    for nome in cfg["slides"]:
        h = (pasta / nome).read_text(encoding="utf-8")
        h = h.replace("{{LOCKUP}}", svg_limpo("vitaliza-lockup-reverse.svg")).replace("{{MARCA}}", marca_reversa())
        h = re.sub(r"\[\[grafico (\w+) (\w+)\]\]", grafico, h)
        secoes.append(resolver(h))
        m = re.search(r'data-cena="(\w+)"', h)
        if m and m.group(1) not in cenas:
            cenas.append(m.group(1))
    js_cenas = [(AQUI / 'scenes' / '_comum.js').read_text(encoding='utf-8')]
    for c in cenas:
        p = AQUI / "scenes" / f"{c}.js"
        if not p.exists():
            p = next((x for x in (AQUI / "scenes").glob("*.js") if f"VTZ.cenas.{c} =" in x.read_text(encoding="utf-8")), p)
        if p.exists() and p.read_text(encoding="utf-8") not in js_cenas:
            src = p.read_text(encoding="utf-8"); js_cenas.append(src)
            for k in re.findall(r"""num\(['"]([^'"]+)['"]""", src):
                usadas.add(k)
                if k not in N:
                    faltas.add(k)
    for h in cfg.get("cenas_extra", []):
        p = AQUI / "scenes" / f"{h}.js"
        if p.exists():
            js_cenas.append(p.read_text(encoding="utf-8"))
    nums = {k: N[k] for k in sorted(usadas) if k in N}
    nums["_formulas"] = {k: FORM[k] for k in nums if k in FORM}
    series = (DADOS / "series.json").read_text(encoding="utf-8")
    css = (AQUI / "css" / "tokens.css").read_text(encoding="utf-8") + (AQUI / "css" / "palco.css").read_text(encoding="utf-8")
    nucleo = "\n".join((AQUI / "nucleo" / n).read_text(encoding="utf-8") for n in NUCLEO)
    posters = posters or {}
    mapa = "".join(f'<a href="#" data-ir="{i}"><img data-poster="{re.search(r"id=\"([^\"]+)\"", s).group(1)}" alt="">{re.search(r"data-rotulo=\"([^\"]+)\"", s).group(1) if "data-rotulo" in s else ""}</a>'
                   for i, s in enumerate(secoes))
    poster0 = posters.get(re.search(r'id="([^"]+)"', secoes[0]).group(1), "")
    opts = json.dumps({k: cfg[k] for k in ("paradas", "vertice", "extras", "grade") if k in cfg})
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{cfg['titulo']}</title>
<meta name="description" content="{cfg.get('descricao', '')}">
<style>{fontes_css()}
{css}
.canto{{position:absolute;right:96px;top:990px;display:flex;align-items:center;gap:22px;z-index:4}} #mini-rota{{position:static}} .canto>svg{{height:44px;width:auto}}
</style></head><body class="deck-{chave}">
<div id="fundo"></div>
<div id="poster-fundo" style="{'background-image:url(' + poster0 + ')' if poster0 else 'display:none'}"></div>
<canvas id="cena3d" aria-hidden="true"></canvas>
<main id="palco" aria-live="polite">
{''.join(secoes)}
<div class="canto"><div id="mini-rota"></div>{marca_reversa()}</div>
</main>
<div id="notas" role="note"></div>
<div id="dica">→ avança · ← volta · F tela cheia · M mapa · N notas · ? origem dos números</div>
<nav class="hud" aria-label="navegação"><button id="bt-volta" title="voltar (←)">←</button><button id="bt-avanca" title="avançar (→)">→</button><button id="bt-mapa" title="mapa (M)">M</button><button id="bt-notas" title="notas (N)">N</button><button id="bt-tela" title="tela cheia (F)">F</button></nav>
<div id="mapa"><div><h2>{cfg['titulo']} · mapa</h2><div class="grade">{mapa}</div></div></div>
<div id="aviso-estatico">modo estático</div>
<script type="application/octet-stream" id="dados-carteira">{b64arq(DADOS / 'carteira.bin')}</script>
<script type="application/octet-stream" id="dados-teste">{b64arq(DADOS / 'teste.bin')}</script>
<script type="application/json" id="dados-series">{series}</script>
<script type="application/json" id="dados-numeros">{json.dumps(nums, ensure_ascii=False)}</script>
<script>window.VTZ_POSTERS={json.dumps(posters)};</script>
<script>{three_classico()}</script>
<script>{nucleo}
{chr(10).join(js_cenas)}</script>
<script>
(function(){{
  var P=window.VTZ_POSTERS||{{}};
  document.querySelectorAll('#mapa img[data-poster]').forEach(function(i){{ if(P[i.dataset.poster]) i.src=P[i.dataset.poster]; }});
  try {{
    var deck=VTZ.Deck(document.getElementById('palco'), document.getElementById('cena3d'), {opts});
    deck.layout(); VTZ.HUD(deck);
  }} catch(e) {{ console.error(e); document.body.classList.add('estatico','pronto'); }}
}})();
</script></body></html>"""
    SAIDA.mkdir(exist_ok=True)
    out = SAIDA / DECKS[chave]["arquivo"]
    out.write_text(html, encoding="utf-8")
    return out, [re.search(r'id="([^"]+)"', s).group(1) for s in secoes]


def capturar_posters(out, ids):
    """Pôster = repouso de cada slide, só o canvas (o texto segue vivo em DOM no modo estático). WebP 1600×900."""
    from playwright.sync_api import sync_playwright
    from PIL import Image
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": 1600, "height": 900})
        pg.goto(out.as_uri()); pg.wait_for_function("document.body.classList.contains('pronto')", timeout=30000)
        pg.add_style_tag(content="#palco,.hud,#dica,#notas{visibility:hidden!important} #poster-fundo{display:none!important}")
        pg.evaluate("VTZ.deck.relogioFixo=0")
        for i, sid in enumerate(ids):
            pg.evaluate(f"VTZ.deck.irPara({i}); VTZ.deck.alvo=VTZ.deck.T; VTZ.seek(VTZ.deck.T)")
            pg.wait_for_timeout(120)
            png = pg.screenshot(type="png")
            im = Image.open(io.BytesIO(png)).convert("RGB")
            bb = io.BytesIO(); im.save(bb, "WEBP", quality=70, method=6)
            res[sid] = "data:image/webp;base64," + base64.b64encode(bb.getvalue()).decode()
        b.close()
    return res


def montar_widget():
    """widget_carteira.mjs (aba Carteira do app): three + núcleo + régua 3D, com o painel 2D do app embutido como queda automática.
    Contrato em app/vitaliza/palco.py. Copia para app/data/."""
    app = AQUI.parent / "app"
    p2d = (app / "vitaliza" / "js" / "pelotao.js").read_text(encoding="utf-8").replace("export default { render };", "const __painel2d = { render };")
    tres = three_classico().replace("window.THREE={", "window.THREE=window.THREE||{", 1)
    nucleo = chr(10).join((AQUI / "nucleo" / n).read_text(encoding="utf-8") for n in ["ease.js", "mundo.js", "pelotao.js", "solidos.js"])
    w = (AQUI / "app_widget" / "widget3d.js").read_text(encoding="utf-8")
    mjs = chr(10).join(["// gerado por palco/montar.py (não editar)", tres, nucleo, p2d, w])
    out = SAIDA / "widget_carteira.mjs"; out.write_text(mjs, encoding="utf-8")
    if (app / "data").exists():
        (app / "data" / "widget_carteira.mjs").write_text(mjs, encoding="utf-8")
    print(f"widget_carteira.mjs: {out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--posters", action="store_true"); ap.add_argument("--deck", default="all"); ap.add_argument("--widget", action="store_true")
    a = ap.parse_args()
    if a.widget:
        montar_widget(); sys.exit(0)
    alvos = list(DECKS) if a.deck == "all" else [a.deck]
    rel = {}
    for k in alvos:
        if not (AQUI / "conteudo" / DECKS[k]["cfg"]).exists():
            continue
        faltas.clear(); usadas.clear()
        out, ids = montar(k)
        if a.posters:
            pst = capturar_posters(out, ids)
            out, ids = montar(k, pst)
        tam = out.stat().st_size / 1e6
        rel[k] = {"arquivo": str(out), "mb": round(tam, 2), "faltantes": sorted(faltas), "chaves": len(usadas)}
        print(f"{out.name}: {tam:.2f} MB · {len(usadas)} chaves · faltantes: {sorted(faltas) or 'nenhuma'}")
    (SAIDA / "build.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
