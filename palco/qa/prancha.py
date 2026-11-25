"""Prancha rápida: junta PNGs (glob) em grade 2 colunas, 960×540 cada. python qa/prancha.py 'padrão' saída.png"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
fs = sorted(Path('qa/_olhar').glob(sys.argv[1])); W, H, C = 960, 540, 2
pr = Image.new('RGB', (C * W, ((len(fs) + C - 1) // C) * H), (7, 17, 28)); dr = ImageDraw.Draw(pr)
for i, f in enumerate(fs):
    x, y = (i % C) * W, (i // C) * H
    pr.paste(Image.open(f).convert('RGB').resize((W, H)), (x, y)); dr.text((x + 6, y + 4), f.stem, fill=(255, 210, 94))
pr.save(sys.argv[2]); print(len(fs))
