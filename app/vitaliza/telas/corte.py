"""Aba 3 · "Onde cortar o cupom?": slider do corte (widget), os três cortes lado a lado e o critério de escolha."""
import marimo as mo

from vitaliza import glossario as G
from vitaliza.componentes import cartao, fonte, frase_precisao, pergunta, tabela
from vitaliza.formatos import brl, dec, num, pct

_CRITERIOS = [("Laplace", "laplace", "média entre todos os cenários: escolhe o corte com melhor resultado médio"),
              ("Arrependimento mínimo", "minimax_regret", "escolhe o corte que menos se arrepende de ter escolhido, no pior cenário"),
              ("Cauteloso (maximin)", "maximin", "escolhe o corte que perde menos no pior cenário: o mais conservador"),
              ("Otimista (maximax)", "maximax", "escolhe o corte que ganha mais no melhor cenário: o mais arriscado")]


def vista(D, painel):
    """Aba inteira. `painel`: o widget `Corte` (o slider roda no navegador)."""
    R = D.R
    th, pay = R["threshold"], R["payoff"]
    cup = th["cupom"]
    linhas = []
    for r in th["tabela_cortes"]:
        if r["camada"] == "canal" or r["corte"].startswith("Cobertura cortada") or "ingênua" in r["corte"]:
            continue
        t_op = r["camada"] == "cupom" and abs(r["score_min"] - cup["t_operacional"]) < 1e-9
        ic = f' <small>[{pct(r["precisao_ic"][0], 0)}; {pct(r["precisao_ic"][1], 0)}]</small>' if r.get("precisao_ic") else ""
        nome = G.humanizar(r["corte"].replace("p ≥ p*_cob", "p*_cob")).replace("(t*)", "(" + G.termo("t*", "corte do cupom") + ")")
        linhas.append([("<b>" if t_op else "") + nome + ("</b>" if t_op else ""), num(r["clientes_ciclo"]), pct(r["pct_ativos"], 1), pct(r["precisao"], 1) + ic,
                       pct(r["recall"], 0), brl(r["custo_fp_brl"] or 0), brl(r["perda_fn_liquida_brl"] or 0), brl(r["lucro_esperado_brl"]) if r.get("lucro_esperado_brl") is not None else "—"])
    tab = tabela(["Corte", "Clientes", "% da base", "Precisão", "Recall", "Alarmes falsos (custo)", "Escapam (perda)", "Lucro esperado"], linhas,
                 ["", "num", "num", "num", "num", "num", "num", "num"]).replace('class="vz-t"', 'class="vz-t compacta"')
    crit = pay["criterios"]
    chips = "".join(f'<span class="vz-chip {"ok" if abs(crit[k]["escolha"] - cup["t_operacional"]) < 1e-9 else ""}" title="{dica}">{n}: {dec(crit[k]["escolha"])}</span>' for n, k, dica in _CRITERIOS)
    fp, ganho, be = cup["custo_falso_positivo_brl"], cup["ganho_extra_acerto_brl"], cup["precisao_break_even"]
    explica = (f'<p class="vz-lead">O desafio por e-mail e push custa centavos, então cobrir quase todo mundo compensa. O cupom é diferente: o resgate de <b>{brl(fp, 2)}</b> é pago em '
               f'<b>todo</b> cupom, inclusive no de quem acerta, e o acerto só rende <b>{brl(ganho, 2)}</b> a mais que o desafio. Por isso há um corte interior.</p>'
               f'<div class="vz-callout"><b>Ponto de equilíbrio de {pct(be)}:</b> o cupom só se paga se pelo menos {pct(be, 0)} de quem o recebe sairia de verdade '
               f'(resgate {brl(fp, 2)} ÷ ganho extra {brl(ganho, 2)} ≈ {pct(fp / ganho, 0)}, ajustado pelo valor de reter de cada cliente). A fórmula dá o corte {G.termo("t*", "t*")} = {dec(cup["t_star_formula"], 3)}; '
               f'operamos em {dec(cup["t_operacional"])}.</div><p class="vz-lead" style="margin-top:10px">{frase_precisao(R)}</p>')
    return mo.vstack([
        mo.Html(pergunta(3, "Onde cortar o cupom?", "Mova o corte e veja o trade-off: mais precisão e menos cobertura de quem sairia, ou o contrário. O lucro mostra onde parar.")),
        painel,
        mo.Html(cartao("Por que o corte do cupom é alto e o da cobertura é baixo", explica + f'<div class="vz-callout">{G.humanizar(th["frase_precisao_recall"])}</div>', "vz-bloco", rotulo="Precisão × recall, justificado na retenção")
                + cartao("Os cortes da política lado a lado", f'<div class="vz-scroll">{tab}</div>', "vz-bloco", rotulo="Um score, três cortes")
                + cartao("Como escolher sob incerteza", f'<p class="vz-lead">{G.humanizar(pay["recomendacao"]["texto"])}</p><div class="vz-chips">{chips}</div>'
                         '<p class="vz-src">Passe o mouse em cada critério para ver o que ele faz.</p>', "vz-bloco", rotulo="Matriz de payoff: 27 estados do mundo × cortes do cupom")
                + fonte("Fonte: threshold.* e payoff.* (notebook 17); slider: dobra 01/08 (controle, peso amostral) reescalada para os mensais operados (grade_cortes.json). "
                        "O lucro do slider é o esperado na carteira de 30/09; o da matriz em R$ é o da dobra 01/08 (controle). Valores por ciclo de 60 dias.")),
    ], gap=1.0)
