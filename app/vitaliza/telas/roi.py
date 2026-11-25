"""Aba 5 · "Quanto rende?": a conta em cinco linhas, cenários, incerteza, KPIs com meta e gatilho, custo de IA e orçamento."""
import marimo as mo

from vitaliza import glossario as G
from vitaliza.componentes import barra_h, cartao, fonte, grade_kpis, kpi, pergunta, tabela
from vitaliza.formatos import brl, brl_mil, dec, num, pct, pl, usd_brl

SOL, SOL_SUAVE, CUSTO, FADIGA, EQUIPE = "#FFC83D", "#FFE08A", "#C43B15", "#E58A7B", "#8E4A3C"  # dinheiro = Sol; custo = coral (SISTEMA §3)


def _fmt_kpi(v, unidade):
    if v is None:
        return "—"
    if unidade.startswith("fração"):
        return pct(v, 1)
    if unidade == "meses":
        return pl(v, "mês", "meses")
    if unidade == "R$":
        return brl(v, 2)
    return dec(v)


def _equipe(roi):
    """Custo mensal da equipe em regime (revisão humana + MLOps) = lucro antes da equipe − lucro depois da equipe (as duas chaves do Board)."""
    pm = roi["payback_projeto"]["premissas"]
    return pm["revisao_humana_mes_brl"] + pm["mlops_mes_brl"]


def _regime(roi):
    """A conta de um mês em regime (`roi_v2.regime`), até o lucro DEPOIS da equipe (`roi_v2.lucro_mes_liquido_revisao_mlops_brl`, a manchete do Board)."""
    rg = roi.get("regime")
    if not isinstance(rg, dict):
        return ""
    if "lucro_mes_brl" not in rg or "lucro_mes_liquido_revisao_mlops_brl" not in roi:  # outro formato: mostra os campos como vierem
        itens = []
        for k, v in rg.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                txt = brl(v) if "brl" in k else pct(v, 1) if ("pct" in k or "fracao" in k) else dec(v, 1)
                itens.append(f'<div class="vz-kv"><span>{k.replace("_", " ")}</span><b>{txt}</b></div>')
        texto = next((v for k, v in rg.items() if k in ("leitura", "texto", "nota") and isinstance(v, str)), "")
        corpo = f'<div class="vz-reg">{"".join(itens)}</div><p class="vz-lead">{texto}</p>'
        return cartao("A conta de um mês, com a carteira em regime", corpo, "vz-bloco vz-regime", rotulo="Mês em regime: metade da carteira por mês")
    ben, cx, fad, luc = rg["beneficio_mes_brl"], rg["custo_caixa_mes_brl"], rg["custo_fadiga_mes_brl"], rg["lucro_mes_brl"]
    liq, pm = roi["lucro_mes_liquido_revisao_mlops_brl"], roi["payback_projeto"]["premissas"]
    eq = _equipe(roi)
    barras = (barra_h("Receita preservada", ben, ben, brl(ben), SOL_SUAVE, 0.0) + barra_h("Custo de caixa", cx, ben, "− " + brl(cx), CUSTO, 0.15)
              + barra_h("Custo de fadiga [H]", fad, ben, "− " + brl(fad), FADIGA, 0.3)
              + barra_h("Lucro do mês, antes da equipe", luc, ben, brl(luc), SOL_SUAVE, 0.45)
              + barra_h("Equipe: revisão humana e MLOps [H]", eq, ben, "− " + brl(eq), EQUIPE, 0.6)
              + barra_h("<b>Lucro do mês, depois da equipe</b>", liq, ben, brl(liq), SOL, 0.75))
    corpo = (f'<div class="vz-bhs">{barras}</div>'
             f'<p class="vz-lead"><b>A ponte:</b> {brl_mil(luc)} antes da equipe − {brl_mil(eq)}/mês de equipe (revisão humana {brl_mil(pm["revisao_humana_mes_brl"])} + MLOps {brl_mil(pm["mlops_mes_brl"])}) '
             f'= <b>{brl_mil(liq)} por mês</b>. O payback do projeto, no mês {num(roi["payback_projeto"]["com_implantacao_revisao_mlops"]["payback_meses"])}, é o da conta com a implantação '
             f'({brl_mil(pm["implantacao_brl"])}) e a equipe.</p>'
             f'<p class="vz-lead">{num(rg["contatados_mes"])} contatados por mês, {num(rg["saidas_evitadas_mes"])} saídas evitadas e '
             f'{num(rg["retidos_persistentes_mes"])} retidos persistentes; ROI de {dec(rg["roi_lucro_sobre_custo_total"], 1)}× e custo por retido de {brl(rg["custo_por_retido_caixa_brl"], 2)} (antes da equipe). '
             f'{rg["regra"][0].upper() + rg["regra"][1:]}.</p>')
    return cartao("A conta de um mês, com a carteira em regime", corpo, "vz-bloco vz-regime", rotulo="Mês em regime: metade da carteira por mês")


def _conta(ciclo, dim):
    """A conta em cinco linhas; as barras crescem na ordem da conta (o movimento é a ordem do raciocínio)."""
    ben, cx, fad, luc = ciclo["beneficio_incremental_brl"], ciclo["custo_caixa_total_brl"], ciclo["custo_fadiga_brl"], ciclo["lucro_ciclo_brl"]

    def linha(n, grande, texto, extra="", d=0.0):
        return (f'<div class="vz-conta-l" style="--d:{d:.2f}s"><div class="vz-conta-n">{n}</div><div class="vz-conta-g">{grande}</div>'
                f'<div class="vz-conta-t">{texto}{extra}</div></div>')
    barras = (barra_h("Receita preservada", ben, ben, brl(ben), SOL_SUAVE, 1.2) + barra_h("Custo de caixa (e-mail, WhatsApp, ligação, cupom, IA)", cx, ben, "− " + brl(cx), CUSTO, 1.4)
              + barra_h("Custo de fadiga por contato [H]", fad, ben, "− " + brl(fad), FADIGA, 1.6) + barra_h("<b>Lucro do ciclo</b>", luc, ben, brl(luc), SOL, 1.8))
    return (f'<div class="vz-conta">'
            + linha(1, num(ciclo["n_contatados"]), "assinantes contatados no ciclo de 60 dias (desafio, cupom, testes de canal e religamento do R)", d=0.0)
            + linha(2, f'{num(ciclo["saidas_evitadas_60d"])}<small> de {num(ciclo["saidas_sem_contato_60d"])}</small>',
                    f'saídas evitadas: das que aconteceriam sem contato, o desafio e o cupom seguram {pct(dim["pct_saidas_dos_contatados_evitadas"], 0)} (uplift medido em agosto)', d=0.2)
            + linha(3, num(ciclo["retidos_persistentes"]), "retidos de forma persistente (só parte do efeito de 51 dias vira retenção real: persistência φ [H])", d=0.4)
            + linha(4, brl_mil(ben), "de receita preservada em 12 meses, líquida da taxa do canal e do custo de servir", d=0.6)
            + linha(5, brl_mil(luc), f'de lucro do ciclo de 60 dias, depois de {brl_mil(cx)} de caixa e {brl_mil(fad)} de fadiga: ROI de {dec(ciclo["roi_lucro_sobre_custo_total"], 1)}× sobre o custo total', d=0.8)
            + f'</div><div class="vz-bhs conta-b">{barras}</div>')


def _cenarios(roi):
    cards = []
    for k, nome in (("pessimista", "Pessimista"), ("base", "Base"), ("otimista", "Otimista")):
        c = roi["cenarios"][k]
        up = c["uplifts"]["uplift_mensal_desafio"]
        cards.append(f'<div class="vz-cen {"base" if k == "base" else ""}"><div class="vz-lbl">{nome}</div><div class="vz-cen-n">{brl_mil(c["lucro_ciclo_brl"])}</div>'
                     f'<div class="vz-k-s">lucro do ciclo · ROI {dec(c["roi_lucro_sobre_custo_total"], 1)}× · payback {pl(c["payback_ciclo_meses"], "mês", "meses")}</div>'
                     f'<div class="vz-kv"><span>Saídas evitadas</span><b>{num(c["saidas_evitadas_60d"])}</b></div><div class="vz-kv"><span>Retidos</span><b>{num(c["retidos_persistentes"])}</b></div>'
                     f'<div class="vz-kv"><span>Custo por retido</span><b>{brl(c["custo_por_retido_caixa_brl"], 2)}</b></div>'
                     f'<div class="vz-kv"><span>Caixa em 12 meses</span><b>{brl_mil(c["caixa_12m_brl"])}</b></div>'
                     f'<div class="vz-kv"><span>Reversão (mensal)</span><b>{dec(-up * 100, 1)} p.p.</b></div></div>')
    return (f'<div class="vz-cens">{"".join(cards)}</div><p class="vz-lead">Os três cenários mudam <b>só a reversão</b> (o uplift de agosto no IC de 95%): decisão, custos e premissas ficam fixos.</p>')


def _incerteza(roi):
    """P(lucro > 0): a manchete é a da incerteza INTEGRADA (premissas [H] sorteadas); a de só o uplift vem como segunda leitura, rotulada."""
    b = roi["bootstrap"]
    return (f'<div class="vz-dois"><div><div class="vz-lbl">Chance de lucro positivo no ciclo · premissas [H] também sorteadas</div><div class="vz-cen-n">{pct(b["integrado"]["p_lucro_positivo"], 0)}</div>'
            f'<div class="vz-k-s">lucro de {brl_mil(b["integrado"]["ic90_brl"][0])} a {brl_mil(b["integrado"]["ic90_brl"][1])} (IC90). É a leitura de referência.</div></div>'
            f'<div><div class="vz-lbl">Segunda leitura · só a incerteza do uplift</div><div class="vz-cen-n">{pct(b["so_uplift"]["p_lucro_positivo"], 2)}</div>'
            f'<div class="vz-k-s">com as premissas fixas no cenário base · lucro de {brl_mil(b["so_uplift"]["ic90_brl"][0])} a {brl_mil(b["so_uplift"]["ic90_brl"][1])} (IC90)</div></div></div>'
            f'<p class="vz-lead">A premissa mais frágil é a persistência φ: se o efeito não se mantém, o lucro cai muito. Por isso o holdout de 10% e o gatilho da semana 10.</p>')


def _tornado(roi):
    s = sorted(roi["sensibilidade"], key=lambda x: -x["amplitude_brl"])
    mx = s[0]["amplitude_brl"]
    return '<div class="vz-bhs">' + "".join(barra_h(x["premissa"], x["amplitude_brl"], mx, f'{brl_mil(x["lucro_baixo_brl"])} a {brl_mil(x["lucro_alto_brl"])}', "#3A5BD9", 0.08 * i)
                                           for i, x in enumerate(s)) + "</div>"


def _origem(P):
    cm = P["comparacao"]["carteira"]
    return (f'<div class="vz-dois"><div><div class="vz-lbl">A regra econômica evita</div><div class="vz-cen-n">{brl_mil(-cm["ingenua_menos_so_estrato_brl"])}</div>'
            f'<div class="vz-k-s">por ciclo que o cupom para todo o mensal destruiria; só vai acima do corte e como teste</div></div>'
            f'<div><div class="vz-lbl">O score soma</div><div class="vz-cen-n">{brl_mil(cm["v2_menos_so_estrato_brl"])}</div>'
            f'<div class="vz-k-s">ao escolher quem recebe o cupom (IC90 {brl_mil(cm["ic90"]["v2_menos_so_estrato"][0])} a {brl_mil(cm["ic90"]["v2_menos_so_estrato"][1])}: ainda não se distingue de zero)</div></div></div>')


def vista(D):
    R = D.R
    roi, P = R["roi_v2"], R["politica_v2"]
    ciclo, dim, orc, ia = roi["ciclo"], roi["dimensionamento"], roi["orcamento"], roi["ia"]
    rg = roi.get("regime") or {}
    pp = roi["payback_projeto"]
    cus = R["genai"]["custo"]
    liq = roi.get("lucro_mes_liquido_revisao_mlops_brl")
    pes = pp["pessimista_com_custos"]
    kp = grade_kpis(
        kpi("Lucro por mês, em regime", brl_mil(liq),
            f'depois da equipe: {brl_mil(rg["lucro_mes_brl"])} antes da equipe − {brl_mil(_equipe(roi))}/mês de revisão humana e MLOps [H]. Cenário base; o ciclo de 60 dias rende {brl_mil(ciclo["lucro_ciclo_brl"])}', True)
        if liq is not None and "lucro_mes_brl" in rg
        else kpi("Lucro do ciclo de 60 dias", brl_mil(ciclo["lucro_ciclo_brl"]), f'depois de {brl_mil(ciclo["custo_total_brl"])} de custo total', True),
        kpi("ROI", f'{dec(ciclo["roi_lucro_sobre_custo_total"], 1)}×', "lucro ÷ custo total (caixa + IA + fadiga), uma base só"),
        kpi("Payback do projeto", pl(pp["com_implantacao_revisao_mlops"]["payback_meses"], "mês", "meses") if pp["com_implantacao_revisao_mlops"]["payback_meses"] else "não se paga",
            f'com a implantação ({brl_mil(pp["premissas"]["implantacao_brl"])}) e a equipe; sem esses custos, {pl(pp["sem_custos_extras"]["payback_meses"], "mês", "meses")}. '
            + (f'No pessimista, o projeto não se paga em 12 meses ({brl_mil(pes["acumulado_12m_brl"])}) nem em 36' if pes["payback_meses"] is None else
               f'No pessimista, {pl(pes["payback_meses"], "mês", "meses")}')),
        kpi("Custo por retido", brl(ciclo["custo_por_retido_caixa_brl"], 2), f'só caixa; com a fadiga, {brl(ciclo["custo_por_retido_total_brl"], 2)}. O CAC é {brl(next(k["gatilho"] for k in roi["kpis"] if k["kpi"].startswith("Custo por retido")))}: reter custa uma fração de adquirir'))
    kr = roi.get("kpis_regra") or {}
    def _meta(x):  # a meta para escalar, com o critério na dica
        v = _fmt_kpi(x["meta"], x["unidade"])
        c = x.get("criterio_meta")
        return f'<abbr class="vz-ab" title="{c}">{v}</abbr>' if c else v
    linhas = [[G.humanizar(x["kpi"]), _fmt_kpi(x["valor_esperado"], x["unidade"]), _meta(x), _fmt_kpi(x["gatilho"], x["unidade"]), x["frequencia"], G.humanizar(x["gatilho_regra"])] for x in roi["kpis"]]
    tab = tabela(["KPI", "Esperado", "Meta para escalar", "Gatilho", "Quando se lê", "O que fazer se cruzar o gatilho"], linhas, ["", "num", "num", "num", "", ""]).replace('class="vz-t"', 'class="vz-t compacta"')
    legenda_kpi = (f'<p class="vz-lead"><b>Esperado</b>: {kr.get("esperado", "valor do cenário base")}. <b>Meta</b>: {kr.get("meta", "alvo para escalar")} (o critério de cada linha está na dica, passe o mouse). '
                   f'<b>Gatilho</b>: {kr.get("gatilho", "valor que dispara a ação").replace("escrita em gatilho_regra", "escrita na última coluna")}.</p>')
    g2 = R.get("genai_v2")
    cambio = cus["cambio"]
    from vitaliza.genai import TETO_DIA_USD
    teto_dia = usd_brl(TETO_DIA_USD, cambio)
    reserva = (f'<div><div class="vz-lbl">Reserva de IA por mês</div><div class="vz-cen-n">{brl(ia["total_brl"] / ia["meses"])}</div>'
               f'<div class="vz-k-s">por ciclo de {num(ia["meses"])} meses: calculado {brl(ia["calculado_brl"])} (tokens {brl(ia["tokens_brl"], 2)} + infraestrutura {brl(ia["infraestrutura_brl"], 2)}) + folga {brl(ia["reserva_brl"])}</div></div>')
    if g2:  # custo medido na pré-geração v2 (mensagens reais) projetado para as mensagens de um ciclo
        por_ciclo = ia["n_mensagens"] / 1000 * g2["custo_por_mil_brl"]
        medido = (f'<div><div class="vz-lbl">Medido: custo por mil mensagens</div><div class="vz-cen-n">{brl(g2["custo_por_mil_brl"], 2)}</div>'
                  f'<div class="vz-k-s">(US$ {dec(g2["custo_por_mil_usd"], 2)}) · {num(g2["n_mensagens"])} mensagens reais, {usd_brl(g2["custo_total_usd"], cambio)} no total: texto com {g2["modelo_texto"].split("/")[-1]} e verificação com '
                  f'{g2["verificador"].split(" (")[0].split("/")[-1]}; {pct(g2["aprovacao_1a"], 0)} aprovadas na 1ª tentativa.</div></div>'
                  f'<div><div class="vz-lbl">Todas as mensagens de um ciclo</div><div class="vz-cen-n">{brl(por_ciclo)}</div>'
                  f'<div class="vz-k-s">{num(ia["n_mensagens"])} mensagens × custo medido: {pct(por_ciclo / ia["total_brl"], 0)} da reserva de IA de {brl(ia["total_brl"])} por ciclo.</div></div>')
        nota = (f'<p class="vz-lead">O verificador de culpa e voz foi o Gemini Flash Lite (o Jev não entrou nesta rodada); o custo dele está incluído acima. O tom foi sorteado entre as variantes da persona. '
                f'Fora do escopo da pré-geração ({pct(g2["taxa_template"], 1)} caiu no texto-padrão), o cliente vê o modelo de mensagem do segmento. '
                f'A geração ao vivo no app tem teto de {teto_dia} por dia. Câmbio de {brl(cambio, 2)} por dólar.</p>')
    else:  # sem a pré-geração v2: usa o custo da rodada anterior (genai.custo)
        medido = (f'<div><div class="vz-lbl">Por mil mensagens ({cus["modelo"].split("/")[-1]})</div><div class="vz-cen-n">{brl(cus["por_mil_brl"], 2)}</div>'
                  f'<div class="vz-k-s">custo da pré-geração anterior; a geração ao vivo no app tem teto de {teto_dia} por dia</div></div>')
        nota = ""
    w = min(orc["reservado_mes_brl"] / orc["orcamento_mes_brl"], 1) * 100 if orc["orcamento_mes_brl"] else 100
    orcamento = (f'<div><div class="vz-lbl">Orçamento do mês</div><div class="vz-cen-n">{brl(orc["reservado_mes_brl"])}<small class="vz-de"> de {brl(orc["orcamento_mes_brl"])}</small></div>'
                 f'<div class="vz-bar"><div style="--w:{w:.1f}%;background:{SOL}"></div></div>'
                 f'<div class="vz-k-s">reserva em regime com resgate de 100%; esperado {brl(orc["esperado_mes_brl"])}</div></div>')
    ia_html = f'<div class="vz-dois vz-quatro">{reserva}{medido}{orcamento}</div>{nota}'
    return mo.vstack([
        mo.Html(pergunta(5, "Quanto rende?", "A conta fecha em cinco linhas e em três cenários, com meta e gatilho para cada indicador. Número que ainda é hipótese vem marcado [H].")),
        mo.Html(kp + _regime(roi)
                + cartao("A conta de um ciclo, em cinco linhas", _conta(ciclo, dim), "vz-bloco", rotulo=f'De {num(ciclo["n_contatados"])} contatados ao lucro do ciclo de 60 dias')
                + cartao("De onde vem o ganho", _origem(P), "vz-bloco", rotulo="Regra econômica × score")
                + cartao("Três cenários, só a reversão muda", _cenarios(roi), "vz-bloco", rotulo="Cenários")
                + cartao("Quanta incerteza cabe nessa conta", _incerteza(roi) + f'<div class="vz-lbl" style="margin-top:14px">O que mais move o lucro (premissa de baixo a alto)</div>{_tornado(roi)}',
                         "vz-bloco", rotulo="Incerteza e sensibilidade")
                + cartao("KPIs com meta e gatilho", legenda_kpi + f'<div class="vz-scroll">{tab}</div>', "vz-bloco", rotulo="Como acompanhar")
                + cartao("Custo de IA e orçamento", ia_html, "vz-bloco", rotulo="Quanto custa o texto e o teto de gasto")
                + fonte("Fonte: roi_v2.*, politica_v2.comparacao e genai.custo (notebook 17; docs/contrato_numeros_s10.md). Ciclo de 60 dias = a carteira inteira contatada uma vez, desfecho em 60 dias, valor em 12 meses; regime mensal = ciclo ÷ 2. "
                        "Ciclos seguidos não se somam [H]. [H] = hipótese declarada.")),
    ], gap=1.0)
