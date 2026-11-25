"""Tela ROI: valor de uma onda por cenário, política π, KPIs e gates."""
import altair as alt
import marimo as mo
import pandas as pd

from vitaliza.formatos import brl, brl_mil, pct
from vitaliza.tema import C


def vista(R):
    """Conteúdo da aba."""
    _pol = R["politica"]
    _cart = _pol["carteira_30_09"]
    _cen_df = pd.DataFrame([{"cenário": k, "bloco": "Política", "lucro": v} for k, v in _cart["lucro_politica_cenarios_brl"].items()]
                           + [{"cenário": k, "bloco": "Custo de aprender (testes e holdout)", "lucro": -v["total"]}
                              for k, v in _cart["custo_aprendizado_brl"].items()])
    _g3 = alt.Chart(_cen_df, title=alt.Title("A política paga no base; aprender custa pouco perto dela",
                                             subtitle="Valor de uma onda por cenário, em dois blocos (R$)")).mark_bar(cornerRadiusEnd=5).encode(
        x=alt.X("cenário:N", sort=["pessimista", "base", "otimista"], title=None, axis=alt.Axis(labelAngle=0)),
        xOffset="bloco:N", y=alt.Y("lucro:Q", title="R$", axis=alt.Axis(format=",.0f")),
        color=alt.Color("bloco:N", title=None, scale=alt.Scale(range=[C["neutro"], C["valor"]])),
        tooltip=["cenário", "bloco", alt.Tooltip("lucro:Q", format=",.0f")]).properties(width="container", height=280)
    _lp = _pol["curva_arena"]["lucro_politicas"]
    _pol_df = pd.DataFrame([{"política": "Regra π (estrato × risco)", "lucro": _lp["pi_pico"]["lucro_brl"]},
                            {"política": "Só por risco", "lucro": _lp["risco_pico"]["lucro_brl"]},
                            {"política": "Contatar todos", "lucro": _lp["todos_100pct_brl"]}])
    _g1 = alt.Chart(_pol_df, title=alt.Title("A regra π lucra mais que ordenar só por risco",
                                             subtitle="Lucro no pico de cada política, teste fora do tempo (coorte de 31/07)")).mark_bar(
        cornerRadiusEnd=6).encode(y=alt.Y("política:N", sort=_pol_df["política"].tolist(), title=None),
                                  x=alt.X("lucro:Q", title="R$ em 12 meses", axis=alt.Axis(format=",.0f")),
                                  color=alt.Color("política:N", legend=None, scale=alt.Scale(
                                      domain=_pol_df["política"].tolist(), range=[C["vital_strong"], C["valor"], C["neutro"]]))
                                  ).properties(width="container", height=150)
    _omp = _pol["onde_o_modelo_paga"]
    _om = pd.DataFrame([{"contato": rot, "política": nome, "lucro": _omp[k][campo]}
                        for k, rot in [("10pct", "10% da base"), ("20pct", "20% da base")]
                        for campo, nome in [("pi_brl", "π (estrato × risco)"), ("so_risco_brl", "só risco"),
                                            ("so_estrato_sem_modelo_brl", "só estrato")]])
    _g4 = alt.Chart(_om, title=alt.Title("Quando o contato é escasso, o modelo de risco paga",
                                         subtitle="Lucro contatando 10% ou 20% da base. No pico, o ganho vem do estrato")).mark_bar(
        cornerRadiusEnd=4).encode(y=alt.Y("contato:N", title=None), yOffset="política:N",
                                  x=alt.X("lucro:Q", title="R$", axis=alt.Axis(format=",.0f")),
                                  color=alt.Color("política:N", title=None, scale=alt.Scale(
                                      domain=["π (estrato × risco)", "só risco", "só estrato"],
                                      range=[C["vital_strong"], C["valor"], C["neutro"]]))).properties(width="container", height=210)
    _mot = pd.DataFrame([{"motor": v.get("nome", k), "lucro": v["lucro_liq_escasso_brl"], "lo": v["ic_escasso"][0],
                          "hi": v["ic_escasso"][1], "tipo": "vencedor" if k == "lgbm" else "LLM"}
                         for k, v in _pol["torneio_lucro"]["placar"].items()]).sort_values("lucro", ascending=False)
    _bm = alt.Chart(_mot, title=alt.Title("Em reais, o LightGBM também vence os LLMs",
                                          subtitle="Lucro da regra π com contato escasso (~1 em 10), IC bootstrap 95%")).encode(
        y=alt.Y("motor:N", sort=_mot.motor.tolist(), title=None))
    _g2 = (_bm.mark_bar(cornerRadiusEnd=6).encode(x=alt.X("lucro:Q", title="R$", axis=alt.Axis(format=",.0f")), color=alt.Color(
        "tipo:N", legend=None, scale=alt.Scale(domain=["vencedor", "LLM"], range=[C["vital_strong"], C["neutro"]])))
           + _bm.mark_rule(color=C["ink"]).encode(x="lo:Q", x2="hi:Q")).properties(width="container", height=190)
    _pp = R["roi"]["p_lucro_positivo"]
    _est = _cart["estresse_caixa_brl"]
    _pb = R["roi"].get("payback_meses", {})
    _onda = _cart["lucro_realizado_cenarios_brl"]
    _itens = [("Pessimista", brl_mil(_onda["pessimista"]), "chance de lucro < 0,1%; não se paga em 23 meses"),
              ("Base", brl_mil(_onda["base"]), f"chance de lucro > 99,9%; payback em {_pb.get('base', '—')} meses"),
              ("Otimista", brl_mil(_onda["otimista"]), f"chance de lucro > 99,9%; payback em {_pb.get('otimista', '—')} mês"),
              ("Estresse de caixa", "R$ " + f"{_est['caixa_total_brl'] / 1000:.2f}".replace(".", ",") + " mil", f"de {brl_mil(_est['orcamento_brl'])} se 100% resgatarem o cupom")]
    _card = (f'<div class="vz-card"><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px">'
             + "".join(f'<div><div class="vz-lbl">{t}</div><div style="font:800 26px Archivo;font-stretch:80%;margin:4px 0">{v}</div>'
                       f'<div class="vz-lead">{s}</div></div>' for t, v, s in _itens) + "</div></div>")
    _kp = R["plano_s10"]["kpis_retencao"]
    _pu, _tt = _kp["publicos"], _kp["total"]
    _hd = R["experimentos"]["holdout"]["desenhos"]

    def _ppv(x):
        return f"{x:.1f}".replace(".", ",").replace("-", "−") + " p.p."

    _kpis = pd.DataFrame([
        {"KPI": "Saídas evitadas em 2 meses (P1 + P2 ativo)", "Meta (base)": f"{_tt['saidas_evitadas']:,.0f}".replace(",", ".") + " de " + f"{_tt['saidas_sem_contato']:,.0f}".replace(",", "."),
         "Gate · ação": "abaixo de zero em 2 ondas contra o holdout: pausa a política"},
        {"KPI": "Uplift · P1 com desafio", "Meta (base)": _ppv(_pu["P1_desafio"]["uplift_pp"]) + f" ({pct(_pu['P1_desafio']['taxa_sem_contato'])} → {pct(_pu['P1_desafio']['taxa_com_contato'])})",
         "Gate · ação": f"menor efeito detectável por onda {_ppv(_hd[0]['mde_pp'])}: leitura em {_hd[0]['ondas_para_80pct']:.0f} ondas"},
        {"KPI": "Uplift · P2 ativo com desafio", "Meta (base)": _ppv(_pu["P2_ativo"]["uplift_pp"]) + f" ({pct(_pu['P2_ativo']['taxa_sem_contato'])} → {pct(_pu['P2_ativo']['taxa_com_contato'])})",
         "Gate · ação": f"menor efeito detectável por onda {_ppv(_hd[1]['mde_pp'])}: leitura em {_hd[1]['ondas_para_80pct']:.0f} ondas"},
        {"KPI": "Uplift · cupom (teste E1-B)", "Meta (base)": _ppv(_pu["P1_cupom_E1B"]["uplift_pp"]),
         "Gate · ação": "vira regra só se passar no gate de valor esperado do E1"},
        {"KPI": "LTV de 12 meses de um retido", "Meta (base)": f"P1 {brl(_pu['P1_desafio']['ltv_12m_brl'])} · P2 {brl(_pu['P2_ativo']['ltv_12m_brl'])}",
         "Gate · ação": "saída de quem foi retido acima do cenário pessimista: rever o LTV"},
        {"KPI": "Payback de caixa", "Meta (base)": f"mês {_pb.get('base', '—')}", "Gate · ação": "passou de 12 meses: pausa e revisão"},
        {"KPI": "Lucro da onda", "Meta (base)": brl_mil(_onda["base"]),
         "Gate · ação": "em 6 meses, a faixa do lucro contra o holdout exclui perda maior que a linha de GenAI"},
    ])
    return mo.vstack([
        mo.Html('<div class="vz-h2">Saber a quem falar e a quem calar vale dinheiro</div>'
                '<p class="vz-lead">Valor de uma onda depois do custo dos testes. A conta completa, com premissas em azul e checks, '
                'está no Excel de 6 abas.</p>' + _card),
        mo.Html('<div class="vz-h2">KPIs de retenção: meta e gate</div><p class="vz-lead">Cada KPI é medido contra o holdout de '
                '10% e tem um gate que pausa ou escala a política. O R (WhatsApp e ligação) só entra se E2 ou E3 passarem.</p>'),
        mo.ui.table(_kpis, selection=None, show_column_summaries=False, show_data_types=False, show_download=False,
                    pagination=False, wrapped_columns=["KPI", "Meta (base)", "Gate · ação"]),
        mo.as_html(_g3), mo.as_html(_g1), mo.as_html(_g4), mo.as_html(_g2),
        mo.Html('<div class="vz-src">Fonte: results.politica (notebook 12), results.roi (notebook 15) e premissas.json. '
                'GenAI entra como R$ 500/mês. Premissas [H] com faixa no Excel.</div>'),
    ], gap=0.8)
