"""Monta a pasta de entrega da S10 a partir dos artefatos finais do repositório.

Uso:  python tools/montar_entrega_s10.py [--destino "<.../Entregaveis Semana 10>"]

O que faz (idempotente; só escreve dentro de Trilha de Negocios/ e Trilha de Tecnologia/):
  Negócios   Board Deck (HTML), Plano de Intervenção (HTML), Modelo de ROI (xlsx)
  Tecnologia Apresentação executiva (HTML), Model card (MD → HTML autocontido),
             notebooks em HTML (pasta), código-fonte (zip do commit HEAD, sem dados)
O 00_LEIA-ME.md é gerado aqui (durações das aulas por ffprobe, abas do Excel lidas do próprio xlsx).
Só entregáveis entram na pasta: arquivos internos (HANDOFF, PLANO, DIREÇÃO DE ARTE) nunca são copiados nem listados.
Rode depois dos builds.
"""
from __future__ import annotations

import argparse
import base64
import json
import zipfile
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
    "reports/s10/Vitaliza_S10_Modelo_ROI.xlsx": "Vitaliza_Modelo_de_ROI.xlsx",  # fonte do Excel entregue
}
TECNOLOGIA = {
    "palco/saida/Vitaliza_Apresentacao_Tecnologia.html": "Vitaliza_Apresentacao_Tecnologia.html",
}


# arquivos de trabalho que podem estar na pasta e nunca são entregáveis (o orquestrador os move)
INTERNOS = {"HANDOFF_S10.md", "PLANO_S10.md", "DIRECAO_DE_ARTE.md"}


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


# Tabelas do LEIA-ME viram cartões abaixo de 640 px (sem rolagem lateral) e o Sumário fica legível
CSS_MOBILE_LEIAME = """
@media (max-width:640px){
 .tw{overflow:visible;background:none}
 .tw table,.tw thead,.tw tbody,.tw tr,.tw td{display:block;min-width:0;width:100%}
 .tw thead{display:none}
 .tw tr{border:1px solid var(--fio);border-radius:10px;padding:10px 12px;margin:0 0 10px}
 .tw td{border:0;padding:3px 0;overflow-wrap:anywhere;text-align:left}
 .tw td::before{content:attr(data-l);display:block;font:400 11.5px/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--sec)}
 .tw td:first-child::before{display:none}
 .tw td:first-child{font-weight:700}
 nav.toc{max-height:none;overflow:visible}
 nav.toc details{display:block}
 nav.toc ol{display:block}
 nav.toc li{display:block}
}
"""
JS_MOBILE_LEIAME = """
document.querySelectorAll('.tw table').forEach(function(t){var h=[].map.call(t.querySelectorAll('thead th'),function(x){return x.textContent});
 t.querySelectorAll('tbody tr').forEach(function(r){[].forEach.call(r.children,function(c,i){c.setAttribute('data-l',h[i]||'')})})});
var d=document.querySelector('nav.toc details');if(d&&window.matchMedia('(max-width:640px)').matches)d.open=false;
"""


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
    alvo = raiz / "00_LEIA-ME.html"
    h = alvo.read_text(encoding="utf-8")
    alvo.write_text(h.replace("</head>", "<style>" + CSS_MOBILE_LEIAME + "</style></head>", 1)
                     .replace("</body>", "<script>" + JS_MOBILE_LEIAME + "</script></body>", 1), encoding="utf-8")


def publicar_space_estatico(raiz: Path, repo_id: str) -> str:
    """Publica os HTMLs (e o Excel/notebooks) num Space estático; index = LEIA-ME."""
    from huggingface_hub import HfApi
    import tempfile
    api = HfApi()
    api.create_repo(repo_id, repo_type="space", space_sdk="static", private=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        shutil.copytree(raiz / "Trilha de Negocios", t / "Trilha de Negocios")
        shutil.copytree(raiz / "Trilha de Tecnologia", t / "Trilha de Tecnologia")
        # as videoaulas (~1,7 GB) ficam só na pasta de entrega: no índice publicado, o título fica sem link (evita 404)
        import re
        idx = (raiz / "00_LEIA-ME.html").read_text(encoding="utf-8")
        idx = re.sub(r'<a [^>]*href="Videos%20Explicativos/[^"]*"[^>]*>(.*?)</a>', r"<span>\1</span>", idx, flags=re.S)
        (t / "index.html").write_text(idx, encoding="utf-8")
        (t / "README.md").write_text("---\ntitle: Vitaliza S10 Entregaveis\nemoji: 🏃\ncolorFrom: green\n"
                                     "colorTo: blue\nsdk: static\npinned: false\n---\n", encoding="utf-8")
        c = api.upload_folder(folder_path=str(t), repo_id=repo_id, repo_type="space", delete_patterns=["*"],
                              commit_message="Entregáveis S10 (HTML)")
    return str(c)


# Fora do zip: notas internas, versões v1/antigas, rascunhos e capturas, derivados do case (app/data, decisão D-S10-15),
# logs de chamadas de LLM, HTMLs gerados (os notebooks .ipynb executados já trazem as saídas) e PDFs duplicados
FORA_PREFIXOS = ("NOTAS_REVISAO", "app/data/", "reports/s10/decks/", "reports/s10/notebooks_html/", "reports/s10/ghost/",
                 "reports/s10/Plano_Intervencao_S10", "reports/s10/Vitaliza_ROI_S10.xlsx", "reports/s10/Vitaliza_S10_Modelo_ROI.xlsx",
                 "reports/s5/arquivo_v1/", "outputs/custos_")
FORA_PADROES = ("_v1_", "_qa", "rascunho")


def fora_do_zip(rel: str) -> bool:
    nome = Path(rel).name.lower()
    return rel.startswith(FORA_PREFIXOS) or any(t in nome for t in FORA_PADROES) or rel.startswith("reports/s5/") and nome.endswith(".pdf")


def codigo_zip(destino: Path) -> None:
    """Zip só dos arquivos versionados (git ls-files), menos as exclusões internas acima."""
    alvo = destino / "Vitaliza_Codigo_Fonte.zip"
    lista = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], check=True, capture_output=True).stdout.decode("utf-8").split(chr(0))
    with zipfile.ZipFile(alvo, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(set(filter(None, lista))):
            f = REPO / rel
            if fora_do_zip(rel) or not f.is_file():
                continue
            z.write(f, "vitaliza/" + rel)


def duracao_s(f: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def min_s(seg: float) -> str:
    m, s = divmod(round(seg), 60)
    return f"{m} min {s:02d} s" if m else f"{s} s"


def aulas(raiz: Path) -> tuple[str, int]:
    """Tabela das videoaulas, lida dos Aula_*.mp4 (nada digitado); devolve (markdown, total em minutos)."""
    pasta = raiz / "Videos Explicativos"
    linhas, total = [], 0
    for mp4 in sorted(pasta.glob("Aula_*.mp4")):
        seg = duracao_s(mp4)
        total += round(seg / 60)  # o total é a soma das linhas arredondadas (consistente com a tabela)
        num, _, titulo = mp4.stem[len("Aula_"):].partition("_")
        titulo = titulo.replace("_", " ")
        titulo = {"0": "O case"}.get(num, titulo)
        cap = mp4.with_name(mp4.stem + "_capitulos.txt")
        caps = f"[capítulos]({cap.relative_to(raiz).as_posix().replace(' ', '%20')})" if cap.exists() else ""
        linhas.append(f"| [{num} · {titulo}]({mp4.relative_to(raiz).as_posix().replace(' ', '%20')}) | {round(seg / 60)} min | {caps} |")
    return "\n".join(linhas), total


def abas_excel(raiz: Path) -> list[str]:
    import openpyxl
    wb = openpyxl.load_workbook(raiz / "Trilha de Negocios" / "Vitaliza_Modelo_de_ROI.xlsx", read_only=True)
    return list(wb.sheetnames)


def leia_me_md(raiz: Path) -> None:
    tab_aulas, total = aulas(raiz)
    n_aulas = tab_aulas.count("\n") + 1
    abas = abas_excel(raiz)
    nomes = ", ".join(abas[:-1]) + " e " + abas[-1]
    demo = min_s(duracao_s(raiz / "Trilha de Tecnologia" / "Vitaliza_App_Demonstracao.mp4"))
    nbs = sorted((raiz / "Trilha de Tecnologia" / "Notebooks").glob("[0-9][0-9]_*.html"))
    faixa = f"{nbs[0].name[:2]}–{nbs[-1].name[:2]}"
    d = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
    ncli = f"{d['base']['ativos_30_09']:,}".replace(",", ".")
    app = "https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba"
    md = f"""# Vitaliza · Entrega da Semana 10

**Grupo 12 · MBA em IA e Dados · Inteli · Módulo 2**
Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião

> **A recomendação em uma frase:** agir antes do cancelamento com um score e três cortes. O desafio gratuito vai para quase toda a base, o cupom só para o topo do mensal, onde a precisão paga o desconto, e quem o contato acorda fica em silêncio. Experimentos com holdout medem o efeito antes de qualquer escala.

## Como abrir
Todos os arquivos `.html` são **autocontidos**: abrem com duplo clique, sem internet. O Google Drive não mostra HTML na pré-visualização. **Baixe o arquivo** ou use os links hospedados.

| Trilha | Arquivo | O que é |
|---|---|---|
| Negócios | [Board Deck](Trilha%20de%20Negocios/Vitaliza_Board_Deck.html) | **Artefato 2 · Board Deck** (6 slides + anexos A–F): a decisão e o pedido ao Conselho. Use as setas para avançar, M para o mapa, N para as notas e ? para a origem de cada número |
| Negócios | [Plano de Intervenção](Trilha%20de%20Negocios/Vitaliza_Plano_de_Intervencao.html) | **Plano de Intervenção de Risco (Churn)**: o "como", com segmentos, playbook, ofertas, mensagens, experimentos, ROI, governança e cronograma |
| Negócios | [Modelo de ROI (Excel)](Trilha%20de%20Negocios/Vitaliza_Modelo_de_ROI.xlsx) | **Modelo de ROI** com fórmulas vivas: seletor de cenário, premissas com fonte, KPIs e checks contra o Python |
| Tecnologia | [App no Hugging Face]({app}) | **Aplicativo Web Preditivo-Generativo** (Marimo): risco do cliente, decisão, prompt dinâmico visível e mensagem gerada por GenAI |
| Tecnologia | [Demonstração do app (vídeo)](Trilha%20de%20Tecnologia/Vitaliza_App_Demonstracao.mp4) | Gravação de {demo} do app em uso, com as 5 abas, a ficha do cliente com o prompt e o slider do corte |
| Tecnologia | [Apresentação da Tecnologia](Trilha%20de%20Tecnologia/Vitaliza_Apresentacao_Tecnologia.html) | **Apresentação executiva da Tecnologia**: pipeline, validação, matriz de confusão, trade-off, SHAP, prompt e arquitetura |
| Tecnologia | [Model card](Trilha%20de%20Tecnologia/Vitaliza_Model_Card.html) | **Model card**: uso, dados, validação temporal, métricas, erros, limitações e LGPD |
| Tecnologia | [Notebooks executados (índice)](Trilha%20de%20Tecnologia/Notebooks/index.html) | Notebooks executados ({faixa}) em HTML, com índice |
| Tecnologia | [Código-fonte (zip)](Trilha%20de%20Tecnologia/Vitaliza_Codigo_Fonte.zip) | Código-fonte do repositório, sem dados brutos (só na pasta de entrega) |

## Videoaulas de estudo
A pasta [Videos Explicativos](Videos%20Explicativos/) reúne {n_aulas} aulas ({total} min no total) para o grupo estudar o trabalho de ponta a ponta, da Aula 0 (o case em profundidade, antes da resolução) à Aula 4. São **material de estudo**, não entregável avaliado, e a narração é feita por voz sintética (IA). Cada aula tem um arquivo de capítulos com os minutos.

| Aula | Duração | Capítulos |
|---|---|---|
{tab_aulas}

**Se um link pedir login:** os HTMLs desta pasta funcionam sozinhos, e [Demonstração do app (vídeo)](Trilha%20de%20Tecnologia/Vitaliza_App_Demonstracao.mp4) mostra o app funcionando, com as 5 abas e a geração ao vivo.

**Links**

- [App no Hugging Face]({app})
- [Repositório no GitHub](https://github.com/felipeac18/vitaliza)
- [Entregáveis hospedados (HTML)](https://huggingface.co/spaces/FelipeCordeiro/vitaliza-s10-entregaveis)

## Mapa da rubrica
| Critério (peso) | Onde está a evidência |
|---|---|
| **Negócios · Segmentação e Estratégia (40%)** | Plano §2 (quem é alvo: valor × risco), §3 (playbook por segmento: driver [H] com métrica e critério de refutação, oferta, canal, mensagem e quem fica de fora) e §6 (experimentos E1–E5 e holdout, com poder estatístico e gates). Board Deck, slides 2 e 4. Notebook 20 (drivers testados) |
| **Negócios · Racional Financeiro (40%)** | Excel (abas {nomes}). Plano §7. Board Deck, slide 5 (custo do projeto, payback e cenário pessimista explícitos) |
| **Negócios · Alinhamento Ambidestro (20%)** | Plano §5 (segmento → briefing → prompt). Board Deck, anexo D (mensagem real do app). App, aba 2 |
| **Tecnologia · Modelo Preditivo (40%)** | App, aba 4. Apresentação da Tecnologia, slides 2–5 (validação temporal em 3 dobras, AUC, matriz de confusão, trade-off precisão × recall, SHAP agrupado, análise de erros). Model card. Notebooks 17–19 |
| **Tecnologia · Integração Preditivo-Generativo (40%)** | App, aba 2 (prompt montado em blocos com segmento, score e variáveis do cliente; geração ao vivo com guardrails). Apresentação da Tecnologia, slide 6 |
| **Tecnologia · Adequação ao Problema (20%)** | App (5 abas, cada uma com uma pergunta para quem não é técnico). Código modular e testado (README do repositório). Apresentação da Tecnologia, slides 7–8 |

## Como os números se amarram
Todo número do Board Deck, do Plano, do Excel, do app e do model card vem de um único arquivo, `outputs/results.json`, gravado pelos notebooks (o 21 reúne os números canônicos). O Excel confere o próprio resultado contra o Python na aba Checks. Os números do enunciado e dos dados ({ncli} pagantes em 30/09, CAC de R$ 118) prevalecem sobre o "case v2" citado na Aula 7. O Anexo E do Board Deck mostra que a decisão não muda com os números do v2.

## Privacidade e uso de IA
- **Dados de saúde:** lesão não entra no score nem no texto das mensagens (LGPD, art. 11).
- **Idade e gênero:** não decidem nenhuma ação.
- **Chamadas de GenAI:** passam pelo OpenRouter com zero retenção de dados.
- **Registro de uso de IA:** está no Anexo B do Board Deck.
- **Narrações:** as narrações dos vídeos explicativos usam voz sintética.
"""
    (raiz / "00_LEIA-ME.md").write_text(md, encoding="utf-8")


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
    leia_me_md(raiz)
    leia_me_html(raiz)
    if a.publicar:
        print("Space estático:", publicar_space_estatico(raiz, "FelipeCordeiro/vitaliza-s10-entregaveis"))
    for p in sorted(raiz.rglob("*")):
        if p.is_file() and "Notebooks" not in p.parts and p.suffix in {".html", ".xlsx", ".zip", ".mp4", ".md", ".txt"} \
                and p.name not in INTERNOS:
            print(f"{p.relative_to(raiz)}  ({p.stat().st_size/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
