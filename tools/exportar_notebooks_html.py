"""Exporta os notebooks executados para HTML (código visível, com saídas) e monta o índice do avaliador.

Uso: python tools/exportar_notebooks_html.py
Saída: reports/s10/notebooks_html/<nome>.html e reports/s10/notebooks_html/index.html (tema claro, offline).

- Lê notebooks/*.ipynb já executados (tools/build_nb.py executa a partir dos .py); não reexecuta nada.
- Remove os <script src=http...> do nbconvert (require.js e MathJax em CDN) para o HTML abrir sem internet.
- Acrescenta uma barra no topo de cada página com o link de volta ao índice.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import nbformat
from nbconvert import HTMLExporter

REPO = Path(__file__).resolve().parents[1]
NB = REPO / "notebooks"
OUT = REPO / "reports" / "s10" / "notebooks_html"
LOGO = REPO / "reports" / "s10" / "vendor" / "vitaliza-lockup-color.svg"

# (arquivo, título, o que responde, status, grupo)
VIGENTE, SUBST = "vigente", "substituído"
NOTEBOOKS = [
    ("17_politica_v2", "Política v2: cortes, break-evens e lucro",
     "Quem recebe o quê, e quando o erro compensa: break-even da cobertura e do cupom, matriz de confusão em R$, payoff sob incerteza, "
     "testes com poder e o P&L de um ciclo de 60 dias.", VIGENTE, "Entrega final · núcleo de decisão"),
    ("18_validacao_v2", "Validação temporal em 3 dobras",
     "O modelo funciona fora do tempo? AUC agregado pré-registrado com IC, baselines, calibração k → k+1 e gatilho, SHAP agrupado "
     "(diz quando, não por quê), análise de erros e os 3 clientes reais.", VIGENTE, "Entrega final · núcleo de decisão"),
    ("19_desafiante", "Desafiante: tickets de suporte",
     "Vale trocar o modelo? LightGBM com tickets e ajuste temporal de árvores contra a régua pré-registrada de lucro e AUC. "
     "Veredito: o modelo de produção se mantém.", VIGENTE, "Entrega final · núcleo de decisão"),
    ("08_backtest", "Backtest do risco",
     "Escada logística → árvore → random forest → LightGBM, IPW e os 254, calibração, SHAP e variáveis de texto. "
     "A validação em 3 dobras (18) amplia este teste de ponto único.", VIGENTE, "Modelo de risco"),
    ("11_treino_final", "Score de produção de 30/09",
     "Como o score da carteira foi gerado (modelo do backtest + Platt de produção), robustez do modelo do plano e heatmaps fora do modelo.",
     VIGENTE, "Modelo de risco"),
    ("10_torneio_risco", "Torneio de motores no risco",
     "LLM zero-shot pode ser o motor de risco? LightGBM × Jev, GPT, Gemini e Haiku em AUC, custo e latência.", VIGENTE, "Modelo de risco"),
    ("16_segmentos_risco", "Segmentos de risco",
     "Persona, esporte e fase de tempo de casa na mesma árvore: onde o risco mora e como falar. É camada de leitura, não entra no score.",
     VIGENTE, "Modelo de risco"),
    ("13_avaliacao_genai", "GenAI: mensagens e guardrails",
     "Gerador escolhido, guardrails determinísticos, contrafactuais, juiz cego e custo por mensagem.", VIGENTE, "GenAI e texto"),
    ("09_torneio_extracao", "Torneio de extração do onboarding",
     "Regex ou LLM? Acerto nos 50 casos (referência gerada por IA, conferência humana pendente), McNemar e custo.", VIGENTE, "GenAI e texto"),
    ("07_piloto_extracao", "Piloto de extração",
     "Primeiro desenho da extração do onboarding: regex, prompt e custo.", VIGENTE, "GenAI e texto"),
    ("06_sinais_texto", "Sinais de texto por regex",
     "Lesão, intenção de sair e objetivo com prazo: o que o texto livre diz sobre quem sai.", VIGENTE, "GenAI e texto"),
    ("12_regra_pi", "Regra π da v1",
     "Primeira regra de lucro por cliente (curva de 3 políticas, torneio em R$). Substituída pela política v2.",
     SUBST + " por 17", "Versões anteriores"),
    ("14_experimentos", "Experimentos E1 a E3 da v1",
     "Desenho dos testes e do holdout com MDE e poder. Substituído pelos testes com poder da v2 (E1 a E4).",
     SUBST + " por 17", "Versões anteriores"),
    ("15_roi_bootstrap", "ROI da v1 por onda",
     "Fluxo de caixa e bootstrap da v1. Substituído pelo P&L por ciclo de 60 dias da v2.", SUBST + " por 17", "Versões anteriores"),
    ("01_qualidade", "Qualidade dos dados",
     "Inventário, fusos, formatos e contas internas.", VIGENTE, "Base de dados (EDA da S5)"),
    ("02_status_por_data", "Status por data e os três públicos",
     "Como a carteira vira P1, P2 e R, com reconciliação contra o enunciado.", VIGENTE, "Base de dados (EDA da S5)"),
    ("03_churn", "Churn por plano, canal e período",
     "Taxas de saída e diferença em diferenças do reajuste.", VIGENTE, "Base de dados (EDA da S5)"),
    ("04_clusters", "Personas de comportamento",
     "K-means, estabilidade, árvore e validação das quatro personas.", VIGENTE, "Base de dados (EDA da S5)"),
    ("05_campanha", "Campanha de 10/08",
     "Efeito por estrato, com IC e correção de Holm: de onde vêm os uplifts da política.", VIGENTE, "Base de dados (EDA da S5)"),
]

BARRA = """<div style="position:sticky;top:0;z-index:9;display:flex;gap:16px;align-items:center;padding:10px 20px;background:#0D1B2A;color:#fff;font:600 14px Archivo,Arial,sans-serif">
<a href="index.html" style="color:#00C389;text-decoration:none">&larr; Índice dos notebooks</a><span style="opacity:.8">{titulo}</span></div>"""


def gráficos_estaticos(nb) -> int:
    """Troca cada gráfico Altair (vega-embed via CDN) por SVG estático, para abrir sem internet."""
    import json
    import vl_convert as vlc
    n = 0
    for cell in nb.cells:
        for o in cell.get("outputs", []):
            h = o.get("data", {}).get("text/html")
            if not h or "vega-embed" not in h or "altair-viz" not in h:
                continue
            ini = h.rindex("})(") + 3
            fim = h.rindex(', {"mode"')
            spec = json.loads(h[ini:fim])
            o["data"] = {"text/html": '<div style="overflow-x:auto">' + vlc.vegalite_to_svg(spec) + "</div>"}
            n += 1
    return n


def exportar(nome: str, titulo: str) -> int:
    nb = nbformat.read(NB / f"{nome}.ipynb", as_version=4)
    gráficos_estaticos(nb)
    corpo, _ = HTMLExporter(template_name="lab").from_notebook_node(nb, resources={"metadata": {"name": f"{nome}"}})
    corpo = re.sub(r"<script[^>]*src=\"https?://[^\"]*\"[^>]*>\s*</script>", "", corpo, flags=re.S)
    corpo = re.sub(r"<title>.*?</title>", f"<title>{html.escape(nome)} · Vitaliza</title>", corpo, count=1, flags=re.S)
    corpo = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + BARRA.format(titulo=html.escape(f"{nome} · {titulo}")), corpo, count=1)
    if re.search(r"(?:src|href)=\"https?://", corpo):
        raise SystemExit(f"{nome}: sobrou referência externa (não abriria offline)")
    (OUT / f"{nome}.html").write_text(corpo, encoding="utf-8")
    return len(corpo)


def logo() -> str:
    svg = LOGO.read_text(encoding="utf-8")
    svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
    return svg


CSS = """
:root { --surface:#F5F8F6; --raised:#FFFFFF; --line:#DCE3DF; --ink:#0D1B2A; --muted:#4A5A68; --vital:#00C389; --vital-strong:#007653; --vital-soft:#D6F6E9; --pulso:#FF5A47; --sol:#FFC83D; }
@font-face { font-family:"Archivo"; src: local("Archivo"), url("../../../assets/fonts/Archivo.ttf"); font-weight:100 900; }
* { box-sizing:border-box; }
body { margin:0; background:var(--surface); color:var(--ink); font:16px/1.5 Archivo,"Helvetica Neue",Arial,sans-serif; }
header { background:var(--ink); color:#fff; padding:28px 16px; }
.wrap { max-width:1040px; margin:0 auto; padding:0 16px; }
header .wrap { display:flex; flex-direction:column; gap:10px; }
header svg { height:34px; width:auto; align-self:flex-start; }
header svg * { fill:#fff; }
h1 { margin:0; font-size:26px; line-height:1.2; }
header p { margin:0; color:#cfe3da; max-width:760px; }
main { padding:24px 0 48px; }
h2 { font-size:17px; margin:30px 0 10px; color:var(--vital-strong); text-transform:none; }
.card { background:var(--raised); border:1px solid var(--line); border-radius:10px; margin:0 0 10px; padding:14px 16px; display:grid; grid-template-columns:3.2rem 1fr auto; gap:6px 14px; align-items:start; }
.num { font-weight:700; font-size:22px; color:var(--vital-strong); }
.card h3 { margin:0; font-size:16px; }
.card p { margin:2px 0 0; color:var(--muted); font-size:14.5px; }
.tag { display:inline-block; border-radius:9999px; padding:2px 10px; font-size:12.5px; font-weight:600; white-space:nowrap; }
.tag.v { background:var(--vital-soft); color:var(--vital-strong); }
.tag.s { background:#FFE9E6; color:#A32C1B; }
.abrir { grid-column:2 / 4; font-weight:600; }
a { color:var(--vital-strong); }
a:focus-visible { outline:3px solid var(--sol); outline-offset:2px; }
.nota { background:var(--raised); border-left:4px solid var(--vital); padding:10px 14px; font-size:14.5px; color:var(--muted); }
@media (max-width:640px) { .card { grid-template-columns:2.4rem 1fr; } .tag { grid-column:2; justify-self:start; } .abrir { grid-column:2; } }
"""


def indice() -> str:
    blocos, atual = [], None
    for nome, titulo, resp, status, grupo in NOTEBOOKS:
        if grupo != atual:
            blocos.append(f"<h2>{html.escape(grupo)}</h2>")
            atual = grupo
        classe = "v" if status == VIGENTE else "s"
        blocos.append(
            f'<article class="card"><div class="num">{nome[:2]}</div><div><h3>{html.escape(titulo)}</h3><p>{html.escape(resp)}</p></div>'
            f'<span class="tag {classe}">{html.escape(status.capitalize())}</span>'
            f'<a class="abrir" href="{nome}.html">Abrir {nome}.html</a></article>')
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Notebooks da S10 · Vitaliza</title><style>{CSS}</style></head>
<body><header><div class="wrap">{logo()}<h1>Notebooks da entrega final (S10)</h1>
<p>Grupo 12 · MBA em IA e Dados · Inteli. Cada página abaixo é um notebook executado, com o código visível e todas as saídas. Os números vêm de <code>outputs/results.json</code>; funciona sem internet.</p></div></header>
<main><div class="wrap">
<p class="nota"><strong>Por onde começar:</strong> 18 (o modelo vale fora do tempo?), 17 (o que fazer com o score e quanto rende) e 19 (vale trocar o modelo?). Os notebooks marcados como substituídos ficam por rastreabilidade: os números vigentes estão nos 17 a 19.
Documentação do modelo: <code>docs/MODEL_CARD.md</code>.</p>
{''.join(blocos)}
</div></main></body></html>"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for nome, titulo, *_ in NOTEBOOKS:
        total += exportar(nome, titulo)
        print("ok", nome)
    (OUT / "index.html").write_text(indice(), encoding="utf-8")
    print(f"{len(NOTEBOOKS)} notebooks, {total / 1e6:.1f} MB; índice em {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
