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
    "board": {"cfg": "board.json", "arquivo": "_motor_antigo_Board.html"},  # guarda: os decks finais são do estilo/deck/montar_deck.py
    "tec": {"cfg": "tecnologia.json", "arquivo": "_motor_antigo_Tecnologia.html"},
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
        "n1": (v, 1, "", "", 1), "n0": (v, 0, "", "", 1), "pctl": (v * 100, 0, "", "", 1), "intf": (v, 0, "", "", 1), "brla": (abs(v), 0, "R$ ", "", 1), "brl2a": (abs(v), 2, "R$ ", "", 1), "usd2": (v, 2, "US$ ", "", 1), "auto": (v, 0 if float(v).is_integer() else 2, "", "", 1),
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


VIDEO = SUP / "Video_Explicativo" / "s10"


def tempos_cap(cap):
    """tempos reais da narração (tempos\\<cap>.json); sem eles, estima pelo roteiro (palavras ÷ ritmo + pausas) no mesmo formato."""
    arq = VIDEO / "tempos" / f"{cap['id']}.json"
    if arq.exists():
        return json.loads(arq.read_text(encoding="utf-8")), "real"
    t, out = 0.0, []
    for i, tr in enumerate(cap["trechos"]):
        txt = re.sub(r"\{\{[^}]+\}\}", "x x x", tr["fala"]); pal = len(txt.split())
        d = pal / (130 if tr.get("direcao") == "LENTO" else 150) * 60
        out.append({"id": f"{cap['id']}.{i + 1:02d}", "tipo": tr["tipo"], "ini": t, "fim": t + d, "pausa_s": tr.get("pausa_depois_s", 0.5), "fim_pausa": t + d + tr.get("pausa_depois_s", 0.5)})
        t += d + tr.get("pausa_depois_s", 0.5)
    return {"capitulo": cap["id"], "duracao_s": t, "trechos": out, "estimado": True}, "estimado"


def montar_aula(n, so_caps=None):
    """saida/aulaN.html: o mesmo empacotamento offline dos decks; linha do tempo do roteiro + tempos (nucleo/aula.js)."""
    rot = json.loads((VIDEO / "roteiros" / f"aula{n}.json").read_text(encoding="utf-8"))
    todos = rot["capitulos"]; caps = [c for c in todos if not so_caps or c["id"] in so_caps]
    cenas, plano = [], {"aula": n, "titulo": rot.get("titulo", ""), "rotulo": rot.get("rotulo", ""), "n_caps": len(todos), "caps": []}
    if rot.get("rotulo"):  # vídeo-resumo: chaves do results.json que o numeros.json do palco não traz (ex.: genai_v4.*) entram por fallback
        def _ach(o, p):
            if isinstance(o, dict):
                for k, v in o.items(): _ach(v, f"{p}.{k}" if p else str(k))
            elif not isinstance(o, list): N.setdefault(p, o)
        _ach(json.loads((AQUI.parent / "outputs" / "results.json").read_text(encoding="utf-8")), "")
        usadas.update(k for k in N if k.startswith("msg_fio."))  # a cena prompt lê msg_fio.* por apelido (não embutido sozinho)
        if isinstance(N.get("msg_fio.texto"), str):
            N["msg_fio.texto"] = N["msg_fio.texto"].replace("{nome}", "[NOME CLIENTE]")  # como no app: o data room não tem nomes
    arq_ov = DADOS / "rotulos_aula.json"; ov = json.loads(arq_ov.read_text(encoding="utf-8")) if arq_ov.exists() else {}
    for c in caps:
        tp, origem = tempos_cap(c)
        prox = next((x for i, x in enumerate(todos) if i > 0 and todos[i - 1]["id"] == c["id"]), None)
        # vídeo-resumo (rotulo): "2 de 8 · título", como a etiqueta do topo; nunca o id interno 5.x da aula antiga
        px = (f"{prox['id'].split('.')[1]} de {len(todos)}" if rot.get("rotulo") else prox["id"]) if prox else ""
        cc = {"id": c["id"], "titulo": c["titulo"], "cartao_e_dai": c.get("cartao_e_dai", ""), "proximo": (px + " · " + prox["titulo"]) if prox else "",
              "dur_s": tp["duracao_s"], "tempos": origem, "trechos": []}
        for tr, tt in zip(c["trechos"], tp["trechos"]):
            cena = (tr.get("cena") or {}).get("id") or (cenas[-1] if cenas else "largada")
            if cena not in cenas:
                cenas.append(cena)
            cc["trechos"].append({"tipo": tr["tipo"], "cena": cena, "passo": (tr.get("cena") or {}).get("passo", ""), "ini": tt["ini"], "fim": tt["fim"],
                                  "fim_pausa": tt.get("fim_pausa", tt["fim"]), "rotulos": [resolver(x) for x in ov.get(tt.get("id", ""), tr.get("rotulos", []))], "direcao": tr.get("direcao", "NORMAL"), "texto": tt.get("texto", ""), "entende": (tr.get("entende") or "")[:1].upper() + (tr.get("entende") or "")[1:]})
        plano["caps"].append(cc)
    secoes = [f'<section class="slide" id="v-{c}" data-cena="{c}" data-parada="{i}"></section>' for i, c in enumerate(cenas)]
    js_cenas = [(AQUI / "scenes" / "_comum.js").read_text(encoding="utf-8")]
    for c in cenas:
        ps = [AQUI / "scenes" / f"{c}.js", AQUI / "scenes" / f"v_{c}.js"]
        ps += [x for x in (AQUI / "scenes").glob("*.js") if f"VTZ.cenas.{c} =" in x.read_text(encoding="utf-8") or f"VTZ.cenasAula.{c} =" in x.read_text(encoding="utf-8")]
        for p in ps:
            if p.exists() and p.read_text(encoding="utf-8") not in js_cenas:
                src = p.read_text(encoding="utf-8"); js_cenas.append(src)
                for k in re.findall(r"""num\(['"]([^'"]+)['"]""", src):
                    usadas.add(k)
                    if k not in N:
                        faltas.add(k)
    for p in js_cenas:  # chave de número só por VTZ.num('literal'): apelidos (n('...')) não são embutidos
        if re.search(r"""(?<![\w.])n\(['"][a-z_]+\.""", p):
            print("AVISO: apelido de VTZ.num em cena (chave não embutida)")
    nums = {k: N[k] for k in sorted(usadas) if k in N}
    css = (AQUI / "css" / "tokens.css").read_text(encoding="utf-8") + (AQUI / "css" / "palco.css").read_text(encoding="utf-8") + (AQUI / "css" / "aula.css").read_text(encoding="utf-8")
    nucleo = "\n".join((AQUI / "nucleo" / x).read_text(encoding="utf-8") for x in NUCLEO + ["aula2d.js", "aula.js"])
    opts = json.dumps({"paradas": max(2, len(cenas)), "vertice": max(0, len(cenas) // 2), "grade": 0.14, "passo": 520})
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Aula {n} · Vitaliza</title><style>{fontes_css()}
{css}</style></head><body class="aula">
<div id="fundo"></div><canvas id="cena3d" aria-hidden="true"></canvas>
<main id="palco">{''.join(secoes)}</main>
<script type="application/octet-stream" id="dados-carteira">{b64arq(DADOS / 'carteira.bin')}</script>
<script type="application/octet-stream" id="dados-teste">{b64arq(DADOS / 'teste.bin')}</script>
<script type="application/json" id="dados-app">{json.dumps({x.stem: "data:image/webp;base64," + b64arq(x) for x in sorted((DADOS / 'app_capturas').glob('*.webp'))} | {'_regioes': json.loads((DADOS / 'app_capturas' / 'regioes.json').read_text(encoding='utf-8'))} if 'app_ao_vivo' in cenas and (DADOS / 'app_capturas' / 'regioes.json').exists() else {})}</script>
<script type="application/octet-stream" id="dados-campanha">{b64arq(DADOS / 'campanha.bin') if 'sorteio' in cenas else ''}</script>
<script type="application/json" id="dados-series">{(DADOS / 'series.json').read_text(encoding='utf-8')}</script>
<script type="application/json" id="dados-numeros">{json.dumps(nums, ensure_ascii=False)}</script>
<script type="application/octet-stream" id="dados-clusters">{b64arq(DADOS / 'clusters.bin')}</script>
<script type="application/octet-stream" id="dados-feat">{b64arq(DADOS / 'teste_feat.bin')}</script>
<script type="application/json" id="dados-aula">{json.dumps(plano, ensure_ascii=False)}</script>
<script>{three_classico()}</script>
<script>{nucleo}
{chr(10).join(js_cenas)}</script>
<script>(function(){{
  var deck=VTZ.Deck(document.getElementById('palco'), document.getElementById('cena3d'), {opts});
  deck.relogioFixo=0; deck.layout();
  var A=JSON.parse(document.getElementById('dados-aula').textContent), aula=VTZ.Aula(deck,A);
  var T=0, tocando=false, ult=0;
  window.addEventListener('resize', function(){{ deck.layout(); }});
  window.addEventListener('keydown', function(e){{ if(e.key===' '){{ tocando=!tocando; }} if(e.key==='ArrowRight') T+=5000; if(e.key==='ArrowLeft') T=Math.max(0,T-5000); }});
  function q(t){{ if(tocando) T=Math.min(aula.total-1, T+(t-ult)); ult=t; if(!window.__cap) VTZ.seek(T); requestAnimationFrame(q); }}
  VTZ.seek(0); document.body.classList.add('pronto'); window.__pronto=performance.now(); requestAnimationFrame(q);
}})();</script></body></html>"""
    out = SAIDA / (f"aula{n}_{'_'.join(so_caps)}.html" if so_caps else f"aula{n}.html"); out.write_text(html, encoding="utf-8")
    print(f"{out.name}: {out.stat().st_size / 1e6:.2f} MB · cenas {cenas} · faltantes: {sorted(faltas) or 'nenhuma'} · tempos: {[c['tempos'] for c in plano['caps']]}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--posters", action="store_true"); ap.add_argument("--deck", default="all"); ap.add_argument("--widget", action="store_true"); ap.add_argument("--aula", type=int); ap.add_argument("--cap", action="append")
    a = ap.parse_args()
    if a.widget:
        montar_widget(); sys.exit(0)
    if a.aula is not None:
        montar_aula(a.aula, a.cap); sys.exit(0)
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
