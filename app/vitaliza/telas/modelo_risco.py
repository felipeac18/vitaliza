"""Tela Modelo de risco: matriz de confusão por fila e canal, calibração e SHAP global."""
import altair as alt
import marimo as mo
import pandas as pd

from vitaliza.formatos import brl, num, pct
from vitaliza.tema import C


def controles():
    """Seletores de tamanho da fila e canal. Devolve (fila_k, canal_k, vista)."""
    fila_k = mo.ui.radio({"300 · capacidade do CS": "300", "1.500 · teto do WhatsApp": "1500", "3.000 · e-mail + push": "3000"},
                         value="1.500 · teto do WhatsApp", inline=True, label="Tamanho da fila (os de maior risco primeiro)")
    canal_k = mo.ui.radio({"E-mail + push": "email_push", "WhatsApp": "whatsapp", "Ligação do CS": "ligacao_cs"},
                          value="WhatsApp", inline=True, label="Canal")
    return fila_k, canal_k, mo.vstack([fila_k, canal_k], gap=0.3)


def matriz(R, canal_k, fila_k):
    """Matriz de confusão, KPIs e curva precisão × recall."""
    _to = R["politica"]["trade_off_fila"]
    _d = _to["pontos"][fila_k.value]
    _c = _d["por_canal"][canal_k.value]
    _cel = ('<td style="padding:10px 14px;text-align:center;border-radius:10px;background:{bg}"><div style="font:800 26px Archivo;'
            'font-stretch:80%">{v}</div><div style="font-size:12px;color:#4A5A68">{t}</div></td>')
    _mat = ('<table style="border-collapse:separate;border-spacing:6px"><tr><th></th><th>Sai</th><th>Fica</th></tr>'
            '<tr><th style="text-align:right">Na fila</th>' + _cel.format(bg="#DDF3EA", v=num(_d["vp"]), t="acerto (VP)")
            + _cel.format(bg="#FBE7E1", v=num(_d["fp"]), t=f"falso positivo: {brl(_c['custo_contato_brl'], 2)} cada")
            + '</tr><tr><th style="text-align:right">Fora</th>' + _cel.format(bg="#FFF3D6", v=num(_d["fn"]), t="falso negativo: receita perdida")
            + _cel.format(bg="#F3F6F4", v=num(_d["vn"]), t="fica, sem contato") + "</tr></table>")
    _cor = C["retencao"] if _c["lucro_brl"] >= 0 else C["risco"]
    _kpis = (f'<div class="vz-grid">'
             f'<div class="vz-card"><div class="vz-lbl">Precisão</div><div class="vz-big">{pct(_d["precisao"], 0)}</div>'
             f'<div class="vz-lead">da fila sairia; o canal só paga acima de {pct(_c["precisao_break_even"], 1)}</div></div>'
             f'<div class="vz-card"><div class="vz-lbl">Recall</div><div class="vz-big">{pct(_d["recall"], 0)}</div>'
             f'<div class="vz-lead">de quem sai entra na fila; fora dela ficam {brl(_d["ltv_fn_brl"])} de LTV</div></div>'
             f'<div class="vz-card"><div class="vz-lbl">R$ esperado da fila</div><div class="vz-big" style="color:{_cor}">{brl(_c["lucro_brl"])}</div>'
             f'<div class="vz-lead">benefício dos acertos − {brl(_c["custo_fila_brl"])} de contato e fadiga</div></div></div>')
    _cv = pd.DataFrame(_to["curva"])
    _pt = pd.DataFrame([{"recall": _d["recall"], "precisao": _d["precisao"], "rot": fila_k.value}])
    _be = pd.DataFrame([{"y": _c["precisao_break_even"], "t": f"mínimo para pagar: {_c['nome']}"}])
    _ch = (alt.Chart(_cv).mark_line(color=C["valor"], strokeWidth=2.5).encode(
        x=alt.X("recall:Q", title="recall (quem sai e entra na fila)", axis=alt.Axis(format=".0%")),
        y=alt.Y("precisao:Q", title="precisão (da fila, quem sairia)", axis=alt.Axis(format=".0%"), scale=alt.Scale(domain=[0, 0.8])))
        + alt.Chart(_be).mark_rule(strokeDash=[5, 4], color=C["risco"]).encode(y="y:Q")
        + alt.Chart(_pt).mark_point(size=160, filled=True, color=C["ink"]).encode(x="recall:Q", y="precisao:Q")
        ).properties(width="container", height=260, title=alt.Title("Precisão × recall ao longo da fila",
                                                                     subtitle="Linha tracejada: precisão mínima para o canal escolhido pagar o contato"))
    _esc = _to["escolhido"]
    return mo.vstack([
        mo.Html('<div class="vz-h2">Matriz de confusão e o trade-off em R$</div><p class="vz-lead">Escolha o tamanho da fila e o canal. '
                'Cada falso positivo custa o contato e a fadiga; cada falso negativo é a receita de quem sai sem ser chamado. '
                f'A política usa e-mail + push até o pico ({pct(_esc["frac"], 0)} da coorte, recall de {pct(_esc["recall"], 0)}): '
                'o contato é barato, então vale o recall. A ligação do CS só pagaria com precisão acima de '
                f'{pct(_to["pontos"]["300"]["por_canal"]["ligacao_cs"]["precisao_break_even"], 0)}.</p>'),
        mo.Html(f'<div class="vz-grid"><div class="vz-card">{_mat}</div></div>'), mo.Html(_kpis), mo.as_html(_ch),
        mo.Html('<div class="vz-src">Fonte: results.politica.trade_off_fila (notebook 12, seção e), teste fora do tempo de 31/07 com peso '
                'IPW; mesmas contagens de backtest.pontos_operacao. Valor de um acerto = efeito do desafio × LTV de 12 meses [H].</div>'),
    ], gap=0.8)


def calibracao(R):
    """Calibração antes da recalibração, SHAP global e pontos de operação."""
    _b = R["backtest"]
    _cal = pd.DataFrame(_b["curva_calibracao"])
    _cal = _cal[_cal.modelo == "lgbm"]
    _lim = alt.Chart(pd.DataFrame({"x": [0, 0.45], "y": [0, 0.45]})).mark_line(strokeDash=[4, 4], color=C["muted"]).encode(x="x:Q", y="y:Q")
    _c = alt.Chart(_cal, title=alt.Title("Antes da recalibração, o modelo superestimava o nível do risco",
                                          subtitle="Previsto × observado por decil, teste fora do tempo; corrigido na produção (decisão 41)")).mark_line(
        point=True).encode(x=alt.X("p_media:Q", title="risco previsto", axis=alt.Axis(format=".0%")),
                           y=alt.Y("taxa_obs:Q", title="saída observada", axis=alt.Axis(format=".0%")),
                           color=alt.Color("publico:N", scale=alt.Scale(range=[C["valor"], C["pulso"]]), title="público"))
    _ROT = {"tempo_casa_meses": "Tempo de casa", "dias_ate_renovacao": "Dias até a renovação", "posts_3m": "Posts no feed (3m)",
            "pct_ar_livre": "% treino ao ar livre", "canal_app_store": "Cobrança App Store", "dias_ult_mes_taxa": "Dias ativos no último mês",
            "dias_ate_evento": "Dias até o evento-alvo", "publico_P2": "Plano anual", "evento_futuro": "Tem evento-alvo com data",
            "tendencia": "Tendência de uso", "minutos_mes": "Minutos por mês", "desligou_antes": "Já desligou a renovação antes",
            "lesao_posts_90d": "Post de lesão (90d)", "evento_passou_90d": "Evento passou (90d)"}
    _s = pd.DataFrame([{"f": k.replace("x_", ""), "v": v} for k, v in _b["shap_global"].items()]).nlargest(10, "v")
    _s["nome"] = _s.f.map(lambda f: _ROT.get(f, f))
    _s["origem"] = _s.f.isin(["dias_ate_evento", "evento_futuro", "lesao_posts_90d", "evento_passou_90d"]).map(
        {True: "vem do texto (onboarding e posts)", False: "comportamento e cadastro"})
    _sh = alt.Chart(_s, title=alt.Title("Calendário e engajamento social puxam o risco; o texto entra no top 10",
                                         subtitle="Importância média |SHAP| do LightGBM")).mark_bar(cornerRadiusEnd=6).encode(
        y=alt.Y("nome:N", sort="-x", title=None), x=alt.X("v:Q", title="|SHAP| médio", axis=alt.Axis(format=".2f")),
        color=alt.Color("origem:N", title=None, scale=alt.Scale(range=[C["neutro"], C["vital_strong"]]))).properties(width="container", height=290)
    _op = _b["pontos_operacao"]["total"]

    def _card(t, d):
        return (f'<div class="vz-card"><div class="vz-lbl">{t}</div><div style="font:800 36px Archivo;font-stretch:75%">{pct(d["precisao"], 0)}</div>'
                f'<div class="vz-lead">saem de fato (precisão) · pegam {pct(d["recall"], 0)} de quem sai (recall)</div></div>')

    return mo.vstack([
        mo.Html('<div class="vz-h2">O risco ordena a fila, e a ponta da fila acerta</div>'
                '<p class="vz-lead">Backtest com cortes de jan a mai/26; teste em 31/07 só no grupo controle da campanha (IPW). '
                f'AUC {_b["teste"]["lgbm"]["ipw"]["total"]["auc"]:.3f}'.replace(".", ",") + ' no teste completo.</p>'),
        mo.Html('<div class="vz-grid">' + _card("Top 300 · capacidade do CS", _op["top_300_cs"])
                + _card("Top 1.500 · teto de WhatsApp", _op["top_1500_whatsapp"]) + "</div>"),
        mo.as_html((_lim + _c).properties(width="container", height=300)), mo.as_html(_sh),
        mo.Html('<div class="vz-src">Fonte: outputs/results/backtest.json (teste, pontos_operacao, curva_calibracao, shap_global).</div>'),
    ], gap=0.8)
