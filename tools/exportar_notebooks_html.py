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

sys.path.insert(0, str(Path(__file__).resolve().parent))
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
    ("20_drivers", "Drivers por segmento: o que dá para testar hoje",
     "Três hipóteses de driver [H] (Estúdio, Ciclista, Corredor de prova) confrontadas com o dado, com a regra do veredito declarada "
     "antes de rodar. Sustenta o §3 do Plano de Intervenção.", VIGENTE, "Entrega final · núcleo de decisão"),
    ("21_canonicos", "Números canônicos: uma fonte para todos os entregáveis",
     "LTV, quadrante de cada segmento, viés de calibração, travas da GenAI, custo de reposição e a sensibilidade de φ: cada número "
     "disputado vira uma chave, com a definição e a frase que Board Deck, Plano, Excel e app copiam.", VIGENTE,
     "Entrega final · núcleo de decisão"),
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
    ("15_roi_bootstrap", "ROI da v1: fluxo de caixa por ciclo",
     "Fluxo de caixa e bootstrap da v1. Substituído pelo P&L por ciclo de 60 dias da v2 (17).", SUBST + " por 17", "Versões anteriores"),
    ("22_perfil_assinantes", "Quem são os assinantes (perfil por segmento)",
     "Os pagantes de 30/09 descritos antes de olhar quem saiu: idade, sexo, região, canal, relógio, objetivo, plano e uso, e o que "
     "cada segmento tem de diferente do resto. Grava perfil_segmentos, usado no slide de pessoas do Board Deck e no Plano. Autor: Luca Gatti.",
     VIGENTE, "Base de dados (EDA da S5)"),
    ("01_qualidade", "Qualidade dos dados",
     "Inventário, fusos, formatos e contas internas.", VIGENTE, "Base de dados (EDA da S5)"),
    ("02_status_por_data", "Status por data e os três públicos",
     "Como a carteira vira P1, P2 e R, com reconciliação contra o enunciado.", VIGENTE, "Base de dados (EDA da S5)"),
    ("03_churn", "Churn por plano, canal e período",
     "Taxas de saída e diferença em diferenças do reajuste.", VIGENTE, "Base de dados (EDA da S5)"),
    ("04_clusters", "Personas de comportamento",
     "K-means, estabilidade, árvore e validação das quatro personas.", VIGENTE, "Base de dados (EDA da S5)"),
    ("23_robustez_kmeans", "Robustez das personas (k-means)",
     "As personas sobrevivem a outras variáveis e a outro k? Quatro versões comparadas; base da decisão 126.", VIGENTE, "Base de dados (EDA da S5)"),
    ("05_campanha", "Campanha de 10/08",
     "Efeito por estrato, com IC e correção de Holm: de onde vêm os uplifts da política.", VIGENTE, "Base de dados (EDA da S5)"),
]

SANS = """<style>{FONTES}body,.jp-Notebook,.jp-RenderedHTMLCommon,.jp-RenderedText,.jp-OutputArea,.jp-InputPrompt,.jp-OutputPrompt,.jp-RenderedHTMLCommon *:not(code):not(pre):not(.highlight *){font-family:Archivo,"Helvetica Neue",Helvetica,Arial,"Segoe UI",system-ui,sans-serif!important}
svg text{font-family:Archivo,"Helvetica Neue",Arial,sans-serif!important}.jp-RenderedHTMLCommon table{font-variant-numeric:tabular-nums}.jp-OutputArea-output{overflow-x:auto}</style>"""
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
            o["data"] = {"text/html": '<div style="overflow-x:auto">' + vlc.vegalite_to_svg(spec, format_locale="pt-BR", time_format_locale="pt-BR") + "</div>"}
            n += 1
    return n


def exportar(nome: str, titulo: str) -> int:
    nb = nbformat.read(NB / f"{nome}.ipynb", as_version=4)
    gráficos_estaticos(nb)
    corpo, _ = HTMLExporter(template_name="lab").from_notebook_node(nb, resources={"metadata": {"name": f"{nome}"}})
    corpo = re.sub(r"<script[^>]*src=\"https?://[^\"]*\"[^>]*>\s*</script>", "", corpo, flags=re.S)
    corpo = re.sub(r"<title>.*?</title>", f"<title>{html.escape(nome)} · Vitaliza</title>", corpo, count=1, flags=re.S)
    from doc_editorial import fontes_css
    corpo = corpo.replace("</head>", SANS.replace("{FONTES}", fontes_css(("Regular", "SemiBold", "Bold"))) + "</head>", 1)
    corpo = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + BARRA.format(titulo=html.escape(f"{nome} · {titulo}")), corpo, count=1)
    if re.search(r"(?:src|href)=\"https?://", corpo):
        raise SystemExit(f"{nome}: sobrou referência externa (não abriria offline)")
    (OUT / f"{nome}.html").write_text(corpo, encoding="utf-8")
    return len(corpo)


def logo() -> str:
    svg = LOGO.read_text(encoding="utf-8")
    svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
    return svg


CSS_INDICE = """
.grupo{font:400 12.5px/1 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--verde-txt);margin:48px 0 0;padding-top:14px;border-top:2px solid var(--tinta)}
.nb{display:grid;grid-template-columns:3.4rem minmax(0,1fr) auto;gap:4px 18px;padding:18px 0;border-bottom:1px solid var(--fio);align-items:start}
.nb .num{font:800 34px/1 var(--sans);letter-spacing:-.03em;color:var(--verde-txt);font-variant-numeric:tabular-nums}
.nb h3{margin:2px 0 4px;font:700 18px/1.25 var(--sans)}
.nb p{margin:0;color:var(--sec);font-size:15.5px;line-height:1.5}
.nb .abrir{grid-column:2 / 4;margin-top:8px;font:600 14px/1.3 var(--sans)}
.tag{font:400 11.5px/1 var(--mono);letter-spacing:.1em;text-transform:uppercase;border:1px solid var(--verde-txt);color:var(--verde-txt);border-radius:999px;padding:6px 12px;white-space:nowrap}
.tag.s{border-color:var(--coral-txt);color:var(--coral-txt);border-style:dashed}
.sem-toc .wrap,.folio .in{max-width:960px}
@media (max-width:640px){.nb{grid-template-columns:2.6rem minmax(0,1fr)}.nb .num{font-size:28px}.tag{grid-column:2;justify-self:start;margin-top:6px}.nb .abrir{grid-column:2}}
"""


def indice() -> str:
    from doc_editorial import CSS_BASE, JS, fontes_css, logo_svg
    blocos, atual = [], None
    for nome, titulo, resp, status, grupo in NOTEBOOKS:
        if grupo != atual:
            blocos.append(f'<div class="grupo">{html.escape(grupo)}</div>')
            atual = grupo
        classe = "" if status == VIGENTE else " s"
        blocos.append(
            f'<article class="nb"><div class="num">{nome[:2]}</div><div><h3>{html.escape(titulo)}</h3><p>{html.escape(resp)}</p></div>'
            f'<span class="tag{classe}">{html.escape(status.capitalize())}</span>'
            f'<a class="abrir" href="{nome}.html">Abrir {nome}.html &rarr;</a></article>')
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Notebooks da S10 · Vitaliza</title><style>{fontes_css()}{CSS_BASE}{CSS_INDICE}</style></head>
<body class="sem-toc"><header class="folio"><div class="in">{logo_svg()}<span>Notebooks</span><span class="ctx">Grupo 12 · S10</span></div></header>
<div class="wrap"><main>
<div class="olho">Entrega final · Tecnologia</div>
<h1>Os notebooks, executados</h1>
<p class="lead">Cada página é um notebook com o <strong>código visível e todas as saídas</strong>. Os números vêm de <code>outputs/results.json</code>; abre sem internet.</p>
<p><strong>Por onde começar:</strong> o 18 (o modelo vale fora do tempo?), o 17 (o que fazer com o score e quanto rende) e o 19 (vale trocar o modelo?). Os marcados como substituídos ficam por rastreabilidade: os números vigentes estão nos 17 a 22. A documentação do modelo é o <a href="../Vitaliza_Model_Card.html">Model card</a>.</p>
{''.join(blocos)}
<footer>Grupo 12 · MBA em IA e Dados · Inteli · S10</footer></main></div></body></html>"""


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
