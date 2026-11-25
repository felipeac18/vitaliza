"""Gera o Board Deck (HTML autocontido + PDF) e roda o QA.

Uso (a partir da raiz do projeto vitaliza):
    python reports/s10/decks/build_decks.py            # board_deck.html + board_deck.pdf + QA (_qa/)
    python reports/s10/decks/build_decks.py --demo     # preenche chaves faltantes com valores de EXEMPLO, só para testar layout (_qa/demo/)
    python reports/s10/decks/build_decks.py --no-pdf --no-qa
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from deck_engine import results as Rz  # noqa: E402
from deck_engine import render, qa  # noqa: E402

EXPECTED_SLIDES = 12  # capa + 6 + anexos A-E


def main(argv: list[str]) -> int:
    demo = "--demo" in argv
    out = HERE / "_qa" / "demo" if demo else HERE
    qa_dir = HERE / "_qa" / "demo" if demo else HERE / "_qa"
    out.mkdir(parents=True, exist_ok=True)
    if demo:
        n = Rz.apply_demo(HERE / "demo_values.json")
        print(f"[demo] {n} chaves preenchidas com valores de exemplo (NÃO usar no deck oficial)")
    import board_deck  # importa depois do demo (get() lê Rz.DATA)
    slides_html, cloud, n_slides = board_deck.build()
    html = render.page("Board Deck · Plano de Inteligência de Retenção · Vitaliza", slides_html, cloud)
    name = "board_deck_demo" if demo else "board_deck"
    hp = out / f"{name}.html"
    hp.write_text(html, encoding="utf-8")
    print(f"html: {hp} ({hp.stat().st_size / 1e6:.2f} MB, {n_slides} slides)")

    miss = sorted(Rz.MISSING)
    lines = ["# Chaves faltantes (placeholders âmbar no deck)\n", f"Total: {len(miss)} · gerado por build_decks.py{' (--demo)' if demo else ''}\n"]
    lines += [f"- `{k}` (×{Rz.MISSING[k]})" for k in miss]
    lines += ["\n# Derivadas de chaves existentes (trocar pela chave oficial quando existir)\n"] + [f"- {d}" for d in sorted(Rz.DERIVED)]
    (qa_dir / ("chaves_faltantes_demo.md" if demo else "chaves_faltantes.md")).write_text("\n".join(lines), encoding="utf-8")
    (qa_dir / "chaves_usadas.json").write_text(json.dumps(sorted(Rz.USED), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"chaves usadas: {len(Rz.USED)} · faltantes: {len(miss)} · derivadas: {len(Rz.DERIVED)}")

    if "--no-pdf" not in argv and not demo:
        r = render.export_pdf(hp, out / f"{name}.pdf", n_slides)
        print(f"pdf: {r['pdf']} · páginas {r['paginas']} (esperado {n_slides})")
    if "--no-qa" not in argv:
        rep = qa.run_qa(hp, qa_dir, EXPECTED_SLIDES)
        print(qa.summarize(rep))
        print(f"prancha-resumo: {qa_dir / 'prancha_resumo.png'}")
        return 0 if rep["ok"] else 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
