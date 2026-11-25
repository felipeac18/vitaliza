"""Aba 4 · "O modelo é confiável?": AUC por dobra contra baselines, ROC, matriz por dobra, calibração, SHAP agrupado e erros."""
import marimo as mo

from vitaliza import glossario as G
from vitaliza.componentes import barra_h, cartao, dobra_rot, fonte, frase_precisao, grade_kpis, kpi, pergunta, precisao_variantes, tabela
from vitaliza.formatos import brl, dec, num, pct, texto
from vitaliza.tema import C

LGBM = "#3A5BD9"  # LightGBM é sempre azul (SISTEMA §3)
MODELOS = [("lgbm", "LightGBM (produção)", LGBM), ("logistica", "Regressão logística", "#0D1B2A"), ("calendario", "Só calendário", "#8A939C")]
# grupos do SHAP: tinta, azul, azul suave e tinta suave (sem verde, coral ou cinza, que têm outra função); texto da barra na cor de contraste
GRUPOS = {"calendário": ("Calendário", "tempo de casa, dias até a cobrança, plano", "#0D1B2A", "#FFFFFF"),
          "comportamento": ("Comportamento", "treinos, dias ativos, tendência, social", "#3A5BD9", "#FFFFFF"),
          "texto": ("Texto", "eventos e posts", "#A9B8F0", "#0D1B2A"), "pagamento": ("Pagamento", "recusas, canal de cobrança", "#4A5A68", "#FFFFFF")}
VAR_ROT = {"tempo_casa_meses": "Tempo de casa", "dias_ate_renovacao": "Dias até a cobrança", "posts_3m": "Posts no feed", "pct_ar_livre": "Treino ao ar livre",
           "canal_app_store": "Cobrança App Store", "dias_ult_mes_taxa": "Dias com treino no último mês", "dias_ate_evento": "Dias até o evento-alvo",
           "evento_futuro": "Evento-alvo marcado", "publico_P2": "Plano anual", "tendencia": "Tendência de uso"}


def _auc_dobras(V):
    """Intervalos de AUC por dobra e agregado, três modelos: o ponto é a estimativa e a linha é o IC95%."""
    linhas = [("A", dobra_rot(V, "A").capitalize(), lambda m: V["metricas"][m]["A"]), ("B", dobra_rot(V, "B").capitalize(), lambda m: V["metricas"][m]["B"]),
              ("C", dobra_rot(V, "C").capitalize(), lambda m: V["metricas"][m]["C"]), ("agregado", "Agregado (média ponderada)", lambda m: V["agregado"][m])]
    W, x0, x1, top = 640, 170, 620, 28
    X = lambda a: x0 + (a - 0.50) / 0.25 * (x1 - x0)
    g = [f'<line class="g" x1="{X(a)}" x2="{X(a)}" y1="{top - 8}" y2="{top + 4 * 58 - 12}"/><text x="{X(a)}" y="{top - 14}" text-anchor="middle">{dec(a)}</text>' for a in (0.5, 0.55, 0.6, 0.65, 0.7, 0.75)]
    out = [f'<svg viewBox="0 0 {W} {top + 4 * 58}" class="vz-svg" role="img" aria-label="AUC por dobra com intervalo de 95%">{"".join(g)}']
    for i, (cod, nome, get) in enumerate(linhas):
        y = top + i * 58 + 12
        out.append(f'<text class="rl{" ag" if cod == "agregado" else ""}" x="0" y="{y + 18}">{nome}</text>')
        for j, (m, _, cor) in enumerate(MODELOS):
            d = get(m)
            yy = y + j * 15
            lo, hi = d["auc_ic"]
            out.append(f'<line class="ic" style="--d:{0.15 * i + 0.08 * j:.2f}s;transform-origin:{X(d["auc"])}px {yy}px" x1="{X(lo):.1f}" x2="{X(hi):.1f}" y1="{yy}" y2="{yy}" stroke="{cor}"/>'
                       f'<circle cx="{X(d["auc"]):.1f}" cy="{yy}" r="{5 if cod == "agregado" else 4}" fill="{cor}"/>'
                       f'<text class="v" x="{X(hi) + 6:.1f}" y="{yy + 4}">{dec(d["auc"], 3)}</text>')
    out.append("</svg>")
    leg = "".join(f'<span class="vz-leg-i"><i style="background:{c}"></i>{n}</span>' for _, n, c in MODELOS)
    return "".join(out) + f'<div class="vz-leg">{leg}</div>'


def _roc(V):
    """Três ROCs (uma por dobra, mesmo tamanho): a curva é traçada do corte mais rígido ao mais frouxo; a diagonal é o acaso."""
    por = {(r["dobra"], r["modelo"]): r for r in V["roc"]}
    W, H, l, t, r_, b = 230, 214, 40, 10, 10, 40
    pw, ph = W - l - r_, H - t - b
    P = lambda x, y: f"{l + x * pw:.1f},{t + (1 - y) * ph:.1f}"  # noqa: E731
    out = []
    for cod in "ABC":
        svg = [f'<svg viewBox="0 0 {W} {H}" class="vz-svg roc" role="img" aria-label="Curva ROC, {dobra_rot(V, cod)}">',
               f'<rect class="fr" x="{l}" y="{t}" width="{pw}" height="{ph}"/>']
        for v in (0, 0.25, 0.5, 0.75, 1):
            x, y = l + v * pw, t + (1 - v) * ph
            svg.append(f'<line class="g" x1="{l}" x2="{l + pw}" y1="{y:.1f}" y2="{y:.1f}"/><text x="{l - 6}" y="{y + 3:.1f}" text-anchor="end">{dec(v, 2)}</text>'
                       f'<text x="{x:.1f}" y="{t + ph + 14}" text-anchor="middle">{dec(v, 2)}</text>')
        svg.append(f'<line class="dg" x1="{l}" y1="{t + ph}" x2="{l + pw}" y2="{t}"/>')
        for k, (m, cor) in enumerate([("calendario", "#8A939C"), ("lgbm", LGBM)]):
            r = por.get((cod, m))
            if not r:
                continue
            pts = " ".join(P(x, y) for x, y in zip(r["fpr"], r["tpr"]))
            svg.append(f'<polyline class="tr" pathLength="1" style="--d:{0.5 * k:.1f}s" points="{pts}" fill="none" stroke="{cor}" stroke-width="2.4"/>')
        svg.append(f'<text x="{l + pw / 2}" y="{H - 6}" text-anchor="middle" class="tit">falsos positivos (quem ficaria e foi marcado)</text>'
                   f'<text transform="translate(9 {t + ph / 2}) rotate(-90)" text-anchor="middle" class="tit">saídas pegas (recall)</text></svg>')
        a_l, a_c = por.get((cod, "lgbm"), {}).get("auc"), por.get((cod, "calendario"), {}).get("auc")
        out.append(f'<figure><figcaption>{dobra_rot(V, cod).capitalize()}<small>AUC {dec(a_l, 3) if a_l else "—"} · só calendário {dec(a_c, 3) if a_c else "—"}</small></figcaption>{"".join(svg)}</figure>')
    leg = ('<div class="vz-leg"><span class="vz-leg-i"><i style="background:#3A5BD9"></i>LightGBM (produção)</span><span class="vz-leg-i"><i style="background:#8A939C"></i>só calendário</span>'
           '<span class="vz-leg-i"><i style="background:#C43B15"></i>acaso (diagonal)</span></div>')
    return f'<div class="vz-roc">{"".join(out)}</div>{leg}'


def _confusao(V, R_):
    """Matriz de confusão do cupom em t*, por dobra, em pessoas (reescalada para os mensais operados) e lucro da decisão."""
    linhas = []
    for cod in "ABC":
        c = V["confusao"]["cupom"][cod]
        linhas.append([dobra_rot(V, cod).capitalize(), num(c["vp"]["n"]), num(c["fp"]["n"]), num(c["fn"]["n"]), num(c["vn"]["n"]), pct(c["precisao"], 1), pct(c["recall"], 1),
                       brl(c["soma_brl"])])
    cb = V["confusao"]["cobertura"]["C"]
    tcob = next(r for r in R_["threshold"]["tabela_cortes"] if r["corte"].startswith("Cobertura (p"))  # a mesma linha da aba 3
    linhas.append(["Cobertura · dobra 01/08 (controle)", num(cb["vp"]["n"]), num(cb["fp"]["n"]), num(cb["fn"]["n"]), num(cb["vn"]["n"]), pct(tcob["precisao"], 1), pct(tcob["recall"], 1),
                   brl(cb["soma_brl"])])
    return tabela(["Dobra", "Acertos (VP)", "Alarmes falsos (FP)", "Escapam (FN)", "Corretos fora (VN)", "Precisão", "Recall", "Soma em R$"], linhas,
                  ["", "num", "num", "num", "num", "num", "num", "num"]).replace('class="vz-t"', 'class="vz-t compacta"')


def _calibracao(R):
    V = R["validacao"]
    ant = R["backtest"]["calibracao_producao"]["antes"]["total"]["vies_pp"]
    dep = R["backtest"]["calibracao_producao"]["oof_global"]["total"]["vies_pp"]
    linhas = [barra_h("Antes da calibração (teste)", abs(ant), 8, f"{'+' if ant > 0 else ''}{dec(ant, 1)} p.p.", "#C43B15", 0.0, "o modelo superestimava o risco"),
              barra_h("Calibração de produção (fora da dobra)", abs(dep), 8, f"{dec(dep, 1)} p.p.", "#00876A", 0.2, "viés ≈ 0")]
    for i, t in enumerate(V["calibracao"]["transferencias"]):
        linhas.append(barra_h(f'Calibração da dobra {t["de"]} testada na {t["para"]}', abs(t["vies_pp_platt_k"]), 8, f'{"+" if t["vies_pp_platt_k"] > 0 else ""}{dec(t["vies_pp_platt_k"], 1)} p.p.',
                              "#C43B15" if abs(t["vies_pp_platt_k"]) > V["calibracao"]["gatilho"]["limiar_vies_pp"] else "#8A939C", 0.4 + 0.2 * i, f'taxa-base mudou {dec(t["drift_taxa_base_pp"], 1)} p.p.'))
    g = V["calibracao"]["gatilho"]
    return (f'<div class="vz-bhs">{"".join(linhas)}</div><p class="vz-lead">Gatilho de recalibração: refazer a calibração na última leitura do grupo de comparação quando |viés| passar de {dec(g["limiar_vies_pp"], 0)} p.p. '
            f'ou a taxa-base mudar mais de {dec(g["limiar_drift_pp"], 0)} p.p. entre ciclos. Nas dobras, o gatilho {"dispararia" if g["dispararia_nas_dobras"] else "não dispararia"}: '
            'o escore ordena bem, mas o nível absoluto precisa ser reajustado a cada leitura.</p>')


def _shap(V):
    sh = V["shap_agrupado"]
    part = sh["participacao"]["carteira_30_09"]
    bar = "".join(f'<div style="--w:{v * 100:.1f}%;background:{GRUPOS[k][2]};color:{GRUPOS[k][3]};--d:{0.12 * i:.2f}s" title="{GRUPOS[k][0]} {pct(v, 0)}"><span>{pct(v, 0)}</span></div>'
                  for i, (k, v) in enumerate(sorted(part.items(), key=lambda kv: -kv[1])))
    leg = "".join(f'<span class="vz-leg-i"><i style="background:{GRUPOS[k][2]}"></i><b>{GRUPOS[k][0]}</b> {pct(part[k], 0)} <small>{GRUPOS[k][1]}</small></span>'
                  for k in sorted(part, key=lambda k: -part[k]))
    top = sh["top10_variaveis_30_09"]
    mx = max(top.values())
    barras = "".join(barra_h(VAR_ROT.get(k, k), v, mx, dec(v, 2), LGBM, 0.06 * i) for i, (k, v) in enumerate(top.items()))
    return (f'<div class="vz-stack">{bar}</div><div class="vz-leg col">{leg}</div><p class="vz-lead">{G.humanizar(V["shap_agrupado"]["leitura"].replace("|SHAP|", "SHAP"))}</p>'
            f'<div class="vz-lbl" style="margin-top:12px">As dez variáveis que mais pesam (SHAP médio, em valor absoluto, na carteira de 30/09)</div><div class="vz-bhs">{barras}</div>')


def _erros(V, t_star):
    e = V["erros"]
    pm = e["cupom"]["perfil_medio"]
    rot = {"tempo_casa_meses": "Tempo de casa (meses)", "dias_ate_renovacao": "Dias até a cobrança", "dias_ativos_mes": "Dias ativos por mês", "tendencia": "Tendência de uso",
           "recusas_pagto_90d": "Recusas de pagamento", "posts_3m": "Posts em 3 meses"}
    linhas = [[rot[v], *[dec(pm[g][v], 2) for g in ("VP", "FP", "FN", "VN")]] for v in rot]
    tab = tabela(["Perfil médio (cupom em t*)", "Acertos (VP)", "Alarmes falsos (FP)", "Escapam (FN)", "Corretos fora (VN)"], linhas, ["", "num", "num", "num fn", "num"])
    fase = e["cupom"]["por_fase"]
    bars = "".join(barra_h(f'{k} ({pct(f["pct_dos_fn"], 0)} dos que escapam)', f["taxa_escape"] if f["taxa_escape"] else 0, 1, pct(f["taxa_escape"], 0) if f["taxa_escape"] is not None else "—",
                           "#C43B15", 0.1 * i) for i, (k, f) in enumerate(fase.items()))
    faz = "".join(f'<li><b>{k.replace("_", " ").replace("FN", "Quem escapa").replace("FP", "Alarme falso")}:</b> {G.humanizar(v)}</li>' for k, v in e["o_que_a_politica_faz"].items())
    return (f'<p class="vz-lead">{G.humanizar(e["leitura"])}</p>{tab}<div class="vz-lbl" style="margin-top:14px">No cupom (score ≥ {dec(t_star)}): quem escapa, por fase de tempo de casa (parcela das saídas que o corte não pega)</div>'
            f'<div class="vz-bhs">{bars}</div><details class="vz-det"><summary>O que a política faz com cada tipo de erro</summary><ul class="vz-regras">{faz}</ul></details>')


def vista(D):
    """Aba inteira: manchetes de validação e as seis provas do modelo (AUC, ROC, matriz, calibração, SHAP, erros)."""
    R = D.R
    V = R["validacao"]
    ag = V["agregado"]
    pv = precisao_variantes(R)
    kp = grade_kpis(
        kpi(G.termo("AUC", "AUC agregado (3 dobras)"), dec(ag["lgbm"]["auc"], 3), f'IC95% {dec(ag["lgbm"]["auc_ic"][0], 3)} a {dec(ag["lgbm"]["auc_ic"][1], 3)}; acaso = 0,500', True),
        kpi("Só calendário", dec(ag["calendario"]["auc"], 3), f'o comportamento acrescenta {dec(V["comportamento_acrescenta"]["dauc_agregado"], 3)} de AUC [{dec(V["comportamento_acrescenta"]["dauc_ic"][0], 3)}; {dec(V["comportamento_acrescenta"]["dauc_ic"][1], 3)}]'),
        kpi("Lift do topo 10%", f'{dec(ag["lgbm"]["lift_top10"], 2)}×', f'o topo 10% tem {dec(ag["lgbm"]["lift_top10"], 1)} vezes a taxa de saída média'),
        kpi("Precisão acima do corte do cupom", pct(pv["canonica"], 1),
            (f'IC95% {pct(V["precisao_cupom"]["manchete_ic"][0], 1)} a {pct(V["precisao_cupom"]["manchete_ic"][1], 1)}; ' if V.get("precisao_cupom", {}).get("manchete_ic") else "")
            + f'contra {pct(pv["break_even"], 1)} de ponto de equilíbrio ({pv["fonte_canonica"]})', tom="ok"),
    )
    ca = V["comportamento_acrescenta"]
    c_pos = V["cupom_dobras"]["por_dobra"][-1]["positivos"]
    honesto = "".join(f"<li>{t}</li>" for t in [
        f'O AUC de {dec(ag["lgbm"]["auc"], 2)} é de um modelo <b>moderado</b>: ordena bem o topo (lift {dec(ag["lgbm"]["lift_top10"], 1)}× nos 10% de maior risco), mas não separa quem sai de quem fica com folga.',
        f'O calendário sozinho já entrega {pct(ca["fracao_do_ganho_sobre_acaso"], 0)} do ganho sobre o acaso (quando a pessoa pode sair); o comportamento acrescenta {dec(ca["dauc_agregado"], 2)} de AUC e é a parte que o CRM move.',
        f"A dobra 01/08 (controle) tem só {num(c_pos)} saídas no topo operado, e a calibração de produção foi ajustada nesta mesma dobra: por isso o corte opera por percentil e tem gatilho de recalibração.",
        "O score diz <b>quando</b> e <b>quem</b>, não <b>por quê</b>: o efeito de cada oferta só o teste E1 mede. Não há uplift por pessoa.",
        f'Modelo desafiante testado e não adotado: {texto(R["desafiante"]["veredito"].split(". ")[0].replace("MANTÉM", "mantém"))}.'])
    return mo.vstack([
        mo.Html(pergunta(4, "O modelo é confiável?", "Validado no tempo, sem vazamento, contra baselines honestos. Confiável para ordenar e escolher o momento; menos para prometer o nível exato de cada risco.")),
        mo.Html(kp
                + cartao("AUC por dobra e agregado, contra os baselines", _auc_dobras(V) + '<p class="vz-lead">Cada linha é uma dobra temporal (treino antes do corte, teste depois). O ponto é o AUC; a linha, o intervalo de 95%. '
                         'O modelo supera a logística e o baseline de calendário em todas as dobras.</p>', "vz-bloco", rotulo="Poder de ordenação")
                + cartao("Curva ROC por dobra", _roc(V), "vz-bloco", rotulo="A curva é traçada do corte mais rígido ao mais frouxo; a diagonal é o acaso")
                + cartao("Matriz de confusão do cupom por dobra, e da cobertura", f'<div class="vz-scroll">{_confusao(V, R)}</div>'
                         f'<p class="vz-lead">{frase_precisao(R)}</p><p class="vz-lead">{G.humanizar(V["frase_precisao_recall"])}</p><p class="vz-lead">Mova o corte e veja a matriz mudar na aba <b>3 · O corte</b>.</p>',
                         "vz-bloco", rotulo="Trade-off precisão × recall")
                + cartao("O que o score entrega", f'<div class="vz-callout">{G.humanizar(V["tese_score"])}</div><p class="vz-lead">O ganho maior vem da regra econômica (não dar cupom a todos); o score soma ao escolher quem recebe o cupom.</p>', "vz-bloco", rotulo="Valor do modelo, sem exagero")
                + cartao("Calibração: o nível do risco", _calibracao(R), "vz-bloco", rotulo="Viés do risco previsto, em pontos percentuais")
                + cartao("O que o modelo olha", _shap(V), "vz-bloco", rotulo="Importância de variáveis (SHAP), em quatro grupos")
                + cartao("Onde o modelo erra", _erros(V, R["threshold"]["cupom"]["t_operacional"]), "vz-bloco", rotulo="Análise de erros")
                + cartao("O que dizer com honestidade", f'<ul class="vz-regras">{honesto}</ul>', "vz-bloco vz-honesto", rotulo="Limites")
                + fonte("Fonte: validacao.* e backtest.calibracao_producao (notebook 18; src/vitaliza/validacao.py). Dobras: 01/05, 01/06 e 01/08 (controle: só o braço controle da campanha, com peso amostral); "
                        "pré-registro das regras gravado antes de rodar.")),
    ], gap=1.0)
