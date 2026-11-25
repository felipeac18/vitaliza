"""Tela Carteira: filas P1, P2, R e 'deixar quieto', canais, tetos e orçamento."""
import marimo as mo

from vitaliza.componentes import CANAL_ROT, ESTILO, medidor
from vitaliza.formatos import brl, brl_mil, num, pct


def controles(SEG_NOMES):
    """Seletores da tela: fila, ordenação só por risco e segmento. Devolve (fila, ordem, c_seg, vista)."""
    fila = mo.ui.radio(["P1 · mensal", "P2 · anual ativo", "R · renovação desligada", "Deixar quieto"],
                       value="P1 · mensal", inline=True, label="Fila")
    ordem = mo.ui.switch(label="Ordenar só por risco", value=False)
    c_seg = mo.ui.dropdown(["Todos os segmentos"] + SEG_NOMES, value="Todos os segmentos", label="Segmento")
    return fila, ordem, c_seg, mo.vstack([fila, mo.hstack([c_seg, ordem], justify="start", gap=1.5, wrap=True)], gap=0.5)


def vista(CART, PREM, R, c_seg, fila, ordem):
    """Medidores de canal e tabela da fila escolhida."""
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
    return mo.vstack([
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
