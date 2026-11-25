"""Aba 3 · "Onde cortar o cupom?": slider do corte (widget), os três cortes lado a lado e o critério de escolha."""
import marimo as mo

from vitaliza.componentes import cartao, chip, fonte, pergunta, tabela
from vitaliza.formatos import brl, dec, num, pct


def vista(D, painel):
    """Aba inteira. `painel`: o widget `Corte` (o slider roda no navegador)."""
    th, pay = D.R["threshold"], D.R["payoff"]
    cup = th["cupom"]
    linhas = []
    for r in th["tabela_cortes"]:
        if r["camada"] == "canal" or r["corte"].startswith("Cobertura cortada") or "ingênua" in r["corte"]:
            continue
        t_op = r["camada"] == "cupom" and abs(r["score_min"] - cup["t_operacional"]) < 1e-9
        ic = f' <small>[{pct(r["precisao_ic"][0], 0)}; {pct(r["precisao_ic"][1], 0)}]</small>' if r.get("precisao_ic") else ""
        linhas.append([("<b>" if t_op else "") + r["corte"] + ("</b>" if t_op else ""), num(r["clientes_ciclo"]), pct(r["pct_ativos"], 1), pct(r["precisao"], 1) + ic,
                       pct(r["recall"], 0), brl(r["custo_fp_brl"] or 0), brl(r["perda_fn_liquida_brl"] or 0), brl(r["lucro_esperado_brl"]) if r.get("lucro_esperado_brl") is not None else "—"])
    tab = tabela(["Corte", "Clientes/ciclo", "% dos ativos", "Precisão", "Recall", "Custo dos alarmes falsos", "Perda líquida dos que escapam", "Lucro esperado"], linhas,
                 ["", "num", "num", "num", "num", "num", "num", "num"])
    crit = pay["criterios"]
    chips = "".join(chip(f'{n}: {dec(crit[k]["escolha"])}', "ok" if abs(crit[k]["escolha"] - cup["t_operacional"]) < 1e-9 else "")
                    for n, k in [("Laplace", "laplace"), ("Minimax regret", "minimax_regret"), ("Maximin", "maximin"), ("Maximax", "maximax")])
    a = cup["custo_falso_positivo_brl"]
    explica = (f'<p class="vz-lead">O desafio por e-mail e push custa centavos, então cobrir quase todo mundo compensa. O cupom é diferente: cada alarme falso queima '
               f'<b>{brl(a, 2)}</b> de resgate e o acerto só rende <b>{brl(cup["ganho_extra_acerto_brl"], 2)}</b> a mais que o desafio. Por isso há um corte interior: '
               f'o break-even de precisão é <b>{pct(cup["precisao_break_even"])}</b> e a fórmula dá t* = <b>{dec(cup["t_star_formula"], 3)}</b> (operado em {dec(cup["t_operacional"])}).</p>')
    return mo.vstack([
        mo.Html(pergunta(3, "Onde cortar o cupom?", "Mova o corte e veja o trade-off: mais precisão e menos cobertura de quem sairia, ou o contrário. O lucro mostra onde parar.")),
        painel,
        mo.Html(cartao("Por que o corte do cupom é alto e o da cobertura é baixo", explica + f'<div class="vz-callout">{th["frase_precisao_recall"]}</div>', "vz-bloco", rotulo="Precisão × recall, justificado na retenção")
                + cartao("Os cortes da política lado a lado", f'<div class="vz-scroll">{tab}</div>', "vz-bloco", rotulo="Um score, três cortes")
                + cartao("Como escolher sob incerteza", f'<p class="vz-lead">{pay["recomendacao"]["texto"]}</p><div class="vz-chips">{chips}</div>',
                         "vz-bloco", rotulo="Matriz de payoff: 27 estados do mundo × cortes do cupom")
                + fonte("Fonte: threshold.* e payoff.* (notebook 17); slider: dobra de 31/07 com peso IPW, reescalada para os mensais operados (grade_cortes.json). "
                        "O lucro do slider é o esperado na carteira de 30/09; o da matriz em R$ é o da dobra. Valores por ciclo de 60 dias.")),
    ], gap=1.0)
