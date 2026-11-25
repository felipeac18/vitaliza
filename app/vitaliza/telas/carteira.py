"""Aba 1 · "Quem recebe o quê neste ciclo?": a carteira em um painel animado, os três cortes, o silêncio, o holdout e os tetos."""
import marimo as mo

from vitaliza import glossario as G
from vitaliza.componentes import cartao, chip, fonte, grade_kpis, kpi, medidor, pergunta, tabela
from vitaliza.formatos import brl, dec, num, pct
from vitaliza.widgets import contagens

_FILA = {"P1": "Mensal", "P2": "Anual treinando", "R": "Renovação desligada", "deixar quieto": "Anual parado"}


def _decisoes(D):
    """Linhas (público, decisão, quantos, motivo) contadas na carteira, já abrindo as exceções (parado, abaixo do corte, controle do teste)."""
    c = D.CART
    sub = ["" for _ in range(len(c))]
    par, e4 = c["parado"].fillna(False).astype(bool).tolist(), c["e4"].fillna("").tolist()
    for i, a in enumerate(c["acao"].tolist()):
        if a == "não contatar":
            sub[i] = "parado" if par[i] else "abaixo"
        elif a == "deixar ir":
            sub[i] = "controle" if e4[i] == "E4-controle" else "parado"
    g = c.assign(sub_=sub).groupby(["fila", "acao", "sub_"], observed=True).size().reset_index(name="n")
    ctx = {"cobertura": G.termo("p*_cob"), "t": G.termo("t*"), "h": G.termo("holdout"), "e4": G.termo("E4"), "d30": G.termo("decisão 30")}
    rot = {
        ("contatar", ""): ("Contatar", "ok", "desafio por e-mail e push; quem passa do {t} entra no teste do cupom"),
        ("holdout", ""): ("Grupo de comparação", "", "10% fica sem contato de propósito: é com ele que se mede o efeito da política ({h})"),
        ("não contatar", "parado"): ("Sem contato", "warn", "mensal parado (sem treinar há 2 meses): o contato não o move ({d30})"),
        ("não contatar", "abaixo"): ("Sem contato", "warn", "score abaixo do {cobertura}: errar custa mais do que acertar"),
        ("deixar ir", "parado"): ("Sem contato", "warn", "renovação desligada e parado: o contato não o move"),
        ("deixar ir", "controle"): ("Controle do religamento", "", "renovação desligada que ainda treina: metade não recebe o e-mail, para medir o efeito ({e4})"),
        ("deixar quieto", ""): ("Silêncio", "bad", "anual parado: qualquer mensagem aumentou o desligamento; calar é o que protege"),
    }
    out = []
    for r in g.sort_values("n", ascending=False).itertuples():
        if r.fila == "R" and r.acao == "contatar":
            chave, txt = ("contatar", ""), "e-mail de religamento, sorteado 50/50 contra nada ({e4})"
            rot_, tom = "Contatar", "ok"
        else:
            rot_, tom, txt = rot[(r.acao, r.sub_)]
        if r.fila == "P2" and r.acao == "contatar":  # o anual não entra no teste do cupom
            txt = "desafio por e-mail e push (o desafio reduziu o desligamento do anual em agosto)"
        out.append([_FILA.get(r.fila, r.fila) if r.fila != "deixar quieto" else _FILA["deixar quieto"], chip(rot_, tom), f"<b>{num(r.n)}</b>", pct(r.n / len(c), 1), txt.format(**ctx)])
    return out


def vista(D, painel):
    """Aba inteira: pergunta, painel do pelotão (`painel`: widget 2D ou 3D), cortes, tetos e tabela de decisões."""
    R = D.R
    res = R["politica_v2"]["carteira"]["resumo"]
    th = R["threshold"]
    cup, cob = th["cupom"], th["cobertura"]
    k = contagens(R)
    cortes = grade_kpis(
        kpi("Corte 1 · cobertura", num(k["cobertura"]),
            f'recebem e-mail no dia 0 e 1 push (mensal e anual treinando), a partir do {G.termo("p*_cob")} de {dec(cob["p_star_P1"], 3)}: errar custa {brl(cob["custo_falso_positivo_brl"], 2)}. '
            f'Com os {num(k["r4"])} e-mails de religamento, {pct(k["pct_contatados"], 0)} da base é contatada', True),
        kpi("Corte 2 · cupom", num(k["e1"]),
            f'mensais com score a partir de {dec(cup["t_operacional"])} ({pct(k["pct_e1_mensal"], 1)} dos mensais contatados): {num(k["e1_a"])} ficam no desafio e {num(k["e1_b"])} recebem o cupom, sorteados 50/50'),
        kpi("Corte 3 · testes de canal", num(k["testes"]),
            f'{num(k["wa"])} recebem WhatsApp, {num(k["cs"])} ligação do time e {num(k["ctrl_testes"])} ficam de controle (inclui os {num(k["e1"])} do cupom)'),
        kpi("Silêncio", num(k["silencio"]),
            f'anuais parados não recebem nada (o contato aumentou o desligamento); mais {num(k["holdout"])} formam o {G.termo("holdout")} de 10%', tom="risco"),
    )
    medidores = ('<div class="vz-ms">'
                 + medidor("E-mail", res["emails"], 0, "um por contato; custo por envio nas premissas")
                 + medidor("Push", k["cobertura"], 0, f'no máximo {res["push_max_por_cliente"]} por cliente por semana')
                 + medidor("WhatsApp", res["whatsapp"], res["teto_whatsapp"], "teto mensal do enunciado; só no teste")
                 + medidor("Ligação do time", res["cs"], res["teto_cs"], "capacidade do time por mês; só no teste")
                 + medidor("Orçamento do mês", res["custo_reservado_mes_brl"], res["orcamento_mes_brl"], "reserva em regime (metade da carteira por mês) com resgate de 100%", brl)
                 + "</div>")
    tab = tabela(["Público", "Decisão", "Clientes", "Da base", "Por quê"], _decisoes(D), ["", "", "num", "num", ""])
    regra = R["politica_v2"]["regra"]
    fora = regra["fora"].removeprefix("fora do contato:").strip()
    itens = [("Cadência:", regra["cadencia"]), ("Cobertura:", regra["cobertura"]), ("Cupom:", regra["cupom"]), ("Canais escassos:", regra["canais"]),
             ("Renovação desligada:", regra["R"]), ("Sem contato:", fora)]
    regras = "".join(f'<li><b>{t}</b> {G.humanizar(v)}</li>' for t, v in itens)
    e5, lesao = R["experimentos_v2"]["e5"], R["politica_v2"]["oferta_pausa_lesao"]
    res_e5 = res.get("e5", {})
    extras = (cartao("O texto também é testado", f'<p class="vz-lead">{G.humanizar(e5["hipotese"][0].upper() + e5["hipotese"][1:])}. Metade da cobertura recebe o texto da IA '
                     f'({num(res_e5.get("E5-IA", 0))}) e metade o texto-padrão ({num(res_e5.get("E5-template", 0))}); decide a adesão ao desafio em 14 dias, com a saída em 60 dias como guarda '
                     f'(efeito de referência {e5["efeito_referencia"]}).</p>', "vz-bloco", rotulo="Teste E5 · conteúdo da mensagem")
              + cartao("Pausa da assinatura (opção de autoatendimento)", f'<p class="vz-lead">Para quem pede a pausa e declara o motivo, no topo do mensal ({num(lesao["n_ciclo_referencia"])} clientes por ciclo). '
                       f'{G.humanizar(lesao["status"][0].upper() + lesao["status"][1:])}.</p>', "vz-bloco", rotulo="Fora do ROI até haver teste"))
    return mo.vstack([
        mo.Html(pergunta(1, "Quem recebe o quê neste ciclo?",
                         f'Um score por assinante e três cortes decidem {num(k["n"])} pessoas: quem recebe o desafio, quem entra no teste do cupom e quem fica em silêncio. '
                         'Aperte Reproduzir e veja os mesmos pontos trocarem de lugar a cada regra.')),
        painel,
        mo.Html(cortes
                + cartao("Tetos e orçamento do ciclo", medidores, "vz-bloco",
                         rotulo=f'{res["unidade"]} · reserva {pct(res["fracao_orcamento_reservada_mes"], 0)} do orçamento mensal; o orçamento é teto, não meta')
                + cartao("Cada público tem uma decisão e um motivo", tab, "vz-bloco", rotulo="Quem recebe o quê")
                + extras
                + cartao("A regra em seis linhas", f'<ul class="vz-regras">{regras}</ul>', "vz-bloco", rotulo="Política v2")
                + fonte("Fonte: política v2 sobre o score de produção de 30/09 (notebook 17; chaves politica_v2.* e threshold.*). "
                        "Passe o mouse nos termos sublinhados para ver o nome técnico. Os testes têm leitura aos 60 dias.")),
    ], gap=1.0)
