"""Gera reports/s10/Vitaliza_ROI_S10.xlsx: modelo de ROI da regra π em 6 abas, com fórmulas vivas.

Entradas (fonte única, nada digitado aqui):
- premissas.json                       → aba Premissas (azul, com fonte), 3 cenários lado a lado + coluna Ativo
- outputs/results.json: roi            → carteira de 30/09 agregada (bloco × plano × canal × mês da renovação: n e Σp)
- outputs/results.json: politica, roi  → valores de referência da aba Checks e o bootstrap (notebook 15)

Abas: Premissas · Economia unitária · Break-even · P&L e payback · Sensibilidade · Checks.
A conta é a de src/vitaliza/roi.py (= politica.pnl): política − custo do aprendizado = valor de uma onda.
A aba Checks exige Excel = results.json (tolerância de R$ 1) e consistência interna (soma das filas, fluxo de caixa).

Recálculo: depois de salvar, abre o arquivo no Excel (COM, Windows) ou no LibreOffice headless, recalcula, salva com
os valores em cache e confere que nenhuma célula tem erro (#REF!, #DIV/0!, ...) e que a aba Checks está toda OK.

Uso: python tools/gerar_excel.py [--sem-recalc]
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "reports" / "s10" / "Vitaliza_ROI_S10.xlsx"
PREM_JSON = json.loads((REPO / "premissas.json").read_text(encoding="utf-8"))
PREM = PREM_JSON["premissas"]
RES = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
POL, ROI = RES["politica"], RES["roi"]
CART = POL["carteira_30_09"]
CEN = ["pessimista", "base", "otimista"]
CANAIS = ["app_store", "google_play", "web_cartao", "web_pix"]
NOME_CANAL = {"app_store": "App Store", "google_play": "Google Play", "web_cartao": "Web cartão", "web_pix": "Web Pix"}
MESES = 23  # caixa: renovação no mês 12 + 11 meses de custo de servir (src/vitaliza/roi.py: MESES_CAIXA)

# Archivo (fonte da marca) não vem instalada no Windows/Office de quem abre o arquivo; o Excel trocaria por outra.
FONTE = "Arial"
AZUL, PRETO, VERDE, BRANCO = "0000FF", "000000", "008000", "FFFFFF"
INK, VERDE_MARCA, LINHA, SUAVE = "0D1B2A", "00876A", "DCE3DF", "F5F8F6"
F_BRL = '"R$" #,##0;("R$" #,##0);"–"'
F_BRL2 = '"R$" #,##0.00;("R$" #,##0.00);"–"'
F_PCT, F_PCT2, F_INT = "0.0%", "0.00%", "#,##0"
F_PP = '+0.00" p.p.";-0.00" p.p.";"0,00 p.p."'
fino = Side(style="thin", color=LINHA)

S_PREM, S_ECO, S_BE, S_PL, S_SENS, S_CHK = ("Premissas", "Economia unitária", "Break-even", "P&L e payback",
                                            "Sensibilidade", "Checks")

# blocos da carteira (src/vitaliza/roi.py): (id, rótulo, plano, contatado?)
BLOCOS = [
    ("P1d", "P1 · desafio (política; E1-A)", "mensal", True),
    ("P1c", "P1 · braço cupom do E1 (E1-B)", "mensal", True),
    ("P1h", "P1 elegível no holdout (não contatado)", "mensal", False),
    ("P2", "P2 ativo · desafio (política)", "anual", True),
    ("P2h", "P2 ativo elegível no holdout (não contatado)", "anual", False),
    ("Rm", "R · braço WhatsApp do E2 · plano mensal", "mensal", True),
    ("Ra", "R · braço WhatsApp do E2 · plano anual", "anual", True),
]
ECO_B = 18                 # primeira linha da seção B (blocos × canal)
ECO_D = 46                 # cabeçalho da seção D; renovação no mês m na linha ECO_D + m


def ref(sheet: str, cell: str) -> str:
    return f"'{sheet}'!{cell}"


def ab(col, row) -> str:
    """Referência absoluta: ab('E', 12) → $E$12."""
    return f"${col}${row}"


def put(ws, cell, valor, kind="calc", fmt=None, bold=False, wrap=False, align=None, size=10, comment=None):
    """Escreve com o estilo do tipo: input (azul), calc (preto; verde se for link puro para outra aba), label,
    header, title, note."""
    c = ws[cell]
    c.value = valor
    cor = {"input": AZUL, "calc": PRETO, "link": VERDE, "label": PRETO, "header": BRANCO, "title": INK,
           "note": "4A5A68"}[kind]
    if kind == "calc" and isinstance(valor, str) and valor.startswith("=") and valor.count("!") == 1 \
            and all(ch not in valor[1:] for ch in "+-*/(,&<>"):
        cor = VERDE
    c.font = Font(name=FONTE, size=14 if kind == "title" else size, bold=bold or kind in ("header", "title"),
                  color=cor, italic=kind == "note")
    if kind == "header":
        c.fill = PatternFill("solid", fgColor=INK)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if fmt:
        c.number_format = fmt
    if wrap or align:
        c.alignment = Alignment(wrap_text=wrap, horizontal=align, vertical="top" if wrap else None)
    if comment:
        c.comment = Comment(comment, "Vitaliza FP&A")
    return c


def secao(ws, row, texto, ncols=10):
    put(ws, f"A{row}", texto, "label", bold=True, size=11)
    for j in range(1, ncols + 1):
        ws.cell(row=row, column=j).border = Border(bottom=Side(style="medium", color=VERDE_MARCA))


def cabecalho(ws, row, col0, titulos, altura=30):
    for j, t in enumerate(titulos):
        put(ws, f"{L(col0 + j)}{row}", t, "header")
    ws.row_dimensions[row].height = altura


def larguras(ws, d):
    for col, w in d.items():
        ws.column_dimensions[col].width = w


def titulo(ws, texto, sub):
    put(ws, "A1", texto, "title")
    put(ws, "A2", sub, "note")
    ws.sheet_view.showGridLines = False


def borda_topo(ws, r, c0, c1):
    for j in range(c0, c1 + 1):
        ws.cell(row=r, column=j).border = Border(top=fino)


# ============================================================================================ Premissas
DESC = {
    "preco_mensal": "Preço do plano mensal", "preco_anual": "Preço do plano anual",
    "taxa_canal_app_store": "Taxa do canal App Store", "taxa_canal_google_play": "Taxa do canal Google Play",
    "taxa_canal_web_cartao": "Taxa do canal web cartão", "taxa_canal_web_pix": "Taxa do canal web Pix",
    "mix_canal": "Mix de canais", "custo_servir_mes": "Custo de servir", "cac": "CAC (referência)",
    "custo_push": "Custo do push", "custo_email": "Custo do e-mail", "custo_whatsapp": "Custo do WhatsApp",
    "custo_cs": "Custo do CS", "custo_cupom_mensal": "Cupom mensal (30% × 3 meses)",
    "custo_cupom_anual": "Cupom anual (1 mês grátis)", "custo_desafio": "Custo do desafio",
    "resgate_r": "Resgate do cupom r", "resgate_reserva_orcamento": "Resgate usado na reserva de orçamento",
    "resgate_estresse_caixa": "Resgate no estresse de caixa", "custo_cupom_liquido_taxa": "Cupom líquido de taxa",
    "uplift_mensal_desafio": "Uplift desafio · mensal (P1)", "uplift_mensal_cupom": "Uplift cupom · mensal (P1)",
    "uplift_anual_ativo_desafio": "Uplift desafio · anual ativo (P2)",
    "uplift_anual_parado_qualquer": "Efeito de qualquer mensagem · anual parado",
    "uplift_cupom_menos_desafio_mensal": "Cupom − desafio · mensal",
    "uplift_whatsapp_R": "Uplift WhatsApp · religamento em R", "modo_p": "Modo de p no ganho",
    "horizonte_meses": "Horizonte do ROI", "persistencia_phi": "Persistência do efeito φ",
    "churn_pos_retencao_k": "Churn mensal depois de retido k", "persistencia_phi_dano": "Persistência do dano φ_dano",
    "desconto_temporal": "Desconto temporal", "ondas_nao_aditivas": "Ondas não aditivas",
    "R_sem_plano_anual": "R sem plano", "religamento_anual": "Religamento espontâneo do anual",
    "teto_whatsapp_mes": "Teto de WhatsApp", "teto_cs_mes": "Teto de CS", "teto_push_semana": "Teto de push",
    "orcamento_crm_mes": "Orçamento de CRM", "genai_mes": "GenAI (linha conservadora)",
    "controle_permanente": "Holdout permanente", "fracao_braco_cupom_P1": "Braço cupom no P1 (E1)",
    "fracao_braco_whatsapp_R": "Braço WhatsApp no R (E2)", "custo_fadiga_contato": "Custo de fadiga por contato",
    "uplift_cs": "Uplift do CS", "cambio_brl_usd": "Câmbio", "custo_inferencia_dia_base": "Inferência diária",
    "dias_mes": "Dias por mês", "fracao_contato_escasso": "Fração de contato escasso",
}
PCT_CHAVES = ("taxa_canal", "uplift", "controle", "resgate", "persistencia", "churn_pos", "religamento", "fracao",
              "mix_canal", "desconto_temporal")


def aba_premissas(wb):
    ws = wb.active
    ws.title = S_PREM
    titulo(ws, "Premissas da regra π · fonte única: premissas.json",
           f"Gerado por tools/gerar_excel.py a partir de premissas.json (versão {PREM_JSON['versao']}, "
           f"{PREM_JSON['data']}) e outputs/results.json. Azul = entrada; preto = fórmula; verde = link entre abas. "
           "[H] = premissa sem dado que a sustente.")
    put(ws, "A4", "Cenário ativo", "label", bold=True)
    put(ws, "C4", "base", "input", bold=True,
        comment="Escolha pessimista, base ou otimista. Muda a coluna Ativo e todas as abas que usam o cenário ativo.")
    ws["C4"].fill = PatternFill("solid", fgColor="FFFF00")
    dv = DataValidation(type="list", formula1='"pessimista,base,otimista"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("C4")
    put(ws, "D4", "← lista: pessimista, base, otimista ('pessimista' e 'otimista' do ponto de vista do lucro da π)",
        "note")
    put(ws, "A5", "Índice do cenário", "label")
    put(ws, "C5", "=MATCH(C4,$D$7:$F$7,0)", fmt="0")

    cabecalho(ws, 7, 1, ["Chave", "Premissa", "Unidade", "pessimista", "base", "otimista", "Ativo", "Fonte", "Nota"])
    linhas = []  # (chave, descricao, unidade, pess, base, otim, fonte, nota)
    for k, v in PREM.items():
        if k in ("margem", "preco_liquido_mensal", "preco_liquido_anual"):
            continue  # derivadas: calculadas por fórmula na Economia unitária (e conferidas na aba Checks)
        if isinstance(v["valor"], dict):
            for sub, x in v["valor"].items():
                linhas.append((f"{k}__{sub}", f"{DESC.get(k, k)} · {sub}", v["unidade"], x, x, x, v["fonte"],
                               v.get("nota", "")))
            continue
        f = v.get("faixa", {n: v["valor"] for n in CEN})
        linhas.append((k, DESC.get(k, k), v["unidade"], f["pessimista"], f["base"], f["otimista"], v["fonte"],
                       v.get("nota", "")))
        if "alternativa" in v:
            x = v["alternativa"]
            linhas.append((f"{k}_alternativa", f"{DESC.get(k, k)} · alternativa de modelagem", v["unidade"], x, x, x,
                           f"premissas.json: {k}.alternativa", "não é cenário; entra só na aba Sensibilidade, nos dois lados"))
        if k in ("uplift_mensal_desafio", "uplift_anual_ativo_desafio"):
            tc = v["taxa_controle"]
            nome = "controle_mensal" if k == "uplift_mensal_desafio" else "controle_anual_ativo"
            linhas.append((nome, f"Taxa de saída do controle · {DESC[k].split('· ')[1]}", "fração", tc, tc, tc,
                           f"results.json: campanha.{v['fonte'].split('.')[-1]}.p_c",
                           "denominador do uplift relativo (p em nível); o cupom mensal usa o mesmo controle"))
    row = 8
    cel = {}
    for chave, desc, un, pe, ba, ot, fonte, nota in linhas:
        e_pct = any(s in chave for s in PCT_CHAVES) and isinstance(ba, (int, float))
        fmt = F_PCT2 if e_pct else (F_BRL2 if str(un).startswith("R$") else "General")
        put(ws, f"A{row}", chave, "label", size=9)
        put(ws, f"B{row}", f"{desc} [H]" if ("[H]" in str(fonte) or "[H]" in str(nota)) else desc, "label")
        put(ws, f"C{row}", un, "note", size=9)
        for col, x in zip("DEF", (pe, ba, ot)):
            put(ws, f"{col}{row}", x, "input", fmt=fmt)
        put(ws, f"G{row}", f"=INDEX(D{row}:F{row},1,$C$5)", fmt=fmt, bold=True)
        put(ws, f"H{row}", fonte, "note", size=9)
        put(ws, f"I{row}", nota, "note", size=9)
        cel[chave] = row
        nome = chave.replace("__", "_")
        wb.defined_names[nome] = DefinedName(nome, attr_text=f"'{S_PREM}'!$G${row}")
        row += 1
    # ---- carteira agregada (dados, azul)
    row += 2
    secao(ws, row, "Carteira de 30/09 decidida pela π no base: contatados e elegíveis do holdout, por bloco × plano × "
                   "canal × mês da renovação", 9)
    row += 1
    put(ws, f"A{row}", "Fonte: outputs/cache/carteira_30_09.parquet agregada por src/vitaliza/roi.py "
                       "(results.json: roi.carteira_agregada). A decisão fica fixa; o cenário muda o mundo, como em "
                       "politica.pnl. Σp = soma do p de churn (0 em R, sem score). Mês de caixa da renovação = "
                       "floor(dias_ate_renovacao ÷ 30,44) + 1, com mês 1 = outubro de 2026 (0 = plano mensal).", "note")
    row += 1
    cabecalho(ws, row, 1, ["Bloco", "Fila", "Braço", "Oferta", "Plano", "Canal", "Mês de caixa da renovação",
                           "n", "Σp"], 42)
    row += 1
    c0 = row
    for gr in ROI["carteira_agregada"]:
        for col, x in zip("ABCDEFG", (gr["bloco"], gr["fila"], gr["braco"], gr["oferta"], gr["plano"], gr["canal"],
                                      gr["mes_renov"])):
            put(ws, f"{col}{row}", x, "input", fmt="0" if col == "G" else None)
        put(ws, f"H{row}", gr["n"], "input", fmt=F_INT)
        put(ws, f"I{row}", gr["soma_p"], "input", fmt="#,##0.000")
        row += 1
    c1 = row - 1
    put(ws, f"A{row}", "Total", "label", bold=True)
    put(ws, f"H{row}", f"=SUM(H{c0}:H{c1})", fmt=F_INT, bold=True)
    put(ws, f"I{row}", f"=SUM(I{c0}:I{c1})", fmt="#,##0.000", bold=True)
    for nome, col in [("cart_bloco", "A"), ("cart_fila", "B"), ("cart_braco", "C"), ("cart_oferta", "D"),
                      ("cart_plano", "E"), ("cart_canal", "F"), ("cart_mes", "G"), ("cart_n", "H"), ("cart_p", "I")]:
        wb.defined_names[nome] = DefinedName(nome, attr_text=f"'{S_PREM}'!${col}${c0}:${col}${c1}")
    larguras(ws, {"A": 30, "B": 46, "C": 22, "D": 13, "E": 13, "F": 13, "G": 13, "H": 50, "I": 70})
    ws.freeze_panes = "C8"
    return cel


# ============================================================================================ Economia unitária
def aba_economia(wb, cel):
    ws = wb.create_sheet(S_ECO)
    P = lambda k: ref(S_PREM, ab("G", cel[k]))  # noqa: E731  (cenário ativo)
    titulo(ws, "Economia unitária · cenário ativo",
           "Receita líquida, margem e valor de uma retenção por plano × canal; carteira por bloco; ganho por contato. "
           "Margem = receita líquida do canal − custo de servir (enunciado, seção 03).")
    put(ws, "A3", "Cenário ativo:", "label", bold=True)
    put(ws, "C3", f"={ref(S_PREM, '$C$4')}", bold=True)
    # ---- A. receita, margem e valor por canal
    secao(ws, 5, "A · Receita líquida, margem e valor de uma retenção (12 meses) por canal", 8)
    cabecalho(ws, 6, 1, ["", "Item", *[NOME_CANAL[c] for c in CANAIS], "Unidade"])
    cols = dict(zip(CANAIS, "CDEF"))
    k_, H_ = P("churn_pos_retencao_k"), P("horizonte_meses")
    linhas = [
        ("taxa", "Taxa do canal", lambda c: f"={P('taxa_canal_' + c)}", F_PCT2, "fração"),
        ("rec_m", "Receita líquida · mensal", lambda c: f"={P('preco_mensal')}*(1-{cols[c]}7)", F_BRL2, "R$/mês"),
        ("marg_m", "Margem · mensal", lambda c: f"={cols[c]}8-{P('custo_servir_mes')}", F_BRL2, "R$/mês"),
        ("meses", "Meses de margem no horizonte (Σ (1 − k)^t)",
         lambda c: f"=IF({k_}>0,(1-(1-{k_})^{H_})/{k_},{H_})", "0.000", "meses"),
        ("V_m", "Valor de retenção · mensal (φ × margem × meses)",
         lambda c: f"={P('persistencia_phi')}*{cols[c]}9*{cols[c]}10", F_BRL2, "R$/retido"),
        ("liq_a", "Receita líquida · anual (por ciclo)", lambda c: f"={P('preco_anual')}*(1-{cols[c]}7)", F_BRL2,
         "R$/ano"),
        ("marg_a", "Margem · anual (por mês)", lambda c: f"={cols[c]}12/12-{P('custo_servir_mes')}", F_BRL2, "R$/mês"),
        ("V_a", "Valor de retenção · anual (φ × (1 − religamento) × margem × 12)",
         lambda c: f"={P('persistencia_phi')}*(1-{P('religamento_anual')})*{cols[c]}13*MIN({H_},12)", F_BRL2,
         "R$/desligamento evitado"),
    ]
    r_eco = {}
    for i, (key, rot, fx, fmt, un) in enumerate(linhas):
        row = 7 + i
        put(ws, f"B{row}", rot, "label")
        for c in CANAIS:
            put(ws, f"{cols[c]}{row}", fx(c), fmt=fmt)
        put(ws, f"G{row}", un, "note", size=9)
        r_eco[key] = row

    # ---- B. carteira por bloco × canal
    secao(ws, 16, "B · Carteira de 30/09 por bloco × canal (SOMASES sobre a tabela da aba Premissas)", 12)
    cabecalho(ws, 17, 1, ["Bloco", "Rótulo", *[f"n · {NOME_CANAL[c]}" for c in CANAIS], "n total",
                          *[f"Σp · {NOME_CANAL[c]}" for c in CANAIS], "Σp total"])
    cols_n, cols_p = dict(zip(CANAIS, "CDEF")), dict(zip(CANAIS, "HIJK"))
    r_blk = {}
    for i, (bid, rot, _, _) in enumerate(BLOCOS):
        row = ECO_B + i
        put(ws, f"A{row}", bid, "label", size=9)
        put(ws, f"B{row}", rot, "label")
        for c in CANAIS:
            put(ws, f"{cols_n[c]}{row}", f'=SUMIFS(cart_n,cart_bloco,$A{row},cart_canal,"{c}")', fmt=F_INT)
            put(ws, f"{cols_p[c]}{row}", f'=SUMIFS(cart_p,cart_bloco,$A{row},cart_canal,"{c}")', fmt="#,##0.00")
        put(ws, f"G{row}", f"=SUM(C{row}:F{row})", fmt=F_INT, bold=True)
        put(ws, f"L{row}", f"=SUM(H{row}:K{row})", fmt="#,##0.00", bold=True)
        r_blk[bid] = row
    row = ECO_B + len(BLOCOS)
    put(ws, f"B{row}", "Total (contatados + elegíveis do holdout)", "label", bold=True)
    for col in "CDEFGHIJKL":
        put(ws, f"{col}{row}", f"=SUM({col}{ECO_B}:{col}{row - 1})", fmt=F_INT if col <= "G" else "#,##0.00", bold=True)
    r_blk["tot"] = row

    # ---- C. economia por contato
    r = row + 2
    secao(ws, r, "C · Ganho esperado por contato e por bloco, com a oferta do bloco (cenário ativo)", 17)
    put(ws, f"A{r + 1}", "p em nível: benefício = uplift relativo × Σ(p × valor); p absoluto: uplift absoluto × Σ(n × "
                         "valor). R: uplift do WhatsApp × n × valor (não testado: zero no base). Holdout: desafio "
                         "contrafactual (entra só no lucro da política). Fadiga = custo econômico por contato [H].", "note")
    cab = ["Bloco", "Rótulo", "n", "p médio", "Valor médio de retenção", "Uplift absoluto", "Taxa do controle",
           "Uplift relativo", "Benefício", "Custo de canal", "Fadiga", "Custo da oferta (r × cupom)", "Ganho",
           "Benefício por contato", "Custo por contato", "Ganho por contato", "Entra no valor da onda?"]
    cabecalho(ws, r + 2, 1, cab, 42)
    nivel = f'({P("modo_p")}="nivel")'
    ups = {"P1d": "uplift_mensal_desafio", "P1h": "uplift_mensal_desafio", "P1c": "uplift_mensal_cupom",
           "P2": "uplift_anual_ativo_desafio", "P2h": "uplift_anual_ativo_desafio"}
    ctl = {"uplift_mensal_desafio": "controle_mensal", "uplift_mensal_cupom": "controle_mensal",
           "uplift_anual_ativo_desafio": "controle_anual_ativo"}
    r_c = {}
    c0 = r + 3
    for i, (bid, rot, plano, contatado) in enumerate(BLOCOS):
        row = c0 + i
        rb = r_blk[bid]
        vrow = r_eco["V_m"] if plano == "mensal" else r_eco["V_a"]
        put(ws, f"A{row}", bid, "label", size=9)
        put(ws, f"B{row}", rot, "label")
        put(ws, f"C{row}", f"=G{rb}", fmt=F_INT)
        put(ws, f"D{row}", f"=IF(C{row}>0,L{rb}/C{row},0)", fmt=F_PCT)
        sp_n = f"SUMPRODUCT($C${rb}:$F${rb},$C${vrow}:$F${vrow})"
        sp_p = f"SUMPRODUCT($H${rb}:$K${rb},$C${vrow}:$F${vrow})"
        put(ws, f"E{row}", f"=IF(C{row}>0,{sp_n}/C{row},0)", fmt=F_BRL2)
        if bid in ups:
            u = ups[bid]
            put(ws, f"F{row}", f"=-{P(u)}", fmt=F_PCT2, comment="Redução absoluta da saída (positivo = contato retém)")
            put(ws, f"G{row}", f"={P(ctl[u])}", fmt=F_PCT2)
            put(ws, f"H{row}", f"=F{row}/G{row}", fmt=F_PCT)
            put(ws, f"I{row}", f"=IF({nivel},H{row}*{sp_p},F{row}*{sp_n})", fmt=F_BRL)
        else:
            put(ws, f"F{row}", f"={P('uplift_whatsapp_R')}", fmt=F_PCT2,
                comment="Religamento por WhatsApp: não testado, zero no base [H]")
            put(ws, f"G{row}", "–", "note")
            put(ws, f"H{row}", "–", "note")
            put(ws, f"I{row}", f"=F{row}*{sp_n}", fmt=F_BRL)
        canal = P("custo_whatsapp") if bid in ("Rm", "Ra") else f"({P('custo_push')}+{P('custo_email')})"
        put(ws, f"J{row}", f"=C{row}*{canal}", fmt=F_BRL)
        put(ws, f"K{row}", f"=C{row}*{P('custo_fadiga_contato')}", fmt=F_BRL)
        put(ws, f"L{row}", f"=C{row}*{P('resgate_r')}*{P('custo_cupom_mensal')}" if bid == "P1c" else "=0", fmt=F_BRL)
        put(ws, f"M{row}", f"=I{row}-J{row}-K{row}-L{row}", fmt=F_BRL, bold=True)
        put(ws, f"N{row}", f"=IF(C{row}>0,I{row}/C{row},0)", fmt=F_BRL2)
        put(ws, f"O{row}", f"=IF(C{row}>0,(J{row}+K{row}+L{row})/C{row},0)", fmt=F_BRL2)
        put(ws, f"P{row}", f"=N{row}-O{row}", fmt=F_BRL2, bold=True)
        put(ws, f"Q{row}", "sim" if contatado else "não (holdout)", "label", align="center")
        r_c[bid] = row
    row = c0 + len(BLOCOS)
    put(ws, f"B{row}", "GenAI (R$ 500/mês)", "label")
    put(ws, f"J{row}", f"={P('genai_mes')}", fmt=F_BRL)
    put(ws, f"M{row}", f"=-J{row}", fmt=F_BRL, bold=True)
    put(ws, f"Q{row}", "sim", "label", align="center")
    r_c["genai"] = row
    row += 1
    put(ws, f"B{row}", "Valor de uma onda (Σ dos blocos contatados − GenAI)", "label", bold=True)
    for col in "CIJKLM":
        put(ws, f"{col}{row}", f'=SUMIFS({col}{c0}:{col}{row - 1},$Q${c0}:$Q${row - 1},"sim")',
            fmt=F_INT if col == "C" else F_BRL, bold=True)
    ws[f"M{row}"].fill = PatternFill("solid", fgColor=SUAVE)
    r_c["tot"] = row

    # ---- D. anual por mês de caixa da renovação × canal
    secao(ws, ECO_D - 1, "D · Anual contatado por mês de caixa da renovação × canal (o desligamento evitado só vira "
                         "caixa na renovação)", 15)
    cabecalho(ws, ECO_D, 1, ["Mês", "Rótulo", *[f"Σp P2 · {NOME_CANAL[c]}" for c in CANAIS],
                             *[f"n P2 · {NOME_CANAL[c]}" for c in CANAIS],
                             *[f"n R anual · {NOME_CANAL[c]}" for c in CANAIS], "n anual total"], 42)
    for m in range(1, 13):
        row = ECO_D + m
        put(ws, f"A{row}", m, "label", fmt="0")
        put(ws, f"B{row}", f"Renovação no mês {m}", "label")
        for j, c in enumerate(CANAIS):
            put(ws, f"{L(3 + j)}{row}", f'=SUMIFS(cart_p,cart_bloco,"P2",cart_canal,"{c}",cart_mes,$A{row})',
                fmt="#,##0.00")
            put(ws, f"{L(7 + j)}{row}", f'=SUMIFS(cart_n,cart_bloco,"P2",cart_canal,"{c}",cart_mes,$A{row})', fmt=F_INT)
            put(ws, f"{L(11 + j)}{row}", f'=SUMIFS(cart_n,cart_bloco,"Ra",cart_canal,"{c}",cart_mes,$A{row})',
                fmt=F_INT)
        put(ws, f"O{row}", f"=SUM(G{row}:N{row})", fmt=F_INT, bold=True)
    rt = ECO_D + 13
    put(ws, f"B{rt}", "Total", "label", bold=True)
    for j in range(3, 16):
        col = L(j)
        put(ws, f"{col}{rt}", f"=SUM({col}{ECO_D + 1}:{col}{ECO_D + 12})", fmt="#,##0.00" if j < 7 else F_INT, bold=True)
    put(ws, f"B{rt + 1}", "Preços líquidos por canal conferem com premissas.json (preco_liquido_*) na aba Checks.",
        "note")
    larguras(ws, {"A": 7, "B": 46, **{L(j): 14 for j in range(3, 18)}})
    ws.column_dimensions["Q"].width = 16
    ws.freeze_panes = "C7"
    return r_eco, r_blk, r_c


# ============================================================================================ motor de cálculo
PARAMS = [  # (id, chave em Premissas, rótulo, formato)
    ("pm", "preco_mensal", "Preço mensal", F_BRL2), ("pa", "preco_anual", "Preço anual", F_BRL2),
    *[(f"t_{c}", f"taxa_canal_{c}", f"Taxa · {NOME_CANAL[c]}", F_PCT2) for c in CANAIS],
    ("cs", "custo_servir_mes", "Custo de servir", F_BRL2), ("H", "horizonte_meses", "Horizonte (meses)", "0"),
    ("k", "churn_pos_retencao_k", "Churn depois de retido k [H]", F_PCT2),
    ("phi", "persistencia_phi", "Persistência φ [H]", F_PCT), ("rel", "religamento_anual", "Religamento anual", F_PCT2),
    ("modo", "modo_p", "Modo de p [H]", "General"), ("r", "resgate_r", "Resgate do cupom r [H]", F_PCT),
    ("ef_d", "uplift_mensal_desafio", "Uplift desafio mensal", F_PCT2),
    ("ef_c", "uplift_mensal_cupom", "Uplift cupom mensal", F_PCT2),
    ("ef_a", "uplift_anual_ativo_desafio", "Uplift desafio anual ativo", F_PCT2),
    ("u_wa", "uplift_whatsapp_R", "Uplift WhatsApp em R [H]", F_PCT2),
    ("pc_m", "controle_mensal", "Controle mensal", F_PCT2), ("pc_a", "controle_anual_ativo", "Controle anual ativo", F_PCT2),
    ("push", "custo_push", "Custo push", F_BRL2), ("email", "custo_email", "Custo e-mail", F_BRL2),
    ("wa", "custo_whatsapp", "Custo WhatsApp", F_BRL2), ("cupom", "custo_cupom_mensal", "Cupom mensal", F_BRL2),
    ("fad", "custo_fadiga_contato", "Fadiga por contato [H]", F_BRL2),
    ("res", "resgate_reserva_orcamento", "Resgate da reserva de orçamento", F_PCT),
    ("est", "resgate_estresse_caixa", "Resgate do estresse de caixa", F_PCT),
    ("genai", "genai_mes", "GenAI", F_BRL),
]
DERIV = [("M", "Meses de margem no horizonte (mensal)", "0.000"), ("fm", "Fator de valor · mensal (φ × meses)", "0.000"),
         ("fa", "Fator de valor · anual (φ × (1 − religamento) × ciclo)", "0.000"),
         *[(f"mm_{c}", f"Margem mensal · {NOME_CANAL[c]}", F_BRL2) for c in CANAIS],
         *[(f"ma_{c}", f"Margem anual por mês · {NOME_CANAL[c]}", F_BRL2) for c in CANAIS],
         ("nivel", "p em nível? (1 = sim)", "0"), ("urd", "Uplift relativo desafio mensal", F_PCT),
         ("urc", "Uplift relativo cupom mensal", F_PCT), ("ura", "Uplift relativo desafio anual ativo", F_PCT),
         ("pe", "Custo de contato push + e-mail", F_BRL2)]
RESULT = [
    ("B_P1d", "Benefício · P1 desafio"), ("B_P1c", "Benefício · E1-B com cupom"),
    ("B_P1c_d", "Benefício · E1-B se recebesse o desafio"), ("B_P1h", "Benefício · P1 holdout (contrafactual)"),
    ("B_P2", "Benefício · P2 ativo"), ("B_P2h", "Benefício · P2 holdout (contrafactual)"),
    ("B_Rm", "Benefício · R mensal (WhatsApp)"), ("B_Ra", "Benefício · R anual (WhatsApp)"),
    ("G_P1d", "Ganho · P1 desafio"), ("G_P1c", "Ganho · E1-B com cupom"), ("G_P1c_d", "Ganho · E1-B com desafio"),
    ("G_P1h", "Ganho · P1 holdout com desafio"), ("G_P2", "Ganho · P2 ativo"), ("G_P2h", "Ganho · P2 holdout com desafio"),
    ("G_R", "Ganho · R WhatsApp"),
    ("POL_B1", "Política · benefício P1 elegível"), ("POL_C1", "Política · contato e fadiga P1 elegível"),
    ("POL_B2", "Política · benefício P2 elegível"), ("POL_C2", "Política · contato e fadiga P2 elegível"),
    ("L_POL", "Lucro da política"), ("E1", "Custo do aprendizado · E1 cupom"), ("E2", "Custo do aprendizado · E2 WhatsApp"),
    ("HOLD", "Custo do aprendizado · holdout (oportunidade)"), ("L_APR", "Custo do aprendizado"),
    ("TOT", "Valor de uma onda (política − aprendizado)"),
    ("L_P1", "Realizado · P1 desafio"), ("L_cup", "Realizado · E1 cupom"), ("L_P2", "Realizado · P2 ativo"),
    ("L_R", "Realizado · E2 WhatsApp"), ("L_G", "Realizado · GenAI"), ("SOMA", "Soma das filas realizadas"),
    ("N_pe", "Contatos push + e-mail"), ("N_R", "Contatos WhatsApp"), ("C_canal", "Custo de canal (caixa)"),
    ("C_fad", "Fadiga (econômico)"), ("C_cup", "Cupons (r × custo)"), ("CUSTO", "Custo esperado em caixa"),
    ("RESERVA", "Orçamento reservado (cupom com resgate da reserva)"),
    ("EST_CX", "Estresse de caixa (cupom com resgate do estresse)"),
    ("EST_L", "Valor da onda com o resgate do estresse"),
    ("B_men", "Benefício mensal realizado (decai)"), ("C_fix", "Custos no mês 1 (canal, fadiga, GenAI)"),
]


def motor_rotulos(ws, r0, caixa=False):
    """Escreve os rótulos do motor (coluna B) a partir da linha r0 e devolve {id: linha}."""
    rows, r = {}, r0
    for titulo_, itens in [("Premissas do cenário (links para Premissas)", [(p[0], p[2]) for p in PARAMS]),
                           ("Derivadas", [(d[0], d[1]) for d in DERIV]),
                           ("Benefício, ganho e P&L em dois blocos", RESULT)]:
        put(ws, f"A{r}", titulo_, "label", bold=True)
        r += 1
        for pid, rot in itens:
            put(ws, f"B{r}", rot, "label", bold=pid in ("TOT", "L_POL", "L_APR"))
            rows[pid] = r
            r += 1
    if not caixa:
        return rows
    put(ws, f"A{r}", "Fluxo de caixa da onda realizada (anual entra na renovação) e payback", "label", bold=True)
    r += 1
    extra = [("fa1", "φ × (1 − religamento)"), *[(f"la_{c}", f"Anuidade líquida · {NOME_CANAL[c]}") for c in CANAIS]]
    extra += [(f"RP2_{m}", f"P2 · anuidades recebidas · renovação no mês {m}") for m in range(1, 13)]
    extra += [(f"UP2_{m}", f"P2 · retidos-equivalentes · renovação no mês {m}") for m in range(1, 13)]
    extra += [(f"RRa_{m}", f"R anual · anuidades recebidas · mês {m}") for m in range(1, 13)]
    extra += [(f"URa_{m}", f"R anual · retidos-equivalentes · mês {m}") for m in range(1, 13)]
    extra += [(f"cum{t}", f"Caixa acumulado · mês {t}") for t in range(1, MESES + 1)]
    extra += [(f"flag{t}", f"Mês se acumulado ≥ 0 · mês {t} (99 = não)") for t in range(1, MESES + 1)]
    extra += [("PB", f"Payback (meses; 99 = não paga até o mês {MESES})"), ("CX12", "Caixa nos 12 primeiros meses")]
    for pid, rot in extra:
        put(ws, f"B{r}", rot, "label", bold=pid in ("PB", "CX12"), size=9 if pid.startswith(("flag", "U")) else 10)
        rows[pid] = r
        r += 1
    return rows


def motor_coluna(ws, col, rows, fonte_param, eco_blk, caixa=False):
    """Preenche uma coluna do motor. fonte_param(chave) → referência da premissa (link para Premissas)."""
    R = {pid: f"{col}{rows[pid]}" for pid in rows}
    fmt_res = {pid: F_BRL for pid, _ in RESULT}
    fmt_res.update({"N_pe": F_INT, "N_R": F_INT})
    for pid, chave, _, fmt in PARAMS:
        put(ws, R[pid], f"={fonte_param(chave)}", fmt=fmt)
    k, H = R["k"], R["H"]
    f = {"M": f"=IF({k}>0,(1-(1-{k})^{H})/{k},{H})", "fm": f"={R['phi']}*{R['M']}",
         "fa": f"={R['phi']}*(1-{R['rel']})*MIN({H},12)", "nivel": f'=IF({R["modo"]}="nivel",1,0)',
         "urd": f"=-{R['ef_d']}/{R['pc_m']}", "urc": f"=-{R['ef_c']}/{R['pc_m']}", "ura": f"=-{R['ef_a']}/{R['pc_a']}",
         "pe": f"={R['push']}+{R['email']}"}
    for c in CANAIS:
        f[f"mm_{c}"] = f"={R['pm']}*(1-{R['t_' + c]})-{R['cs']}"
        f[f"ma_{c}"] = f"={R['pa']}/12*(1-{R['t_' + c]})-{R['cs']}"
    for pid, _, fmt in DERIV:
        put(ws, R[pid], f[pid], fmt=fmt)

    n_cols, p_cols = dict(zip(CANAIS, "CDEF")), dict(zip(CANAIS, "HIJK"))

    def soma(bid, tipo, marg):  # Σ_canal (n ou Σp) × margem do canal
        cols = n_cols if tipo == "n" else p_cols
        return "(" + "+".join(f"{ref(S_ECO, ab(cols[c], eco_blk[bid]))}*{R[marg + '_' + c]}" for c in CANAIS) + ")"

    def n(bid):
        return ref(S_ECO, ab("G", eco_blk[bid]))

    def benef(bid, fator, ur, ef, marg):
        return (f"={R[fator]}*IF({R['nivel']}=1,{R[ur]}*{soma(bid, 'p', marg)},"
                f"-{R[ef]}*{soma(bid, 'n', marg)})")

    pe_f = f"({R['pe']}+{R['fad']})"
    g = {
        "B_P1d": benef("P1d", "fm", "urd", "ef_d", "mm"), "B_P1c": benef("P1c", "fm", "urc", "ef_c", "mm"),
        "B_P1c_d": benef("P1c", "fm", "urd", "ef_d", "mm"), "B_P1h": benef("P1h", "fm", "urd", "ef_d", "mm"),
        "B_P2": benef("P2", "fa", "ura", "ef_a", "ma"), "B_P2h": benef("P2h", "fa", "ura", "ef_a", "ma"),
        "B_Rm": f"={R['u_wa']}*{R['fm']}*{soma('Rm', 'n', 'mm')}", "B_Ra": f"={R['u_wa']}*{R['fa']}*{soma('Ra', 'n', 'ma')}",
        "G_P1d": f"={R['B_P1d']}-{n('P1d')}*{pe_f}",
        "G_P1c": f"={R['B_P1c']}-{n('P1c')}*({R['pe']}+{R['fad']}+{R['r']}*{R['cupom']})",
        "G_P1c_d": f"={R['B_P1c_d']}-{n('P1c')}*{pe_f}", "G_P1h": f"={R['B_P1h']}-{n('P1h')}*{pe_f}",
        "G_P2": f"={R['B_P2']}-{n('P2')}*{pe_f}", "G_P2h": f"={R['B_P2h']}-{n('P2h')}*{pe_f}",
        "G_R": f"={R['B_Rm']}+{R['B_Ra']}-({n('Rm')}+{n('Ra')})*({R['wa']}+{R['fad']})",
        "POL_B1": f"={R['B_P1d']}+{R['B_P1c_d']}+{R['B_P1h']}",
        "POL_C1": f"=-({n('P1d')}+{n('P1c')}+{n('P1h')})*{pe_f}",
        "POL_B2": f"={R['B_P2']}+{R['B_P2h']}", "POL_C2": f"=-({n('P2')}+{n('P2h')})*{pe_f}",
        "L_POL": f"={R['POL_B1']}+{R['POL_C1']}+{R['POL_B2']}+{R['POL_C2']}-{R['genai']}",
        "E1": f"={R['G_P1c_d']}-{R['G_P1c']}", "E2": f"=-{R['G_R']}", "HOLD": f"={R['G_P1h']}+{R['G_P2h']}",
        "L_APR": f"={R['E1']}+{R['E2']}+{R['HOLD']}", "TOT": f"={R['L_POL']}-{R['L_APR']}",
        "L_P1": f"={R['G_P1d']}", "L_cup": f"={R['G_P1c']}", "L_P2": f"={R['G_P2']}", "L_R": f"={R['G_R']}",
        "L_G": f"=-{R['genai']}", "SOMA": f"=SUM({R['L_P1']}:{R['L_G']})",
        "N_pe": f"={n('P1d')}+{n('P1c')}+{n('P2')}", "N_R": f"={n('Rm')}+{n('Ra')}",
        "C_canal": f"={R['N_pe']}*{R['pe']}+{R['N_R']}*{R['wa']}", "C_fad": f"=({R['N_pe']}+{R['N_R']})*{R['fad']}",
        "C_cup": f"={n('P1c')}*{R['r']}*{R['cupom']}", "CUSTO": f"={R['C_canal']}+{R['C_cup']}+{R['genai']}",
        "RESERVA": f"={R['C_canal']}+{n('P1c')}*{R['res']}*{R['cupom']}+{R['genai']}",
        "EST_CX": f"={R['C_canal']}+{n('P1c')}*{R['est']}*{R['cupom']}+{R['genai']}",
        "EST_L": f"={R['TOT']}-{n('P1c')}*({R['est']}-{R['r']})*{R['cupom']}",
        "B_men": f"={R['B_P1d']}+{R['B_P1c']}+{R['B_Rm']}", "C_fix": f"={R['C_canal']}+{R['C_fad']}+{R['genai']}",
    }
    for pid, _ in RESULT:
        put(ws, R[pid], g[pid], fmt=fmt_res[pid], bold=pid in ("TOT", "L_POL", "L_APR"))
    if not caixa:
        return R

    put(ws, R["fa1"], f"={R['phi']}*(1-{R['rel']})", fmt="0.0000")
    for c in CANAIS:
        put(ws, R[f"la_{c}"], f"={R['pa']}*(1-{R['t_' + c]})", fmt=F_BRL2)
    cp2, np2, nra = dict(zip(CANAIS, "CDEF")), dict(zip(CANAIS, "GHIJ")), dict(zip(CANAIS, "KLMN"))
    E = lambda col_, m: ref(S_ECO, ab(col_, ECO_D + m))  # noqa: E731
    for m in range(1, 13):
        sp_l = "+".join(f"{E(cp2[c], m)}*{R['la_' + c]}" for c in CANAIS)
        n_l = "+".join(f"{E(np2[c], m)}*{R['la_' + c]}" for c in CANAIS)
        ra_l = "+".join(f"{E(nra[c], m)}*{R['la_' + c]}" for c in CANAIS)
        put(ws, R[f"RP2_{m}"], f"={R['fa1']}*IF({R['nivel']}=1,{R['ura']}*({sp_l}),-{R['ef_a']}*({n_l}))", fmt=F_BRL)
        put(ws, R[f"UP2_{m}"], f"={R['fa1']}*IF({R['nivel']}=1,{R['ura']}*SUM({E('C', m)}:{E('F', m)}),"
                               f"-{R['ef_a']}*SUM({E('G', m)}:{E('J', m)}))", fmt="#,##0.000")
        put(ws, R[f"RRa_{m}"], f"={R['fa1']}*{R['u_wa']}*({ra_l})", fmt=F_BRL)
        put(ws, R[f"URa_{m}"], f"={R['fa1']}*{R['u_wa']}*SUM({E('K', m)}:{E('N', m)})", fmt="#,##0.000")
    for t in range(1, MESES + 1):
        tt = min(t, 12)
        frac = f"IF({k}>0,(1-(1-{k})^MIN({tt},{H}))/(1-(1-{k})^{H}),MIN({tt},{H})/{H})"
        rec = f"SUM({R['RP2_1']}:{R['RP2_' + str(tt)]})+SUM({R['RRa_1']}:{R['RRa_' + str(tt)]})"
        serv = "+".join(f"({R[f'UP2_{m}']}+{R[f'URa_{m}']})*{min(t, m + 11) - m + 1}" for m in range(1, tt + 1))
        put(ws, R[f"cum{t}"], f"={R['B_men']}*{frac}+{rec}-{R['cs']}*({serv})-{R['C_fix']}-{R['C_cup']}*MIN({t},3)/3",
            fmt=F_BRL)
        put(ws, R[f"flag{t}"], f"=IF({R['cum' + str(t)]}>=-0.005,{t},99)", fmt="0")
    put(ws, R["PB"], f"=MIN({R['flag1']}:{R['flag' + str(MESES)]})", fmt="0", bold=True)
    put(ws, R["CX12"], f"={R['cum12']}", fmt=F_BRL, bold=True)
    return R


# ============================================================================================ Break-even
def aba_breakeven(wb, cel, r_c):
    ws = wb.create_sheet(S_BE)
    P = lambda k: ref(S_PREM, ab("G", cel[k]))  # noqa: E731
    E = lambda c: ref(S_ECO, c)  # noqa: E731
    titulo(ws, "Break-even de uplift por oferta × canal e r de break-even do cupom",
           "Quanto o contato precisa reduzir a saída para pagar o próprio custo (canal, oferta e fadiga), contra o que a "
           "campanha mediu. Valor de retenção, p médio e custos no cenário ativo.")
    put(ws, "A3", "Cenário ativo:", "label", bold=True)
    put(ws, "C3", f"={ref(S_PREM, '$C$4')}", bold=True)
    secao(ws, 5, "1 · Uplift de break-even por oferta × canal (por cliente contatado)", 15)
    put(ws, "A6", "Absoluto: custo ÷ valor de retenção (redução da probabilidade de saída que paga o contato). "
                  "Relativo: absoluto ÷ p médio do bloco (o que a π usa com p em nível). Folga = observado − break-even.",
        "note")
    cab = ["Público", "Oferta", "Canal", "Valor médio de retenção", "p médio", "Custo do canal", "Fadiga [H]",
           "Custo da oferta", "Custo por contato", "Uplift abs. de break-even", "Uplift abs. observado", "Folga (p.p.)",
           "Uplift rel. de break-even", "Uplift rel. observado", "Paga o contato?"]
    cabecalho(ws, 7, 1, cab, 42)
    canal_custo = {"push + e-mail": f"({P('custo_push')}+{P('custo_email')})", "WhatsApp": P("custo_whatsapp"),
                   "CS": P("custo_cs")}
    casos = [("P1 mensal", "desafio", "push + e-mail", "P1d"), ("P1 mensal", "cupom", "push + e-mail", "P1c"),
             ("P1 mensal", "desafio", "WhatsApp", "P1d"), ("P1 mensal", "desafio", "CS", "P1d"),
             ("P2 anual ativo", "desafio", "push + e-mail", "P2"), ("P2 anual ativo", "desafio", "WhatsApp", "P2"),
             ("P2 anual ativo", "desafio", "CS", "P2"), ("R desligado (anual)", "WhatsApp", "WhatsApp", "Ra")]
    for i, (pub, of, canal, bid) in enumerate(casos):
        row = 8 + i
        put(ws, f"A{row}", pub, "label")
        put(ws, f"B{row}", of, "label")
        put(ws, f"C{row}", canal, "label")
        put(ws, f"D{row}", f"={E(ab('E', r_c[bid]))}", fmt=F_BRL2)
        put(ws, f"E{row}", f"={E(ab('D', r_c[bid]))}" if bid != "Ra" else "–", fmt=F_PCT)
        put(ws, f"F{row}", f"={canal_custo[canal]}", fmt=F_BRL2)
        put(ws, f"G{row}", f"={P('custo_fadiga_contato')}", fmt=F_BRL2)
        put(ws, f"H{row}", f"={P('resgate_r')}*{P('custo_cupom_mensal')}" if of == "cupom" else "=0", fmt=F_BRL2)
        put(ws, f"I{row}", f"=F{row}+G{row}+H{row}", fmt=F_BRL2)
        put(ws, f"J{row}", f"=IF(D{row}>0,I{row}/D{row},NA())", fmt=F_PCT2)
        put(ws, f"K{row}", f"={E(ab('F', r_c[bid]))}", fmt=F_PCT2)
        put(ws, f"L{row}", f"=(K{row}-J{row})*100", fmt=F_PP)
        if bid != "Ra":
            put(ws, f"M{row}", f"=IF(E{row}>0,J{row}/E{row},NA())", fmt=F_PCT)
            put(ws, f"N{row}", f"={E(ab('H', r_c[bid]))}", fmt=F_PCT)
        else:
            put(ws, f"M{row}", "–", "note")
            put(ws, f"N{row}", "–", "note")
        put(ws, f"O{row}", f'=IF(K{row}>=J{row},"sim","não")', bold=True, align="center")
    put(ws, "A17", "Uplift observado = efeito da campanha de 10/08 (results.json: campanha) no cenário ativo; em R, o "
                   "WhatsApp não foi testado e o observado é a premissa [H] (zero no base). CS não foi testado (uplift_cs "
                   "= 0). No P1 com cupom, o break-even absoluto é contra 'não contatar'.", "note")

    secao(ws, 19, "2 · Break-even do cupom contra o desafio no P1 mensal e r de break-even contra o clique observado", 15)
    put(ws, "A20", "Mesma conta de politica.break_even_cupom: valor de retenção do P1 com o mix de canais. Redução extra "
                   "necessária = r × custo do cupom ÷ V; observada = −(efeito cupom − efeito desafio); r de break-even = "
                   "observada × V ÷ custo do cupom. Acima do r de break-even, o cupom perde para o desafio.", "note")
    cabecalho(ws, 21, 1, ["Cenário", "", "", "Taxa média pelo mix de canais", "V do P1 (mix de canais)",
                          "Redução extra necessária", "Redução extra observada (agosto)", "r de break-even",
                          "r do cenário", "r observado (clique)", "Limite superior do IC do clique",
                          "Cupom paga contra o desafio?"], 52)
    rows = {}
    for i, (rot, cc) in enumerate([("base (referência do notebook 12)", "E"), ("ativo", "G")]):
        row = 22 + i
        Q = lambda kk, cc=cc: ref(S_PREM, ab(cc, cel[kk]))  # noqa: E731
        put(ws, f"A{row}", rot, "label")
        put(ws, f"D{row}", "=" + "+".join(f"{Q('mix_canal__' + c)}*{Q('taxa_canal_' + c)}" for c in CANAIS), fmt=F_PCT2)
        kk, HH = Q("churn_pos_retencao_k"), Q("horizonte_meses")
        put(ws, f"E{row}", f"={Q('persistencia_phi')}*({Q('preco_mensal')}*(1-D{row})-{Q('custo_servir_mes')})"
                           f"*IF({kk}>0,(1-(1-{kk})^{HH})/{kk},{HH})", fmt=F_BRL2)
        put(ws, f"F{row}", f"={Q('resgate_r')}*{Q('custo_cupom_mensal')}/E{row}", fmt=F_PCT2)
        put(ws, f"G{row}", f"=-({Q('uplift_mensal_cupom')}-{Q('uplift_mensal_desafio')})", fmt=F_PCT2)
        put(ws, f"H{row}", f"=G{row}*E{row}/{Q('custo_cupom_mensal')}", fmt=F_PCT, bold=True)
        put(ws, f"I{row}", f"={Q('resgate_r')}", fmt=F_PCT)
        put(ws, f"J{row}", f"={ref(S_PREM, ab('E', cel['resgate_r']))}", fmt=F_PCT)
        lim = PREM["resgate_r"].get("limite_superior_ic_clique")
        put(ws, f"K{row}", lim if lim is not None else "–", "input", fmt=F_PCT,
            comment="premissas.json: resgate_r.limite_superior_ic_clique")
        put(ws, f"L{row}", f'=IF(I{row}<=H{row},"sim","não: r acima do break-even")', bold=True)
        rows["base" if cc == "E" else "ativo"] = row
    put(ws, "A25", "Leitura: o cupom de agosto só empataria com o desafio se o resgate ficasse abaixo do r de "
                   "break-even; com o clique como resgate, já fica acima. Por isso o cupom fica só no braço B do E1 "
                   "(decisão 49), e a perda esperada dele aparece como custo do aprendizado na aba P&L.", "note")
    larguras(ws, {"A": 32, "B": 10, "C": 14, **{L(j): 15 for j in range(4, 16)}})
    return rows


# ============================================================================================ P&L e payback
def aba_pl(wb, cel, r_blk):
    ws = wb.create_sheet(S_PL)
    titulo(ws, "P&L e payback · valor de uma onda da π na carteira de 30/09: política − custo do aprendizado",
           "Decisão fixa no base; o cenário muda o mundo. Política = desafio em todo elegível − GenAI. Custo do "
           "aprendizado = E1 (cupom no lugar do desafio), E2 (WhatsApp no R) e holdout (ganho que ele deixa de capturar).")
    put(ws, "A3", "Cenário ativo:", "label", bold=True)
    put(ws, "C3", f"={ref(S_PREM, '$C$4')}", bold=True)
    put(ws, "D3", "← escolha em Premissas!C4", "note")

    r0 = 80
    secao(ws, r0 - 2, "Motor de cálculo (mesma conta de src/vitaliza/roi.py); colunas: ativo, pessimista, base, otimista", 6)
    cabecalho(ws, r0 - 1, 2, ["Linha", "Ativo", "pessimista", "base", "otimista"])
    rows = motor_rotulos(ws, r0, caixa=True)
    motores = {}
    for col, cen_col in zip("CDEF", "GDEF"):
        motores[col] = motor_coluna(ws, col, rows, lambda k, cc=cen_col: ref(S_PREM, ab(cc, cel[k])), r_blk, caixa=True)

    # ---- 1. P&L em dois blocos por cenário
    secao(ws, 5, "1 · P&L de uma onda por cenário (R$): política e custo do aprendizado", 7)
    cabecalho(ws, 6, 2, ["Linha", "pessimista", "base", "otimista", "Ativo"])
    blocos = [
        ("POLÍTICA (desafio por push + e-mail em todo P1 e P2 ativo elegível)", None, True),
        ("P1 mensal elegível · benefício do desafio", "POL_B1", False),
        ("P1 mensal elegível · contato e fadiga", "POL_C1", False),
        ("P2 ativo elegível · benefício do desafio", "POL_B2", False),
        ("P2 ativo elegível · contato e fadiga", "POL_C2", False),
        ("GenAI (R$ 500/mês)", "L_G", False),
        ("Lucro da política", "L_POL", True),
        ("CUSTO DO APRENDIZADO (positivo = custa)", None, True),
        ("E1 · cupom no lugar do desafio no braço B", "E1", False),
        ("E2 · WhatsApp no R (uplift não medido)", "E2", False),
        ("Holdout de 10% · ganho do desafio não capturado", "HOLD", False),
        ("Custo do aprendizado", "L_APR", True),
        ("VALOR DE UMA ONDA (política − aprendizado)", "TOT", True),
        ("", None, False),
        ("Conferência · soma das filas realizadas (P1, E1, P2, E2, GenAI)", "SOMA", False),
        ("Caixa nos 12 primeiros meses", "CX12", False),
        (f"Payback em caixa (meses; 99 = não paga até o mês {MESES})", "PB", False),
        ("Custo esperado em caixa (canal + cupom + GenAI)", "CUSTO", False),
        ("Orçamento reservado (teto R$ 40 mil)", "RESERVA", False),
        ("Estresse de caixa (todos resgatam o cupom)", "EST_CX", False),
        ("Valor da onda no estresse (todos resgatam)", "EST_L", False),
    ]
    rr = 7
    res_rows = {}
    for rot, pid, neg in blocos:
        put(ws, f"B{rr}", rot, "label", bold=neg)
        if pid:
            for col_out, col_m in zip("CDEF", "DEFC"):
                put(ws, f"{col_out}{rr}", f"={motores[col_m][pid]}", fmt="0" if pid == "PB" else F_BRL, bold=neg)
            res_rows[pid] = rr
        if neg and pid:
            borda_topo(ws, rr, 2, 6)
        rr += 1
    for rot, chave, fmt in [("P(lucro da política > 0) · bootstrap 10 mil", "p_pol", F_PCT),
                            ("P(valor da onda > 0) · bootstrap 10 mil", "p_tot", F_PCT),
                            ("Valor da onda · percentil 5 do bootstrap", "p05", F_BRL),
                            ("Valor da onda · percentil 95 do bootstrap", "p95", F_BRL)]:
        put(ws, f"B{rr}", rot, "label")
        res_rows[chave] = rr
        rr += 1
    put(ws, f"B{rr}", "Bootstrap (notebook 15): uplifts pelo IC95% da campanha, premissas [H] fixas no cenário. "
                      "Integrado ([H] sorteadas na faixa): ver Checks. Fadiga é custo econômico, não sai do caixa.", "note")

    # ---- 2. fluxo de caixa mensal do cenário ativo (onda realizada)
    A = motores["C"]
    r1 = rr + 3
    mc = {t: L(2 + t) for t in range(1, MESES + 1)}
    c_tot, c_12 = L(3 + MESES), L(4 + MESES)
    secao(ws, r1, "2 · Fluxo de caixa mensal da onda realizada, cenário ativo (R$). Caixa: mensal paga todo mês; anual "
                  "paga a anuidade na renovação e custa o servir nos 12 meses seguintes. Mês 1 = outubro de 2026", 4 + MESES)
    cabecalho(ws, r1 + 1, 1, ["", "Linha", *[f"Mês {t}" for t in range(1, MESES + 1)], "Valor da onda",
                              "Caixa em 12 meses"])
    w1, w2, w3 = r1 + 2, r1 + 3, r1 + 4
    put(ws, f"B{w1}", "Peso · retenção mensal (1 − k)^(t−1)", "note", size=9)
    put(ws, f"B{w2}", "Peso · parcela do cupom", "note", size=9)
    put(ws, f"B{w3}", "Mês 1 (custos de disparo)", "note", size=9)
    for t in range(1, MESES + 1):
        c = mc[t]
        put(ws, f"{c}{w1}", f"=IF({t}<={A['H']},IF({A['k']}>0,(1-{A['k']})^({t}-1)*{A['k']}/(1-(1-{A['k']})^{A['H']}),"
                            f"1/{A['H']}),0)", fmt="0.0000", size=9)
        put(ws, f"{c}{w2}", f"=IF({t}<=3,1/3,0)", fmt="0.0000", size=9)
        put(ws, f"{c}{w3}", f"=IF({t}=1,1,0)", fmt="0", size=9)

    def serv(u, t):
        ms = range(max(1, t - 11), min(t, 12) + 1)
        return f"=-{A['cs']}*(" + "+".join(A[f"{u}_{m}"] for m in ms) + ")"

    def n(bid):
        return ref(S_ECO, ab("G", r_blk[bid]))

    linhas = [
        ("P1 · desafio · mensalidades retidas", lambda t: f"={A['B_P1d']}*{mc[t]}${w1}"),
        ("P1 · desafio · contato", lambda t: f"=-{n('P1d')}*{A['pe']}*{mc[t]}${w3}"),
        ("P2 ativo · anuidades na renovação", lambda t: f"={A['RP2_' + str(t)]}" if t <= 12 else "=0"),
        ("P2 ativo · custo de servir dos retidos", lambda t: serv("UP2", t)),
        ("P2 ativo · contato", lambda t: f"=-{n('P2')}*{A['pe']}*{mc[t]}${w3}"),
        ("E1 · cupom · mensalidades retidas", lambda t: f"={A['B_P1c']}*{mc[t]}${w1}"),
        ("E1 · cupom · contato", lambda t: f"=-{n('P1c')}*{A['pe']}*{mc[t]}${w3}"),
        ("E1 · cupom · descontos resgatados", lambda t: f"=-{A['C_cup']}*{mc[t]}${w2}"),
        ("E2 · WhatsApp · religamento mensal", lambda t: f"={A['B_Rm']}*{mc[t]}${w1}"),
        ("E2 · WhatsApp · anuidades na renovação", lambda t: f"={A['RRa_' + str(t)]}" if t <= 12 else "=0"),
        ("E2 · WhatsApp · custo de servir", lambda t: serv("URa", t)),
        ("E2 · WhatsApp · mensagens", lambda t: f"=-{A['N_R']}*{A['wa']}*{mc[t]}${w3}"),
        ("Fadiga de contato (econômico, não caixa) [H]", lambda t: f"=-{A['C_fad']}*{mc[t]}${w3}"),
        ("GenAI (R$ 500/mês)", lambda t: f"=-{A['genai']}*{mc[t]}${w3}"),
    ]
    r = w3 + 1
    l0 = r
    for rot, fx in linhas:
        put(ws, f"B{r}", rot, "label")
        for t in range(1, MESES + 1):
            put(ws, f"{mc[t]}{r}", fx(t), fmt=F_BRL)
        put(ws, f"{c_tot}{r}", f"=SUM({mc[1]}{r}:{mc[MESES]}{r})", fmt=F_BRL, bold=True)
        put(ws, f"{c_12}{r}", f"=SUM({mc[1]}{r}:{mc[12]}{r})", fmt=F_BRL)
        r += 1
    put(ws, f"B{r}", "Valor de uma onda · caixa do mês", "label", bold=True)
    for t in range(1, MESES + 1):
        put(ws, f"{mc[t]}{r}", f"=SUM({mc[t]}{l0}:{mc[t]}{r - 1})", fmt=F_BRL, bold=True)
    put(ws, f"{c_tot}{r}", f"=SUM({mc[1]}{r}:{mc[MESES]}{r})", fmt=F_BRL, bold=True)
    put(ws, f"{c_12}{r}", f"=SUM({mc[1]}{r}:{mc[12]}{r})", fmt=F_BRL, bold=True)
    borda_topo(ws, r, 2, 4 + MESES)
    r_tot = r
    r += 1
    put(ws, f"B{r}", "Caixa acumulado", "label", bold=True)
    for t in range(1, MESES + 1):
        put(ws, f"{mc[t]}{r}", f"={mc[t]}{r - 1}" if t == 1 else f"={mc[t - 1]}{r}+{mc[t]}{r - 1}", fmt=F_BRL, bold=True)
    r += 2
    put(ws, f"B{r}", "Payback da onda em caixa (meses)", "label", bold=True)
    put(ws, f"C{r}", f'=IF({A["PB"]}=99,"não paga até o mês {MESES}",{A["PB"]})', bold=True, align="left")
    larguras(ws, {"A": 3, "B": 58, **{L(j): 12 for j in range(3, 5 + MESES)}})
    ws.column_dimensions[c_tot].width = 15
    ws.column_dimensions[c_12].width = 15
    ws.freeze_panes = "C7"
    return motores, res_rows, {"tot": r_tot, "col_tot": c_tot, "col_12": c_12}


# ============================================================================================ Sensibilidade
ROT_SENS = {"modo_p": "p absoluto (alternativa) [H]", "resgate_r": "Resgate do cupom r [H]",
            "persistencia_phi": "Persistência φ [H]", "churn_pos_retencao_k": "Churn depois de retido k [H]",
            "uplift_mensal_desafio": "Uplift desafio mensal (IC)", "uplift_anual_ativo_desafio": "Uplift desafio anual ativo (IC)",
            "uplift_mensal_cupom": "Uplift cupom mensal (IC)", "uplift_whatsapp_R": "Uplift WhatsApp em R [H]",
            "custo_fadiga_contato": "Custo de fadiga por contato [H]"}


def aba_sens(wb, cel, r_blk):
    ws = wb.create_sheet(S_SENS)
    tab = POL["sensibilidade"]["tabela"]
    alvo = POL["sensibilidade"].get("alvo", "lucro realizado")
    pid_alvo = "L_POL" if "política" in alvo else "TOT"
    sens = [d["premissa"] for d in tab]
    titulo(ws, "Sensibilidade · tornado de φ, r, k, fadiga e uplifts (uma premissa por vez)",
           f"Alvo: {alvo} (o mesmo do notebook 12). Cada premissa vai ao extremo pessimista e otimista da faixa do "
           "premissas.json; as outras ficam no base. Decisão fixa no base; inclui a GenAI. Motor por coluna, embaixo.")
    r0 = 44
    variantes = [("base", None, None)] + [(f"{k} · {lado}", k, lado) for k in sens for lado in ("pessimista", "otimista")]
    secao(ws, r0 - 2, "Motor de cálculo por variante (colunas)", 6)
    cabecalho(ws, r0 - 1, 2, ["Linha", *[v[0] for v in variantes]], 54)
    rows = motor_rotulos(ws, r0)
    mot = {}
    for j, (nome, k, lado) in enumerate(variantes):
        col = L(3 + j)
        col_cen = {"pessimista": "D", "otimista": "F"}

        def fonte(chave, k=k, lado=lado):
            if chave == k and f"{k}_alternativa" in cel:  # alternativa de modelagem (ex.: modo_p): os dois lados
                return ref(S_PREM, ab("E", cel[f"{k}_alternativa"]))
            return ref(S_PREM, ab(col_cen[lado] if chave == k else "E", cel[chave]))
        mot[nome] = motor_coluna(ws, col, rows, fonte, r_blk)
        ws.column_dimensions[col].width = 14

    secao(ws, 4, f"Tornado: {alvo} (R$) com a premissa no extremo; valor da onda ao lado", 13)
    cabecalho(ws, 5, 1, ["Premissa", "", "Pessimista", "Base", "Otimista", "Amplitude", "Δ pessimista", "Δ otimista",
                         "Valor pess.", "Valor base", "Valor otim.", "Onda · pess.", "Onda · otim."], 30)
    for i, k in enumerate(sens):
        row = 6 + i
        put(ws, f"A{row}", ROT_SENS.get(k, k), "label")
        put(ws, f"C{row}", f"={mot[f'{k} · pessimista'][pid_alvo]}", fmt=F_BRL)
        put(ws, f"D{row}", f"={mot['base'][pid_alvo]}", fmt=F_BRL)
        put(ws, f"E{row}", f"={mot[f'{k} · otimista'][pid_alvo]}", fmt=F_BRL)
        put(ws, f"F{row}", f"=E{row}-C{row}", fmt=F_BRL, bold=True)
        put(ws, f"G{row}", f"=C{row}-D{row}", fmt=F_BRL)
        put(ws, f"H{row}", f"=E{row}-D{row}", fmt=F_BRL)
        fmt = "General" if k == "modo_p" else (F_BRL2 if k.startswith("custo") else F_PCT2)
        alt_ = cel.get(f"{k}_alternativa")
        for col, cc in zip("IJK", "DEF"):
            fonte_v = ab("E", alt_) if (alt_ and cc != "E") else ab(cc, cel[k])
            put(ws, f"{col}{row}", f"={ref(S_PREM, fonte_v)}", fmt=fmt)
        put(ws, f"L{row}", f"={mot[f'{k} · pessimista']['TOT']}", fmt=F_BRL)
        put(ws, f"M{row}", f"={mot[f'{k} · otimista']['TOT']}", fmt=F_BRL)
    last = 5 + len(sens)
    put(ws, f"A{last + 1}", "Ordem fixa pela amplitude do notebook 12 (results.json: politica.sensibilidade). r e o "
                            "uplift do cupom e do WhatsApp não mexem no lucro da política: entram só no custo do "
                            "aprendizado (colunas L e M, valor da onda).", "note")
    ch = BarChart()
    ch.type = "bar"
    ch.grouping = "clustered"
    ch.overlap = 100
    ch.title = f"Δ do {alvo} contra o base (R$)"
    ch.y_axis.numFmt = "#,##0"
    ch.y_axis.majorGridlines = None
    ch.add_data(Reference(ws, min_col=7, max_col=8, min_row=5, max_row=last), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=6, max_row=last))
    ch.series[0].graphicalProperties.solidFill = "C43B15"
    ch.series[1].graphicalProperties.solidFill = "00876A"
    ch.x_axis.scaling.orientation = "maxMin"
    ch.height, ch.width = 9, 20
    ws.add_chart(ch, f"A{last + 3}")
    larguras(ws, {"A": 34, "B": 44})
    ws.freeze_panes = "C6"
    return mot, pid_alvo


# ============================================================================================ Checks
def aba_checks(wb, cel, r_c, motores, mensal, mot_sens, pid_alvo, be_rows):
    ws = wb.create_sheet(S_CHK)
    titulo(ws, "Checks · Excel = Python (results.json) e consistência interna",
           "Referências em azul vêm de outputs/results.json (notebooks 12 e 15) e do premissas.json, gravadas pelo "
           "gerador. Status = OK se |Excel − referência| ≤ tolerância.")
    put(ws, "A4", "Status geral", "label", bold=True, size=12)
    cabecalho(ws, 6, 1, ["#", "Verificação", "Excel", "Referência", "Diferença", "Tolerância", "Status",
                         "Fonte da referência"])
    PLs = lambda c: ref(S_PL, c)  # noqa: E731
    M = {n: motores[col] for n, col in zip(CEN, "DEF")}
    itens = []
    real = CART.get("lucro_realizado_cenarios_brl", CART["lucro_cenarios_brl"])
    for n in CEN:
        itens.append((f"Valor da onda (lucro realizado) · {n} = politica", f"={PLs(M[n]['TOT'])}", real[n], 1.0,
                      f"results.json: politica.carteira_30_09.lucro_realizado_cenarios_brl.{n}", F_BRL2))
    for n in CEN:
        itens.append((f"Lucro da política · {n} = politica", f"={PLs(M[n]['L_POL'])}",
                      CART["lucro_politica_cenarios_brl"][n], 1.0,
                      f"results.json: politica.carteira_30_09.lucro_politica_cenarios_brl.{n}", F_BRL2))
    for n in CEN:
        for pid, chave in [("E1", "E1_cupom"), ("E2", "E2_whatsapp"), ("HOLD", "holdout_oportunidade"),
                           ("L_APR", "total")]:
            itens.append((f"Custo do aprendizado · {chave} · {n} = politica", f"={PLs(M[n][pid])}",
                          CART["custo_aprendizado_brl"][n][chave], 1.0,
                          f"results.json: politica.carteira_30_09.custo_aprendizado_brl.{n}.{chave}", F_BRL2))
    for n in CEN:
        itens.append((f"Soma das filas realizadas = valor da onda · {n}", f"={PLs(M[n]['SOMA'])}",
                      f"={PLs(M[n]['TOT'])}", 1.0, "consistência interna (P&L e payback)", F_BRL2))
    itens.append(("Economia unitária (Σ blocos contatados − GenAI, ativo) = motor (ativo)",
                  f"={ref(S_ECO, ab('M', r_c['tot']))}", f"={PLs(motores['C']['TOT'])}", 1.0, "consistência interna",
                  F_BRL2))
    ct = mensal["col_tot"]
    itens.append((f"Fluxo de caixa: Σ {MESES} meses = valor da onda (ativo)", f"={PLs(f'{ct}{mensal['tot']}')}",
                  f"={PLs(motores['C']['TOT'])}", 1.0, "consistência interna", F_BRL2))
    itens.append(("Fluxo de caixa: Σ meses 1–12 = caixa em 12 meses do motor (ativo)",
                  f"={PLs(mensal['col_12'] + str(mensal['tot']))}", f"={PLs(motores['C']['CX12'])}", 1.0,
                  "consistência interna", F_BRL2))
    rs = CART["resumo"]
    itens.append(("Lucro esperado base = politica.resumo", f"={PLs(M['base']['TOT'])}", rs["lucro_esperado_brl"], 1.0,
                  "results.json: politica.carteira_30_09.resumo.lucro_esperado_brl", F_BRL2))
    itens.append(("Custo esperado em caixa · base", f"={PLs(M['base']['CUSTO'])}", rs["custo_esperado_brl"], 1.0,
                  "results.json: politica.carteira_30_09.resumo.custo_esperado_brl", F_BRL2))
    itens.append(("Orçamento reservado · base", f"={PLs(M['base']['RESERVA'])}", rs["custo_reservado_brl"], 1.0,
                  "results.json: politica.carteira_30_09.resumo.custo_reservado_brl", F_BRL2))
    est = CART.get("estresse_caixa_brl", {})
    if "caixa_total_brl" in est:
        itens.append(("Estresse de caixa (todos resgatam) · base", f"={PLs(M['base']['EST_CX'])}",
                      est["caixa_total_brl"], 1.0, "results.json: politica.carteira_30_09.estresse_caixa_brl.caixa_total_brl",
                      F_BRL2))
    if "lucro_realizado_brl" in est:
        itens.append(("Valor da onda no estresse de caixa · base", f"={PLs(M['base']['EST_L'])}",
                      est["lucro_realizado_brl"], 1.0,
                      "results.json: politica.carteira_30_09.estresse_caixa_brl.lucro_realizado_brl", F_BRL2))
    itens.append(("Estresse de caixa ≤ R$ 40 mil (folga ≥ 0)",
                  f"={ref(S_PREM, ab('E', cel['orcamento_crm_mes']))}-{PLs(M['base']['EST_CX'])}", 0, None,
                  "teto do enunciado (≥ 0 = OK)", F_BRL2))
    itens.append(("Contatados por push + e-mail + WhatsApp", f"={PLs(M['base']['N_pe'])}+{PLs(M['base']['N_R'])}",
                  rs["contatados"], 0, "results.json: politica.carteira_30_09.resumo.contatados", F_INT))
    itens.append(("Cupons (braço B do E1)", f"={ref(S_ECO, ab('C', r_c['P1c']))}", rs["cupons"], 0,
                  "results.json: politica.carteira_30_09.resumo.cupons", F_INT))
    itens.append(("WhatsApp (braço do E2)", f"={PLs(M['base']['N_R'])}", rs["whatsapp"], 0,
                  "results.json: politica.carteira_30_09.resumo.whatsapp", F_INT))
    itens.append(("WhatsApp ≤ teto de 1.500 (folga ≥ 0)",
                  f"={ref(S_PREM, ab('E', cel['teto_whatsapp_mes']))}-{PLs(M['base']['N_R'])}", 0, None,
                  "teto do enunciado (≥ 0 = OK)", F_INT))
    for d in POL["sensibilidade"]["tabela"]:
        k = d["premissa"]
        for lado in ("pessimista", "otimista"):
            itens.append((f"Sensibilidade · {ROT_SENS.get(k, k)} · {lado}",
                          f"={ref(S_SENS, mot_sens[f'{k} · {lado}'][pid_alvo])}", d[f"{lado}_brl"], 1.0,
                          f"results.json: politica.sensibilidade.tabela[{k}].{lado}_brl", F_BRL2))
    be = POL.get("break_even") or {}
    BEs = lambda c: ref(S_BE, ab(c, be_rows["base"]))  # noqa: E731
    for rot, col, chave, fmt in [("V do P1 (mix de canais) · base", "E", "valor_retencao_P1_brl", F_BRL2),
                                 ("Redução extra necessária do cupom · base", "F", "reducao_extra_necessaria", "0.000000"),
                                 ("Redução extra observada em agosto", "G", "reducao_extra_observada_agosto", "0.000000"),
                                 ("r de break-even do cupom × desafio · base", "H", "r_break_even", "0.000000")]:
        if chave in be:
            itens.append((rot, f"={BEs(col)}", be[chave], 1e-6 if fmt != F_BRL2 else 0.005,
                          f"results.json: politica.break_even.{chave}", fmt))
    pb_ref = ROI.get("payback_meses", {})
    for n in CEN:
        if n in pb_ref:
            pb = pb_ref[n]
            itens.append((f"Payback em caixa · {n} (99 = não paga)", f"={PLs(M[n]['PB'])}", 99 if pb is None else pb, 0,
                          f"results.json: roi.payback_meses.{n}", "0"))
    cols_c = dict(zip(CANAIS, "CDEF"))
    for c in CANAIS:
        itens.append((f"Preço líquido mensal · {NOME_CANAL[c]}", f"={ref(S_ECO, ab(cols_c[c], 8))}",
                      PREM["preco_liquido_mensal"]["valor"][c], 0.005, "premissas.json: preco_liquido_mensal", F_BRL2))
        itens.append((f"Preço líquido anual · {NOME_CANAL[c]}", f"={ref(S_ECO, ab(cols_c[c], 12))}",
                      PREM["preco_liquido_anual"]["valor"][c], 0.005, "premissas.json: preco_liquido_anual", F_BRL2))
    r = 7
    for i, (rot, fx, refv, tol, fonte, fmt) in enumerate(itens):
        put(ws, f"A{r}", i + 1, "label", fmt="0")
        put(ws, f"B{r}", rot, "label")
        put(ws, f"C{r}", fx, fmt=fmt)
        put(ws, f"D{r}", refv, "calc" if isinstance(refv, str) and refv.startswith("=") else "input", fmt=fmt)
        put(ws, f"E{r}", f"=C{r}-D{r}", fmt=fmt)
        if tol is None:
            put(ws, f"F{r}", "≥ 0", "note")
            put(ws, f"G{r}", f'=IF(C{r}>=0,"OK","ERRO")', bold=True, align="center")
        else:
            put(ws, f"F{r}", tol, "input", fmt=fmt if tol >= 0.005 else "0.000000")
            put(ws, f"G{r}", f'=IF(ABS(E{r})<=F{r},"OK","ERRO")', bold=True, align="center")
        put(ws, f"H{r}", fonte, "note", size=9)
        r += 1
    last = r - 1
    n_chk = last - 6
    put(ws, "C4", f'=IF(COUNTIF(G7:G{last},"OK")={n_chk},"OK","ERRO")', bold=True, size=12, align="center")
    put(ws, "D4", f'=COUNTIF(G7:G{last},"OK")&" de {n_chk} checks OK"', "label")
    verde, verm = PatternFill("solid", fgColor="D9F2E9"), PatternFill("solid", fgColor="F9D9D0")
    for rng in (f"G7:G{last}", "C4"):
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"OK"'], fill=verde))
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"ERRO"'], fill=verm))

    # ---- resultados do bootstrap (notebook 15)
    r = last + 3
    secao(ws, r, "Resultados do bootstrap (results.json: roi.bootstrap, notebook 15; 10 mil simulações por cenário)", 9)
    cabecalho(ws, r + 1, 2, ["Cenário", "P(lucro da política > 0)", "P(valor da onda > 0)", "Média da onda",
                             "Percentil 5", "Mediana", "Percentil 95", "Valor pontual da onda"], 30)
    boot_rows = {}
    for i, n in enumerate(["pessimista", "base", "otimista", "integrado"]):
        rr = r + 2 + i
        b = ROI.get("bootstrap", {}).get(n, {})
        put(ws, f"B{rr}", n, "label")
        for col, k, fmt in [("C", "p_politica_pos", F_PCT), ("D", "p_lucro_pos", F_PCT), ("E", "media_brl", F_BRL),
                            ("F", "p05_brl", F_BRL), ("G", "p50_brl", F_BRL), ("H", "p95_brl", F_BRL),
                            ("I", "lucro_ponto_brl", F_BRL)]:
            v = b.get(k)
            put(ws, f"{col}{rr}", v if v is not None else "–", "input", fmt=fmt)
        boot_rows[n] = rr
    put(ws, f"B{r + 7}", "Cenários: premissas [H] fixas no cenário, uplifts reamostrados pelo IC95% da campanha. "
                         "Integrado: [H] triangulares na faixa do premissas.json e modo de p absoluto em 50%.", "note")
    larguras(ws, {"A": 5, "B": 62, "C": 16, "D": 16, "E": 14, "F": 12, "G": 12, "H": 66, "I": 16})
    ws.freeze_panes = "A7"
    return boot_rows


def ligar_bootstrap(wb, res_rows, boot_rows):
    ws = wb[S_PL]
    for chave, col_src in (("p_pol", "C"), ("p_tot", "D"), ("p05", "F"), ("p95", "H")):
        rr = res_rows[chave]
        fmt = F_PCT if chave.startswith("p_") else F_BRL
        for col_out, n in zip("CDE", CEN):
            put(ws, f"{col_out}{rr}", f"={ref(S_CHK, ab(col_src, boot_rows[n]))}", fmt=fmt)
        put(ws, f"F{rr}", f"=INDEX(C{rr}:E{rr},1,{ref(S_PREM, '$C$5')})", fmt=fmt)


# ============================================================================================ recálculo
def recalcular(path: Path) -> str:
    """Recalcula e grava os valores em cache: Excel (COM) no Windows; senão LibreOffice headless."""
    try:
        import win32com.client  # type: ignore
    except ImportError:
        win32com = None
    if win32com is not None:
        xl = win32com.client.DispatchEx("Excel.Application")
        xl.Visible = False
        xl.DisplayAlerts = False
        try:
            wb = xl.Workbooks.Open(str(path.resolve()))
            xl.CalculateFull()
            wb.Save()
            wb.Close(SaveChanges=False)
        finally:
            xl.Quit()
        return "Excel (COM)"
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        out = path.parent / "_lo"
        subprocess.run([soffice, "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(path)],
                       check=True, capture_output=True, timeout=180)
        shutil.move(str(out / path.name), str(path))
        shutil.rmtree(out, ignore_errors=True)
        return "LibreOffice headless"
    return ""


def conferir(path: Path) -> dict:
    """Varre o arquivo recalculado: erros de fórmula e status da aba Checks."""
    wb_v, wb_f = load_workbook(path, data_only=True), load_workbook(path)
    erros, n_form, sem_valor = [], 0, 0
    for ws in wb_f.worksheets:
        wv = wb_v[ws.title]
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    n_form += 1
                    v = wv[c.coordinate].value
                    if v is None:
                        sem_valor += 1
                    elif isinstance(v, str) and v.startswith("#"):
                        erros.append(f"{ws.title}!{c.coordinate}: {v}")
    chk = wb_v[S_CHK]
    falhas = [f"{chk[f'B{r}'].value}: Excel {chk[f'C{r}'].value} × ref {chk[f'D{r}'].value}"
              for r in range(7, chk.max_row + 1) if chk[f"G{r}"].value == "ERRO"]
    return {"formulas": n_form, "sem_valor": sem_valor, "erros": erros, "status_checks": chk["C4"].value,
            "resumo_checks": chk["D4"].value, "falhas": falhas}


def main(recalc: bool = True):
    wb = Workbook()
    wb._named_styles["Normal"].font = Font(name=FONTE, size=10)
    cel = aba_premissas(wb)
    r_eco, r_blk, r_c = aba_economia(wb, cel)
    be_rows = aba_breakeven(wb, cel, r_c)
    motores, res_rows, mensal = aba_pl(wb, cel, r_blk)
    mot_sens, pid_alvo = aba_sens(wb, cel, r_blk)
    boot_rows = aba_checks(wb, cel, r_c, motores, mensal, mot_sens, pid_alvo, be_rows)
    ligar_bootstrap(wb, res_rows, boot_rows)
    for ws in wb.worksheets:
        ws.sheet_properties.tabColor = {S_PREM: "3A5BD9", S_CHK: "00876A"}.get(ws.title, "8A939C")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print("ok", OUT.relative_to(REPO))
    if not recalc:
        return
    motor = recalcular(OUT)
    if not motor:
        print("AVISO: sem Excel nem LibreOffice; arquivo sem valores em cache (o Excel recalcula ao abrir).")
        return
    res = conferir(OUT)
    print(f"recalculado com {motor}: {res['formulas']} fórmulas, {len(res['erros'])} erros, "
          f"{res['sem_valor']} sem valor; Checks: {res['status_checks']} ({res['resumo_checks']})")
    for linha in res["erros"][:50] + res["falhas"]:
        print("  ", linha)
    if res["erros"] or res["status_checks"] != "OK":
        sys.exit(1)


if __name__ == "__main__":
    main(recalc="--sem-recalc" not in sys.argv)
