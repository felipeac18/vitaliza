"""PDF -> PNG por página para QA visual. Uso: python tools/pdf_png.py arquivo.pdf pasta_saida [escala]"""
import sys
from pathlib import Path
import pypdfium2 as pdfium
pdf = pdfium.PdfDocument(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
scale = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
stem = "deck" if "Deck" in sys.argv[1] else "rep"
for i, page in enumerate(pdf):
    page.render(scale=scale).to_pil().save(out / f"{stem}_{i+1:02d}.png")
print(len(pdf), "páginas")
