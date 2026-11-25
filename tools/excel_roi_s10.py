"""Modelo de ROI da Retenção (Excel) da S10, construído do zero: `reports/s10/Vitaliza_S10_Modelo_ROI.xlsx`.

Camada de apresentação da conta canônica (`src/vitaliza/roi.py`, bloco v2, e `politica_v2.py`). Tudo que é conta é
FÓRMULA (nomes definidos = premissas com fonte); só entram como valor (célula azul) os insumos: preços e taxas do
enunciado, uplifts da campanha de 10/08, hipóteses [H] e os dados da carteira de 30/09 (n e Σp por grupo e por corte).
A aba Checks compara cada resultado-chave da planilha com `outputs/results.json` (valores do Python).

Uso:  python tools/excel_roi_s10.py            (gera o .xlsx)
      python tools/excel_roi_s10.py --validar  (gera, recalcula com `formulas`, injeta os valores calculados no arquivo
                                                e confere a aba Checks; precisa de `pip install formulas`)
Somente leitura em src/, notebooks/, outputs/, app/.

Lições (S10): (1) nomes de intervalo não podem parecer célula (v1, v2): usar prefixo; (2) manter o Excel centrado no Base e
deixar só a reversão no seletor evita checks que quebram; (3) validar com `formulas` leva ~20 s e dispensa o Excel;
(4) o custo dos falsos positivos do cupom no Excel usa 'clientes por ciclo' e difere até 3% do Python, que reescala a dobra;
(5) diferença absoluta mora em p.p. (PP2) e as fórmulas dividem por 100: formato Excel não multiplica sem mostrar '%';
(6) negativos com '"−"' na seção negativa de cada formato; texto de fórmula com FIXED também precisa do − à mão;
(7) a Capa tem quebra manual antes dos indicadores: conferir no LibreOffice (render_xl) que nada cai para a página seguinte.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.hyperlink import Hyperlink

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "reports" / "s10" / "Vitaliza_S10_Modelo_ROI.xlsx"
R = json.loads((RAIZ / "outputs" / "results.json").read_text(encoding="utf-8"))
PREM = json.loads((RAIZ / "premissas.json").read_text(encoding="utf-8"))["premissas"]
CART = pd.read_parquet(RAIZ / "outputs" / "cache" / "carteira_v2_30_09.parquet")

# ------------------------------------------------------------------------------------------------------ marca
ASFALTO, VITAL, VITAL_S, VITAL_SOFT = "0D1B2A", "00C389", "007653", "D6F6E9"
PULSO, SOL, NEVOA, LINHA, MUTED = "FF5A47", "FFC83D", "F5F8F6", "DCE3DF", "4A5A68"
AZUL, RISCO = "3A5BD9", "C43B15"
FONTE = "Archivo"
BRL = '[>=1000]"R$" #,##0;[<=-1000]"−R$" #,##0;"R$" #,##0.00'
BRL0 = '"R$" #,##0;[Red]"−R$" #,##0'
# negativos com o menos tipográfico (−), como no Plano e no Board
PCT1, PCT2, PCT0 = '0.0%;"−"0.0%', '0.00%;"−"0.00%', '0%;"−"0%'
N0, N1, N2, N3, N4 = '#,##0;"−"#,##0', '#,##0.0;"−"#,##0.0', '#,##0.00;"−"#,##0.00', '0.000;"−"0.000', '0.0000;"−"0.0000'
X1 = '0.0"×"'
PP2 = '+0.00" p.p.";"−"0.00" p.p.";0.00" p.p."'   # diferença absoluta guardada em p.p. (não em fração)
PP1 = '+0.0" p.p.";"−"0.0" p.p.";0.0" p.p."'

f_base = Font(name=FONTE, size=10, color=ASFALTO)
f_bold = Font(name=FONTE, size=10, bold=True, color=ASFALTO)
f_head = Font(name=FONTE, size=10, bold=True, color="FFFFFF")
f_title = Font(name=FONTE, size=18, bold=True, italic=True, color=ASFALTO)
f_sub = Font(name=FONTE, size=10, italic=True, color=MUTED)
f_sec = Font(name=FONTE, size=11, bold=True, color=VITAL_S)
f_in = Font(name=FONTE, size=10, color=AZUL, bold=True)
f_note = Font(name=FONTE, size=9, color=MUTED)
f_big = Font(name=FONTE, size=20, bold=True, color=ASFALTO)
fill_head = PatternFill("solid", fgColor=ASFALTO)
fill_in = PatternFill("solid", fgColor="E8EEFF")
fill_h = PatternFill("solid", fgColor="FFF3CC")
fill_calc = PatternFill("solid", fgColor="FFFFFF")
fill_soft = PatternFill("solid", fgColor=VITAL_SOFT)
fill_nevoa = PatternFill("solid", fgColor=NEVOA)
fill_total = PatternFill("solid", fgColor="EAF1EE")
fill_sol = PatternFill("solid", fgColor=SOL)
fio = Side(style="thin", color=LINHA)
b_box = Border(left=fio, right=fio, top=fio, bottom=fio)
b_top = Border(top=Side(style="medium", color=ASFALTO))
al_wrap = Alignment(wrap_text=True, vertical="top")
al_c = Alignment(horizontal="center", vertical="center", wrap_text=True)
al_r = Alignment(horizontal="right", vertical="center")

wb = Workbook()
NOMES: dict[str, str] = {}


def q(ws) -> str:
    return "'" + ws.title.replace("'", "''") + "'"


def nome(nm: str, ws, ref: str):
    """Nome definido (Named Range) apontando para ws!ref (ref sem $; vira absoluto)."""
    assert nm not in NOMES, nm
    absr = ":".join("$" + "".join(c for c in p if c.isalpha()) + "$" + "".join(c for c in p if c.isdigit())
                    for p in ref.split(":"))
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"{q(ws)}!{absr}")
    NOMES[nm] = f"{ws.title}!{ref}"


def put(ws, ref, v, font=f_base, fmt=None, fill=None, al=None, border=None):
    c = ws[ref]
    c.value = v
    c.font = font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if al:
        c.alignment = al
    if border:
        c.border = border
    return c


def titulo(ws, t, sub, largura=10):
    ws.sheet_view.showGridLines = False
    put(ws, "A1", t, f_title)
    put(ws, "A2", sub, f_sub)
    ws.row_dimensions[1].height = 28
    for i in range(1, largura + 1):
        ws.cell(3, i).border = Border(bottom=Side(style="thick", color=VITAL))


def secao(ws, r, texto, largura=10):
    put(ws, f"A{r}", texto, f_sec)
    for i in range(1, largura + 1):
        ws.cell(r, i).border = Border(bottom=Side(style="thin", color=VITAL_S))


def cab(ws, r, rotulos, c0=1, h=30):
    for i, t in enumerate(rotulos):
        put(ws, f"{L(c0 + i)}{r}", t, f_head, fill=fill_head, al=al_c, border=b_box)
    ws.row_dimensions[r].height = h


def larguras(ws, ws_larg: dict):
    for k, v in ws_larg.items():
        ws.column_dimensions[k].width = v


def imprimir(ws, titulos_linhas=None, paisagem=True):
    ws.page_setup.orientation = "landscape" if paisagem else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5
    ws.print_options.horizontalCentered = True
    ws.oddFooter.left.text = "Vitaliza · Modelo de ROI da Retenção · S10"
    ws.oddFooter.right.text = "&A · pág. &P de &N"
    if titulos_linhas:
        ws.print_title_rows = titulos_linhas


def inp(c, hip=False):
    c.font = f_in
    c.fill = fill_h if hip else fill_in
    c.border = b_box


def calc(c, fmt=None, bold=False):
    c.font = f_bold if bold else f_base
    c.border = b_box
    if fmt:
        c.number_format = fmt
    return c


# ------------------------------------------------------------------------------------------------------ abas
ws_capa = wb.active
ws_capa.title = "Capa"
ws_pr = wb.create_sheet("Premissas")
ws_ct = wb.create_sheet("Cortes")
ws_pl = wb.create_sheet("P&L")
ws_cn = wb.create_sheet("Cenários")
ws_po = wb.create_sheet("Payoff")
ws_kp = wb.create_sheet("KPIs e gates")
ws_fx = wb.create_sheet("Fluxo de caixa")
ws_ck = wb.create_sheet("Checks")
ws_bs = wb.create_sheet("Base")
for w, cor in [(ws_capa, VITAL), (ws_pr, "3A5BD9"), (ws_ct, VITAL_S), (ws_pl, VITAL_S), (ws_cn, VITAL_S), (ws_po, VITAL_S),
               (ws_kp, VITAL_S), (ws_fx, VITAL_S), (ws_ck, PULSO), (ws_bs, "8A939C")]:
    w.sheet_properties.tabColor = cor

# ======================================================================================================================
# PREMISSAS
# ======================================================================================================================
ws = ws_pr
titulo(ws, "Premissas", "Cada premissa é uma célula nomeada (coluna K). Azul sobre azul-claro = dado/enunciado; azul sobre amarelo = "
       "hipótese [H]; preto = fórmula. Pessimista/Base/Otimista só onde a incerteza muda o lucro.", 11)
larguras(ws, {"A": 46, "B": 15, "C": 20, "D": 70, "E": 13, "F": 13, "G": 13, "H": 13, "I": 13, "J": 13, "K": 22})
LINHA_PR = [5]  # próxima linha


def pr_sec(t):
    r = LINHA_PR[0] + 1
    secao(ws, r, t, 11)
    cab(ws, r + 1, ["Premissa", "Valor", "Unidade", "Fonte", "Tipo", "Pessimista", "Base", "Otimista", "", "", "Nome"], h=22)
    LINHA_PR[0] = r + 1


def pr(rotulo, nm, valor, unid, fonte, tipo, fmt, tri=None, tri_nome=None, tri_formula=False, b_formula=None):
    """Uma premissa. tipo: Enunciado | Campanha | Dado | [H] | Calculada. tri = (pess, base, otim) em F:H."""
    LINHA_PR[0] += 1
    r = LINHA_PR[0]
    put(ws, f"A{r}", rotulo, f_base, al=al_wrap)
    cb = ws[f"B{r}"]
    cb.value = b_formula if b_formula else valor
    cb.number_format = fmt
    if tipo == "Calculada" or b_formula:
        calc(cb, fmt, True)
    else:
        inp(cb, hip=(tipo == "[H]"))
    put(ws, f"C{r}", unid, f_note, al=al_wrap)
    put(ws, f"D{r}", fonte, f_note, al=al_wrap)
    put(ws, f"E{r}", tipo, f_bold if tipo == "[H]" else f_note, al=Alignment(horizontal="center", vertical="top"))
    if tri:
        for col, v in zip("FGH", tri):
            c = ws[f"{col}{r}"]
            c.value = v
            c.number_format = fmt
            if isinstance(v, str) and v.startswith("="):
                calc(c, fmt)
            else:
                inp(c, hip=(tipo == "[H]"))
    if nm:
        nome(nm, ws, f"B{r}")
        put(ws, f"K{r}", nm, f_note)
    if tri_nome:
        nome(tri_nome, ws, f"F{r}:H{r}")
        put(ws, f"K{r}", f"{nm or ''} · {tri_nome}".strip(" ·"), f_note)
    if len(str(fonte)) > 80 or len(rotulo) > 52:
        ws.row_dimensions[r].height = 26 if len(str(fonte)) < 150 else 38
    return r


P = lambda k, f="valor": PREM[k][f]  # noqa: E731
PF = lambda k, n: PREM[k]["faixa"][n]  # noqa: E731
CAMP = R["campanha"]
RV = R["roi_v2"]
RV_PR = {x["nome"]: x for x in R["roi_v2"]["premissas"]}
RV_PHIA = R["roi_v2"]["phi_anual"]

pr_sec("1 · Preços, taxas e custo de servir")
pr("Preço do plano mensal", "preco_mensal", P("preco_mensal"), "R$/mês", "Enunciado p.6 (Preço e receita): R$ 39,90 desde 01/03/2026", "Enunciado", BRL)
pr("Preço do plano anual", "preco_anual", P("preco_anual"), "R$/ano", "Enunciado p.6 (Preço e receita)", "Enunciado", BRL)
pr("Taxa da App Store", "tx_app_store", P("taxa_canal_app_store"), "fração da cobrança", "Enunciado p.6: loja fica com 15%", "Enunciado", PCT2)
pr("Taxa do Google Play", "tx_google_play", P("taxa_canal_google_play"), "fração da cobrança", "Enunciado p.6: loja fica com 15%", "Enunciado", PCT2)
pr("Taxa do cartão (web)", "tx_web_cartao", P("taxa_canal_web_cartao"), "fração da cobrança", "Enunciado p.6: operadora fica com 3,5%", "Enunciado", PCT2)
pr("Taxa do Pix Automático (web)", "tx_web_pix", P("taxa_canal_web_pix"), "fração da cobrança", "Enunciado p.6: Pix Automático custa 0,99%", "Enunciado", PCT2)
pr("Custo de servir", "custo_servir", P("custo_servir_mes"), "R$/assinante/mês", "Enunciado p.6 (custo de servir)", "Enunciado", BRL)
pr("CAC (custo de aquisição)", "cac_brl", P("cac"), "R$/assinante novo", "Enunciado p.6: R$ 118 em 2026", "Enunciado", BRL)
pr("Meses do ano (anuidade)", "meses_ano", 12, "meses", "Calendário (anuidade = 12 mensalidades)", "Enunciado", N0)
mix = P("mix_canal")
pr("Mix de canal · App Store", "mix_app_store", mix["app_store"], "fração dos ativos", "Dado: results.json base.canal_pct (ativos de 30/09)", "Dado", PCT1)
pr("Mix de canal · Google Play", "mix_google_play", mix["google_play"], "fração dos ativos", "Dado: results.json base.canal_pct", "Dado", PCT1)
pr("Mix de canal · Web cartão", "mix_web_cartao", mix["web_cartao"], "fração dos ativos", "Dado: results.json base.canal_pct", "Dado", PCT1)
pr("Mix de canal · Web Pix", "mix_web_pix", mix["web_pix"], "fração dos ativos", "Dado: results.json base.canal_pct", "Dado", PCT1)
pr("Ativos pagantes em 30/09", "n_ativos_base", R["base"]["ativos_30_09"], "assinantes", "Dado: results.json base.ativos_30_09 (14.753 pagantes)", "Dado", N0)

pr_sec("2 · Canais, ofertas, tetos e orçamento")
pr("Custo do e-mail", "custo_email", P("custo_email"), "R$/envio", "Enunciado p.7: R$ 0,01 por envio, sem limite prático", "Enunciado", BRL)
pr("Custo do push", "custo_push", P("custo_push"), "R$/envio", "Enunciado p.7: custo desprezível; máx. 1 por semana por assinante", "Enunciado", BRL)
pr("Custo do WhatsApp", "custo_whatsapp", P("custo_whatsapp"), "R$/mensagem", "Enunciado p.7: R$ 0,40 por mensagem", "Enunciado", BRL)
pr("Custo da ligação/chat do CS", "custo_cs", P("custo_cs"), "R$/atendimento", "Enunciado p.7: R$ 18,00 por atendimento", "Enunciado", BRL)
pr("Desconto do cupom (mensal)", "desc_cupom", 0.30, "fração do preço", "Enunciado p.7: 30% de desconto", "Enunciado", PCT0)
pr("Duração do cupom", "meses_cupom", 3, "meses", "Enunciado p.7: por 3 meses", "Enunciado", N0)
pr("Custo do cupom resgatado (mensal)", "custo_cupom", None, "R$ por resgate", "Conta: preço mensal × 30% × 3 meses = R$ 35,91 (enunciado p.7); usado cheio, sem abater taxa de loja (conservador)",
   "Calculada", BRL, b_formula="=preco_mensal*desc_cupom*meses_cupom")
pr("Custo do desafio (plano de treino/conteúdo)", "custo_desafio", P("custo_desafio"), "R$", "Enunciado p.7: sem custo direto", "Enunciado", BRL)
pr("Teto de WhatsApp", "teto_whatsapp", P("teto_whatsapp_mes"), "mensagens/mês", "Enunciado p.7: 1.500 por mês", "Enunciado", N0)
pr("Teto do CS", "teto_cs", P("teto_cs_mes"), "atendimentos/mês", "Enunciado p.7: 300 por mês", "Enunciado", N0)
pr("Teto de push", "teto_push_sem", P("teto_push_semana"), "push/assinante/semana", "Enunciado p.7: no máximo 1 por semana", "Enunciado", N0)
pr("Push por assinante contatado no mês", "push_contato", 1, "push/mês", "Desenho da cobertura (decisoes.md, nº 87): e-mail no dia 0 + 1 push no dia 3; fica abaixo do teto semanal", "Dado", N0)
pr("Orçamento de CRM", "orcamento", P("orcamento_crm_mes"), "R$/mês", "Enunciado p.7: R$ 40.000 por mês, já com descontos e IA", "Enunciado", BRL0)

pr_sec("3 · Reversão: o que o contato muda (campanha de 10/08 a 30/09, IC95%) · o seletor da Capa escolhe a coluna")
rr = LINHA_PR[0]
pr("Cenário ativo (seletor da Capa)", "cen_ativo", None, "", "Capa!seletor; só a reversão muda entre cenários, o resto fica no Base", "Calculada", "@", b_formula="=cen_nome")
nome("cen_nomes", ws, f"F{LINHA_PR[0] - 1}:H{LINHA_PR[0] - 1}")  # cabeçalho Pessimista/Base/Otimista
pr("Posição do cenário (1 = Pess., 2 = Base, 3 = Otim.)", "cen_idx", None, "", "Conta: posição do nome do cenário no cabeçalho", "Calculada", N0, b_formula="=MATCH(cen_nome,cen_nomes,0)")


def pr_tri(rotulo, nm, tri, unid, fonte, fmt, tipo="Campanha"):
    r = pr(rotulo, nm, None, unid, fonte, tipo, fmt, tri=tri, tri_nome=f"{nm}_3", b_formula=f"=INDEX({nm}_3,cen_idx)")
    return r


m_d, a_d, c_d = CAMP["mensal_desafio"], CAMP["anual_ligado_ativo_desafio"], CAMP["mensal_cupom_vs_desafio"]
pr_tri("Efeito do desafio no mensal (tratado − controle)", "ef_md", tuple(100 * PF("uplift_mensal_desafio", c) for c in ("pessimista", "base", "otimista")),
       "p.p. (tratado − controle)", f"Campanha 10/08, estrato P1 mensal: n = {m_d['n_t']:,}/{int(m_d['n_c']):,}".replace(",", ".") + f", p = {m_d['p']:.4f}".replace(".", ",") + "; IC95% Wald; n.s. após Holm", PP2)
pr("Taxa de saída do controle · mensal", "ctl_m", PREM["uplift_mensal_desafio"]["taxa_controle"], "fração em 60 dias", "Campanha 10/08: controle do estrato mensal (denominador do uplift relativo)", "Campanha", PCT2)
pr_tri("Efeito do desafio no anual ativo", "ef_aa", tuple(100 * PF("uplift_anual_ativo_desafio", c) for c in ("pessimista", "base", "otimista")),
       "p.p. (tratado − controle)", f"Campanha 10/08, estrato P2 anual ativo: n = {a_d['n_t']:,}/{int(a_d['n_c']):,}".replace(",", ".") + f", p = {a_d['p']:.4f}".replace(".", ",") + "; significativo após Holm", PP2)
pr("Taxa de saída do controle · anual ativo", "ctl_a", PREM["uplift_anual_ativo_desafio"]["taxa_controle"], "fração em 60 dias", "Campanha 10/08: controle do estrato anual ativo", "Campanha", PCT2)
pr_tri("Efeito extra do cupom sobre o desafio (mensal)", "ef_cd", tuple(100 * PF("uplift_cupom_menos_desafio_mensal", c) for c in ("pessimista", "base", "otimista")),
       "p.p. (cupom − desafio)", "Campanha 10/08: cupom − desafio (IC95% da diferença, não do cupom contra o controle)", PP2)
pr_tri("Efeito do e-mail de religamento no R ativo (absoluto)", "ef_R", (100 * RV_PR["uplift_email_R"]["faixa"][0], 100 * RV_PR["uplift_email_R"]["valor"], 100 * RV_PR["uplift_email_R"]["faixa"][1]),
       "p.p. (religamento)", "Campanha 10/08: religamento_desligados_desafio (efeito e IC95%; n.s.); o E4 mede com dado. Vale só para o bloco R4 (e-mail no R ativo)", PP2)
pr_tri("Uplift relativo do desafio · mensal (u_D)", "u_D", ("=-INDEX(ef_md_3,1)/100/ctl_m", "=-INDEX(ef_md_3,2)/100/ctl_m", "=-INDEX(ef_md_3,3)/100/ctl_m"), "fração do churn evitada",
       "Conta: −efeito ÷ taxa do controle (parte da saída esperada que o contato evita)", PCT1, tipo="Calculada")
pr_tri("Uplift relativo EXTRA do cupom (Δu)", "du_extra", ("=-INDEX(ef_cd_3,1)/100/ctl_m", "=-INDEX(ef_cd_3,2)/100/ctl_m", "=-INDEX(ef_cd_3,3)/100/ctl_m"), "fração do churn evitada",
       "Conta: −(cupom − desafio) ÷ taxa do controle mensal; negativo no limite pessimista = cupom pior que o desafio", PCT1, tipo="Calculada")
pr_tri("Uplift relativo do cupom · mensal (u_C = u_D + Δu)", "u_C", ("=INDEX(u_D_3,1)+INDEX(du_extra_3,1)", "=INDEX(u_D_3,2)+INDEX(du_extra_3,2)", "=INDEX(u_D_3,3)+INDEX(du_extra_3,3)"),
       "fração do churn evitada", "Conta: o cupom é desafio + diferença cupom − desafio (cenário muda só a reversão)", PCT1, tipo="Calculada")
pr_tri("Uplift relativo do desafio · anual ativo (u_A)", "u_A", ("=-INDEX(ef_aa_3,1)/100/ctl_a", "=-INDEX(ef_aa_3,2)/100/ctl_a", "=-INDEX(ef_aa_3,3)/100/ctl_a"), "fração do churn evitada",
       "Conta: −efeito ÷ taxa do controle do anual ativo", PCT1, tipo="Calculada")
pr("WhatsApp e CS: uplift", None, 0.0, "fração", "[H] zero no Base: canais nunca testados; entram só como custo (aprendizado, testes E2/E3)", "[H]", PCT1)

pr_sec("4 · Valor de um assinante e persistência (hipóteses)")
pr("Persistência φ", "phi", P("persistencia_phi"), "fração do efeito de 51 dias", "[H] fração do efeito medido em 51 dias que vira retenção real; faixa de premissas.json", "[H]", N2,
   tri=(PF("persistencia_phi", "pessimista"), "=B{r}", PF("persistencia_phi", "otimista")), tri_nome="phi_3")
ws[f"G{LINHA_PR[0]}"].value = f"=B{LINHA_PR[0]}"
calc(ws[f"G{LINHA_PR[0]}"], N2)
pr("Persistência φ do anual", "phi_anual", RV_PHIA["base"], "fração do efeito de 51 dias", "[H] decisoes.md, nº 102: base = φ do mensal (sem dado para diferenciar); pessimista = φ × 60 ÷ dias até a renovação mediana; otimista 1", "[H]", N2,
   tri=(None, None, RV_PHIA["otimista"]), tri_nome="phi_a_3")
ws[f"F{LINHA_PR[0]}"].value = f"=B{LINHA_PR[0]}*cadencia_dias/mediana_dias_p2"
calc(ws[f"F{LINHA_PR[0]}"], N2)
ws[f"G{LINHA_PR[0]}"].value = f"=B{LINHA_PR[0]}"
calc(ws[f"G{LINHA_PR[0]}"], N2)
pr("Cadência do ciclo", "cadencia_dias", 60, "dias", "[H] decisoes.md, nº 100: cada cliente elegível recebe o ciclo a cada 60 dias, casando com a janela do rótulo e do uplift", "[H]", N0)
pr("Meses por ciclo", "meses_ciclo", RV_PR["meses_por_ciclo"]["valor"], "meses", "Operação em duas metades mensais por hash; mês em regime = ciclo ÷ 2", "[H]", N0)
pr("Janela medida do uplift", "janela_medida_dias", 51, "dias", "Campanha 10/08 a 30/09 (51 dias)", "Campanha", N0)
pr("Mediana de dias até a renovação · P2", "mediana_dias_p2", RV_PHIA["mediana_dias_ate_renovacao_P2"], "dias", "Dado: results.json roi_v2.phi_anual", "Dado", N0)
pr("Fator da janela do uplift (51 × 60 dias)", "fator_janela", 1.0, "×", "[H] 1 = o efeito medido em 51 dias vale para os 60; pessimista 51÷60, otimista 60÷51 (sensibilidade declarada, decisoes.md, nº 102)", "[H]", N3,
   tri=(None, None, None), tri_nome="fj_3")
ws[f"F{LINHA_PR[0]}"].value = "=janela_medida_dias/cadencia_dias"
ws[f"G{LINHA_PR[0]}"].value = f"=B{LINHA_PR[0]}"
ws[f"H{LINHA_PR[0]}"].value = "=cadencia_dias/janela_medida_dias"
for cc in "FGH":
    calc(ws[f"{cc}{LINHA_PR[0]}"], N3)
CAN_ = R["canonicos"]
pr("Viés de calibração do score (manchete)", "vies_calib", CAN_["vies_calibracao"]["manchete_pp"], "p.p.", "Dado: results.json canonicos.vies_calibracao (Platt do ciclo anterior aplicado no seguinte, 01/06 → 01/08)", "Dado", "0.0")
pr("Gatilho do viés de calibração", "vies_gat", CAN_["vies_calibracao"]["gatilho_pp"], "p.p.", "[H] canonicos.vies_calibracao.gatilho_pp: acima disso, refazer o Platt", "[H]", "0.0")
pr("Churn mensal do retido k", "k_churn", P("churn_pos_retencao_k"), "fração por mês", "[H] ancorado em backtest.taxa_base.P1.taxa_controle_ipw (2 meses → mensal)", "[H]", PCT2,
   tri=(PF("churn_pos_retencao_k", "pessimista"), None, PF("churn_pos_retencao_k", "otimista")), tri_nome="k_3")
ws[f"G{LINHA_PR[0]}"].value = f"=B{LINHA_PR[0]}"
calc(ws[f"G{LINHA_PR[0]}"], PCT2)
pr("Religamento do anual", "religamento", P("religamento_anual"), "fração dos anuais", "Dado: campanha 10/08, anuais que desligaram e voltaram na janela (results.json campanha.religamento_observado_anual_desligou_janela)", "Dado", PCT2)
pr("Horizonte do LTV", "horizonte", int(P("horizonte_meses")), "meses", "premissas.json (horizonte_meses): ROI em 12 meses; sem desconto temporal [H]", "[H]", N0)
pr("Fadiga por contato", "fadiga", P("custo_fadiga_contato"), "R$/contato", "[H] custo econômico (não é caixa) de cada contato; pior caso R$ 2,00, melhor R$ 0", "[H]", BRL,
   tri=(PF("custo_fadiga_contato", "pessimista"), None, PF("custo_fadiga_contato", "otimista")), tri_nome="fadiga_3")
ws[f"G{LINHA_PR[0]}"].value = f"=B{LINHA_PR[0]}"
calc(ws[f"G{LINHA_PR[0]}"], BRL)
pr("Taxa de clique do cupom (campanha)", "clique_cupom", CAMP["taxa_clique_cupom"], "fração dos que recebem", "Campanha 10/08: clique observado no cupom (o resgate não foi observado: cobranças com desconto = 0)", "Campanha", PCT2)
pr("Resgate do cupom r = clique × multiplicador", "resgate", None, "fração dos que recebem", "Conta: r. Só resgata quem clica [H]; pior caso 2 × o clique, melhor ½ ×", "Calculada", PCT2,
   b_formula="=clique_cupom*mult_resgate")
pr("Multiplicador do resgate sobre o clique", "mult_resgate", 1.0, "×", "[H] 1 = resgate igual ao clique; pessimista 2 ×, otimista ½ ×", "[H]", N2, tri=(2.0, "=B{r}", 0.5), tri_nome="mult_3")
ws[f"G{LINHA_PR[0]}"].value = f"=B{LINHA_PR[0]}"
calc(ws[f"G{LINHA_PR[0]}"], N2)
pr("Reserva de resgate no orçamento", "resgate_reserva", P("resgate_reserva_orcamento"), "fração", "[H] o braço cupom é reservado como se todos resgatassem: o teto de R$ 40 mil nunca estoura", "[H]", PCT0)
pr("Tolerância do payback", "tol_payback", 0.005, "R$", "Convenção de roi.py (payback_v2): primeiro mês com acumulado ≥ −R$ 0,005", "[H]", "0.000")

pr_sec("5 · Custos de IA: tokens e infraestrutura")
pr("Ciclos máximos do experimento", "max_ciclos", 12, "ciclos", "results.json experimentos_v2.convencoes (limite de ciclos para concluir)", "Dado", N0)
pr("Mensagens por contato (principal + alternativa)", "msgs_contato", 2, "mensagens", "results.json genai.pregeracao: versão principal + alternativa por contato", "Dado", N0)
pr("Mensagens extras por WhatsApp ou ligação do CS", "msgs_extra", 1, "mensagens", "results.json genai.pregeracao: +1 mensagem/roteiro por canal extra", "Dado", N0)
pr("Custo médio por mensagem na conta de tokens (pré-geração de 30/09; US$)", "custo_msg_usd", R["genai"]["custo"]["por_mensagem_usd"], "US$/mensagem",
   "Provedor via OpenRouter, openai/gpt-6-luna: custo cobrado por mensagem, média de 6.056 mensagens da pré-geração de 30/09 (results.json genai.custo); sem desconto de lote", "Dado", "0.000000")
pr("Custo de IA por mil mensagens · lote v2 de 30/09 (manchete)", "ia_por_mil", R["genai_v2"]["custo_por_mil_brl"], "R$/mil mensagens",
   f"Dado: results.json genai_v2 (com verificador e regeração; US$ {R['genai_v2']['custo_por_mil_usd']:.2f} por mil). A conta do ciclo usa a linha de GenAI do orçamento, que cobre com folga".replace(".44 por", ",44 por").replace(f"{R['genai_v2']['custo_por_mil_usd']:.2f}", f"{R['genai_v2']['custo_por_mil_usd']:.2f}".replace(".", ",")), "Dado", BRL)
pr("Multiplicador da linha de IA no estresse do tornado", "mult_ia", 2.0, "×", "[H] tornado: custo de IA = linha × 2 (limite desfavorável); favorável = só o calculado", "[H]", N2)
pr("Multiplicador do preço dos tokens (estresse)", "mult_tokens", 1.0, "×", "[H] 1 = tabela atual do provedor; subir para testar reajuste (a IA segue irrelevante até ~25×)", "[H]", N2)
pr("Câmbio", "cambio", P("cambio_brl_usd"), "R$/US$", "results.json torneio_risco.cambio_brl_usd", "Dado", N2)
pr("Infraestrutura: app e score no Hugging Face Space", "infra_usd_h", 0.03, "US$/hora", "[H] tabela de preços de hardware dos Spaces, CPU upgrade (conferir na publicação)", "[H]", "0.000")
pr("Horas por mês", "horas_mes", 730.0, "horas", "Conta: 24 h × 365 ÷ 12", "Dado", N0)
pr("Inferência do score (LightGBM, local)", "inferencia_brl", 0.0, "R$/mês", "Dado: results.json politica.torneio_lucro.placar.lgbm.custo_inferencia_mes_brl (R$ 0: roda no próprio Space)", "Dado", BRL)
PJ = R["roi_v2"]["payback_projeto"]["premissas"]
for nm_, rot, k_ in [("impl_h_dados", "Implantação · horas de dados e pipeline", "dados e pipeline"), ("impl_h_modelo", "Implantação · horas de modelo e validação", "modelo e validação"),
                     ("impl_h_crm", "Implantação · horas de CRM e integração dos canais", "CRM e integração dos canais"), ("impl_h_app", "Implantação · horas de app e Space", "app e Space")]:
    pr(rot, nm_, PJ["implantacao_horas"][k_], "horas", "[H] roi_v2.payback_projeto.premissas (horas de implantação)", "[H]", N0)
pr("Custo da hora técnica", "hora_tecnica", PJ["hora_tecnica_brl"], "R$/hora", "[H] roi_v2.payback_projeto.premissas", "[H]", BRL)
pr("Fração das mensagens revisada por humano", "frac_revisada", PJ["fracao_mensagens_revisadas"], "fração", "Dado: genai.pregeracao (revisar_humano)", "Dado", PCT1)
pr("Minutos por revisão", "min_revisao", PJ["minutos_por_revisao"], "minutos", "[H] roi_v2.payback_projeto.premissas", "[H]", N0)
pr("Custo da hora do revisor", "hora_revisor", PJ["hora_revisor_brl"], "R$/hora", "[H] roi_v2.payback_projeto.premissas", "[H]", BRL)
pr("MLOps (monitoramento, retreino, suporte)", "mlops_mes", PJ["mlops_mes_brl"], "R$/mês", "[H] roi_v2.payback_projeto.premissas", "[H]", BRL)
pr("Gatilho do payback do projeto", "pj_gatilho", 12, "meses", "[H] KPI: sem payback do projeto em 12 meses → rever escopo", "[H]", N0)
pr("Descadastro por envio · meta", "desc_meta", [x for x in R["roi_v2"]["kpis"] if x["kpi"].startswith("Descadastro")][0]["meta"], "fração", "[H] alvo até haver linha de base (KPI de fadiga)", "[H]", PCT2)
pr("Descadastro por envio · gatilho", "desc_gat", [x for x in R["roi_v2"]["kpis"] if x["kpi"].startswith("Descadastro")][0]["gatilho"], "fração", "[H] gatilho: acima disso em um dia, pausar o envio", "[H]", PCT2)
pr("Linha de GenAI do orçamento (reserva conservadora)", "genai_linha", P("genai_mes"), "R$/mês", "premissas.json (genai_mes): 1,25% do orçamento; o P&L usa a linha cheia", "[H]", BRL)

pr_sec("6 · Dimensionamento, experimentos e referência 'case v2' (Aula 7)")
pr("Saídas por mês em 2026", "saidas_mes", R["roi_v2"]["dimensionamento"]["saidas_mes_2026"], "assinantes/mês", "Dado: results.json churn.serie_mensal (média de jan a set/2026)", "Dado", N1)
pr("Parcela mensal das saídas", "mix_saidas_m", R["roi_v2"]["dimensionamento"]["mix_saidas_mensal"], "fração", "Dado: results.json churn.composicao_por_plano_n (2026)", "Dado", PCT1)
pr("Nível de significância α", "alfa", R["experimentos_v2"]["convencoes"]["alfa"], "", "results.json experimentos_v2.convencoes (teste z bicaudal)", "Dado", N2)
pr("Poder", "poder", R["experimentos_v2"]["convencoes"]["poder"], "", "results.json experimentos_v2.convencoes", "Dado", N2)
pr("LTV do 'case v2'", "ltv_v2", 287.0, "R$", "Aula 7, slide 17 (régua do case v2; não bate com os dados entregues; ver decisoes.md)", "Dado", BRL)
pr("CAC do 'case v2'", "cac_v2", 142.0, "R$", "Aula 7, slide 17", "Dado", BRL)
pr("Assinantes do 'case v2'", "n_v2", 27901, "assinantes", "Aula 7, slide 4 (ilustrativo; não se reproduz com os dados)", "Dado", N0)
pr("Churn mensal do 'case v2'", "churn_v2", 0.102, "fração/mês", "Aula 7, slide 4 (ilustrativo)", "Dado", PCT1)

# ---- LTV (definido uma vez)
r0 = LINHA_PR[0] + 2
secao(ws, r0, "7 · LTV de 12 meses e valor de reter, por canal (definido uma vez; usado em todas as abas)", 11)
cab(ws, r0 + 1, ["Conta", "", "Unidade", "Fórmula", "", "App Store", "Google Play", "Web cartão", "Web Pix", "Mix", "Nome"], h=22)
ws.row_dimensions[r0 + 1].height = 22
canais = ["app_store", "google_play", "web_cartao", "web_pix"]
for i, cn in enumerate(canais):
    nome(f"canal_{cn}", ws, f"{L(6 + i)}{r0 + 1}")
nome("lt_canais", ws, f"F{r0 + 1}:I{r0 + 1}")
# chaves internas dos canais (texto igual ao de Base!E)
rch = r0 + 2
put(ws, f"A{rch}", "Chave do canal (como aparece na carteira)", f_base)
for i, cn in enumerate(canais):
    put(ws, f"{L(6 + i)}{rch}", cn, f_note, al=al_r)
nome("lt_chaves", ws, f"F{rch}:I{rch}")
# o MATCH usa lt_chaves (chaves) e não os rótulos de exibição
linhas_lt = [
    ("taxa", "Taxa do canal", "fração", "Premissas 1 (enunciado p.6); Mix = Σ mix × taxa", PCT2,
     lambda c, i: f"=tx_{canais[i]}", "=SUMPRODUCT(mix_vec,lt_taxa)"),
    ("rec_m", "Receita líquida do mensal", "R$/mês", "preço mensal × (1 − taxa)", BRL, lambda c, i: f"=preco_mensal*(1-{c}{{taxa}})", None),
    ("marg_m", "Margem mensal", "R$/mês", "receita líquida − custo de servir", BRL, lambda c, i: f"={c}{{rec_m}}-custo_servir", None),
    ("ltv_m", "LTV de 12 meses · mensal", "R$", "margem × Σ_{t<H} (1 − k)^t  [sem φ, sem desconto temporal]", BRL, lambda c, i: f"={c}{{marg_m}}*meses_mensal", None),
    ("v_m", "Valor de reter (V) · mensal", "R$", "V = φ × LTV", BRL, lambda c, i: f"=phi*{c}{{ltv_m}}", None),
    ("rec_a", "Receita líquida do anual por mês", "R$/mês", "preço anual ÷ 12 × (1 − taxa)", BRL, lambda c, i: f"=preco_anual/meses_ano*(1-{c}{{taxa}})", None),
    ("marg_a", "Margem mensal do anual", "R$/mês", "receita líquida − custo de servir", BRL, lambda c, i: f"={c}{{rec_a}}-custo_servir", None),
    ("ltv_a", "LTV de 12 meses · anual", "R$", "margem × 12 × (1 − religamento)  [um ciclo]", BRL, lambda c, i: f"={c}{{marg_a}}*MIN(horizonte,meses_ano)*(1-religamento)", None),
    ("v_a", "Valor de reter (V) · anual", "R$", "V = φ do anual × LTV", BRL, lambda c, i: f"=phi_anual*{c}{{ltv_a}}", None),
]
# vetor do mix (horizontal) para SUMPRODUCT
put(ws, f"A{rch + 1}", "Mix de canal (peso)", f_base)
put(ws, f"C{rch + 1}", "fração", f_note)
put(ws, f"D{rch + 1}", "Premissas 1 (dado de 30/09)", f_note)
for i, cn in enumerate(canais):
    calc(ws[f"{L(6 + i)}{rch + 1}"], PCT1).value = f"=mix_{cn}"
calc(ws[f"J{rch + 1}"], PCT1).value = f"=SUM(F{rch + 1}:I{rch + 1})"
nome("mix_vec", ws, f"F{rch + 1}:I{rch + 1}")
# meses de margem do mensal (uma vez)
rmm = rch + 2
put(ws, f"A{rmm}", "Meses de margem esperados do mensal retido", f_base)
put(ws, f"C{rmm}", "meses", f_note)
put(ws, f"D{rmm}", "Σ_{t<H} (1 − k)^t = (1 − (1 − k)^H) ÷ k", f_note)
calc(ws[f"B{rmm}"], N3, True).value = "=IF(k_churn>0,(1-(1-k_churn)^horizonte)/k_churn,horizonte)"
nome("meses_mensal", ws, f"B{rmm}")
put(ws, f"K{rmm}", "meses_mensal", f_note)
rows_lt = {}
r = rmm + 1
for key, rot, un, fo, fmt, fn, mixf in linhas_lt:
    rows_lt[key] = r
    r += 1
r = rmm + 1
for key, rot, un, fo, fmt, fn, mixf in linhas_lt:
    put(ws, f"A{r}", rot, f_base)
    put(ws, f"C{r}", un, f_note)
    put(ws, f"D{r}", fo, f_note)
    for i, c in enumerate("FGHI"):
        f = fn(c, i).replace("{taxa}", str(rows_lt["taxa"])).replace("{rec_m}", str(rows_lt.get("rec_m", 0))) \
            .replace("{marg_m}", str(rows_lt.get("marg_m", 0))).replace("{ltv_m}", str(rows_lt.get("ltv_m", 0))) \
            .replace("{rec_a}", str(rows_lt.get("rec_a", 0))).replace("{marg_a}", str(rows_lt.get("marg_a", 0))) \
            .replace("{ltv_a}", str(rows_lt.get("ltv_a", 0)))
        calc(ws[f"{c}{r}"], fmt).value = f
    # coluna do mix (J): usa a taxa do mix
    if key == "taxa":
        fj = mixf
    else:
        fj = fn("J", 0).replace("{taxa}", str(rows_lt["taxa"])).replace("{rec_m}", str(rows_lt.get("rec_m", 0))) \
            .replace("{marg_m}", str(rows_lt.get("marg_m", 0))).replace("{ltv_m}", str(rows_lt.get("ltv_m", 0))) \
            .replace("{rec_a}", str(rows_lt.get("rec_a", 0))).replace("{marg_a}", str(rows_lt.get("marg_a", 0))) \
            .replace("{ltv_a}", str(rows_lt.get("ltv_a", 0)))
    calc(ws[f"J{r}"], fmt, True).value = fj
    nome(f"lt_{key}", ws, f"F{r}:I{r}")
    nome(f"{key}_mix", ws, f"J{r}")
    put(ws, f"K{r}", f"lt_{key} · {key}_mix", f_note)
    r += 1
ws[f"J{rows_lt['taxa']}"].value = "=SUMPRODUCT(mix_vec,lt_taxa)"
# alias práticos
for ali, key in [("ltv_m_mix", "ltv_m"), ("v_m_mix", "v_m"), ("ltv_a_mix", "ltv_a"), ("v_a_mix", "v_a")]:
    pass  # nomes já criados como {key}_mix
put(ws, f"A{r + 1}", "LTV de manchete = LTV mensal do mix de canais (o canônico); por canal vai de R$ 247 a R$ 294", f_bold)
calc(ws[f"B{r + 1}"], BRL, True).value = "=ltv_m_mix"
put(ws, f"A{r + 2}", "LTV/CAC (manchete) = LTV ÷ CAC de R$ 118", f_bold)
calc(ws[f"B{r + 2}"], X1, True).value = "=ltv_m_mix/cac_brl"
nome("ltv_cac", ws, f"B{r + 2}")
put(ws, f"D{r + 2}", "Canônico: results.json canonicos.ltv (R$ 259; LTV/CAC 2,2). Os LTV por canal acima são variantes, rotuladas.", f_note)
put(ws, f"A{r + 3}", "Custo de reposição por mês = saídas por mês × CAC", f_bold)
calc(ws[f"B{r + 3}"], BRL0, True).value = "=saidas_mes*cac_brl"
nome("custo_reposicao", ws, f"B{r + 3}")
put(ws, f"D{r + 3}", "Canônico: results.json canonicos.custo_reposicao (924 saídas × R$ 118)", f_note)
r += 4
PR_FIM = r
ws.freeze_panes = "B5"
imprimir(ws, "4:4")

# ======================================================================================================================
# BASE (dados agregados da carteira + conta por grupo)
# ======================================================================================================================
ws = ws_bs
titulo(ws, "Base agregada da carteira de 30/09", "Dado: 241 grupos de bloco × canal extra × acima de t* × plano × canal × mês da renovação "
       "(results.json roi_v2.carteira_agregada). Só n e Σp são valores; o resto de cada linha é fórmula.", 32)
AG = pd.DataFrame(R["roi_v2"]["carteira_agregada"])
HB = 5
cols = ["Bloco", "Canal extra", "Acima de t*", "Plano", "Canal", "Mês renov.", "n", "Σp (saída esperada)", "Contatado", "Receita líq./mês", "Margem/mês", "LTV", "V = φ×LTV",
        "Uplift u", "Saídas evitadas", "Benefício", "Benef. se cupom", "E-mail+push", "WhatsApp", "CS", "Cupom", "Fadiga", "Lucro", "Σp×LTV", "Σp×margem",
        "φ×(1−rel)×Σp", "Entrada anual/u", "Servir anual/u", "Fim da janela", "Mês efetivo", "Retidos persistentes", "Σp sem contato (cobertura)"]
cab(ws, HB, cols, h=42)
r1, r2 = HB + 1, HB + len(AG)
for i, row in enumerate(AG.itertuples(index=False)):
    r = r1 + i
    put(ws, f"A{r}", row.bloco)
    put(ws, f"B{r}", row.canal_extra)
    put(ws, f"C{r}", "sim" if row.acima_t else "não")
    put(ws, f"D{r}", row.plano)
    put(ws, f"E{r}", row.canal)
    put(ws, f"F{r}", int(row.mes_renov), fmt=N0)
    put(ws, f"G{r}", int(row.n), fmt=N0)
    put(ws, f"H{r}", float(row.soma_p), fmt=N3)
    for c in "ABCDEFGH":
        inp(ws[f"{c}{r}"])
    F = {
        "I": f'=IF(OR(A{r}="D1",A{r}="C1",A{r}="D2",A{r}="R4"),1,0)',
        "J": f'=IF(D{r}="anual",preco_anual/meses_ano,preco_mensal)*(1-INDEX(lt_taxa,MATCH(E{r},lt_chaves,0)))',
        "K": f"=J{r}-custo_servir",
        "L": f'=IF(D{r}="anual",(1-religamento)*K{r}*MIN(horizonte,meses_ano),K{r}*meses_mensal)',
        "M": f'=IF(D{r}="anual",phi_anual,phi)*L{r}',
        "N": f'=fator_janela*IF(OR(A{r}="D1",A{r}="H1"),INDEX(u_D_3,cen_idx),IF(A{r}="C1",INDEX(u_C_3,cen_idx),IF(OR(A{r}="D2",A{r}="H2"),INDEX(u_A_3,cen_idx),0)))',
        "O": f'=IF(A{r}="R4",INDEX(ef_R_3,cen_idx)/100*fator_janela*G{r},N{r}*H{r})',
        "P": f"=O{r}*M{r}",
        "Q": f'=IF(AND(OR(A{r}="D1",A{r}="C1",A{r}="H1"),C{r}="sim"),fator_janela*INDEX(u_C_3,cen_idx)*H{r}*M{r},0)',
        "R": f"=I{r}*G{r}*(custo_email+custo_push)",
        "S": f'=IF(B{r}="whatsapp",G{r}*custo_whatsapp,0)',
        "T": f'=IF(B{r}="ligacao_cs",G{r}*custo_cs,0)',
        "U": f'=IF(A{r}="C1",G{r}*resgate*custo_cupom,0)',
        "V": f'=G{r}*fadiga*(I{r}+IF(B{r}<>"nenhum",1,0))',
        "W": f"=IF(I{r}=1,P{r}-R{r}-S{r}-T{r}-U{r}-V{r},0)",
        "X": f'=IF(A{r}="R4",G{r},H{r})*L{r}',
        "Y": f'=IF(A{r}="R4",G{r},H{r})*K{r}',
        "Z": f'=IF(AND(D{r}="anual",I{r}=1),IF(A{r}="R4",G{r},H{r})*phi_anual*(1-religamento),0)',
        "AA": f"=Z{r}*J{r}*meses_ano",
        "AB": f"=Z{r}*custo_servir",
        "AC": f"=AD{r}+meses_ano",
        "AD": f'=IF(A{r}="R4",MAX(F{r},1),F{r})',
        "AE": f'=I{r}*O{r}*IF(D{r}="anual",phi_anual,phi)',
        "AF": f'=IF(AND(I{r}=1,A{r}<>"R4"),H{r},0)',
    }
    fm = {"I": N0, "J": BRL, "K": BRL, "L": BRL, "M": BRL, "N": PCT1, "O": N3, "P": BRL, "Q": BRL, "R": BRL, "S": BRL, "T": BRL, "U": BRL, "V": BRL,
          "W": BRL, "X": BRL, "Y": BRL, "Z": N4, "AA": BRL, "AB": BRL, "AC": N0, "AD": N0, "AE": N3, "AF": N3}
    for c, f in F.items():
        calc(ws[f"{c}{r}"], fm[c]).value = f
for nm_, col in [("bloco", "A"), ("extra", "B"), ("acima", "C"), ("plano", "D"), ("canal", "E"), ("mr", "AD"), ("n", "G"), ("p", "H"), ("ct", "I"), ("v", "M"),
                 ("evit", "O"), ("benef", "P"), ("benefc", "Q"), ("cemail", "R"), ("cwa", "S"), ("ccs", "T"), ("ccup", "U"), ("fad", "V"), ("lucro", "W"),
                 ("spl", "X"), ("spm", "Y"), ("inflow", "AA"), ("servir", "AB"), ("mrend", "AC"), ("ret", "AE"), ("psc", "AF")]:
    nome(f"b_{nm_}", ws, f"{col}{r1}:{col}{r2}")
larguras(ws, {c: 15 for c in [L(i) for i in range(1, 33)]})
larguras(ws, {"A": 8, "B": 12, "C": 9, "D": 9, "E": 12, "F": 8, "G": 8})
ws.freeze_panes = f"G{HB + 1}"
imprimir(ws, f"{HB}:{HB}")

# ======================================================================================================================
# P&L DO CICLO
# ======================================================================================================================
ws = ws_pl
titulo(ws, "P&L do ciclo de 60 dias", "Unidade: o ciclo de 60 dias da carteira inteira (cada cliente elegível recebe o ciclo uma vez a cada 60 dias; desfecho em 60 dias, valor em 12 meses). "
       "Só entra a receita de quem fica por causa do contato (u × p × V); nunca 100%. O mês em regime é o ciclo ÷ 2. Segue o cenário da Capa.", 12)
larguras(ws, {"A": 64, "B": 14, "C": 11, "D": 15, "E": 13, "F": 13, "G": 13, "H": 13, "I": 13, "J": 14, "K": 16, "L": 13, "M": 3, "N": 8, "O": 14})
cab(ws, 5, ["Público · oferta (cobertura)", "Canal extra (teste)", "Clientes", "Benefício incremental", "E-mail + push", "WhatsApp", "Ligação CS", "Cupom", "IA (2 meses)", "Fadiga [H], não é caixa",
            "Lucro econômico da linha", "Lucro/cliente", "", "bloco", "extra"], h=50)
put(ws, "A4", "Receita líquida preservada − custos de caixa − fadiga (econômica)", f_note)
combos = [("D1", "nenhum", "P1 · desafio (cobertura)", "—"), ("D1", "whatsapp", "P1 · desafio (cobertura)", "WhatsApp (E2)"),
          ("D1", "ligacao_cs", "P1 · desafio (cobertura)", "Ligação do CS (E3)"),
          ("C1", "nenhum", "P1 · cupom (E1-B, acima de t*)", "—"), ("C1", "whatsapp", "P1 · cupom (E1-B, acima de t*)", "WhatsApp (E2)"),
          ("C1", "ligacao_cs", "P1 · cupom (E1-B, acima de t*)", "Ligação do CS (E3)"),
          ("D2", "nenhum", "P2 ativo · desafio (cobertura)", "—"), ("D2", "whatsapp", "P2 ativo · desafio (cobertura)", "WhatsApp (E2)"),
          ("D2", "ligacao_cs", "P2 ativo · desafio (cobertura)", "Ligação do CS (E3)"),
          ("R4", "nenhum", "R ativo · e-mail de religamento (E4)", "—")]
r = 6
PL_L0 = r
for b, e, t1, t2 in combos:
    put(ws, f"A{r}", t1)
    put(ws, f"B{r}", t2, f_note)
    put(ws, f"N{r}", b, f_note)
    put(ws, f"O{r}", e, f_note)
    S = lambda nm_: f"SUMIFS(b_{nm_},b_bloco,$N{r},b_extra,$O{r})"  # noqa: E731
    calc(ws[f"C{r}"], N0).value = f"={S('n')}"
    calc(ws[f"D{r}"], BRL).value = f"={S('benef')}"
    calc(ws[f"E{r}"], BRL).value = f"={S('cemail')}"
    calc(ws[f"F{r}"], BRL).value = f"={S('cwa')}"
    calc(ws[f"G{r}"], BRL).value = f"={S('ccs')}"
    calc(ws[f"H{r}"], BRL).value = f"={S('ccup')}"
    calc(ws[f"I{r}"], BRL).value = 0
    calc(ws[f"J{r}"], BRL).value = f"={S('fad')}"
    calc(ws[f"K{r}"], BRL, True).value = f"=D{r}-E{r}-F{r}-G{r}-H{r}-I{r}-J{r}"
    calc(ws[f"L{r}"], BRL).value = f"=IF(C{r}>0,K{r}/C{r},0)"
    r += 1
PL_L1 = r - 1
ia_rows = {}
for key, rot in [("tokens", "IA · tokens (mensagens × custo por mensagem × câmbio)"), ("infra", "IA · infraestrutura (Space: US$/hora × horas × 2 meses × câmbio)"),
                 ("infer", "IA · inferência do score (LightGBM local, 2 meses)"), ("reserva", "IA · reserva até a linha de GenAI do orçamento (2 meses)")]:
    put(ws, f"A{r}", rot)
    put(ws, f"B{r}", "—", f_note)
    ia_rows[key] = r
    for c in "CDEFGHJ":
        calc(ws[f"{c}{r}"], BRL if c != "C" else N0).value = 0
    calc(ws[f"K{r}"], BRL, True).value = f"=-I{r}"
    r += 1
PL_TOT = r
put(ws, f"A{r}", "Total do ciclo", f_bold, fill=fill_total)
put(ws, f"B{r}", "", fill=fill_total)
for c in "CDEFGHIJKL":
    if c == "L":
        calc(ws[f"{c}{r}"], BRL, True).value = f"=K{r}/C{r}"
    else:
        calc(ws[f"{c}{r}"], N0 if c == "C" else BRL, True).value = f"=SUM({c}{PL_L0}:{c}{r - 1})"
    ws[f"{c}{r}"].fill = fill_total
    ws[f"{c}{r}"].border = Border(top=Side(style="medium", color=ASFALTO), bottom=fio, left=fio, right=fio)
r += 2
secao(ws, r, "Custo de IA do ciclo (tokens + infraestrutura, 2 meses), dentro da linha de GenAI do orçamento", 12)
r += 1
IA0 = r
iac = [("n_wa", "Mensagens de WhatsApp (canal extra)", "=SUMIFS(b_n,b_extra,\"whatsapp\")", N0),
       ("n_cs", "Atendimentos do CS (canal extra)", "=SUMIFS(b_n,b_extra,\"ligacao_cs\")", N0),
       ("n_ct", "Contatados no ciclo (cobertura + E4)", "=SUMIFS(b_n,b_ct,1)", N0),
       ("n_msg", "Mensagens geradas por IA no ciclo", "=msgs_contato*n_ct_v+(n_wa_v+n_cs_v)*msgs_extra", N0),
       ("tokens", "Tokens (R$ no ciclo)", "=n_msg_v*custo_msg_usd*mult_tokens*cambio", BRL),
       ("infra", "Infraestrutura (R$ no ciclo: 2 meses)", "=infra_usd_h*horas_mes*meses_ciclo*cambio", BRL),
       ("infer", "Inferência do score (R$ no ciclo: 2 meses)", "=inferencia_brl*meses_ciclo", BRL),
       ("calc", "Calculado (tokens + infra + inferência)", "=tokens_v+infra_v+infer_v", BRL),
       ("linha", "Linha usada no P&L = o maior entre o calculado e a linha de GenAI do orçamento × 2 meses", "=MAX(genai_linha*meses_ciclo,calc_v)", BRL),
       ("reserva", "Reserva (linha − calculado)", "=linha_v-calc_v", BRL)]
for i, (k, rot, f, fmt) in enumerate(iac):
    rr_ = IA0 + i
    put(ws, f"A{rr_}", rot)
    ia_rows[f"d_{k}"] = rr_
for i, (k, rot, f, fmt) in enumerate(iac):
    rr_ = IA0 + i
    for kk, v in ia_rows.items():
        if kk.startswith("d_"):
            f = f.replace(f"{kk[2:]}_v", f"B{v}")
    calc(ws[f"B{rr_}"], fmt, True).value = f
    nome(f"ia_{k}", ws, f"B{rr_}")
ws[f"I{ia_rows['tokens']}"].value = "=ia_tokens"
ws[f"I{ia_rows['infra']}"].value = "=ia_infra"
ws[f"I{ia_rows['infer']}"].value = "=ia_infer"
ws[f"I{ia_rows['reserva']}"].value = "=ia_reserva"
for _k in ("tokens", "infra", "infer", "reserva"):
    calc(ws[f"I{ia_rows[_k]}"], BRL)
r = IA0 + len(iac) + 1
secao(ws, r, "Resumo do ciclo, KPIs de custo e visão mensal em regime", 12)
r += 1
RES0 = r
resumo = [
    ("ciclo_n", "Contatados no ciclo (cobertura + E4)", f"=C{PL_TOT}", N0),
    ("ciclo_n_cob", "Contatados da cobertura (P1 + P2, sem o E4)", "=SUMIFS(b_n,b_ct,1)-SUMIFS(b_n,b_bloco,\"R4\")", N0),
    ("ciclo_benef", "Benefício incremental (receita líquida preservada, 12 meses)", f"=D{PL_TOT}", BRL),
    ("ciclo_c_email", "Custo · e-mail + push", f"=E{PL_TOT}", BRL),
    ("ciclo_c_wa", "Custo · WhatsApp (teste E2)", f"=F{PL_TOT}", BRL),
    ("ciclo_c_cs", "Custo · ligação do CS (teste E3)", f"=G{PL_TOT}", BRL),
    ("ciclo_c_cupom", "Custo · cupom (r × R$ 35,91 por cupom enviado)", f"=H{PL_TOT}", BRL),
    ("ciclo_c_ia", "Custo · IA (tokens + infraestrutura + reserva, 2 meses)", f"=I{PL_TOT}", BRL),
    ("ciclo_caixa", "Custo de caixa total do ciclo", "=ciclo_c_email+ciclo_c_wa+ciclo_c_cs+ciclo_c_cupom+ciclo_c_ia", BRL),
    ("ciclo_lucro_caixa", "Lucro de caixa do ciclo (benefício − custo de caixa; é o que o fluxo de caixa soma)", "=ciclo_benef-ciclo_caixa", BRL),
    ("ciclo_fad", "Fadiga [H]: custo econômico, NÃO é caixa", f"=J{PL_TOT}", BRL),
    ("ciclo_custo", "Custo total (caixa + fadiga): base do ROI", "=ciclo_caixa+ciclo_fad", BRL),
    ("ciclo_lucro", "Lucro econômico do ciclo (com fadiga)", "=ciclo_lucro_caixa-ciclo_fad", BRL),
    ("ciclo_roi", "ROI = lucro econômico ÷ custo total (caixa + fadiga)", "=IF(ciclo_custo>0,ciclo_lucro/ciclo_custo,0)", X1),
    ("ciclo_sem_contato", "Saídas esperadas dos contatados da cobertura em 60 dias, sem contato (Σp)", "=SUM(b_psc)", N1),
    ("ciclo_evit", "Saídas evitadas em 60 dias (u × Σp; E4: efeito × n)", "=SUMIFS(b_evit,b_ct,1)", N1),
    ("ciclo_retidos", "Retidos persistentes (saídas evitadas × φ do plano)", "=SUM(b_ret)", N1),
    ("ciclo_cpr_caixa", "Custo por retido incremental = custo de CAIXA ÷ retidos persistentes", "=IF(ciclo_retidos>0,ciclo_caixa/ciclo_retidos,0)", BRL),
    ("ciclo_cpr_total", "Custo por retido (caixa + fadiga) ÷ retidos persistentes", "=IF(ciclo_retidos>0,ciclo_custo/ciclo_retidos,0)", BRL),
    ("ciclo_e1", "Aprendizado E1 · ganho que o braço desafio deixa na mesa acima de t*",
     "=SUMIFS(b_benefc,b_bloco,\"D1\",b_acima,\"sim\")-SUMIFS(b_benef,b_bloco,\"D1\",b_acima,\"sim\")-SUMIFS(b_n,b_bloco,\"D1\",b_acima,\"sim\")*resgate*custo_cupom", BRL),
    ("ciclo_e2", "Aprendizado E2 · custo do WhatsApp + fadiga", "=ciclo_c_wa+SUMIFS(b_n,b_extra,\"whatsapp\")*fadiga", BRL),
    ("ciclo_e3", "Aprendizado E3 · custo da ligação do CS + fadiga", "=ciclo_c_cs+SUMIFS(b_n,b_extra,\"ligacao_cs\")*fadiga", BRL),
    ("ciclo_e4", "Aprendizado E4 · e-mail de religamento no R (custo + fadiga − benefício)", "=-SUMIFS(b_lucro,b_bloco,\"R4\")", BRL),
    ("ciclo_aprend", "Custo total do aprendizado (E1 + E2 + E3 + E4)", "=ciclo_e1+ciclo_e2+ciclo_e3+ciclo_e4", BRL),
    ("ciclo_alvo", "Lucro-alvo (regime pós-testes: cupom em todo P1 acima de t*, sem WhatsApp, CS nem E4)", "=ciclo_lucro+ciclo_aprend", BRL),
    ("ciclo_hold", "Oportunidade do holdout de 10% (benefício que deixa de capturar − custo evitado)",
     "=SUMIFS(b_benef,b_bloco,\"H1\")+SUMIFS(b_benef,b_bloco,\"H2\")-(SUMIFS(b_n,b_bloco,\"H1\")+SUMIFS(b_n,b_bloco,\"H2\"))*(custo_email+custo_push+fadiga)", BRL),
    ("ciclo_ltv_risco", "LTV em risco dos contatados da cobertura (Σp × LTV, 12 meses)", "=SUMIFS(b_spl,b_ct,1)-SUMIFS(b_spl,b_bloco,\"R4\")", BRL0),
    ("reg_benef", "REGIME · benefício por mês (ciclo ÷ 2)", "=ciclo_benef/meses_ciclo", BRL),
    ("reg_caixa", "REGIME · custo de caixa por mês", "=ciclo_caixa/meses_ciclo", BRL),
    ("reg_fad", "REGIME · fadiga [H] por mês", "=ciclo_fad/meses_ciclo", BRL),
    ("reg_lucro_caixa", "REGIME · lucro de caixa por mês", "=ciclo_lucro_caixa/meses_ciclo", BRL),
    ("reg_lucro", "REGIME · lucro econômico por mês", "=ciclo_lucro/meses_ciclo", BRL),
    ("reg_n", "REGIME · contatados por mês", "=ciclo_n/meses_ciclo", N0),
    ("reg_evit", "REGIME · saídas evitadas por mês", "=ciclo_evit/meses_ciclo", N1),
    ("reg_retidos", "REGIME · retidos persistentes por mês", "=ciclo_retidos/meses_ciclo", N1),
    ("orc_reservado", "REGIME · reserva do mês no orçamento (cupom a 100% de resgate) = (e-mail + canais + IA + reserva do cupom) ÷ 2",
     "=(ciclo_c_email+ciclo_c_wa+ciclo_c_cs+ciclo_c_ia+SUMIFS(b_n,b_bloco,\"C1\")*custo_cupom*resgate_reserva)/meses_ciclo", BRL),
    ("orc_esperado", "REGIME · gasto esperado de caixa por mês", "=reg_caixa", BRL),
    ("orc_folga", "REGIME · folga do orçamento (reserva)", "=orcamento-orc_reservado", BRL),
    ("orc_frac", "REGIME · reserva ÷ orçamento de R$ 40 mil", "=orc_reservado/orcamento", PCT1),
    ("orc_frac_esp", "REGIME · gasto esperado ÷ orçamento", "=orc_esperado/orcamento", PCT1),
]
for i, (nm_, rot, f, fmt) in enumerate(resumo):
    rr_ = RES0 + i
    put(ws, f"A{rr_}", rot, f_bold if nm_ in ("ciclo_lucro", "ciclo_roi", "reg_lucro") else f_base, al=al_wrap)
    calc(ws[f"B{rr_}"], fmt, nm_ in ("ciclo_lucro", "ciclo_roi", "ciclo_caixa", "ciclo_custo", "reg_lucro")).value = f
    nome(nm_, ws, f"B{rr_}")
    ws.merge_cells(f"B{rr_}:C{rr_}")
rS = RES0 + len(resumo)
put(ws, f"A{rS}", "Silêncio ('não perturbe'): P2 parado fora do holdout, não recebe nada (contagem canônica)", f_bold, al=al_wrap)
calc(ws[f"B{rS}"], N0, True).value = '=SUMIFS(b_n,b_bloco,"Q")'
nome("silencio_canon", ws, f"B{rS}")
ws.merge_cells(f"B{rS}:C{rS}")
put(ws, f"A{rS + 1}", "Silêncio no holdout (P2 parado sorteado para o holdout)", f_base, al=al_wrap)
ws[f"B{rS + 1}"].value = int(R["politica_v2"]["silencio"]["no_holdout"])
inp(ws[f"B{rS + 1}"])
ws[f"B{rS + 1}"].number_format = N0
nome("silencio_hold", ws, f"B{rS + 1}")
ws.merge_cells(f"B{rS + 1}:C{rS + 1}")
put(ws, f"D{rS + 1}", "Dado: results.json politica_v2.silencio.no_holdout", f_note)
put(ws, f"A{rS + 2}", "Silêncio com o holdout (só para reconciliar com a base)", f_base, al=al_wrap)
calc(ws[f"B{rS + 2}"], N0).value = "=silencio_canon+silencio_hold"
nome("silencio_com_hold", ws, f"B{rS + 2}")
ws.merge_cells(f"B{rS + 2}:C{rS + 2}")
r = RES0 + len(resumo) + 4
secao(ws, r, "Tetos e orçamento (checagem visual; uso por mês em regime = ciclo ÷ 2)", 12)
r += 1
cab(ws, r, ["Restrição", "Usado", "Teto", "Folga", "Status"], h=22)
TT0 = r + 1
tetos = [("WhatsApp: mensagens por mês", "=ia_n_wa/meses_ciclo", "=teto_whatsapp", N0),
         ("CS: atendimentos por mês", "=ia_n_cs/meses_ciclo", "=teto_cs", N0),
         ("Push: por assinante por semana (1 push no dia 3 do ciclo)", "=push_contato", "=teto_push_sem", N0),
         ("Orçamento de CRM: reserva do mês (cupom a 100% de resgate)", "=orc_reservado", "=orcamento", BRL0),
         ("Orçamento de CRM: gasto esperado de caixa do mês", "=orc_esperado", "=orcamento", BRL0)]
for i, (rot, u, t, fmt) in enumerate(tetos):
    rr_ = TT0 + i
    put(ws, f"A{rr_}", rot)
    calc(ws[f"B{rr_}"], fmt).value = u
    calc(ws[f"C{rr_}"], fmt).value = t
    calc(ws[f"D{rr_}"], fmt).value = f"=C{rr_}-B{rr_}"
    calc(ws[f"E{rr_}"]).value = f'=IF(B{rr_}<=C{rr_},"OK","ESTOURA")'
    ws[f"E{rr_}"].alignment = al_c
nome("tetos_status", ws, f"E{TT0}:E{TT0 + 4}")
ws.conditional_formatting.add(f"E{TT0}:E{TT0 + 4}", CellIsRule(operator="equal", formula=['"OK"'], fill=PatternFill("solid", bgColor="C6EFCE"), font=Font(color="006100", bold=True)))
ws.conditional_formatting.add(f"E{TT0}:E{TT0 + 4}", CellIsRule(operator="equal", formula=['"ESTOURA"'], fill=PatternFill("solid", bgColor="FFC7CE"), font=Font(color="9C0006", bold=True)))
ws.column_dimensions["N"].hidden = True
ws.column_dimensions["O"].hidden = True
ws.freeze_panes = "C6"
imprimir(ws, "5:5")

# ======================================================================================================================
# CORTES
# ======================================================================================================================
ws = ws_ct
titulo(ws, "Cortes: um score, três cortes", "O mesmo score decide cobertura (pesa o recall), cupom (pesa a precisão) e canais top-N. "
       "Break-evens em fórmula viva, no cenário Base (o corte é decisão de projeto, não muda com o seletor).", 17)
larguras(ws, {"A": 12, "B": 44, "C": 15, "D": 15, "E": 15, "F": 15, "G": 14, "H": 14, "I": 15, "J": 15, "K": 16, "L": 16, "M": 16, "N": 15, "O": 15, "P": 16, "Q": 16})
r = 5
secao(ws, r, "1 · Preço do erro e break-evens (Base)", 17)
BE = [
    ("v_p1", "Valor de reter · P1 mensal (V = φ × LTV, mix de canais)", "=v_m_mix", BRL, "v_p1"),
    ("v_p2", "Valor de reter · P2 anual (mix)", "=v_a_mix", BRL, "v_p2"),
    ("u_d_b", "Uplift relativo do desafio · P1 (Base)", "=INDEX(u_D_3,2)", PCT1, "u_d_b"),
    ("u_a_b", "Uplift relativo do desafio · P2 (Base)", "=INDEX(u_A_3,2)", PCT1, "u_a_b"),
    ("du_b", "Uplift relativo EXTRA do cupom, Δu (Base)", "=INDEX(du_extra_3,2)", PCT1, "du_b"),
    ("fpcob", "Custo do falso positivo na cobertura = e-mail + push + fadiga", "=custo_email+custo_push+fadiga", BRL, "fpcob"),
    ("fncob1", "Custo do falso negativo na cobertura · P1 = u_D × V", "=u_d_b*v_p1", BRL, "fncob1"),
    ("fncob2", "Custo do falso negativo na cobertura · P2 = u_A × V", "=u_a_b*v_p2", BRL, "fncob2"),
    ("razao", "Razão FN ÷ FP (P1): por que a cobertura pesa o recall", "=fncob1/fpcob", X1, "razao"),
    ("pcob1", "p* da cobertura · P1 = custo do contato ÷ (u_D × V)", "=fpcob/(u_d_b*v_p1)", PCT2, "pcob1"),
    ("pcob2", "p* da cobertura · P2", "=fpcob/(u_a_b*v_p2)", PCT2, "pcob2"),
    ("fpcup", "Custo do falso positivo no cupom = r × R$ 35,91", "=resgate*custo_cupom", BRL, "fpcup"),
    ("ganho_ac", "Ganho extra do acerto do cupom = Δu × V", "=du_b*v_p1", BRL, "ganho_ac"),
    ("tstar", "t* do cupom = r × R$ 35,91 ÷ (Δu × V)   [fórmula, não argmax]", "=fpcup/ganho_ac", N3, "tstar"),
    ("t_op", "Corte operacional (t* arredondado a 2 casas)", "=ROUND(tstar,2)", N2, "t_op"),
]
r += 1
cab(ws, r, ["", "Conta", "Valor"], h=20)
for i, (k, rot, f, fmt, nm_) in enumerate(BE):
    rr_ = r + 1 + i
    put(ws, f"B{rr_}", rot, f_bold if k in ("tstar", "pcob1") else f_base)
    calc(ws[f"C{rr_}"], fmt, k in ("tstar",)).value = f
    ws.merge_cells(f"C{rr_}:D{rr_}")
    nome(nm_, ws, f"C{rr_}")
    if k == "tstar":
        for cc in "BCD":
            ws[f"{cc}{rr_}"].fill = fill_sol
r = r + 1 + len(BE)
put(ws, f"B{r}", "t* por canal de cobrança (V do canal)", f_bold)
cab(ws, r, ["App Store", "Google Play", "Web cartão", "Web Pix"], c0=3, h=20)
put(ws, f"B{r + 1}", "t* = r × R$ 35,91 ÷ (Δu × V do canal)")
for i, c in enumerate("CDEF"):
    calc(ws[f"{c}{r + 1}"], N3).value = f"=fpcup/(du_b*INDEX(lt_v_m,{i + 1}))"
nome("tstar_canal", ws, f"C{r + 1}:F{r + 1}")
r += 3
put(ws, f"B{r}", "V médio do P1 acima de t* (ponderado por n)")
calc(ws[f"C{r}"], BRL).value = '=SUMPRODUCT(((b_bloco="D1")+(b_bloco="C1"))*(b_acima="sim")*b_n*b_v)/SUMPRODUCT(((b_bloco="D1")+(b_bloco="C1"))*(b_acima="sim")*b_n)'
ws.merge_cells(f"C{r}:D{r}")
nome("v_acima", ws, f"C{r}")
r += 1
put(ws, f"B{r}", "Precisão de break-even do cupom = r × R$ 35,91 ÷ (Δu × V acima)")
calc(ws[f"C{r}"], PCT1, True).value = "=fpcup/(du_b*v_acima)"
ws.merge_cells(f"C{r}:D{r}")
nome("prec_be", ws, f"C{r}")
r += 1
put(ws, f"B{r}", "Redução extra de saída que paga o resgate (p.p./100) = r × R$ 35,91 ÷ V acima")
calc(ws[f"C{r}"], PCT2).value = "=fpcup/v_acima"
ws.merge_cells(f"C{r}:D{r}")
nome("red_be", ws, f"C{r}")
r += 1
cf = R["threshold"]["cupom"]["faixa"]
put(ws, f"B{r}", "Faixa de cortes com lucro ≥ 90% do máximo: limite inferior")
calc(ws[f"C{r}"], N3).value = cf["lo"]
inp(ws[f"C{r}"])
ws.merge_cells(f"C{r}:D{r}")
nome("faixa_lo", ws, f"C{r}")
put(ws, f"E{r}", "Dado: results.json threshold.cupom.faixa (curva da carteira de 30/09)", f_note)
r += 1
put(ws, f"B{r}", "Faixa: limite superior")
calc(ws[f"C{r}"], N3).value = cf["hi"]
inp(ws[f"C{r}"])
ws.merge_cells(f"C{r}:D{r}")
nome("faixa_hi", ws, f"C{r}")
r += 1
put(ws, f"B{r}", "t* cai dentro da faixa?", f_bold)
calc(ws[f"C{r}"], None, True).value = '=IF(AND(tstar>=faixa_lo,tstar<=faixa_hi),"SIM","NÃO")'
ws.merge_cells(f"C{r}:D{r}")
nome("tstar_na_faixa", ws, f"C{r}")
r += 2

# ---- dados da carteira
ativo = CART["publico"].isin(["P1", "P2"]) & ~CART["parado"]
p = CART["p_churn"].astype(float).fillna(0.0)
cob = ativo & (CART["ganho_desafio_brl"].fillna(-1) > 0)
cob_op = cob & ~CART["holdout"]
p1_ativo = ativo & CART["publico"].eq("P1")
p1_op = cob_op & CART["publico"].eq("P1")
N_BASE = len(CART)


def topo_n(score, frac):
    o = np.argsort(-score.to_numpy(), kind="stable")
    cw = np.cumsum(np.ones(len(o))) / len(o)
    m = np.zeros(len(o), bool)
    m[o[cw <= frac + 1e-12]] = True
    return pd.Series(m, index=score.index)


topo10 = ativo & topo_n(pd.Series(np.where(ativo, p, -1.0), index=CART.index), 0.10)
T_OP_PY = round(R["threshold"]["cupom"]["t_star_formula"], 2)
CAN = ["app_store", "google_play", "web_cartao", "web_pix"]
assert CART["canal_cobranca"].notna().all()


def sp_canais(mask, plano):
    s = CART[mask & CART["publico"].eq(plano)]
    return [float(p[s.index][s["canal_cobranca"].eq(c)].sum()) for c in CAN]


TC = R["threshold"]["tabela_cortes"]
LINHAS_CORTE = [
    # camada, rótulo, score mín, sel_all, sel_op, precisão, recall, ref (idx em tabela_cortes)
    ("cobertura", "Cobertura (p ≥ p*_cob)", TC[0]["score_min"], cob, cob_op, TC[0]),
    ("cobertura", "Só o topo de 10% da base (contato escasso)", TC[1]["score_min"], topo10, topo10 & ~CART["holdout"], TC[1]),
    ("cobertura", "Cobertura cortada no t* do cupom (0,30)", TC[2]["score_min"], ativo & (p >= T_OP_PY), (ativo & (p >= T_OP_PY)) & ~CART["holdout"], TC[2]),
    ("cupom", "Cupom com score ≥ 0,20", 0.20, p1_ativo & (p >= 0.20), p1_op & (p >= 0.20), TC[3]),
    ("cupom", "Cupom com score ≥ 0,25", 0.25, p1_ativo & (p >= 0.25), p1_op & (p >= 0.25), TC[4]),
    ("cupom", "Cupom com score ≥ 0,30 (t*)", 0.30, p1_ativo & (p >= 0.30), p1_op & (p >= 0.30), TC[5]),
    ("cupom", "Cupom com score ≥ 0,35", 0.35, p1_ativo & (p >= 0.35), p1_op & (p >= 0.35), TC[6]),
    ("cupom", "Cupom com score ≥ 0,40", 0.40, p1_ativo & (p >= 0.40), p1_op & (p >= 0.40), TC[7]),
    ("cupom", "Cupom para todo o mensal (ingênua)", 0.0, p1_ativo, p1_op, TC[8]),
]
for (cam, rot, t, sa, so, ref) in LINHAS_CORTE:
    assert int(so.sum()) == ref["clientes_ciclo"], (rot, int(so.sum()), ref["clientes_ciclo"])
    assert abs(so.sum() / N_BASE - ref["pct_ativos"]) < 1e-9, (rot, so.sum() / N_BASE, ref["pct_ativos"])

secao(ws, r, "2 · Tabela única por corte (precisão e recall medidos na dobra de 31/07, IPW; Σp e LTV da carteira de 30/09)", 17)
r += 1
cab(ws, r, ["Camada", "Corte", "Score mín.", "Clientes por ciclo", "Clientes c/ holdout", "% dos ativos (mesma base: clientes do ciclo ÷ 14.753)", "Precisão (dobra)", "Recall (dobra)",
            "Saídas esperadas N×churn (Σp)", "LTV médio", "Uplift aplicável", "Perda por FN bruta N×churn×(1−recall)×LTV", "Perda por FN líquida (× uplift × φ)",
            "Custo do ciclo", "Custo dos falsos positivos", "Lucro esperado do ciclo", "Reserva a 100% de resgate"], h=62)
CT_H = r
CT_0 = r + 1
# linhas auxiliares (dados por corte) ficam em bloco abaixo; guardamos as posições
n_corte = len(LINHAS_CORTE)
DADOS_R0 = CT_0 + n_corte + 2 + 2 + 8  # será recalculado abaixo; só reserva
# posições do bloco de dados: depois da tabela, canais e matriz de confusão
CAN_R = CT_0 + n_corte  # 2 linhas de canais
CF_R0 = CAN_R + 4  # matriz de confusão
DAT_R0 = CF_R0 + 31  # bloco de dados da carteira
# ---- bloco de dados (primeiro, para termos os endereços)
rD = DAT_R0
secao(ws, rD, "4 · Dados da carteira de 30/09 usados nos cortes (valores = dado; Σp = saída esperada pelo score de produção)", 17)
rD += 1
put(ws, f"B{rD}", "Composição dos ativos por plano × canal e Σp", f_bold)
cab(ws, rD, ["App Store", "Google Play", "Web cartão", "Web Pix", "Σp"], c0=3, h=20)
cnt_p1 = [int((p1_ativo & CART["canal_cobranca"].eq(c)).sum()) for c in CAN]
cnt_p2 = [int(((ativo & CART["publico"].eq("P2")) & CART["canal_cobranca"].eq(c)).sum()) for c in CAN]
assert CART.loc[CART.publico.eq("P1") & ativo, "plano"].eq("mensal").all() and CART.loc[CART.publico.eq("P2") & ativo, "plano"].eq("anual").all()
put(ws, f"B{rD + 1}", "P1 mensal ativo (clientes)")
put(ws, f"B{rD + 2}", "P2 anual ativo (clientes)")
for i, c in enumerate("CDEF"):
    ws[f"{c}{rD + 1}"].value = cnt_p1[i]
    ws[f"{c}{rD + 2}"].value = cnt_p2[i]
    for rr_ in (rD + 1, rD + 2):
        inp(ws[f"{c}{rr_}"])
        ws[f"{c}{rr_}"].number_format = N0
ws[f"G{rD + 1}"].value = float(p[p1_ativo].sum())
ws[f"G{rD + 2}"].value = float(p[ativo & CART["publico"].eq("P2")].sum())
for rr_ in (rD + 1, rD + 2):
    inp(ws[f"G{rr_}"])
    ws[f"G{rr_}"].number_format = N3
nome("cnt_p1", ws, f"C{rD + 1}:F{rD + 1}")
nome("cnt_p2", ws, f"C{rD + 2}:F{rD + 2}")
nome("sp_p1", ws, f"G{rD + 1}")
nome("sp_p2", ws, f"G{rD + 2}")
put(ws, f"H{rD + 1}", "Dado: carteira v2 de 30/09 (outputs/cache/carteira_v2_30_09.parquet): P1 ativo = mensal; P2 ativo = anual", f_note)
put(ws, f"B{rD + 3}", "LTV médio · P1 ativo")
calc(ws[f"C{rD + 3}"], BRL).value = "=SUMPRODUCT(cnt_p1,lt_ltv_m)/SUM(cnt_p1)"
nome("ltv_p1_medio", ws, f"C{rD + 3}")
put(ws, f"B{rD + 4}", "LTV médio · todos os ativos (P1 + P2)")
calc(ws[f"C{rD + 4}"], BRL).value = "=(SUMPRODUCT(cnt_p1,lt_ltv_m)+SUMPRODUCT(cnt_p2,lt_ltv_a))/(SUM(cnt_p1)+SUM(cnt_p2))"
nome("ltv_at_medio", ws, f"C{rD + 4}")
put(ws, f"B{rD + 5}", "Uplift médio da cobertura (ponderado por Σp)")
calc(ws[f"C{rD + 5}"], PCT1).value = "=(u_d_b*sp_p1+u_a_b*sp_p2)/(sp_p1+sp_p2)"
nome("u_at", ws, f"C{rD + 5}")
put(ws, f"B{rD + 6}", "Σp de todos os ativos (N × churn)")
calc(ws[f"C{rD + 6}"], N1).value = "=sp_p1+sp_p2"
nome("sp_at", ws, f"C{rD + 6}")
put(ws, f"B{rD + 7}", "Percentil do P1 ativo acima de t* (regra de operação: o topo X% do mensal por score)")
calc(ws[f"C{rD + 7}"], PCT2).value = f"=E{CT_0 + 5}/SUM(cnt_p1)"
nome("pct_op_p1", ws, f"C{rD + 7}")
rD += 8
put(ws, f"B{rD}", "Σp por canal de cobrança, por corte (clientes operados, fora do holdout)", f_bold)
cab(ws, rD, ["P1 App Store", "P1 Google Play", "P1 Web cartão", "P1 Web Pix", "P2 App Store", "P2 Google Play", "P2 Web cartão", "P2 Web Pix", "Σp×LTV · P1", "Σp×LTV · P2"], c0=3, h=34)
DT0 = rD + 1
for i, (cam, rot, t, sa, so, ref) in enumerate(LINHAS_CORTE):
    rr_ = DT0 + i
    put(ws, f"B{rr_}", rot)
    v_p1 = sp_canais(so, "P1")
    v2 = sp_canais(so, "P2")
    for j, c in enumerate("CDEF"):
        ws[f"{c}{rr_}"].value = v_p1[j]
    for j, c in enumerate("GHIJ"):
        ws[f"{c}{rr_}"].value = v2[j]
    for c in "CDEFGHIJ":
        inp(ws[f"{c}{rr_}"])
        ws[f"{c}{rr_}"].number_format = N3
    calc(ws[f"K{rr_}"], BRL).value = f"=SUMPRODUCT(C{rr_}:F{rr_},lt_ltv_m)"
    calc(ws[f"L{rr_}"], BRL).value = f"=SUMPRODUCT(G{rr_}:J{rr_},lt_ltv_a)"
put(ws, f"B{DT0 + n_corte}", "Dado: carteira v2 de 30/09; Σp×LTV usa o LTV por canal da aba Premissas (reage a k, taxas e preços).", f_note)
# ---- tabela principal
unit_cob = "fpcob"
for i, (cam, rot, t, sa, so, ref) in enumerate(LINHAS_CORTE):
    rr_ = CT_0 + i
    d = DT0 + i
    put(ws, f"A{rr_}", cam, f_note)
    put(ws, f"B{rr_}", rot, f_bold if "t*" in rot else f_base)
    ws[f"C{rr_}"].value = float(t)
    ws[f"D{rr_}"].value = int(so.sum())
    ws[f"E{rr_}"].value = int(sa.sum())
    ws[f"G{rr_}"].value = float(ref["precisao"])
    ws[f"H{rr_}"].value = float(ref["recall"])
    for c, fmt in [("C", N3), ("D", N0), ("E", N0), ("G", PCT1), ("H", PCT1)]:
        inp(ws[f"{c}{rr_}"])
        ws[f"{c}{rr_}"].number_format = fmt
    calc(ws[f"F{rr_}"], PCT1).value = f"=D{rr_}/n_ativos_base"
    if cam == "cobertura":
        calc(ws[f"I{rr_}"], N1).value = "=sp_at"
        calc(ws[f"J{rr_}"], BRL).value = "=ltv_at_medio"
        calc(ws[f"K{rr_}"], PCT1).value = "=u_at"
        unit = "fpcob"
        calc(ws[f"P{rr_}"], BRL).value = f"=phi*u_d_b*K{d}+phi_anual*u_a_b*L{d}-D{rr_}*fpcob"
    else:
        calc(ws[f"I{rr_}"], N1).value = "=sp_p1"
        calc(ws[f"J{rr_}"], BRL).value = "=ltv_p1_medio"
        calc(ws[f"K{rr_}"], PCT1).value = "=du_b"
        unit = "fpcup"
        calc(ws[f"P{rr_}"], BRL).value = f"=du_b*phi*K{d}-D{rr_}*fpcup"
        calc(ws[f"Q{rr_}"], BRL).value = f"=D{rr_}*custo_cupom*resgate_reserva"
    calc(ws[f"L{rr_}"], BRL).value = f"=MAX(0,I{rr_}*(1-H{rr_})*J{rr_})"
    calc(ws[f"M{rr_}"], BRL).value = f"=L{rr_}*K{rr_}*phi"
    calc(ws[f"N{rr_}"], BRL).value = f"=D{rr_}*{unit}"
    calc(ws[f"O{rr_}"], BRL).value = f"=D{rr_}*(1-G{rr_})*{unit}"
for j in range(2):  # canais
    rr_ = CAN_R + j
    k = ("cs", "whatsapp")[j]
    cd = R["threshold"]["canais"][k]
    put(ws, f"A{rr_}", "canal", f_note)
    put(ws, f"B{rr_}", ("Ligação do CS · topo 300", "WhatsApp · 1.500 seguintes")[j])
    ws[f"C{rr_}"].value = float(cd["score_min"])
    ws[f"D{rr_}"].value = int(cd["n"])
    ws[f"G{rr_}"].value = float(cd["precisao"])
    ws[f"H{rr_}"].value = float(cd["recall_na_cobertura"])
    for c, fmt in [("C", N3), ("D", N0), ("G", PCT1), ("H", PCT1)]:
        inp(ws[f"{c}{rr_}"])
        ws[f"{c}{rr_}"].number_format = fmt
    calc(ws[f"F{rr_}"], PCT1).value = f"=D{rr_}/n_ativos_base"
    calc(ws[f"N{rr_}"], BRL).value = f"=D{rr_}*({('custo_cs', 'custo_whatsapp')[j]}+fadiga)"
    put(ws, f"P{rr_}", "teste 50/50; uplift zero no Base [H]", f_note)
put(ws, f"B{CAN_R + 2}", "Perda por FN bruta = N × churn × (1 − recall) × LTV (Aula 7). Líquida = bruta × uplift × φ: só a parte que o contato teria evitado "
    "(cobertura: u do desafio; cupom: Δu extra, porque quem fica abaixo do corte ainda recebe o desafio). Custo dos FP do cupom usa 'clientes por ciclo' (aprox. de 0,4% "
    "frente ao Python, que reescala a dobra).", f_note, al=al_wrap)
ws.merge_cells(f"B{CAN_R + 2}:Q{CAN_R + 2}")
ws.row_dimensions[CAN_R + 2].height = 28
nome("ct_cortes", ws, f"C{CT_0 + 3}:C{CT_0 + 7}")
# ---- matriz de confusão em R$ (base única: contrafactual "não fazer nada")
r = CF_R0
mc = R["threshold"]["matriz_confusao_t_star"]
secao(ws, r, "3 · Matriz de confusão do cupom no t* (R$ por ciclo; base única = contrafactual 'não fazer nada'; dobra de 31/07 reescalada para os 5.409 P1 operados)", 17)
r += 1
cab(ws, r, ["", "Célula", "Clientes (dobra)", "V médio da célula (R$)", "R$ por cliente", "R$ total", "Leitura"], h=34)
UCb = -PREM["uplift_mensal_cupom"]["valor"] / PREM["uplift_mensal_cupom"]["taxa_controle"]
UDb = -PREM["uplift_mensal_desafio"]["valor"] / PREM["uplift_mensal_desafio"]["taxa_controle"]
FPC, FPK = 0.51, R["threshold"]["cupom"]["custo_falso_positivo_brl"]
vbar = {"vp": (mc["vp"]["brl_por_cliente"] + FPC + FPK) / UCb, "fn": (mc["fn"]["brl_por_cliente"] + FPC) / UDb}
cel = [("vp", "Verdadeiro positivo (sairia, recebeu cupom)", "=INDEX(u_C_3,2)*D{r}-fpcob-fpcup", "u do cupom × V − e-mail/fadiga − resgate"),
       ("fp", "Falso positivo (ficaria, recebeu cupom)", "=-fpcob-fpcup", "e-mail/fadiga + resgate queimados"),
       ("fn", "Falso negativo (sairia, recebeu só o desafio)", "=INDEX(u_D_3,2)*D{r}-fpcob", "u do desafio × V − e-mail/fadiga"),
       ("vn", "Verdadeiro negativo (ficaria, recebeu o desafio)", "=-fpcob", "só o custo do e-mail/fadiga")]
for i, (k, rot, f, leit) in enumerate(cel):
    rr_ = r + 1 + i
    put(ws, f"B{rr_}", rot)
    ws[f"C{rr_}"].value = float(mc[k]["n"])
    inp(ws[f"C{rr_}"])
    ws[f"C{rr_}"].number_format = N1
    if k in vbar:
        ws[f"D{rr_}"].value = float(vbar[k])
        inp(ws[f"D{rr_}"])
        ws[f"D{rr_}"].number_format = BRL
    calc(ws[f"E{rr_}"], BRL).value = f.replace("{r}", str(rr_))
    calc(ws[f"F{rr_}"], BRL).value = f"=C{rr_}*E{rr_}"
    put(ws, f"G{rr_}", leit, f_note)
    nome(f"mc_{k}_total", ws, f"F{rr_}")
put(ws, f"B{r + 5}", "Soma das 4 células = lucro do P1 na v2 na dobra, por ciclo", f_bold)
calc(ws[f"F{r + 5}"], BRL, True).value = f"=SUM(F{r + 1}:F{r + 4})"
nome("mc_soma", ws, f"F{r + 5}")
put(ws, f"G{r + 5}", "V médio da célula: derivado de results.json threshold.matriz_confusao_t_star (dobra).", f_note)
# ---- tese do score
r = CF_R0 + 8
secao(ws, r, "4 · Tese do score (R$ por ciclo): a regra econômica faz o grosso; o score escolhe quem", 17)
PCV = R["politica_v2"]["comparacao"]["carteira"]
OMP = R["politica_v2"]["onde_o_modelo_paga"]
TS = [("tese_regra", "A regra econômica evita (cupom só acima do break-even × cupom para todo o mensal)", f"=-P{CT_0 + 8}", BRL0, False, "Cortes, linha da ingênua (lucro do cupom no lugar do desafio)"),
      ("tese_score", "O score soma ao escolher QUEM recebe o cupom (lucro do cupom no t*)", f"=P{CT_0 + 5}", BRL0, False, "Cortes, linha do t*"),
      ("tese_ic_lo", "IC90 do ganho do score · inferior", PCV["ic90"]["v2_menos_so_estrato"][0], BRL0, True, "Dado: results.json politica_v2.comparacao.carteira.ic90 (sorteio dos uplifts)"),
      ("tese_ic_hi", "IC90 do ganho do score · superior", PCV["ic90"]["v2_menos_so_estrato"][1], BRL0, True, "idem"),
      ("tese_canal", "O score vale até (topo de 10% em canal escasso, SE o E2 ou o E3 provarem efeito)", OMP["canal_escasso"]["delta_brl"], BRL0, True, "Dado: results.json politica_v2.onde_o_modelo_paga.canal_escasso [H: efeito relativo do desafio]"),
      ("tese_canal_lo", "IC95 · inferior", OMP["canal_escasso"]["ic95"][0], BRL0, True, "idem"),
      ("tese_canal_hi", "IC95 · superior", OMP["canal_escasso"]["ic95"][1], BRL0, True, "idem")]
for i, (nm_, rot, v, fmt, dado, fo) in enumerate(TS):
    rr_ = r + 1 + i
    put(ws, f"B{rr_}", rot, f_bold if nm_ in ("tese_regra", "tese_score") else f_base)
    c = ws[f"C{rr_}"]
    c.value = float(v) if dado else v
    if dado:
        inp(c)
    else:
        calc(c, fmt, True)
    c.number_format = fmt
    put(ws, f"E{rr_}", fo, f_note)
    nome(nm_, ws, f"C{rr_}")
rr_ = r + 1 + len(TS)
put(ws, f"B{rr_}", "O IC90 do ganho do score inclui zero?")
calc(ws[f"C{rr_}"], None, True).value = '=IF(AND(tese_ic_lo<0,tese_ic_hi>0),"SIM","NÃO")'
nome("tese_inclui_zero", ws, f"C{rr_}")
put(ws, f"B{rr_ + 1}", "Estabilidade nas 3 dobras temporais (validação v2)")
put(ws, f"C{rr_ + 1}", R["validacao"]["tese_score"], f_note)
put(ws, f"E{rr_ + 1}", "Dado: results.json validacao.tese_score", f_note)
# ---- precisão canônica do cupom
PCV2 = R["validacao"]["precisao_cupom"]
r = CF_R0 + 21
secao(ws, r, "5 · Precisão do cupom: os números nomeados (um número por conceito)", 17)
PCR = [("pc_manchete", "MANCHETE · média das três dobras fora do tempo (01/05, 01/06, 01/08), ponderada pelas saídas", PCV2["manchete"], PCT1, True, "Dado: results.json validacao.precisao_cupom.manchete"),
       ("pc_ic_lo", "IC95% da manchete · inferior", PCV2["manchete_ic"][0], PCT1, True, "idem"),
       ("pc_ic_hi", "IC95% da manchete · superior", PCV2["manchete_ic"][1], PCT1, True, "idem"),
       ("pc_0105", "Dobra 01/05", PCV2["dobra_01_05"], PCT1, True, "idem"),
       ("pc_0106", "Dobra 01/06", PCV2["dobra_01_06"], PCT1, True, "idem"),
       ("pc_0108", "Dobra 01/08 (controle) = teste do notebook 17", PCV2["dobra_01_08_controle"], PCT1, True, "idem"),
       ("pc_esperada", "Esperada na carteira de 30/09 (score calibrado; meta do KPI)", "=kpi7_esp", PCT1, False, "Fórmula: Σp ÷ n do topo acima de t* na carteira"),
       ("pc_be", "Break-even do cupom (fórmula)", "=prec_be", PCT1, False, "Cortes, seção 1"),
       ("pc_margem", "Folga da manchete sobre o break-even (p.p./100)", "=pc_manchete-pc_be", PCT1, False, "positiva = o cupom se paga em todas as dobras")]
for i, (nm_, rot, v, fmt, dado, fo) in enumerate(PCR):
    rr_ = r + 1 + i
    put(ws, f"B{rr_}", rot, f_bold if nm_ == "pc_manchete" else f_base)
    c = ws[f"C{rr_}"]
    c.value = float(v) if dado else v
    if dado:
        inp(c)
    else:
        calc(c, fmt, nm_ == "pc_manchete")
    c.number_format = fmt
    put(ws, f"E{rr_}", fo, f_note)
    nome(nm_, ws, f"C{rr_}")
ws.freeze_panes = "C5"
imprimir(ws)
CT_LIN = {i: CT_0 + i for i in range(n_corte)}

# ======================================================================================================================
# PAYOFF
# ======================================================================================================================
ws = ws_po
titulo(ws, "Payoff: decisão sob incerteza (Aula 7)", "Ações = cortes do cupom (no lugar do desafio); estados = resgate × φ × Δu extra (27). "
       "Payoff (R$/ciclo) = Δu × φ × Σp×LTV − r × R$ 35,91 × N. Maximin, Laplace, Maximax e minimax regret por fórmula.", 17)
larguras(ws, {"A": 34, "B": 11, "C": 12, "D": 16, "E": 15, "F": 15, "G": 15, "H": 15, "I": 15, "J": 3, "K": 15, "L": 15, "M": 15, "N": 15, "O": 15, "P": 12})
r = 5
secao(ws, r, "1 · Ações (cortes do cupom) e dados por corte", 17)
cab(ws, r + 1, ["Ação", "Corte t", "N (clientes)", "Σp×LTV · P1"], h=22)
ACOES = [0.20, 0.25, 0.30, 0.40]
IDX_CORTE = {0.20: 3, 0.25: 4, 0.30: 5, 0.40: 7}
PA = {}
for i, t in enumerate(ACOES):
    rr_ = r + 2 + i
    put(ws, f"A{rr_}", f"Cupom com score ≥ {str(t).replace('.', ',')}")
    calc(ws[f"B{rr_}"], N2).value = f"=Cortes!C{CT_0 + IDX_CORTE[t]}"
    calc(ws[f"C{rr_}"], N0).value = f"=Cortes!D{CT_0 + IDX_CORTE[t]}"
    calc(ws[f"D{rr_}"], BRL).value = f"=Cortes!K{DT0 + IDX_CORTE[t]}"
    PA[t] = rr_
r = r + 2 + len(ACOES) + 1
secao(ws, r, "2 · Matriz de payoff (R$ por ciclo) e arrependimento", 17)
r += 1
HDR = r
cab(ws, r, ["Estado do mundo", "Resgate r", "φ", "Δu extra", "Corte 0,20", "Corte 0,25", "Corte 0,30", "Corte 0,40", "Sem cupom", "", "Arrep. 0,20", "Arrep. 0,25", "Arrep. 0,30", "Arrep. 0,40",
          "Arrep. s/ cupom"], h=34)
# cabeçalho numérico dos cortes (linha seguinte): valores usados nas colunas
r += 1
put(ws, f"A{r}", "Corte t (para as colunas)", f_note)
for j, t in enumerate(ACOES):
    calc(ws[f"{L(5 + j)}{r}"], N2).value = f"=B{PA[t]}"
calc(ws[f"I{r}"], N2).value = 0
ROW_T = r
nome("po_cortes", ws, f"E{ROW_T}:H{ROW_T}")
nome("po_cortes_5", ws, f"E{ROW_T}:I{ROW_T}")
r += 1
EST0 = r
nr = ["r baixo", "r clique", "r alto"]
nph = ["φ 0,25", "φ 0,5", "φ 1"]
ndu = ["Δu ≈ 0", "Δu ponto", "Δu alto"]
mr = ["INDEX(mult_3,3)*clique_cupom", "resgate", "INDEX(mult_3,1)*clique_cupom"]
for a in range(3):
    for b in range(3):
        for c_ in range(3):
            rr_ = EST0 + a * 9 + b * 3 + c_
            put(ws, f"A{rr_}", f"{nr[a]} · {nph[b]} · {ndu[c_]}")
            calc(ws[f"B{rr_}"], PCT1).value = f"={mr[a]}"
            calc(ws[f"C{rr_}"], N2).value = ("=INDEX(phi_3,1)", "=INDEX(phi_3,2)", "=INDEX(phi_3,3)")[b]
            calc(ws[f"D{rr_}"], PCT1).value = ("=MAX(0,-INDEX(ef_cd_3,1)/100)/ctl_m", "=-INDEX(ef_cd_3,2)/100/ctl_m", "=-INDEX(ef_cd_3,3)/100/ctl_m")[c_]
            for j, t in enumerate(ACOES):
                col = L(5 + j)
                calc(ws[f"{col}{rr_}"], BRL).value = f"=$D{rr_}*$C{rr_}*$D${PA[t]}-$B{rr_}*custo_cupom*$C${PA[t]}"
            calc(ws[f"I{rr_}"], BRL).value = 0
EST1 = EST0 + 26
# arrependimento: máx da linha (sem cupom incluso) menos payoff
for rr_ in range(EST0, EST1 + 1):
    for j in range(5):
        col = L(11 + j)
        calc(ws[f"{col}{rr_}"], BRL).value = f"=MAX($E{rr_}:$I{rr_})-{L(5 + j)}{rr_}"
# Arrependimento só entre cortes (sem a ação 'sem cupom') em colunas auxiliares R:U
for j, t in enumerate(ACOES):
    put(ws, f"{L(18 + j)}{HDR}", f"Arrep.* {str(t).replace('.', ',')}", f_head, fill=fill_head, al=al_c)
    for rr_ in range(EST0, EST1 + 1):
        calc(ws[f"{L(18 + j)}{rr_}"], BRL).value = f"=MAX($E{rr_}:$H{rr_})-{L(5 + j)}{rr_}"
for c in "RSTU":
    ws.column_dimensions[c].width = 15
put(ws, f"R{HDR - 1}", "Arrependimento só entre os 4 cortes", f_note)
r = EST1 + 2
secao(ws, r, "3 · Critérios de decisão (por corte) e escolha", 17)
r += 1
cab(ws, r, ["Critério", "", "", "", "Corte 0,20", "Corte 0,25", "Corte 0,30", "Corte 0,40", "Sem cupom", "", "Escolha (4 cortes)", "", "Escolha (c/ sem cupom)"], h=34)
r += 1
CRIT0 = r
crit = [("Maximin (pessimista: maior das piores)", "min"), ("Laplace (média dos estados)", "avg"), ("Maximax (otimista: maior das melhores)", "max"),
        ("Minimax regret (menor arrependimento máximo)", "reg")]
for i, (rot, k) in enumerate(crit):
    rr_ = CRIT0 + i
    put(ws, f"A{rr_}", rot, f_bold)
    for j in range(5):
        col = L(5 + j)
        rng = f"{col}${EST0}:{col}${EST1}"
        if k == "min":
            f = f"=MIN({rng})"
        elif k == "avg":
            f = f"=AVERAGE({rng})"
        elif k == "max":
            f = f"=MAX({rng})"
        else:
            rcol = L(11 + j)
            f = f"=MAX({rcol}${EST0}:{rcol}${EST1})"
        calc(ws[f"{col}{rr_}"], BRL).value = f
    # escolha entre os 4 cortes
    v4 = f"E{rr_}:H{rr_}"
    if k == "reg":
        # regret entre os 4 cortes usa R:U
        for j in range(4):
            pass
        calc(ws[f"K{rr_}"], N2, True).value = None
        f4 = f"=INDEX(po_cortes,MATCH(MIN(R{rr_}:U{rr_}),R{rr_}:U{rr_},0))"
    elif k == "min" or k == "avg" or k == "max":
        f4 = f"=INDEX(po_cortes,MATCH(MAX({v4}),{v4},0))"
    calc(ws[f"K{rr_}"], N2, True).value = f4
    ws.merge_cells(f"K{rr_}:L{rr_}")
    if k == "reg":
        f5 = f'=IF(MIN(E{rr_}:I{rr_})=I{rr_},"sem cupom",INDEX(po_cortes,MATCH(MIN(E{rr_}:H{rr_}),E{rr_}:H{rr_},0)))'
    else:
        f5 = f'=IF(MAX(E{rr_}:I{rr_})=I{rr_},"sem cupom",INDEX(po_cortes,MATCH(MAX(E{rr_}:H{rr_}),E{rr_}:H{rr_},0)))'
    calc(ws[f"M{rr_}"], N2, True).value = f5
    ws.merge_cells(f"M{rr_}:N{rr_}")
# valores do arrependimento com 4 cortes (R:U) na linha de minimax regret
for j in range(4):
    col = L(18 + j)
    calc(ws[f"{col}{CRIT0 + 3}"], BRL).value = f"=MAX({col}${EST0}:{col}${EST1})"
put(ws, f"R{CRIT0 - 1}", "máx. arrep. (4 cortes)", f_note)
# minimax regret com sem cupom: coluna de maximin entre sem cupom
r = CRIT0 + len(crit) + 1
put(ws, f"A{r}", "Leitura: Laplace escolhe o t* (0,30); o minimax regret escolhe 0,25; Maximin (0,40) e Maximax (0,20) ficam nas pontas. Com a ação 'sem cupom' na mesa, o Maximin "
    "escolhe sem cupom: no estado em que o cupom não acrescenta nada (Δu ≈ 0) todo cupom é prejuízo. Por isso o cupom acima de t* entra como teste (E1, 50/50).", f_note, al=al_wrap)
ws.merge_cells(f"A{r}:P{r}")
ws.row_dimensions[r].height = 40
nome("po_matriz", ws, f"E{EST0}:H{EST1}")
nome("po_escolha_maximin", ws, f"K{CRIT0}")
nome("po_escolha_laplace", ws, f"K{CRIT0 + 1}")
nome("po_escolha_maximax", ws, f"K{CRIT0 + 2}")
nome("po_escolha_regret", ws, f"K{CRIT0 + 3}")
ws.freeze_panes = f"B{HDR + 1}"
imprimir(ws)

# ======================================================================================================================
# FLUXO DE CAIXA
# ======================================================================================================================
ws = ws_fx
titulo(ws, "Fluxo de caixa e payback do ciclo", "Caixa de UM ciclo de 60 dias, não competência. Mensal retido paga todo mês com decaimento (1 − k); anual retido paga a anuidade líquida no mês da renovação e o "
       "custo de servir nos 12 meses seguintes; contato, canais e IA (2 meses) no mês 1; cupom em 3 parcelas. A FADIGA [H] NÃO é caixa e fica de fora. Mês 1 = outubro de 2026.", 19)
larguras(ws, {"A": 8, "B": 14, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14, "H": 14, "I": 14, "J": 14, "K": 14, "L": 14, "M": 14, "N": 14, "O": 15, "P": 15, "Q": 9, "R": 9, "S": 9})
put(ws, "A4", "Soma Σp × margem/mês dos blocos mensais (SPM):", f_note)
put(ws, "G4", "D1", f_note)
calc(ws["H4"], BRL).value = '=SUMIFS(b_spm,b_bloco,"D1")'
put(ws, "I4", "C1", f_note)
calc(ws["J4"], BRL).value = '=SUMIFS(b_spm,b_bloco,"C1")'
nome("spm_d1", ws, "H4")
nome("spm_c1", ws, "J4")
put(ws, "K4", "R4 mensal", f_note)
calc(ws["L4"], BRL).value = '=SUMIFS(b_spm,b_bloco,"R4",b_plano,"mensal")'
nome("spm_r4", ws, "L4")
SENT = '[=99]"—";#,##0'   # sentinela 99 = ainda não pagou
FX0 = 7
cab(ws, 6, [x.replace("(por u)", "(por u)").replace("(por efeito)", "(por efeito)") for x in ["Mês", "Mensal D1 (por u)", "Mensal C1 (por u)", "Anual D2: entrada (por u)", "Anual D2: servir (por u)", "R4: entrada anual + mensal retido (por efeito)", "Anual R4: servir (por efeito)", "Custos de caixa do mês",
            "Pessimista · caixa", "Pessimista · acumulado", "Base · caixa", "Base · acumulado", "Otimista · caixa", "Otimista · acumulado", "Cenário ativo · caixa", "Cenário ativo · acumulado",
            "Pagou? (pess.)", "Pagou? (base)", "Pagou? (otim.)"]], h=48)
put(ws, "A5", "Siglas: D1 = desafio no mensal · C1 = cupom no mensal · D2 = desafio no anual ativo · R4 = e-mail de religamento no R ativo · u = uplift relativo do cenário. "
    "Colunas 'Pagou?': o mês, se o acumulado já é ≥ 0; '—' enquanto não é (a coluna só serve para achar o payback).", f_note)
NM = 23
SC = [("I", "J", "Q"), ("K", "L", "R"), ("M", "N", "S")]
for m in range(1, NM + 1):
    r = FX0 + m - 1
    put(ws, f"A{r}", m, f_base, fmt=N0, al=al_c)
    calc(ws[f"B{r}"], BRL).value = f"=IF(A{r}<=horizonte,phi*spm_d1*(1-k_churn)^(A{r}-1),0)"
    calc(ws[f"C{r}"], BRL).value = f"=IF(A{r}<=horizonte,phi*spm_c1*(1-k_churn)^(A{r}-1),0)"
    calc(ws[f"D{r}"], BRL).value = f'=SUMIFS(b_inflow,b_bloco,"D2",b_mr,A{r})'
    calc(ws[f"E{r}"], BRL).value = f'=SUMIFS(b_servir,b_bloco,"D2",b_mr,"<="&A{r},b_mrend,">"&A{r})'
    calc(ws[f"F{r}"], BRL).value = f'=SUMIFS(b_inflow,b_bloco,"R4",b_mr,A{r})+IF(A{r}<=horizonte,phi*spm_r4*(1-k_churn)^(A{r}-1),0)'
    calc(ws[f"G{r}"], BRL).value = f'=SUMIFS(b_servir,b_bloco,"R4",b_mr,"<="&A{r},b_mrend,">"&A{r})'
    calc(ws[f"H{r}"], BRL).value = f"=IF(A{r}=1,ciclo_c_email+ciclo_c_wa+ciclo_c_cs+ciclo_c_ia,0)+IF(A{r}<=meses_cupom,ciclo_c_cupom/meses_cupom,0)"
    for s, (cc, ca, cp) in enumerate(SC, start=1):
        calc(ws[f"{cc}{r}"], BRL).value = (f"=fator_janela*(INDEX(u_D_3,{s})*B{r}+INDEX(u_C_3,{s})*C{r}+INDEX(u_A_3,{s})*(D{r}-E{r})+INDEX(ef_R_3,{s})/100*(F{r}-G{r}))-H{r}")
        prev = f"+{ca}{r - 1}" if m > 1 else ""
        calc(ws[f"{ca}{r}"], BRL).value = f"={cc}{r}{prev}"
        calc(ws[f"{cp}{r}"], SENT).value = f"=IF({ca}{r}>=-tol_payback,A{r},99)"
    calc(ws[f"O{r}"], BRL, True).value = f"=CHOOSE(cen_idx,I{r},K{r},M{r})"
    calc(ws[f"P{r}"], BRL, True).value = f"=CHOOSE(cen_idx,J{r},L{r},N{r})"
FX1 = FX0 + NM - 1
r = FX1 + 2
secao(ws, r, "Resumo", 19)
cab(ws, r + 1, ["", "", "", "", "", "", "", "", "Pessimista", "", "Base", "", "Otimista", "", "Cenário ativo"], h=20)
put(ws, f"A{r + 2}", "Payback do ciclo: 1º mês com o caixa acumulado de UM ciclo ≥ 0 (sem implantação de dados/app/MLOps nem custo fixo do time: NÃO é o payback do projeto)", f_bold)
put(ws, f"A{r + 3}", "Caixa acumulado nos 12 primeiros meses", f_bold)
put(ws, f"A{r + 4}", "Caixa acumulado no mês 23 (= lucro de caixa do ciclo, sem fadiga)", f_bold)
FXS = [("I", "J", "Q"), ("K", "L", "R"), ("M", "N", "S")]
for s, (col, ca, pc) in enumerate(FXS, start=1):
    calc(ws[f"{col}{r + 2}"], N0, True).value = f'=IF(MIN({pc}{FX0}:{pc}{FX1})=99,"> 23",MIN({pc}{FX0}:{pc}{FX1}))'
    calc(ws[f"{col}{r + 3}"], BRL, True).value = f"=SUM({col}{FX0}:{col}{FX0 + 11})"
    calc(ws[f"{col}{r + 4}"], BRL, True).value = f"={ca}{FX1}"
    nome(f"payback_{('pess', 'base', 'otim')[s - 1]}", ws, f"{col}{r + 2}")
    nome(f"caixa12_{('pess', 'base', 'otim')[s - 1]}", ws, f"{col}{r + 3}")
    nome(f"caixa23_{('pess', 'base', 'otim')[s - 1]}", ws, f"{col}{r + 4}")
calc(ws[f"O{r + 2}"], N0, True).value = "=CHOOSE(cen_idx,payback_pess,payback_base,payback_otim)"
calc(ws[f"O{r + 3}"], BRL, True).value = "=CHOOSE(cen_idx,caixa12_pess,caixa12_base,caixa12_otim)"
calc(ws[f"O{r + 4}"], BRL, True).value = "=CHOOSE(cen_idx,caixa23_pess,caixa23_base,caixa23_otim)"
nome("payback_sel", ws, f"O{r + 2}")
nome("caixa12_sel", ws, f"O{r + 3}")
nome("caixa23_sel", ws, f"O{r + 4}")
put(ws, f"A{r + 6}", "Meses 13 a 23: só o custo de servir dos anuais retidos (a anuidade entra na renovação). O payback usa o cenário de cada coluna, independente do seletor.", f_note)
FX_RES = r
for _rr in (r + 2, r + 3, r + 4):
    ws.merge_cells(f"A{_rr}:H{_rr}")
    ws[f"A{_rr}"].alignment = Alignment(wrap_text=True, vertical="center")
ws.row_dimensions[r + 2].height = 40
ws.merge_cells(f"A{r + 6}:O{r + 6}")
ch = LineChart()
ch.title = "Caixa acumulado de um ciclo por cenário (R$)"
ch.height, ch.width = 9, 20
ch.y_axis.title = "R$"
ch.x_axis.title = "Mês (1 = outubro/2026)"
ch.y_axis.number_format = '#,##0;"−"#,##0'
for col in (10, 12, 14):
    ch.add_data(Reference(ws, min_col=col, min_row=6, max_row=FX1), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=1, min_row=FX0, max_row=FX1))
ch.x_axis.delete = False
ch.y_axis.delete = False
ch.legend.position = "b"
for s, cor in zip(ch.series, [RISCO, VITAL_S, AZUL]):
    s.graphicalProperties.line.solidFill = cor
    s.graphicalProperties.line.width = 28000
    s.smooth = False
ws.add_chart(ch, f"A{FX_RES + 9}")
bc = BarChart()
bc.type = "col"
bc.title = "Caixa mensal de um ciclo no cenário ativo (R$)"
bc.height, bc.width = 9, 20
bc.add_data(Reference(ws, min_col=15, min_row=6, max_row=FX1), titles_from_data=True)
bc.set_categories(Reference(ws, min_col=1, min_row=FX0, max_row=FX1))
bc.series[0].graphicalProperties.solidFill = VITAL
bc.y_axis.number_format = '#,##0;"−"#,##0'
bc.legend = None
bc.x_axis.delete = False
bc.y_axis.delete = False
ws.add_chart(bc, f"H{FX_RES + 9}")
# ---- payback do projeto (regime), com e sem implantação, revisão humana e MLOps
rj = FX_RES + 30
secao(ws, rj, "Payback do PROJETO em regime: todos os ciclos sobrepostos (metade da carteira lança a cada mês), com e sem implantação, revisão humana e MLOps [H]", 19)
PJR = [("pj_impl", "Implantação (horas × hora técnica), pago uma vez no mês 0", "=(impl_h_dados+impl_h_modelo+impl_h_crm+impl_h_app)*hora_tecnica", BRL0),
       ("pj_rev", "Revisão humana por mês = mensagens do mês × fração revisada × minutos ÷ 60 × hora do revisor", "=ia_n_msg/meses_ciclo*frac_revisada*min_revisao/60*hora_revisor", BRL0),
       ("pj_extras", "Custos extras por mês = revisão humana + MLOps", "=pj_rev+mlops_mes", BRL0)]
for i, (nm_, rot, f, fmt) in enumerate(PJR):
    put(ws, f"A{rj + 1 + i}", rot, f_base, al=Alignment(wrap_text=True, vertical="center"))
    ws.merge_cells(f"A{rj + 1 + i}:G{rj + 1 + i}")
    ws.row_dimensions[rj + 1 + i].height = 28
    calc(ws[f"H{rj + 1 + i}"], fmt, True).value = f
    nome(nm_, ws, f"H{rj + 1 + i}")
PH0 = rj + 12
NP = 36
cab(ws, PH0 - 1, ["Mês", "Acumulado de 1 ciclo (Base)", "Caixa do mês em regime (sem extras)", "Acumulado sem custos extras", "Acumulado com implantação, revisão e MLOps",
                  "Acumulado de 1 ciclo (Pessimista)", "Caixa do mês, pess. com extras", "Acumulado pess. com implantação, revisão e MLOps", "Pagou? sem extras", "Pagou? com extras", "Pagou? pess."], h=62)
for m in range(1, NP + 1):
    r = PH0 + m - 1
    put(ws, f"A{r}", m, f_base, fmt=N0, al=al_c)
    calc(ws[f"B{r}"], BRL).value = f"=INDEX($L${FX0}:$L${FX1},MIN(A{r},{NM}))"
    calc(ws[f"C{r}"], BRL).value = f"=B{r}/meses_ciclo"
    calc(ws[f"D{r}"], BRL).value = f"=C{r}" + (f"+D{r - 1}" if m > 1 else "")
    calc(ws[f"E{r}"], BRL).value = (f"=-pj_impl+C{r}-pj_extras" if m == 1 else f"=E{r - 1}+C{r}-pj_extras")
    calc(ws[f"F{r}"], BRL).value = f"=INDEX($J${FX0}:$J${FX1},MIN(A{r},{NM}))"
    calc(ws[f"G{r}"], BRL).value = f"=F{r}/meses_ciclo-pj_extras"
    calc(ws[f"H{r}"], BRL).value = (f"=-pj_impl+G{r}" if m == 1 else f"=H{r - 1}+G{r}")
    calc(ws[f"I{r}"], SENT).value = f"=IF(D{r}>=-tol_payback,A{r},99)"
    calc(ws[f"J{r}"], SENT).value = f"=IF(E{r}>=-tol_payback,A{r},99)"
    calc(ws[f"K{r}"], SENT).value = f"=IF(H{r}>=-tol_payback,A{r},99)"
PH1 = PH0 + NP - 1
RR = rj + 5
cab(ws, RR - 1, ["", "", "", "", "", "", "", "Sem custos extras", "Com implantação, revisão e MLOps", "Pessimista com custos"], h=34)
for i, (rot, f_s, f_c, f_p, fmt) in enumerate([
        ("Payback do projeto (meses; '> 36' = não se paga em 36 meses; ver o acumulado de 12 meses abaixo)", f'=IF(MIN(I{PH0}:I{PH1})=99,"> 36",MIN(I{PH0}:I{PH1}))', f'=IF(MIN(J{PH0}:J{PH1})=99,"> 36",MIN(J{PH0}:J{PH1}))',
         f'=IF(MIN(K{PH0}:K{PH1})=99,"> 36",MIN(K{PH0}:K{PH1}))', N0),
        ("Caixa acumulado em 12 meses", f"=D{PH0 + 11}", f"=E{PH0 + 11}", f"=H{PH0 + 11}", BRL0),
        ("Caixa mensal em regime (estado estacionário)", f"=C{PH1}", f"=C{PH1}-pj_extras", f"=G{PH1}", BRL0)]):
    put(ws, f"A{RR + i}", rot, f_bold, al=Alignment(wrap_text=True, vertical="center"))
    ws.merge_cells(f"A{RR + i}:G{RR + i}")
    for col, f, sfx in (("H", f_s, "sem"), ("I", f_c, "com"), ("J", f_p, "pess")):
        calc(ws[f"{col}{RR + i}"], fmt, True).value = f
        nome(f"pj_{('pay', 'a12', 'cx')[i]}_{sfx}", ws, f"{col}{RR + i}")
put(ws, f"A{RR + 3}", "Sem implantação o projeto se paga no 1º mês; com implantação, revisão humana e MLOps [H] o payback é o do KPI 'Payback do projeto'. No pessimista o caixa em regime mal cobre a revisão e o MLOps: o projeto não se paga em 12 meses (acumulado acima) nem em 36.", f_note)
ws.merge_cells(f"A{RR + 3}:O{RR + 3}")
ws.freeze_panes = f"B{FX0}"
imprimir(ws, "6:6")

# ======================================================================================================================
# CENÁRIOS E SENSIBILIDADE
# ======================================================================================================================
ws = ws_cn
titulo(ws, "Cenários e sensibilidade", "Três cenários mudam SÓ a reversão (uplifts no IC95% da campanha); custos e decisão ficam no Base. "
       "Tornado e case v2 sempre centrados no Base (independem do seletor). Tudo por ciclo de 60 dias, salvo o mês em regime.", 12)
larguras(ws, {"A": 56, "B": 15, "C": 15, "D": 15, "E": 15, "F": 15, "G": 15, "H": 15, "I": 15, "J": 15, "K": 16, "L": 14, "M": 14, "N": 14})
r = 5
secao(ws, r, "1 · Três cenários de reversão", 12)
cab(ws, r + 1, ["", "Pessimista", "Base", "Otimista"], h=22)
CN0 = r + 2
SPLB = {b: f'SUMIFS(b_spl,b_bloco,"{b}")' for b in ("D1", "C1", "D2", "R4")}
SPB = {b: f'SUMIFS(b_p,b_bloco,"{b}")' for b in ("D1", "C1", "D2")}
NR4A = 'SUMIFS(b_n,b_bloco,"R4",b_plano,"anual")'
NR4M = 'SUMIFS(b_n,b_bloco,"R4",b_plano,"mensal")'
SPLR4A = 'SUMIFS(b_spl,b_bloco,"R4",b_plano,"anual")'
SPLR4M = 'SUMIFS(b_spl,b_bloco,"R4",b_plano,"mensal")'
cen_linhas = [
    ("ef_d", "Efeito do desafio no mensal (tratado − controle)", lambda s: f"=INDEX(ef_md_3,{s})", PP2),
    ("ef_c", "Efeito do cupom no mensal (= desafio + extra)", lambda s: f"=INDEX(ef_md_3,{s})+INDEX(ef_cd_3,{s})", PP2),
    ("ef_a", "Efeito do desafio no anual ativo", lambda s: f"=INDEX(ef_aa_3,{s})", PP2),
    ("ef_r", "Efeito do e-mail de religamento no R ativo (absoluto)", lambda s: f"=INDEX(ef_R_3,{s})", PP2),
    ("u_d", "Uplift relativo · desafio mensal (u_D)", lambda s: f"=INDEX(u_D_3,{s})", PCT1),
    ("u_c", "Uplift relativo · cupom (u_C)", lambda s: f"=INDEX(u_C_3,{s})", PCT1),
    ("u_a", "Uplift relativo · desafio anual ativo (u_A)", lambda s: f"=INDEX(u_A_3,{s})", PCT1),
    ("benef", "Benefício incremental = fator da janela × [φ × (u_D × Σp×LTV D1 + u_C × C1) + φ anual × (u_A × D2 + efeito R × n×LTV R4)]", None, BRL),
    ("caixa", "Custo de caixa do ciclo (e-mail, canais, cupom, IA de 2 meses)", lambda s: "=ciclo_caixa", BRL),
    ("lcx", "Lucro de caixa do ciclo (sem fadiga)", None, BRL),
    ("fad", "Fadiga [H] (custo econômico, não é caixa)", lambda s: "=ciclo_fad", BRL),
    ("custo", "Custo total (caixa + fadiga)", None, BRL),
    ("lucro", "Lucro econômico do ciclo", None, BRL),
    ("lmes", "Lucro econômico por mês em regime (ciclo ÷ 2)", None, BRL),
    ("roi", "ROI = lucro econômico ÷ custo total (caixa + fadiga)", None, X1),
    ("evit", "Saídas evitadas em 60 dias", None, N1),
    ("ret", "Retidos persistentes (× φ do plano)", None, N1),
    ("cpr", "Custo por retido incremental (só caixa ÷ retidos)", None, BRL),
    ("e1", "Aprendizado E1 (ganho extra do cupom que o braço desafio deixa)", None, BRL),
    ("e4", "Aprendizado E4 (custo + fadiga − benefício do e-mail no R)", None, BRL),
    ("alvo", "Lucro-alvo (regime pós-testes)", None, BRL),
    ("pay", "Payback do ciclo (meses; sem implantação/MLOps)", None, N0),
    ("cx12", "Caixa acumulado do ciclo em 12 meses", None, BRL),
]
CNR = {k: CN0 + i for i, (k, *_x) in enumerate(cen_linhas)}
for k, rot, fn, fmt in cen_linhas:
    rr_ = CNR[k]
    put(ws, f"A{rr_}", rot, f_bold if k in ("lucro", "roi") else f_base, al=al_wrap)
    for s, c in enumerate("BCD", start=1):
        if fn:
            f = fn(s)
        elif k == "benef":
            f = (f"=fator_janela*(phi*({c}{CNR['u_d']}*{SPLB['D1']}+{c}{CNR['u_c']}*{SPLB['C1']})"
                 f"+phi_anual*{c}{CNR['u_a']}*{SPLB['D2']}+{c}{CNR['ef_r']}/100*(phi_anual*{SPLR4A}+phi*{SPLR4M}))")
        elif k == "lcx":
            f = f"={c}{CNR['benef']}-{c}{CNR['caixa']}"
        elif k == "custo":
            f = f"={c}{CNR['caixa']}+{c}{CNR['fad']}"
        elif k == "lucro":
            f = f"={c}{CNR['lcx']}-{c}{CNR['fad']}"
        elif k == "lmes":
            f = f"={c}{CNR['lucro']}/meses_ciclo"
        elif k == "roi":
            f = f"=IF({c}{CNR['custo']}>0,{c}{CNR['lucro']}/{c}{CNR['custo']},0)"
        elif k == "evit":
            f = (f"=fator_janela*({c}{CNR['u_d']}*{SPB['D1']}+{c}{CNR['u_c']}*{SPB['C1']}+{c}{CNR['u_a']}*{SPB['D2']}+{c}{CNR['ef_r']}/100*({NR4A}+{NR4M}))")
        elif k == "ret":
            f = (f"=fator_janela*(phi*({c}{CNR['u_d']}*{SPB['D1']}+{c}{CNR['u_c']}*{SPB['C1']})+phi_anual*{c}{CNR['u_a']}*{SPB['D2']}+{c}{CNR['ef_r']}/100*(phi_anual*{NR4A}+phi*{NR4M}))")
        elif k == "cpr":
            f = f"=IF({c}{CNR['ret']}>0,{c}{CNR['caixa']}/{c}{CNR['ret']},0)"
        elif k == "e1":
            f = (f"=fator_janela*({c}{CNR['u_c']}-{c}{CNR['u_d']})*phi*SUMIFS(b_spl,b_bloco,\"D1\",b_acima,\"sim\")"
                 f"-SUMIFS(b_n,b_bloco,\"D1\",b_acima,\"sim\")*resgate*custo_cupom")
        elif k == "e4":
            f = (f"=SUMIFS(b_cemail,b_bloco,\"R4\")+SUMIFS(b_fad,b_bloco,\"R4\")-fator_janela*{c}{CNR['ef_r']}/100*(phi_anual*{SPLR4A}+phi*{SPLR4M})")
        elif k == "alvo":
            f = f"={c}{CNR['lucro']}+{c}{CNR['e1']}+ciclo_e2+ciclo_e3+{c}{CNR['e4']}"
        elif k == "pay":
            f = f"=payback_{('pess', 'base', 'otim')[s - 1]}"
        elif k == "cx12":
            f = f"=caixa12_{('pess', 'base', 'otim')[s - 1]}"
        calc(ws[f"{c}{rr_}"], fmt, k in ("lucro", "roi")).value = f
    ws.row_dimensions[rr_].height = 28 if len(rot) > 60 else 15
for key in ("benef", "lcx", "custo", "lucro", "lmes", "roi", "evit", "ret", "cpr", "alvo", "pay", "cx12"):
    nome(f"cn_{key}", ws, f"B{CNR[key]}:D{CNR[key]}")
r = CNR["cx12"] + 2
secao(ws, r, "Simulação do Python (não recalculada no Excel): quão provável é o lucro positivo", 12)
bt = R["roi_v2"]["bootstrap"]
put(ws, f"A{r + 1}", "P(lucro > 0) · só incerteza do uplift (10.000 sorteios)")
calc(ws[f"B{r + 1}"], PCT2).value = float(bt["so_uplift"]["p_lucro_positivo"])
inp(ws[f"B{r + 1}"])
put(ws, f"A{r + 2}", "P(lucro > 0) · integrado com φ, k, fadiga e resgate (2.000 sorteios)")
calc(ws[f"B{r + 2}"], PCT1).value = float(bt["integrado"]["p_lucro_positivo"])
inp(ws[f"B{r + 2}"])
put(ws, f"A{r + 3}", "IC90 do lucro econômico do ciclo · integrado (inferior, superior)")
calc(ws[f"B{r + 3}"], BRL0).value = float(bt["integrado"]["ic90_brl"][0])
calc(ws[f"C{r + 3}"], BRL0).value = float(bt["integrado"]["ic90_brl"][1])
inp(ws[f"B{r + 3}"])
inp(ws[f"C{r + 3}"])
put(ws, f"D{r + 1}", "Dado: results.json roi_v2.bootstrap (notebook 17)", f_note)
nome("p_lucro_uplift", ws, f"B{r + 1}")
nome("p_lucro_integrado", ws, f"B{r + 2}")
r += 5
# ---- tornado
secao(ws, r, "2 · Tornado: o que mexe no lucro econômico do ciclo (centrado no Base; cada premissa vai ao limite desfavorável e ao favorável)", 14)
r += 1
cab(ws, r, ["Premissa", "Valor desfavorável", "Valor favorável", "Lucro desfavorável", "Lucro favorável", "Δ desfavorável", "Δ favorável", "Amplitude", "Posição"], h=34)
TO0 = r + 1
tor = [x["premissa"] for x in RV["sensibilidade"]]
TO1 = TO0 + len(tor) - 1
TCH = TO1 + 5
TCB = TCH + 1
vdisp = [("=INDEX(phi_3,1)", "=INDEX(phi_3,3)", N2), ("=INDEX(phi_a_3,1)", "=INDEX(phi_a_3,3)", N2), ("=INDEX(ef_md_3,1)", "=INDEX(ef_md_3,3)", PP2),
         ("=INDEX(fadiga_3,1)", "=INDEX(fadiga_3,3)", BRL), ("=INDEX(ef_aa_3,1)", "=INDEX(ef_aa_3,3)", PP2), ("=INDEX(fj_3,1)", "=INDEX(fj_3,3)", N2),
         ("=INDEX(k_3,1)", "=INDEX(k_3,3)", PCT2), ("=INDEX(ef_R_3,1)", "=INDEX(ef_R_3,3)", PP2), ("=INDEX(ef_cd_3,1)", "=INDEX(ef_cd_3,3)", PP2),
         ("=mult_ia*ia_linha", "=ia_calc", BRL), ("=INDEX(mult_3,1)*clique_cupom", "=INDEX(mult_3,3)*clique_cupom", PCT1)]
KW = ["φ do mensal", "φ do anual", "desafio no mensal", "Fadiga", "desafio no anual", "Janela", "Churn", "Religamento", "Δu extra", "Custo de IA", "Resgate"]
ORD = [next(i for i, k in enumerate(KW) if k in nm) for nm in tor]
vdisp = [vdisp[i] for i in ORD]
assert len(vdisp) == len(tor), (len(vdisp), tor)
for i, nm_ in enumerate(tor):
    rr_ = TO0 + i
    lo_r, hi_r = TCH + 2 + 2 * i, TCH + 3 + 2 * i
    put(ws, f"A{rr_}", nm_)
    calc(ws[f"B{rr_}"], vdisp[i][2]).value = vdisp[i][0]
    calc(ws[f"C{rr_}"], vdisp[i][2]).value = vdisp[i][1]
    calc(ws[f"D{rr_}"], BRL).value = f"=N{lo_r}"
    calc(ws[f"E{rr_}"], BRL).value = f"=N{hi_r}"
    calc(ws[f"F{rr_}"], BRL).value = f"=D{rr_}-$N${TCB}"
    calc(ws[f"G{rr_}"], BRL).value = f"=E{rr_}-$N${TCB}"
    calc(ws[f"H{rr_}"], BRL, True).value = f"=ABS(E{rr_}-D{rr_})"
    calc(ws[f"I{rr_}"], N0).value = f"=RANK(H{rr_},$H${TO0}:$H${TO1})"
put(ws, f"A{TO1 + 1}", "Lucro econômico do ciclo no Base (referência)", f_bold)
calc(ws[f"D{TO1 + 1}"], BRL, True).value = f"=N{TCB}"
nome("tornado_base", ws, f"D{TO1 + 1}")
put(ws, f"A{TCH - 1}", "Cálculo do tornado: cada linha refaz o lucro econômico com um vetor de parâmetros (sobrescreve só a premissa testada). "
    "Σp×LTV mensal escala com meses de margem(k); o anual não depende de k.", f_note)
cab(ws, TCH, ["Linha", "φ mensal", "φ anual", "u_D", "u_C", "u_A", "efeito R", "k", "r", "Fadiga", "IA (R$)", "Fator janela", "Ajuste de k", "Lucro econômico"], h=34)
BASEV = ["=phi", "=phi_anual", "=INDEX(u_D_3,2)", "=INDEX(u_C_3,2)", "=INDEX(u_A_3,2)", "=INDEX(ef_R_3,2)", "=k_churn", "=resgate", "=fadiga", "=ia_linha", "=fator_janela"]
FMTV = [N2, N2, PCT1, PCT1, PCT1, PP2, PCT2, PCT1, BRL, BRL, N3]
# colunas do vetor: 0 φ, 1 φa, 2 uD, 3 uC, 4 uA, 5 efR, 6 k, 7 r, 8 fad, 9 IA, 10 fj
OVR = [
    {0: ("=INDEX(phi_3,1)", "=INDEX(phi_3,3)")},
    {1: ("=INDEX(phi_a_3,1)", "=INDEX(phi_a_3,3)")},
    {2: ("=-INDEX(ef_md_3,1)/100/ctl_m", "=-INDEX(ef_md_3,3)/100/ctl_m"), 3: ("=-INDEX(ef_md_3,1)/100/ctl_m+INDEX(du_extra_3,2)", "=-INDEX(ef_md_3,3)/100/ctl_m+INDEX(du_extra_3,2)")},
    {8: ("=INDEX(fadiga_3,1)", "=INDEX(fadiga_3,3)")},
    {4: ("=-INDEX(ef_aa_3,1)/100/ctl_a", "=-INDEX(ef_aa_3,3)/100/ctl_a")},
    {10: ("=INDEX(fj_3,1)", "=INDEX(fj_3,3)")},
    {6: ("=INDEX(k_3,1)", "=INDEX(k_3,3)")},
    {5: ("=INDEX(ef_R_3,1)", "=INDEX(ef_R_3,3)")},
    {3: ("=INDEX(u_D_3,2)-INDEX(ef_cd_3,1)/100/ctl_m", "=INDEX(u_D_3,2)-INDEX(ef_cd_3,3)/100/ctl_m")},
    {9: ("=mult_ia*ia_linha", "=ia_calc")},
    {7: ("=INDEX(mult_3,1)*clique_cupom", "=INDEX(mult_3,3)*clique_cupom")},
]
OVR = [OVR[i] for i in ORD]
assert len(OVR) == len(tor)


def linha_torn(rr_, rot, ov):
    put(ws, f"A{rr_}", rot, f_note)
    for j in range(11):
        col = "BCDEFGHIJKL"[j]
        calc(ws[f"{col}{rr_}"], FMTV[j]).value = ov.get(j, BASEV[j])
    calc(ws[f"M{rr_}"], N4).value = f"=((1-(1-H{rr_})^horizonte)/H{rr_})/meses_mensal"
    calc(ws[f"N{rr_}"], BRL, True).value = (
        f'=L{rr_}*(B{rr_}*(D{rr_}*SUMIFS(b_spl,b_bloco,"D1")+E{rr_}*SUMIFS(b_spl,b_bloco,"C1"))*M{rr_}+C{rr_}*F{rr_}*SUMIFS(b_spl,b_bloco,"D2")+G{rr_}/100*(C{rr_}*SUMIFS(b_spl,b_bloco,"R4",b_plano,"anual")+B{rr_}*M{rr_}*SUMIFS(b_spl,b_bloco,"R4",b_plano,"mensal")))'
        f'-(ciclo_c_email+ciclo_c_wa+ciclo_c_cs)-SUMIFS(b_n,b_bloco,"C1")*I{rr_}*custo_cupom-J{rr_}*(ia_n_ct+ia_n_wa+ia_n_cs)-K{rr_}')


linha_torn(TCB, "Base", {})
for i, nm_ in enumerate(tor):
    for k_, lado in enumerate(("desfavorável", "favorável")):
        ov = {c: v[k_] for c, v in OVR[i].items()}
        linha_torn(TCH + 2 + 2 * i + k_, f"{nm_} · {lado}", ov)
TCF = TCH + 2 + 2 * len(tor)
tc = BarChart()
tc.type = "bar"
tc.grouping = "clustered"
tc.overlap = 100
tc.title = "Tornado: variação do lucro econômico do ciclo frente ao Base (R$)"
tc.height, tc.width = 10.5, 22
tc.add_data(Reference(ws, min_col=6, max_col=7, min_row=TO0 - 1, max_row=TO1), titles_from_data=True)
tc.set_categories(Reference(ws, min_col=1, min_row=TO0, max_row=TO1))
tc.series[0].graphicalProperties.solidFill = RISCO
tc.series[1].graphicalProperties.solidFill = VITAL_S
tc.y_axis.number_format = '#,##0;"−"#,##0'
tc.x_axis.scaling.orientation = "maxMin"
tc.x_axis.tickLblPos = "low"
tc.x_axis.delete = False
tc.y_axis.delete = False
tc.legend.position = "b"
ws.add_chart(tc, f"A{TCF + 1}")
r = TCF + 23
# ---- case v2
secao(ws, r, "3 · Sensibilidade 'case v2' (Aula 7: LTV R$ 287, CAC R$ 142 só onde a fórmula usa) e o t* resultante", 12)
r += 1
cab(ws, r, ["Conta", "Valor", "Leitura"], h=22)
V2 = [
    ("v2_esc", "Escala do LTV = LTV do case v2 ÷ nosso LTV mensal (mix)", "=ltv_v2/ltv_m_mix", N3, "nosso LTV mensal (mix) vem da aba Premissas"),
    ("v2_v", "V do case v2 = φ × LTV v2", "=phi*ltv_v2", BRL, ""),
    ("v2_t", "t* resultante = r × R$ 35,91 ÷ (Δu × V v2)", "=fpcup/(du_b*v2_v)", N3, "compare com t* do Base na aba Cortes"),
    ("v2_tb", "t* do Base", "=tstar", N3, ""),
    ("v2_faixa", "t* v2 dentro da faixa (lucro ≥ 90% do máximo)?", '=IF(AND(v2_t>=faixa_lo,v2_t<=faixa_hi),"SIM","NÃO")', None, "a decisão não muda se SIM"),
    ("v2_pcob", "p* da cobertura P1 no case v2", "=fpcob/(u_d_b*v2_v)", PCT2, ""),
    ("v2_bm", "Benefício mensal do Base (D1 + C1)", f"=fator_janela*phi*(INDEX(u_D_3,2)*{SPLB['D1']}+INDEX(u_C_3,2)*{SPLB['C1']})", BRL, "só a parte que escala com o LTV mensal"),
    ("v2_luc", "Lucro econômico do ciclo no case v2 = lucro Base + (escala − 1) × benefício mensal", f"=C{CNR['lucro']}+(v2_esc-1)*v2_bm", BRL, ""),
    ("v2_cpr", "Custo por retido (Base, só caixa)", f"=C{CNR['cpr']}", BRL, ""),
    ("v2_cac1", "CAC do enunciado", "=cac_brl", BRL, "gatilho do KPI: reter ≥ CAC não vale"),
    ("v2_cac2", "CAC do case v2", "=cac_v2", BRL, ""),
    ("v2_kpi", "Custo por retido abaixo dos dois CAC?", '=IF(AND(v2_cpr<v2_cac1,v2_cpr<v2_cac2),"SIM","NÃO")', None, ""),
    ("v2_fn1", "Perda por FN (Aula 7) · cobertura, com os números do case v2", f"=MAX(0,n_v2*churn_v2*(1-Cortes!H{CT_0})*ltv_v2)", BRL0, "N=27.901 × churn 10,2% × (1 − recall) × R$ 287; ilustrativo"),
    ("v2_fn2", "Perda por FN (Aula 7) · corte no t*, case v2", f"=MAX(0,n_v2*churn_v2*(1-Cortes!H{CT_0 + 5})*ltv_v2)", BRL0, "idem; N e churn do case v2 não se reproduzem com os dados"),
    ("v2_muda", "A decisão muda com o case v2?", '=IF(v2_faixa="SIM","NÃO","SIM")', None, "não reproduz: 27.901 assinantes, churn 10,2%, MRR R$ 113,5 mil, orçamento R$ 600 mil"),
]
for i, (k, rot, f, fmt, leit) in enumerate(V2):
    rr_ = r + 1 + i
    put(ws, f"A{rr_}", rot, f_bold if k in ("v2_t", "v2_muda") else f_base)
    calc(ws[f"B{rr_}"], fmt, k in ("v2_t",)).value = f
    put(ws, f"C{rr_}", leit, f_note)
    nome(k, ws, f"B{rr_}")
ws.freeze_panes = "B5"
imprimir(ws)

# ======================================================================================================================
# KPIs E GATES
# ======================================================================================================================
ws = ws_kp
titulo(ws, "KPIs e gates", "Cada KPI com valor esperado (fórmula viva), meta, gatilho e a regra que dispara a revisão. Os valores seguem o cenário ativo; "
       "meta e gatilho são do Base. Bases declaradas: ROI usa o lucro econômico (com fadiga); custo por retido usa só caixa.", 9)
larguras(ws, {"A": 34, "B": 44, "C": 15, "D": 15, "E": 15, "F": 46, "G": 14, "H": 24, "I": 28, "J": 50})
cab(ws, 5, ["KPI", "Definição", "Valor esperado", "Meta (alvo para escalar)", "Gatilho", "Regra do gatilho (ação)", "Unidade", "Frequência", "Fonte", "Critério da meta"], h=34)
KR = R["roi_v2"]["kpis_regra"]
put(ws, "A4", "Meta = " + KR["meta"] + "; esperado = " + KR["esperado"] + "; gatilho = " + KR["gatilho"].replace("em gatilho_regra", "na coluna 'Regra do gatilho'") + ". As três colunas são distintas.", f_note)
K = R["roi_v2"]["kpis"]
S60 = "(saidas_mes*meses_ciclo)"
KP = [
    ("Uplift da política (vs holdout)", K[0]["definicao"], "=100*fator_janela*(INDEX(u_D_3,cen_idx)*SUMIFS(b_p,b_ct,1,b_plano,\"mensal\")+INDEX(u_A_3,cen_idx)*SUMIFS(b_p,b_ct,1,b_plano,\"anual\"))/ciclo_n_cob",
     "=C{r}", "=100*f_zero*fator_janela*(INDEX(u_D_3,2)*SUMIFS(b_p,b_ct,1,b_plano,\"mensal\")+INDEX(u_A_3,2)*SUMIFS(b_p,b_ct,1,b_plano,\"anual\"))/ciclo_n_cob", K[0]["gatilho_regra"], "p.p.", K[0]["frequencia"], "KPI com poder: holdout 10% (experimentos_v2.holdout)", PP2),
    ("Taxa de retenção em 60 dias dos contatados", K[1]["definicao"], "=1-(ciclo_sem_contato-ciclo_evit)/ciclo_n", "=C{r}", "=1-(ciclo_sem_contato-f_zero*INDEX(cn_evit,2))/ciclo_n",
     K[1]["gatilho_regra"], "fração", K[1]["frequencia"], "P&L do ciclo", PCT1),
    ("Payback do ciclo (sem implantação/MLOps)", K[2]["definicao"], "=payback_sel", "=payback_base", "=payback_pess",
     K[2]["gatilho_regra"], "meses", K[2]["frequencia"], "Fluxo de caixa (caixa, sem fadiga)", N0),
    ("Payback do projeto (com implantação, revisão humana e MLOps)", K[3]["definicao"], "=pj_pay_com", "=C{r}", "=pj_gatilho",
     K[3]["gatilho_regra"], "meses", K[3]["frequencia"], "Fluxo de caixa (bloco do projeto); gatilho [H]", N0),
    ("Custo por retido incremental, só caixa (< CAC)", K[4]["definicao"], "=ciclo_cpr_caixa", "=C{r}", "=cac_brl", K[4]["gatilho_regra"], "R$", K[4]["frequencia"], "P&L do ciclo; CAC do enunciado p.6", BRL0),
    ("Custo por retido incremental, com fadiga [H] (< CAC)", K[5]["definicao"], "=ciclo_cpr_total", "=C{r}", "=cac_brl", K[5]["gatilho_regra"], "R$", K[5]["frequencia"], "P&L do ciclo", BRL0),
    ("Precisão do cupom (topo do mensal acima de t*)", K[6]["definicao"],
     "=SUMIFS(b_p,b_acima,\"sim\",b_ct,1,b_plano,\"mensal\")/SUMIFS(b_n,b_acima,\"sim\",b_ct,1,b_plano,\"mensal\")", "=C{r}", "=prec_be", K[6]["gatilho_regra"], "fração",
     K[6]["frequencia"], "Cortes (precisão canônica: manchete e esperada na carteira)", PCT1),
    ("Resgate do cupom (r)", K[7]["definicao"], "=resgate", "=C{r}", "=INDEX(mult_3,1)*clique_cupom", K[7]["gatilho_regra"], "fração", K[7]["frequencia"], "Premissas", PCT1),
    ("Descadastro por envio (fadiga)", K[8]["definicao"], "n/d [H]", "=desc_meta", "=desc_gat", K[8]["gatilho_regra"], "fração", K[8]["frequencia"], K[8]["fonte"], PCT2),
    ("Mensagens que caem no template seguro", K[9]["definicao"], float(K[9]["valor_esperado"]), "=C{r}", float(K[9]["gatilho"]), K[9]["gatilho_regra"], "fração", K[9]["frequencia"], K[9]["fonte"], PCT1),
    ("Uso do orçamento de CRM (mês em regime)", K[10]["definicao"], "=orc_frac", "=C{r}", "=1", K[10]["gatilho_regra"], "fração", K[10]["frequencia"], "P&L do ciclo (tetos)", PCT1),
    ("% do churn devolvido (mesma janela de 60 dias)", "retidos persistentes de um ciclo ÷ saídas da base em 60 dias (2 × saídas por mês em 2026)", f"=ciclo_retidos/{S60}", "=C{r}",
     f"=INDEX(cn_ret,1)/{S60}", "abaixo do pessimista: a política não devolve nem o piso esperado → rever oferta e canal", "fração", "a cada ciclo", "Premissas 6 (saídas/mês); P&L", PCT1),
    ("% das saídas dos contatados evitadas", "saídas evitadas em 60 dias ÷ saídas esperadas sem contato (cobertura)", "=ciclo_evit/ciclo_sem_contato", "=C{r}", "=INDEX(cn_evit,1)/ciclo_sem_contato",
     "abaixo do pessimista por 2 ciclos → rever", "fração", "a cada ciclo (leitura aos 60 dias)", "P&L do ciclo", PCT1),
    ("% das saídas da base em 60 dias evitadas", "saídas evitadas em 60 dias ÷ saídas da base em 60 dias", f"=ciclo_evit/{S60}", "=C{r}", f"=INDEX(cn_evit,1)/{S60}",
     "abaixo do pessimista por 2 ciclos → rever", "fração", "a cada ciclo", "P&L do ciclo; Premissas 6", PCT1),
]
KP_R = {}
for i, (kpi, defn, v, m, g, regra, un, fq, fo, fmt) in enumerate(KP):
    rr_ = 6 + i
    put(ws, f"A{rr_}", kpi, f_bold, al=al_wrap)
    put(ws, f"B{rr_}", defn, f_base, al=al_wrap)
    if isinstance(v, float):
        ws[f"C{rr_}"].value = v
        inp(ws[f"C{rr_}"], hip=True)
        ws[f"C{rr_}"].number_format = fmt
    else:
        calc(ws[f"C{rr_}"], fmt, True).value = v
    if i < len(K):  # meta do núcleo: alvo para escalar, com critério escrito
        ws[f"D{rr_}"].value = float(K[i]["meta"]) * (100 if i == 0 else 1)   # o uplift (KPI 1) é diferença: p.p.
        inp(ws[f"D{rr_}"], hip=True)
        ws[f"D{rr_}"].number_format = fmt
        put(ws, f"J{rr_}", K[i]["criterio_meta"], f_note, al=al_wrap)
    else:
        calc(ws[f"D{rr_}"], fmt).value = m.replace("{r}", str(rr_))
        put(ws, f"J{rr_}", "valor esperado do Base (KPI de leitura, sem critério de escala)", f_note, al=al_wrap)
    if isinstance(g, float):
        ws[f"E{rr_}"].value = g
        inp(ws[f"E{rr_}"], hip=True)
        ws[f"E{rr_}"].number_format = fmt
    else:
        calc(ws[f"E{rr_}"], fmt).value = g
    if v == "n/d [H]":
        ws[f"C{rr_}"].alignment = al_c
    put(ws, f"F{rr_}", regra, f_base, al=al_wrap)
    put(ws, f"G{rr_}", un, f_note)
    put(ws, f"H{rr_}", fq, f_note, al=al_wrap)
    put(ws, f"I{rr_}", fo, f_note, al=al_wrap)
    ws.row_dimensions[rr_].height = 44
    KP_R[i] = rr_
    nome(f"kpi{i + 1}_esp", ws, f"C{rr_}")
    nome(f"kpi{i + 1}_meta", ws, f"D{rr_}")
    nome(f"kpi{i + 1}_gat", ws, f"E{rr_}")
put(ws, f"A{6 + len(KP)}", "Fração do uplift que zera o lucro do ciclo (Base) = custo total ÷ benefício: base do gatilho do uplift e da retenção", f_note)
calc(ws[f"C{6 + len(KP)}"], PCT1, True).value = "=INDEX(cn_custo,2)/INDEX(cn_benef,2)"
ws.merge_cells(f"A{6 + len(KP)}:B{6 + len(KP)}")
nome("f_zero", ws, f"C{6 + len(KP)}")
SEM_E1 = round(R["experimentos_v2"]["e1"]["semana_conclusao"])
put(ws, f"A{7 + len(KP)}", f'="Leitura do cupom: no Base ele já nasce fora da meta de escala (precisão esperada "&FIXED(kpi7_esp*100,1)&"% < meta "&FIXED(kpi7_meta*100,1)&"%; resgate "&FIXED(kpi8_esp*100,1)&"% > meta "&FIXED(kpi8_meta*100,1)&"%). Por isso o cupom não escala sem prova: segue em teste acima de t* (paga o resgate acima do break-even de "&FIXED(prec_be*100,1)&"%) e o E1 decide na semana {SEM_E1}."', Font(name=FONTE, size=10, bold=True, color=RISCO), al=al_wrap)
ws.merge_cells(f"A{7 + len(KP)}:J{7 + len(KP)}")
ws.row_dimensions[7 + len(KP)].height = 30
r = 6 + len(KP) + 3
secao(ws, r, "Experimentos com poder: ciclos necessários e MDE (teste z bicaudal; α e poder em Premissas 6)", 9)
r += 1
cab(ws, r, ["Teste", "Decisão que o teste libera", "n tratado/ciclo", "n controle/ciclo", "p0 (controle)", "Δ esperado", "Break-even", "MDE 1 ciclo (Excel)", "MDE 1 ciclo (Python)"], h=34)
EX0 = r + 1
EXS = [("E1 · cupom × desafio acima de t*", "e1"), ("E2 · WhatsApp (1.500 seguintes)", "e2"), ("E3 · ligação do CS (topo 300)", "e3"),
       ("E4 · e-mail de religamento no R ativo", "e4"), ("E5 · conteúdo: IA com gancho × template", "e5"),
       ("Holdout 10% · política inteira", "holdout")]
ex_r = {}
EXQ = r + 1 + len(EXS) + 3
cab(ws, EXQ - 1, ["", "", "δ0", "δ1", "δ2", "δ3 (MDE)", "Ciclos p/ detectar Δ (poder 80%)", "Ciclos p/ concluir (gate, Python)", "Gate: adotar se"], h=34)
put(ws, f"A{EXQ - 2}", "Cálculo do MDE: δ = z(α/2) × EP(H0) + z(poder) × EP(H1), iterado 3 vezes a partir de δ0 = (zα/2 + zβ) × √(p0 q0 (1/nt + 1/nc)).", f_note)
for i, (nm_, k) in enumerate(EXS):
    rr_ = EX0 + i
    rq = EXQ + i
    e = R["experimentos_v2"][k]
    gt = next(g for g in R["experimentos_v2"]["gates"] if g["teste"].startswith(nm_.split(" ·")[0]))
    put(ws, f"A{rr_}", nm_, f_bold, al=al_wrap)
    put(ws, f"B{rr_}", gt["decisao"], f_base, al=al_wrap)
    for col, val, fmt in [("C", e["n_t_por_ciclo"], N0), ("D", e["n_c_por_ciclo"], N0), ("E", e["p0"], PCT1), ("F", 100 * e["delta_esperado"], PP2), ("G", 100 * e["break_even_reducao"], PP2)]:
        ws[f"{col}{rr_}"].value = float(val)
        inp(ws[f"{col}{rr_}"])
        ws[f"{col}{rr_}"].number_format = fmt
    calc(ws[f"H{rr_}"], PP2, True).value = f"=F{rq}"
    ws[f"I{rr_}"].value = float(e["mde_pp_1_ciclo"])
    inp(ws[f"I{rr_}"])
    ws[f"I{rr_}"].number_format = PP2
    za, zb = "NORMSINV(1-alfa/2)", "NORMSINV(poder)"
    calc(ws[f"C{rq}"], PP2).value = f"=100*({za}+{zb})*SQRT(E{rr_}*(1-E{rr_})*(1/C{rr_}+1/D{rr_}))"
    for j, (col, prv) in enumerate([("D", "C"), ("E", "D"), ("F", "E")]):
        p1 = f"(E{rr_}-{prv}{rq}/100)"
        pb = f"((C{rr_}*{p1}+D{rr_}*E{rr_})/(C{rr_}+D{rr_}))"
        calc(ws[f"{col}{rq}"], PP2).value = (f"=100*({za}*SQRT({pb}*(1-{pb})*(1/C{rr_}+1/D{rr_}))+{zb}*SQRT({p1}*(1-{p1})/C{rr_}+E{rr_}*(1-E{rr_})/D{rr_}))")
    calc(ws[f"G{rq}"], N0).value = f'=IF(ROUNDUP((F{rq}/F{rr_})^2,0)>max_ciclos,"> "&max_ciclos,ROUNDUP((F{rq}/F{rr_})^2,0))'
    cc_ = e["ciclos_para_concluir"]
    if cc_ is None:
        put(ws, f"H{rq}", "n/d (sem poder)", f_note, al=al_c)
    else:
        ws[f"H{rq}"].value = int(cc_)
        inp(ws[f"H{rq}"])
        ws[f"H{rq}"].number_format = N0
    put(ws, f"I{rq}", gt["adotar_se"], f_note, al=al_wrap)
    put(ws, f"A{rq}", nm_, f_note)
    ws.row_dimensions[rr_].height = 30
    ws.row_dimensions[rq].height = 30
    ex_r[k] = (rr_, rq)
    nome(f"ex_mde_{k}", ws, f"H{rr_}")
    nome(f"ex_ciclos_{k}", ws, f"G{rq}")
put(ws, f"A{EXQ + len(EXS)}", "Gate de decisão: adota se a redução estimada ≥ break-even E o IC80% unilateral exclui dano; abandona se o limite superior do IC80% < break-even; "
    "senão continua (experimentos_v2.convencoes). Ciclos necessários por poder (coluna G) são a régua do Excel; os do gate (coluna H) vêm do notebook 17. "
    "O E4 não tem poder para o break-even com fadiga: serve para descartar efeito grande e medir o descadastro.", f_note, al=al_wrap)
ws.merge_cells(f"A{EXQ + len(EXS)}:I{EXQ + len(EXS)}")
ws.row_dimensions[EXQ + len(EXS)].height = 42
nome("ex_mde_hold", ws, f"H{EX0 + 5}")
# ---- pausa por lesão [H]
PZ = R["politica_v2"]["oferta_pausa_lesao"]
rp = EXQ + len(EXS) + 2
secao(ws, rp, "Opção [H] fora do score e do ROI até haver teste: pausa de até 60 dias por autoatendimento (motivo declarado pelo cliente; LGPD art. 11, I; o post de lesão não escolhe quem recebe)", 9)
PZR = [("pz_n", "Referência: topo do mensal acima de t* (clientes por ciclo); pausa por autoatendimento, motivo declarado pelo cliente", PZ["n_ciclo_referencia"], N0, True),
       ("pz_p", "Risco médio de saída p̄", PZ["p_medio"], PCT1, True),
       ("pz_custo", "Custo por pausa de quem ficaria (R$)", PZ["custo_por_pausa_de_quem_ficaria_brl"], BRL, True),
       ("pz_v", "Valor de reter V (P1, mix)", "=v_p1", BRL, False),
       ("pz_q", "Retorno de break-even q = (1 − p̄) × custo ÷ (p̄ × V): fração de quem sairia e volta após a pausa", "=(1-pz_p)*pz_custo/(pz_p*pz_v)", PCT1, False)]
for i, (nm_, rot, v, fmt, dado) in enumerate(PZR):
    rr_ = rp + 1 + i
    put(ws, f"A{rr_}", rot, f_bold if nm_ == "pz_q" else f_base, al=al_wrap)
    ws.merge_cells(f"A{rr_}:B{rr_}")
    c = ws[f"C{rr_}"]
    c.value = float(v) if dado else v
    if dado:
        inp(c, hip=True)
    else:
        calc(c, fmt, True)
    c.number_format = fmt
    nome(nm_, ws, f"C{rr_}")
put(ws, f"D{rp + 1}", PZ["status"], f_note, al=al_wrap)
ws.merge_cells(f"D{rp + 1}:I{rp + 5}")
# ---- oferta anual excluída
OA = R["threshold"]["oferta_anual"]
ro = rp + 8
secao(ws, ro, "Oferta do plano anual (1 mês grátis, R$ 25): " + OA["decisao"].upper() + ", sem break-even", 9)
cab(ws, ro + 1, ["Oferta", "Decisão", "Efeito do cupom no anual ativo (p.p.)", "IC95% inferior (p.p.)", "IC95% superior (p.p.)", "Por quê"], h=34)
put(ws, f"A{ro + 2}", OA["oferta"], f_base, al=al_wrap)
put(ws, f"B{ro + 2}", OA["decisao"], f_bold, al=al_c)
for col, v in zip("CDE", [OA["efeito_cupom_anual_ativo_pp"], OA["ic_pp"][0], OA["ic_pp"][1]]):
    ws[f"{col}{ro + 2}"].value = float(v)
    inp(ws[f"{col}{ro + 2}"])
    ws[f"{col}{ro + 2}"].number_format = PP1
put(ws, f"F{ro + 2}", OA["motivo"], f_note, al=al_wrap)
ws.merge_cells(f"F{ro + 2}:I{ro + 2}")
ws.row_dimensions[ro + 2].height = 78
ws.freeze_panes = "B6"
imprimir(ws)

# ======================================================================================================================
# CAPA
# ======================================================================================================================
ws = ws_capa
ws.sheet_view.showGridLines = False
ws.column_dimensions["A"].width = 3
for ci in range(2, 14):
    ws.column_dimensions[L(ci)].width = 17.5
FT = "Bahnschrift SemiBold"
FTC = "Bahnschrift SemiBold Condensed"
FS = "Segoe UI"


def merge(rng, v=None, font=None, fill=None, al=None, border=None, fmt=None):
    ws.merge_cells(rng)
    c = ws[rng.split(":")[0]]
    if v is not None:
        c.value = v
    if font:
        c.font = font
    if al:
        c.alignment = al
    if fmt:
        c.number_format = fmt
    # preenche/borda em todas as células da mesclagem
    for row in ws[rng]:
        for cc in row:
            if fill:
                cc.fill = fill
            if border:
                cc.border = border
    return c


A_L = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
A_R = Alignment(horizontal="right", vertical="center", indent=1)
A_C = Alignment(horizontal="center", vertical="center", wrap_text=True)
f_cap = Font(name=FS, size=9, bold=True, color=VITAL_S)
f_hd = Font(name=FS, size=9, bold=True, color="FFFFFF")
f_tx = Font(name=FS, size=10, color=ASFALTO)
f_nt = Font(name=FS, size=9, color=MUTED)
f_num = Font(name=FT, size=13, color=ASFALTO)
f_hair = Border(bottom=Side(style="thin", color=LINHA))
H = {1: 9, 2: 39, 3: 18, 4: 6, 5: 9, 6: 25.5, 7: 9, 8: 21, 9: 19.5, 10: 42, 11: 21, 12: 9, 13: 21, 14: 19.5}
for k, v in H.items():
    ws.row_dimensions[k].height = v
merge("B2:K2", "Modelo de ROI da Retenção", Font(name=FT, size=26, color=ASFALTO), al=Alignment(vertical="center"))
merge("B3:M3", "Entrega final S10 · trilha de Negócios · Racional Financeiro · unidade: o ciclo de 60 dias por cliente · manchete: o mês em regime (ciclo ÷ 2)", Font(name=FS, size=10, color=MUTED),
      al=Alignment(vertical="center"))
for ci in range(2, 14):
    ws.cell(4, ci).border = Border(bottom=Side(style="thick", color=ASFALTO))
merge("B6:D6", "Cenário (muda só a reversão)", Font(name=FS, size=10, bold=True, color=ASFALTO), al=Alignment(vertical="center"))
sel = merge("E6:F6", "Base", Font(name=FS, size=12, bold=True, color=ASFALTO), fill=fill_sol, al=A_C, border=Border(left=fio, right=fio, top=Side(style="thin", color=ASFALTO), bottom=Side(style="thin", color=ASFALTO)))
nome("cen_nome", ws, "E6")
dv = DataValidation(type="list", formula1='"Pessimista,Base,Otimista"', allow_blank=False, showDropDown=False)
dv.error = "Escolha Pessimista, Base ou Otimista"
dv.prompt = "Escolha o cenário de reversão"
ws.add_data_validation(dv)
dv.add("E6")
merge("G6:M6", '="Posição "&cen_idx&" de 3 · Pessimista e Otimista usam os limites do IC95% da campanha de 10/08; custos e decisão ficam no Base."', f_nt, al=A_L)
merge("B8:M8", "EM REGIME: O MÊS TÍPICO (CICLO DE 60 DIAS ÷ 2, METADE DA CARTEIRA POR MÊS)", f_cap, al=Alignment(vertical="center"))
CARDS = [("B", "D", VITAL, "LUCRO POR MÊS DEPOIS DA EQUIPE", "=reg_lucro-pj_extras", BRL0, '="R$ "&FIXED(reg_lucro/1000,1)&" mil antes da equipe − R$ "&FIXED(pj_extras/1000,1)&" mil de equipe (revisão humana + MLOps) · ROI do ciclo "&FIXED(ciclo_roi,1)&"×"', VITAL_S),
         ("E", "G", SOL, "CUSTO DE CAIXA POR MÊS", "=reg_caixa", BRL0, '=FIXED(orc_frac_esp*100,1)&"% do orçamento de R$ 40 mil (teto, não meta)"', ASFALTO),
         ("H", "J", ASFALTO, "RETIDOS PERSISTENTES POR MÊS", "=reg_retidos", N0, '="de "&FIXED(TRUNC(reg_n),0)&" contatos · custo por retido R$ "&FIXED(ciclo_cpr_caixa,0)&" · CAC R$ "&FIXED(cac_brl,0)', ASFALTO),
         ("K", "M", PULSO, "CHURN DEVOLVIDO", "=kpi12_esp", PCT1, '="das saídas da mesma janela de 60 dias"', ASFALTO)]
for c0, c1, cor, rot, f, fmt, nota, ncor in CARDS:
    top = Border(top=Side(style="medium", color=cor))
    merge(f"{c0}9:{c1}9", rot, f_hd if False else Font(name=FS, size=9, bold=True, color=MUTED), fill=PatternFill("solid", fgColor="FFFFFF"), al=A_L, border=top)
    merge(f"{c0}10:{c1}10", f, Font(name=FTC, size=34, color=ncor), fill=PatternFill("solid", fgColor="FFFFFF"), al=Alignment(horizontal="left", vertical="center", indent=1), fmt=fmt)
    if c0 == "B":
        nome("reg_lucro_liq", ws, "B10")
    merge(f"{c0}11:{c1}11", nota, f_nt, fill=PatternFill("solid", fgColor="FFFFFF"), al=A_L)
merge("B13:M13", "O CICLO DE 60 DIAS DA CARTEIRA INTEIRA, EM 5 LINHAS", f_cap, al=Alignment(vertical="center"))
hd = Border(bottom=Side(style="thin", color=ASFALTO))
for rng, v in [("B14:B14", "#"), ("C14:G14", "PASSO"), ("H14:I14", "VALOR"), ("J14:M14", "COMO SE CALCULA")]:
    if rng.split(":")[0] == rng.split(":")[1]:
        c = ws[rng.split(":")[0]]
        c.value, c.font, c.fill, c.alignment = v, f_hd, fill_head, A_C
    else:
        merge(rng, v, f_hd, fill_head, A_C if "VALOR" not in v else A_R)
LIN5 = [
    ("1", "Contatos no ciclo", "=ciclo_n", N0, "Clientes ativos P1 e P2 acima do break-even de cobertura (p ≥ p*), fora do holdout de 10%, mais o R ativo no teste E4."),
    ("2", "Retidos incrementais (persistentes)", "=ciclo_retidos", N0,
     '="Saídas evitadas em 60 dias ("&FIXED(ciclo_evit,0)&" = Σ uplift × p) × φ do plano ("&FIXED(phi,2)&" mensal, "&FIXED(phi_anual,2)&" anual). Sem contato sairiam "&FIXED(ciclo_sem_contato,0)&"."'),
    ("3", "Receita líquida preservada (12 meses)", "=ciclo_benef", BRL0, "Retidos × valor de reter (φ × LTV, líquido de taxa da loja/cartão e do custo de servir de R$ 4,20). Nunca 100%."),
    ("4", "Custos: ofertas, canais, IA e fadiga", "=-ciclo_custo", BRL0,
     '="Cupom R$ "&FIXED(ciclo_c_cupom,0)&" · e-mail+push R$ "&FIXED(ciclo_c_email,0)&" · WhatsApp R$ "&FIXED(ciclo_c_wa,0)&" · CS R$ "&FIXED(ciclo_c_cs,0)&" · IA 2 meses R$ "&FIXED(ciclo_c_ia,0)&" · fadiga [H], não caixa, R$ "&FIXED(ciclo_fad,0)'),
    ("5", '="Lucro econômico · ROI "&FIXED(ciclo_roi,1)&"× · payback do ciclo "&payback_sel&IF(payback_sel=1," mês"," meses")', "=ciclo_lucro", BRL0,
     "Lucro = receita preservada − custos (caixa + fadiga). ROI = lucro ÷ custo total. Payback = 1º mês com o caixa de um ciclo ≥ 0, sem implantação/MLOps."),
]
for i, (n_, rot, f, fmt, como) in enumerate(LIN5):
    rr_ = 15 + i
    ws.row_dimensions[rr_].height = 30
    last = i == 4
    bd = Border(top=Side(style="medium", color=ASFALTO), bottom=Side(style="medium", color=ASFALTO)) if last else f_hair
    c = ws[f"B{rr_}"]
    c.value, c.font, c.alignment, c.border = n_, Font(name=FT, size=13, color=ASFALTO), A_C, bd
    merge(f"C{rr_}:G{rr_}", rot, Font(name=FS, size=10, bold=last, color=ASFALTO), al=A_L, border=bd)
    merge(f"H{rr_}:I{rr_}", f, Font(name=FT, size=13, color=ASFALTO), fill=fill_sol if last else None, al=A_R, border=bd, fmt=fmt)
    merge(f"J{rr_}:M{rr_}", como, f_nt, al=A_L, border=bd)
ws["H18"].font = Font(name=FT, size=13, color=RISCO)
for k in (20, 29):
    ws.row_dimensions[k].height = 9
merge("B21:H21", "OS TRÊS CENÁRIOS, LADO A LADO (INDEPENDENTES DO SELETOR)", f_cap, al=Alignment(vertical="center"))
merge("I21:M21", "LUCRO ECONÔMICO POR MÊS EM REGIME, ANTES DA EQUIPE (R$)", f_cap, al=Alignment(vertical="center"))
ws.row_dimensions[21].height = 21
ws.row_dimensions[22].height = 19.5
merge("B22:E22", "INDICADOR", f_hd, fill_head, A_L)
for col, v in zip("FGH", ["PESSIMISTA", "BASE", "OTIMISTA"]):
    c = ws[f"{col}22"]
    c.value, c.font, c.fill, c.alignment = v, f_hd, PatternFill("solid", fgColor=VITAL_S if col == "G" else ASFALTO), A_R
CEN = [("Lucro econômico do ciclo", "lucro", BRL0), ("Lucro por mês em regime, antes da equipe", "lmes", BRL0), ("Lucro por mês depois da equipe (revisão + MLOps)", "liq", BRL0), ("ROI do ciclo (lucro econômico ÷ custo com fadiga)", "roi", X1),
       ("Payback do ciclo (meses, sem implantação)", "pay", N0), ("Custo por retido (só caixa)", "cpr", BRL0)]
for i, (rot, key, fmt) in enumerate(CEN):
    rr_ = 23 + i
    ws.row_dimensions[rr_].height = 22.5
    merge(f"B{rr_}:E{rr_}", rot, f_tx, al=A_L, border=f_hair)
    for j, c_ in enumerate("FGH"):
        c = ws[f"{c_}{rr_}"]
        c.value = f"=INDEX(cn_lmes,{j + 1})-pj_extras" if key == "liq" else f"=INDEX(cn_{key},{j + 1})"
        c.font = Font(name=FT, size=13, color=ASFALTO)
        c.number_format = fmt
        c.alignment = A_R
        c.border = f_hair
        c.fill = fill_soft if c_ == "G" else PatternFill(fill_type=None)
bcc = BarChart()
bcc.type = "col"
bcc.height, bcc.width = 4.5, 16
bcc.add_data(Reference(ws_cn, min_col=2, max_col=4, min_row=CNR["lmes"], max_row=CNR["lmes"]), from_rows=True, titles_from_data=False)
bcc.set_categories(Reference(ws_cn, min_col=2, max_col=4, min_row=CN0 - 1, max_row=CN0 - 1))
from openpyxl.chart.series import DataPoint
from openpyxl.chart.label import DataLabelList
for idx, cor in enumerate(["8A939C", VITAL, ASFALTO]):
    pt = DataPoint(idx=idx)
    pt.graphicalProperties.solidFill = cor
    bcc.series[0].dPt.append(pt)
bcc.series[0].dLbls = DataLabelList()
bcc.series[0].dLbls.showVal = True
bcc.series[0].dLbls.showSerName = bcc.series[0].dLbls.showCatName = bcc.series[0].dLbls.showLegendKey = False
bcc.legend = None
bcc.y_axis.delete = False
bcc.x_axis.delete = False
bcc.y_axis.majorGridlines = None
bcc.y_axis.number_format = '#,##0;"−"#,##0'
bcc.y_axis.delete = True
ws.add_chart(bcc, "I22")
# indicadores
I0 = 30
from openpyxl.worksheet.pagebreak import Break
ws.row_breaks.append(Break(id=I0 - 1))   # página 1 = manchete, 5 linhas e cenários; página 2 = indicadores, E daí e guia
merge(f"B{I0}:M{I0}", "INDICADORES-CHAVE DO CICLO", f_cap, al=Alignment(vertical="center"))
ws.row_dimensions[I0].height = 21
ws.row_dimensions[I0 + 1].height = 19.5
merge(f"B{I0 + 1}:G{I0 + 1}", "INDICADOR", f_hd, fill_head, A_L)
merge(f"H{I0 + 1}:I{I0 + 1}", "CENÁRIO ATIVO", f_hd, fill_head, A_R)
merge(f"J{I0 + 1}:K{I0 + 1}", "META / GATILHO", f_hd, fill_head, A_R)
merge(f"L{I0 + 1}:M{I0 + 1}", "LEITURA", f_hd, fill_head, A_L)
IND = [
    ("LTV em risco dos contatados (Σp × LTV, 12 meses)", "=ciclo_ltv_risco", BRL0, "", "receita que sairia sem contato", None),
    ("Retenção em 60 dias dos contatados", "=kpi2_esp", PCT1, "=kpi2_gat", "gatilho: igual ao sem contato", PCT1),
    ("Uplift da política vs holdout", "=kpi1_esp", PP2, "=kpi1_gat", "gatilho: uplift que zera o lucro", PP2),
    ("Custo por retido incremental (só caixa)", "=kpi5_esp", BRL0, "=kpi5_gat", "CAC é o teto", BRL0),
    ("Orçamento: reserva do mês ÷ R$ 40 mil", "=kpi11_esp", PCT1, "=kpi11_gat", "teto, não meta", PCT1),
    ("LTV de manchete (mensal, mix de canais, sem φ) | LTV/CAC", "=ltv_m_mix", BRL0, "=ltv_cac", "por canal: 2,1× a 2,5×", X1),
    ("Custo de reposição: saídas por mês × CAC", "=custo_reposicao", BRL0, "", "924 × R$ 118 por mês", None),
    ("Viés de calibração do score (ciclo anterior)", "=vies_calib", PP1, "=vies_gat", "gatilho: refazer o Platt", '0.0" p.p."'),
    ("Custo de IA por mil mensagens (lote v2)", "=ia_por_mil", BRL, "", "a linha de IA do orçamento é de R$ 500 por mês (premissas)", None),
    ("P(lucro > 0) · incerteza integrada (φ, k, fadiga, resgate)", "=p_lucro_integrado", PCT0, "", "manchete (Python, 2.000 sorteios)", None),
    ("P(lucro > 0) · só a incerteza do uplift", "=p_lucro_uplift", PCT2, "", "2ª leitura: ignora φ e fadiga", None),
]
for i, (rot, f, fmt, g, leit, gfmt) in enumerate(IND):
    rr_ = I0 + 2 + i
    ws.row_dimensions[rr_].height = 22.5
    merge(f"B{rr_}:G{rr_}", rot, f_tx, al=A_L, border=f_hair)
    merge(f"H{rr_}:I{rr_}", f, f_num, al=A_R, border=f_hair, fmt=fmt)
    merge(f"J{rr_}:K{rr_}", g or None, f_num, al=A_R, border=f_hair, fmt=gfmt or "General")
    merge(f"L{rr_}:M{rr_}", leit, f_nt, al=A_L, border=f_hair)
r = I0 + 2 + len(IND) + 1
ws.row_dimensions[r - 1].height = 9
merge(f"B{r}:M{r}", "E DAÍ?", f_cap, al=Alignment(vertical="center"))
ws.row_dimensions[r].height = 21
SEM_G, SEM_H = round(R["experimentos_v2"]["cronograma"][4]["semana"]), round(R["experimentos_v2"]["holdout"]["semana_conclusao"])
EDAI = ['="Em regime, a política rende R$ "&FIXED(reg_lucro_liq/1000,1)&" mil por mês depois da equipe (R$ "&FIXED(reg_lucro/1000,1)&" mil antes − R$ "&FIXED(pj_extras/1000,1)&" mil de revisão humana e MLOps), gastando R$ "&FIXED(reg_caixa/1000,1)&" mil de caixa ("&FIXED(orc_frac_esp*100,1)&"% do orçamento). ROI do ciclo "&FIXED(ciclo_roi,1)&"×; o ciclo se paga em "&payback_sel&IF(payback_sel=1," mês"," meses")&" de caixa; o projeto, com a implantação de R$ "&FIXED(pj_impl/1000,1)&" mil e a equipe, no mês "&pj_pay_com&"."',
        f'="No pessimista, o ciclo ainda fecha (R$ "&FIXED(INDEX(cn_lmes,1)/1000,1)&" mil por mês antes da equipe), mas o projeto não se paga em 12 meses ("&IF(pj_a12_pess<0,"−","")&"R$ "&FIXED(ABS(pj_a12_pess)/1000,1)&" mil) nem em 36: por isso há um gate de segurança na semana {SEM_G} e a leitura de valor do holdout na {SEM_H}."',
        '="Reter um assinante custa R$ "&FIXED(ciclo_cpr_caixa,0)&" de caixa, contra R$ "&FIXED(cac_brl,0)&" para trazer um novo ("&FIXED(cac_brl/ciclo_cpr_caixa,1)&" vezes mais barato); o cupom só vai a quem passa de t* = "&FIXED(t_op,2)&", onde o resgate se paga."',
        '="Tese do score: a regra econômica evita ~R$ "&FIXED(tese_regra/1000,1)&" mil por ciclo (cupom só acima do break-even); o score soma ~R$ "&FIXED(tese_score/1000,1)&" mil ao escolher quem recebe o cupom (IC90 de "&IF(tese_ic_lo<0,"−","")&"R$ "&FIXED(ABS(tese_ic_lo)/1000,1)&" mil a R$ "&FIXED(tese_ic_hi/1000,1)&" mil"&IF(tese_inclui_zero="SIM","; inclui 0","; exclui 0")&") e vale até ~R$ "&FIXED(tese_canal/1000,1)&" mil se o E2 ou o E3 provarem efeito."']
for i, f in enumerate(EDAI):
    rr_ = r + 1 + i
    ws.row_dimensions[rr_].height = 34
    merge(f"B{rr_}:M{rr_}", f, Font(name=FS, size=11, color=ASFALTO), fill=PatternFill("solid", fgColor="FFFFFF"), al=Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1),
          border=Border(left=Side(style="thick", color=SOL)))
r = r + 1 + len(EDAI)
ws.row_dimensions[r].height = 9
r += 1
merge(f"B{r}:M{r}", "INTEGRIDADE DO MODELO", f_cap, al=Alignment(vertical="center"))
ws.row_dimensions[r].height = 21
ws.row_dimensions[r + 1].height = 25.5
merge(f"B{r + 1}:G{r + 1}", '="Checks contra o Python (results.json): "&ck_ok&" de "&ck_total&" OK"&IF(ck_skip>0," ("&ck_skip&" só valem no cenário Base)","")', Font(name=FS, size=10, bold=True, color=ASFALTO), al=A_L)
merge(f"H{r + 1}:I{r + 1}", '=IF(ck_err=0,"TUDO OK","HÁ ERROS: veja Checks")', Font(name=FS, size=10, bold=True, color="0D1B2A"), al=A_C)
ws.conditional_formatting.add(f"H{r + 1}", FormulaRule(formula=['ck_err=0'], fill=PatternFill("solid", bgColor="00C389"), font=Font(color="0D1B2A", bold=True)))
ws.conditional_formatting.add(f"H{r + 1}", FormulaRule(formula=['ck_err>0'], fill=PatternFill("solid", bgColor="FFC7CE"), font=Font(color="9C0006", bold=True)))
merge(f"J{r + 1}:M{r + 1}", '="Tetos (WhatsApp 1.500, CS 300, push 1/sem, R$ 40 mil por mês): "&IF(COUNTIF(tetos_status,"OK")=ROWS(tetos_status),"todos respeitados","ESTOURO: veja o P&L")', f_nt, al=A_L)
r += 3
merge(f"B{r}:M{r}", "GUIA DAS ABAS", f_cap, al=Alignment(vertical="center"))
ws.row_dimensions[r].height = 21
GUIA = [("Premissas", "Cada premissa numa célula nomeada, com valor, unidade, fonte e tipo; LTV definido uma vez."),
        ("Cortes", "Um score, três cortes: break-evens, tabela por corte, perda por falso negativo, t* em fórmula viva, matriz de confusão e tese do score."),
        ("P&L", "P&L do ciclo por público, oferta e canal; custo de IA (tokens + infraestrutura); visão mensal em regime; tetos e orçamento."),
        ("Cenários", "Três cenários só de reversão, tornado (φ, resgate, uplift, janela, fadiga) e sensibilidade 'case v2'."),
        ("Payoff", "Matriz cortes × 27 estados; Maximin, Laplace, Maximax e minimax regret."),
        ("KPIs e gates", "KPIs com meta, gatilho e ação; experimentos (E1 a E5 e holdout) com MDE e ciclos necessários."),
        ("Fluxo de caixa", "Caixa mensal de um ciclo (23 meses, sem fadiga), payback do ciclo e do projeto, gráficos por cenário."),
        ("Checks", "Cada resultado-chave contra o valor do Python (results.json), com tolerância."),
        ("Base", "Dado: grupos da carteira de 30/09 (n e Σp); a conta de cada grupo é fórmula.")]
for i, (a, d_) in enumerate(GUIA):
    rr_ = r + 1 + i
    ws.row_dimensions[rr_].height = 18
    cc = merge(f"B{rr_}:C{rr_}", a, Font(name=FS, size=10, bold=True, color=VITAL_S, underline="single"), al=A_L, border=f_hair)
    cc.hyperlink = Hyperlink(ref=cc.coordinate, location=f"'{a}'!A1", display=a)
    merge(f"D{rr_}:M{rr_}", d_, f_nt, al=A_L, border=f_hair)
r = r + len(GUIA) + 2
merge(f"B{r}:C{r}", "Legenda de cores", Font(name=FS, size=9, bold=True, color=MUTED), al=A_L)
merge(f"D{r}:E{r}", "dado / enunciado", f_in, fill_in, A_C)
merge(f"F{r}:G{r}", "hipótese [H]", f_in, fill_h, A_C)
merge(f"H{r}:I{r}", "fórmula", f_tx, al=A_C)
ws.freeze_panes = "A5"
imprimir(ws, paisagem=True)

# ======================================================================================================================
# CHECKS
# ======================================================================================================================
ws = ws_ck
titulo(ws, "Checks contra o Python", "Cada resultado-chave da planilha (fórmula) contra o valor de outputs/results.json. Tolerância relativa e piso absoluto por linha; "
       "'—' = só vale com o seletor da Capa em Base (o restante vale em qualquer cenário).", 10)
larguras(ws, {"A": 5, "B": 18, "C": 80, "D": 17, "E": 17, "F": 11, "G": 11, "H": 14, "I": 9, "J": 8})
cab(ws, 6, ["#", "Aba", "Resultado", "Excel (fórmula)", "Python (results.json)", "Tol. rel.", "Piso abs.", "Diferença", "Status", "Só Base"], h=30)
CK = []


def ck(aba, desc, f, py, tol=1e-6, ab=0.005, base=False, fmt=BRL):
    CK.append((aba, desc, f, py, tol, ab, base, fmt))


RV, TH, PO, EXP = R["roi_v2"], R["threshold"], R["payoff"], R["experimentos_v2"]
# Premissas / LTV
for i, cn in enumerate(canais):
    ck("Premissas", f"LTV de 12 meses · mensal · {cn}", f"=INDEX(lt_ltv_m,{i + 1})", TH["ltv"]["mensal_por_canal_brl"][cn])
ck("Premissas", "LTV de 12 meses · mensal · mix", "=ltv_m_mix", TH["ltv"]["mensal_mix_brl"])
ck("Premissas", "LTV de 12 meses · anual · mix", "=ltv_a_mix", TH["ltv"]["anual_mix_brl"])
ck("Premissas", "Valor de reter V · P1 mix (φ × LTV)", "=v_m_mix", TH["valor_reter"]["P1_mix_brl"])
ck("Premissas", "Valor de reter V · P2 mix", "=v_a_mix", TH["valor_reter"]["P2_mix_brl"])
ck("Premissas", "Meses de margem esperados do mensal retido", "=meses_mensal", TH["ltv"]["meses_de_margem_mensal"], fmt=N3)
ck("Premissas", "Σ do mix de canal = 100%", "=SUM(mix_vec)", 1.0, fmt=PCT2)
ck("Premissas", "φ do anual · pessimista = φ × 60 ÷ dias até a renovação", "=INDEX(phi_a_3,1)", RV_PHIA["pessimista"], fmt=N3)
ck("Premissas", "Fator da janela · pessimista (51 ÷ 60)", "=INDEX(fj_3,1)", 51 / 60, fmt=N3)
# Cortes
C_ = TH["cobertura"]
CU = TH["cupom"]
ck("Cortes", "p* da cobertura · P1", "=pcob1", C_["p_star_P1"], fmt=PCT2)
ck("Cortes", "p* da cobertura · P2", "=pcob2", C_["p_star_P2"], fmt=PCT2)
ck("Cortes", "Custo do falso positivo na cobertura", "=fpcob", C_["custo_falso_positivo_brl"])
ck("Cortes", "Custo do falso negativo na cobertura · P1", "=fncob1", C_["custo_falso_negativo_P1_brl"])
ck("Cortes", "Custo do falso negativo na cobertura · P2", "=fncob2", C_["custo_falso_negativo_P2_brl"])
ck("Cortes", "Razão FN ÷ FP (P1)", "=razao", C_["razao_fn_fp_P1"], fmt=X1)
ck("Cortes", "Δu extra do cupom (relativo)", "=du_b", CU["du_rel_extra"], fmt=PCT2)
ck("Cortes", "Custo do falso positivo do cupom = r × R$ 35,91", "=fpcup", CU["custo_falso_positivo_brl"])
ck("Cortes", "Ganho extra do acerto do cupom = Δu × V", "=ganho_ac", CU["ganho_extra_acerto_brl"])
ck("Cortes", "t* do cupom pela fórmula", "=tstar", CU["t_star_formula"], fmt=N3)
ck("Cortes", "Corte operacional (t* arredondado)", "=t_op", CU["t_operacional"], fmt=N2)
for i, cn in enumerate(canais):
    ck("Cortes", f"t* por canal · {cn}", f"=INDEX(tstar_canal,{i + 1})", CU["t_star_por_canal"][cn], fmt=N3)
ck("Cortes", "Precisão de break-even do cupom", "=prec_be", CU["precisao_break_even"], fmt=PCT1)
ck("Cortes", "Redução de break-even do E1 (p.p./100)", "=red_be", EXP["e1"]["break_even_reducao"], fmt=PCT2)
ck("Cortes", "t* dentro da faixa de lucro ≥ 90% do máximo", '=IF(tstar_na_faixa="SIM",1,0)', 1.0, ab=0, fmt=N0)
nomes_corte = [TC[i] for i in range(len(TC))]
for i, (cam, rot, t, sa, so, ref) in enumerate(LINHAS_CORTE):
    rr_ = CT_0 + i
    lab = ref["corte"]
    ck("Cortes", f"{lab} · % dos ativos", f"=Cortes!F{rr_}", ref["pct_ativos"], fmt=PCT2)
    ck("Cortes", f"{lab} · perda por FN bruta", f"=Cortes!L{rr_}", ref["perda_fn_bruta_brl"], fmt=BRL0)
    ck("Cortes", f"{lab} · perda por FN líquida", f"=Cortes!M{rr_}", ref["perda_fn_liquida_brl"], fmt=BRL0)
    ck("Cortes", f"{lab} · custo do ciclo", f"=Cortes!N{rr_}", ref["custo_brl"], fmt=BRL0)
    ck("Cortes", f"{lab} · custo dos falsos positivos (aprox.: usa clientes por ciclo; o Python reescala a dobra)", f"=Cortes!O{rr_}", ref["custo_fp_brl"], tol=0.04, fmt=BRL0)
    ck("Cortes", f"{lab} · lucro esperado", f"=Cortes!P{rr_}", ref["lucro_esperado_brl"], fmt=BRL0)
    if ref.get("custo_reserva_100pct_brl") is not None:
        ck("Cortes", f"{lab} · reserva a 100% de resgate", f"=Cortes!Q{rr_}", ref["custo_reserva_100pct_brl"], fmt=BRL0)
for j, k in enumerate(("cs", "whatsapp")):
    ck("Cortes", f"Canal {k} · custo do ciclo", f"=Cortes!N{CAN_R + j}", TC[9 + j]["custo_brl"], fmt=BRL0)
mc = TH["matriz_confusao_t_star"]
for k_, lab in [("vp", "VP"), ("fp", "FP"), ("fn", "FN"), ("vn", "VN")]:
    ck("Cortes", f"Matriz de confusão no t* · {lab} (R$ total)", f"=mc_{k_}_total", mc[k_]["brl_total"], fmt=BRL0)
ck("Cortes", "Matriz de confusão no t* · soma das 4 células (base única)", "=mc_soma", mc["soma_brl"], fmt=BRL0)
ck("KPIs e gates", "Pausa por lesão · retorno de break-even q", "=pz_q", R["politica_v2"]["oferta_pausa_lesao"]["retorno_break_even"], fmt=PCT1)
ck("Cortes", "Percentil do P1 acima de t* (regra de operação)", "=pct_op_p1", CU["percentil_operacao_P1"], fmt=PCT2)
PCV_ = R["politica_v2"]["comparacao"]["carteira"]
ck("Cortes", "Tese · a regra econômica evita (R$/ciclo)", "=tese_regra", -PCV_["ingenua_menos_so_estrato_brl"], fmt=BRL0)
ck("Cortes", "Tese · o score soma (R$/ciclo)", "=tese_score", PCV_["v2_menos_so_estrato_brl"], fmt=BRL0)
# Payoff
M = pd.DataFrame(PO["matriz"])
est_nomes = [e["estado"] for e in PO["estados"]]
for j, t in enumerate(ACOES):
    sub = M[M.corte == t].set_index("estado")["payoff_brl"]
    col = L(5 + j)
    for ei in (1, 4, 13, 16, 25):
        ck("Payoff", f"Payoff · corte {str(t).replace('.', ',')} · {est_nomes[ei]}", f"=Payoff!{col}{EST0 + ei}", float(sub[est_nomes[ei]]), fmt=BRL0)
cr = PO["criterios"]
for j, t in enumerate(ACOES):
    for key, rowoff, lab in [("maximin", 0, "Maximin"), ("laplace", 1, "Laplace"), ("maximax", 2, "Maximax")]:
        ck("Payoff", f"{lab} · valor do corte {str(t).replace('.', ',')}", f"=Payoff!{L(5 + j)}{CRIT0 + rowoff}", cr[key]["valores_por_corte"][str(t)], fmt=BRL0)
    ck("Payoff", f"Minimax regret · máx. arrependimento do corte {str(t).replace('.', ',')}", f"=Payoff!{L(18 + j)}{CRIT0 + 3}", cr["minimax_regret"]["valores_por_corte"][str(t)], fmt=BRL0)
for key, rowoff, nm_ in [("maximin", 0, "Maximin"), ("laplace", 1, "Laplace"), ("maximax", 2, "Maximax"), ("minimax_regret", 3, "Minimax regret")]:
    ck("Payoff", f"{nm_} · corte escolhido (4 cortes)", f"=Payoff!K{CRIT0 + rowoff}", float(cr[key]["escolha"]), fmt=N2)
cs_ = PO["com_sem_cupom"]["escolha"]
for key, rowoff, nm_ in [("maximin", 0, "Maximin"), ("laplace", 1, "Laplace"), ("maximax", 2, "Maximax"), ("minimax_regret", 3, "Minimax regret")]:
    v = cs_[key]
    ck("Payoff", f"{nm_} · escolha com a ação 'sem cupom'", f"=Payoff!M{CRIT0 + rowoff}", v if isinstance(v, str) else float(v), fmt=N2)
# Cenários
for s, nm_ in enumerate(("pessimista", "base", "otimista")):
    cn_ = RV["cenarios"][nm_]
    cl = "BCD"[s]
    for key, py_key, fmt in [("benef", "beneficio_incremental_brl", BRL0), ("custo", "custo_total_brl", BRL0), ("lucro", "lucro_ciclo_brl", BRL0), ("roi", "roi_lucro_sobre_custo_total", X1),
                             ("lcx", "lucro_caixa_ciclo_brl", BRL0), ("lmes", "lucro_mes_regime_brl", BRL0),
                             ("evit", "saidas_evitadas_60d", N1), ("ret", "retidos_persistentes", N1), ("cpr", "custo_por_retido_caixa_brl", BRL), ("alvo", "lucro_alvo_brl", BRL0),
                             ("pay", "payback_ciclo_meses", N0), ("cx12", "caixa_12m_brl", BRL0)]:
        ck("Cenários", f"{nm_.capitalize()} · {py_key}", f"='Cenários'!{cl}{CNR[key]}", cn_[py_key], ab=1e-9 if key == "pay" else 0.005, fmt=fmt)
for i, row in enumerate(RV["sensibilidade"]):
    ck("Cenários", f"Tornado · {row['premissa']} · desfavorável", f"='Cenários'!D{TO0 + i}", row["lucro_baixo_brl"], fmt=BRL0)
    ck("Cenários", f"Tornado · {row['premissa']} · favorável", f"='Cenários'!E{TO0 + i}", row["lucro_alto_brl"], fmt=BRL0)
# a ordem do tornado do Python é por amplitude; a nossa é a mesma, conferida abaixo pelo nome
sv = RV["sensibilidade_v2"]
ck("Cenários", "Case v2 · t* resultante", "=v2_t", sv["t_star_v2"], fmt=N3)
ck("Cenários", "Case v2 · p* da cobertura P1", "=v2_pcob", sv["p_star_cob_P1_v2"], fmt=PCT2)
ck("Cenários", "Case v2 · lucro do ciclo", "=v2_luc", sv["lucro_ciclo_v2_brl"], fmt=BRL0)
ck("Cenários", "Case v2 · perda por FN (Aula 7) no t*", "=v2_fn2", sv["perda_fn_aula7_v2"]["corte_no_t_star_brl"], fmt=BRL0)
ck("Cenários", "Case v2 · perda por FN (Aula 7) na cobertura", "=v2_fn1", sv["perda_fn_aula7_v2"]["cobertura_brl"], fmt=BRL0)
ck("Cenários", "Case v2 · a decisão muda? (0 = não)", '=IF(v2_muda="SIM",1,0)', 1.0 if sv["decisao_muda"] else 0.0, ab=0, fmt=N0)
# P&L (só Base)
O = RV["ciclo"]
for nm_, py, fmt in [("ciclo_n", O["n_contatados"], N0), ("ciclo_benef", O["beneficio_incremental_brl"], BRL), ("ciclo_c_email", O["custos_caixa_brl"]["email_push"], BRL),
                     ("ciclo_c_wa", O["custos_caixa_brl"]["whatsapp"], BRL), ("ciclo_c_cs", O["custos_caixa_brl"]["ligacao_cs"], BRL),
                     ("ciclo_c_cupom", O["custos_caixa_brl"]["cupom"], BRL), ("ciclo_c_ia", O["custos_caixa_brl"]["ia"], BRL), ("ciclo_caixa", O["custo_caixa_total_brl"], BRL),
                     ("ciclo_fad", O["custo_fadiga_brl"], BRL), ("ciclo_custo", O["custo_total_brl"], BRL), ("ciclo_lucro", O["lucro_ciclo_brl"], BRL),
                     ("ciclo_roi", O["roi_lucro_sobre_custo_total"], X1), ("ciclo_sem_contato", O["saidas_sem_contato_60d"], N1), ("ciclo_evit", O["saidas_evitadas_60d"], N1),
                     ("ciclo_retidos", O["retidos_persistentes"], N1), ("ciclo_cpr_caixa", O["custo_por_retido_caixa_brl"], BRL), ("ciclo_cpr_total", O["custo_por_retido_total_brl"], BRL),
                     ("ciclo_e1", O["custo_aprendizado_brl"]["E1_braco_desafio_acima_t"], BRL), ("ciclo_e2", O["custo_aprendizado_brl"]["E2_whatsapp"], BRL),
                     ("ciclo_e3", O["custo_aprendizado_brl"]["E3_ligacao_cs"], BRL), ("ciclo_e4", O["custo_aprendizado_brl"]["E4_religamento_R"], BRL),
                     ("ciclo_lucro_caixa", O["lucro_caixa_ciclo_brl"], BRL), ("ciclo_aprend", O["custo_aprendizado_brl"]["total"], BRL), ("ciclo_alvo", O["lucro_alvo_brl"], BRL),
                     ("ciclo_hold", O["holdout_oportunidade_brl"], BRL)]:
    ck("P&L", f"Ciclo · {nm_}", f"={nm_}", py, base=True, fmt=fmt)
ia = RV["ia"]
for nm_, key in [("ia_n_msg", "n_mensagens"), ("ia_tokens", "tokens_brl"), ("ia_infra", "infraestrutura_brl"), ("ia_calc", "calculado_brl"), ("ia_reserva", "reserva_brl"), ("ia_linha", "total_brl")]:
    ck("P&L", f"IA · {key}", f"={nm_}", ia[key], fmt=N1 if nm_ == "ia_n_msg" else BRL)
sufx = {"nenhum": "", "whatsapp": " + WhatsApp (E2)", "ligacao_cs": " + ligação do CS (E3)"}
LIN = {x["linha"]: x for x in RV["linhas"]}
for i, (b, e, t1, t2) in enumerate(combos):
    nome_py = t1 + sufx[e]
    x = LIN[nome_py]
    rr_ = PL_L0 + i
    ck("P&L", f"{nome_py} · clientes", f"='P&L'!C{rr_}", x["n"], base=True, fmt=N0)
    ck("P&L", f"{nome_py} · benefício", f"='P&L'!D{rr_}", x["beneficio"], base=True)
    ck("P&L", f"{nome_py} · lucro", f"='P&L'!K{rr_}", x["lucro"], base=True)
OR_ = RV["orcamento"]
ck("P&L", "Orçamento (mês em regime) · reservado", "=orc_reservado", OR_["reservado_mes_brl"], base=True)
ck("P&L", "Orçamento (mês em regime) · gasto esperado", "=orc_esperado", OR_["esperado_mes_brl"], base=True)
ck("P&L", "Orçamento (mês em regime) · folga", "=orc_folga", OR_["folga_mes_brl"], base=True)
ck("P&L", "Orçamento (mês em regime) · fração reservada", "=orc_frac", OR_["fracao_reservada_mes"], base=True, fmt=PCT1)
ck("P&L", "Orçamento (mês em regime) · fração esperada", "=orc_frac_esp", OR_["fracao_esperada_mes"], base=True, fmt=PCT1)
RG = RV["regime"]
for nm_, key, fmt in [("reg_benef", "beneficio_mes_brl", BRL), ("reg_caixa", "custo_caixa_mes_brl", BRL), ("reg_fad", "custo_fadiga_mes_brl", BRL), ("reg_lucro_caixa", "lucro_caixa_mes_brl", BRL),
                      ("reg_lucro", "lucro_mes_brl", BRL), ("reg_n", "contatados_mes", N0), ("reg_evit", "saidas_evitadas_mes", N1), ("reg_retidos", "retidos_persistentes_mes", N1)]:
    ck("P&L", f"Regime mensal · {key}", f"={nm_}", RG[key], base=True, fmt=fmt)
D_ = RV["dimensionamento"]
ck("P&L", "% das saídas dos contatados evitadas", "=kpi13_esp", D_["pct_saidas_dos_contatados_evitadas"], base=True, fmt=PCT1)
ck("P&L", "% do churn devolvido (mesma janela de 60 dias)", "=kpi12_esp", D_["pct_churn_devolvido_60d"], base=True, fmt=PCT2)
ck("P&L", "% das saídas da base em 60 dias evitadas", "=kpi14_esp", D_["pct_saidas_evitadas_sobre_saidas_60d"], base=True, fmt=PCT2)
ck("P&L", "Saídas da base em 60 dias", "=saidas_mes*meses_ciclo", D_["saidas_60d_base"], fmt=N1)
# KPIs
for i in range(len(K)):
    esc_ = 100 if i == 0 else 1          # KPI 1 (uplift) em p.p. na planilha
    fk = KP[i][-1]
    kn = K[i]["kpi"].replace("r\u0302", "(r)")
    if K[i]["valor_esperado"] is not None:
        ck("KPIs e gates", f"KPI · {kn} · valor esperado", f"=kpi{i + 1}_esp", esc_ * float(K[i]["valor_esperado"]), base=True, ab=1e-9, fmt=fk)
    ck("KPIs e gates", f"KPI · {kn} · meta", f"=kpi{i + 1}_meta", esc_ * float(K[i]["meta"]), base=True, ab=1e-9, fmt=fk)
    ck("KPIs e gates", f"KPI · {kn} · gatilho", f"=kpi{i + 1}_gat", esc_ * float(K[i]["gatilho"]), base=False, ab=1e-9, tol=(2e-3 if i == 0 else 1e-6), fmt=fk)
PPJ = RV["payback_projeto"]
ck("Capa", "Lucro por mês depois da equipe (revisão humana + MLOps)", "=reg_lucro_liq", RV["lucro_mes_liquido_revisao_mlops_brl"], base=True, fmt=BRL0)
for sfx, key in (("sem", "sem_custos_extras"), ("com", "com_implantacao_revisao_mlops"), ("pess", "pessimista_com_custos")):
    x = PPJ[key]
    ck("Fluxo de caixa", f"Payback do projeto · {key}", f"=pj_pay_{sfx}", x["payback_meses"] if x["payback_meses"] is not None else "> 36", ab=1e-9, fmt=N0)
    ck("Fluxo de caixa", f"Projeto · {key} · acumulado em 12 meses", f"=pj_a12_{sfx}", x["acumulado_12m_brl"], fmt=BRL0)
    ck("Fluxo de caixa", f"Projeto · {key} · caixa mensal em regime", f"=pj_cx_{sfx}", x["caixa_mensal_regime_brl"], fmt=BRL0)
ck("Fluxo de caixa", "Projeto · implantação", "=pj_impl", PPJ["premissas"]["implantacao_brl"], fmt=BRL0)
ck("Fluxo de caixa", "Projeto · revisão humana por mês", "=pj_rev", PPJ["premissas"]["revisao_humana_mes_brl"], fmt=BRL0)
ck("Fluxo de caixa", "Projeto · mensagens por mês em regime", "=ia_n_msg/meses_ciclo", PPJ["premissas"]["mensagens_mes_regime"], fmt=N0)
PRC = R["threshold"]["cupom"]["precisoes"]
ck("Cortes", "Precisão do cupom · manchete (média das 3 dobras)", "=pc_manchete", R["validacao"]["precisao_cupom"]["manchete"], fmt=PCT1)
ck("Cortes", "Precisão do cupom · teste 01/08 controle", "=pc_0108", PRC["teste_01_08_controle"], fmt=PCT1)
ck("Cortes", "Precisão do cupom · esperada na carteira 30/09", "=pc_esperada", PRC["esperada_carteira_30_09"], fmt=PCT1)
ck("Cortes", "Precisão do cupom · break-even", "=pc_be", R["validacao"]["precisao_cupom"]["break_even"], fmt=PCT1)
ck("P&L", "Silêncio (não perturbe) · canônico, fora do holdout", "=silencio_canon", R["politica_v2"]["silencio"]["canonico"], ab=0, fmt=N0)
ck("P&L", "Silêncio · com o holdout", "=silencio_com_hold", R["politica_v2"]["silencio"]["com_holdout"], ab=0, fmt=N0)
CN_ = R["canonicos"]
ck("Premissas", "LTV de manchete (canônico)", "=ltv_m_mix", CN_["ltv"]["manchete_brl"])
ck("Premissas", "LTV/CAC de manchete (canônico)", "=ltv_cac", CN_["ltv"]["ltv_cac"], fmt=X1)
ck("Premissas", "Custo de reposição por mês (canônico)", "=custo_reposicao", CN_["custo_reposicao"]["manchete_brl_mes"], fmt=BRL0)
ck("Premissas", "Viés de calibração (manchete, p.p.)", "=vies_calib", CN_["vies_calibracao"]["manchete_pp"], fmt=N1)
ck("Cortes", "Clientes do cupom por ciclo no t*", f"=Cortes!D{CT_0 + 5}", CU["clientes_ciclo"], ab=0, fmt=N0)
for k_, (rr_, rq) in ex_r.items():
    ck("KPIs e gates", f"MDE de 1 ciclo · {k_} (iteração vs Python exato)", f"=ex_mde_{k_}", EXP[k_]["mde_pp_1_ciclo"], tol=2e-3, ab=1e-4, fmt=PP2)
# fluxo
FL = RV["fluxo_caixa"]
for s, nm_ in enumerate(("pessimista", "base", "otimista")):
    cc, ca = [("I", "J"), ("K", "L"), ("M", "N")][s]
    for m in (1, 2, 3, 7, 12, 13, 23):
        ck("Fluxo de caixa", f"{nm_.capitalize()} · caixa do mês {m}", f"='Fluxo de caixa'!{cc}{FX0 + m - 1}", FL[nm_]["caixa"][m - 1], fmt=BRL)
    ck("Fluxo de caixa", f"{nm_.capitalize()} · caixa acumulado no mês 23", f"='Fluxo de caixa'!{ca}{FX1}", FL[nm_]["acumulado"][-1], fmt=BRL)
ck("Fluxo de caixa", "Payback do ciclo no Base (meses)", "=payback_base", RV["payback_ciclo_meses"], ab=1e-9, fmt=N0)
# consistência interna (valem em qualquer cenário)
ck("Interno", "Lucro do P&L = lucro do cenário ativo (Cenários)", "=ciclo_lucro-INDEX(cn_lucro,cen_idx)", 0.0, ab=0.005)
ck("Interno", "Caixa acumulado em 23 meses = lucro de caixa do ciclo (Fluxo; sem fadiga)", "=caixa23_sel-ciclo_lucro_caixa", 0.0, ab=0.005)
ck("Interno", "Soma das linhas do P&L = lucro do ciclo", f"='P&L'!K{PL_TOT}-ciclo_lucro", 0.0, ab=0.005)
ck("Interno", "Tornado: lucro-base recalculado = lucro do Base (Cenários)", f"=tornado_base-'Cenários'!C{CNR['lucro']}", 0.0, ab=0.005)
ck("Interno", "Mix de canal soma 100%", "=SUM(mix_vec)-1", 0.0, ab=1e-9, fmt=N4)
ck("Interno", "Tetos do enunciado respeitados (nº de restrições estouradas)", '=COUNTIF(tetos_status,"ESTOURA")', 0.0, ab=0, fmt=N0)
ck("Interno", "Dados da carteira: Σ n dos grupos = contatados + holdout + quietos", "=SUM(b_n)-ciclo_n-SUMIFS(b_n,b_bloco,\"H1\")-SUMIFS(b_n,b_bloco,\"H2\")-SUMIFS(b_n,b_bloco,\"Q\")", 0.0, ab=0, fmt=N0)

CK0 = 7
for i, (aba, desc, f, py, tol, ab, base, fmt) in enumerate(CK):
    rr_ = CK0 + i
    put(ws, f"A{rr_}", i + 1, f_note, al=al_c)
    put(ws, f"B{rr_}", aba, f_note)
    put(ws, f"C{rr_}", desc, f_base)
    calc(ws[f"D{rr_}"], fmt).value = f
    cpy = ws[f"E{rr_}"]
    cpy.value = py
    inp(cpy)
    cpy.number_format = fmt
    put(ws, f"F{rr_}", tol, f_note, fmt="0.0E+00")
    put(ws, f"G{rr_}", ab, f_note, fmt="0.0E+00")
    if isinstance(py, str):
        calc(ws[f"H{rr_}"]).value = '=IF(D{0}=E{0},"igual","difere")'.format(rr_)
        st = '=IF(J{0}=1,IF(cen_nome<>"Base","—",IF(D{0}=E{0},"OK","ERRO")),IF(D{0}=E{0},"OK","ERRO"))'.format(rr_)
    else:
        calc(ws[f"H{rr_}"], fmt).value = f'=IF(ISNUMBER(D{rr_}),D{rr_}-E{rr_},"erro")'
        core = f'IF(ISNUMBER(D{rr_}),IF(ABS(D{rr_}-E{rr_})<=MAX(F{rr_}*ABS(E{rr_}),G{rr_}),"OK","ERRO"),"ERRO")'
        st = f'=IF(J{rr_}=1,IF(cen_nome<>"Base","—",{core}),{core})'
    c = calc(ws[f"I{rr_}"], None, True)
    c.value = st
    c.alignment = al_c
    put(ws, f"J{rr_}", 1 if base else 0, f_note, al=al_c)
CK1 = CK0 + len(CK) - 1
nome("ck_status", ws, f"I{CK0}:I{CK1}")
put(ws, "C4", "Resultado final", f_bold)
put(ws, "D4", '=ck_ok&" de "&ck_total&" OK"', Font(name=FONTE, size=12, bold=True, color=VITAL_S))
put(ws, "E4", '=IF(ck_err=0,"TUDO OK","ERROS: "&ck_err)', f_bold)
for lab, nm_, f_ in [("OK", "ck_ok", f'=COUNTIF(ck_status,"OK")'), ("ERRO", "ck_err", f'=COUNTIF(ck_status,"ERRO")'),
                     ("Só valem no Base (ignorados fora dele)", "ck_skip", f'=COUNTIF(ck_status,"—")'), ("Total avaliado", "ck_total", "=ck_ok+ck_err")]:
    pass
put(ws, "G4", "OK", f_note)
calc(ws["H4"], N0, True).value = '=COUNTIF(ck_status,"OK")'
nome("ck_ok", ws, "H4")
put(ws, "G5", "ERRO", f_note)
calc(ws["H5"], N0, True).value = '=COUNTIF(ck_status,"ERRO")'
nome("ck_err", ws, "H5")
put(ws, "I4", "Ignorados", f_note)
calc(ws["J4"], N0, True).value = '=COUNTIF(ck_status,"—")'
nome("ck_skip", ws, "J4")
put(ws, "I5", "Total", f_note)
calc(ws["J5"], N0, True).value = "=H4+H5"
nome("ck_total", ws, "J5")
ws.conditional_formatting.add(f"I{CK0}:I{CK1}", CellIsRule(operator="equal", formula=['"OK"'], fill=PatternFill("solid", bgColor="C6EFCE"), font=Font(color="006100", bold=True)))
ws.conditional_formatting.add(f"I{CK0}:I{CK1}", CellIsRule(operator="equal", formula=['"ERRO"'], fill=PatternFill("solid", bgColor="FFC7CE"), font=Font(color="9C0006", bold=True)))
ws.freeze_panes = f"D{CK0}"
imprimir(ws, "6:6")

# ------------------------------------------------------------------------------------------------------ salvar
wb.calculation.fullCalcOnLoad = True
wb.properties.title = "Vitaliza · Modelo de ROI da Retenção (S10)"
wb.properties.creator = "Vitaliza · FP&A"
wb.active = 0
SAIDA.parent.mkdir(parents=True, exist_ok=True)


def _estilizar():
    """Redesign 'Papel e Rota' (editorial claro): Bahnschrift + Segoe UI, folha Névoa, blocos brancos, fios finos, centralização vertical,
    quebra automática de rótulos cortados e alturas, recuo entre número e texto."""
    import math
    BAH, SEG = "Bahnschrift SemiBold", "Segoe UI"
    nevoa = PatternFill("solid", fgColor=NEVOA)
    branco = PatternFill("solid", fgColor="FFFFFF")
    hair = Border(bottom=Side(style="thin", color=LINHA))
    for w in wb.worksheets:
        merged_tl, merged_w = {}, {}
        inner = set()
        for mr in w.merged_cells.ranges:
            tl = (mr.min_row, mr.min_col)
            merged_tl[tl] = mr
            merged_w[tl] = sum((w.column_dimensions[L(ci)].width or 9) for ci in range(mr.min_col, mr.max_col + 1))
            for rr_ in range(mr.min_row, mr.max_row + 1):
                for cc_ in range(mr.min_col, mr.max_col + 1):
                    if (rr_, cc_) != tl:
                        inner.add((rr_, cc_))
        maxr, maxc = w.max_row + 1, w.max_column + 2
        capa = w.title == "Capa"
        for row in w.iter_rows(min_row=1, max_row=maxr, max_col=maxc):
            for c in row:
                v = c.value
                if not capa:
                    # fonte
                    f = c.font
                    if f is not None and f.name == FONTE and v is not None:
                        num = (isinstance(v, (int, float)) and not isinstance(v, bool)) or (isinstance(v, str) and v.startswith("=") and c.number_format not in ("General", "@"))
                        hdr = c.fill is not None and c.fill.fgColor is not None and c.fill.fgColor.rgb in ("00" + ASFALTO, "FF" + ASFALTO) and c.fill.fill_type == "solid"
                        if f.size and f.size >= 18:
                            c.font = Font(name=BAH, size=26, color=ASFALTO)
                        elif hdr:
                            c.font = Font(name=SEG, size=9, bold=True, color="FFFFFF")
                            if isinstance(v, str) and not v.startswith("="):
                                c.value = v.upper()
                        elif f.size == 11 and f.bold and f.color is not None and f.color.rgb in ("00" + VITAL_S, "FF" + VITAL_S):
                            c.font = Font(name=SEG, size=9, bold=True, color=VITAL_S)
                            if isinstance(v, str) and not v.startswith("="):
                                c.value = v.upper()
                        elif num:
                            c.font = Font(name=BAH, size=(f.size or 10) + (1 if (f.size or 10) <= 10 else 0), color=(f.color.rgb if f.color and f.color.type == "rgb" else ASFALTO))
                        else:
                            c.font = Font(name=SEG, size=f.size or 10, bold=f.bold, italic=False, color=(f.color.rgb if f.color and f.color.type == "rgb" else ASFALTO), underline=f.underline)
                    # fundo e bordas
                    b = c.border
                    boxed = b is not None and b.left is not None and b.left.style == "thin" and b.bottom is not None and b.bottom.style == "thin"
                    if boxed:
                        c.border = hair
                    if c.fill is None or c.fill.fill_type is None:
                        c.fill = branco if boxed else nevoa
                # alinhamento vertical central
                a = c.alignment
                ind = a.indent
                c.alignment = Alignment(horizontal=a.horizontal, vertical="center", wrap_text=a.wrap_text, indent=ind)
        if capa:
            continue
        # recuo: texto à direita de número
        for row in w.iter_rows(min_row=1, max_row=w.max_row, min_col=2, max_col=w.max_column):
            for c in row:
                if isinstance(c.value, str) and not c.value.startswith("=") and (c.row, c.column) not in inner:
                    left = w.cell(c.row, c.column - 1).value
                    if left is not None and (isinstance(left, (int, float)) or (isinstance(left, str) and left.startswith("="))):
                        a = c.alignment
                        if a.horizontal in (None, "general", "left"):
                            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=a.wrap_text, indent=1)
        # quebra e altura dos rótulos
        need = {}
        for row in w.iter_rows(min_row=1, max_row=w.max_row, max_col=w.max_column):
            for c in row:
                v = c.value
                if not isinstance(v, str) or v.startswith("=") or (c.row, c.column) in inner:
                    continue
                width = merged_w.get((c.row, c.column), w.column_dimensions[L(c.column)].width or 9)
                rng = merged_tl.get((c.row, c.column))
                right = w.cell(c.row, (rng.max_col if rng else c.column) + 1).value
                size = c.font.size or 10
                est = len(v) * (size / 10.0) * 1.0
                if est > width * 0.98 and (right is not None or rng or c.alignment.wrap_text):
                    a = c.alignment
                    c.alignment = Alignment(horizontal=a.horizontal, vertical="center", wrap_text=True, indent=a.indent)
                    lines = math.ceil(est / (width * 0.98))
                    need[c.row] = max(need.get(c.row, 0), lines * (size + 4.2) + 4)
                elif c.alignment.wrap_text:
                    lines = max(1, math.ceil(est / (width * 0.98)))
                    need[c.row] = max(need.get(c.row, 0), lines * (size + 4.2) + 4)
        for rr_, h in need.items():
            cur = w.row_dimensions[rr_].height
            if cur is None or cur < h:
                w.row_dimensions[rr_].height = min(h, 160)


def gerar():
    _estilizar()
    wb.save(SAIDA)
    nform = 0
    for w in wb.worksheets:
        for row in w.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    nform += 1
    print(f"gerado: {SAIDA}  ·  {nform} fórmulas  ·  {len(NOMES)} nomes  ·  {len(CK)} checks")
    return nform


# ------------------------------------------------------------------------------------------------------ validação
def _calcular(caminho: Path) -> dict:
    """Recalcula o arquivo com `formulas` e devolve {(ABA, CÉLULA): valor}."""
    import formulas
    # o cache gravado no arquivo segue o formato pt-BR (milhar com ponto, decimal com vírgula), como o Excel em português
    from formulas.functions import text as _txt, wrap_ufunc
    _fx = formulas.get_functions()
    if not getattr(_txt, "_ptbr", False):
        _orig = _txt.xfixed

        def _fixed_ptbr(*a, **k):
            v = _orig(*a, **k)
            return v.translate(str.maketrans(",.", ".,")) if isinstance(v, str) else v
        _fx["FIXED"] = wrap_ufunc(_fixed_ptbr, input_parser=lambda *a: a, args_parser=lambda *a: a)
        _txt._ptbr = True
    xl = formulas.ExcelModel().loads(str(caminho)).finish()
    sol = xl.calculate()
    out = {}
    for k, v in sol.items():
        if "!" not in k or ":" in k.split("!")[1]:
            continue
        aba, cel = k.split("!")
        aba = aba.split("]")[-1].strip("'").upper()
        try:
            val = v.value[0][0]
        except Exception:
            continue
        out[(aba, cel.upper())] = val
    return out


def _valor_py(v):
    if isinstance(v, (np.floating, np.integer)):
        v = v.item()
    return v


def _injetar_valores(caminho: Path, vals: dict) -> int:
    """Grava no XML os valores calculados (cache) das células com fórmula, para visualizadores que não recalculam."""
    import re
    import zipfile
    from xml.sax.saxutils import escape
    ordem = [w.title.upper() for w in wb.worksheets]
    tmp = caminho.with_suffix(".tmp")
    n = 0
    pad = re.compile(r'<c r="([A-Z]+[0-9]+)"((?: [a-z]+="[^"]*")*)><f>(.*?)</f><v></v></c>', re.S)
    with zipfile.ZipFile(caminho) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", item.filename)
            if m:
                aba = ordem[int(m.group(1)) - 1]
                x = data.decode("utf-8")

                def sub(mm):
                    nonlocal n
                    cel, attrs, f = mm.group(1), mm.group(2), mm.group(3)
                    v = _valor_py(vals.get((aba, cel)))
                    if v is None or (isinstance(v, str) and v.startswith("#")) or str(type(v)).endswith("Empty'>"):
                        return mm.group(0)
                    n += 1
                    if isinstance(v, bool):
                        return f'<c r="{cel}"{attrs} t="b"><f>{f}</f><v>{int(v)}</v></c>'
                    if isinstance(v, (int, float)):
                        return f'<c r="{cel}"{attrs}><f>{f}</f><v>{repr(float(v))}</v></c>'
                    return f'<c r="{cel}"{attrs} t="str"><f>{f}</f><v>{escape(str(v))}</v></c>'

                x = pad.sub(sub, x)
                data = x.encode("utf-8")
            zout.writestr(item, data)
    tmp.replace(caminho)
    return n


def validar():
    import tempfile
    nform = gerar()
    base = _calcular(SAIDA)
    erros = [(k, v) for k, v in base.items() if isinstance(v, str) and v.startswith("#") and len(v) > 1]
    ok, err, skip, tot = (base[("CHECKS", c)] for c in ("H4", "H5", "J4", "J5"))
    print(f"Cenário Base: checks {ok:.0f} OK, {err:.0f} ERRO, {skip:.0f} ignorados, total {tot:.0f}; células com erro de fórmula: {len(erros)}")
    for k, v in erros[:10]:
        print("  erro", k, v)
    for i in range(CK0, CK1 + 1):
        if base.get(("CHECKS", f"I{i}")) == "ERRO":
            print("  ERRO:", base[("CHECKS", f"C{i}")], "| excel", base[("CHECKS", f"D{i}")], "| python", base[("CHECKS", f"E{i}")])
    # outros cenários: P&L tem de bater com o Python do cenário
    for cen, chave in (("Pessimista", "pessimista"), ("Otimista", "otimista")):
        ws_capa[NOMES["cen_nome"].split("!")[1]].value = cen
        tmp = Path(tempfile.gettempdir()) / f"roi_{chave}.xlsx"
        wb.save(tmp)
        v = _calcular(tmp)
        py = RV["cenarios"][chave]
        lp = v[("P&L", NOMES["ciclo_lucro"].split("!")[1])]
        print(f"Cenário {cen}: lucro P&L {lp:,.2f} vs Python {py['lucro_ciclo_brl']:,.2f}; "
              f"checks {v[('CHECKS', 'H4')]:.0f} OK / {v[('CHECKS', 'H5')]:.0f} ERRO / {v[('CHECKS', 'J4')]:.0f} ignorados")
        assert abs(lp - py["lucro_ciclo_brl"]) < 0.01
    ws_capa[NOMES["cen_nome"].split("!")[1]].value = "Base"
    n = _injetar_valores(SAIDA, base)
    print(f"valores calculados gravados no arquivo (cache): {n} células")
    assert err == 0 and not erros
    return ok, tot


if __name__ == "__main__":
    if "--validar" in sys.argv:
        validar()
    else:
        gerar()
