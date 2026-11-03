"""Monta a pasta de entrega da S5 só com o que o professor precisa, sem duplicados.

Entregaveis Semana 5/
  00_LEIA-ME.pdf
  Trilha de Negocios/Vitaliza_S5_Customer_Segmentation_Report.pdf
                     Vitaliza_S5_Video_Negocios.mp4      (vídeo explicativo, ~3 min; tools/gravar_video_s5.py)
  Trilha de Tecnologia/Vitaliza_S5_Video_Tecnologia.mp4  (vídeo explicativo, ~3 min)
  Trilha de Tecnologia/Vitaliza_S5_EDA_Mini_Deck.pdf
                       Vitaliza_S5_EDA_Notebooks.pdf      (notebooks executados, legíveis no Drive)
                       Vitaliza_S5_Mini_Deck_HTML.zip     (deck em reveal.js, autocontido)
                       Vitaliza_S5_Codigo.zip             (código reproduzível, sem dados brutos)

Notas internas (Revisao_Grupo.md, decisoes.md) ficam no repositório, não na entrega.
Uso: python tools/package_s5.py   (rodar depois de reports/s5/build.py --pdf e com o commit feito)
"""
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from pypdf import PdfReader

REPO = Path(__file__).resolve().parents[1]
S5 = REPO / "reports" / "s5"
OUT = REPO.parent / "Entregaveis Semana 5"
NEG, TEC = OUT / "Trilha de Negocios", OUT / "Trilha de Tecnologia"
NEG.mkdir(parents=True, exist_ok=True)
TEC.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(S5))
sys.path.insert(0, str(REPO / "tools"))

VIDEO_NEG, VIDEO_TEC = "Vitaliza_S5_Video_Negocios.mp4", "Vitaliza_S5_Video_Tecnologia.mp4"
ESPERADOS = {
    OUT: {"00_LEIA-ME.pdf", "Trilha de Negocios", "Trilha de Tecnologia"},
    NEG: {"Vitaliza_S5_Customer_Segmentation_Report.pdf", VIDEO_NEG},
    TEC: {"Vitaliza_S5_EDA_Mini_Deck.pdf", "Vitaliza_S5_EDA_Notebooks.pdf", "Vitaliza_S5_Mini_Deck_HTML.zip",
          "Vitaliza_S5_Codigo.zip", VIDEO_TEC},
}

# 1. PDFs principais
shutil.copy2(S5 / "Vitaliza_S5_Customer_Segmentation_Report.pdf", NEG)
shutil.copy2(S5 / "Vitaliza_S5_EDA_Mini_Deck.pdf", TEC)

# 1b. Vídeos explicativos (gerados por tools/gravar_video_s5.py em outputs/video/, fora do git)
VID = REPO / "outputs" / "video"
for nome, pasta in ((VIDEO_NEG, NEG), (VIDEO_TEC, TEC)):
    if (VID / nome).exists():
        shutil.copy2(VID / nome, pasta)
    elif not (pasta / nome).exists():
        print(f"aviso: {nome} não encontrado; rode tools/gravar_video_s5.py")

# 2. Notebooks num PDF só
import notebooks_pdf  # noqa: E402
notebooks_pdf.main(TEC / "Vitaliza_S5_EDA_Notebooks.pdf")

# 3. Deck HTML autocontido, zipado
tmp = Path(tempfile.mkdtemp()) / "deck_html"
(tmp / "vendor").mkdir(parents=True)
(tmp / "fonts" / "static").mkdir(parents=True)
for f in ["reveal.js", "reveal.css", "reset.css"]:
    shutil.copy2(S5 / "vendor" / f, tmp / "vendor")
for f in (REPO / "assets" / "fonts" / "static").glob("*.ttf"):
    shutil.copy2(f, tmp / "fonts" / "static")
(tmp / "vitaliza-doc.css").write_text((S5 / "vitaliza-doc.css").read_text(encoding="utf-8")
                                      .replace("../../assets/fonts/", "fonts/"), encoding="utf-8")
shutil.copy2(S5 / "deck-layout.css", tmp)
shutil.copy2(S5 / "deck_s5.html", tmp / "index.html")
with zipfile.ZipFile(TEC / "Vitaliza_S5_Mini_Deck_HTML.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in tmp.rglob("*"):
        if f.is_file():
            z.write(f, Path("Vitaliza_S5_Mini_Deck_HTML") / f.relative_to(tmp))

# 4. Código: só o que reproduz a análise (sem documentos gerados, versões antigas nem dados brutos)
CODIGO = ["README.md", "decisoes.md", "requirements.txt", "pytest.ini", ".gitignore", ".github", "src", "notebooks",
          "tests", "tools", "docs", "outputs/results.json", "outputs/results", "outputs/figures", "outputs/piloto",
          "assets/fonts/Archivo.ttf", "assets/fonts/Archivo-Italic.ttf", "assets/fonts/JetBrainsMono.ttf"]
subprocess.run(["git", "-C", str(REPO), "archive", "--format=zip", "--prefix=vitaliza/",
                "-o", str(TEC / "Vitaliza_S5_Codigo.zip"), "HEAD", "--", *CODIGO], check=True)

# 5. Leia-me (precisa das contagens de páginas)
import build  # noqa: E402  (gera HTML a partir de results.json)
def _duracao(mp4: Path) -> str:
    """Duração m:ss lida do próprio arquivo (ffmpeg), para o leia-me."""
    import re
    import imageio_ffmpeg
    if not mp4.exists():
        return "~3 min"
    err = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(mp4)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+)", err)
    return f"{int(m.group(1)) * 60 + int(m.group(2))}:{m.group(3)}" if m else "~3 min"


paginas = {"paginas_report": len(PdfReader(str(NEG / "Vitaliza_S5_Customer_Segmentation_Report.pdf")).pages),
           "paginas_deck": len(PdfReader(str(TEC / "Vitaliza_S5_EDA_Mini_Deck.pdf")).pages),
           "paginas_nb": len(PdfReader(str(TEC / "Vitaliza_S5_EDA_Notebooks.pdf")).pages),
           "video_neg": VIDEO_NEG, "video_tec": VIDEO_TEC,
           "dur_video_neg": _duracao(NEG / VIDEO_NEG), "dur_video_tec": _duracao(TEC / VIDEO_TEC)}
html = S5 / "leiame.html"
html.write_text(build.env.get_template("leiame.html.j2").render(**paginas), encoding="utf-8")
print(build.to_pdf(html, OUT / "00_LEIA-ME.pdf"))

# 6. Remove o que sobrou de versões anteriores da pasta (duplicados e notas internas)
for pasta, nomes in ESPERADOS.items():
    for item in pasta.iterdir():
        if item.name not in nomes:
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
            else:
                item.unlink()
            print("removido:", item.relative_to(OUT), "(ainda existe)" if item.exists() else "")
print("ok:", {p.name: sorted(x.name for x in p.iterdir()) for p in ESPERADOS})
