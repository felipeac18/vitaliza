"""Monta a pasta de entrega da S10 a partir dos artefatos finais do repositório.

Uso:  python tools/montar_entrega_s10.py [--destino "<.../Entregaveis Semana 10>"]

O que faz (idempotente; só escreve dentro de Trilha de Negocios/ e Trilha de Tecnologia/):
  Negócios   Board Deck (HTML), Plano de Intervenção (HTML), Modelo de ROI (xlsx)
  Tecnologia Apresentação executiva (HTML), Model card (MD → HTML autocontido),
             notebooks em HTML (pasta), código-fonte (zip do commit HEAD, sem dados)
Nenhum arquivo é gerado aqui: só copiado ou convertido. Rode depois dos builds.
"""
from __future__ import annotations

import argparse
import base64
import shutil
import subprocess
from pathlib import Path

import markdown

REPO = Path(__file__).resolve().parents[1]
DESTINO_PADRAO = REPO.parents[1] / "Entregaveis Semana 10"

NEGOCIOS = {
    "palco/saida/Vitaliza_Board_Deck.html": "Vitaliza_Board_Deck.html",
    "reports/s10/plano_v2/Plano_de_Intervencao_Vitaliza.html": "Vitaliza_Plano_de_Intervencao.html",
    "reports/s10/Vitaliza_S10_Modelo_ROI.xlsx": "Vitaliza_Modelo_de_ROI.xlsx",
}
TECNOLOGIA = {
    "palco/saida/Vitaliza_Apresentacao_Tecnologia.html": "Vitaliza_Apresentacao_Tecnologia.html",
}


def _fonte(nome: str) -> str:
    dados = (REPO / "assets" / "fonts" / "static" / nome).read_bytes()
    return base64.b64encode(dados).decode()


def model_card_html(destino: Path) -> None:
    md_html((REPO / "docs" / "MODEL_CARD.md"), destino / "Vitaliza_Model_Card.html",
            "Vitaliza · Model card", "Vitaliza · Trilha de Tecnologia · S10")


def md_html(origem: Path, alvo: Path, titulo: str, topo: str, links: dict[str, str] | None = None) -> None:
    md = origem.read_text(encoding="utf-8")
    for de, para in (links or {}).items():
        md = md.replace(de, para)
    corpo = markdown.markdown(md, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    css = f"""
@font-face{{font-family:Archivo;src:url(data:font/ttf;base64,{_fonte('Archivo-Regular.ttf')});font-weight:400}}
@font-face{{font-family:Archivo;src:url(data:font/ttf;base64,{_fonte('Archivo-Bold.ttf')});font-weight:700}}
:root{{--ink:#0D1B2A;--muted:#4A5A68;--line:#DCE3DF;--surface:#F5F8F6;--vital:#007653;--soft:#D6F6E9}}
body{{margin:0;background:var(--surface);color:var(--ink);font:16px/1.6 Archivo,system-ui,sans-serif}}
main{{max-width:880px;margin:0 auto;padding:56px 32px 96px;background:#fff;box-shadow:0 0 0 1px var(--line)}}
h1{{font-size:34px;line-height:1.15;margin:0 0 8px}} h2{{font-size:24px;margin:48px 0 12px;padding-top:16px;border-top:2px solid var(--soft)}}
h3{{font-size:18px;margin:28px 0 8px}} a{{color:var(--vital)}} p,li{{max-width:76ch}}
table{{border-collapse:collapse;width:100%;margin:16px 0;font-size:14px}} th,td{{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}}
th{{background:var(--surface);font-weight:700}} code{{font-size:13px;background:var(--surface);padding:1px 4px;border-radius:4px}}
pre{{background:var(--surface);padding:12px;overflow:auto;border-radius:8px}} blockquote{{margin:16px 0;padding:8px 16px;border-left:4px solid var(--vital);background:var(--soft)}}
.topo{{font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--vital);font-weight:700;margin-bottom:12px}}
"""
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{titulo}</title>
<style>{css}</style></head><body><main><div class="topo">{topo}</div>
{corpo}</main></body></html>"""
    alvo.write_text(html, encoding="utf-8")


def leia_me_html(raiz: Path) -> None:
    """00_LEIA-ME.md → 00_LEIA-ME.html, com os caminhos de arquivo virando links clicáveis."""
    links = {}
    for p in sorted(raiz.glob("Trilha de */*")):
        rel = p.relative_to(raiz).as_posix()
        if p.is_dir():
            rel += "/index.html"
        links[f"`{rel}`"] = f"[{rel}]({rel.replace(' ', '%20')})"
    md_html(raiz / "00_LEIA-ME.md", raiz / "00_LEIA-ME.html", "Vitaliza · Entrega S10",
            "Vitaliza · Grupo 12 · Semana 10", links)


def publicar_space_estatico(raiz: Path, repo_id: str) -> str:
    """Publica os HTMLs (e o Excel/notebooks) num Space estático; index = LEIA-ME."""
    from huggingface_hub import HfApi
    import tempfile
    api = HfApi()
    api.create_repo(repo_id, repo_type="space", space_sdk="static", private=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        shutil.copytree(raiz / "Trilha de Negocios", t / "Trilha de Negocios")
        shutil.copytree(raiz / "Trilha de Tecnologia", t / "Trilha de Tecnologia",
                        ignore=shutil.ignore_patterns("*.zip"))
        shutil.copy2(raiz / "00_LEIA-ME.html", t / "index.html")
        (t / "README.md").write_text("---\ntitle: Vitaliza S10 Entregaveis\nemoji: 🏃\ncolorFrom: green\n"
                                     "colorTo: blue\nsdk: static\npinned: false\n---\n", encoding="utf-8")
        c = api.upload_folder(folder_path=str(t), repo_id=repo_id, repo_type="space", delete_patterns=["*"],
                              commit_message="Entregáveis S10 (HTML)")
    return str(c)


def codigo_zip(destino: Path) -> None:
    alvo = destino / "Vitaliza_Codigo_Fonte.zip"
    subprocess.run(["git", "-C", str(REPO), "archive", "--format=zip", "--prefix=vitaliza/",
                    "-o", str(alvo), "HEAD"], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--destino", default=str(DESTINO_PADRAO))
    ap.add_argument("--publicar", action="store_true", help="publica os HTMLs no Space estático")
    a = ap.parse_args()
    raiz = Path(a.destino)
    neg, tec = raiz / "Trilha de Negocios", raiz / "Trilha de Tecnologia"
    for p in (neg, tec):
        p.mkdir(parents=True, exist_ok=True)
    for orig, nome in NEGOCIOS.items():
        shutil.copy2(REPO / orig, neg / nome)
    for orig, nome in TECNOLOGIA.items():
        shutil.copy2(REPO / orig, tec / nome)
    model_card_html(tec)
    nb = tec / "Notebooks"
    if nb.exists():
        shutil.rmtree(nb)
    shutil.copytree(REPO / "reports" / "s10" / "notebooks_html", nb)
    codigo_zip(tec)
    leia_me_html(raiz)
    if a.publicar:
        print("Space estático:", publicar_space_estatico(raiz, "FelipeCordeiro/vitaliza-s10-entregaveis"))
    for p in sorted(raiz.rglob("*")):
        if p.is_file() and "Notebooks" not in p.parts:
            print(f"{p.relative_to(raiz)}  ({p.stat().st_size/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
