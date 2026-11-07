"""Monta o Plano de Intervenção de Risco (Churn) com ROI (S10, Negócios): HTML e PDF A4.

Mesmo padrão da S5: todo número passa por R("secao.chave") (outputs/results.json) ou P("chave.campo") (premissas.json);
o build falha alto se uma chave não existir. O QA mede overflow, títulos, rodapé, piso de fonte dos gráficos (12 px)
e das tabelas (14 px).

Uso:
    python tools/resultados_s10.py     # seção plano_s10 (uma vez, ou quando a carteira mudar)
    python reports/s10/graficos.py     # gráficos próprios da S10
    python reports/s10/build.py --pdf
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import jinja2

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))

# Reaproveita a infraestrutura da S5 (R, formatadores, svg com piso de fonte, PDF + QA)
_spec = importlib.util.spec_from_file_location("build_s5", REPO / "reports" / "s5" / "build.py")
b5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b5)
R, USED, n, pct, pp, ic, num, svg, logo = (b5.R, b5.USED, b5.n, b5.pct, b5.pp, b5.ic, b5.num, b5.svg, b5.logo)
NB = " "  # espaço sem quebra: "R$ 33,8 mil" não parte entre linhas


def brl(x, d=0):
    return b5.brl(x, d).replace("R$ ", "R$" + NB)
_br = b5._br
PREM = json.loads((REPO / "premissas.json").read_text(encoding="utf-8"))["premissas"]
USED_P: set[str] = set()


def P(path: str):
    """Busca 'chave.campo' em premissas.json; falha alto se não existir."""
    cur = PREM
    for part in path.split("."):
        cur = cur[part]
    USED_P.add(path)
    return cur


def has(path: str) -> bool:
    """True se a chave existe em results.json (não conta como citada)."""
    cur = b5.RESULTS
    for part in path.split("."):
        if isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                return False
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False
    return True


def mil(x, d=1, sinal=False):
    """R$ 42,4 mil (negativo com − antes do R$)."""
    s = "R$" + NB + _br(f"{abs(x) / 1000:,.{d}f}") + NB + "mil"
    if x < 0:
        return "−" + s
    return ("+" + s) if (sinal and x > 0) else s


def k(x, d=1, sinal=False):
    """Número em milhares sem unidade (para colunas 'R$ mil'): −16,5."""
    s = _br(f"{abs(x) / 1000:,.{d}f}")
    if x < 0:
        return "−" + s
    return ("+" + s) if (sinal and x > 0) else s


def icn(lo, hi, d=3):
    f = lambda v: _br(f"{v:.{d}f}").replace("-", "−")  # noqa: E731
    return f"[{f(lo)}; {f(hi)}]"


def ppv(x, d=1):
    """Valor já em pontos percentuais (ex.: mde_pp = 2,86) -> '2,9 p.p.'."""
    return _br(f"{x:.{d}f}").replace("-", "−") + " p.p."


def limpa(s):
    """Texto de results.json para o leitor: tira referências de código entre parênteses e capitaliza."""
    s = re.sub(r"\s*\([^()]*[a-z_0-9]+\.[a-z_0-9]+[^()]*\)", "", str(s)).strip()
    return s[:1].upper() + s[1:]


def plucro(x):
    """P(lucro > 0) sem arredondar para 100%: '> 99,9%' ou '< 0,1%' nos extremos."""
    if x >= 0.9995:
        return "&gt; 99,9%"
    if x <= 0.0005:
        return "&lt; 0,1%"
    return pct(x, 1)


def acento(s):
    """Rótulos internos (conteudo, recomeco_leve) para texto de leitor."""
    m = {"conteudo": "conteúdo", "recomeco_leve": "recomeço leve", "primeiro_passo": "primeiro passo",
         "proximo_nivel": "próximo nível", "porta_aberta": "porta aberta"}
    return m.get(str(s), str(s).replace("_", " "))


def janela_dias():
    """Dias da janela da campanha (inclusivo), a partir de campanha.janela_inicio e janela_fim."""
    from datetime import date
    a, b = date.fromisoformat(R("campanha.janela_inicio")), date.fromisoformat(R("campanha.janela_fim"))
    return (b - a).days


def pers():
    from vitaliza import mensagens
    return mensagens.PERSONAS


env = jinja2.Environment(loader=jinja2.FileSystemLoader([HERE / "templates", HERE]), autoescape=False,
                         undefined=jinja2.StrictUndefined)
CAPS = json.loads((REPO / "outputs" / "figures" / "s10" / "captions.json").read_text(encoding="utf-8"))
env.filters["limpa"] = limpa
env.globals.update(caps=CAPS, R=R, P=P, has=has, n=n, pct=pct, pp=pp, ic=ic, brl=brl, num=num, svg=svg, logo=logo, mil=mil, k=k,
                   icn=icn, ppv=ppv, personas=pers, janela_dias=janela_dias, plucro=plucro, acento=acento)

QA_EXTRA = """() => {
  const out = [];
  const pgs = [...document.querySelectorAll('.page:not(.cover)')];
  pgs.forEach((pg, i) => {
    const h = pg.querySelector('h1');
    if (!h) out.push({pagina: i + 1, sem_titulo: true});
    else {
      const lh = parseFloat(getComputedStyle(h).lineHeight);
      const linhas = Math.round(h.getBoundingClientRect().height / lh);
      if (linhas > 3) out.push({pagina: i + 1, titulo_linhas: linhas});
    }
    if (!pg.querySelector('footer .source')) out.push({pagina: i + 1, sem_fonte_rodape: true});
    if (!pg.querySelector('footer .pgnum')) out.push({pagina: i + 1, sem_numero: true});
    const sem = [...pg.querySelectorAll('figure')].filter(f => !f.closest('.page').querySelector('footer .source'));
    if (sem.length) out.push({pagina: i + 1, figura_sem_fonte: sem.length});
    pg.querySelectorAll('table td, table th').forEach(c => {
      const fs = parseFloat(getComputedStyle(c).fontSize);
      if (fs < 13.95) out.push({pagina: i + 1, tabela_fonte: fs, texto: c.textContent.slice(0, 30)});
    });
    pg.querySelectorAll('.body p, .body li').forEach(c => {
      const fs = parseFloat(getComputedStyle(c).fontSize);
      if (fs < 13.95) out.push({pagina: i + 1, texto_fonte: fs, texto: c.textContent.slice(0, 30)});
    });
  });
  return out;
}"""


def render(tpl: str, out: str) -> Path:
    html = env.get_template(tpl).render().replace("p.p..", "p.p.")
    p = HERE / out
    p.write_text(html, encoding="utf-8")
    return p


def qa_pdf(html: Path, pdf: Path) -> dict:
    from playwright.sync_api import sync_playwright
    import pypdfium2 as pdfium
    res = b5.to_pdf(html, pdf)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 794, "height": 1123})
        page.goto(html.as_uri())
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(1000)
        extra = page.evaluate(QA_EXTRA)
        npag = page.evaluate("document.querySelectorAll('.page').length")
        b.close()
    res["extra"] = extra
    res["paginas_html"] = npag
    res["paginas_pdf"] = len(pdfium.PdfDocument(str(pdf)))
    return res


if __name__ == "__main__":
    rep = render("plano.html.j2", "Plano_Intervencao_S10.html")
    (HERE / "numeros_usados.json").write_text(
        json.dumps({"results": sorted(USED), "premissas": sorted(USED_P)}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("html ok", rep.name, "| números citados:", len(USED), "results +", len(USED_P), "premissas")
    if "--pdf" in sys.argv:
        r = qa_pdf(rep, HERE / "Plano_Intervencao_S10.pdf")
        print(json.dumps(r, ensure_ascii=False, indent=1))
        ok = not r["overflow"] and not r["extra"] and r["paginas_html"] == r["paginas_pdf"]
        print("QA:", "OK" if ok else "FALHOU", "|", r["paginas_pdf"], "páginas")
