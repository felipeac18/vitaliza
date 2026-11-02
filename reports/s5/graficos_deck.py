"""Regera os gráficos do mini deck no tamanho do slide, a partir das especificações gravadas pelos notebooks.

Os SVGs do report são feitos para uma coluna A4 (~660px) e, no slide, ficavam pequenos e reduzidos. Aqui cada
gráfico é redimensionado para a área que ocupa no slide e as fontes sobem para 15–16px, sem redução na exibição.
Uso: python reports/s5/graficos_deck.py   (gera outputs/figures/deck/*.svg)
"""
import copy
import json
from pathlib import Path

import vl_convert as vlc

REPO = Path(__file__).resolve().parents[2]
SPECS = REPO / "outputs" / "figures" / "specs"
OUT = REPO / "outputs" / "figures" / "deck"
OUT.mkdir(parents=True, exist_ok=True)
vlc.register_font_directory(str(REPO / "assets" / "fonts"))

PISO = 15  # px no slide (1280×720), sem redução


def fontes(o):
    """Sobe todo tamanho de fonte da especificação para pelo menos PISO."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("fontSize", "labelFontSize", "titleFontSize", "subtitleFontSize") and isinstance(v, (int, float)):
                o[k] = max(v + 3, PISO)
            elif k == "labelLimit" and isinstance(v, (int, float)):
                o[k] = max(v, 320)  # fonte maior pede mais espaço antes de cortar o rótulo
            else:
                fontes(v)
    elif isinstance(o, list):
        for v in o:
            fontes(v)


def tamanho(spec, largura=None, altura=None):
    """Aplica largura/altura no nível certo: topo, spec de facet ou cada filho de vconcat."""
    alvos = []
    if "vconcat" in spec:
        alvos = spec["vconcat"]
    elif "spec" in spec:
        alvos = [spec["spec"]]
    else:
        alvos = [spec]
    for a in alvos:
        if largura is not None:
            a["width"] = largura
        if altura is not None:
            a["height"] = altura


# nome → (largura, altura) no nível do painel; altura pode ser {"step": n} para eixos de categorias
DECK = {
    "03_churn_mensal": (640, 405),
    "03_did_tendencias": (650, 178),
    "04_perfil_personas": (96, 365),
    "05_forest_resumo": (430, {"step": 42}),
    "04_estabilidade_k": (None, None),
}


def gerar(nome, largura, altura):
    spec = json.loads((SPECS / f"{nome}.vl.json").read_text(encoding="utf-8"))
    spec = copy.deepcopy(spec)
    tamanho(spec, largura, altura)
    fontes(spec)
    cfg = spec.setdefault("config", {})
    cfg["background"] = "#FFFFFF"
    cfg.setdefault("axis", {})["labelLimit"] = 320
    svg = vlc.vegalite_to_svg(json.dumps(spec), format_locale="pt-BR", time_format_locale="pt-BR")
    (OUT / f"{nome}.svg").write_text(svg, encoding="utf-8")
    return nome


if __name__ == "__main__":
    for n, (w, h) in DECK.items():
        if (SPECS / f"{n}.vl.json").exists():
            print("ok", gerar(n, w, h))
        else:
            print("sem especificação:", n)
