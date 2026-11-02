"""Monta a pasta de entrega da S10 só com o que o professor precisa.

Entregaveis Semana 10/
  00_LEIA-ME.md                                         (links: app no Space, GitHub, vídeo)
  Trilha de Negocios/Vitaliza_S10_Plano_Intervencao.pdf
                     Vitaliza_S10_Plano_Intervencao_HTML.zip
                     Vitaliza_S10_Modelo_ROI.xlsx
  Trilha de Tecnologia/Vitaliza_S10_Notebooks.pdf     (08 a 15 executados, legíveis no Drive)
                       Vitaliza_S10_Model_Card.md
                       Vitaliza_S10_Codigo.zip         (código reproduzível, sem dados brutos)
                       Vitaliza_S10_Demo.mp4           (quando existir)

Notas internas (NOTAS_REVISAO_FELIPE.md) ficam no repositório, não na entrega.
Uso: python tools/package_s10.py   (com o commit feito; o zip de código sai do HEAD)
"""
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
S10 = REPO / "reports" / "s10"
OUT = REPO.parent / "Entregaveis Semana 10"
NEG, TEC = OUT / "Trilha de Negocios", OUT / "Trilha de Tecnologia"
NEG.mkdir(parents=True, exist_ok=True)
TEC.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(REPO / "tools"))
faltando = []


def copia(origem: Path, destino: Path):
    if origem.exists():
        shutil.copy2(origem, destino)
    else:
        faltando.append(str(origem.relative_to(REPO)))


# 1. Negócios
copia(S10 / "Plano_Intervencao_S10.pdf", NEG / "Vitaliza_S10_Plano_Intervencao.pdf")
copia(S10 / "Vitaliza_ROI_S10.xlsx", NEG / "Vitaliza_S10_Modelo_ROI.xlsx")
html = S10 / "Plano_Intervencao_S10.html"
if html.exists():
    with zipfile.ZipFile(NEG / "Vitaliza_S10_Plano_Intervencao_HTML.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(html, "Vitaliza_S10_Plano_Intervencao/index.html")
        for f in (S10 / "assets").rglob("*") if (S10 / "assets").exists() else []:
            if f.is_file():
                z.write(f, Path("Vitaliza_S10_Plano_Intervencao") / f.relative_to(S10))
else:
    faltando.append("reports/s10/Plano_Intervencao_S10.html")

# 2. Tecnologia
import notebooks_pdf  # noqa: E402
nbs = sorted((REPO / "notebooks").glob("1[0-5]_*.ipynb")) + sorted((REPO / "notebooks").glob("0[89]_*.ipynb"))
nbs = sorted(nbs)
notebooks_pdf.main(TEC / "Vitaliza_S10_Notebooks.pdf", nbs,
                   ("Vitaliza · modelo, decisão e GenAI em código",
                    "Notebooks executados da Semana 10 (MBA em IA e Dados · Inteli · Módulo 2): backtest, torneio de motores, "
                    "score de produção, regra π, GenAI, experimentos e ROI. Todo número do Plano de Intervenção, do Excel e do "
                    "app vem de outputs/results.json, gravado por estes notebooks."))
copia(REPO / "docs" / "model_card.md", TEC / "Vitaliza_S10_Model_Card.md")
copia(REPO / "outputs" / "video" / "Vitaliza_S10_Demo.mp4", TEC / "Vitaliza_S10_Demo.mp4")
CODIGO = ["README.md", "decisoes.md", "premissas.json", "requirements.txt", "pytest.ini", ".gitignore", ".github", "src",
          "notebooks", "tests", "tools", "docs", "app", "outputs/results.json", "outputs/results", "outputs/figures",
          "outputs/piloto", "outputs/custos_api.jsonl"]
subprocess.run(["git", "-C", str(REPO), "archive", "--format=zip", "--prefix=vitaliza/",
                "-o", str(TEC / "Vitaliza_S10_Codigo.zip"), "HEAD", "--", *CODIGO], check=True)

# 3. Leia-me
(OUT / "00_LEIA-ME.md").write_text(f"""# Vitaliza · Entrega da Semana 10

MBA em IA e Dados · Inteli · Módulo 2 · Felipe Cordeiro

## Onde está cada coisa
- **App (Marimo no Hugging Face):** https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba
- **Código (GitHub):** https://github.com/felipeac18/vitaliza
- **Trilha de Negócios:** Plano de Intervenção (PDF; HTML no zip) e modelo de ROI em Excel (6 abas, fórmulas vivas).
- **Trilha de Tecnologia:** notebooks 08–15 executados (PDF), model card, código reproduzível (zip, sem dados brutos)
  e vídeo de demonstração.

## Ideia central
A mesma mensagem segura um assinante e acorda outro: o lucro da retenção está em saber a quem falar, com o quê,
e a quem calar. O estrato decide se contatar e a oferta; o risco (LightGBM) ordena a fila; a persona decide como
falar; a GenAI escreve a mensagem com guardrails; cada motor foi escolhido por teste, não por marca.

## Como os números se amarram
Todo número do PDF, do Excel e do app sai de `outputs/results.json`, gravado pelos notebooks. O Excel tem uma aba
de checks que confere o próprio P&L contra o Python.
""" + ("\n## Pendências deste rascunho\n" + "\n".join(f"- {f}" for f in faltando) + "\n" if faltando else ""), encoding="utf-8")
print("ok:", {p.name: sorted(x.name for x in p.iterdir()) for p in (OUT, NEG, TEC)})
print("faltando:", faltando)
