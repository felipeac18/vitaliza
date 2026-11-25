"""Tela Ficha do cliente: filtros, lista, re-score ao vivo, decisão da regra π, segmento e mensagens."""
import json
import math
import os
from datetime import date

import marimo as mo
import numpy as np  # noqa: F401

from vitaliza.componentes import CANAL_ROT, ESTILO, icone, selo_faixa
from vitaliza.formatos import brl, pct
from vitaliza.tema import C


def filtros(CART, SEG_NOMES):
    """Filtros da lista de clientes. Devolve (f_ctrl, f_fila, f_persona, f_seg, vista)."""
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
    _vista = mo.vstack([mo.Html('<div class="vz-h2">Ficha do cliente</div><p class="vz-lead">Do risco à mensagem: o segmento alimenta o '
                       'briefing da GenAI e o score ordena a fila; a regra π decide canal e oferta, e a IA escreve com guardrails.</p>'
                       + _fluxo),
               mo.hstack([f_fila, f_persona, f_seg, f_ctrl], justify="start", wrap=True, gap=1.2)], gap=0.3)
    return f_ctrl, f_fila, f_persona, f_seg, _vista


def lista_clientes(CART, MSG, f_ctrl, f_fila, f_persona, f_seg):
    """Tabela de seleção do cliente (mensagem pronta primeiro). Devolve (cliente, vista)."""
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
    _vista = mo.vstack([
        mo.Html('<div class="vz-lbl" style="margin-top:6px">Escolha o cliente</div>'
                f'<p class="vz-lead" style="margin:2px 0 6px">{len(_lista)} clientes no filtro, com mensagem pronta primeiro. '
                'Use a busca para achar por id, segmento ou canal e clique na linha.</p>'),
        cliente,
    ], gap=0.2)
    return cliente, _vista


def sliders(CART, cliente_id):
    """Controles de simulação (dias ativos, posts, conexões) iniciados com os valores do cliente."""
    _r = CART[CART.user_id == cliente_id].iloc[0]

    def _v(c, teto):
        x = _r.get(c)
        return int(min(round(x), teto)) if x == x and x is not None else 0

    s_dias = mo.ui.slider(0, 31, step=1, value=_v("dias_ult_mes_taxa", 31), label="Dias ativos no último mês", show_value=True, full_width=True)
    s_posts = mo.ui.slider(0, 30, step=1, value=_v("posts_3m", 30), label="Posts no feed em 3 meses", show_value=True, full_width=True)
    s_con = mo.ui.slider(0, 100, step=1, value=_v("conexoes", 100), label="Conexões no app", show_value=True, full_width=True)
    return s_con, s_dias, s_posts


def detalhe(BASE, CART, MSG, R, SEG_ID, cliente_id, gerar, get_n, rescore, s_con, s_dias, s_posts, set_n):
    """Ficha completa: risco re-pontuado, decisão π, segmento, mensagens pré-geradas ou ao vivo."""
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
    return mo.vstack([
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
