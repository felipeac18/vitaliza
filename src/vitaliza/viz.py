"""Tema Vitaliza para Altair, export SVG em pt-BR e registro de números em results.json.

Uso:
    from vitaliza import viz
    viz.save_svg(chart, "03_churn_mensal")          # outputs/figures/03_churn_mensal.svg
    viz.record("churn", {"media_2025": 0.0562})      # outputs/results/churn.json (fundido em results.json)
"""
from __future__ import annotations

import json
from pathlib import Path

import altair as alt
import numpy as np
import vl_convert as vlc

REPO = Path(__file__).resolve().parents[2]
FIG = REPO / "outputs" / "figures"
RES = REPO / "outputs" / "results"
FIG.mkdir(parents=True, exist_ok=True)
RES.mkdir(parents=True, exist_ok=True)
vlc.register_font_directory(str(REPO / "assets" / "fonts"))

# Tokens copiados de Marca Vitaliza/vitaliza_altair.py (fonte de verdade da marca)
DATA = {"retencao": "#00876A", "risco": "#C43B15", "valor": "#3A5BD9", "neutro": "#8A939C"}
PERSONAS = ["#C08000", "#6A4BC9", "#1C86B8", "#C2417F"]
INK, MUTED, LINE, SURFACE, RAISED = "#0D1B2A", "#4A5A68", "#DCE3DF", "#F5F8F6", "#FFFFFF"


@alt.theme.register("vitaliza", enable=True)
def vitaliza():
    return alt.theme.ThemeConfig({"config": {
        "background": RAISED, "font": "Archivo",
        "title": {"font": "Archivo", "fontSize": 18, "fontWeight": 700, "color": INK, "anchor": "start",
                  "subtitleColor": MUTED, "subtitleFontSize": 13},
        "axis": {"labelColor": MUTED, "titleColor": MUTED, "labelFontSize": 12, "titleFontSize": 12,
                 "gridColor": LINE, "domainColor": LINE, "tickColor": LINE, "labelFont": "Archivo",
                 "titleFont": "Archivo", "titleFontWeight": 600},
        "legend": {"labelColor": INK, "titleColor": MUTED, "labelFontSize": 12, "titleFontSize": 12,
                   "labelFont": "Archivo", "titleFont": "Archivo"},
        "header": {"labelFontSize": 13, "titleFontSize": 13, "labelFont": "Archivo", "labelColor": INK},
        "text": {"font": "Archivo", "fontSize": 12, "color": INK},
        "range": {"category": list(DATA.values())},
        "view": {"stroke": None}}})


def save_svg(chart: alt.TopLevelMixin, name: str) -> Path:
    """Exporta SVG estático com formatLocale/timeFormatLocale pt-BR."""
    spec = chart.to_json()
    svg = vlc.vegalite_to_svg(spec, format_locale="pt-BR", time_format_locale="pt-BR")
    out = FIG / f"{name}.svg"
    out.write_text(svg, encoding="utf-8")
    # especificação Vega-Lite com os dados embutidos: permite regerar o gráfico em outro tamanho (ex.: slide)
    (FIG / "specs").mkdir(exist_ok=True)
    (FIG / "specs" / f"{name}.vl.json").write_text(spec, encoding="utf-8")
    return out


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, float) and np.isnan(o):
        return None
    return o


def record(section: str, values: dict) -> Path:
    """Grava/atualiza outputs/results/<section>.json (cada notebook escreve só a sua seção)."""
    p = RES / f"{section}.json"
    cur = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    cur.update(_clean(values))
    p.write_text(json.dumps(cur, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def merge_results() -> Path:
    """Funde outputs/results/*.json em outputs/results.json (chave = seção)."""
    allr = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(RES.glob("*.json"))}
    out = REPO / "outputs" / "results.json"
    out.write_text(json.dumps(allr, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def pct(x, d=1):
    """0.0562 -> '5,6%' (pt-BR)."""
    return f"{x*100:.{d}f}%".replace(".", ",")
