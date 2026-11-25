"""Tela Torneio de motores: AUC, custo anual e extração por motor."""
import altair as alt
import marimo as mo
import pandas as pd

from vitaliza.tema import C


def vista(R):
    """Conteúdo da aba."""
    _NOMES = {"lgbm": "LightGBM (Python)", "jev": "Jev (TypeSafe)", "gpt": "GPT-6 Luna", "gemini": "Gemini 3.1 Flash Lite",
              "haiku": "Claude Haiku 5.5", "regex": "Regex"}
    _p = pd.DataFrame(R["torneio_risco"]["placar"]).T.reset_index(names="motor")
    _p["nome"] = _p.motor.map(_NOMES)
    _p["custo_ano"] = _p.brl_por_ano_base_diario.astype(float)
    _p["destaque"] = _p.motor.eq("lgbm").map({True: "vencedor", False: "LLM sem exemplos"})
    _p["auc_cru"] = _p.auc_cru.astype(float)
    _p = _p[["motor", "nome", "auc_cru", "custo_ano", "destaque"]].fillna(0.0)
    _auc = alt.Chart(_p, title=alt.Title("O modelo clássico ordena o risco; os LLMs ficam perto do acaso",
                                         subtitle=f"AUC na arena (2.000 clientes fora do tempo; no teste completo, {R['backtest']['teste']['lgbm']['ipw']['total']['auc']:.3f}".replace(".", ",") + "). 0,5 = moeda")).mark_bar(
        cornerRadiusEnd=6).encode(y=alt.Y("nome:N", sort="-x", title=None),
                                  x=alt.X("auc_cru:Q", title="AUC", scale=alt.Scale(domain=[0, 0.75]), axis=alt.Axis(format=".2f")),
                                  color=alt.Color("destaque:N", legend=None, scale=alt.Scale(
                                      domain=["vencedor", "LLM sem exemplos"], range=[C["vital_strong"], C["neutro"]]))
                                  ).properties(width="container", height=220)
    _ref = alt.Chart(pd.DataFrame({"x": [0.5]})).mark_rule(strokeDash=[4, 4], color=C["muted"]).encode(x="x:Q")
    _custo = alt.Chart(_p[_p.motor != "lgbm"], title=alt.Title("Entre os LLMs, o Jev é o mais barato",
                                                                 subtitle="Custo por ano re-pontuando a base todo dia (R$)")).mark_bar(
        cornerRadiusEnd=6, color=C["valor"]).encode(y=alt.Y("nome:N", sort="x", title=None),
                                                    x=alt.X("custo_ano:Q", title="R$ por ano", axis=alt.Axis(format=",.0f"))
                                                    ).properties(width="container", height=190)
    _e = R["extracao_torneio"]
    _ex = pd.DataFrame([{"nome": _NOMES[m], "acerto": _e["acerto"][m]["linha_inteira"], "lo": ic[0], "hi": ic[1],
                         "empate": "empata com o melhor" if m in _e["empatados"] else "abaixo do melhor"}
                        for m, ic in _e["linha_inteira_ic_wilson"].items()])
    _b = alt.Chart(_ex, title=alt.Title("Na extração do onboarding, o regex empata com o melhor LLM e custa zero",
                                        subtitle="Acerto da linha inteira nos 50 rótulos cegos, IC de Wilson 95%")).encode(
        y=alt.Y("nome:N", sort="-x", title=None))
    _ext = (_b.mark_rule(color=C["muted"]).encode(x=alt.X("lo:Q", title="acerto", scale=alt.Scale(domain=[0.6, 1]),
                                                          axis=alt.Axis(format=".0%")), x2="hi:Q")
            + _b.mark_point(filled=True, size=140).encode(x="acerto:Q", color=alt.Color(
                "empate:N", title=None, scale=alt.Scale(domain=["empata com o melhor", "abaixo do melhor"],
                                                        range=[C["retencao"], C["neutro"]])))).properties(width="container", height=200)
    return mo.vstack([
        mo.Html('<div class="vz-h2">Cada motor foi escolhido por teste, não por marca</div>'
                '<p class="vz-lead">Risco: LightGBM. Extração: regex. Texto: o GPT-6 Luna escreve, o Jev escolhe o tom e verifica '
                'voz e culpa, e o Gemini julga às cegas.</p>'),
        mo.as_html(_auc + _ref), mo.as_html(_custo), mo.as_html(_ext),
        mo.Html('<div class="vz-src">Fonte: results (torneio_risco, extracao_torneio, genai). LLMs via OpenRouter, sem exemplos '
                '(zero-shot); Jev pela Decisions API. Custos reais do campo usage.cost.</div>'),
    ], gap=0.8)
