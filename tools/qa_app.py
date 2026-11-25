"""QA visual e funcional do app v2 com Playwright: percorre as 5 abas, mexe nos controles-chave, mede tempos e acusa erro de console/célula.

Uso: python tools/qa_app.py [--url http://localhost:2718] [--saida pasta_das_capturas]
Pré-requisito: o app no ar (`cd app && marimo run app.py --headless --no-token --port 2718`).
"""
import argparse
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ABAS = ["1 · Carteira", "2 · Ficha do cliente", "3 · O corte", "4 · O modelo", "5 · ROI"]


LARG = {"w": 1440}


def inteira(pg, caminho, alt=4600):
    """O marimo rola dentro de um contêiner: para capturar a aba inteira, aumenta a janela por um instante."""
    pg.set_viewport_size({"width": LARG["w"], "height": alt})
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(caminho))
    pg.set_viewport_size({"width": LARG["w"], "height": 900})
    pg.wait_for_timeout(300)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:2718")
    ap.add_argument("--largura", type=int, default=1440)
    ap.add_argument("--saida", default=str(Path(__file__).resolve().parents[1] / "outputs" / "qa_app"))
    a = ap.parse_args()
    out = Path(a.saida)
    out.mkdir(parents=True, exist_ok=True)
    erros, tempos = [], {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        LARG["w"] = a.largura
        pg = b.new_page(viewport={"width": a.largura, "height": 900})
        pg.on("console", lambda m: erros.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: erros.append(f"pageerror: {e}"))
        t0 = time.perf_counter()
        pg.goto(a.url)
        pg.wait_for_selector(".vzp canvas", timeout=30000)
        tempos["carga (aba 1 pronta)"] = time.perf_counter() - t0
        pg.wait_for_timeout(5500)  # deixa a abertura do pelotão tocar
        pg.screenshot(path=str(out / "01_carteira_topo.png"))
        inteira(pg, out / "01_carteira_inteira.png")
        for passo in ("Um score", "Cobertura", "Cupom", "Testes de canal", "Quem fica quieto"):
            pg.get_by_role("button", name=passo).first.click()
            pg.wait_for_timeout(2200)
            pg.locator(".vzp").screenshot(path=str(out / f"01_pelotao_{passo.replace(' ', '_')}.png"))
        # aba 2
        for i, (nome, marca) in enumerate([(ABAS[1], ".vz-fgrid"), (ABAS[2], ".vzc canvas, .vzc-t"), (ABAS[3], ".vz-roc"), (ABAS[4], ".vz-conta")], start=2):
            t1 = time.perf_counter()
            pg.get_by_role("tab", name=nome).click()
            pg.wait_for_selector(marca, timeout=15000)
            tempos[f"troca → {nome}"] = time.perf_counter() - t1
            pg.wait_for_timeout(1800)
            pg.screenshot(path=str(out / f"0{i}_{nome.split('·')[1].strip().replace(' ', '_')}_topo.png"))
            inteira(pg, out / f"0{i}_{nome.split('·')[1].strip().replace(' ', '_')}_inteira.png")
            if nome == ABAS[1]:
                for rot in ("C2", "C3"):  # troca de cliente-fio
                    pg.get_by_role("button", name=rot).first.click()
                    pg.wait_for_timeout(1800)
                    inteira(pg, out / f"02_ficha_{rot}.png")
                pg.get_by_role("button", name="Outro cliente").first.click()  # "Outro" sem escolha: não mostra ninguém
                pg.wait_for_timeout(1200)
                assert pg.locator(".vz-fgrid").count() == 0, "Outro cliente sem escolha não pode mostrar a ficha de outro cliente"
                pg.get_by_placeholder("Buscar por id").fill("rotina")
                pg.wait_for_timeout(600)
                inteira(pg, out / "02_ficha_Outro_busca.png", 1700)
                pg.get_by_role("button", name="Próxima").first.click()
                pg.locator(".vzl tbody tr").first.click()  # escolhe um da lista
                pg.wait_for_selector(".vz-fgrid", timeout=10000)
                pg.wait_for_timeout(1200)
                inteira(pg, out / "02_ficha_Outro_escolhido.png")
                pg.get_by_role("button", name="C1").first.click()
                pg.wait_for_selector(".vz-fgrid", timeout=10000)
                pg.wait_for_timeout(1200)
                t1 = time.perf_counter()
                pg.get_by_role("button", name="Gerar ao vivo com este prompt").click()
                pg.wait_for_selector("text=Modo demo", timeout=10000)
                tempos["gerar (modo demo)"] = time.perf_counter() - t1
                inteira(pg, out / "02_ficha_gerar_demo.png")
            if nome in (ABAS[2], ABAS[3], ABAS[4]):  # tabelas largas: a última coluna tem de aparecer sem rolagem horizontal
                larg = pg.evaluate("() => [...document.querySelectorAll('.vz-scroll')].map(e => [e.scrollWidth, e.clientWidth])")
                tempos[f"rolagem horizontal em {nome}"] = float(any(sw > cw + 1 for sw, cw in larg))
            if nome == ABAS[2]:
                sl = pg.locator(".vzc-range")
                for v, nm in ((0.15, "0_15"), (0.45, "0_45")):
                    sl.evaluate("(e, v) => { e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }", v)
                    pg.wait_for_timeout(800)
                    inteira(pg, out / f"03_corte_{nm}.png")
                pg.get_by_role("button", name="R$").click()
                pg.wait_for_timeout(800)
                pg.screenshot(path=str(out / "03_corte_brl.png"))
        b.close()
    print("tempos:", {k: round(v, 2) for k, v in tempos.items()})
    print("erros:", erros or "nenhum")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
