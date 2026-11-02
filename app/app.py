import marimo

app = marimo.App(width="full", app_title="Vitaliza · Motor de retenção")


@app.cell
def _():
    import json
    import os
    import sys
    from datetime import date
    from pathlib import Path

    import altair as alt
    import marimo as mo
    import pandas as pd

    BASE = Path(__file__).parent
    DATA = BASE / "data"
    sys.path.insert(0, str(BASE))
    R = json.loads((DATA / "results_app.json").read_text(encoding="utf-8"))
    CART = pd.read_parquet(DATA / "carteira_app.parquet")
    MSG = pd.read_parquet(DATA / "mensagens.parquet") if (DATA / "mensagens.parquet").exists() else pd.DataFrame()
    C = {"vital": "#00C389", "vital_strong": "#007653", "pulso": "#FF5A47", "sol": "#FFC83D", "asfalto": "#0D1B2A",
         "ink": "#0D1B2A", "muted": "#4A5A68", "line": "#DCE3DF", "surface": "#F5F8F6", "raised": "#FFFFFF",
         "retencao": "#00876A", "risco": "#C43B15", "valor": "#3A5BD9", "neutro": "#8A939C"}
    NOMES = {"lgbm": "LightGBM (Python)", "jev": "Jev (TypeSafe)", "gpt": "GPT-6 Luna", "gemini": "Gemini 3.1 Flash Lite",
             "haiku": "Claude Haiku 5.5", "regex": "Regex"}
    ROT = {"tempo_casa_meses": "tempo de casa (meses)", "dias_ate_renovacao": "dias até a renovação",
           "posts_3m": "posts no feed (3m)", "pct_ar_livre": "% treino ao ar livre", "dias_ult_mes_taxa": "dias ativos no último mês",
           "dias_ativos_mes": "dias ativos por mês", "dias_ate_evento": "dias até o evento", "evento_futuro": "tem evento com prazo",
           "tendencia": "tendência de uso", "minutos_mes": "minutos por mês", "conexoes": "conexões no app",
           "lesao_posts_90d": "post de lesão (90d)", "sessoes_app_mes": "sessões no app por mês",
           "desligou_antes": "já desligou a renovação", "evento_passou_90d": "evento passou (90d)",
           "canal_app_store": "cobrança App Store", "publico_P2": "plano anual", "recusas_pagto_90d": "cobranças recusadas (90d)",
           "treinos_3m": "treinos em 3 meses", "pct_companhia": "% treino com companhia"}

    def brl(v):
        return "R$ " + f"{v:,.0f}".replace(",", ".")

    def mil(v):
        return f"{v:,.0f}".replace(",", ".")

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
    return BASE, C, CART, DATA, MSG, NOMES, R, ROT, alt, brl, date, json, mil, mo, os, pd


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
      .vz-kpi, .vz-card {{ background: {C['raised']}; border: 1px solid {C['line']}; border-radius: 20px; padding: 16px 18px; }}
      .vz-num {{ font-size: 38px; font-weight: 800; font-stretch: 75%; font-variant-numeric: tabular-nums; line-height: 1.05; }}
      .vz-sub {{ color: {C['muted']}; font-size: 14px; }}
      .vz-hl {{ background: {C['sol']}; padding: 0 6px; border-radius: 4px; }}
      .vz-chip {{ display: inline-block; border-radius: 9999px; padding: 4px 12px; font-size: 14px; margin: 2px 6px 2px 0;
                 border: 1px solid {C['line']}; background: {C['raised']}; }}
      .vz-chip.up, .vz-chip.bad {{ border-color: {C['risco']}; color: {C['risco']}; }}
      .vz-chip.down, .vz-chip.ok {{ border-color: {C['retencao']}; color: {C['retencao']}; }}
      .vz-src {{ color: {C['muted']}; font-size: 12px; margin-top: 6px; }}
      .vz-title {{ font-size: 22px; font-weight: 700; margin: 4px 0 2px; }}
      .vz-subhead {{ color: {C['muted']}; font-size: 15px; margin-bottom: 10px; }}
      .vz-bar {{ height: 10px; background: {C['line']}; border-radius: 9999px; overflow: hidden; margin-top: 6px; }}
      .vz-bar > div {{ height: 100%; background: {C['vital']}; }}
      .vz-push {{ background: #fff; border: 1px solid {C['line']}; border-radius: 16px; padding: 12px 14px; max-width: 380px;
                 box-shadow: 0 2px 8px rgba(13,27,42,.08); font-size: 15px; }}
      .vz-wa {{ background: #DCF8C6; border-radius: 14px 14px 14px 2px; padding: 10px 14px; max-width: 460px; font-size: 15px; white-space: pre-wrap; }}
      .vz-mail {{ border: 1px solid {C['line']}; border-radius: 12px; max-width: 560px; background: #fff; }}
      .vz-mail .h {{ border-bottom: 1px solid {C['line']}; padding: 10px 14px; font-weight: 700; }}
      .vz-mail .b {{ padding: 12px 14px; font-size: 15px; white-space: pre-wrap; }}
      .vz-mono {{ font-family: 'JetBrains Mono', monospace; font-size: 13px; white-space: pre-wrap; }}
    </style>
    <div class="vz-header">{_logo}<div class="vz-label">Motor de retenção · carteira de 30/09/2026</div></div>
    """)
    return


@app.cell
def _(R, brl, mil, mo):
    _cart = R["politica"]["carteira_30_09"]
    _res, _cen = _cart["resumo"], _cart["lucro_cenarios_brl"]
    _t = R["backtest"]["teste"]["lgbm"]["ipw"]["total"]
    _p = (R.get("roi") or {}).get("p_lucro_positivo")
    _p = _p.get("base") if isinstance(_p, dict) else None
    _kpi = lambda n, s: f'<div class="vz-kpi"><div class="vz-num">{n}</div><div class="vz-sub">{s}</div></div>'
    _quietos = _res["por_fila_acao"].get("deixar quieto | deixar quieto", 0)
    _dano = R["politica"]["dano_evitado"]["dano_evitado_brl"]
    _pol = _cart["lucro_politica_cenarios_brl"]["base"]
    mo.Html('<div class="vz-kpis">'
            + _kpi(f'<span class="vz-hl">{brl(_pol)}</span>', "lucro da política em uma onda (cenário base), antes do custo dos testes")
            + _kpi(brl(_dano), f"de dano evitado ao deixar quietos {mil(_quietos)} anuais parados")
            + _kpi(mil(_res["contatados"]), "clientes contatados hoje, cada um com uma oferta e um canal")
            + _kpi(f"{_t['auc']:.3f}".replace(".", ","), "AUC do risco fora do tempo (o LightGBM venceu Jev, GPT, Gemini e Haiku)")
            + (_kpi(f"{_p * 100:.2f}%".replace(".", ","), "de chance de lucro positivo da onda (bootstrap, cenário base)") if _p is not None else "")
            + "</div>")
    return


@app.cell
def _(mo):
    aba = mo.ui.tabs({"Carteira": "", "Ficha do cliente": "", "ROI": "", "Torneio de motores": "", "Modelo de risco": ""},
                     value="Carteira")
    aba
    return (aba,)


@app.cell
def _(aba, mo):
    mo.stop(aba.value != "Carteira")
    fila = mo.ui.radio(["P1", "P2", "R", "deixar quieto"], value="P1", inline=True, label="Fila")
    ordem = mo.ui.switch(label="Ordenar por risco (em vez de lucro)", value=False)
    mo.hstack([fila, ordem], justify="start", gap=2)
    return fila, ordem


@app.cell
def _(CART, R, aba, brl, fila, mil, mo, ordem):
    mo.stop(aba.value != "Carteira")
    _res = R["politica"]["carteira_30_09"]["resumo"]
    _f = CART[CART.fila == fila.value].sort_values("p_churn" if ordem.value else "ganho_esperado_brl", ascending=False)

    def _barra(t, v, m, fmt):
        return (f'<div class="vz-card"><div class="vz-sub">{t}</div><div class="vz-title" style="font-size:20px">{fmt(v)} / {fmt(m)}'
                f'</div><div class="vz-bar"><div style="width:{min(v / m, 1) * 100:.0f}%"></div></div></div>')

    _medidores = ('<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">'
                  + _barra("Orçamento de cupom reservado (resgate 100%)", _res["custo_reservado_brl"], _res["orcamento_brl"], brl)
                  + _barra("WhatsApp no mês", _res["whatsapp"], _res["teto_whatsapp"], mil)
                  + _barra("Atendimento CS no mês", _res["cs"], _res["teto_cs"], mil) + "</div>")
    _txt = {"P1": "Mensal com renovação ligada: o desafio grátis é o padrão; uma parte recebe cupom como braço de teste.",
            "P2": "Anual ativo: desafio grátis (reduziu o desligamento em 3,4 p.p. na campanha de agosto).",
            "R": "Renovação já desligada: WhatsApp por ordem de renovação, no limite do teto mensal (braço de teste).",
            "deixar quieto": "Anual parado: qualquer mensagem aumentou o desligamento em 22 p.p. Aqui, o lucro é não contatar."}[fila.value]
    _tab = _f[["user_id", "persona", "acao", "oferta", "canal", "p_churn", "ganho_esperado_brl", "motivo"]].head(300).rename(
        columns={"user_id": "cliente", "acao": "ação", "p_churn": "risco (%)", "ganho_esperado_brl": "ganho esperado (R$)"})
    _tab["risco (%)"] = (_tab["risco (%)"] * 100).round(1)
    _tab["ganho esperado (R$)"] = _tab["ganho esperado (R$)"].round(2)
    _acoes = " · ".join(f"{k} {mil(v)}" for k, v in _f.acao.value_counts().items())
    mo.vstack([
        mo.Html(f'<div class="vz-title">Fila {fila.value}: {mil(len(_f))} clientes</div><div class="vz-subhead">{_txt} '
                f"Ações: {_acoes}.</div>" + _medidores),
        mo.Html(f'<div class="vz-sub" style="margin-top:8px">Ordenado por <b>{"risco" if ordem.value else "ganho esperado em R$"}</b>, '
                'os 300 primeiros. Ordenar só por risco põe na frente quem sairia de qualquer jeito.</div>'),
        mo.ui.table(_tab, selection=None, page_size=15, show_column_summaries=False),
        mo.Html('<div class="vz-src">Fonte: regra π (notebook 12) sobre o score do LightGBM em 30/09 (notebook 11). '
                '"Controle" = holdout permanente de 10%.</div>'),
    ])
    return


@app.cell
def _(CART, aba, mo):
    mo.stop(aba.value != "Ficha do cliente")
    f_fila = mo.ui.dropdown(["P1", "P2", "R", "deixar quieto"], value="P1", label="Fila")
    f_persona = mo.ui.dropdown(["Todas"] + sorted(CART.persona.dropna().unique().tolist()), value="Todas", label="Persona")
    mo.hstack([f_fila, f_persona], justify="start")
    return f_fila, f_persona


@app.cell
def _(CART, aba, f_fila, f_persona, mo):
    mo.stop(aba.value != "Ficha do cliente")
    _a = CART[CART.fila == f_fila.value]
    if f_persona.value != "Todas":
        _a = _a[_a.persona == f_persona.value]
    _a = _a.sort_values("ganho_esperado_brl", ascending=False).head(200)
    _op = {f"{r.user_id} · ganho R$ {r.ganho_esperado_brl:.2f}".replace(".", ","): r.user_id for r in _a.itertuples()}
    cliente = mo.ui.dropdown(_op, value=next(iter(_op), None), label="Cliente (os 200 de maior ganho no filtro)")
    cliente
    return (cliente,)


@app.cell
def _(mo):
    gerar = mo.ui.run_button(label="Gerar mensagem ao vivo (GPT-6 Luna + Jev)")
    get_n, set_n = mo.state(0)
    return gerar, get_n, set_n


@app.cell
def _(BASE, CART, MSG, ROT, aba, brl, cliente, date, gerar, get_n, json, mo, os, set_n):
    mo.stop(aba.value != "Ficha do cliente" or cliente.value is None)
    _r = CART[CART.user_id == cliente.value].iloc[0]
    _chips = "".join(
        f'<span class="vz-chip {"up" if "aumenta" in str(_r[f"direcao{i}"]) else "down"}">'
        f'{"▲" if "aumenta" in str(_r[f"direcao{i}"]) else "▼"} {ROT.get(_r[f"fator{i}"], _r[f"fator{i}"])}: {_r[f"valor{i}"]:.3g}</span>'
        for i in (1, 2, 3) if isinstance(_r.get(f"fator{i}"), str))
    _risco = f"{_r.p_churn:.0%}" if _r.p_churn == _r.p_churn else "—"
    _contatar = _r.acao == "contatar"

    # mensagem: pré-gerada → ao vivo (com chave e dentro dos limites) → template seguro
    _msg, _origem, _aviso = None, "", ""
    if _contatar and not MSG.empty and cliente.value in set(MSG.user_id):
        _msg = json.loads(MSG[MSG.user_id == cliente.value].iloc[-1]["resultado"])
        _origem = "pré-gerada em lote"
    if gerar.value and _contatar:
        if not (os.environ.get("OPENROUTER_API_KEY") and os.environ.get("TYPESAFE_API_KEY")):
            _aviso = "Modo demo: o Space ainda não tem chave de API; mostrando a mensagem pré-gerada ou o template."
        elif get_n() >= 5:
            _aviso = "Limite de 5 gerações ao vivo por sessão atingido."
        else:
            from vitaliza import llm, mensagens
            llm.LOG = BASE / "custos_app.jsonl"
            _linhas = llm.LOG.read_text(encoding="utf-8").splitlines() if llm.LOG.exists() else []
            _hoje = sum(json.loads(l).get("custo_usd") or 0 for l in _linhas if json.loads(l)["quando"].startswith(str(date.today())))
            if _hoje >= 0.50:
                _aviso = "Teto diário de US$ 0,50 de geração ao vivo atingido."
            else:
                _msg = mensagens.gerar_mensagem(_r, tarefa="app_ao_vivo", teto_usd=None)
                _origem = "gerada agora"
                set_n(get_n() + 1)
    if _msg is None and _contatar:
        from vitaliza import mensagens as _mm
        _pl = _mm.plano_de(_r)
        _of, _ca = _mm.normalizar_oferta(_r.oferta, _pl), _mm.normalizar_canal(_r.canal)
        _msg = {**_mm.template(_of, _ca), "canal": _ca, "oferta": _of, "guardrails": {}, "revisar_humano": False,
                "custo_usd": 0.0, "tom": "template seguro"}
        _origem = "template seguro"

    def _bolha(m):
        _txt = (m.get("texto") or "").replace("{nome}", "Ana")
        if m.get("canal") == "whatsapp":
            return f'<div class="vz-wa">{_txt}</div>'
        if m.get("canal") == "e-mail":
            return (f'<div class="vz-mail"><div class="h">{(m.get("assunto") or "").replace("{nome}", "Ana")}</div>'
                    f'<div class="b">{_txt}</div></div>')
        return f'<div class="vz-push"><b>Vitaliza</b><br>{_txt}</div>'

    if _msg:
        _g = "".join(f'<span class="vz-chip {"ok" if v else "bad"}">{"✓" if v else "✗"} {k.replace("_", " ")}</span>'
                     for k, v in (_msg.get("guardrails") or {}).items() if v is not None)
        _js = json.dumps({k: _msg.get(k) for k in ["canal", "oferta", "assunto", "texto", "cta", "tom", "prob_tom",
                                                   "revisar_humano", "modelo"]}, ensure_ascii=False, indent=1, default=str)
        _bloco = (f'<div class="vz-card"><div class="vz-sub">Mensagem · {_origem} · tom: {_msg.get("tom")} · '
                  f'{"vai para revisão humana" if _msg.get("revisar_humano") else "liberada"} · custo US$ {(_msg.get("custo_usd") or 0):.5f}</div>'
                  f'<div style="margin:10px 0">{_bolha(_msg)}</div><div>{_g}</div>'
                  f'<details style="margin-top:8px"><summary class="vz-sub">JSON da mensagem</summary><pre class="vz-mono">{_js}</pre></details></div>')
    else:
        _bloco = ('<div class="vz-card"><div class="vz-title" style="font-size:18px">Sem mensagem: a decisão é não contatar</div>'
                  f'<div class="vz-sub">{_r.motivo}</div></div>')
    _ganho = brl(_r.ganho_esperado_brl) if abs(_r.ganho_esperado_brl) >= 10 else f"R$ {_r.ganho_esperado_brl:.2f}".replace(".", ",")
    mo.vstack([
        mo.Html(f"""
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px">
          <div class="vz-card"><div class="vz-sub">Risco de sair em 60 dias (calibrado)</div>
            <div class="vz-num"><span class="vz-hl">{_risco}</span></div>
            <div class="vz-sub">{_r.plano} · persona {_r.persona} · cobrança {_r.canal_cobranca}</div></div>
          <div class="vz-card"><div class="vz-sub">Por que esse risco (top-3 SHAP)</div><div style="margin-top:8px">{_chips or "—"}</div></div>
          <div class="vz-card"><div class="vz-sub">Decisão da regra π</div>
            <div class="vz-title" style="font-size:18px">{_r.acao} · {_r.oferta} · {_r.canal}</div>
            <div class="vz-sub">{_r.motivo}</div><div class="vz-sub">Ganho esperado: <b>{_ganho}</b></div></div>
        </div>
        <details class="vz-card" style="margin-top:12px"><summary><b>Briefing da persona para a IA</b></summary>
          <div style="margin-top:6px">{_r.briefing}</div></details>
        """),
        mo.hstack([gerar, mo.Html(f'<span class="vz-sub">{_aviso}</span>')], justify="start") if _contatar else mo.Html(""),
        mo.Html(_bloco),
        mo.Html('<div class="vz-src">Modo padrão: mensagens pré-geradas em lote (visitar o app não custa nada). Ao vivo: até 5 '
                'por sessão e US$ 0,50 por dia. Guardrails determinísticos + Jev; reprovou duas vezes → template seguro. '
                '"Ana" é só exemplo: o texto usa o placeholder {nome}.</div>'),
    ])
    return


@app.cell
def _(C, R, alt, aba, brl, mo, pd):
    mo.stop(aba.value != "ROI")
    _pol = R["politica"]
    _cen = _pol["carteira_30_09"]["lucro_cenarios_brl"]
    _lp = _pol["curva_arena"]["lucro_politicas"]
    _pol_df = pd.DataFrame([{"política": "Regra π (estrato × risco)", "lucro": _lp["pi_pico"]["lucro_brl"]},
                            {"política": "Só por risco", "lucro": _lp["risco_pico"]["lucro_brl"]},
                            {"política": "Contatar todos", "lucro": _lp["todos_100pct_brl"]}])
    _g1 = alt.Chart(_pol_df, title=alt.Title("A regra π lucra mais que ordenar só por risco",
                                             subtitle="Lucro no pico de cada política, teste fora do tempo (coorte de 31/07, IPW)")).mark_bar(
        cornerRadiusEnd=6).encode(y=alt.Y("política:N", sort="-x", title=None), x=alt.X("lucro:Q", title="R$ em 12 meses"),
                                  color=alt.Color("política:N", legend=None, scale=alt.Scale(
                                      domain=_pol_df["política"].tolist(), range=[C["vital_strong"], C["valor"], C["neutro"]]))
                                  ).properties(width=620, height=150)
    _mot = pd.DataFrame([{"motor": v.get("nome", k), "lucro": v["lucro_liq_escasso_brl"], "lo": v["ic_escasso"][0],
                          "hi": v["ic_escasso"][1], "tipo": "vencedor" if k == "lgbm" else "LLM"}
                         for k, v in _pol["torneio_lucro"]["placar"].items()])
    _bm = alt.Chart(_mot, title=alt.Title("Em reais, o LightGBM também vence os LLMs",
                                          subtitle="Lucro da regra π com contato escasso (~1 em 10), IC bootstrap 95%")).encode(
        y=alt.Y("motor:N", sort="-x", title=None))
    _g2 = (_bm.mark_bar(cornerRadiusEnd=6).encode(x=alt.X("lucro:Q", title="R$"), color=alt.Color(
        "tipo:N", legend=None, scale=alt.Scale(domain=["vencedor", "LLM"], range=[C["vital_strong"], C["neutro"]])))
           + _bm.mark_rule(color=C["ink"]).encode(x="lo:Q", x2="hi:Q")).properties(width=620, height=180)
    _cart = _pol["carteira_30_09"]
    _cen_df = pd.DataFrame([{"cenário": k, "bloco": "Política", "lucro": v} for k, v in _cart["lucro_politica_cenarios_brl"].items()]
                           + [{"cenário": k, "bloco": "Custo do aprendizado (E1, E2, holdout)", "lucro": -v["total"]}
                              for k, v in _cart["custo_aprendizado_brl"].items()])
    _g3 = alt.Chart(_cen_df, title=alt.Title("A política paga no base; os testes custam pouco perto dela",
                                             subtitle="Valor de uma onda por cenário (resgate, persistência, recaída, fadiga), em dois blocos")).mark_bar(
        cornerRadiusEnd=4).encode(x=alt.X("cenário:N", sort=["pessimista", "base", "otimista"], title=None, axis=alt.Axis(labelAngle=0)),
                                  xOffset="bloco:N", y=alt.Y("lucro:Q", title="R$"),
                                  color=alt.Color("bloco:N", title=None, scale=alt.Scale(range=[C["neutro"], C["valor"]]),
                                                  legend=alt.Legend(orient="bottom", labelLimit=400))
                                  ).properties(width=520, height=260)
    _omp = _pol["onde_o_modelo_paga"]
    _om = pd.DataFrame([{"contato": rot, "política": nome, "lucro": _omp[k][campo]}
                        for k, rot in [("10pct", "10% da base"), ("20pct", "20% da base")]
                        for campo, nome in [("pi_brl", "π (estrato × risco)"), ("so_risco_brl", "só risco"),
                                            ("so_estrato_sem_modelo_brl", "só estrato")]])
    _g4 = alt.Chart(_om, title=alt.Title("Quando o contato é escasso, o modelo de risco paga",
                                         subtitle="Lucro na arena contatando 10% ou 20% da base. No pico, o ganho vem do estrato")).mark_bar(
        cornerRadiusEnd=4).encode(y=alt.Y("contato:N", title=None), yOffset="política:N", x=alt.X("lucro:Q", title="R$"),
                                  color=alt.Color("política:N", title=None, scale=alt.Scale(
                                      domain=["π (estrato × risco)", "só risco", "só estrato"], range=[C["vital_strong"], C["valor"], C["neutro"]]),
                                      legend=alt.Legend(orient="bottom"))
                                  ).properties(width=520, height=200)
    _roi = R.get("roi", {})
    _pp = _roi.get("p_lucro_positivo", {})
    _est = _cart["estresse_caixa_brl"]
    _roi_txt = ('<div class="vz-card"><div class="vz-sub">Chance de lucro positivo da onda (bootstrap de 10 mil simulações)</div>'
                f'<div class="vz-title" style="font-size:18px">pessimista {_pp.get("pessimista", 0):.1%} · base {_pp.get("base", 0):.2%} · '
                f'otimista {_pp.get("otimista", 0):.1%} · integrado {_pp.get("integrado", 0):.1%}</div>'
                f'<div class="vz-sub">Payback no base: {_roi.get("payback_meses", {}).get("base", "—")} meses. Estresse de caixa com '
                f'resgate de 100% do cupom: {brl(_est["caixa_total_brl"])} de {brl(_est["orcamento_brl"])}, ainda com lucro de '
                f'{brl(_est["lucro_realizado_brl"])}.</div></div>')
    mo.vstack([
        mo.Html('<div class="vz-title">Saber a quem falar e a quem calar vale dinheiro</div>'
                f'<div class="vz-subhead">Valor de uma onda no base: {brl(_cen["base"])} depois do custo dos testes. Premissas, '
                'fórmulas e sensibilidade estão no Excel de 6 abas.</div>'),
        mo.as_html(_g3), mo.Html(_roi_txt), mo.as_html(_g1), mo.as_html(_g4), mo.as_html(_g2),
        mo.Html('<div class="vz-src">Fonte: results.politica (notebook 12) e premissas.json. GenAI entra como R$ 500/mês. '
                'Premissas [H] com faixa no Excel.</div>'),
    ])
    return


@app.cell
def _(C, NOMES, R, alt, aba, mo, pd):
    mo.stop(aba.value != "Torneio de motores")
    _p = pd.DataFrame(R["torneio_risco"]["placar"]).T.reset_index(names="motor")
    _p["nome"] = _p.motor.map(NOMES)
    _p["custo_ano"] = _p.brl_por_ano_base_diario.astype(float)
    _p["destaque"] = _p.motor.eq("lgbm").map({True: "vencedor", False: "LLM zero-shot"})
    _p["auc_cru"] = _p.auc_cru.astype(float)
    _p = _p[["motor", "nome", "auc_cru", "custo_ano", "destaque"]].fillna(0.0)
    _cor = alt.Scale(domain=["vencedor", "LLM zero-shot"], range=[C["vital_strong"], C["neutro"]])
    _auc = alt.Chart(_p, title=alt.Title("O modelo clássico ordena o risco; os LLMs ficam perto do acaso",
                                         subtitle="AUC na arena (2.000 clientes fora do tempo). 0,5 = moeda")).mark_bar(
        cornerRadiusEnd=6).encode(y=alt.Y("nome:N", sort="-x", title=None),
                                  x=alt.X("auc_cru:Q", title="AUC", scale=alt.Scale(domain=[0, 0.75])),
                                  color=alt.Color("destaque:N", scale=_cor, legend=None)).properties(height=220, width=620)
    _ref = alt.Chart(pd.DataFrame({"x": [0.5]})).mark_rule(strokeDash=[4, 4], color=C["muted"]).encode(x="x:Q")
    _custo = alt.Chart(_p[_p.motor != "lgbm"], title=alt.Title("Entre os LLMs, o Jev é o mais barato",
                                                                 subtitle="Custo por ano re-pontuando a base de 30/09 todo dia (R$)")).mark_bar(
        cornerRadiusEnd=6, color=C["valor"]).encode(y=alt.Y("nome:N", sort="x", title=None),
                                                    x=alt.X("custo_ano:Q", title="R$ por ano")).properties(height=200, width=620)
    _e = R["extracao_torneio"]
    _ex = pd.DataFrame([{"nome": NOMES[m], "acerto": _e["acerto"][m]["linha_inteira"], "lo": ic[0], "hi": ic[1],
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
        mo.Html('<div class="vz-title">Escolhemos cada motor por teste, não por marca</div>'
                '<div class="vz-subhead">Risco: LightGBM. Extração: regex. Texto: o GPT-6 Luna escreve, o Jev escolhe o tom e '
                'verifica voz e culpa, e o Gemini julga às cegas.</div>'),
        mo.as_html(_auc + _ref), mo.as_html(_custo), mo.as_html(_ext),
        mo.Html('<div class="vz-src">Fonte: results (torneio_risco, extracao_torneio, genai). LLMs via OpenRouter; Jev pela '
                'Decisions API. Custos reais do campo usage.cost.</div>'),
    ])
    return


@app.cell
def _(C, R, alt, aba, mo, pd):
    mo.stop(aba.value != "Modelo de risco")
    _b = R["backtest"]
    _cal = pd.DataFrame(_b["curva_calibracao"])
    _cal = _cal[_cal.modelo == "lgbm"]
    _lim = alt.Chart(pd.DataFrame({"x": [0, 0.45], "y": [0, 0.45]})).mark_line(strokeDash=[4, 4], color=C["muted"]).encode(
        x="x:Q", y="y:Q")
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
    _s["texto"] = _s.f.isin(["dias_ate_evento", "evento_futuro", "lesao_posts_90d", "evento_passou_90d"]).map(
        {True: "vem do texto (onboarding e posts)", False: "comportamento e cadastro"})
    _sh = alt.Chart(_s, title=alt.Title("Calendário e engajamento social puxam o risco; o texto entra no top 10",
                                         subtitle="Importância média |SHAP| do LightGBM")).mark_bar(cornerRadiusEnd=6).encode(
        y=alt.Y("nome:N", sort="-x", title=None), x=alt.X("v:Q", title="|SHAP| médio"),
        color=alt.Color("texto:N", scale=alt.Scale(range=[C["neutro"], C["vital_strong"]]), title=None)).properties(height=280, width=620)
    _op = _b["pontos_operacao"]["total"]
    _card = lambda t, d: (f'<div class="vz-card"><div class="vz-sub">{t}</div><div class="vz-num">{d["precisao"]:.0%}</div>'
                          f'<div class="vz-sub">acertam (precisão) · pegam {d["recall"]:.0%} de quem sai (recall)</div></div>')
    mo.vstack([
        mo.Html('<div class="vz-title">O risco serve para ordenar a fila, e a ponta da fila acerta</div>'
                '<div class="vz-subhead">Backtest com cortes de jan a mai/26; teste em 31/07 só no grupo controle da campanha (IPW).</div>'),
        mo.hstack([mo.Html(_card("Top 300 · capacidade do CS", _op["top_300_cs"])),
                   mo.Html(_card("Top 1.500 · teto de WhatsApp", _op["top_1500_whatsapp"]))], widths="equal"),
        mo.as_html((_lim + _c).properties(width=620, height=300)), mo.as_html(_sh),
        mo.Html('<div class="vz-src">Fonte: outputs/results/backtest.json (teste, pontos_operacao, curva_calibracao, shap_global).</div>'),
    ])
    return


if __name__ == "__main__":
    app.run()
