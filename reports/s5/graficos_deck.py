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
PISO_A4 = 12  # px na coluna A4 (657px), sem redução


def fontes(o, piso=PISO, soma=3):
    """Sobe todo tamanho de fonte da especificação para pelo menos `piso`."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("fontSize", "labelFontSize", "titleFontSize", "subtitleFontSize") and isinstance(v, (int, float)):
                o[k] = max(v + soma, piso)
            elif k == "labelLimit" and isinstance(v, (int, float)):
                o[k] = max(v, 320)  # fonte maior pede mais espaço antes de cortar o rótulo
            else:
                fontes(v, piso, soma)
    elif isinstance(o, list):
        for v in o:
            fontes(v, piso, soma)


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


def trocar(o, de_para):
    """Troca textos (títulos de eixo, rótulos de painel) em toda a especificação, inclusive nos dados."""
    if isinstance(o, dict):
        return {k: trocar(v, de_para) for k, v in o.items()}
    if isinstance(o, list):
        return [trocar(v, de_para) for v in o]
    return de_para.get(o, o) if isinstance(o, str) else o


# nome → (largura, altura) no nível do painel; altura pode ser {"step": n} para eixos de categorias
DECK = {
    "03_churn_mensal": (640, 405),
    "03_did_tendencias": (650, 178),
    "04_perfil_personas": (96, 365),
    "05_forest_resumo": (430, {"step": 42}),
    "04_estabilidade_k": (None, None),
    # segmentação v3 (notebook 16): o título sai do gráfico, porque o slide já traz a conclusão no título
    "16_churn_segmentos": (228, 352),
    "16_previsto_observado": (400, 352),
    "16_segmento_fase": (222, 352),
}
# versões para a coluna A4 do report (657px), com fonte de 12–13px sem redução; saem como <nome>_a4.svg
A4 = {
    "16_churn_segmentos": (205, 176),
    "16_previsto_observado": (372, 215),
    "16_mapa_risco": (150, 242),
    # tempo de casa (notebook 16, seção 8)
    "16_tempo_de_casa": (540, 92),
    "16_segmento_fase": (195, 187),
}
SEM_TITULO = {"16_churn_segmentos", "16_previsto_observado", "16_mapa_risco", "16_tempo_de_casa", "16_segmento_fase"}
# rótulos de painel mais curtos onde o painel é estreito
TEXTOS_POR = {"16_segmento_fase": {"Anual com renovação ligada (P2)": "Anual ligado (P2)"}}
# linguagem do report: sem símbolo estatístico no eixo
TEXTOS = {
    "Risco previsto pelo modelo em 30/09 (p̂ médio)": "Risco previsto pelo modelo em 30/09 (média do segmento)",
    "Faixa de risco do cliente (tercil de p̂ no público)": "Terço de risco do cliente no seu público",
    "Anual com renovação ligada (P2)": "Anual, renovação ligada (P2)",
    "Churn observado em 60 dias (jan a mai/26)": "Saída observada em 60 dias (jan a mai/26)",
}


def gerar(nome, largura, altura, sufixo="", piso=PISO, soma=3):
    spec = json.loads((SPECS / f"{nome}.vl.json").read_text(encoding="utf-8"))
    spec = trocar(copy.deepcopy(spec), {**TEXTOS, **TEXTOS_POR.get(nome, {})})
    if nome in SEM_TITULO:
        spec.pop("title", None)
    tamanho(spec, largura, altura)
    fontes(spec, piso, soma)
    cfg = spec.setdefault("config", {})
    cfg["background"] = "#FFFFFF"
    cfg.setdefault("axis", {})["labelLimit"] = 320
    svg = vlc.vegalite_to_svg(json.dumps(spec), format_locale="pt-BR", time_format_locale="pt-BR")
    (OUT / f"{nome}{sufixo}.svg").write_text(svg, encoding="utf-8")
    return nome + sufixo


if __name__ == "__main__":
    for n, (w, h) in DECK.items():
        if (SPECS / f"{n}.vl.json").exists():
            print("ok", gerar(n, w, h))
        else:
            print("sem especificação:", n)
    for n, (w, h) in A4.items():
        print("ok", gerar(n, w, h, sufixo="_a4", piso=PISO_A4, soma=0))
