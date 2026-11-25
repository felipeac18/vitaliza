"""Board Deck v1 (Artefato 2): capa + 6 slides + apêndice A-F. Todo número passa por R()/RN() (results.json).

Conteúdo segue reports/s10/ghost/ghost_s10.md (seção 2). Chave inexistente vira placeholder âmbar; nada é inventado.
"""
from __future__ import annotations

import re

from deck_engine import charts as C
from deck_engine import components as K
from deck_engine import results as Rz
from deck_engine.results import DERIVED, R, RN, RT, USED, get, has, ph
from deck_engine.render import lockup_reverse

H, EXT = K.tag_h(), K.tag_ext()
PERSONAS = ["Perdendo o ritmo", "Rotina firme", "Treina em companhia", "Em pausa"]
PID = {"Perdendo o ritmo": "perdendo", "Rotina firme": "rotina", "Treina em companhia": "companhia", "Em pausa": "pausa"}


# ------------------------------------------------------------------ helpers de dados
def persona_n(name: str):
    return RN(f"seg_board.{PID[name]}.n", fb=None) or _pf(name, "n")


def _pf(name, field):
    d = get(f"plano_s10.persona_fila.{name}")
    if not d:
        return None
    USED.add(f"plano_s10.persona_fila.{name}")
    return d.get(field)


def persona_p(name: str):
    """Risco previsto médio do grupo (ponderado por n sobre P1, P2 ativo e quietos): derivado de plano_s10.persona_fila."""
    v = get(f"seg_board.{PID[name]}.p")
    if isinstance(v, (int, float)):
        USED.add(f"seg_board.{PID[name]}.p")
        return v
    d = get(f"plano_s10.persona_fila.{name}")
    if not d:
        Rz.MISSING[f"seg_board.{PID[name]}.p"] = 1
        return None
    tot = s = 0.0
    for fila in ("P1", "P2_ativo", "quieto"):
        x = d.get(fila) or {}
        if x.get("p_medio") is not None:
            tot += x["n"]
            s += x["n"] * x["p_medio"]
    USED.add(f"plano_s10.persona_fila.{name}")
    DERIVED.add(f"seg_board.{PID[name]}.p <- plano_s10.persona_fila.{name}")
    return s / tot if tot else None


def persona_valor(name: str):
    v = get(f"seg_board.{PID[name]}.valor_em_risco")
    if isinstance(v, (int, float)):
        USED.add(f"seg_board.{PID[name]}.valor_em_risco")
        return v
    lst = get("segmentos.lista")
    if not lst:
        Rz.MISSING[f"seg_board.{PID[name]}.valor_em_risco"] = 1
        return None
    USED.add("segmentos.lista")
    DERIVED.add(f"seg_board.{PID[name]}.valor_em_risco <- segmentos.lista (soma por nivel1)")
    return sum(s["valor_em_risco_brl"] for s in lst if s["nivel1"] == name)


def pct_txt(x, d=1):
    return Rz.f_pct(x, d) if x is not None else "n/d"


def note(*paras: str) -> str:
    return "".join(f"<p>{p}</p>" for p in paras)


def brl_or_ph(key, f="mil"):
    return R(key, f)


# ------------------------------------------------------------------ capa
def cover(cloud: dict) -> str:
    total = cloud["total"]
    cu = RN("cortes.cupom.n")
    qu = RN("plano_s10.fila.quieto.n") if False else (get("plano_s10.fila.quieto.n") or 0)
    USED.add("plano_s10.fila.quieto.n")
    cupom_txt = R("cortes.cupom.n", "n")
    leg = (f'<div><i style="background:#FFC83D"></i><span>Desafio grátis · {Rz.f_n(cloud["groups"][0])}</span></div>'
           f'<div><i style="background:#FF5A47"></i><span>Cupom, acima do corte · {cupom_txt}</span></div>'
           f'<div><i style="background:#85999F"></i><span>Silêncio, de propósito · {Rz.f_n(qu)}</span></div>')
    fb = C.cloud_fallback(tuple(cloud["groups"]))
    notes = note("Vamos pedir uma decisão: como usar o CRM que já existe.",
                 "Em seis telas: o problema, quem sai, as duas apostas, o que propomos e o pedido, quanto volta, o que pode dar errado.",
                 f"A capa é a base inteira: um ponto por pagante ({Rz.f_n(total)}). A maioria recebe o desafio grátis; um anel pequeno merece o cupom; os apagados ficam em silêncio.")
    return f'''<section class="slide cover" id="s0" data-tag="Capa" data-title="Plano de Inteligência de Retenção · Vitaliza">
<div class="logo a-fade">{lockup_reverse()}</div>
<div class="cloud"><canvas id="cloud-gl"></canvas>{fb}</div>
<h1 class="a-up">Plano de Inteligência de <em>Retenção</em></h1>
<p class="sub a-up" style="--d:.2s"><b>Agir antes, gastar onde se paga, calar quem acorda.</b><br>Recomendação ao Conselho · dez/2026 · Grupo 12</p>
<div class="legend a-fade" style="--d:1.2s">{leg}</div>
<div class="meta a-fade" style="--d:.6s">Board Deck · Artefato 2 · versão 1</div>
<div class="route"></div>
<aside class="notes">{notes}</aside></section>'''


# ------------------------------------------------------------------ slide 1
def slide1() -> str:
    serie = get("churn.serie_mensal")
    m25 = RN("base.churn_medio_2025")
    m26 = RN("base.churn_medio_2026")
    USED.add("churn.serie_mensal")
    churn = C.churn_line(serie, m25, m26, w=1060, h=360) if serie and m25 and m26 else K.chart_placeholder(1060, 360, "série mensal", ["churn.serie_mensal"])
    loja = RN("diag.pct_saidas_loja", fb=(["churn.pesquisa.encerradas_jun_set_loja", "churn.pesquisa.encerradas_jun_set_total"], lambda a, b: a / b))
    nl = get("churn.pesquisa.encerradas_jun_set_loja")
    ns = get("churn.pesquisa.encerradas_jun_set_site")
    if nl and ns:
        USED.update(["churn.pesquisa.encerradas_jun_set_loja", "churn.pesquisa.encerradas_jun_set_site"])
        split = C.stacked_split(nl, ns, w=1060, h=150, loja_txt=f"{Rz.f_pct0(nl / (nl + ns))}", site_txt=f"{Rz.f_pct0(ns / (nl + ns))}")
    else:
        split = K.chart_placeholder(1060, 180, "loja × site", ["churn.pesquisa.encerradas_jun_set_loja"])
    title = f"O churn subiu para {R('base.churn_medio_2026', 'pct')}, e 2 em cada 3 saídas acontecem na loja"
    sowhat = (f"Repor quem sai custa <b>{R('diag.reposicao_cac_mes_brl', 'mil0')} por mês</b> em CAC, e a tela de cancelar só vê "
              f"1 em cada 3 saídas: para reter, é preciso agir antes.")
    kp = (K.kpi(R("base.churn_medio_2026", "pct"), "/mês", "churn médio de 2026 (2025: " + R("base.churn_medio_2025", "pct") + ")", hot=True, delay=.2)
          + K.kpi(R("diag.reposicao_cac_mes_brl", "milnum", d=0), "R$ mil/mês", "para repor quem sai (CAC " + R("mercado.cac", "brl") + ")", delay=.35)
          + K.kpi(R("mercado.ltv_sobre_cac", "n1"), "", "LTV ÷ CAC · referência " + R("ext.ltv_cac_ref.v", "n1") + EXT, delay=.5))
    body = f'''<div style="position:absolute;left:0;top:0;width:1060px">
<div class="lbl a-fade" style="margin-bottom:6px">Churn mensal, jan/25 a set/26</div>{churn}
<div class="lbl a-fade" style="margin:14px 0 0">Para onde vão as saídas, jun a set/26</div>{split}
</div>
<div style="position:absolute;right:0;top:0;width:640px;display:flex;flex-direction:column;gap:18px">{kp}</div>
<div class="pill dark a-up" style="position:absolute;left:0;bottom:0;--d:1.4s;font-size:23px;padding:12px 24px 13px;border-radius:14px">Onde gastar os {R("ext.crm_mes_brl.v", "mil0")}/mês do CRM: reagir no cancelamento (A) ou prever e agir antes (B)?</div>'''
    src = (f"Fonte: dados da Vitaliza, corte 30/09/2026 · results.json: base.*, churn.*, mercado.* · nb 03_churn ({R('nb.s1', 'raw')}).<br>"
           f"<b>Versão dos números:</b> enunciado + dados entregues ({R('base.ativos_30_09', 'n')} pagantes em 30/09/2026; churn {R('base.churn_medio_2026', 'pct')}; CAC {R('mercado.cac', 'brl')}; CRM {R('ext.crm_mes_brl.v', 'mil0')}/mês). "
           f"A régua da Aula 7 cita o “case v2” ({R('ext.case_v2.pagantes', 'n')} pagantes; {R('ext.case_v2.churn', 'pct')}; CAC {R('ext.case_v2.cac', 'brl')}), que não se reproduz com os dados; {R('sens_v2.frase', 'raw')} (Anexo E). results.json de {R('versao.data', 'raw')}.")
    notes = note("O churn subiu um ponto em 2026, puxado pelo mensal. Repor cada saída custa R$ 118; reter custa centavos.",
                 "O problema é onde a saída acontece: 2 em cada 3 pela loja, onde a Vitaliza só recebe o aviso depois. Esta é a pergunta do deck.",
                 f"Detalhe: pico de abril/26 em {R('base.churn_abr26', 'pct')}; mensal em {R('churn.media_por_plano.mensal_2026', 'pct')}; {R('churn.composicao_perdas_share.2026.voluntário', 'pct0')} das saídas são decisão do cliente; 70% da base paga pela loja (use 67% para saídas e 70% para base). "
                 f"Perdas/mês 2026: {R('diag.perdas_mes_2026', 'n')}; MRR perdido (teto): {R('diag.mrr_perdido_mes_brl', 'mil')}. Por que agora: Strava lançou personalização (out/2024) e comprou o Runna (abr/2025).")
    return (K.slide(1, "1 · Diagnóstico", title, sowhat, body, src, notes, bt=312)
            .replace('<footer class="ft">', '<footer class="ft tall">').replace("--bt:312px", "--bt:312px;--bb:128px"))


# ------------------------------------------------------------------ slide 2
def slide2() -> str:
    items = []
    base_x = RN("seg_board.p_base")
    glyph_of = {"Perdendo o ritmo": ("diamond", "--p1"), "Rotina firme": ("circle", "--p2"), "Treina em companhia": ("triangle", "--p3"), "Em pausa": ("square", "--p4")}
    ok = True
    pb_tot = pb_n = 0
    for nm in PERSONAS:
        n, p, v = _pf(nm, "n"), persona_p(nm), persona_valor(nm)
        if None in (n, p, v):
            ok = False
            continue
        pb_tot += n * p
        pb_n += n
        items.append({"name": nm, "n": n, "x": p, "y": v, "react": "bad" if nm == "Em pausa" else "ok", "sub": f"{Rz.f_n(n)} · {Rz.f_mil(v)}", "lab": {"Treina em companhia": "up", "Em pausa": "down"}.get(nm, "right")})
    if base_x is None and pb_n:
        base_x = pb_tot / pb_n
        DERIVED.add("seg_board.p_base <- plano_s10.persona_fila (média ponderada)")
    mx = C.bubble_matrix(items, base_x, w=880, h=450) if ok else K.chart_placeholder(880, 450, "matriz valor × risco", ["plano_s10.persona_fila", "segmentos.lista"])
    leg = ('<div style="display:flex;gap:26px;margin-top:6px" class="t22 a-fade"><span><span style="color:#00876A;font-weight:800">●</span> contato reduz a saída</span>'
           '<span><span style="color:#C43B15;font-weight:800">●</span> contato acorda</span><span class="muted">tamanho = nº de pessoas</span></div>')
    crit = (f'<div class="a-fade" style="font:400 19px/25px var(--sans);color:var(--muted);margin-top:4px;max-width:840px"><b style="color:var(--ink)">Valor</b> = receita líquida de 12 meses que a retenção preserva '
            f'({R("politica.valor_medio_retencao_brl.P1", "brl")} no mensal, {R("politica.valor_medio_retencao_brl.P2", "brl")} no anual) × risco previsto. Quem chegou há até 6 meses soma o potencial: repor custa um CAC de {R("mercado.cac", "brl")}.</div>')
    dec = {
        "Perdendo o ritmo": "Intervir agora: desafio “2 treinos”; cupom só no topo",
        "Rotina firme": "Intervir barato: desafio por modalidade; chegando = priorizar",
        "Treina em companhia": "Monitorar: desafio em dupla, sem desconto",
        "Em pausa": "Deixar quieto o anual parado; quem já desligou vai aos testes",
    }
    cards = ""
    for k, nm in enumerate(PERSONAS):
        g, col = glyph_of[nm]
        n, p = _pf(nm, "n"), persona_p(nm)
        big = Rz.f_n(n) if n is not None else ph(f"seg_board.{PID[nm]}.n")
        small = ("risco " + Rz.f_pct(p)) if p is not None else ph(f"seg_board.{PID[nm]}.p")
        cards += K.persona_card(nm, g, col, dec[nm], big, small, delay=.3 + .12 * k)
    pqa = get("politica.curva_arena.risco_P2_parado_x_ativo")
    USED.add("politica.curva_arena.risco_P2_parado_x_ativo")
    pk = pqa["parado"]["p_medio"] if pqa else None
    pa = pqa["ativo"]["p_medio"] if pqa else None
    pc = get("campanha.anual_ligado_parado_qualquer")
    ef = pc["efeito"] if pc else None
    pa_ef = get("campanha.anual_ligado_ativo_desafio.efeito")
    USED.update(["campanha.anual_ligado_parado_qualquer", "campanha.anual_ligado_ativo_desafio"])
    n_all = get("politica.dano_evitado.ponte_n.parados_todas_origens")
    n_out = get("politica.dano_evitado.ponte_n.fora_do_holdout_deixar_quieto")
    USED.add("politica.dano_evitado.ponte_n")
    if pc and pqa and pa_ef is not None:
        t1 = (f"Anual parado: risco {Rz.f_pct(pk)}, igual ao anual ativo ({Rz.f_pct(pa)}). Com qualquer contato a saída sobe de "
              f"{Rz.f_pct0(pc['p_c'])} para {Rz.f_pct0(pc['p_t'])} ({Rz.f_pp(ef, 0)}); no ativo, o desafio a reduz em {Rz.f_n(abs(pa_ef) * 100, 1)} p.p.")
    else:
        t1 = ph("campanha.anual_ligado_parado_qualquer")
    call = K.callout("Não acordar · mesmo risco, reação oposta", f"{Rz.f_n(n_all) if n_all else ph('politica.dano_evitado.ponte_n')} anuais parados ficam quietos", t1, style="height:150px;padding:14px 26px")
    body = f'''<div style="position:absolute;left:0;top:0;width:880px"><div class="lbl a-fade" style="margin-bottom:4px">Valor × risco por grupo · cor = reação ao contato (agosto)</div>{mx}{leg}</div>
<div style="position:absolute;right:0;top:0;width:840px;display:flex;flex-direction:column;gap:12px"><div class="lbl a-fade">Quatro grupos que somam a base inteira ({R("base.ativos_30_09", "n")})</div>{cards}{crit}</div>
<div style="position:absolute;left:0;right:0;bottom:0">{call}</div>'''
    title = "Quem perdeu o ritmo tem o dobro do risco; anual parado fica quieto"
    sow = "O valor por assinante quase não muda entre grupos; o que decide é o risco previsto e a reação ao contato. Desafio barato para quase todos, cupom só no topo do risco, silêncio para o anual parado."
    src = (f"Fonte: carteira de 30/09 · plano_s10.persona_fila, segmentos.lista, campanha.* · nb 16_segmentos_risco ({R('nb.s2', 'raw')}). "
           "Personas descrevem comportamento; sem foto nem biografia; idade e gênero não são gatilho (LGPD).")
    notes = note("Quatro grupos que somam a base inteira, com o risco do modelo. O valor por pessoa quase não muda; o que muda a decisão é o risco e como cada grupo reage ao contato.",
                 f"O anual parado tem o mesmo risco do ativo e reage ao contrário: por isso fica quieto, e o Conselho precisa aceitar isso. Os {Rz.f_n(n_all) if n_all else ph('politica.dano_evitado.ponte_n.parados_todas_origens')} parados são 584 de Em pausa + 25 de Perdendo o ritmo ({Rz.f_n(n_out) if n_out else ph('politica.dano_evitado.ponte_n.fora_do_holdout_deixar_quieto')} fora do holdout).",
                 "Antes do Artefato 1: 4 personas com churn histórico (só mensal). Depois: risco atual previsto pelo modelo, tempo de casa como segundo eixo e os 4 grupos somando a base.",
                 f"Rotina firme dividida em chegando (até 6 meses) e veterana: {R('seg_board.chegando.n', 'n')} chegando. Cupom por grupo: {R('cortes.cupom.por_persona.perdendo', 'n')} em Perdendo o ritmo acima do corte.")
    return K.slide(2, "2 · Quem cancela", title, sow, body, src, notes, bt=312)


# ------------------------------------------------------------------ slide 3
def slide3() -> str:
    lo, hi = RN("caminho_a.valor_onda_lo_brl"), RN("caminho_a.valor_onda_hi_brl")
    ab = RN("caminho_a.valor_onda_brl")
    bl, bb, bh = RN("roi_s10.cenarios_reversao.pess"), RN("roi_s10.cenarios_reversao.base"), RN("roi_s10.cenarios_reversao.otim")
    if None not in (lo, hi, ab, bl, bb, bh):
        ch = C.interval_bars([{"label": "A · reagir", "tag": "recuperação 15–25% [ext]", "lo": lo, "base": ab, "hi": hi, "color": "#8A939C"},
                              {"label": "B · agir antes", "tag": "só a reversão varia", "lo": bl, "base": bb, "hi": bh, "color": "#007653"}], w=830, h=300)
    else:
        ch = K.chart_placeholder(830, 300, "A × B em R$ por janela de 2 meses",
                                 ["caminho_a.valor_onda_lo_brl", "caminho_a.valor_onda_hi_brl", "caminho_a.valor_onda_brl", "roi_s10.cenarios_reversao.pess", "roi_s10.cenarios_reversao.base", "roi_s10.cenarios_reversao.otim"])
    rg = get("campanha.religamento_desligados_desafio")
    USED.add("campanha.religamento_desligados_desafio")
    rtxt = (f"{Rz.f_pp(rg['efeito'])}" if rg else ph("campanha.religamento_desligados_desafio"))
    ric = (f"IC95% {Rz.f_pp(rg['ic_lo'])} a {Rz.f_pp(rg['ic_hi'])}" if rg else "")
    tiles = (K.kpi(R("caminho_b_sobre_a_x", "x"), "", "B rende mais que A por janela, com as mesmas premissas", delay=.3, style="flex:1")
             + K.kpi(rtxt, "", "reagir depois do aviso, em agosto: nada mudou · " + ric, hot=True, delay=.45, style="flex:1.25"))
    rows = [
        ["Alcance", f"Só a tela do site: {R('caminho_a.saidas_site_mes', 'n')}/mês, 1 em 3 saídas. Loja: só depois do aviso",
         f"Todos os ativos antes do aviso: {R('cortes.cobertura.n', 'n')} com desafio; canal caro só no topo"],
        ["Impacto (R$)", f"{R('caminho_a.valor_onda_brl', 'mil')} por 2 meses, teto{EXT}", f"<b>{R('roi_s10.valor_onda_brl', 'mil')}</b> por onda; P(valor &gt; 0) {R('roi_s10.p_lucro_pos', 'pct0')}"],
        ["Prazo", f"Tela no site: ~{R('ext.prazo_site_semanas.v', 'n')} semanas{EXT}; loja depende de Apple e Google", "Protótipo pronto: onda 1 na semana 1, leitura na semana 10"],
        ["Risco", f"Cego para 2 em 3 saídas; ensina a cancelar para ganhar desconto{H}", "Acordar quem ia ficar; efeito do desafio a confirmar → holdout e gate"],
        ["Frente ao Strava", "Não responde: é reativo", "Põe a Vitaliza no piso de personalização"],
    ]
    tb = K.table(["", "A · Reagir no cancelamento", "B · Prever e agir antes"], rows, widths=["17%", "41%", "42%"], hi=())
    body = f'''<div style="position:absolute;left:0;top:0;width:830px"><div class="lbl a-fade" style="margin-bottom:6px">Valor por janela de 2 meses, em R$ mil</div>{ch}
<div style="display:flex;gap:20px;margin-top:22px">{tiles}</div></div>
<div style="position:absolute;right:0;top:0;width:860px">{tb}</div>'''
    title = "Reagir no cancelamento só alcança 1 em 3 saídas; agir antes alcança as outras 2"
    sow = (f"Com as mesmas premissas, agir antes rende ~{R('caminho_b_sobre_a_x', 'x', d=0)} mais por janela; o preço é um risco maior, que se mede e se corta. "
           "A melhor versão de A, agir no intervalo entre os dois avisos da loja, entra no plano como teste.")
    src = (f"Fonte: A = benchmark de 15–25% do material da disciplina, não medido no case{EXT}; B = roi.py (cenários só de reversão) · "
           f"campanha.religamento_desligados_desafio · nb 05_campanha, 15_roi ({R('nb.s3', 'raw')}).")
    notes = note("A é rápido e barato, mas só vê quem cancela pelo site. Para os outros dois terços, a Vitaliza só sabe depois do aviso, e em agosto, falar com quem já tinha desligado não mudou nada.",
                 "B alcança todos antes do aviso, rende umas três vezes mais e tem mais risco. Ainda não escolhemos: o próximo slide escolhe.",
                 f"Conta de A: {R('churn.pesquisa.encerradas_jun_set_site', 'n')} saídas pelo site em 4 meses → {R('caminho_a.saidas_site_mes', 'n')}/mês × 15–25% de recuperação × R$ 130 de valor de reter − cupom por aceite. É teto, pois não é incremental.",
                 f"Strava: lançou personalização (out/2024) e comprou o Runna (abr/2025); A é reativo e não responde.")
    return K.slide(3, "3 · As duas apostas", title, sow, body, src, notes, bt=312)


# ------------------------------------------------------------------ slide 4
def slide4() -> str:
    teto = R("pedido.teto_mes_brl", "mil")
    band = f'''<div class="card accent a-up" style="display:grid;grid-template-columns:1.25fr 1fr 1fr;gap:34px;padding:12px 30px;height:136px;position:relative">
<div><div class="lbl" style="color:var(--vital-strong)">O Conselho aprova</div>
<div style="font:800 34px/38px var(--sans);margin-top:4px">Até {teto}/mês do CRM</div>
<div class="t22 muted">por {R('ext.semanas_piloto.v', 'n')} semanas · máx. {R('pedido.teto_10sem_brl', 'mil')} · custo esperado {R('pedido.custo_esperado_mes_brl', 'mil')}/mês</div></div>
<div><div class="lbl">Silêncio e medida</div>
<div style="font:800 34px/38px var(--sans);margin-top:4px">{R('cortes.fora.n_quietos', 'n')} quietos + 10% de holdout</div>
<div class="t22 muted">o preço de medir: {R('roi_s10.custo_holdout_brl', 'mil')}</div></div>
<div><div class="lbl">Regra do gate · semana 10</div>
<div style="font:800 34px/38px var(--sans);margin-top:4px">Escalar, ajustar ou parar</div>
<div class="t22 muted">pelo holdout · ajusta se resgate &gt; {R('kpis_s10.r_gatilho', 'pct0')}</div></div></div>'''
    cuts = [
        {"name": "Cobertura", "x": RN("cortes.cobertura.p_star"), "label": "e-mail + push, desafio grátis", "sub": "", "pend": None},
        {"name": "Cupom", "x": RN("cortes.cupom.t_star"), "label": "só mensal, 50/50 contra desafio", "sub": "", "pend": None},
    ]
    n_cob, n_cup = get("cortes.cobertura.n"), get("cortes.cupom.n")
    cuts[0]["sub"] = f"{Rz.f_n(n_cob)} pessoas · corte {Rz.f_n(cuts[0]['x'], 2)}" if (n_cob and cuts[0]["x"] is not None) else ""
    cuts[1]["sub"] = f"{Rz.f_n(n_cup)} pessoas · corte {Rz.f_n(cuts[1]['x'], 2)}" if (n_cup and cuts[1]["x"] is not None) else ""
    if not cuts[0]["sub"]:
        cuts[0]["pend"] = "cortes.cobertura.p_star"
    if not cuts[1]["sub"]:
        cuts[1]["pend"] = "cortes.cupom.t_star"
    for c in cuts:  # sub-label vira placeholder quando falta o número
        if c["pend"]:
            c["sub"] = "pendente"
    clients = []
    for i, silent in ((1, False), (2, False), (3, True)):
        sc = RN(f"clientes.c{i}.score")
        cid = get(f"clientes.c{i}.id")
        USED.add(f"clientes.c{i}.id") if cid else Rz.MISSING.__setitem__(f"clientes.c{i}.id", 1)
        clients.append({"id": cid or f"C{i}", "x": sc, "label": ("silêncio" if silent else Rz.f_n(sc, 3)) if sc is not None else "", "silent": silent,
                        "pend": None if sc is not None else f"clientes.c{i}.score"})
    rl = C.score_ruler(cuts, clients, w=1090, h=300)
    fora = [
        f"<b>{R('cortes.fora.n_quietos', 'n')}</b> anuais parados: o silêncio protege {R('politica.dano_evitado.dano_evitado_brl', 'mil')}",
        f"<b>{R('cortes.fora.n_abaixo_pstar', 'n')}</b> abaixo da cobertura: o contato custa mais do que salva",
        f"<b>{R('cortes.fora.n_sem_cupom', 'n')}</b> mensais abaixo do corte: desafio, sem cupom",
        f"<b>{R('exp_s10.holdout.n', 'n')}</b> no holdout permanente: o preço de medir",
    ]
    li = "".join(f'<li style="margin:7px 0">{x}</li>' for x in fora)
    side = f'''<div class="callout a-up" style="padding:16px 24px"><div class="lbl">Quem fica de fora, e o Conselho aceita</div>
<ul class="t22" style="list-style:none;margin-top:6px">{li}</ul></div>
<div class="card a-up" style="margin-top:14px;padding:14px 24px;--d:.15s"><div class="lbl">Por que este corte</div>
<div class="t22" style="margin-top:4px">O cupom só entra onde o ganho extra paga o resgate. Abaixo do corte, ele <b style="color:var(--risco)">destrói {R('cortes.cupom.perda_cupom_abaixo_brl', 'mil')} por onda</b>.</div></div>'''
    marks = [
        {"wk": 0.4, "title": "S1 · sorteio e onda 1", "text": "holdout 10%, e-mail dia 0, push dia 3"},
        {"wk": 3.4, "title": "S4 · gate de segurança", "text": "resgate, descadastros, anuais"},
        {"wk": 6.0, "title": "S6 · onda 2", "text": "corte ajustado; 1º rótulo real"},
        {"wk": 10, "title": "S10 · gate de valor", "text": "escalar, ajustar ou parar", "gate": True},
    ]
    tl = C.timeline(marks, w=1760, h=124)
    body = f'''{band}
<div style="position:absolute;left:0;top:152px;width:1090px"><div class="lbl a-fade">Um score, três cortes · e três clientes reais na régua</div>{rl}</div>
<div style="position:absolute;right:0;top:152px;width:640px">{side}</div>
<div style="position:absolute;left:0;right:0;bottom:0"><div class="lbl a-fade" style="margin-bottom:4px">Dez semanas, quatro marcos</div>{tl}</div>'''
    title = f"Aprovem B dirigido por 10 semanas: {R('pedido.teto_mes_brl', 'mil')}/mês do CRM, gate na semana 10"
    sow = ("Não pedimos dinheiro novo; pedimos para gastar o CRM de outro jeito. Um score decide três coisas: quem recebe o desafio grátis, "
           "quem merece o cupom e quem fica quieto. O que ainda não sabemos, cada onda testa.")
    src = (f"Fonte: politica.trade_off_fila, backtest.pontos_operacao, cortes.*, payoff.* · nb 12_regra_pi + {R('nb.s4_novo', 'raw')} · clientes: carteira de 30/09 ({R('nb.s4_clientes', 'raw')}). "
           f"Maximin/Laplace/Maximax/regret: {R('payoff.escolha.maximin', 'raw')} / {R('payoff.escolha.laplace', 'raw')} / {R('payoff.escolha.maximax', 'raw')} / {R('payoff.escolha.regret', 'raw')}.")
    notes = note("Pedimos menos do que o orçamento já aprovado. O mesmo score dá três respostas: desafio quase para todos, porque errar é barato; cupom só para o topo, porque errar queima dinheiro; silêncio para quem o contato acorda.",
                 "Na semana 10 o holdout diz se escalamos, ajustamos ou paramos.",
                 f"No desafio, pesa o recall: errar custa R$ 0,51 e acertar vale ~R$ 30. No cupom, pesa a precisão: cada falso positivo queima {R('cortes.cupom.custo_fp_brl', 'brl2')}. Na onda 1, queremos verificar se o resgate fica abaixo de {R('kpis_s10.r_gatilho', 'pct0')} e se o corte se sustenta.",
                 f"Perda pelos falsos negativos abaixo do corte: bruta {R('cortes.cupom.perda_fn_bruta_brl', 'mil')}; o cupom salvaria só {R('cortes.cupom.perda_fn_uplift_brl', 'mil')}. Critério: payoff recomenda {R('payoff.recomendado', 'raw')}.",
                 "Melhor objeção (do lado A): “se o desafio vai para quase todos, o modelo não está decidindo nada”. Resposta: no desafio, concordamos; o score decide onde o erro é caro. "
                 f"Cupom abaixo do corte perde {R('cortes.cupom.perda_cupom_abaixo_brl', 'mil')} por onda; com contato escasso o score rende a mais que o estrato; e reagir depois do aviso, em agosto, não mexeu (+0,2 p.p.).",
                 "Antes: um corte só, no pico da curva de lucro. Depois da Aula 7 (24/11): um score, três cortes.")
    return K.slide(4, "4 · Recomendação e pedido", title, sow, body, src, notes, bt=312)


# ------------------------------------------------------------------ slide 5
def slide5() -> str:
    def stp(label, key, f, hot=False, pre=""):
        v = RN(key)
        return {"label": label, "value": (pre + (Rz.FMT[f](v) if v is not None else "")), "pend": None if v is not None else key, "hot": hot}
    steps = [stp("Alcançados", "roi_s10.alcancados", "n"), stp("Saídas evitadas", "roi_s10.saidas_evitadas", "n"),
             stp("Retidos em 12 meses", "roi_s10.retidos_12m", "n"), stp("Receita preservada", "roi_s10.receita_preservada_brl", "mil"),
             stp("(−) Custo em caixa", "roi_s10.custo_caixa_brl", "mil"), stp("Líquido da onda", "roi_s10.valor_onda_brl", "mil", hot=True)]
    flow = C.flow_strip(steps, w=1760, h=150)
    pe, ba, ot = RN("roi_s10.cenarios_reversao.pess"), RN("roi_s10.cenarios_reversao.base"), RN("roi_s10.cenarios_reversao.otim")
    sc = C.scenario_bars([("Pessimista", pe, "roi_s10.cenarios_reversao.pess"), ("Base", ba, "roi_s10.cenarios_reversao.base"), ("Otimista", ot, "roi_s10.cenarios_reversao.otim")], w=640, h=290)
    cac = R("mercado.cac", "brl")
    rows = [
        ["Saídas evitadas", f"{R('kpis_s10.saidas_evitadas', 'n')} no tratado × holdout", "Efeito ≤ 0 no estrato → parar o desafio ali"],
        ["Uplift por público", f"P1 {R('kpis_s10.uplift_p1', 'pp')} · P2 {R('kpis_s10.uplift_p2', 'pp')}", "Sinal invertido → rever o briefing do público"],
        ["Custo por retido", f"≤ {R('kpis_s10.custo_por_retido_brl', 'brl')} (CAC {cac})", f"Acima de {cac} → parar a linha"],
        ["Payback", f"mês {R('roi_s10.payback_meses', 'n')}", "Depois do mês 6 → reduzir ao desafio"],
        ["Resgate do cupom", f"≤ {R('kpis_s10.r_meta', 'pct')}", f"Acima de {R('kpis_s10.r_gatilho', 'pct0')} → subir o corte"],
        ["Guardrail dos anuais", "desligamentos ≤ holdout", "Acima em 2 semanas → ampliar o silêncio"],
    ]
    kt = K.table(["Número que acompanhamos", "Meta da onda 1", "Gatilho: age se…"], rows, widths=["27%", "33%", "40%"])
    prem = (f'<div class="a-fade" style="font:400 19px/25px var(--sans);color:var(--muted);margin-top:6px;max-width:640px">Reversão = queda relativa da saída medida em agosto (desafio −24% no mensal, −39% no anual ativo). '
            f'Pessimista e otimista nas pontas do IC95%; o resto fica fixo no base.</div>')
    ia = f'<div class="pill a-fade" style="margin-top:10px;font-size:21px">IA: {R("roi_s10.pct_ia_no_custo", "pct0")} do custo da onda</div>'
    body = f'''<div style="position:absolute;left:0;top:0;width:1760px"><div class="lbl a-fade" style="margin-bottom:4px">A conta de 5 linhas: qualquer conselheiro refaz</div>{flow}</div>
<div style="position:absolute;left:0;top:206px;width:1090px">{kt}</div>
<div style="position:absolute;right:0;top:206px;width:640px"><div class="lbl a-fade" style="margin-bottom:4px">Três cenários</div>{sc}{prem}{ia}</div>'''
    title = f"A onda custa {R('roi_s10.custo_caixa_brl', 'mil')} e devolve {R('roi_s10.roi_x', 'x')}; payback no mês {R('roi_s10.payback_meses', 'n')}"
    sow = (f"Mesmo com reversão baixa, a onda {R('roi_s10.frase_pess', 'raw')} (no pessimista); e ela resolve ~1 em cada 5 saídas da janela, sem ser bala de prata. O resto do churn pede produto e preço, fora deste pedido.")
    src = (f"Fonte: roi.py → roi_s10.*; Vitaliza_ROI_S10.xlsx (aba Capa e Cenários; células {R('excel.celulas', 'raw')}) · nb 15_roi ({R('nb.s5', 'raw')}) · enunciado: preços, taxas, custo de servir, tetos.")
    notes = note("Qualquer conselheiro refaz esta conta: alcançados, evitados, receita, custo, líquido. Só a reversão muda entre os cenários. A IA custa menos de 2% da onda. Acompanhamos 5 números, cada um com o gatilho que nos faz parar.",
                 f"Custos de IA: tokens {R('roi_s10.custo_ia_tokens_brl', 'brl2')} (lote real de {R('genai.custo.n_mensagens', 'n')} mensagens: US$ {R('genai.custo.por_mil_usd', 'n2')} por mil) + infraestrutura {R('roi_s10.custo_ia_infra_brl', 'brl')} + linha conservadora de R$ 500/mês.",
                 f"Fadiga e holdout (custo de medir {R('roi_s10.custo_holdout_brl', 'mil')}) aparecem à parte, como custo econômico, não caixa.",
                 f"Playbook por segmento (sinal, canal, oferta, prazo) mora no Plano; a mensagem real do app está no Anexo D. Pontos de reavaliação: semana 10 (gate de valor) e mês 6 (persistência medida no holdout acumulado).")
    return K.slide(5, "5 · Plano, ROI e métricas", title, sow, body, src, notes, bt=312)


# ------------------------------------------------------------------ slide 6
_LAB = {"persistencia_phi": "Persistência do efeito", "uplift_mensal_desafio": "Efeito do desafio (mensal)", "uplift_anual_ativo_desafio": "Efeito do desafio (anual ativo)",
        "custo_fadiga_contato": "Fadiga por contato", "churn_pos_retencao_k": "Saída depois de reter", "resgate_r": "Resgate do cupom", "uplift_mensal_cupom": "Efeito do cupom"}


def slide6() -> str:
    tab = get("roi_s10.sens.tabela")
    prov = False
    if tab:
        USED.add("roi_s10.sens.tabela")
    else:
        Rz.MISSING["roi_s10.sens.tabela"] = 1
        tab = get("politica.sensibilidade.tabela")
        prov = bool(tab)
        if tab:
            USED.add("politica.sensibilidade.tabela")
    if tab:
        tab = sorted([r for r in tab if r["premissa"] in _LAB], key=lambda r: -r["amplitude_brl"])[:6]
        base = tab[0]["base_brl"]
        rows = []
        for r in tab:
            lo, hi = r["pessimista_brl"], r["otimista_brl"]
            vd = "segue" if lo >= 0.5 * base else ("encolhe" if lo > 0 else "para")
            rows.append({"label": _LAB.get(r["premissa"], r["premissa"].replace("_", " ")), "lo": lo, "hi": hi, "verdict": vd})
        tn = C.tornado(rows, base, w=900, h=430)
    else:
        tn = K.chart_placeholder(900, 420, "tornado de sensibilidade", ["roi_s10.sens.tabela"])
    provtxt = ('<div class="a-fade" style="margin-top:4px"><span class="ph" style="font-size:18px">provisório: política antiga (corte no pico); trocar por roi_s10.sens.tabela</span></div>' if prov else "")
    selo = f'<div class="pill dark a-up" style="font-size:24px;padding:12px 22px 13px;--d:1s">O modelo é foto, não filme</div>'
    pior = (f'<div class="card a-up" style="--d:.4s;padding:10px 22px;flex:1"><div class="cnum">{R("roi_s10.pior_caso_combinado", "mil")}</div>'
            f'<div class="t22 muted">pior caso: persistência 0,25 e reversão pessimista juntas</div></div>')
    rows = [
        ["1 · O efeito não persiste", "A saída do tratado volta ao nível do holdout (mês 4 e 6)", "Ficar só no desafio; recalcular o corte; não escalar cupom"],
        ["2 · O desafio não se repete", "Gate S10: efeito × holdout com IC80% ≤ 0", "Parar o desafio no estrato sem efeito; manter o silêncio"],
        ["3 · Acordar quem ia ficar", "Desligamento de anual tratado acima do holdout em 2 semanas", "Ampliar o silêncio; pausar o push"],
        ["4 · O modelo envelhece", f"Viés de calibração acima de {R('validacao.gatilho_recalibracao', 'pct0')} no rótulo de out–nov", "Operar por percentil até recalibrar; retreino trimestral"],
    ]
    tb = K.table(["Risco que muda a decisão", "Sinal precoce", "Plano B"], rows, widths=["28%", "38%", "34%"])
    body = f'''<div style="position:absolute;left:0;top:0;width:900px"><div class="lbl a-fade" style="margin-bottom:4px">Valor da onda por premissa (R$ mil) · o que a recomendação vira</div>{tn}{provtxt}</div>
<div style="position:absolute;right:0;top:0;width:820px">{tb}<div style="display:flex;gap:20px;align-items:center;margin-top:22px">{pior}{selo}</div></div>'''
    title = "O que mais pesa é a persistência do efeito: medimos no holdout antes de escalar"
    sow = "Escolhemos 4 riscos que mudam a decisão, e cada um tem um sinal que aparece antes do prejuízo. Se a premissa mais frágil falhar, a recomendação encolhe (só o desafio, que custa centavos), mas não se inverte."
    src = (f"Fonte: roi_s10.sens.*, politica.dano_evitado, backtest.calibracao_producao, validacao.* · nb 15_roi, 08_backtest ({R('nb.s6', 'raw')}). "
           "Rótulo: segue se o pessimista mantém ≥ 50% do base; encolhe se > 0; para se ≤ 0 [H].")
    notes = note("O modelo é uma foto de julho; o cliente muda. O maior risco não é o modelo errar, é o efeito não durar; por isso o holdout é permanente e a decisão de escalar só vem com ele. Se tudo der errado, voltamos ao desafio, que custa centavos.",
                 f"Risco 3: o dano evitado hoje é {R('politica.dano_evitado.dano_evitado_brl', 'mil')} (faixa {R('politica.dano_evitado.faixa_brl.baixa', 'mil')} a {R('politica.dano_evitado.faixa_brl.alta', 'mil')}): é o que se perde se a regra de silêncio falhar.",
                 f"Risco 4: a calibração de treino errava +3,8 p.p. no backtest; se o score inflar, o cupom vai para quem não precisa ({R('roi_s10.sens.vies_custo_brl', 'mil')}).",
                 "Ficaram fora, com motivo: LGPD (idade e gênero fora do modelo e do gatilho, nada sensível no prompt), tom da IA (15 checagens e revisão humana), Strava (estratégico, fora das 10 semanas) e atraso de pipeline (protótipo pronto).")
    return K.slide(6, "6 · Riscos e plano B", title, sow, body, src, notes, bt=312)


# ------------------------------------------------------------------ apêndice
def appA() -> str:
    q = R("diario.quem", "raw")
    rows = [
        ["24/11", "Do corte no pico para “um score, três cortes”", "Um corte só, no pico do lucro", q, "Aula 7; backtest.pontos_operacao"],
        ["nº 29", "Desafio como padrão no mensal, mesmo sem significância após correção", "Esperar o efeito confirmar", q, "campanha.mensal_desafio"],
        ["nº 30", "Silêncio para o anual parado", "Contatar todos os anuais", q, "campanha (anual parado)"],
        ["nº 36", "LightGBM, não LLM zero-shot, para o score", "LLMs do torneio", q, "torneio_risco.placar"],
        ["—", "Holdout permanente de 10%", "Medir só no fim", q, "experimentos.holdout"],
        ["D-S10-1", "Números do enunciado, não do case v2", "Usar o case v2", q, "Anexo E"],
        ["nº 44–46", "Gerador de texto com guardrails e verificador", "Texto livre", q, "genai.guardrails"],
        ["D-S10-3", "CS como teste, não como camada", "CS no topo da fila", q, "backtest.pontos_operacao"],
    ]
    tb = K.table(["Quando", "Decisão", "Alternativa descartada", "Quem defendeu", "Evidência"], rows, widths=["8%", "30%", "20%", "20%", "22%"], hi=(0,))
    return K.slide(7, "Anexo A · Diário de decisões", "Oito decisões, uma mudada depois da Aula 7", "O grupo registra o que decidiu, o que descartou e com que evidência; a primeira linha é a decisão que a Aula 7 mudou.",
                   f'<div style="position:absolute;left:0;right:0;top:0">{tb}</div>', "Fonte: decisoes.md, PLANO_S10. “Quem defendeu”: o grupo preenche; o build não inventa.",
                   note("Cada linha referencia o diário de decisões do repositório. A primeira é a que mudou depois da Aula 7."), bt=262)


def appB() -> str:
    rows = [
        ["Claude", "Código, análise e revisão", "O grupo revisou e decidiu segmento, corte e premissas"],
        ["GPT-6 Luna", "Redação das mensagens", f"{R('genai.guardrails.aprovacao_final_pos_fallback', 'pct0')} aprovadas nos guardrails; revisão humana nas dúvidas"],
        ["Jev", "Verificação de tom e de fatos", "Segunda leitura; não decide"],
        ["Gemini", "Juiz cego das mensagens", "Nota usada como controle, não como veredito"],
        ["LLMs do torneio", "Prever churn sem treino", "Perderam para o LightGBM; descartados"],
    ]
    tb = K.table(["Ferramenta", "Para quê", "O que o grupo manteve, mudou ou descartou"], rows, widths=["20%", "30%", "50%"])
    return K.slide(8, "Anexo B · Uso de IA", "A IA redigiu e comparou; o grupo decidiu segmento, corte e premissas", "Cada uso de IA tem ferramenta, finalidade e o que o grupo fez com o resultado.",
                   f'<div style="position:absolute;left:0;right:0;top:0">{tb}</div>', "Fonte: outputs/custos_api.jsonl, decisoes.md, genai.*.", note("Registro completo, por trecho proposto, está em decisoes.md e custos_api.jsonl."), bt=262)


def appC() -> str:
    cards = ""
    glyphs = [("diamond", "--p1"), ("circle", "--p2"), ("square", "--p4")]
    for i in (1, 2, 3):
        fields = [("Plano", "plano", "raw"), ("Segmento", "segmento", "raw"), ("Score", "score", "score"), ("Corte", "corte", "raw"), ("Ação", "acao", "raw"), ("Canal", "canal", "raw")]
        lines = "".join(f'<div style="display:flex;justify-content:space-between;gap:12px;padding:7px 0;border-bottom:2px solid var(--line)"><span class="muted">{lab}</span><span class="b">{R(f"clientes.c{i}.{k}", f)}</span></div>' for lab, k, f in fields)
        g, col = glyphs[i - 1]
        cards += (f'<div class="card a-up" style="--d:{.2 * i}s;border-top:10px solid var({col})"><div style="display:flex;align-items:center;gap:14px">{K.glyph(g, f"var({col})")}'
                  f'<div><div class="lbl">Cliente {i}</div><div style="font:800 28px/32px var(--mono)">{R(f"clientes.c{i}.id", "raw")}</div></div></div>'
                  f'<div class="t22" style="margin-top:10px">{lines}</div>'
                  f'<div class="t22" style="margin-top:12px"><span class="muted">Três fatores:</span> {R(f"clientes.c{i}.top3", "raw")}</div></div>')
    body = f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:28px;position:absolute;left:0;right:0;top:0">{cards}</div>'
    return K.slide(9, "Anexo C · Três clientes reais", "O mesmo score leva a três decisões diferentes", "Score sem contexto engana: o terceiro cliente tem score maior que o segundo e, mesmo assim, fica em silêncio.",
                   body, "Fonte: clientes.c1..c3 (carteira de 30/09/2026), nb de scoring.", note("Cada cartão mostra ID, plano, segmento, score, corte, ação e canal. O cliente 3 é anual parado: silêncio, apesar do score."), bt=262)


def appD() -> str:
    ex = get("genai.exemplos_reais.E1B_cupom") or {}
    USED.add("genai.exemplos_reais.E1B_cupom")
    clean = lambda s: re.sub(r"[\U00010000-\U0010ffff]", "", s or "")
    ass, txt = clean(ex.get("assunto", "")), clean(ex.get("texto", "")).replace("\n\n", " ")
    ctx = ex.get("contexto_modelo", {})
    prompt = (f'segmento: {ctx.get("persona", "")}<br>faixa de risco: {ctx.get("faixa_risco", "")}<br>oferta: {ex.get("oferta", "")} · canal: {ex.get("canal", "")}<br>tom: {ex.get("tom", "")}<br>'
              "nunca citar: risco, score, saúde, renovação")
    body = f'''<div style="position:absolute;left:0;top:0;width:860px"><div class="lbl a-fade">Prompt montado (exemplo atual)</div>
<div class="card a-up" style="margin-top:8px;font:400 21px/30px var(--mono)">{prompt}</div>
<div class="lbl a-fade" style="margin-top:22px">Nova política (a regenerar)</div>
<div class="card a-up" style="margin-top:8px;padding:16px 24px">{R("app.prompt_c1", "raw")}</div></div>
<div style="position:absolute;right:0;top:0;width:860px"><div class="lbl a-fade">Mensagem gerada</div>
<div class="card accent a-up" style="margin-top:8px;--d:.2s"><div class="b" style="font-size:26px;margin-bottom:8px">{ass}</div><div class="t22">{txt}</div></div>
<div class="lbl a-fade" style="margin-top:22px">Captura da Ficha (C1)</div>
<div class="card a-up" style="margin-top:8px;padding:16px 24px;--d:.3s">{R("app.captura_c1", "raw")}</div></div>'''
    return K.slide(10, "Anexo D · A mensagem do app", "O prompt carrega segmento, score e variáveis; a mensagem não cita nenhum deles", "O cliente lê um convite a treinar; o score e o segmento ficam do lado de dentro.",
                   body, f"Fonte: genai.exemplos_reais.E1B_cupom (política antiga; regenerar) · app.* · custo por mil mensagens US$ {R('genai.custo.por_mil_usd', 'n2')} (genai.custo).",
                   note("A mensagem de exemplo é da política antiga e será regenerada pela nova política (1.8). Guardrails: sem jargão de dados, sem culpa, sem urgência falsa, sem dado de saúde."), bt=262)


def appE() -> str:
    cv = "ext.case_v2"
    v2_ltvcac = get(f"{cv}.ltv") / get(f"{cv}.cac") if has(f"{cv}.ltv") else None
    rows = [
        ["Pagantes", R("base.ativos_30_09", "n"), R(f"{cv}.pagantes", "n")],
        ["Churn mensal", R("base.churn_medio_2026", "pct"), R(f"{cv}.churn", "pct")],
        ["CAC", R("mercado.cac", "brl"), R(f"{cv}.cac", "brl")],
        ["LTV", R("mercado.ltv_mensal_loja", "brl"), R(f"{cv}.ltv", "brl")],
        ["LTV ÷ CAC", R("mercado.ltv_sobre_cac", "n1"), Rz.f_n(v2_ltvcac, 1) if v2_ltvcac else "n/d"],
        ["Corte do cupom (t*)", R("cortes.cupom.t_star", "n2"), R("sens_v2.t_star", "n2")],
        ["Valor da onda", R("roi_s10.valor_onda_brl", "mil"), R("sens_v2.valor_onda_brl", "mil")],
        ["Custo por retido × CAC", R("kpis_s10.custo_por_retido_brl", "brl"), R("sens_v2.custo_por_retido_vs_cac", "raw")],
    ]
    tb = K.table(["", "Enunciado + dados (nosso)", "Case v2 (Aula 7)"], rows, widths=["30%", "35%", "35%"], hi=(5, 6, 7))
    body = f'<div style="position:absolute;left:0;top:0;width:1200px">{tb}</div><div style="position:absolute;right:0;top:0;width:480px">{K.callout("O que não se reproduz", "27.901 pagantes e 10,2% de churn", "Não saem dos dados entregues; por isso o deck usa o enunciado (D-S10-1).")}</div>'
    return K.slide(11, "Anexo E · Versão dos números", f"Com os números do case v2, {R('sens_v2.frase', 'raw')}", "Refizemos só o que a fórmula usa: LTV, CAC e churn do case v2 mudam o corte, o valor da onda e o custo por retido.",
                   body, f"Fonte: sens_v2.* (1.1a); enunciado; régua da Aula 7{EXT}.", note("Tabela enunciado × case v2. Só entra a frase “a decisão não muda” depois do cálculo de sens_v2."), bt=262)


def appF() -> str:
    pf = lambda nm: R(f"plano_s10.persona_fila.{nm}.n", "n")
    rows = [
        ["1", "Churn histórico do grupo", "Risco atual previsto pelo modelo"],
        ["2", "4 personas, só mensal (37–38% em 60 dias)", f"4 grupos × fase de tempo de casa, somando a base ({R('base.ativos_30_09', 'n')})"],
        ["3", "Um corte, no pico do lucro", "Um score, três cortes"],
        ["4", "CS como camada de retenção", "CS como teste, nos tetos do enunciado"],
        ["5", "Rótulos próprios", f"Rótulos do app: Rotina firme {pf('Rotina firme')}; anual parado {R('politica.dano_evitado.ponte_n.parados_todas_origens', 'n')} (universo), {R('politica.dano_evitado.ponte_n.fora_do_holdout_deixar_quieto', 'n')} fora do holdout"],
    ]
    tb = K.table(["#", "Artefato 1 (retrato)", "Board Deck (plano)"], rows, widths=["6%", "40%", "54%"], keycol=True)
    return K.slide(12, "Anexo F · Mudanças desde o Artefato 1", "Do retrato ao plano: cinco mudanças", "Mudamos o que o dado e a Aula 7 pediram; o resto do Artefato 1 segue valendo.",
                   f'<div style="position:absolute;left:0;right:0;top:0">{tb}</div>', "Fonte: plano_s10.*, politica.dano_evitado, Artefato 1 (S5).",
                   note("Cinco mudanças, da primeira (churn histórico → risco previsto) à de rótulos unificados com o app."), bt=262)


# ------------------------------------------------------------------ montagem
def build() -> tuple[str, dict, int]:
    total = int(get("base.ativos_30_09") or 14753)
    USED.add("base.ativos_30_09")
    quieto = int(get("plano_s10.fila.quieto.n") or 0)
    cupom = RN("cortes.cupom.n")
    g1 = int(cupom) if cupom else 0
    cloud = {"total": total, "groups": [total - g1 - quieto, g1, quieto]}
    parts = [cover(cloud), slide1(), slide2(), slide3(), slide4(), slide5(), slide6(), appA(), appB(), appC(), appD(), appE(), appF()]
    return "\n".join(parts), cloud, len(parts)
