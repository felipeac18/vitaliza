"""Tela Segmentos de risco: matriz de intervenção, previsto × observado e fase de tempo de casa."""
import altair as alt
import marimo as mo
import pandas as pd

from vitaliza.componentes import ESTILO, selo_faixa
from vitaliza.formatos import brl_mil, num, pct
from vitaliza.tema import C


def vista(R, SEGS):
    """Conteúdo da aba."""
    _sg = R["segmentos"]
    _ps = (R.get("plano_s10", {}).get("segmentos") or {}).get("por_id", {})
    _al = _sg["alinhamento"]
    _alto = _sg["faixas"]["alto"]

    def _k(n, t, s):
        return (f'<div class="vz-card"><div class="vz-lbl">{t}</div><div style="font:800 32px/1.1 Archivo;font-stretch:75%;margin:6px 0 4px">{n}</div>'
                f'<div class="vz-lead" style="margin:0">{s}</div></div>')

    _cards = ('<div class="vz-grid">'
              + _k(num(_sg["n_segmentos"]), "Segmentos", "as 4 personas, a modalidade principal de quem tem rotina firme e o tipo de corredor")
              + _k(pct(_alto["pct_base"], 0) + " → " + pct(_alto["pct_valor_em_risco"], 0), "Faixa de risco alta",
                   f'{len(_alto["segmentos"])} segmentos somam {pct(_alto["pct_base"], 0)} da base e {pct(_alto["pct_valor_em_risco"], 0)} do valor em risco')
              + _k(str(round(_sg["previsto_x_observado_spearman"]["todos"], 2)).replace(".", ","), "Previsto × observado",
                   "quanto a ordem do risco previsto por segmento acompanha a saída observada (1 = igual)")
              + "</div>")

    def _linha(x):
        _e = (_ps.get(x["segmento_id"]) or {}).get("P1", {})
        _mde = (f'{num(_e.get("e1_a", 0))} × {num(_e.get("e1_b", 0))}'
                + (f' · detecta {str(round(_e["e1_mde_pp"], 1)).replace(".", ",")} p.p. numa onda' if _e.get("e1_mde_pp") else " · sem leitura"))
        return (f'<tr><td><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{x["cor"]};margin-right:8px"></span>'
                f'<b>{x["segmento"]}</b><div class="vz-sub">{x["quem"]}</div></td>'
                f'<td>{selo_faixa(x["faixa"])}</td><td class="r">{num(x["n"])}</td>'
                f'<td class="r">{pct(x["p_P1"], 0)} · {pct(x["p_P2"], 0)}</td><td class="r">{brl_mil(x["valor_em_risco_brl"])}</td>'
                f'<td class="r">{num(x["contatados"])}</td><td class="r">{brl_mil(x["ganho_esperado_brl"])}</td>'
                f'<td>{x["gancho"]}<div class="vz-sub">Tom: {x["tom"]}</div></td>'
                f'<td>{x["driver"]}<div class="vz-sub">Teste: {x["teste"]} No mensal, desafio × cupom: {_mde}</div></td></tr>')

    _tabela = ('<style>.vz-seg{width:100%;border-collapse:collapse;font-size:14px;background:#fff;border-radius:16px;overflow:hidden}'
               f'.vz-seg th{{text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:{C["muted"]};padding:10px 10px;border-bottom:2px solid {C["line"]};vertical-align:bottom}}'
               f'.vz-seg td{{padding:10px 10px;border-bottom:1px solid {C["line"]};vertical-align:top}}'
               '.vz-seg td.r,.vz-seg th.r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}'
               f'.vz-sub{{color:{C["muted"]};font-size:13px;margin-top:3px}}.vz-scroll{{overflow-x:auto;border:1px solid {C["line"]};border-radius:16px}}</style>'
               '<div class="vz-scroll"><table class="vz-seg"><tr><th>Segmento</th><th>Faixa</th><th class="r">Clientes</th>'
               '<th class="r">Risco médio<br>mensal · anual</th><th class="r">Valor em risco</th><th class="r">Contatados<br>nesta onda</th>'
               '<th class="r">Ganho esperado</th><th>Como falar: gancho e tom</th><th>Por que sai [H] e como testamos</th></tr>'
               + "".join(_linha(x) for x in SEGS) + "</table></div>")

    # ---- segundo eixo: fase de tempo de casa
    _tc = _sg.get("tempo_de_casa") or {}
    _fases_ui = mo.Html("")
    if _tc:
        _fs = _tc["fases"]
        _hj = _tc["hoje_0930"]
        _pf = (R.get("plano_s10", {}).get("segmentos") or {}).get("fases", {}).get("por_fase", {})

        def _cel(sid, f):
            c = _tc["por_segmento"][sid]["P1"][f]
            if c.get("taxa") is None:
                return '<td class="r" style="color:#8A939C">poucos casos</td>'
            return f'<td class="r" style="background:rgba(196,59,21,{min(c["taxa"] * 1.7, .8):.2f})"><b>{pct(c["taxa"], 0)}</b></td>'

        _mapa = ('<div class="vz-scroll"><table class="vz-seg"><tr><th>Segmento</th>'
                 + "".join(f'<th class="r">{f.split(" (")[0]}<br>{f.split("(")[1].rstrip(")")}</th>' for f in _fs) + "</tr>"
                 + "".join(f'<tr><td><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{x["cor"]};margin-right:8px"></span>'
                           f'<b>{x["segmento"]}</b></td>' + "".join(_cel(x["segmento_id"], f) for f in _fs) + "</tr>" for x in SEGS)
                 + '<tr><td><b>Todos no plano mensal</b></td>'
                 + "".join(f'<td class="r"><b>{pct(_tc["fase_publico"]["P1"][f]["taxa"], 0)}</b></td>' for f in _fs) + "</tr></table></div>")
        _f0 = _fs[0]
        _kf = ('<div class="vz-grid">'
               + _k(str(round(_tc["razao_chegando_veterano"]["P1"], 1)).replace(".", ",") + "×", "Quem chega × veterano",
                    "quem assina há até 6 meses sai mais que quem está há 2 anos ou mais (plano mensal)")
               + _k(pct(_hj[_f0]["pct_base"], 0) + " → " + pct(_hj[_f0]["pct_valor_em_risco"], 0), "Quem está chegando",
                    f'{pct(_hj[_f0]["pct_base"], 0)} da base e {pct(_hj[_f0]["pct_valor_em_risco"], 0)} do valor em risco')
               + _k(pct(_al["eta2_score"]["P1"]["segmento_11"], 0) + " → " + pct(_tc["eta2_score"]["P1"]["segmento_x_fase"], 0), "Os dois eixos juntos",
                    "quanto da variação do risco previsto o segmento explica sozinho e junto com a fase")
               + "</div>")
        _como = ("".join(f'<li><b>{v["nome"]}</b> ({v["faixa_meses"]}; {num(v["n"])} clientes, {num(v["contatados"])} contatados): '
                         f'{v["gancho"]} {v["tom"]} Frequência: {v["frequencia"]}</li>' for v in _pf.values()))
        _fases_ui = mo.Html(
            '<div class="vz-h2" style="margin-top:8px">Segundo eixo: há quanto tempo a pessoa é assinante</div>'
            '<p class="vz-lead">Ser ativo há duas semanas é diferente de ser ativo há dois anos. O segmento diz o que a pessoa faz; '
            'a fase diz há quanto tempo ela está na casa. O tempo de casa já está dentro do score (é o fator de maior peso), então a '
            'regra de quem contatar não muda: a fase muda a leitura, a prioridade dentro do segmento e o tom.</p>' + _kf
            + '<p class="vz-lead" style="margin-top:12px"><b>Mapa segmento × fase:</b> de cada 100 assinantes do plano mensal, quantos saíram em 60 dias '
            '(cortes de jan a mai/26). "Poucos casos" = menos de 100 pessoas na célula.</p>' + _mapa
            + (f'<p class="vz-lead" style="margin-top:12px"><b>O que muda na conversa, por fase (hipóteses [H], lidas no teste E1):</b></p><ul class="vz-lead">{_como}</ul>' if _como else "")
            + f'<p class="vz-lead"><b>Cuidado com o Corredor de prova:</b> {pct(_tc["corredor_de_prova"]["pct_por_fase"][_f0], 0)} dele está chegando, '
            'então parte do seu risco é risco de recém-chegado. Mesmo assim ele sai mais que os demais corredores na mesma fase '
            f'({pct(_tc["corredor_de_prova"]["comparacao_chegando"]["P1"]["prova_chegando"]["taxa"], 0)} contra '
            f'{pct(_tc["corredor_de_prova"]["comparacao_chegando"]["P1"]["demais_corredores_chegando"]["taxa"], 0)}).</p>')

    _df = pd.DataFrame([{"segmento": x["segmento"], "plano": nome, "previsto": x[f"p_{pb}"], "cor": x["cor"],
                         "observado": (x.get(f"churn_hist_{pb}") or {}).get("taxa")}
                        for x in SEGS for pb, nome in [("P1", "Mensal"), ("P2", "Anual")]]).dropna()
    _ordem = [x["segmento"] for x in SEGS]
    _base = alt.Chart(_df[_df.plano == "Mensal"], title=alt.Title(
        "Onde o risco mora: o previsto pelo modelo e o que aconteceu, por segmento",
        subtitle="Plano mensal. Barra = risco médio previsto em 30/09; traço = saída observada em 60 dias (cortes de jan a mai/26)"))
    _bar = _base.mark_bar(cornerRadiusEnd=5, height=16).encode(
        y=alt.Y("segmento:N", sort=_ordem, title=None), x=alt.X("previsto:Q", title="% que sai em 60 dias", axis=alt.Axis(format=".0%")),
        color=alt.Color("cor:N", scale=None), tooltip=["segmento", alt.Tooltip("previsto:Q", format=".1%"), alt.Tooltip("observado:Q", format=".1%")])
    _tick = _base.mark_tick(thickness=3, size=22, color=C["ink"]).encode(y=alt.Y("segmento:N", sort=_ordem), x="observado:Q")
    _g = (_bar + _tick).properties(width="container", height=330)

    return mo.vstack([
        ESTILO,
        mo.Html('<div class="vz-h2">Uma só segmentação, da persona ao risco</div>'
                '<p class="vz-lead">Os mesmos 11 segmentos descrevem o cliente (como falar) e mostram onde o risco mora. '
                'Três camadas decidem cada contato: <b>o estrato</b> (plano e uso) decide se contatar e qual oferta; '
                '<b>o score</b> ordena a fila dentro do segmento; <b>o segmento</b> escolhe o gancho do desafio e o tom. '
                f'Antes, uma só persona tinha {pct(R["plano_s10"]["persona_fila"]["Rotina firme"]["pct_da_base"], 0)} da base; agora o maior '
                f'segmento tem {pct(_sg["maior_segmento"]["pct_0930"], 0)}.</p>' + _cards),
        mo.Html('<div class="vz-h2" style="margin-top:8px">Matriz de intervenção por segmento</div>'
                '<p class="vz-lead">Faixa de risco = risco médio do segmento comparado ao do plano. A oferta é a mesma em todos: '
                'desafio no mensal e no anual ativo; anual parado fica sem mensagem.</p>' + _tabela),
        mo.as_html(_g),
        _fases_ui,
        mo.Html(f'<p class="vz-lead">Só com a tabela de segmentos, a ordem do risco acerta {str(round(_al["auc_oot"]["segmento_11"]["auc"], 2)).replace(".", ",")}; '
                f'o modelo acerta {str(round(_al["auc_oot"]["lightgbm"]["auc"], 2)).replace(".", ",")} (0,50 = moeda). Por isso o segmento explica e '
                'orienta a conversa, e o score continua ordenando a fila.</p>'
                '<div class="vz-src">Fonte: notebook 16 e tools/resultados_s10.py (results: segmentos, plano_s10.segmentos). [H] = hipótese: '
                'o cruzamento aponta suspeito, não causa; os testes E1, E2, E3 e o holdout confirmam.</div>'),
    ], gap=0.8)
