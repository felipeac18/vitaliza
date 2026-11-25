"""README gerado de results.json: links relativos existem (o teste evita recontar os testes, que o gerador faz)."""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))


def test_readme_links_relativos_existem():
    txt = (REPO / "README.md").read_text(encoding="utf-8")
    ruins = [a for a in re.findall(r"\]\(([^)#\s]+)\)", txt) if not a.startswith("http") and not (REPO / a).exists()]
    assert not ruins, ruins
