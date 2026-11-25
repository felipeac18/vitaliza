"""Confere a sintaxe dos .js do deck no Chromium (não há node nesta máquina).  python estilo/deck/sintaxe.py"""
from pathlib import Path
from playwright.sync_api import sync_playwright
A = Path(__file__).resolve().parent
arqs = sorted(list(A.glob("*.js")) + list((A / "tec").glob("*.js")))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); ruins = 0
    for f in arqs:
        e = pg.evaluate("s => { try { new Function(s); return null } catch (e) { return String(e) } }", f.read_text(encoding="utf-8"))
        if e: ruins += 1; print(f"{f.relative_to(A)}: {e}")
    b.close()
print("sintaxe ok" if not ruins else f"{ruins} arquivo(s) com erro")
