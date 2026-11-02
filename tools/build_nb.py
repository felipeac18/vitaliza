"""Converte notebooks/src_*.py (células '# %%' e '# %% [markdown]') em .ipynb e executa com nbclient.
Uso: python tools/build_nb.py notebooks/01_qualidade.py [...]"""
import sys, re
from pathlib import Path
import nbformat
from nbclient import NotebookClient

REPO = Path(__file__).resolve().parents[1]

def py_to_nb(path: Path):
    txt = path.read_text(encoding="utf-8")
    parts = re.split(r"^# %%(.*)$", txt, flags=re.M)
    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    head = parts[0].strip()
    if head:
        nb.cells.append(nbformat.v4.new_code_cell(head))
    for tag, body in zip(parts[1::2], parts[2::2]):
        body = body.strip("\n")
        if "[markdown]" in tag:
            md = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in body.splitlines())
            nb.cells.append(nbformat.v4.new_markdown_cell(md))
        elif body.strip():
            nb.cells.append(nbformat.v4.new_code_cell(body))
    return nb

for a in sys.argv[1:]:
    p = Path(a).resolve()
    nb = py_to_nb(p)
    NotebookClient(nb, timeout=1800, kernel_name="python3", resources={"metadata": {"path": str(p.parent)}}).execute()
    out = p.with_suffix(".ipynb")
    nbformat.write(nb, out)
    print("ok", out.name)
