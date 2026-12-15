"""QA visual e funcional do app de duas abas (Capa e Cliente) com Playwright.

Percorre o caminho de um avaliador: capa (girar o 3D) -> "Abrir a ficha de um cliente" -> cliente 1 -> resumo -> canal WhatsApp ->
"Gerar mensagem ao vivo" -> rastro das etapas -> cliente "Fica em silêncio". Mede tempos, confere o que cada passo deve mostrar e acusa
erro de console ou de célula. Sai com código 1 se algo falhar.

Uso: python tools/qa_app.py [--url http://localhost:2719] [--saida pasta] [--sem-gerar] [--deck]
  --sem-gerar  não aperta o botão de geração (com chave de API, cada geração custa cerca de US$ 0,001)
  --deck       grava também as cinco telas da Apresentação de Tecnologia (palco/estilo/deck/tec/app/aba1..5.jpg, 840 × 473)
Pré-requisito: o app no ar (`cd app && marimo run app.py --headless --no-token --port 2719`). Sem OPENROUTER_API_KEY no
ambiente do app, o botão roda em modo demonstração e o QA confere o aviso em vez do rastro.
"""
import argparse
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
DECK_APP = REPO / "palco" / "estilo" / "deck" / "tec" / "app"
ROLA = "() => document.querySelector('.overflow-y-auto') || document.scrollingElement"
SEM_MENUS = "[data-testid=notebook-actions-dropdown],div.fixed.right-8{display:none!important}"  # menu e sumário flutuante do marimo fora das telas do deck
ANIMA_MS = 3000  # as entradas dos painéis (3D, farol, barras) terminam em cerca de 3 s


def topo_em(pg, seletor: str, folga: int = 24) -> None:
    """Rola o contêiner do marimo até o elemento ficar no alto da janela (o locator enxerga dentro dos painéis anywidget)."""
    bx = pg.locator(seletor).first.bounding_box()
    if bx:
        pg.evaluate(f"d => {{ ({ROLA})().scrollTop += d; }}", bx["y"] - folga)
    pg.wait_for_timeout(400)


def girar_3d(pg, seletor: str = ".vz3-c") -> None:
    """Arrasta o painel 3D da esquerda para a direita (o painel gira com o arraste)."""
    c = pg.locator(seletor).first
    c.scroll_into_view_if_needed()
    bx = c.bounding_box()
    if not bx:
        return
    y = bx["y"] + bx["height"] * 0.55
    pg.mouse.move(bx["x"] + bx["width"] * 0.35, y)
    pg.mouse.down()
    pg.mouse.move(bx["x"] + bx["width"] * 0.62, y - 30, steps=30)
    pg.mouse.up()
    pg.wait_for_timeout(1200)


def inteira(pg, caminho: Path, largura: int, alt: int = 4200) -> None:
    """O marimo rola dentro de um contêiner: para capturar a página inteira, aumenta a janela por um instante."""
    pg.set_viewport_size({"width": largura, "height": alt})
    pg.wait_for_timeout(600)
    pg.screenshot(path=str(caminho))
    pg.set_viewport_size({"width": largura, "height": 900})
    pg.wait_for_timeout(300)


def tela_deck(pg, nome: str, seletor: str, folga: int = 24) -> None:
    """Uma tela do app para o slide 7 da Apresentação de Tecnologia: janela 1280 × 720 (16:9), reduzida para 840 × 473."""
    from PIL import Image
    pg.add_style_tag(content=SEM_MENUS)
    pg.set_viewport_size({"width": 1280, "height": 720})
    pg.wait_for_timeout(500)
    topo_em(pg, seletor, folga)
    pg.mouse.move(1270, 700)
    pg.wait_for_timeout(ANIMA_MS)
    bruto = DECK_APP / f"_{nome}.png"
    pg.screenshot(path=str(bruto))
    Image.open(bruto).convert("RGB").resize((840, 473), Image.LANCZOS).save(DECK_APP / f"{nome}.jpg", quality=86, optimize=True)
    bruto.unlink()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:2719")
    ap.add_argument("--largura", type=int, default=1440)
    ap.add_argument("--saida", default=str(REPO / "outputs" / "qa_app"))
    ap.add_argument("--sem-gerar", action="store_true")
    ap.add_argument("--deck", action="store_true")
    a = ap.parse_args()
    out = Path(a.saida)
    out.mkdir(parents=True, exist_ok=True)
    erros, falhas, tempos = [], [], {}

    def confere(cond, msg):
        if not cond:
            falhas.append(msg)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=d3d11", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": a.largura, "height": 900})
        pg.on("console", lambda m: erros.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: erros.append(f"pageerror: {e}"))

        # ---- capa
        t0 = time.perf_counter()
        pg.goto(a.url)
        pg.wait_for_selector(".vz-capa", timeout=60000)
        pg.wait_for_selector(".vz3-c", timeout=30000)
        tempos["carga (capa pronta)"] = time.perf_counter() - t0
        abas = pg.get_by_role("tab").all_inner_texts()
        confere([x.strip() for x in abas] == ["Capa", "Cliente"], f"abas esperadas: Capa e Cliente; vistas: {abas}")
        pg.wait_for_timeout(ANIMA_MS)
        pg.screenshot(path=str(out / "01_capa_topo.png"))
        girar_3d(pg)
        pg.locator(".vz3").first.screenshot(path=str(out / "01_capa_3d_girado.png"))
        inteira(pg, out / "01_capa_inteira.png", a.largura)
        if a.deck:
            tela_deck(pg, "aba1", ".vz3", 40)
            pg.set_viewport_size({"width": a.largura, "height": 900})

        # ---- cliente: seletor
        t1 = time.perf_counter()
        pg.get_by_role("button", name="Abrir a ficha de um cliente").click()
        pg.wait_for_selector(".vzl-f", timeout=30000)
        tempos["capa → cliente"] = time.perf_counter() - t1
        destaques = pg.locator(".vzl-f").all_inner_texts()
        confere(len(destaques) == 3, f"esperados 3 clientes em destaque; vistos {len(destaques)}")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(out / "02_seletor.png"))
        if a.deck:
            tela_deck(pg, "aba2", ".vzl", 170)
            pg.set_viewport_size({"width": a.largura, "height": 900})

        # ---- cliente 1: resumo
        t1 = time.perf_counter()
        pg.locator(".vzl-f").first.click()
        pg.wait_for_selector(".vz-pass", timeout=30000)
        pg.wait_for_selector(".vz-duo", timeout=30000)
        tempos["escolher cliente → resumo"] = time.perf_counter() - t1
        for sel, nome in ((".vz-c-risco", "risco"), (".vz-tres", "três cartões"), (".vz-c-prompt", "prompt"), (".vz-c-msg", "mensagem")):
            confere(pg.locator(sel).count() > 0, f"cliente 1 sem {nome} ({sel})")
        prompt = pg.locator(".vz-c-prompt").inner_text().lower()
        for bloco in ("segmento", "score", "variáveis"):
            confere(bloco in prompt, f"o prompt do cliente 1 não mostra o bloco '{bloco}'")
        pg.wait_for_timeout(ANIMA_MS)
        inteira(pg, out / "03_cliente1_inteira.png", a.largura)
        if a.deck:
            tela_deck(pg, "aba3", ".vz-tres", 60)
            pg.set_viewport_size({"width": a.largura, "height": 900})

        # ---- canal WhatsApp
        t1 = time.perf_counter()
        pg.locator(".vzk button", has_text="WhatsApp").first.click()
        pg.wait_for_function("() => [...document.querySelectorAll('.vz-c-msg .vz-lbl')].some(e => /WhatsApp/.test(e.textContent))", timeout=20000)
        tempos["troca de canal → WhatsApp"] = time.perf_counter() - t1
        pg.wait_for_timeout(1200)
        topo_em(pg, ".vz-duo")
        pg.screenshot(path=str(out / "04_whatsapp_antes.png"))

        # ---- gerar ao vivo
        if not a.sem_gerar:
            t1 = time.perf_counter()
            pg.get_by_role("button", name="Gerar mensagem ao vivo").click()
            pg.wait_for_function("() => document.querySelector('.vz-rastro') || [...document.querySelectorAll('.vz-aviso')].some(e => /demonstração|Limite|Teto|não respondeu/.test(e.textContent))",
                                 timeout=90000)
            tempos["gerar ao vivo"] = time.perf_counter() - t1
            pg.wait_for_timeout(1500)
            ao_vivo = pg.locator(".vz-rastro").count() > 0
            tempos["geração foi ao vivo (1) ou demo (0)"] = float(ao_vivo)
            if ao_vivo:
                etapas = pg.locator(".vz-rastro li").all_inner_texts()
                confere(len(etapas) >= 4, f"rastro com {len(etapas)} etapas (esperadas ao menos 4)")
                txt = pg.locator(".vz-c-msg").inner_text()
                confere("[NOME CLIENTE]" in txt or "{nome}" not in txt, "a mensagem mostra {nome} cru")
            topo_em(pg, ".vz-duo")
            pg.screenshot(path=str(out / "05_whatsapp_gerada.png"))
            inteira(pg, out / "05_cliente1_gerada_inteira.png", a.largura)
            if a.deck and ao_vivo:
                tela_deck(pg, "aba4", ".vz-duo", 24)
                tela_deck(pg, "aba5", ".vz-rastro", 300)
                pg.set_viewport_size({"width": a.largura, "height": 900})

        # ---- cliente "Fica em silêncio"
        topo_em(pg, ".vzl")
        t1 = time.perf_counter()
        pg.locator(".vzl-f", has_text="Fica em silêncio").first.click()
        pg.wait_for_selector(".vz-silencio", timeout=30000)
        tempos["cliente em silêncio"] = time.perf_counter() - t1
        confere(pg.locator(".vz-c-prompt").count() == 0, "o cliente em silêncio não pode ter prompt nem botão de gerar")
        pg.wait_for_timeout(ANIMA_MS)
        inteira(pg, out / "06_silencio_inteira.png", a.largura)

        # ---- busca inexistente
        pg.locator(".vzl-busca input, input.vzl-busca").first.fill("u_inexistente")
        pg.wait_for_timeout(1200)
        pg.screenshot(path=str(out / "07_busca_vazia.png"))
        b.close()
    print("tempos:", {k: round(v, 2) for k, v in tempos.items()})
    print("falhas:", falhas or "nenhuma")
    print("erros de console:", erros or "nenhum")
    print("capturas em:", out)
    return 1 if (erros or falhas) else 0


if __name__ == "__main__":
    sys.exit(main())
