"""Gráficos 2D do palco, gerados no build a partir de numeros.json / series.json (nenhum número digitado).
Uso nos parciais: [[grafico nome passo]] → SVG com data-passo/data-fx (a linha do tempo anima).
Cada função devolve (svg, chaves_usadas). Mapeamento de cada um está no docstring."""
import json

COR = {"sol": "#FFD25E", "vital": "#1FD69B", "pulso": "#FF7563", "dinheiro": "#7C96FF", "neutro": "#7F93A3", "texto": "#EEF3F1", "sec": "#A9B8C4", "borda": "#24364A"}


def br(v, d=2):
    return f"{v:.{d}f}".replace(".", ",")


def _txt(x, y, s, cor="sec", tam=22, anc="start", peso=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" fill="{COR[cor]}" font-size="{tam}" font-weight="{peso}" text-anchor="{anc}">{s}</text>'


def dobras(N, S, passo):
    """AUC por dobra fora do tempo (A, B, C) e agregado, com IC95%: ponto = AUC, barra = IC; cor = modelo.
    Prova: o LightGBM fica acima da logística e do baseline só-calendário em todas as dobras."""
    W, H, x0, x1, y0, y1 = 820, 420, 90, 800, 360, 40
    lo, hi = 0.56, 0.74
    Y = lambda v: y0 - (v - lo) / (hi - lo) * (y0 - y1)
    cats = [("A", "01/05"), ("B", "01/06"), ("C", "01/08"), ("agregado", "agregado")]
    X = lambda i: x0 + 60 + i * (x1 - x0 - 120) / 3
    mods = [("calendario", "neutro", "só calendário", -22), ("logistica", "dinheiro", "logística", 0), ("lgbm", "sol", "LightGBM", 22)]
    out, usadas = [], []
    for v in (0.6, 0.65, 0.7):
        out.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{COR["borda"]}" stroke-width="2"/>' + _txt(x0 - 12, Y(v) + 7, br(v), anc="end"))
    for i, (c, nome) in enumerate(cats):
        out.append(_txt(X(i), y0 + 40, nome, "texto" if c == "agregado" else "sec", 22, "middle", 600 if c == "agregado" else 400))
    for k, (m, cor, rot, dx) in enumerate(mods):
        g = [f'<g data-passo="{passo}" data-atraso="{k * 350}" data-fx="escala">']
        for i, (c, _) in enumerate(cats):
            ch = f"validacao.agregado.{m}" if c == "agregado" else f"validacao.metricas.{m}.{c}"
            auc, ic = N.get(ch + ".auc"), [N.get(ch + ".auc_ic.0"), N.get(ch + ".auc_ic.1")]
            usadas += [ch + ".auc"]
            if auc is None:
                continue
            x = X(i) + dx
            if ic[0] is not None:
                g.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{Y(ic[0]):.1f}" y2="{Y(ic[1]):.1f}" stroke="{COR[cor]}" stroke-width="4"/>')
            g.append(f'<circle cx="{x:.1f}" cy="{Y(auc):.1f}" r="{9 if m == "lgbm" else 7}" fill="{COR[cor]}"/>')
            if m == "lgbm":
                g.append(_txt(x + 14, Y(auc) + 7, br(auc, 3), "sol", 22, "start", 700))
        g.append(_txt(x1 - 10, 40 + k * 30, rot, cor, 22, "end", 600))
        g.append("</g>")
        out.append("".join(g))
    return f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-hidden="true">{"".join(out)}</svg>', usadas


def linha_tempo(N, S, passo):
    """Dobras no tempo: barra verde = meses de treino; muro = o corte; quadrado = mês de teste (rótulo de 60 dias).
    Prova: nada posterior ao corte entra no treino; 01/07 fica fora (campanha)."""
    meses = ["fev", "mar", "abr", "mai", "jun", "jul", "ago", "set"]
    W, H, x0, dx = 820, 250, 120, 85
    out, usadas = [], []
    for j, m in enumerate(meses):
        out.append(_txt(x0 + j * dx + dx / 2, 30, m, "sec", 20, "middle"))
    for i, d in enumerate("ABC"):
        y = 60 + i * 62
        corte = N.get(f"validacao.dobras.{d}.corte", "")
        usadas.append(f"validacao.dobras.{d}.corte")
        mi = {"05": 3, "06": 4, "08": 6}.get(corte[5:7], 0)
        out.append(f'<g data-passo="{passo}" data-atraso="{i * 300}" data-fx="clip" data-dur="900">' + _txt(x0 - 14, y + 30, f"dobra {d}", "texto", 22, "end", 600) +
                   f'<rect x="{x0}" y="{y + 6}" width="{(mi) * dx - 8:.0f}" height="34" rx="6" fill="{COR["vital"]}" fill-opacity=".75"/>' +
                   f'<rect x="{x0 + mi * dx - 4:.0f}" y="{y - 2}" width="6" height="50" fill="{COR["texto"]}"/>' +
                   f'<rect x="{x0 + mi * dx + 8:.0f}" y="{y + 6}" width="{dx * 2 - 16:.0f}" height="34" rx="6" fill="{COR["sol"]}" fill-opacity=".85"/></g>')
    out.append(f'<g data-passo="{passo}" data-atraso="1000"><rect x="{x0 + 5 * dx + 4}" y="48" width="{dx - 8}" height="{3 * 62}" rx="6" fill="{COR["pulso"]}" fill-opacity=".14" stroke="{COR["pulso"]}" stroke-dasharray="6 6"/>'
               + _txt(x0 + 5.5 * dx, 244, "01/07 fora: campanha", "pulso", 20, "middle", 600) + "</g>")
    return f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-hidden="true">{"".join(out)}</svg>', usadas


def shap_grupos(N, S, passo):
    """Participação de cada grupo de variáveis no |SHAP| (carteira 30/09): barra = participação.
    Prova: calendário ≈ comportamento; só o comportamento é acionável pelo CRM."""
    grupos = [("calendário", "neutro", "quando"), ("comportamento", "vital", "por quê"), ("texto", "dinheiro", "cadastro"), ("pagamento", "dinheiro", "canal")]
    W, H, x0 = 820, 300, 230
    out, usadas = [], []
    for i, (g, cor, leg) in enumerate(grupos):
        k = f"validacao.shap_agrupado.participacao.carteira_30_09.{g}"
        v = N.get(k); usadas.append(k)
        if v is None:
            continue
        y = 20 + i * 70
        out.append(f'<g data-passo="{passo}" data-atraso="{i * 200}" data-fx="clip" data-dur="800" {"data-calendario" if g == "calendário" else ""}>' + _txt(x0 - 14, y + 34, g, "texto", 24, "end", 600) +
                   f'<rect x="{x0}" y="{y + 8}" width="{v * 760:.0f}" height="40" rx="6" fill="{COR[cor]}"/>' +
                   _txt(x0 + v * 760 + 12, y + 36, f"{round(v * 100)}% · {leg}", "sec", 22) + "</g>")
    return f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-hidden="true">{"".join(out)}</svg>', usadas


def erros_persona(N, S, passo):
    """Antes da calibração: risco previsto (anel) × saída observada (ponto) por persona, na dobra de teste.
    Prova: o modelo cru superestimava todas as personas; o Platt corrige o nível (viés total no rodapé)."""
    lst = S.get("erros_persona", [])
    W, H, x0, lo, hi = 820, 60 + 56 * len(lst), 300, 0.05, 0.25
    X = lambda v: x0 + (v - lo) / (hi - lo) * 480
    out = [_txt(X(0.1), 26, "10%", "sec", 20, "middle"), _txt(X(0.2), 26, "20%", "sec", 20, "middle")]
    for i, e in enumerate(lst):
        y = 60 + i * 56
        out.append(f'<g data-passo="{passo}" data-atraso="{i * 200}" data-fx="escala">' + _txt(x0 - 14, y + 8, e["persona"], "texto", 22, "end", 600) +
                   f'<line x1="{X(e["taxa_obs"]):.1f}" x2="{X(e["p_media"]):.1f}" y1="{y}" y2="{y}" stroke="{COR["pulso"]}" stroke-width="4"/>' +
                   f'<circle cx="{X(e["taxa_obs"]):.1f}" cy="{y}" r="9" fill="{COR["texto"]}"/><circle cx="{X(e["p_media"]):.1f}" cy="{y}" r="9" fill="none" stroke="{COR["pulso"]}" stroke-width="4"/></g>')
    return f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-hidden="true">{"".join(out)}</svg>', ["backtest.erros_persona"]


def placar(N, S, passo):
    """AUC na arena: LightGBM × LLMs sem treino. Barra = AUC (0,5 = acaso). Prova: nenhum LLM chega perto do modelo treinado."""
    mods = [("lgbm", "LightGBM calibrado", "sol"), ("jev", "Jev", "neutro"), ("gpt", "GPT-6 Luna", "neutro"), ("gemini", "Gemini Flash Lite", "neutro"), ("haiku", "Claude Haiku", "neutro")]
    W, x0, out, usadas, i = 820, 260, [], [], 0
    for m, rot, cor in mods:
        k = f"torneio_risco.placar.{m}.auc_cru"; v = N.get(k)
        if v is None:
            continue
        usadas.append(k); y = 10 + i * 54; i += 1
        out.append(f'<g data-passo="{passo}" data-atraso="{i * 150}" data-fx="clip" data-dur="700">' + _txt(x0 - 14, y + 30, rot, "texto", 22, "end", 600) +
                   f'<rect x="{x0}" y="{y + 6}" width="{(v - 0.5) * 2400:.0f}" height="34" rx="6" fill="{COR[cor]}"/>' + _txt(x0 + (v - 0.5) * 2400 + 10, y + 32, br(v, 3), "texto", 22) + "</g>")
    return f'<svg viewBox="0 0 {W} {10 + i * 54}" width="{W}" height="{10 + i * 54}" aria-hidden="true">{"".join(out)}<text x="{x0}" y="{i * 54 + 6}" fill="{COR["sec"]}" font-size="20">0,5 = acaso</text></svg>', usadas


FUNCOES = {"dobras": dobras, "linha_tempo": linha_tempo, "shap_grupos": shap_grupos, "erros_persona": erros_persona, "placar": placar}
