"""LEIA-ME da pasta do Google Drive (00_LEIA-ME.docx).

O Drive não pré-visualiza HTML e não segue links relativos, então este LEIA-ME aponta para as cópias hospedadas
(Space estático) e para o app e o repositório, e começa pelo vídeo-resumo. O Drive abre .docx direto.

Uso: py tools/gerar_leia_me_drive.py  → grava em "Entregaveis Semana 10/00_LEIA-ME.docx".
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parents[3]  # .../Resolução
ENTREGA = RAIZ / "Entregaveis Semana 10"
SAIDA = ENTREGA / "00_LEIA-ME.docx"

APP = "https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba"
REPO = "https://github.com/felipeac18/vitaliza"
SPACE = "https://huggingface.co/spaces/FelipeCordeiro/vitaliza-s10-entregaveis"
HOST = "https://felipecordeiro-vitaliza-s10-entregaveis.static.hf.space/"

TINTA = RGBColor(0x0D, 0x1B, 0x2A)
VITAL = RGBColor(0x12, 0x9E, 0x72)  # verde da marca escurecido para contraste em papel
SEC = RGBColor(0x5C, 0x71, 0x83)
FUNDO_CAB = "0D1B2A"
FUNDO_LINHA = "EEF3F1"


def host(caminho: str) -> str:
    return HOST + quote(caminho)


def _sombra(celula, cor: str) -> None:
    tcPr = celula._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), cor)
    tcPr.append(shd)


def link(par, texto: str, url: str, negrito: bool = False) -> None:
    rid = par.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                             is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rid)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    c = OxmlElement("w:color")
    c.set(qn("w:val"), "129E72")
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(c)
    rPr.append(u)
    if negrito:
        rPr.append(OxmlElement("w:b"))
    r.append(rPr)
    t = OxmlElement("w:t")
    t.text = texto
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    h.append(r)
    par._p.append(h)


def texto(par, s: str, negrito=False, cor=None, tam=None, italico=False):
    r = par.add_run(s)
    r.bold = negrito
    r.italic = italico
    if cor is not None:
        r.font.color.rgb = cor
    if tam:
        r.font.size = Pt(tam)
    return r


def titulo(doc, s: str, nivel: int = 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16 if nivel == 1 else 10)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    texto(p, s, negrito=True, cor=TINTA, tam=15 if nivel == 1 else 12)
    return p


def tabela(doc, cab: list[str], linhas: list[list], larguras: list[float]):
    t = doc.add_table(rows=1, cols=len(cab))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for i, h in enumerate(cab):
        c = t.rows[0].cells[i]
        _sombra(c, FUNDO_CAB)
        c.paragraphs[0].text = ""
        texto(c.paragraphs[0], h, negrito=True, cor=RGBColor(0xFF, 0xFF, 0xFF), tam=9.5)
    for k, linha in enumerate(linhas):
        cells = t.add_row().cells
        for i, v in enumerate(linha):
            p = cells[i].paragraphs[0]
            if k % 2:
                _sombra(cells[i], FUNDO_LINHA)
            if isinstance(v, tuple):  # (texto, url)
                link(p, v[0], v[1], negrito=(i == 1))
            elif isinstance(v, list):  # várias partes: str ou (texto, url)
                for parte in v:
                    link(p, *parte) if isinstance(parte, tuple) else texto(p, parte, tam=9.5)
            else:
                texto(p, str(v), tam=9.5, negrito=(i == 0 and len(cab) > 2))
    t.autofit = False
    grade = t._tbl.tblGrid.findall(qn("w:gridCol"))
    for i, w in enumerate(larguras):
        t.columns[i].width = Cm(w)
        grade[i].set(qn("w:w"), str(int(Cm(w).twips)))
        for c in t.columns[i].cells:
            c.width = Cm(w)
    return t


def _dur(f: Path) -> str:
    import subprocess
    seg = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                               check=True, capture_output=True, text=True).stdout.strip())
    m, s = divmod(round(seg), 60)
    return f"{m} min {s:02d} s" if m else f"{s} s"


def main() -> None:
    global DUR_VIDEO, DUR_DEMO, N_NB
    DUR_VIDEO = _dur(ENTREGA / "Vitaliza_Video_Resumo.mp4")
    DUR_DEMO = _dur(ENTREGA / "Trilha de Tecnologia" / "Vitaliza_App_Demonstracao.mp4")
    N_NB = len(list((ENTREGA / "Trilha de Tecnologia" / "Notebooks").glob("[0-9][0-9]_*.html")))
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2)
    sec.top_margin = sec.bottom_margin = Cm(1.8)
    base = doc.styles["Normal"]
    base.font.name = "Segoe UI"
    base.element.rPr.rFonts.set(qn("w:eastAsia"), "Segoe UI")
    base.font.size = Pt(10.5)
    base.font.color.rgb = TINTA
    base.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph()
    texto(p, "VITALIZA · ENTREGA DA SEMANA 10", negrito=True, cor=VITAL, tam=10)
    p = doc.add_paragraph()
    texto(p, "Leia-me: por onde começar", negrito=True, cor=TINTA, tam=24)
    p = doc.add_paragraph()
    texto(p, "Grupo 12 · MBA em IA e Dados · Inteli · Módulo 2", cor=SEC)
    p = doc.add_paragraph()
    texto(p, "Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião", cor=SEC)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    texto(p, "A recomendação em uma frase: ", negrito=True)
    texto(p, "agir antes do cancelamento com um score e três cortes. O desafio gratuito vai para quase toda a base, "
             "o cupom só para o topo do mensal, onde a precisão paga o desconto, e quem o contato acorda fica em "
             "silêncio. Experimentos com holdout medem o efeito antes de qualquer escala.")

    titulo(doc, "Comece por aqui (4 cliques)")
    passos = [
        ("Vídeo-resumo: ", f"o case, a solução, o racional e o app em {DUR_VIDEO}; serve às duas trilhas", host("Vitaliza_Video_Resumo.mp4")),
        ("Board Deck (Negócios): ", "a decisão e o pedido ao Conselho", host("Trilha de Negocios/Vitaliza_Board_Deck.html")),
        ("App no Hugging Face (Negócios e Tecnologia): ", "escolha um assinante, veja risco, motivo e decisão, e gere a mensagem ao vivo", APP),
        ("Apresentação da Tecnologia: ", "validação, métricas, SHAP, prompt e arquitetura",
         host("Trilha de Tecnologia/Vitaliza_Apresentacao_Tecnologia.html")),
    ]
    for i, (rot, desc, url) in enumerate(passos, 1):
        p = doc.add_paragraph()
        texto(p, f"{i}. ", negrito=True, cor=VITAL)
        link(p, rot.rstrip(": "), url, negrito=True)
        texto(p, f": {desc}.")
    p = doc.add_paragraph()
    texto(p, "Se o app mostrar “Building” ou “Sleeping”, aguarde 1 a 2 minutos: o Space gratuito dorme quando "
             "fica parado e acorda sozinho na primeira visita.", italico=True, cor=SEC, tam=9.5)

    titulo(doc, "Todos os entregáveis")
    p = doc.add_paragraph()
    texto(p, "Os links abrem no navegador, sem login. Os mesmos arquivos estão nas pastas deste Drive; "
             "o Drive não mostra HTML na pré-visualização, então, pelo Drive, baixe o arquivo e abra com duplo "
             "clique (funciona sem internet).", tam=9.5)
    linhas = [
        ["As duas", ("Vídeo-resumo", host("Vitaliza_Video_Resumo.mp4")),
         f"{DUR_VIDEO}: o case, a solução, o racional, os entregáveis e o app. Narração com voz sintética."],
        ["Negócios", ("Board Deck", host("Trilha de Negocios/Vitaliza_Board_Deck.html")),
         "Artefato 2: 6 slides + anexos. Setas avançam; M abre o mapa, N as notas e ? a origem de cada número."],
        ["Negócios", ("Plano de Intervenção", host("Trilha de Negocios/Vitaliza_Plano_de_Intervencao.html")),
         "Resumo executivo de 3 páginas: pessoas e segmentos, playbook com hipótese e refutação, testes, ROI, KPIs e cronograma."],
        ["Negócios", ("Modelo de ROI (Excel)", host("Trilha de Negocios/Vitaliza_Modelo_de_ROI.xlsx")),
         "Fórmulas vivas: seletor de cenário, premissas com fonte, KPIs e checks contra o Python."],
        ["Negócios e Tecnologia", ("App (Marimo)", APP),
         "Aplicativo preditivo-generativo: 2 abas (Capa e Cliente); a aba Cliente mostra risco, motivo e decisão e gera a mensagem ao vivo."],
        ["Tecnologia", ("Demonstração do app", host("Trilha de Tecnologia/Vitaliza_App_Demonstracao.mp4")),
         f"Vídeo de {DUR_DEMO} do app em uso (garantia caso o Space esteja acordando)."],
        ["Tecnologia", ("Apresentação da Tecnologia", host("Trilha de Tecnologia/Vitaliza_Apresentacao_Tecnologia.html")),
         "Pipeline, validação temporal, matriz de confusão, trade-off, SHAP, prompt e arquitetura."],
        ["Tecnologia", ("Model card", host("Trilha de Tecnologia/Vitaliza_Model_Card.html")),
         "Uso, dados, validação, métricas, erros, limitações e LGPD."],
        ["Tecnologia", ("Notebooks executados", host("Trilha de Tecnologia/Notebooks/index.html")),
         f"Os {N_NB} notebooks em HTML, com índice."],
        ["Tecnologia", ("Repositório no GitHub", REPO),
         "Código modular e testado, com README. Cópia em zip na pasta Trilha de Tecnologia."],
    ]
    tabela(doc, ["Trilha", "Entregável", "O que é"], linhas, [2.4, 4.6, 10.0])
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    texto(p, "Índice hospedado de tudo: ", negrito=True, tam=9.5)
    link(p, "vitaliza-s10-entregaveis", SPACE)

    titulo(doc, "Mapa da rubrica").paragraph_format.page_break_before = True
    rubrica = [
        ["Negócios · Segmentação e Estratégia (40%)",
         "Plano executivo, p. 1 (pessoas e segmentos), §1 (playbook por segmento: driver com métrica e critério de refutação, "
         "oferta, canal e quem fica de fora) e §2 (experimentos E1–E5 e holdout, com poder e gates). "
         "Board Deck, slides 2 e 4. Notebook 20."],
        ["Negócios · Racional Financeiro (40%)",
         "Excel (Capa, Premissas, Cortes, P&L, Cenários, Payoff, KPIs e gates, Fluxo de caixa, Checks e Base). "
         "Plano executivo §3–§4. Board Deck, slide 5 (custo do projeto, payback e cenário pessimista)."],
        ["Negócios · Alinhamento Ambidestro (20%)",
         "Plano executivo §6 (segmento → briefing → prompt → medida). Board Deck, slide 5 e anexo D. App, aba Cliente."],
        ["Tecnologia · Modelo Preditivo (40%)",
         "App, aba Cliente. Apresentação da Tecnologia, slides 2⁠–⁠5 (validação temporal em 3 dobras, AUC, matriz de "
         "confusão, precisão × recall, SHAP agrupado, erros). Model card. Notebooks 17⁠–⁠19."],
        ["Tecnologia · Integração Preditivo-Generativo (40%)",
         "App, aba Cliente (prompt em blocos com segmento, score e variáveis do cliente; geração ao vivo com travas). "
         "Apresentação da Tecnologia, slide 6."],
        ["Tecnologia · Adequação ao Problema (20%)",
         "App (duas abas, em linguagem para quem não é técnico). Código modular e testado "
         "(README). Apresentação da Tecnologia, slides 7⁠–⁠8."],
    ]
    tabela(doc, ["Critério (peso)", "Onde está a evidência"], rubrica, [5.2, 11.8])

    titulo(doc, "Como os números se amarram")
    doc.add_paragraph("Todo número do Board Deck, do Plano, do Excel, do app e do model card vem de um único arquivo, "
                      "outputs/results.json, gravado pelos notebooks (o 21 reúne os números canônicos). O Excel "
                      "confere o próprio resultado contra o Python na aba Checks. A base é o enunciado com os dados "
                      "entregues (14.753 pagantes em 30/09, CAC de R$ 118).")

    titulo(doc, "Privacidade e uso de IA")
    for s in ["Dados de saúde: lesão não entra no score nem no texto das mensagens (LGPD, art. 11).",
              "Idade e gênero não decidem nenhuma ação.",
              "As chamadas de GenAI passam pelo OpenRouter com zero retenção de dados.",
              "O registro de uso de IA está no Anexo B do Board Deck.",
              "A narração do vídeo-resumo usa voz sintética.",
              "O data room não traz nomes: nas mensagens, [NOME CLIENTE] marca o lugar do primeiro nome."]:
        doc.add_paragraph(s, style="List Bullet")

    titulo(doc, "Revisão e aprovação")
    doc.add_paragraph("Esta entrega foi revisada e está aprovada por Felipe Cordeiro, em nome do Grupo 12, em 15/12/2026. "
                      "As decisões do grupo fechadas na revisão (leitura das personas, datas de nascimento-padrão, cobranças "
                      "duplicadas, relatório da parcial e contas de teste) estão no arquivo decisoes.md do repositório, "
                      "números 126 a 132, e o termo de aprovação está em APROVACAO.md.")

    doc.core_properties.title = "Vitaliza · Leia-me da entrega da Semana 10"
    doc.core_properties.author = "Grupo 12"
    doc.save(SAIDA)
    print(SAIDA)


if __name__ == "__main__":
    main()
