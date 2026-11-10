import marimo

app = marimo.App(width="full", app_title="Vitaliza · Motor de retenção", css_file="custom.css")


@app.cell
def _():
    import json
    import math
    import os
    import sys
    from datetime import date
    from pathlib import Path

    import altair as alt
    import marimo as mo
    import numpy as np
    import pandas as pd

    BASE = Path(__file__).parent
    DATA = BASE / "data"
    sys.path.insert(0, str(BASE))
    R = json.loads((DATA / "results_app.json").read_text(encoding="utf-8"))
    CART = pd.read_parquet(DATA / "carteira_app.parquet").reset_index(drop=True)
    MSG = pd.read_parquet(DATA / "mensagens.parquet") if (DATA / "mensagens.parquet").exists() else pd.DataFrame()
    MOD = json.loads((DATA / "modelo_app.json").read_text(encoding="utf-8"))
    PREM = json.loads((DATA / "premissas.json").read_text(encoding="utf-8"))["premissas"]
    C = {"vital": "#00C389", "vital_strong": "#007653", "vital_soft": "#D6F6E9", "pulso": "#FF5A47", "sol": "#FFC83D",
         "asfalto": "#0D1B2A", "ink": "#0D1B2A", "muted": "#4A5A68", "line": "#DCE3DF", "surface": "#F3F6F4",
         "raised": "#FFFFFF", "retencao": "#00876A", "risco": "#C43B15", "valor": "#3A5BD9", "neutro": "#8A939C"}

    def brl(v, casas=0):
        s = f"{abs(v):,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")
        return ("−" if v < 0 else "") + "R$ " + s

    def brl_mil(v):
        return ("−" if v < 0 else "") + "R$ " + f"{abs(v) / 1000:,.1f}".replace(".", ",") + " mil"

    def pct(v, casas=1):
        return f"{v * 100:.{casas}f}".replace(".", ",") + "%"

    def num(v, casas=0):
        return f"{v:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")

    @alt.theme.register("vitaliza", enable=True)
    def _tema():
        return alt.theme.ThemeConfig({"config": {
            "background": "transparent", "font": "Archivo",
            "title": {"font": "Archivo", "fontSize": 16, "fontWeight": 700, "color": C["ink"], "anchor": "start",
                      "subtitleColor": C["muted"], "subtitleFontSize": 13, "subtitlePadding": 4, "offset": 12},
            "axis": {"labelColor": C["muted"], "titleColor": C["muted"], "labelFontSize": 12, "titleFontSize": 12,
                     "gridColor": "#E8EEEA", "domainColor": C["line"], "tickColor": C["line"], "labelLimit": 260},
            "legend": {"labelColor": C["ink"], "titleColor": C["muted"], "labelFontSize": 12, "orient": "bottom"},
            "view": {"stroke": None},
            "locale": {"number": {"decimal": ",", "thousands": ".", "grouping": [3], "currency": ["R$ ", ""]}}}})
    return BASE, C, CART, DATA, MOD, MSG, PREM, R, alt, brl, brl_mil, date, json, math, mo, np, num, os, pct, pd


@app.cell
def _(C, DATA, R, mo):
    _logo = (DATA / "vitaliza-lockup-reverse.svg").read_text(encoding="utf-8")
    _auc = R["backtest"]["teste"]["lgbm"]["ipw"]["total"]["auc"]
    _rota = ('<svg class="vz-rota" viewBox="0 0 420 160" preserveAspectRatio="none" aria-hidden="true">'
             f'<path d="M10 120 C 90 120, 110 30, 190 40 S 300 140, 410 30" fill="none" stroke="{C["vital"]}" '
             'stroke-width="12" stroke-linecap="round" opacity=".9"/>'
             f'<circle cx="10" cy="120" r="11" fill="{C["pulso"]}"/><circle cx="410" cy="30" r="12" fill="none" '
             'stroke="#fff" stroke-width="5"/></svg>')
    mo.Html(f"""
    <style>
      .vz-hero {{ position: relative; overflow: hidden; background: radial-gradient(1200px 300px at 85% -40%, #1C3A52 0%, {C['asfalto']} 60%);
                  color: #fff; border-radius: 24px; padding: 28px 32px 26px; box-shadow: 0 18px 50px rgba(13,27,42,.25); }}
      .vz-hero .vz-rota {{ position: absolute; right: -10px; top: 10px; width: 46%; height: 85%; opacity: .55; }}
      .vz-hero .lock svg {{ height: 38px; width: auto; position: relative; }}
      .vz-hero h1 {{ font: italic 800 clamp(28px, 4vw, 44px)/1.05 Archivo, sans-serif; margin: 18px 0 6px; letter-spacing: -.01em; position: relative; }}
      .vz-hero p {{ color: #C9D3DC; font-size: 16px; margin: 0; max-width: 720px; position: relative; }}
      .vz-pills {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; position: relative; }}
      .vz-pill {{ border: 1px solid rgba(255,255,255,.22); background: rgba(255,255,255,.06); border-radius: 9999px;
                  padding: 6px 12px; font-size: 13px; color: #E7EEF3; }}
      .vz-pill b {{ color: {C['vital']}; }}
    </style>
    <div class="vz-hero">{_rota}
      <div class="lock">{_logo}</div>
      <h1>Motor de retenção</h1>
      <p>A mesma mensagem segura um assinante e acorda outro. Aqui se decide a quem falar, por qual canal, com qual
      oferta e a quem calar, com o texto escrito pela IA e conferido por guardrails.</p>
      <div class="vz-pills">
        <span class="vz-pill">Carteira de <b>30/09/2026</b></span>
        <span class="vz-pill">Risco: <b>LightGBM</b> · AUC {str(round(_auc, 3)).replace('.', ',')}</span>
        <span class="vz-pill">Texto: <b>GPT-6 Luna</b> · tom e verificação: <b>Jev</b></span>
        <span class="vz-pill">Juiz cego: <b>Gemini</b></span>
      </div>
    </div>""")
    return


@app.cell
def _(C, R, brl_mil, mo, num, pct):
    _cart = R["politica"]["carteira_30_09"]
    _onda = _cart["lucro_realizado_cenarios_brl"]
    _pp = R["roi"]["p_lucro_positivo"]
    _dano = R["politica"]["dano_evitado"]["dano_evitado_brl"]
    _res = _cart["resumo"]
    _quietos = _res["por_fila_acao"].get("deixar quieto | deixar quieto", 0)

    def _k(n, t, s, destaque=False):
        _n = f'<span style="background:{C["sol"]};padding:0 6px;border-radius:6px">{n}</span>' if destaque else n
        return (f'<div class="vz-k"><div class="vz-k-t">{t}</div><div class="vz-k-n">{_n}</div>'
                f'<div class="vz-k-s">{s}</div></div>')

    mo.Html(f"""
    <style>
      .vz-ks {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin: 18px 0 8px; }}
      .vz-k {{ background: #fff; border: 1px solid {C['line']}; border-radius: 20px; padding: 16px 18px;
               box-shadow: 0 1px 2px rgba(13,27,42,.04), 0 8px 24px rgba(13,27,42,.06); }}
      .vz-k-t {{ font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: {C['muted']}; font-weight: 600; }}
      .vz-k-n {{ font: 800 36px/1.1 Archivo, sans-serif; font-stretch: 75%; font-variant-numeric: tabular-nums; margin: 6px 0 4px; }}
      .vz-k-s {{ font-size: 14px; color: {C['muted']}; }}
    </style>
    <div class="vz-ks">
      {_k(brl_mil(_onda["base"]), "Valor de uma onda · base", f"depois do custo dos testes; pessimista {brl_mil(_onda['pessimista'])}", True)}
      {_k(pct(_pp["integrado"]), "Chance de lucro positivo", "integrando os cenários; > 99,9% no base e < 0,1% no pessimista")}
      {_k(brl_mil(_dano), "Dano evitado ao calar", f"{num(_quietos)} anuais parados ficam sem mensagem")}
      {_k(num(_res["contatados"]), "Contatos nesta onda", "cada um com uma oferta, um canal e um plano de contato")}
    </div>""")
    return


@app.cell
def _(ESTILO, mo):
    aba = mo.ui.tabs({"Carteira": "", "Ficha do cliente": "", "Segmentos de risco": "", "ROI": "", "Torneio de motores": "",
                      "Modelo de risco": ""},
                     value="Carteira")
    mo.vstack([ESTILO, aba])  # estilos das telas ficam sempre carregados
    return (aba,)


@app.cell
def _(C, mo, num):
    CANAL_ROT = {"email": "E-mail", "e-mail": "E-mail", "push": "Push", "whatsapp": "WhatsApp", "ligacao_cs": "Ligação do time",
                 "push+e-mail": "E-mail + push", "nenhum": "Sem contato"}
    _ic = {"E-mail": '<path d="M3 6h18v12H3z M3 7l9 6 9-6" />', "Push": '<path d="M7 3h10v18H7z M11 18h2" />',
           "WhatsApp": '<path d="M4 20l1.5-4A8 8 0 1 1 8 18.5z" />',
           "Ligação do time": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z" />',
           "Orçamento": '<path d="M3 7h18v10H3z M12 9v6" />', "E-mail + push": '<path d="M3 6h18v12H3z M3 7l9 6 9-6" />',
           "Sem contato": '<path d="M5 5l14 14 M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z" />'}

    def icone(nome, cor=None):
        return (f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="{cor or C["vital_strong"]}" '
                f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ic.get(nome, "")}</svg>')

    def medidor(nome, usado, teto, sub, fmt=num):
        _w = 0 if not teto else min(usado / teto, 1) * 100
        _cor = C["pulso"] if _w >= 99.5 else C["vital"]
        _t = f"{fmt(usado)} / {fmt(teto)}" if teto else fmt(usado)
        return (f'<div class="vz-m"><div class="vz-m-h">{icone(nome)}<span>{nome}</span></div><div class="vz-m-n">{_t}</div>'
                f'<div class="vz-bar"><div style="width:{_w if teto else 100:.0f}%;background:{_cor if teto else "#BFE9D8"}"></div></div>'
                f'<div class="vz-m-s">{sub}</div></div>')

    ESTILO = mo.Html(f"""<style>
      .vz-ms {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin:8px 0 14px; }}
      .vz-m {{ background:#fff; border:1px solid {C['line']}; border-radius:18px; padding:14px 16px; }}
      .vz-m-h {{ display:flex; align-items:center; gap:8px; font-weight:700; font-size:15px; }}
      .vz-m-n {{ font:800 24px/1.2 Archivo,sans-serif; font-stretch:80%; margin:6px 0 2px; font-variant-numeric:tabular-nums; }}
      .vz-m-s {{ color:{C['muted']}; font-size:13px; margin-top:6px; }}
      .vz-bar {{ height:8px; background:#E8EEEA; border-radius:9999px; overflow:hidden; margin-top:6px; }}
      .vz-bar > div {{ height:100%; border-radius:9999px; }}
      .vz-h2 {{ font:700 22px/1.25 Archivo,sans-serif; margin:10px 0 2px; }}
      .vz-lead {{ color:{C['muted']}; font-size:15px; margin:0 0 10px; max-width:900px; }}
      .vz-src {{ color:{C['muted']}; font-size:12px; margin-top:8px; }}
      .vz-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:14px; }}
      .vz-card {{ background:#fff; border:1px solid {C['line']}; border-radius:20px; padding:18px 20px;
                  box-shadow:0 1px 2px rgba(13,27,42,.04),0 8px 24px rgba(13,27,42,.06); }}
      .vz-lbl {{ font-size:12px; text-transform:uppercase; letter-spacing:.08em; color:{C['muted']}; font-weight:600; }}
      .vz-big {{ font:800 24px/1.15 Archivo,sans-serif; }}
      .vz-txt {{ font-size:15px; }}
      .vz-delta {{ font-size:14px; font-weight:600; margin-top:4px; }}
      .vz-tag {{ border:1.5px solid; border-radius:9999px; padding:3px 10px; font-size:13px; font-weight:700; }}
      .vz-f {{ display:grid; grid-template-columns:minmax(120px,1.3fr) 1fr 44px; align-items:center; gap:10px; font-size:14px; margin-top:8px; }}
      .vz-f-b {{ height:8px; background:#EEF2EF; border-radius:9999px; overflow:hidden; }} .vz-f-b > div {{ height:100%; border-radius:9999px; }}
      .vz-f em {{ font-style:normal; color:{C['muted']}; font-size:12px; }}
      .vz-chip {{ display:inline-block; border-radius:9999px; padding:3px 10px; font-size:13px; margin:3px 6px 3px 0; border:1px solid {C['line']}; }}
      .vz-chip.ok {{ border-color:#9FD9C2; color:{C['retencao']}; background:#F1FBF6; }}
      .vz-chip.bad {{ border-color:#F3B4A6; color:{C['risco']}; background:#FFF5F2; }}
      .vz-chip.warn {{ border-color:#F5D27A; color:#7A5600; background:#FFF8E1; }}
      .vz-msgwrap {{ display:flex; justify-content:center; padding:18px; background:linear-gradient(180deg,#EEF3F0,#F7FAF8); border-radius:18px; margin-top:8px; }}
      .vz-phone {{ width:min(340px,100%); border-radius:28px; background:#0D1B2A; padding:10px; box-shadow:0 20px 40px rgba(13,27,42,.25); }}
      .vz-wa-top {{ color:#fff; font-weight:700; padding:6px 12px 10px; font-size:14px; }}
      .vz-wa-bg {{ background:#E5DDD5; border-radius:20px; padding:14px 10px; min-height:180px; }}
      .vz-wa {{ background:#DCF8C6; border-radius:12px 12px 12px 3px; padding:10px 12px 20px; font-size:15px; position:relative; max-width:92%; }}
      .vz-wa-h {{ position:absolute; right:8px; bottom:3px; font-size:11px; color:#4A7A5A; }}
      .vz-push {{ width:min(360px,100%); background:rgba(255,255,255,.96); border-radius:18px; padding:12px 14px; font-size:15px;
                  box-shadow:0 10px 30px rgba(13,27,42,.15); border:1px solid {C['line']}; }}
      .vz-push-h {{ font-size:12px; color:{C['muted']}; letter-spacing:.06em; margin-bottom:4px; display:flex; align-items:center; gap:6px; }}
      .vz-dot {{ width:14px; height:14px; border-radius:4px; background:{C['vital']}; display:inline-block; }}
      .vz-mail {{ width:min(560px,100%); background:#fff; border-radius:14px; border:1px solid {C['line']}; box-shadow:0 10px 30px rgba(13,27,42,.10); }}
      .vz-mail-h {{ padding:12px 16px; border-bottom:1px solid {C['line']}; font-size:13px; color:{C['muted']}; }}
      .vz-mail-h span {{ display:block; color:{C['ink']}; font-weight:700; font-size:16px; margin-top:4px; }}
      .vz-mail-b {{ padding:14px 16px; font-size:15px; line-height:1.5; }}
      .vz-cta {{ display:inline-block; margin-top:12px; background:{C['vital']}; color:{C['ink']}; font-weight:700; padding:8px 16px; border-radius:9999px; }}
      .vz-script {{ width:min(560px,100%); background:#fff; border-left:4px solid {C['vital']}; border-radius:10px; padding:14px 16px; font-size:15px; }}
      .vz-det summary {{ cursor:pointer; color:{C['muted']}; font-size:14px; margin-top:10px; }}
      .vz-mono {{ font-family:'JetBrains Mono',monospace; font-size:12.5px; white-space:pre-wrap; background:#F7FAF8; border-radius:10px; padding:10px; }}
    </style>""")
    return CANAL_ROT, ESTILO, icone, medidor


@app.cell
def _(R):
    # Segmentação v3 (decisão 78): os mesmos 11 segmentos do Report da S5 e do Plano da S10
    SEGS = (R.get("segmentos") or {}).get("lista") or []
    SEG_ID = {x["segmento_id"]: x for x in SEGS}
    SEG_NOMES = [x["segmento"] for x in SEGS]
    FAIXA_COR = {"alto": ("#C43B15", "#FBE7E1"), "médio": ("#7A5600", "#FFF3D6"), "baixo": ("#00876A", "#DDF3EA")}

    def selo_faixa(f):
        _c, _b = FAIXA_COR.get(f, ("#4A5A68", "#F3F6F4"))
        return (f'<span style="background:{_b};color:{_c};border-radius:9999px;padding:2px 10px;font-size:13px;'
                f'font-weight:700;white-space:nowrap">risco {f}</span>')
    return SEGS, SEG_ID, SEG_NOMES, selo_faixa


@app.cell
def _(SEG_NOMES, aba, mo):
    mo.stop(aba.value != "Carteira")
    fila = mo.ui.radio(["P1 · mensal", "P2 · anual ativo", "R · renovação desligada", "Deixar quieto"],
                       value="P1 · mensal", inline=True, label="Fila")
    ordem = mo.ui.switch(label="Ordenar só por risco", value=False)
    c_seg = mo.ui.dropdown(["Todos os segmentos"] + SEG_NOMES, value="Todos os segmentos", label="Segmento")
    mo.vstack([fila, mo.hstack([c_seg, ordem], justify="start", gap=1.5, wrap=True)], gap=0.5)
    return c_seg, fila, ordem


@app.cell
def _(CANAL_ROT, CART, ESTILO, PREM, R, aba, brl, brl_mil, c_seg, fila, medidor, mo, num, ordem, pct):
    mo.stop(aba.value != "Carteira")
    _res = R["politica"]["carteira_30_09"]["resumo"]
    _fid = {"P1 · mensal": "P1", "P2 · anual ativo": "P2", "R · renovação desligada": "R", "Deixar quieto": "deixar quieto"}[fila.value]
    _canais = CART[CART.acao == "contatar"].canal.map(lambda c: CANAL_ROT.get(c, c)).value_counts()
    _wa, _cs = int(_canais.get("WhatsApp", 0)), int(_canais.get("Ligação do time", 0))
    _ct = CART[CART.acao == "contatar"]
    _planos = _ct.plano_contato.fillna("") if "plano_contato" in _ct else _ct.canal.astype(str)
    _em = int(_canais.get("E-mail", 0) + _canais.get("E-mail + push", 0))
    _pu = int(_planos.str.contains("push", case=False).sum())
    _med = ('<div class="vz-ms">'
            + medidor("E-mail", _em, 0, "sem teto; custo por envio nas premissas")
            + medidor("Push", _pu, 0, "no máximo 1 por semana por cliente")
            + medidor("WhatsApp", _wa, _res["teto_whatsapp"], "teto mensal; usado só no teste em R")
            + medidor("Ligação do time", _cs, _res["teto_cs"], "capacidade do CS no mês")
            + medidor("Orçamento", _res["custo_reservado_brl"], _res["orcamento_brl"], "reserva de cupom com resgate de 100%", brl)
            + "</div>")
    _f = CART[CART.fila == _fid].copy()
    _n_fila = len(_f)
    if c_seg.value != "Todos os segmentos" and "segmento_nome" in _f:
        _f = _f[_f.segmento_nome == c_seg.value]
    _txt = {"P1": "Mensal com renovação ligada. O desafio grátis é o padrão; um sorteio de 20% recebe cupom (teste E1).",
            "P2": "Anual com renovação ligada e treinando. O desafio grátis reduziu o desligamento em "
                  f"{num(-PREM['uplift_anual_ativo_desafio']['valor'] * 100, 1)} p.p. na campanha de agosto.",
            "R": "Renovação já desligada. Os canais escassos vão para cá, dentro dos tetos, como testes: ligação do time e WhatsApp.",
            "deixar quieto": "Anual sem treinar há 2 meses. Qualquer mensagem aumentou o desligamento em "
                             f"{num(PREM['uplift_anual_parado_qualquer']['valor'] * 100)} p.p.: aqui, o lucro é não contatar."}[_fid]
    if _fid == "R":
        _f["_o"] = (_f.acao != "contatar").astype(int)
        _f = _f.sort_values(["_o", "dias_ate_renovacao"])
    elif _fid == "deixar quieto":
        _f = _f.sort_values("dias_ate_renovacao")
    else:
        _f = _f.sort_values("p_churn" if ordem.value else "ganho_esperado_brl", ascending=False)
    _perda = R["politica"]["curva_arena"]["lucro_politicas"].get("pi_menos_risco_no_pico_brl")
    _aviso = (f"Ordenar só por risco perde {brl_mil(_perda)} no pico da curva: põe na frente quem sairia de qualquer jeito "
              "e quem não deve ser perturbado." if ordem.value and _fid in ("P1", "P2") and _perda else "")
    _quieto_pp = R["politica"]["dano_evitado"]["dano_evitado_brl"] / max(_res["por_fila_acao"].get("deixar quieto | deixar quieto", 1), 1)
    _valor_rot = {"P1": "Ganho esperado", "P2": "Ganho esperado", "R": "Custo do teste", "deixar quieto": "Valor de calar"}[_fid]
    if _fid == "deixar quieto":
        _valor = _f.acao.map(lambda a: brl(_quieto_pp, 2) if a == "deixar quieto" else "—")
    elif _fid == "R":
        _valor = _f.ganho_esperado_brl.map(lambda v: brl(abs(v), 2) if v else "—")
    else:
        _valor = _f.ganho_esperado_brl.map(lambda v: brl(v, 2))
    _plano = _f["plano_contato"] if "plano_contato" in _f else _f.canal.map(lambda c: CANAL_ROT.get(c, c))
    _segcol = _f["segmento_nome"] if "segmento_nome" in _f else _f.persona
    _tab = (_f.assign(Cliente=_f.user_id, Segmento=_segcol, Ação=_f.acao.str.replace("_", " "),
                      Canal=_f.canal.map(lambda c: CANAL_ROT.get(c, c)), Plano=_plano,
                      Risco=_f.p_churn.map(lambda v: "fora do modelo" if v != v else pct(v)), Valor=_valor)
            [["Cliente", "Segmento", "Ação", "Canal", "Plano", "Risco", "Valor"]].rename(columns={"Valor": _valor_rot}))
    _filtro = (f' Filtro: <b>{c_seg.value}</b>, {num(len(_f))} de {num(_n_fila)} da fila.'
               if c_seg.value != "Todos os segmentos" else "")
    _acoes = " · ".join(f"{k.replace('_', ' ')} {num(v)}" for k, v in _f.acao.value_counts().items())
    mo.vstack([
        ESTILO,
        mo.Html('<div class="vz-h2">Cada contato tem um canal, e os canais escassos vão para os testes</div>'
                '<p class="vz-lead">E-mail e push levam o padrão. WhatsApp e ligação do time ficam dentro do teto e servem para aprender.</p>'
                + _med),
        mo.Html(f'<div class="vz-h2">{fila.value}: {num(len(_f))} clientes</div><p class="vz-lead">{_txt} {_acoes}.{_filtro}</p>'
                + (f'<p class="vz-lead" style="color:#C43B15">{_aviso}</p>' if _aviso else "")),
        mo.ui.table(_tab.head(400).reset_index(drop=True), selection=None, page_size=12, show_column_summaries=False,
                    show_data_types=False, wrapped_columns=["Plano"]),
        mo.Html('<div class="vz-src">Fonte: regra π (notebook 12) sobre o score de produção do LightGBM em 30/09 (notebook 11). '
                '"Controle" = sem contato dentro do teste; "holdout" = 10% permanente para medir a política. '
                'Segmento = persona, modalidade principal e tipo de corredor (aba "Segmentos de risco").</div>'),
    ])
    return


@app.cell
def _(CART, SEG_NOMES, aba, mo):
    mo.stop(aba.value != "Ficha do cliente")
    f_seg = mo.ui.dropdown(["Todos"] + SEG_NOMES, value="Todos", label="Segmento")
    f_fila = mo.ui.dropdown({"P1 · mensal": "P1", "P2 · anual ativo": "P2", "R · renovação desligada": "R",
                             "Deixar quieto": "deixar quieto"}, value="P1 · mensal", label="Fila")
    f_persona = mo.ui.dropdown(["Todas"] + sorted(CART.persona.dropna().unique().tolist()), value="Todas", label="Persona")
    f_ctrl = mo.ui.checkbox(label="Incluir controle e holdout", value=False)
    _passo = ('<div style="flex:1;min-width:150px;background:{bg};border-radius:14px;padding:10px 12px;font-size:14px">'
              '<b style="display:block">{t}</b>{d}</div>')
    _seta = '<div style="align-self:center;font-weight:800;color:#4A5A68">→</div>'
    _fluxo = ('<div style="display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 4px">'
              + _passo.format(bg="#D6F6E9", t="1 · Segmento (negócio)", d="a persona dá o tom do briefing e o segmento dá o gancho do desafio")
              + _seta + _passo.format(bg="#E6ECFB", t="2 · Score (modelo)", d="o risco ordena a fila e vira faixa de risco e 3 fatores")
              + _seta + _passo.format(bg="#F3F6F4", t="3 · Prompt", d="briefing + oferta e canal da π + segmento, gancho, faixa e fatores + números do treino")
              + _seta + _passo.format(bg="#D6F6E9", t="4 · Mensagem", d="JSON com guardrails; segmento, faixa e fatores nunca aparecem no texto")
              + "</div>")
    mo.vstack([mo.Html('<div class="vz-h2">Ficha do cliente</div><p class="vz-lead">Do risco à mensagem: o segmento alimenta o '
                       'briefing da GenAI e o score ordena a fila; a regra π decide canal e oferta, e a IA escreve com guardrails.</p>'
                       + _fluxo),
               mo.hstack([f_fila, f_persona, f_seg, f_ctrl], justify="start", wrap=True, gap=1.2)], gap=0.3)
    return f_ctrl, f_fila, f_persona, f_seg


@app.cell
def _(CANAL_ROT, CART, MSG, aba, f_ctrl, f_fila, f_persona, f_seg, mo, pct):
    mo.stop(aba.value != "Ficha do cliente")
    _a = CART[CART.fila == f_fila.value]
    if f_persona.value != "Todas":
        _a = _a[_a.persona == f_persona.value]
    if f_seg.value != "Todos" and "segmento_nome" in _a:
        _a = _a[_a.segmento_nome == f_seg.value]
    if not f_ctrl.value and f_fila.value != "deixar quieto":
        _a = _a[_a.acao == "contatar"]
    _com_msg = set(MSG.user_id) if not MSG.empty else set()
    _a = _a.assign(_m=_a.user_id.isin(_com_msg)).sort_values(["_m", "p_churn"], ascending=[False, False]).head(500)
    _lista = _a.assign(
        Cliente=_a.user_id, Segmento=_a["segmento_nome"] if "segmento_nome" in _a else _a.persona,
        Canal=_a.canal.map(lambda c: CANAL_ROT.get(c, c)),
        Risco=_a.p_churn.map(lambda v: "fora do modelo" if v != v else pct(v, 0)),
        Mensagem=_a._m.map({True: "✓ pronta", False: "template"}))[["Cliente", "Segmento", "Canal", "Risco", "Mensagem"]]
    cliente = mo.ui.table(_lista.reset_index(drop=True), selection="single", initial_selection=[0] if len(_lista) else None,
                          page_size=6, show_column_summaries=False, show_data_types=False, show_download=False,
                          label="")
    mo.vstack([
        mo.Html('<div class="vz-lbl" style="margin-top:6px">Escolha o cliente</div>'
                f'<p class="vz-lead" style="margin:2px 0 6px">{len(_lista)} clientes no filtro, com mensagem pronta primeiro. '
                'Use a busca para achar por id, segmento ou canal e clique na linha.</p>'),
        cliente,
    ], gap=0.2)
    return (cliente,)


@app.cell
def _(aba, cliente, mo):
    mo.stop(aba.value != "Ficha do cliente")
    _sel = cliente.value
    cliente_id = None if _sel is None or len(_sel) == 0 else str(_sel["Cliente"].iloc[0])
    return (cliente_id,)


@app.cell
def _(CART, aba, cliente_id, mo):
    mo.stop(aba.value != "Ficha do cliente" or cliente_id is None)
    _r = CART[CART.user_id == cliente_id].iloc[0]

    def _v(c, teto):
        x = _r.get(c)
        return int(min(round(x), teto)) if x == x and x is not None else 0

    s_dias = mo.ui.slider(0, 31, step=1, value=_v("dias_ult_mes_taxa", 31), label="Dias ativos no último mês", show_value=True, full_width=True)
    s_posts = mo.ui.slider(0, 30, step=1, value=_v("posts_3m", 30), label="Posts no feed em 3 meses", show_value=True, full_width=True)
    s_con = mo.ui.slider(0, 100, step=1, value=_v("conexoes", 100), label="Conexões no app", show_value=True, full_width=True)
    return s_con, s_dias, s_posts


@app.cell
def _(DATA, MOD, np):
    import lightgbm as lgb
    BST = lgb.Booster(model_str=(DATA / "lgbm.txt").read_text(encoding="utf-8"))

    def rescore(linha, dias_ult=None, posts=None, conexoes=None):
        """Re-pontua o cliente com o modelo de produção (árvores + Platt), mudando só as variáveis dos controles.
        A média de 3 meses e a tendência acompanham a mudança do último mês."""
        x = {v: float(linha[f"m_{v}"]) for v in MOD["vars"]}
        if dias_ult is not None:
            _ult0 = float(linha.get("dias_ult_mes_taxa") or 0)
            _media0 = float(linha.get("dias_ativos_mes") or 0)
            _meses = max(float(linha.get("meses_assinante_3m") or 3), 1.0)
            _media = max(_media0 + (dias_ult - _ult0) / _meses, 0)
            x["x_dias_ult_mes_taxa"] = np.log1p(dias_ult)
            x["x_dias_ativos_mes"] = np.log1p(_media)
            x["x_tendencia"] = float(np.log((dias_ult + 1) / (_media + 1)))
        if posts is not None:
            x["x_posts_3m"] = np.log1p(posts)
        if conexoes is not None:
            x["x_conexoes"] = np.log1p(conexoes)
        X = np.array([[x[v] for v in MOD["vars"]]])
        s = float(np.clip(BST.predict(X)[0], 1e-6, 1 - 1e-6))
        p = 1 / (1 + np.exp(MOD["platt_a"] * np.log(s / (1 - s)) + MOD["platt_b"]))
        return float(p), dict(zip(MOD["vars"], BST.predict(X, pred_contrib=True)[0][:-1]))
    return (rescore,)


@app.cell
def _(mo):
    gerar = mo.ui.run_button(label="Gerar de novo ao vivo (GPT-6 Luna + Jev)", kind="success")
    get_n, set_n = mo.state(0)
    return gerar, get_n, set_n


@app.cell
def _(BASE, C, CANAL_ROT, CART, ESTILO, MSG, R, SEG_ID, aba, brl, cliente_id, date, gerar, get_n, icone, json, math, mo, os,
      pct, rescore, s_con, s_dias, s_posts, selo_faixa, set_n):
    mo.stop(aba.value != "Ficha do cliente" or cliente_id is None)
    _r = CART[CART.user_id == cliente_id].iloc[0]
    _tem_p = _r.p_churn == _r.p_churn
    _ROT = {"x_tempo_casa_meses": "tempo de casa", "x_dias_ate_renovacao": "dias até a próxima cobrança",
            "x_posts_3m": "posts no feed (3 meses)", "x_pct_ar_livre": "% de treinos ao ar livre",
            "x_dias_ult_mes_taxa": "dias ativos no último mês", "x_dias_ativos_mes": "dias ativos por mês (média)",
            "x_tendencia": "tendência de uso", "x_minutos_mes": "minutos por mês", "x_conexoes": "conexões no app",
            "x_evento_futuro": "evento-alvo com data (onboarding)", "x_dias_ate_evento": "dias até o evento-alvo",
            "x_lesao_posts_90d": "post sobre lesão ou pausa", "x_sessoes_app_mes": "sessões no app por mês",
            "x_desligou_antes": "já desligou a renovação antes", "x_canal_app_store": "cobrança na App Store",
            "x_canal_google_play": "cobrança no Google Play", "x_canal_web_cartao": "cobrança no cartão (site)",
            "x_publico_P2": "plano anual", "x_treinos_3m": "treinos em 3 meses", "x_pct_companhia": "% de treinos com companhia",
            "x_treinos_companhia_3m": "treinos com companhia", "x_recusas_pagto_90d": "cobranças recusadas (90 dias)",
            "x_meses_assinante_3m": "meses como assinante (janela)", "x_evento_passou_90d": "evento-alvo passou há pouco",
            "x_zero_treino_2m": "zero treino em 2 meses", "x_sem_treino_3m": "sem treino em 3 meses", "x_relogio": "relógio conectado"}

    # ---- risco: score de 30/09 e re-score ao vivo
    if _tem_p:
        _p0, _ = rescore(_r)
        _p1, _c1 = rescore(_r, s_dias.value, s_posts.value, s_con.value)
        _top = sorted(_c1.items(), key=lambda kv: -abs(kv[1]))[:5]
        _mx = max(abs(v) for _, v in _top) or 1
        _barras = "".join(
            f'<div class="vz-f"><span>{_ROT.get(k, k)}</span><div class="vz-f-b"><div style="width:{abs(v) / _mx * 100:.0f}%;'
            f'background:{C["risco"] if v > 0 else C["retencao"]}"></div></div><em>{"sobe" if v > 0 else "desce"}</em></div>'
            for k, v in _top)
        _ang = 2 * math.pi * min(_p1, 0.999)
        _x, _y = 60 + 48 * math.sin(_ang), 60 - 48 * math.cos(_ang)
        _cor = C["pulso"] if _p1 >= .25 else C["sol"] if _p1 >= .12 else C["vital"]
        _anel = (f'<svg width="120" height="120" viewBox="0 0 120 120" role="img" aria-label="risco {pct(_p1, 0)}">'
                 f'<circle cx="60" cy="60" r="48" fill="none" stroke="#E8EEEA" stroke-width="12"/>'
                 f'<path d="M60 12 A48 48 0 {1 if _p1 > .5 else 0} 1 {_x:.1f} {_y:.1f}" fill="none" stroke="{_cor}" '
                 f'stroke-width="12" stroke-linecap="round"/><text x="60" y="68" text-anchor="middle" font-family="Archivo" font-weight="800" '
                 f'font-size="26" fill="{C["ink"]}">{pct(_p1, 0)}</text></svg>')
        _delta = _p1 - _p0
        _mudou = (f'<div class="vz-delta" style="color:{C["risco"] if _delta > 0 else C["retencao"]}">{"▲" if _delta > 0 else "▼"} '
                  f'{pct(abs(_delta))} vs. o score de 30/09 ({pct(_p0)})</div>' if abs(_delta) >= 0.0005 else
                  '<div class="vz-delta" style="color:#4A5A68">Mexa nos controles para re-pontuar ao vivo.</div>')
        _faixa = "alta" if _p1 >= .25 else "média" if _p1 >= .12 else "baixa"
        _risco_html = (f'<div class="vz-card"><div class="vz-lbl">Risco de sair em 60 dias · calibrado</div>'
                       f'<div style="display:flex;gap:16px;align-items:center;margin-top:6px">{_anel}<div><div class="vz-big">faixa {_faixa}</div>'
                       f'{_mudou}</div></div><div class="vz-lbl" style="margin-top:12px">O que mais pesa (SHAP, recalculado ao vivo)</div>{_barras}</div>')
    else:
        _p0 = _p1 = None
        _risco_html = ('<div class="vz-card"><div class="vz-lbl">Risco</div><div class="vz-big" style="margin-top:6px">fora do modelo</div>'
                       '<p class="vz-lead">A renovação já está desligada: o desfecho aqui é religar, e o modelo de risco não se aplica.</p></div>')

    # ---- decisão da regra π
    _canal = CANAL_ROT.get(_r.canal, _r.canal)
    _siegel = {"deixar quieto": ("não perturbe", C["risco"]), "controle": ("controle do teste", C["neutro"]),
               "contatar": ("contatar", C["retencao"])}.get(_r.acao, (str(_r.acao).replace("_", " "), C["neutro"]))
    _res = R["politica"]["carteira_30_09"]["resumo"]
    _quieto_pp = R["politica"]["dano_evitado"]["dano_evitado_brl"] / max(_res["por_fila_acao"].get("deixar quieto | deixar quieto", 1), 1)
    if _r.acao == "deixar quieto":
        _valor = f'Valor de calar: <b>≈ {brl(_quieto_pp, 2)}</b> por pessoa (dano evitado)'
    elif _r.fila == "R":
        _valor = f'Custo do teste: <b>{brl(abs(_r.ganho_esperado_brl), 2)}</b> (efeito zero no cenário base: nunca testado)'
    else:
        _g = _r.ganho_esperado_brl
        _valor = f'Ganho esperado: <b>{brl(_g, 2)}</b>'
        if _tem_p and _p0 and abs(_p1 - _p0) >= 0.0005:
            _valor += f'<br>Com o re-score: <b>≈ {brl(_g * _p1 / _p0, 2)}</b>. O estrato decide a ação; o risco muda a posição na fila.'
    _plano = _r.get("plano_contato") if isinstance(_r.get("plano_contato"), str) else f"{_canal} no dia 0"
    try:
        from vitaliza import mensagens as _mb
        _bp = _mb.PERSONAS.get(_r.persona) or {}
    except Exception:  # noqa: BLE001
        _bp = {}
    _briefing = (f'<div class="vz-txt" style="margin-top:6px"><b>Briefing da GenAI ({_r.persona}):</b> tom {_bp.get("tom")}; '
                 f'valorizar {_bp.get("valorizar")}</div>' if _bp else "")
    _decisao_html = (f'<div class="vz-card"><div class="vz-lbl">Decisão da regra π</div>'
                     f'<div style="display:flex;align-items:center;gap:10px;margin:8px 0;flex-wrap:wrap">{icone(_canal)}<div class="vz-big">{_canal}</div>'
                     f'<span class="vz-tag" style="border-color:{_siegel[1]};color:{_siegel[1]}">{_siegel[0]}</span></div>'
                     f'<div class="vz-txt"><b>Oferta:</b> {str(_r.oferta).replace("_", " ")}</div>'
                     f'<div class="vz-txt"><b>Plano de contato:</b> {_plano}</div>'
                     f'<div class="vz-txt" style="margin-top:6px">{_valor}</div>{_briefing}<div class="vz-lead" style="margin-top:8px">{_r.motivo}</div></div>')

    # ---- segmento do cliente (v3): onde o risco mora e como falar
    _sg = SEG_ID.get(str(_r.get("segmento"))) if "segmento" in _r.index else None
    if _sg:
        _pseg = {"P1": _sg.get("p_P1"), "P2": _sg.get("p_P2")}.get(_r.publico)
        _comp = (f'Risco médio do segmento neste plano: <b>{pct(_pseg)}</b>; o deste cliente é <b>{pct(_r.p_churn)}</b>, '
                 f'{"acima" if _r.p_churn > _pseg else "abaixo"} da média do segmento.' if _tem_p and _pseg else
                 'Sem score: a renovação já está desligada.')
        _nivel = " → ".join(x for x in [_sg.get("nivel1"), _sg.get("nivel2")] if x and x != "—")
        _tc = (R.get("segmentos") or {}).get("tempo_de_casa") or {}
        _fase = _r.get("fase") if "fase" in _r.index else None
        _fase_html = ""
        if isinstance(_fase, str) and _tc:
            _meses = float(_r.get("tempo_casa_meses") or 0)
            _tempo = (f"{_meses:.0f} meses" if _meses >= 1.5 else "menos de 2 meses") if _meses < 24 else f"{_meses / 12:.1f} anos".replace(".", ",")
            _cel = ((_tc.get("por_segmento", {}).get(str(_r.get("segmento")), {}).get(_r.publico) or {}).get(_fase) or {})
            _pub = ((_tc.get("fase_publico", {}).get(_r.publico) or {}).get(_fase) or {})
            if _cel.get("taxa") is not None:
                _hist = (f'Saída histórica de {_sg["segmento"]} nesta fase: <b>{pct(_cel["taxa"])}</b> em 60 dias '
                         f'(todos nesta fase e plano: {pct(_pub["taxa"])}).')
            elif _pub.get("taxa") is not None:
                _hist = (f'Poucos casos deste segmento nesta fase (menos de 100): sem leitura. Todos nesta fase e plano: '
                         f'<b>{pct(_pub["taxa"])}</b> em 60 dias.')
            else:
                _hist = "Sem leitura histórica: a renovação já está desligada."
            _bf = ((R.get("plano_s10", {}).get("segmentos") or {}).get("fases", {}).get("por_fase", {}).get(_fase) or {})
            _fase_html = (f'<div class="vz-txt" style="margin-top:8px;padding-top:8px;border-top:1px solid {C["line"]}">'
                          f'<b>Tempo de casa:</b> {_tempo} · fase <b>{_fase.split(" (")[0]}</b> ({_fase.split("(")[1].rstrip(")")}). {_hist}</div>'
                          + (f'<div class="vz-txt"><b>O que a fase muda [H]:</b> {_bf["gancho"]} {_bf["tom"]}</div>' if _bf else ""))
        _seg_html = (f'<div class="vz-card" style="border-left:6px solid {_sg["cor"]}"><div class="vz-lbl">Segmento do cliente</div>'
                     f'<div style="display:flex;align-items:center;gap:10px;margin:8px 0;flex-wrap:wrap"><div class="vz-big">{_sg["segmento"]}</div>'
                     f'{selo_faixa(_sg["faixa"])}</div>'
                     f'<div class="vz-lead" style="margin:0 0 6px">{_nivel} · {_sg["quem"]}</div>'
                     f'<div class="vz-txt">{_comp}</div>'
                     f'<div class="vz-txt" style="margin-top:6px"><b>Gancho do desafio:</b> {_sg["gancho"]}</div>'
                     f'<div class="vz-txt"><b>Tom:</b> {_sg["tom"]}</div>'
                     f'<div class="vz-txt"><b>Hipótese de por que sai [H]:</b> {_sg["driver"].replace(" [H]", "")}</div>{_fase_html}'
                     f'<div class="vz-lead" style="margin-top:8px">O segmento escolhe o gancho e o tom; a oferta vem do estrato e a '
                     f'posição na fila vem do score. O tempo de casa já está dentro do score. O nome do segmento e o da fase nunca aparecem na mensagem.</div></div>')
    else:
        _seg_html = ""

    # ---- mensagens: pré-geradas (principal, alternativa, roteiro CS) ou geradas agora
    _m = MSG[MSG.user_id == cliente_id] if not MSG.empty else MSG
    _versoes = {}
    for _row in (_m.itertuples() if len(_m) else []):
        _d = json.loads(_row.resultado)
        _versoes.setdefault(CANAL_ROT.get(_d.get("canal"), _d.get("canal")), _d)  # principal, alternativa, prévia, roteiro
    _aviso = ""
    if gerar.value and _r.acao == "contatar":
        if not (os.environ.get("OPENROUTER_API_KEY") and os.environ.get("TYPESAFE_API_KEY")):
            _aviso = "Modo demo: sem chave de API neste ambiente."
        elif get_n() >= 5:
            _aviso = "Limite de 5 gerações ao vivo por sessão atingido."
        else:
            from vitaliza import llm, mensagens
            llm.LOG = BASE / "custos_app.jsonl"
            _ls = llm.LOG.read_text(encoding="utf-8").splitlines() if llm.LOG.exists() else []
            if sum(json.loads(l).get("custo_usd") or 0 for l in _ls if json.loads(l)["quando"].startswith(str(date.today()))) >= 0.5:
                _aviso = "Teto diário de US$ 0,50 de geração ao vivo atingido."
            else:
                _fn = getattr(mensagens, "gerar_versoes", None)
                _novas = _fn(_r, tarefa="app_ao_vivo") if _fn else [mensagens.gerar_mensagem(_r, tarefa="app_ao_vivo", teto_usd=None)]
                for _d in (_novas.values() if isinstance(_novas, dict) else _novas):
                    _d["origem_app"] = "gerada agora"
                    _versoes[CANAL_ROT.get(_d.get("canal"), _d.get("canal"))] = _d
                set_n(get_n() + 1)

    def _bolha(d):
        _t = (d.get("texto") or "").replace("{nome}", "Ana").replace("\n", "<br>")
        _c = CANAL_ROT.get(d.get("canal"), d.get("canal"))
        if _c == "WhatsApp":
            return (f'<div class="vz-phone"><div class="vz-wa-top">Vitaliza</div><div class="vz-wa-bg"><div class="vz-wa">{_t}'
                    '<span class="vz-wa-h">09:12 ✓✓</span></div></div></div>')
        if _c == "E-mail":
            _s = (d.get("assunto") or "").replace("{nome}", "Ana")
            _cta = f'<div class="vz-cta">{d.get("cta")}</div>' if d.get("cta") else ""
            return (f'<div class="vz-mail"><div class="vz-mail-h"><b>Vitaliza</b> &lt;oi@vitaliza.app&gt;<span>{_s}</span></div>'
                    f'<div class="vz-mail-b">{_t}<br>{_cta}</div></div>')
        if _c == "Ligação do time":
            _rt = d.get("roteiro") or {}
            if _rt:
                _t = (f'<b>Abertura</b><br>{_rt.get("abertura", "")}<br><br><b>Pontos</b><ul>'
                      + "".join(f"<li>{p}</li>" for p in _rt.get("pontos", [])) + f'</ul><b>Fechamento</b><br>{_rt.get("fechamento", "")}')
            return f'<div class="vz-script">{_t.replace("{nome}", "Ana")}</div>'
        return f'<div class="vz-push"><div class="vz-push-h"><span class="vz-dot"></span>VITALIZA · agora</div>{_t}</div>'

    def _chips(d):
        _out = "".join(f'<span class="vz-chip {"ok" if v else "bad"}">{"✓" if v else "✗"} {k.replace("_", " ")}</span>'
                       for k, v in (d.get("guardrails") or {}).items() if v is not None)
        _cf = d.get("jev_confianca")
        if d.get("revisar_humano") and _cf is not None:
            _out += f'<span class="vz-chip warn">Jev: confiança {str(round(_cf, 2)).replace(".", ",")} &lt; 0,65 → revisão humana</span>'
        if d.get("motivo_revisao"):
            _out += f'<span class="vz-chip warn">revisão: {d["motivo_revisao"]}</span>'
        if (d.get("n_tentativas") or 1) > 1:
            _out += f'<span class="vz-chip warn">aprovada na {d.get("n_tentativas")}ª tentativa</span>'
        return _out

    if _r.acao != "contatar":
        _msg_ui = mo.Html(f'<div class="vz-card"><div class="vz-lbl">Mensagem</div><div class="vz-big" style="margin-top:6px">Nenhuma: a decisão é '
                          f'{"não perturbar" if _r.acao == "deixar quieto" else "não contatar nesta onda"}</div>'
                          f'<p class="vz-lead">{_r.motivo}</p></div>')
    else:
        if not _versoes:
            from vitaliza import mensagens as _mm
            _pl = _mm.plano_de(_r)
            _of, _ca = _mm.normalizar_oferta(_r.oferta, _pl), _mm.normalizar_canal(_r.canal)
            _versoes[CANAL_ROT.get(_ca, _ca)] = {**_mm.template(_of, _ca), "canal": _ca, "oferta": _of, "tom": "template seguro",
                                                "guardrails": {}, "custo_usd": 0.0, "origem_app": "template seguro"}
        _abas = {}
        for _c in sorted(_versoes, key=lambda c: (c != _canal, _versoes[c].get("versao") == "previa_whatsapp", c)):
            _d = _versoes[_c]
            _usd = _d.get("custo_usd") or 0
            _rot = ("Canal da regra · " if _c == _canal else
                    "Prévia · " if _d.get("versao") == "previa_whatsapp" else "Versão alternativa · ") + _c
            _origem = _d.get("origem_app") or ("template seguro" if _d.get("origem") == "template" else "pré-gerada em lote")
            if _d.get("versao") == "previa_whatsapp":
                _origem += " · não será enviada: WhatsApp fica reservado ao teste em R (teto de 1.500/mês)"
            _meta = (f'{_origem} · tom: {_d.get("tom")} · custo {brl(_usd * 5.5, 4)} (US$ {str(round(_usd, 5)).replace(".", ",")}) · '
                     f'{"vai para revisão humana" if _d.get("revisar_humano") else "liberada"}')
            _payload = {k: _d.get(k) for k in ["canal", "oferta", "assunto", "texto", "cta", "roteiro", "tom", "prob_tom", "revisar_humano",
                                              "guardrails", "jev_p_culpa", "jev_p_voz", "jev_confianca", "n_tentativas", "modelo", "custo_usd"]
                        if _d.get(k) is not None}
            _entrada = {k: _d.get(k) for k in ["persona", "plano", "fatos", "contexto_modelo"] if _d.get(k) is not None}
            if _sg and isinstance(_entrada.get("contexto_modelo"), dict) and "segmento_v3" not in _entrada["contexto_modelo"]:
                _entrada["na_geracao_ao_vivo_entram_tambem"] = {"segmento_v3": _sg["segmento"], "gancho_do_segmento": _sg["gancho"],
                                                                 "fase_tempo_de_casa": _r.get("fase") if "fase" in _r.index else None}
            _abas[_rot] = mo.Html(
                ESTILO.text  # o conteúdo das abas do marimo fica isolado: os estilos vão junto
                + f'<div class="vz-lead">{_meta}</div><div class="vz-msgwrap">{_bolha(_d)}</div><div style="margin-top:10px">{_chips(_d)}</div>'
                '<details class="vz-det"><summary>O que foi para a IA: persona, fatos do treino e contexto do modelo</summary>'
                f'<pre class="vz-mono">{json.dumps(_entrada, ensure_ascii=False, indent=1, default=str)}</pre></details>'
                '<details class="vz-det"><summary>JSON da mensagem, com guardrails e custo</summary>'
                f'<pre class="vz-mono">{json.dumps(_payload, ensure_ascii=False, indent=1, default=str)}</pre></details>')
        _msg_ui = mo.ui.tabs(_abas)

    _sliders = (mo.vstack([mo.Html('<div class="vz-lbl">Simule: mude o comportamento e o modelo re-pontua ao vivo</div>'),
                           s_dias, s_posts, s_con], gap=0.4) if _tem_p else mo.Html(""))
    mo.vstack([
        ESTILO,
        mo.Html(f'<div class="vz-grid">{_risco_html}{_decisao_html}{_seg_html}</div>'),
        _sliders,
        mo.hstack([gerar, mo.Html(f'<span class="vz-lead">{_aviso}</span>')], justify="start", wrap=True)
        if _r.acao == "contatar" else mo.Html(""),
        _msg_ui,
        mo.Html('<div class="vz-src">Mensagens pré-geradas em lote para os contatos de maior risco (visitar o app não custa nada); '
                'ao vivo, até 5 por sessão e US$ 0,50 por dia. Guardrails determinísticos + Jev; reprovou duas vezes → template seguro. '
                '"Ana" é só exemplo: o texto usa o placeholder {nome}.</div>'),
    ], gap=0.8)
    return


@app.cell
def _(C, ESTILO, R, SEGS, aba, alt, brl_mil, mo, num, pct, pd, selo_faixa):
    mo.stop(aba.value != "Segmentos de risco")
    mo.stop(not SEGS, mo.md("Segmentos indisponíveis neste pacote de dados. Rode `python tools/export_app_data.py`."))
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

    mo.vstack([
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
    return


@app.cell
def _(C, R, alt, aba, brl, brl_mil, mo, pct, pd):
    mo.stop(aba.value != "ROI")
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
    mo.vstack([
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
    return


@app.cell
def _(C, R, alt, aba, mo, pd):
    mo.stop(aba.value != "Torneio de motores")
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
    mo.vstack([
        mo.Html('<div class="vz-h2">Cada motor foi escolhido por teste, não por marca</div>'
                '<p class="vz-lead">Risco: LightGBM. Extração: regex. Texto: o GPT-6 Luna escreve, o Jev escolhe o tom e verifica '
                'voz e culpa, e o Gemini julga às cegas.</p>'),
        mo.as_html(_auc + _ref), mo.as_html(_custo), mo.as_html(_ext),
        mo.Html('<div class="vz-src">Fonte: results (torneio_risco, extracao_torneio, genai). LLMs via OpenRouter, sem exemplos '
                '(zero-shot); Jev pela Decisions API. Custos reais do campo usage.cost.</div>'),
    ], gap=0.8)
    return


@app.cell
def _(aba, mo):
    mo.stop(aba.value != "Modelo de risco")
    fila_k = mo.ui.radio({"300 · capacidade do CS": "300", "1.500 · teto do WhatsApp": "1500", "3.000 · e-mail + push": "3000"},
                         value="1.500 · teto do WhatsApp", inline=True, label="Tamanho da fila (os de maior risco primeiro)")
    canal_k = mo.ui.radio({"E-mail + push": "email_push", "WhatsApp": "whatsapp", "Ligação do CS": "ligacao_cs"},
                          value="WhatsApp", inline=True, label="Canal")
    mo.vstack([fila_k, canal_k], gap=0.3)
    return canal_k, fila_k


@app.cell
def _(C, R, alt, aba, brl, canal_k, fila_k, mo, num, pct, pd):
    mo.stop(aba.value != "Modelo de risco")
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
    mo.vstack([
        mo.Html('<div class="vz-h2">Matriz de confusão e o trade-off em R$</div><p class="vz-lead">Escolha o tamanho da fila e o canal. '
                'Cada falso positivo custa o contato e a fadiga; cada falso negativo é a receita de quem sai sem ser chamado. '
                f'A política usa e-mail + push até o pico ({pct(_esc["frac"], 0)} da coorte, recall de {pct(_esc["recall"], 0)}): '
                'o contato é barato, então vale o recall. A ligação do CS só pagaria com precisão acima de '
                f'{pct(_to["pontos"]["300"]["por_canal"]["ligacao_cs"]["precisao_break_even"], 0)}.</p>'),
        mo.Html(f'<div class="vz-grid"><div class="vz-card">{_mat}</div></div>'), mo.Html(_kpis), mo.as_html(_ch),
        mo.Html('<div class="vz-src">Fonte: results.politica.trade_off_fila (notebook 12, seção e), teste fora do tempo de 31/07 com peso '
                'IPW; mesmas contagens de backtest.pontos_operacao. Valor de um acerto = efeito do desafio × LTV de 12 meses [H].</div>'),
    ], gap=0.8)
    return


@app.cell
def _(C, R, alt, aba, mo, pct, pd):
    mo.stop(aba.value != "Modelo de risco")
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

    mo.vstack([
        mo.Html('<div class="vz-h2">O risco ordena a fila, e a ponta da fila acerta</div>'
                '<p class="vz-lead">Backtest com cortes de jan a mai/26; teste em 31/07 só no grupo controle da campanha (IPW). '
                f'AUC {_b["teste"]["lgbm"]["ipw"]["total"]["auc"]:.3f}'.replace(".", ",") + ' no teste completo.</p>'),
        mo.Html('<div class="vz-grid">' + _card("Top 300 · capacidade do CS", _op["top_300_cs"])
                + _card("Top 1.500 · teto de WhatsApp", _op["top_1500_whatsapp"]) + "</div>"),
        mo.as_html((_lim + _c).properties(width="container", height=300)), mo.as_html(_sh),
        mo.Html('<div class="vz-src">Fonte: outputs/results/backtest.json (teste, pontos_operacao, curva_calibracao, shap_global).</div>'),
    ], gap=0.8)
    return


@app.cell
def _(mo):
    mo.Html('<div style="margin:28px 0 8px;text-align:center;font-size:12px;color:#8A939C">'
            'Grupo 12 · Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião · MBA em IA e Dados · Inteli · Módulo 2</div>')
    return


if __name__ == "__main__":
    app.run()
