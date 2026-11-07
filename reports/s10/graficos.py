"""Gráficos próprios do Plano de Intervenção (S10), no tamanho da coluna A4 (≈ 657 px), fontes ≥ 12 px nativas.

Lê outputs/results.json (seção roi) e grava SVG + especificação Vega-Lite em outputs/figures.
Uso: python reports/s10/graficos.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from vitaliza import viz  # noqa: E402
from vitaliza.viz import DATA, MUTED  # noqa: E402

R = json.loads(viz.merge_results().read_text(encoding="utf-8"))
fc = R["roi"]["fluxo_caixa_mensal"]
NOMES = {"pessimista": "Pessimista", "base": "Base", "otimista": "Otimista"}
COR = {"Pessimista": DATA["risco"], "Base": DATA["valor"], "Otimista": DATA["retencao"]}

linhas = [{"Cenário": NOMES[k], "mes": m, "acum_mil": a / 1000}
          for k, v in fc.items() for m, a in zip(v["mes"], v["acumulado"])]
df = pd.DataFrame(linhas)
esc = alt.Scale(domain=list(COR), range=list(COR.values()))
linha = alt.Chart(df).mark_line(strokeWidth=2.5).encode(
    x=alt.X("mes:Q", title="Mês depois de 30/09 (1 = outubro de 2026)", axis=alt.Axis(values=[1, 3, 6, 9, 12, 15, 18, 21, 23])),
    y=alt.Y("acum_mil:Q", title="Caixa acumulado da onda (R$ mil)"),
    color=alt.Color("Cenário:N", scale=esc, legend=alt.Legend(orient="top", title=None)))
fim = df[df.mes == 23]
rot = alt.Chart(fim).mark_text(align="left", dx=6, fontSize=12, fontWeight=600).encode(
    x="mes:Q", y="acum_mil:Q", color=alt.Color("Cenário:N", scale=esc, legend=None),
    text=alt.Text("acum_mil:Q", format=",.0f"))
zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=MUTED).encode(y="y:Q")
h12 = alt.Chart(pd.DataFrame({"x": [12]})).mark_rule(color=MUTED, strokeDash=[4, 3]).encode(x="x:Q")
h12t = alt.Chart(pd.DataFrame({"x": [12], "t": ["horizonte de 12 meses"]})).mark_text(
    align="right", dx=-5, dy=-4, baseline="top", fontSize=12, color=MUTED).encode(x="x:Q", y=alt.value(4), text="t:N")
ch = alt.layer(zero, h12, linha, rot, h12t).properties(width=560, height=215)
viz.save_svg(ch, "16_caixa_acumulado")
print("ok 16_caixa_acumulado")


# ------------------------------------------------------------------------------------------------------------------
# Regera gráficos existentes (specs dos notebooks) no tamanho da coluna A4: largura total ≤ 650 px com fontes ≥ 12 px
# nativas (sem a ampliação do svg(), que faz rótulos colidirem). O título interno sai (a página tem o seu); a linha
# "Fonte:" do subtítulo vira legenda em outputs/figures/s10/captions.json.
# ------------------------------------------------------------------------------------------------------------------
import copy  # noqa: E402
import re  # noqa: E402

import vl_convert as vlc  # noqa: E402

SPECS = REPO / "outputs" / "figures" / "specs"
OUT = REPO / "outputs" / "figures" / "s10"
OUT.mkdir(parents=True, exist_ok=True)
ALVO = 648


def _escala_larguras(o, f, pai=None):
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k == "width" and isinstance(v, (int, float)) and pai != "mark":
                o[k] = max(40, round(v * f))
            else:
                _escala_larguras(v, f, k)
    elif isinstance(o, list):
        for v in o:
            _escala_larguras(v, f, pai)


def _piso_fontes(o, piso=12):
    if isinstance(o, dict):
        for k, v in o.items():
            if k.endswith("FontSize") or k == "fontSize":
                if isinstance(v, (int, float)):
                    o[k] = max(v, piso)
            else:
                _piso_fontes(v, piso)
    elif isinstance(o, list):
        for v in o:
            _piso_fontes(v, piso)


def _ajuste(nome, spec):
    if nome == "08_auc_modelos":  # três painéis lado a lado não cabem com rótulos: empilha
        spec["vconcat"] = spec.pop("hconcat")
        for p in spec["vconcat"]:
            p["height"], p["width"] = 70, 420
    if nome == "05_anual_parado_vs_ativo":
        spec["spec"]["width"] = 230
    if nome == "15_roi_bootstrap":  # nunca "100,0%": o bootstrap diz "> 99,9%" quando todas as simulações dão lucro
        def _t(o):
            if isinstance(o, dict):
                for k_, v_ in o.items():
                    if k_ == "text" and isinstance(v_, str):
                        o[k_] = v_.replace("= 100,0%", "> 99,9%").replace("= 0,0%", "< 0,1%")
                    elif isinstance(v_, str) and k_ == "title":
                        o[k_] = v_.replace("= 100,0%", "> 99,9%").replace("= 0,0%", "< 0,1%")
                    else:
                        _t(v_)
            elif isinstance(o, list):
                for v_ in o:
                    _t(v_)
        _t(spec)
    if nome == "12_curva_lucro_politicas":
        spec["vconcat"][1]["encoding"]["color"]["legend"]["title"] = "Destinos de Siegel [H]"
    return spec


def regenerar(nome, extra=None, alvo=ALVO):
    base = json.loads((SPECS / f"{nome}.vl.json").read_text(encoding="utf-8"))
    titulo = base.pop("title", None)
    fonte = None
    if isinstance(titulo, dict):
        sub = titulo.get("subtitle", [])
        sub = [sub] if isinstance(sub, str) else sub
        fonte = next((s for s in sub if s.startswith("Fonte:")), None)
    base = _ajuste(nome, base)
    if extra:
        extra(base)
    _piso_fontes(base)
    for f in [1.0, .95, .9, .85, .8, .75, .7, .65, .6, .55, .5, .45, .4]:
        spec = copy.deepcopy(base)
        _escala_larguras(spec, f)
        svg = vlc.vegalite_to_svg(json.dumps(spec), format_locale="pt-BR", time_format_locale="pt-BR")
        w = float(re.search(r'<svg[^>]*\swidth="([\d.]+)"', svg).group(1))
        if w <= alvo:
            break
    (OUT / f"{nome}.svg").write_text(svg, encoding="utf-8")
    (OUT / "specs").mkdir(exist_ok=True)
    (OUT / "specs" / f"{nome}.vl.json").write_text(json.dumps(spec), encoding="utf-8")
    return {"fonte": fonte.replace("Fonte: ", "") if fonte else None, "largura": w, "fator": f}


def _alturas(**kw):
    """Fixa alturas por painel: chaves 'topo' (spec inteira), 'v0', 'v1' (painéis de vconcat) ou 'spec' (facet)."""
    def f(sp):
        if "topo" in kw:
            sp["height"] = kw["topo"]
        for i, h in enumerate([kw.get("v0"), kw.get("v1")]):
            if h and "vconcat" in sp:
                sp["vconcat"][i]["height"] = h
        if "spec" in kw:
            sp["spec"]["height"] = kw["spec"]
        if "todos" in kw and "vconcat" in sp:
            for p_ in sp["vconcat"]:
                p_["height"] = kw["todos"]
    return f


def _shap(sp):
    sp["width"] = 220
    enc = sp.get("encoding", {})
    if "y" in enc:
        enc["y"].setdefault("axis", {})["labelLimit"] = 345
    sp["height"] = 165


# nome -> (ajuste, largura total máxima)
PLANO = {
    "05_forest_resumo": (None, ALVO),
    "05_anual_parado_vs_ativo": (_alturas(spec=130), ALVO),
    "08_auc_modelos": (_alturas(todos=48), ALVO),
    "08_shap_global": (_shap, 640),
    "12_curva_lucro_politicas": (_alturas(v0=170, v1=60), ALVO),
    "12_lucro_motores": (None, ALVO),
    "12_precisao_recall": (_alturas(topo=215), ALVO),
    "12_sensibilidade": (_alturas(topo=230), ALVO),
    "14_poder_experimentos": (_alturas(topo=125), ALVO),
    "15_roi_bootstrap": (_alturas(todos=42), ALVO),
}
caps = {}
for nm, (aj, al) in PLANO.items():
    caps[nm] = regenerar(nm, aj, al)
    print("regerado", nm, caps[nm])
(OUT / "captions.json").write_text(json.dumps(caps, ensure_ascii=False, indent=1), encoding="utf-8")
