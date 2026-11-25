"""Aba 5 · "Quanto rende?": a conta em cinco linhas, cenários, incerteza, KPIs com meta e gatilho, custo de IA e orçamento."""
import marimo as mo

from vitaliza.componentes import barra_h, cartao, chip, fonte, grade_kpis, kpi, medidor, pergunta, tabela
from vitaliza.formatos import brl, brl_mil, dec, num
from vitaliza.formatos import pct as _pct


def pct(v, c=1):
    """Fração em %; acima de 99,95% mostra '> 99,9%' (nunca arredonda uma probabilidade para 100%)."""
    return "> 99,9%" if v >= 0.9995 and c <= 1 else _pct(v, c)


def _fmt_kpi(v, unidade):
    if v is None:
        return "—"
    if unidade.startswith("fração"):
        return pct(v, 1)
    if unidade == "meses":
        return f"{num(v)} meses"
    if unidade == "R$":
        return brl(v, 2)
    return dec(v)


def _regime(roi):
    """Manchete mensal em regime (`roi_v2.regime`): a conta de um mês com a carteira em ciclos de 60 dias. Se a chave vier com outro
    formato, mostra os campos numéricos como estiverem (formatados pelo nome)."""
    rg = roi.get("regime")
    if not isinstance(rg, dict):
        return ""
    if "lucro_mes_brl" in rg:
        ben, cx, fad, luc = rg["beneficio_mes_brl"], rg["custo_caixa_mes_brl"], rg["custo_fadiga_mes_brl"], rg["lucro_mes_brl"]
        barras = (barra_h("Receita preservada", ben, ben, brl(ben), "#3A5BD9", 0.0) + barra_h("Custo de caixa", cx, ben, "− " + brl(cx), "#C43B15", 0.2)
                  + barra_h("Custo de fadiga [H]", fad, ben, "− " + brl(fad), "#E58A7B", 0.4) + barra_h("Lucro do mês", luc, ben, brl(luc), "#00876A", 0.6))
        corpo = (f'<div class="vz-bhs">{barras}</div><p class="vz-lead">{num(rg["contatados_mes"])} contatados por mês, {num(rg["saidas_evitadas_mes"])} saídas evitadas e '
                 f'{num(rg["retidos_persistentes_mes"])} retidos persistentes; ROI de {dec(rg["roi_lucro_sobre_custo_total"], 1)}× e custo por retido de {brl(rg["custo_por_retido_caixa_brl"], 2)}. '
                 f'{rg["regra"][0].upper() + rg["regra"][1:]}.</p>')
    else:
        itens = []
        for k, v in rg.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                txt = brl(v) if "brl" in k else pct(v, 1) if ("pct" in k or "fracao" in k) else dec(v, 1)
                itens.append(f'<div class="vz-kv"><span>{k.replace("_", " ")}</span><b>{txt}</b></div>')
        texto = next((v for k, v in rg.items() if k in ("leitura", "texto", "nota") and isinstance(v, str)), "")
        corpo = f'<div class="vz-reg">{"".join(itens)}</div><p class="vz-lead">{texto}</p>'
    return cartao("A conta de um mês, com a carteira em regime", corpo, "vz-bloco vz-regime", rotulo="Mês em regime: metade da carteira por mês")


def _conta(onda, dim):
    """A conta em cinco linhas; as barras crescem na ordem da conta (o movimento é a ordem do raciocínio)."""
    ben, cx, fad, luc = onda["beneficio_incremental_brl"], onda["custo_caixa_total_brl"], onda["custo_fadiga_brl"], onda["lucro_ciclo_brl"]

    def linha(n, grande, texto, extra="", d=0.0):
        return (f'<div class="vz-conta-l" style="--d:{d:.2f}s"><div class="vz-conta-n">{n}</div><div class="vz-conta-g">{grande}</div>'
                f'<div class="vz-conta-t">{texto}{extra}</div></div>')
    barras = (barra_h("Receita preservada", ben, ben, brl(ben), "#3A5BD9", 1.2) + barra_h("Custo de caixa (e-mail, WhatsApp, ligação, cupom, IA)", cx, ben, "− " + brl(cx), "#C43B15", 1.4)
              + barra_h("Custo de fadiga por contato [H]", fad, ben, "− " + brl(fad), "#E58A7B", 1.6) + barra_h("Lucro do ciclo", luc, ben, brl(luc), "#00876A", 1.8))
    return (f'<div class="vz-conta">'
            + linha(1, num(onda["n_contatados"]), "assinantes contatados no ciclo de 60 dias (desafio, cupom, testes de canal e religamento do R)", d=0.0)
            + linha(2, f'{num(onda["saidas_evitadas_60d"])}<small> de {num(onda["saidas_sem_contato_60d"])}</small>',
                    f'saídas evitadas: das que aconteceriam sem contato, o desafio e o cupom seguram {pct(dim["pct_saidas_dos_contatados_evitadas"], 0)} (uplift medido em agosto)', d=0.2)
            + linha(3, num(onda["retidos_persistentes"]), "retidos de forma persistente (só parte do efeito de 51 dias vira retenção real: persistência φ [H])", d=0.4)
            + linha(4, brl_mil(ben), "de receita preservada em 12 meses, líquida da taxa do canal e do custo de servir", d=0.6)
            + linha(5, brl_mil(luc), f'de lucro do ciclo de 60 dias, depois de {brl_mil(cx)} de caixa e {brl_mil(fad)} de fadiga: ROI de {dec(onda["roi_lucro_sobre_custo_total"], 1)}× sobre o custo total', d=0.8)
            + f'</div><div class="vz-bhs conta-b">{barras}</div>')


def _cenarios(roi):
    cards = []
    for k, nome in (("pessimista", "Pessimista"), ("base", "Base"), ("otimista", "Otimista")):
        c = roi["cenarios"][k]
        up = c["uplifts"]["uplift_mensal_desafio"]
        cards.append(f'<div class="vz-cen {"base" if k == "base" else ""}"><div class="vz-lbl">{nome}</div><div class="vz-cen-n">{brl_mil(c["lucro_ciclo_brl"])}</div>'
                     f'<div class="vz-k-s">lucro do ciclo · ROI {dec(c["roi_lucro_sobre_custo_total"], 1)}× · payback {num(c["payback_ciclo_meses"])} meses</div>'
                     f'<div class="vz-kv"><span>Saídas evitadas</span><b>{num(c["saidas_evitadas_60d"])}</b></div><div class="vz-kv"><span>Retidos</span><b>{num(c["retidos_persistentes"])}</b></div>'
                     f'<div class="vz-kv"><span>Custo por retido</span><b>{brl(c["custo_por_retido_caixa_brl"], 2)}</b></div>'
                     f'<div class="vz-kv"><span>Caixa em 12 meses</span><b>{brl_mil(c["caixa_12m_brl"])}</b></div>'
                     f'<div class="vz-kv"><span>Reversão do desafio (mensal)</span><b>{dec(-up * 100, 1)} p.p.</b></div></div>')
    return (f'<div class="vz-cens">{"".join(cards)}</div><p class="vz-lead">Os três cenários mudam <b>só a reversão</b> (o uplift de agosto no IC de 95%): decisão, custos e premissas ficam fixos.</p>')


def _incerteza(roi):
    b = roi["bootstrap"]
    return (f'<div class="vz-dois"><div><div class="vz-lbl">Só a incerteza do uplift</div><div class="vz-cen-n">{pct(b["so_uplift"]["p_lucro_positivo"], 1)}</div>'
            f'<div class="vz-k-s">de chance de lucro positivo · lucro de {brl_mil(b["so_uplift"]["ic90_brl"][0])} a {brl_mil(b["so_uplift"]["ic90_brl"][1])} (IC90)</div></div>'
            f'<div><div class="vz-lbl">Com as premissas [H] também sorteadas</div><div class="vz-cen-n">{pct(b["integrado"]["p_lucro_positivo"], 0)}</div>'
            f'<div class="vz-k-s">de chance de lucro positivo · de {brl_mil(b["integrado"]["ic90_brl"][0])} a {brl_mil(b["integrado"]["ic90_brl"][1])} (IC90)</div></div></div>'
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
    onda, dim, orc, ia = roi["ciclo"], roi["dimensionamento"], roi["orcamento"], roi["ia"]
    rg = roi.get("regime") or {}
    cen = roi["cenarios"]["base"]
    cus = R["genai"]["custo"]
    kp = grade_kpis(
        kpi("Lucro por mês, em regime", brl_mil(rg["lucro_mes_brl"]), f'cenário base; o ciclo de 60 dias (carteira inteira) rende {brl_mil(onda["lucro_ciclo_brl"])}; pessimista {brl_mil(roi["cenarios"]["pessimista"]["lucro_ciclo_brl"])} por ciclo', True) if "lucro_mes_brl" in rg
        else kpi("Lucro do ciclo de 60 dias", brl_mil(onda["lucro_ciclo_brl"]), f'depois de {brl_mil(onda["custo_total_brl"])} de custo total', True),
        kpi("ROI", f'{dec(onda["roi_lucro_sobre_custo_total"], 1)}×', "lucro ÷ custo total (caixa + IA + fadiga), uma base só"),
        kpi("Payback do ciclo", (f'{num(roi["payback_ciclo_meses"])} mês' if roi["payback_ciclo_meses"] == 1 else f'{num(roi["payback_ciclo_meses"])} meses'), f'no pessimista: {num(roi["cenarios"]["pessimista"]["payback_ciclo_meses"])} meses'),
        kpi("Custo por retido", brl(onda["custo_por_retido_caixa_brl"], 2), f'contra o CAC de {brl(next(k["gatilho"] for k in roi["kpis"] if k["kpi"].startswith("Custo por retido")))}: reter custa uma fração de adquirir'))
    linhas = [[x["kpi"], _fmt_kpi(x["valor_esperado"], x["unidade"]), _fmt_kpi(x["meta"], x["unidade"]), _fmt_kpi(x["gatilho"], x["unidade"]), x["frequencia"], x["gatilho_regra"]] for x in roi["kpis"]]
    tab = tabela(["KPI", "Esperado", "Meta", "Gatilho", "Quando se lê", "O que fazer se cruzar o gatilho"], linhas, ["", "num", "num", "num", "", ""])
    ia_html = (f'<div class="vz-dois"><div><div class="vz-lbl">Custo de IA por mês</div><div class="vz-cen-n">{brl(ia["total_brl"] / ia["meses"])}</div>'
               f'<div class="vz-k-s">por ciclo de {num(ia["meses"])} meses: calculado {brl(ia["calculado_brl"])} (tokens {brl(ia["tokens_brl"], 2)} + infraestrutura {brl(ia["infraestrutura_brl"], 2)}) + reserva {brl(ia["reserva_brl"])}</div></div>'
               f'<div><div class="vz-lbl">Por mil mensagens ({cus["modelo"].split("/")[-1]})</div><div class="vz-cen-n">{brl(cus["por_mil_brl"], 2)}</div>'
               f'<div class="vz-k-s">{pct(cus["fracao_da_linha_roi"], 1)} da linha de {brl(cus["linha_roi_brl"])}; geração ao vivo no app tem teto de US$ 0,50 por dia</div></div></div>')
    med = '<div class="vz-ms">' + medidor("Orçamento do mês", orc["reservado_mes_brl"], orc["orcamento_mes_brl"], f'reserva em regime com resgate de 100%; esperado {brl(orc["esperado_mes_brl"])}', brl) + "</div>"
    return mo.vstack([
        mo.Html(pergunta(5, "Quanto rende?", "A conta fecha em cinco linhas e em três cenários, com meta e gatilho para cada indicador. Número que ainda é hipótese vem marcado [H].")),
        mo.Html(kp + _regime(roi)
                + cartao("A conta de um ciclo, em cinco linhas", _conta(onda, dim), "vz-bloco", rotulo=f'De {num(onda["n_contatados"])} contatados ao lucro do ciclo de 60 dias')
                + cartao("De onde vem o ganho", _origem(P), "vz-bloco", rotulo="Regra econômica × score")
                + cartao("Três cenários, só a reversão muda", _cenarios(roi), "vz-bloco", rotulo="Cenários")
                + cartao("Quanta incerteza cabe nessa conta", _incerteza(roi) + f'<div class="vz-lbl" style="margin-top:14px">O que mais move o lucro (premissa de baixo a alto)</div>{_tornado(roi)}',
                         "vz-bloco", rotulo="Incerteza e sensibilidade")
                + cartao("KPIs com meta e gatilho", f'<div class="vz-scroll">{tab}</div>', "vz-bloco", rotulo="Como acompanhar")
                + cartao("Custo de IA e orçamento", ia_html + med, "vz-bloco", rotulo="Quanto custa o texto e o teto de gasto")
                + fonte("Fonte: roi_v2.*, politica_v2.comparacao e genai.custo (notebook 17; docs/contrato_numeros_s10.md). Ciclo de 60 dias = a carteira inteira contatada uma vez, desfecho em 60 dias, valor em 12 meses; regime mensal = ciclo ÷ 2. "
                        "Ciclos seguidos não se somam [H]. [H] = hipótese declarada.")),
    ], gap=1.0)
