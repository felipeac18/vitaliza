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

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from doc_editorial import pagina_md  # noqa: E402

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


def _kpis_model_card() -> list[dict]:
    """Números em destaque do topo do model card: todos lidos de results.json."""
    import json
    d = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
    pt = lambda x, k=1: f"{x * 100:.{k}f}%".replace(".", ",")
    n3 = lambda x: f"{x:.3f}".replace(".", ",")
    auc, ic = d["validacao"]["agregado"]["lgbm"]["auc"], d["validacao"]["agregado"]["lgbm"]["auc_ic"]
    pc = d["validacao"]["precisao_cupom"]
    return [
        {"v": n3(auc), "t": "AUC agregado, 3 dobras", "ic": f"IC95% {n3(ic[0])} a {n3(ic[1])}"},
        {"v": pt(pc["manchete"]), "t": "Precisão do cupom", "ic": f"break-even {pt(pc['break_even'])}"},
        {"v": pt(d["validacao"]["shap_agrupado"]["participacao"]["carteira_30_09"]["calendário"], 0), "t": "Do peso é calendário",
         "ic": "diz quando, não por quê"},
        {"v": f"+{d['canonicos']['vies_calibracao']['manchete_pp']:.1f}".replace(".", ","), "t": "p.p. de viés de calibração",
         "ic": "gatilho em 2,0 p.p."},
    ]


def model_card_html(destino: Path) -> None:
    md_html((REPO / "docs" / "MODEL_CARD.md"), destino / "Vitaliza_Model_Card.html",
            "Vitaliza · Model card", "Vitaliza · Trilha de Tecnologia · S10", secao="Model card", kpis=_kpis_model_card(),
            olho="Model card · risco de churn")


def md_html(origem: Path, alvo: Path, titulo: str, topo: str, links: dict[str, str] | None = None, secao: str = "",
            kpis: list[dict] | None = None, olho: str = "") -> None:
    md = origem.read_text(encoding="utf-8")
    for de, para in (links or {}).items():
        md = md.replace(de, para)
    alvo.write_text(pagina_md(md, titulo, topo, secao, kpis, olho), encoding="utf-8")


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
