"""Teste da geração ao vivo no app publicado (ou local): clientes em destaque × canais × repetições.

Clica "Gerar mensagem ao vivo" como uma pessoa faria e lê o selo da mensagem. Pronto = todas "Escrita agora pela IA"
(nenhum texto-padrão, erro ou revisão humana). Recarrega a página a cada `LIMITE_SESSAO` gerações (limite por sessão).

    python tools/teste_ao_vivo.py --url https://felipecordeiro-vitaliza-mod2-mba.hf.space --reps 3
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
CANAIS = ("E-mail", "WhatsApp", "Push")
LIMITE_SESSAO = 8
# busca que atravessa shadow DOM (as saídas do marimo ficam dentro de shadow roots)
DEEP = ("const deep = (sel, root = document, out = []) => { root.querySelectorAll(sel).forEach(e => out.push(e)); "
        "root.querySelectorAll('*').forEach(e => { if (e.shadowRoot) deep(sel, e.shadowRoot, out); }); return out; };")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="https://felipecordeiro-vitaliza-mod2-mba.hf.space")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--canais", default=",".join(CANAIS))
    ap.add_argument("--saida", default=str(REPO / "outputs" / "qa_app" / "teste_ao_vivo.json"))
    a = ap.parse_args()
    canais = a.canais.split(",")
    res, erros = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
        n_sessao = [LIMITE_SESSAO]

        def abrir():
            pg.goto(a.url)
            pg.wait_for_selector(".vz-capa", timeout=120000)
            pg.get_by_role("button", name="Abrir a ficha de um cliente").click()
            pg.wait_for_selector(".vzl-f", timeout=60000)
            n_sessao[0] = 0

        def escolher(i):
            pg.locator(".vzl-f").nth(i).click()
            pg.locator(".vz-c-msg, .vz-silencio").first.wait_for(timeout=60000)
            pg.wait_for_timeout(1500)

        abrir()
        titulos = [t.replace("\n", " ")[:80] for t in pg.locator(".vzl-f").all_inner_texts()]
        for i, titulo in enumerate(titulos):
            silencio = False
            for canal in canais:
                if silencio:
                    break
                for rep in range(a.reps):
                    if n_sessao[0] >= LIMITE_SESSAO:
                        abrir()
                    escolher(i)
                    if pg.locator(".vz-silencio").count():
                        res.append({"cliente": titulo, "canal": "-", "selo": "fica em silêncio (sem botão)", "ok": True})
                        print(i, "silêncio: sem geração (esperado)", flush=True)
                        silencio = True
                        break
                    pg.locator(".vzk button", has_text=canal).first.click()
                    pg.wait_for_function("() => { " + DEEP + f" return deep('.vz-c-msg .vz-lbl').some(e => e.textContent.includes({json.dumps(canal)})); }}", timeout=30000)
                    pg.wait_for_timeout(1200)
                    antes = pg.evaluate("() => { " + DEEP + " return deep('.vz-origem, .vz-aviso').map(e => e.textContent).join('|'); }")
                    t0 = time.perf_counter()
                    pg.get_by_role("button", name="Gerar mensagem ao vivo").click()
                    try:
                        pg.wait_for_function("antes => { " + DEEP + " const t = deep('.vz-origem, .vz-aviso').map(e => e.textContent).join('|'); "
                                             "return t !== antes && /Escrita agora|Texto-padrão seguro|Limite de|Teto diário|demonstração|não respondeu/.test(t); }",
                                             arg=antes, timeout=120000)
                    except Exception as e:  # noqa: BLE001
                        res.append({"cliente": titulo, "canal": canal, "selo": "SEM RESPOSTA: " + str(e)[:80], "ok": False})
                        print(i, canal, rep, "SEM RESPOSTA", flush=True)
                        continue
                    n_sessao[0] += 1
                    pg.wait_for_timeout(800)
                    origem = pg.locator(".vz-origem").first
                    selo = origem.locator("b").inner_text() if origem.count() else pg.locator(".vz-c-msg .vz-aviso").first.inner_text()
                    aviso = origem.locator("span").inner_text() if origem.count() else ""
                    txt = pg.locator(".vz-msgwrap").first.inner_text()[:220].replace("\n", " / ")
                    rastro = pg.locator(".vz-rastro li").all_inner_texts()
                    ok = selo.strip() == "Escrita agora pela IA"
                    res.append({"cliente": titulo, "canal": canal, "rep": rep + 1, "selo": selo, "aviso": aviso, "texto": txt,
                                "rastro": rastro, "segundos": round(time.perf_counter() - t0, 1), "ok": ok})
                    print(i, canal, rep + 1, "OK " if ok else "FALHA", selo, "|", aviso[:110], flush=True)
                    if not ok:
                        print("    rastro:", " || ".join(r.replace("\n", " ")[:160] for r in rastro), flush=True)
        b.close()
    gerados = [r for r in res if r["canal"] != "-"]
    n_ok = sum(r["ok"] for r in gerados)
    Path(a.saida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.saida).write_text(json.dumps({"url": a.url, "quando": time.strftime("%Y-%m-%d %H:%M"), "geracoes": len(gerados),
                                         "ok": n_ok, "resultados": res, "erros_pagina": erros}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"RESUMO: {n_ok} de {len(gerados)} escritas agora pela IA, sem revisão humana nem texto-padrão · erros de página: {len(erros)}")
    return 0 if n_ok == len(gerados) else 1


if __name__ == "__main__":
    raise SystemExit(main())
