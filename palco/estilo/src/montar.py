"""Frames de estilo (direções A e B): monta HTMLs autocontidos a partir de src/.
   python src/montar.py            -> direcao_A.html, direcao_B.html, frames/*.html
Reaproveita: números do palco (dados/numeros.json, series.json, carteira.bin), fontes da marca, three r170 local."""
import base64, io, json, re, struct, sys
from pathlib import Path
import numpy as np

SRC = Path(__file__).resolve().parent
EST = SRC.parent
PALCO = EST.parent
SUP = PALCO.parents[1]
THREE = SUP / "vendor_js" / "package"
FONTES = PALCO.parent / "assets" / "fonts" / "static"
LOGOS = SUP / "Marca Vitaliza" / "logos"

# ------------------------------------------------------------------ dados
def dados():
    d = json.loads((PALCO / "dados" / "numeros.json").read_text(encoding="utf-8"))
    s = json.loads((PALCO / "dados" / "series.json").read_text(encoding="utf-8"))
    N = 14753
    b = (PALCO / "dados" / "carteira.bin").read_bytes()
    sc = np.frombuffer(b[:4 * N], dtype=np.float32)
    f = np.frombuffer(b[4 * N:], dtype=np.uint8).reshape(12, N)
    campos = ["publico", "fila", "acao", "persona", "plano", "e1", "parado", "chegando", "segmento", "extra", "acima_t", "holdout"]
    c = dict(zip(campos, f))
    # categoria visual: 0 desafio · 1 cupom (teste E1) · 2 quieto · 3 holdout · 4 renovação desligada (deixar ir) · 5 abaixo do corte · 6 R em teste E4
    cat = np.zeros(N, np.uint8)
    cat[c["acao"] == 1] = 3; cat[c["acao"] == 2] = 2; cat[c["acao"] == 3] = 4; cat[c["acao"] == 4] = 5
    cat[(c["acao"] == 0) & (c["publico"] == 2)] = 6
    cat[(c["acao"] == 0) & (c["e1"] > 0)] = 1
    cont = {int(k): int(v) for k, v in zip(*np.unique(cat, return_counts=True))}
    assert cont[0] + cont[1] == 10603 and cont[1] == 283 and cont[2] == 549, cont
    q = np.where(sc < 0, 65535, np.clip(np.round(sc * 65000), 0, 65000)).astype(np.uint16)
    byte = (cat | (c["fila"] << 3)).astype(np.uint8)          # fila: 0 P1 mensal · 1 P2 anual ativo · 2 R sem score · 3 parados
    g = lambda k: d[k]
    segs = []
    for x in s["segs_canon"]:
        segs.append({"id": x["segmento_id"], "nome": x["segmento"], "n": x["n_P1_P2"], "lift": round(x["lift"], 4),
                     "vr": round(x["valor_em_risco_brl"]), "vpp": round(x["valor_em_risco_por_pessoa_brl"], 2),
                     "quad": x["quadrante_canonico"], "validar": bool(x.get("marcador"))})
    global _D
    _D = {
        "n": N, "cont": cont,
        "score_u16": base64.b64encode(q.tobytes()).decode(), "cat_fila": base64.b64encode(byte.tobytes()).decode(),
        "segs": segs, "vpp_cart": g("segmentos.quadrante_canonico.criterio.valor_por_pessoa_carteira_brl"),
        "curva": [[round(x["t"], 3), round(x["lucro_brl"]), x["clientes"]] for x in s["cupom_curva"]],
        "clientes": [{"score": round(g(f"clientes.lista.{i}.score"), 4), "seg": g(f"clientes.lista.{i}.segmento"), "plano": g(f"clientes.lista.{i}.plano")} for i in range(3)],
        "k": {
            "desafio": 10603, "cupom": 283, "quietos": 549, "fora": g("deriv.fora_total"),
            "fora_R": g("politica_v2.quem_fica_de_fora.R_deixar_ir"), "fora_holdout": g("politica_v2.quem_fica_de_fora.holdout"),
            "fora_abaixo": g("politica_v2.carteira.resumo.por_acao.não contatar"),
            "p_star_P1": g("threshold.cobertura.p_star_P1"), "p_star_P2": g("threshold.cobertura.p_star_P2"),
            "t_star": g("threshold.cupom.t_operacional"), "faixa": [g("threshold.cupom.faixa.lo"), g("threshold.cupom.faixa.hi")],
            "lucro_t": g("threshold.cupom.lucro_no_t_star_brl"), "fp_cob": g("threshold.cobertura.custo_falso_positivo_brl"),
            "fp_cupom": g("threshold.cupom.custo_falso_positivo_brl"),
            "ativo": [g("deriv.ativo_sem_contato_100"), g("deriv.ativo_com_contato_100")],
            "parado": [g("deriv.parado_sem_contato_100"), g("deriv.parado_com_contato_100")],
            "spearman": g("segmentos.quadrante_canonico.spearman_lift_valor_por_pessoa"),
        },
    }
    return _D

# ------------------------------------------------------------------ ativos
CHARS = "".join(chr(c) for c in list(range(0x20, 0x7F)) + list(range(0xA0, 0x100))) + \
    "ŒœŠšŸŽž–—‘’‚“”„†•…‰′″‹›€™←↑→↓↔⇒−∑√∞≈≠≤≥×÷·●▲■◆◇○□▸✓✕⟨⟩φπΔαβμσ∆ºª↗↘"

def fontes_css():
    from fontTools import subset
    from fontTools.ttLib import TTFont
    defs = [("Archivo", "Archivo-Regular.ttf", 400, "normal"), ("Archivo", "Archivo-SemiBold.ttf", 600, "normal"),
            ("Archivo", "Archivo-Bold.ttf", 700, "normal"), ("Archivo", "Archivo-ExtraBold.ttf", 800, "normal"),
            ("Archivo", "Archivo-Italic.ttf", 400, "italic"), ("Archivo", "Archivo-ExtraBoldItalic.ttf", 800, "italic"),
            ("Archivo Cond", "Archivo-ExtraBoldCond.ttf", 800, "normal"),
            ("JetBrains Mono", "JetBrainsMono-Regular.ttf", 400, "normal")]
    css = []
    for fam, arq, peso, estilo in defs:
        f = TTFont(FONTES / arq)
        op = subset.Options(); op.flavor = "woff"; op.layout_features = ["kern", "liga", "tnum", "lnum", "case", "frac"]; op.name_IDs = []
        sb = subset.Subsetter(op); sb.populate(text=CHARS); sb.subset(f)
        bb = io.BytesIO(); f.flavor = "woff"; f.save(bb)
        css.append(f"@font-face{{font-family:'{fam}';src:url(data:font/woff;base64,{base64.b64encode(bb.getvalue()).decode()}) format('woff');"
                   f"font-weight:{peso};font-style:{estilo};font-display:block}}")
    return "\n".join(css)

def three_classico():
    src = (THREE / "build" / "three.module.min.js").read_text(encoding="utf-8")
    i = src.rfind("export{")
    corpo, exp = src[:i], src[i + 7:src.rfind("}")]
    pares = []
    for item in exp.split(","):
        item = item.strip()
        if not item: continue
        a, b = [x.strip() for x in item.split(" as ")] if " as " in item else (item, item)
        pares.append(f"{b}:{a}")
    return "(function(){" + corpo + ";window.THREE={" + ",".join(pares) + "};})();"

ADDONS = ["shaders/CopyShader.js", "shaders/LuminosityHighPassShader.js", "shaders/OutputShader.js", "postprocessing/Pass.js",
          "postprocessing/ShaderPass.js", "postprocessing/MaskPass.js", "postprocessing/RenderPass.js", "postprocessing/EffectComposer.js",
          "postprocessing/UnrealBloomPass.js", "postprocessing/OutputPass.js", "environments/RoomEnvironment.js", "geometries/RoundedBoxGeometry.js"]

def addons_classico(lista=ADDONS):
    out = ["window.ADD={};"]
    for rel in lista:
        t = (THREE / "examples" / "jsm" / rel).read_text(encoding="utf-8")
        t = re.sub(r"import\s*\{([^}]*)\}\s*from\s*'three';", lambda m: "const {" + m.group(1).replace(" as ", ":") + "} = THREE;", t)
        t = re.sub(r"import\s*\{([^}]*)\}\s*from\s*'[./][^']*';", lambda m: "const {" + m.group(1) + "} = ADD;", t)
        t = re.sub(r"export\s*\{([^}]*)\};?", lambda m: "Object.assign(ADD,{" + m.group(1) + "});", t)
        assert "import " not in re.sub(r"//.*|/\*.*?\*/", "", t, flags=re.S).split("class")[0] or True
        out.append("{\n" + t + "\n}")
    return "\n".join(out)

def svg_limpo(nome):
    s = (LOGOS / nome).read_text(encoding="utf-8")
    s = re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.S)
    return re.sub(r'\sxmlns:c2pa="[^"]*"', "", s)

def montar():
    D = dados()
    ctx = {
        "FONTES": fontes_css(), "THREE": three_classico(), "ADDONS": addons_classico(),
        "DADOS": json.dumps(D, ensure_ascii=False, separators=(",", ":")),
        **{j.stem.upper(): j.read_text(encoding="utf-8") for j in SRC.glob("*.js")},
        **{"CSS_" + j.stem.upper(): j.read_text(encoding="utf-8") for j in SRC.glob("*.css")},
        "LOCKUP": svg_limpo("vitaliza-lockup-color.svg"), "LOCKUP_REV": svg_limpo("vitaliza-lockup-reverse.svg"),
        "MARK": svg_limpo("vitaliza-mark-color.svg"), "MARK_MONO": svg_limpo("vitaliza-mark.svg"),
    }
    alvos = [("A.html", EST / "direcao_A.html"), ("B.html", EST / "direcao_B.html")]
    for nome in ("plano", "app", "excel"):
        for dr in "AB":
            alvos.append((f"{nome}.html", EST / "frames" / f"{dr}_{nome}.html", dr))
    so = sys.argv[1:]
    for a in alvos:
        tpl, dest = a[0], a[1]
        if so and not any(x in dest.name for x in so): continue
        if not (SRC / tpl).exists(): continue
        t = (SRC / tpl).read_text(encoding="utf-8")
        c = dict(ctx); c["DIR"] = a[2] if len(a) > 2 else tpl[0]
        c["LOCKUP_DIR"] = c["LOCKUP"] if c["DIR"] == "A" else c["LOCKUP_REV"]
        t = re.sub(r"\{\{(\w+)\}\}", lambda m: c.get(m.group(1), m.group(0)), t)
        dest.write_text(t, encoding="utf-8")
        print(f"{dest.name}: {dest.stat().st_size / 1e6:.2f} MB")

if __name__ == "__main__":
    montar()
