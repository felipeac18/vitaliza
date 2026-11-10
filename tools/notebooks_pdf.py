"""Junta os notebooks executados (01 a 07) num único PDF legível, para quem não abre .ipynb (ex.: Google Drive).

Uso: python tools/notebooks_pdf.py <saida.pdf>
Cada notebook vira HTML (nbconvert), é impresso em A4 pelo Chromium (os gráficos Altair renderizam via vega-embed)
e os PDFs são concatenados atrás de uma capa com o índice.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

REPO = Path(__file__).resolve().parents[1]
NBS = sorted((REPO / "notebooks").glob("0[1-7]_*.ipynb")) + sorted((REPO / "notebooks").glob("16_*.ipynb"))  # S5 (com a segmentação v3); a S10 passa a lista dela
TITULOS = {
    "16_segmentos_risco": "Segmentação unificada (v3): persona, esporte e risco na mesma árvore",
    "01_qualidade": "Qualidade dos dados: inventário, fusos, formatos, contas internas",
    "02_status_por_data": "Status por data e os três públicos (reconciliação com o enunciado)",
    "03_churn": "Churn por plano, canal e período; diferença em diferenças do reajuste",
    "04_clusters": "Personas de comportamento: k-means, estabilidade, árvore, validação",
    "05_campanha": "Campanha de 10/08 por estrato, com IC, Holm e agosto revisto em R$",
    "06_sinais_texto": "Sinais de texto por regex: lesão, intenção de sair, objetivo com prazo",
    "07_piloto_extracao": "Piloto de extração do onboarding: regex, prompt e custo",
    "08_backtest": "Backtest do risco: logística → árvore → RF → LightGBM, IPW, calibração, SHAP",
    "09_torneio_extracao": "Torneio de extração: regex × Jev × GPT × Gemini × Haiku nos 50 rótulos cegos",
    "10_torneio_risco": "Torneio de motores de decisão no risco: LightGBM × LLMs, custo e latência",
    "11_treino_final": "Score de produção de 30/09, treino do plano como robustez, heatmaps",
    "12_regra_pi": "Regra π, curva de lucro de 3 políticas, torneio em R$, carteira de 30/09",
    "13_avaliacao_genai": "GenAI: mensagens, guardrails, contrafactuais, juiz cego e custo",
    "14_experimentos": "Desenho dos 3 experimentos (E1, E2, E3) e do holdout, com MDE e poder",
    "15_roi_bootstrap": "ROI: fluxo de caixa por renovação e bootstrap de P(lucro > 0)",
}
CAPA_S5 = ("Vitaliza · EDA em código", "Notebooks executados da Semana 5 (MBA em IA e Dados · Inteli · Módulo 2). O código-fonte "
           "completo e reproduzível está em Vitaliza_S5_Codigo.zip. Todo número do report e do deck vem de outputs/results.json, "
           "gravado por estes notebooks.")
CSS = """
@page { size: A4; margin: 14mm 12mm; }
body { font-family: Archivo, Arial, sans-serif; }
.jp-Cell, .jp-OutputArea-output { break-inside: auto; }
.jp-RenderedImage, .vega-embed { break-inside: avoid; }
pre { white-space: pre-wrap !important; word-break: break-word; }
"""


def capa(out: Path, paginas: list[tuple[str, int]], titulo: str = CAPA_S5[0], texto: str = CAPA_S5[1]):
    linhas = "".join(f"<tr><td>{n}</td><td>{TITULOS.get(n, '')}</td><td style='text-align:right'>{p}</td></tr>" for n, p in paginas)
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>
    @page {{ size: A4; margin: 0; }} body {{ margin: 0; font-family: Archivo, Arial, sans-serif; color: #0D1B2A; }}
    .c {{ background: #0D1B2A; color: #fff; padding: 28mm 20mm 14mm; }} h1 {{ font: italic 800 34px/1.1 Archivo, Arial; margin: 0 0 4mm; }}
    p {{ color: #C9D3DC; font-size: 15px; }} .b {{ padding: 10mm 20mm; }} table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    td {{ border-bottom: 1px solid #DCE3DF; padding: 3mm 2mm; vertical-align: top; }} td:first-child {{ font-family: monospace; white-space: nowrap; }}
    </style></head><body><div class="c"><h1>{titulo}</h1>
    <p>{texto}</p></div>
    <div class="b"><table><tr><td><b>Notebook</b></td><td><b>Conteúdo</b></td><td style='text-align:right'><b>Página</b></td></tr>{linhas}</table></div></body></html>"""
    f = out.with_suffix(".html"); f.write_text(html, encoding="utf-8")
    return f


def main(destino: Path, nbs: list[Path] | None = None, capa_txt: tuple[str, str] = CAPA_S5):
    nbs = nbs or NBS
    tmp = Path(tempfile.mkdtemp())
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "html", "--output-dir", str(tmp), *map(str, nbs)],
                   check=True, capture_output=True)
    partes = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        for nb in nbs:
            h = tmp / f"{nb.stem}.html"
            pg.goto(h.as_uri())
            pg.add_style_tag(content=CSS)
            pg.wait_for_load_state("networkidle")
            pg.wait_for_timeout(2500)  # vega-embed desenha depois do load
            pdf = tmp / f"{nb.stem}.pdf"
            pg.pdf(path=str(pdf), print_background=True, prefer_css_page_size=True)
            partes.append((nb.stem, pdf))
        # capa com o índice de páginas
        ini, idx = 2, []
        for nome, pdf in partes:
            idx.append((nome, ini)); ini += len(PdfReader(str(pdf)).pages)
        c = capa(tmp / "capa.pdf", idx, *capa_txt)
        pg.goto(c.as_uri()); pg.pdf(path=str(tmp / "capa.pdf"), print_background=True, prefer_css_page_size=True)
        b.close()
    w = PdfWriter()
    for f in [tmp / "capa.pdf"] + [p for _, p in partes]:
        for page in PdfReader(str(f)).pages:
            w.add_page(page)
    w.write(str(destino))
    print("ok", destino, sum(len(PdfReader(str(p)).pages) for _, p in partes) + 1, "páginas")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
