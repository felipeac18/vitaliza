import marimo

app = marimo.App(width="full", app_title="Vitaliza · Motor de retenção")


@app.cell
def _():
    import json
    from pathlib import Path

    import altair as alt
    import marimo as mo
    import pandas as pd

    DATA = Path(__file__).parent / "data"
    R = json.loads((DATA / "results_app.json").read_text(encoding="utf-8"))
    ARENA = pd.read_parquet(DATA / "arena_app.parquet")
    C = {"vital": "#00C389", "vital_strong": "#007653", "pulso": "#FF5A47", "sol": "#FFC83D", "asfalto": "#0D1B2A",
         "ink": "#0D1B2A", "muted": "#4A5A68", "line": "#DCE3DF", "surface": "#F5F8F6", "raised": "#FFFFFF",
         "retencao": "#00876A", "risco": "#C43B15", "valor": "#3A5BD9", "neutro": "#8A939C"}

    @alt.theme.register("vitaliza", enable=True)
    def _tema():
        return alt.theme.ThemeConfig({"config": {
            "background": C["raised"], "font": "Archivo",
            "title": {"font": "Archivo", "fontSize": 16, "fontWeight": 700, "color": C["ink"], "anchor": "start",
                      "subtitleColor": C["muted"], "subtitleFontSize": 13},
            "axis": {"labelColor": C["muted"], "titleColor": C["muted"], "labelFontSize": 12, "titleFontSize": 12,
                     "gridColor": C["line"], "domainColor": C["line"], "tickColor": C["line"]},
            "legend": {"labelColor": C["ink"], "titleColor": C["muted"], "labelFontSize": 12},
            "view": {"stroke": None}}})
    return C, ARENA, DATA, R, alt, mo, pd


@app.cell
def _(C, DATA, mo):
    _logo = (DATA / "vitaliza-lockup-reverse.svg").read_text(encoding="utf-8")
    mo.Html(f"""
    <link href="https://fonts.googleapis.com/css2?family=Archivo:ital,wdth,wght@0,62..125,400..800;1,62..125,800&family=JetBrains+Mono&display=swap" rel="stylesheet">
    <style>
      body, .marimo {{ font-family: Archivo, 'Helvetica Neue', Arial, sans-serif; background: {C['surface']}; color: {C['ink']}; }}
      .vz-header {{ background: {C['asfalto']}; color: #fff; border-radius: 20px; padding: 20px 28px; display: flex;
                   align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }}
      .vz-header svg {{ height: 40px; width: auto; }}
      .vz-label {{ font-size: 14px; letter-spacing: .08em; text-transform: uppercase; opacity: .85; }}
      .vz-kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin-top: 16px; }}
      .vz-kpi {{ background: {C['raised']}; border: 1px solid {C['line']}; border-radius: 20px; padding: 16px 18px; }}
      .vz-num {{ font-size: 40px; font-weight: 800; font-stretch: 75%; font-variant-numeric: tabular-nums; line-height: 1.05; }}
      .vz-sub {{ color: {C['muted']}; font-size: 14px; }}
      .vz-hl {{ background: {C['sol']}; padding: 0 6px; border-radius: 4px; }}
      .vz-chip {{ display: inline-block; border-radius: 9999px; padding: 4px 12px; font-size: 14px; margin: 2px 6px 2px 0;
                 border: 1px solid {C['line']}; background: {C['raised']}; }}
      .vz-chip.up {{ border-color: {C['risco']}; color: {C['risco']}; }}
      .vz-chip.down {{ border-color: {C['retencao']}; color: {C['retencao']}; }}
      .vz-card {{ background: {C['raised']}; border: 1px solid {C['line']}; border-radius: 20px; padding: 18px 20px; }}
      .vz-src {{ color: {C['muted']}; font-size: 12px; margin-top: 6px; }}
      .vz-title {{ font-size: 22px; font-weight: 700; margin: 4px 0 2px; }}
      .vz-subhead {{ color: {C['muted']}; font-size: 15px; margin-bottom: 10px; }}
    </style>
    <div class="vz-header">{_logo}<div class="vz-label">Motor de retenção · versão 0.5</div></div>
    """)
    return


@app.cell
def _(R, mo):
    _t = R["backtest"]["teste"]["lgbm"]["ipw"]["total"]
    _op = R["backtest"]["pontos_operacao"]["total"]["top_300_cs"]
    _tr = R["torneio_risco"]["placar"]
    _ex = R["extracao_torneio"]
    _kpi = lambda n, s: f'<div class="vz-kpi"><div class="vz-num">{n}</div><div class="vz-sub">{s}</div></div>'
    mo.Html('<div class="vz-kpis">'
            + _kpi(f"{_t['auc']:.3f}".replace(".", ","), "AUC do modelo de risco fora do tempo (LightGBM, teste em 31/07)")
            + _kpi(f"{_op['precisao']:.0%}", "dos 300 primeiros da fila do CS saem de fato em 60 dias")
            + _kpi(f"{_tr['lgbm']['auc_cru'] - max(v['auc_cru'] for k, v in _tr.items() if k != 'lgbm'):+.2f}".replace(".", ","),
                   "de AUC do modelo clássico sobre o melhor LLM no risco")
            + _kpi(f"US$ {_tr['jev']['usd_por_mil']:.2f}".replace(".", ","), "por mil decisões do Jev: o motor de decisão mais barato")
            + _kpi(_ex["vencedor"], "vence a extração do onboarding (empate estatístico, menor custo)")
            + "</div>")
    return


@app.cell
def _(mo):
    aba = mo.ui.tabs({"Torneio de motores": "", "Modelo de risco": "", "Ficha do cliente": "",
                      "Carteira e ROI": ""}, value="Torneio de motores")
    aba
    return (aba,)


@app.cell
def _(C, R, alt, aba, mo, pd):
    mo.stop(aba.value != "Torneio de motores")
    _NOMES = {"lgbm": "LightGBM (Python)", "jev": "Jev (TypeSafe)", "gpt": "GPT-6 Luna", "gemini": "Gemini 3.1 Flash Lite",
              "haiku": "Claude Haiku 5.5", "regex": "Regex"}
    _p = pd.DataFrame(R["torneio_risco"]["placar"]).T.reset_index(names="motor")
    _p["nome"] = _p.motor.map(_NOMES)
    _p["custo_ano"] = _p.brl_por_ano_base_diario.astype(float)
    _p["destaque"] = _p.motor.eq("lgbm").map({True: "vencedor", False: "LLM zero-shot"})
    _p["auc_cru"] = _p.auc_cru.astype(float)
    _p["lat_p50_s"] = _p.lat_p50_s.astype(float).fillna(0.0)
    _p = _p[["motor", "nome", "auc_cru", "custo_ano", "lat_p50_s", "destaque"]].fillna(0.0)
    _cor = alt.Scale(domain=["vencedor", "LLM zero-shot"], range=[C["vital_strong"], C["neutro"]])
    _auc = alt.Chart(_p, title=alt.Title("O modelo clássico ordena o risco; os LLMs ficam perto do acaso",
                                         subtitle="AUC na arena (2.000 clientes fora do tempo). 0,5 = moeda")).mark_bar(
        cornerRadiusEnd=6).encode(
        y=alt.Y("nome:N", sort="-x", title=None), x=alt.X("auc_cru:Q", title="AUC", scale=alt.Scale(domain=[0, 0.75])),
        color=alt.Color("destaque:N", scale=_cor, legend=None),
        tooltip=["nome", alt.Tooltip("auc_cru:Q", format=".3f"), alt.Tooltip("custo_ano:Q", format=",.0f")]).properties(height=220, width=620)
    _ref = alt.Chart(pd.DataFrame({"x": [0.5]})).mark_rule(strokeDash=[4, 4], color=C["muted"]).encode(x="x:Q")
    _custo = alt.Chart(_p[_p.motor != "lgbm"], title=alt.Title("Entre os LLMs, o Jev é o mais barato e rápido",
                                                                 subtitle="Custo por ano re-pontuando a base de 30/09 todo dia (R$)")).mark_bar(
        cornerRadiusEnd=6, color=C["valor"]).encode(
        y=alt.Y("nome:N", sort="x", title=None), x=alt.X("custo_ano:Q", title="R$ por ano"),
        tooltip=["nome", alt.Tooltip("custo_ano:Q", format=",.0f"), alt.Tooltip("lat_p50_s:Q", format=".2f")]).properties(height=200, width=620)
    _e = R["extracao_torneio"]
    _ex = pd.DataFrame([{"nome": _NOMES[m], "acerto": _e["acerto"][m]["linha_inteira"], "lo": ic[0], "hi": ic[1],
                         "empate": "empata com o melhor" if m in _e["empatados"] else "abaixo do melhor"}
                        for m, ic in _e["linha_inteira_ic_wilson"].items()])
    _cor2 = alt.Scale(domain=["empata com o melhor", "abaixo do melhor"], range=[C["retencao"], C["neutro"]])
    _b = alt.Chart(_ex, title=alt.Title("Na extração do onboarding, o regex empata com o melhor LLM e custa zero",
                                        subtitle="Acerto da linha inteira nos 50 rótulos cegos, IC de Wilson 95%")).encode(
        y=alt.Y("nome:N", sort="-x", title=None))
    _ext = (_b.mark_rule(color=C["muted"]).encode(x=alt.X("lo:Q", title="acerto", scale=alt.Scale(domain=[0.6, 1])), x2="hi:Q")
            + _b.mark_point(filled=True, size=120).encode(x="acerto:Q", color=alt.Color("empate:N", scale=_cor2, title=None))
            ).properties(height=200, width=620)
    mo.vstack([
        mo.Html('<div class="vz-title">Escolhemos o motor de decisão por teste, não por marca</div>'
                '<div class="vz-subhead">Cada motor recebeu a mesma ficha do cliente. Vence o maior lucro líquido; '
                'no risco, o LightGBM ganhou com folga, e o Jev ficou com as decisões de texto, onde é o mais barato.</div>'),
        mo.as_html(_auc + _ref), mo.as_html(_custo),
        mo.as_html(_ext),
        mo.Html('<div class="vz-src">Fonte: outputs/results (torneio_risco, extracao_torneio). LLMs zero-shot via OpenRouter; '
                'Jev pela Decisions API. Custos reais do campo usage.cost.</div>'),
    ])
    return


@app.cell
def _(C, R, alt, aba, mo, pd):
    mo.stop(aba.value != "Modelo de risco")
    _b = R["backtest"]
    _cal = pd.DataFrame(_b["curva_calibracao"])
    _cal = _cal[_cal.modelo == "lgbm"]
    _lim = alt.Chart(pd.DataFrame({"x": [0, 0.45], "y": [0, 0.45]})).mark_line(strokeDash=[4, 4], color=C["muted"]).encode(x="x:Q", y="y:Q")
    _c = alt.Chart(_cal, title=alt.Title("Antes da recalibração, o modelo superestimava o nível do risco",
                                          subtitle="Previsto × observado por decil, teste fora do tempo. Corrigido na produção (decisão 41)")).mark_line(
        point=True).encode(x=alt.X("p_media:Q", title="risco previsto"), y=alt.Y("taxa_obs:Q", title="saída observada"),
                           color=alt.Color("publico:N", scale=alt.Scale(range=[C["valor"], C["pulso"]]), title="público"))
    _ROT = {"tempo_casa_meses": "Tempo de casa", "dias_ate_renovacao": "Dias até a renovação", "posts_3m": "Posts no feed (3m)",
            "pct_ar_livre": "% treino ao ar livre", "canal_app_store": "Cobrança App Store", "dias_ult_mes_taxa": "Dias ativos no último mês",
            "dias_ate_evento": "Dias até o evento do onboarding", "publico_P2": "Plano anual", "evento_futuro": "Tem evento com prazo",
            "tendencia": "Tendência de uso", "minutos_mes": "Minutos por mês", "desligou_antes": "Já desligou a renovação antes",
            "lesao_posts_90d": "Post de lesão (90d)", "evento_passou_90d": "Evento passou (90d)"}
    _s = pd.DataFrame([{"f": k.replace("x_", ""), "v": v} for k, v in _b["shap_global"].items()]).nlargest(10, "v")
    _s["nome"] = _s.f.map(lambda f: _ROT.get(f, f))
    _s["texto"] = _s.f.isin(["dias_ate_evento", "evento_futuro", "lesao_posts_90d", "evento_passou_90d"]).map({True: "vem do texto (GenAI/regex)", False: "comportamento e cadastro"})
    _sh = alt.Chart(_s, title=alt.Title("Calendário e engajamento social puxam o risco; o texto entra no top 10",
                                         subtitle="Importância média |SHAP| do LightGBM")).mark_bar(cornerRadiusEnd=6).encode(
        y=alt.Y("nome:N", sort="-x", title=None), x=alt.X("v:Q", title="|SHAP| médio"),
        color=alt.Color("texto:N", scale=alt.Scale(range=[C["neutro"], C["vital_strong"]]), title=None)).properties(height=280)
    _op = _b["pontos_operacao"]["total"]
    _card = lambda t, d: (f'<div class="vz-card"><div class="vz-sub">{t}</div><div class="vz-num">{d["precisao"]:.0%}</div>'
                          f'<div class="vz-sub">acertam (precisão) · pegam {d["recall"]:.0%} de quem sai (recall)</div></div>')
    mo.vstack([
        mo.Html('<div class="vz-title">O risco serve para ordenar a fila, e a ponta da fila acerta</div>'
                '<div class="vz-subhead">Backtest com cortes de jan a mai/26; teste em 31/07 só no grupo controle da campanha (IPW).</div>'),
        mo.hstack([mo.Html(_card("Top 300 · capacidade do CS", _op["top_300_cs"])),
                   mo.Html(_card("Top 1.500 · teto de WhatsApp", _op["top_1500_whatsapp"]))], widths="equal"),
        mo.as_html((_lim + _c).properties(width=620, height=300)), mo.as_html(_sh.properties(width=620)),
        mo.Html('<div class="vz-src">Fonte: outputs/results/backtest.json (teste, pontos_operacao, curva_calibracao, shap_global).</div>'),
    ])
    return


@app.cell
def _(ARENA, aba, mo):
    mo.stop(aba.value != "Ficha do cliente")
    filtro_pub = mo.ui.dropdown({"Todos": "todos", "Mensal (P1)": "P1", "Anual (P2)": "P2"}, value="Todos", label="Público")
    filtro_per = mo.ui.dropdown(["Todas"] + sorted(ARENA.persona.dropna().unique().tolist()), value="Todas", label="Persona")
    mo.hstack([filtro_pub, filtro_per], justify="start")
    return filtro_per, filtro_pub


@app.cell
def _(ARENA, aba, filtro_per, filtro_pub, mo):
    mo.stop(aba.value != "Ficha do cliente")
    _a = ARENA.copy()
    if filtro_pub.value != "todos":
        _a = _a[_a.publico == filtro_pub.value]
    if filtro_per.value != "Todas":
        _a = _a[_a.persona == filtro_per.value]
    _a = _a.sort_values("p_lgbm_recal", ascending=False).head(150)
    cliente = mo.ui.dropdown({f"{r.user_id} · risco {r.p_lgbm_recal:.0%}": r.user_id for r in _a.itertuples()},
                             value=None if _a.empty else f"{_a.iloc[0].user_id} · risco {_a.iloc[0].p_lgbm_recal:.0%}",
                             label="Cliente (os 150 de maior risco no filtro)")
    cliente
    return (cliente,)


@app.cell
def _(ARENA, aba, cliente, mo):
    mo.stop(aba.value != "Ficha do cliente" or cliente.value is None)
    _r = ARENA.set_index("user_id").loc[cliente.value]
    _ROT = {"tempo_casa_meses": "tempo de casa", "dias_ate_renovacao": "dias até a renovação", "posts_3m": "posts no feed (3m)",
            "pct_ar_livre": "% treino ao ar livre", "dias_ult_mes_taxa": "dias ativos no último mês", "dias_ativos_mes": "dias ativos por mês",
            "dias_ate_evento": "dias até o evento", "evento_futuro": "tem evento com prazo", "tendencia": "tendência de uso",
            "minutos_mes": "minutos por mês", "conexoes": "conexões no app", "lesao_posts_90d": "post de lesão (90d)",
            "sessoes_app_mes": "sessões no app por mês", "desligou_antes": "já desligou a renovação"}
    _chips = "".join(
        f'<span class="vz-chip {"up" if "aumenta" in str(_r[f"direcao{i}"]) else "down"}">'
        f'{"▲" if "aumenta" in str(_r[f"direcao{i}"]) else "▼"} {_ROT.get(_r[f"fator{i}"], _r[f"fator{i}"])}: {_r[f"valor{i}"]:.3g}</span>'
        for i in (1, 2, 3))
    _parado = bool(_r.zero_treino_2m)
    _fila = ("Deixar quieto (anual parado: qualquer mensagem aumentou a saída)" if _parado and _r.publico == "P2"
             else "Desafio grátis (padrão do mensal)" if _r.publico == "P1" else "Desafio grátis (anual ativo)")
    mo.Html(f"""
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px">
      <div class="vz-card"><div class="vz-sub">Risco de sair em 60 dias (calibrado)</div>
        <div class="vz-num"><span class="vz-hl">{_r.p_lgbm_recal:.0%}</span></div>
        <div class="vz-sub">{'Mensal' if _r.publico == 'P1' else 'Anual'} · persona {_r.persona} · cobrança {_r.canal_cobranca}</div></div>
      <div class="vz-card"><div class="vz-sub">Por que esse risco (top-3 SHAP)</div><div style="margin-top:8px">{_chips}</div></div>
      <div class="vz-card"><div class="vz-sub">Ação prévia pela regra do estrato</div>
        <div class="vz-title" style="font-size:18px">{_fila}</div>
        <div class="vz-sub">A regra π completa, com ganho em R$, entra na próxima versão.</div></div>
    </div>
    <div class="vz-card" style="margin-top:12px"><div class="vz-sub">Perfil no corte de 31/07</div>
      <div style="font-size:15px;margin-top:6px">{_r.dias_ativos_mes:.1f} dias ativos/mês · tendência {_r.tendencia:+.2f} ·
      {_r.tempo_casa_meses:.0f} meses de casa · {_r.dias_ate_renovacao:.0f} dias até a renovação ·
      {int(_r.conexoes)} conexões · {int(_r.posts_3m)} posts em 3 meses ·
      {'tem evento com prazo' if _r.evento_futuro else 'sem evento com prazo'}{' · post de lesão' if _r.lesao_posts_90d else ''}</div></div>
    <div class="vz-src">Clientes do teste fora do tempo (coorte de 31/07, grupo controle). A versão final pontua a base de 30/09 ao vivo.</div>
    """)
    return


@app.cell
def _(aba, mo):
    mo.stop(aba.value != "Carteira e ROI")
    mo.Html('<div class="vz-card"><div class="vz-title">Em construção</div><div class="vz-subhead">A carteira de hoje '
            '(P1, P2, R e "deixar quieto", ordenada por lucro), a mensagem gerada com guardrails e a curva de ROI '
            'entram assim que a regra π fechar a revisão.</div></div>')
    return


if __name__ == "__main__":
    app.run()
