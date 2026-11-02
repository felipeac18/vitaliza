"""Copia a v1 da S5 para as pastas de entrega (Entregaveis Semana 5/...).

- Negócios: PDF do report.
- Tecnologia: PDF do deck, deck em HTML autocontido (reveal.js + fontes locais), notebooks executados,
  results.json e um zip do repositório (git archive, sem dados brutos).
"""
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
S5 = REPO / "reports" / "s5"
OUT = REPO.parent / "Entregaveis Semana 5"
NEG, TEC = OUT / "Trilha de Negocios", OUT / "Trilha de Tecnologia"

shutil.copy2(S5 / "Vitaliza_S5_Customer_Segmentation_Report.pdf", NEG)
shutil.copy2(S5 / "Vitaliza_S5_EDA_Mini_Deck.pdf", TEC)

# deck HTML autocontido
d = TEC / "deck_html"
# sobrescreve no lugar (o OneDrive pode travar a remoção de pastas sincronizadas)
(d / "vendor").mkdir(parents=True, exist_ok=True)
for f in ["reveal.js", "reveal.css", "reset.css"]:
    shutil.copy2(S5 / "vendor" / f, d / "vendor")
(d / "fonts" / "static").mkdir(parents=True, exist_ok=True)
for f in (REPO / "assets" / "fonts" / "static").glob("*.ttf"):
    shutil.copy2(f, d / "fonts" / "static")
css = (S5 / "vitaliza-doc.css").read_text(encoding="utf-8").replace("../../assets/fonts/", "fonts/")
(d / "vitaliza-doc.css").write_text(css, encoding="utf-8")
shutil.copy2(S5 / "deck-layout.css", d)
shutil.copy2(S5 / "deck_s5.html", d / "index.html")

# notebooks executados e resultados
nb = TEC / "notebooks"
nb.mkdir(exist_ok=True)
for f in sorted((REPO / "notebooks").glob("*.ipynb")):
    shutil.copy2(f, nb)
shutil.copy2(REPO / "outputs" / "results.json", TEC)

# código do repositório (sem dados brutos: .gitignore)
subprocess.run(["git", "-C", str(REPO), "archive", "--format=zip", "-o", str(TEC / "vitaliza_repo.zip"), "HEAD"], check=True)
print("ok:", sorted(p.name for p in NEG.iterdir()), sorted(p.name for p in TEC.iterdir()))
