"""Aba "Cliente": escolher um assinante, ver o resumo (quem é, risco, motivo, decisão) e gerar a mensagem ao vivo."""
import json

import marimo as mo
import numpy as np  # noqa: F401

from vitaliza import glossario as G
from vitaliza import mensagens as M
from vitaliza import prompt as P
from vitaliza.componentes import ACAO_ROT, CANAL_ROT, cartao, chip, esc, fonte, icone, selo_faixa
from vitaliza.formatos import brl, dec, num, pct, pl, usd_brl

# ---------------------------------------------------------------- fatores em linguagem simples
_NOME = {"x_tempo_casa_meses": "Tempo de casa", "x_dias_ate_renovacao": "Dias até a próxima cobrança", "x_posts_3m": "Posts no feed",
         "x_pct_ar_livre": "Treino ao ar livre", "x_dias_ult_mes_taxa": "Dias com treino no último mês", "x_dias_ativos_mes": "Dias ativos por mês",
         "x_tendencia": "Tendência de uso", "x_minutos_mes": "Minutos de treino", "x_conexoes": "Conexões no app", "x_evento_futuro": "Evento-alvo marcado",
         "x_dias_ate_evento": "Dias até o evento-alvo", "x_lesao_posts_90d": "Posts sobre lesão ou pausa", "x_sessoes_app_mes": "Sessões no app",
         "x_desligou_antes": "Já desligou a renovação", "x_canal_app_store": "Cobrança na App Store", "x_canal_google_play": "Cobrança no Google Play",
         "x_canal_web_cartao": "Cobrança no cartão (site)", "x_publico_P2": "Plano anual", "x_treinos_3m": "Treinos em 3 meses",
         "x_pct_companhia": "Treino em companhia", "x_treinos_companhia_3m": "Treinos em companhia", "x_recusas_pagto_90d": "Cobranças recusadas",
         "x_meses_assinante_3m": "Meses como assinante", "x_evento_passou_90d": "Evento-alvo recente", "x_zero_treino_2m": "Sem treino em 2 meses",
         "x_sem_treino_3m": "Sem treino em 3 meses", "x_relogio": "Relógio conectado"}


def _n(l, c, d=0):
    v = l.get(c)
    return 0 if v is None or v != v else round(float(v), d)


def _explica(var, l):
    """Uma frase com o valor do cliente (a variável original, não o log usado no modelo)."""
    m = _n(l, "tempo_casa_meses", 1)
    f = {"x_tempo_casa_meses": f"{num(m, 1)} meses de assinatura", "x_dias_ate_renovacao": f"{'falta' if _n(l, 'dias_ate_renovacao') == 1 else 'faltam'} {pl(_n(l, 'dias_ate_renovacao'), 'dia', 'dias')} para a cobrança",
         "x_posts_3m": f"{pl(_n(l, 'posts_3m'), 'post', 'posts')} em 3 meses", "x_pct_ar_livre": f"{pct(_n(l, 'pct_ar_livre', 2), 0)} dos treinos ao ar livre",
         "x_dias_ult_mes_taxa": f"{pl(_n(l, 'dias_ult_mes_taxa'), 'dia', 'dias')} com treino no último mês", "x_dias_ativos_mes": f"{num(_n(l, 'dias_ativos_mes', 1), 1)} dias ativos por mês, em média",
         "x_tendencia": ("uso do último mês abaixo da média" if _n(l, "tendencia", 2) < -0.05 else "uso do último mês acima da média" if _n(l, "tendencia", 2) > 0.05 else "uso estável"),
         "x_minutos_mes": f"{num(_n(l, 'minutos_mes'))} minutos por mês", "x_conexoes": f"{pl(_n(l, 'conexoes'), 'conexão', 'conexões')}",
         "x_lesao_posts_90d": "postou sobre lesão ou pausa (não vai para a mensagem)" if _n(l, "lesao_posts_90d") else "sem posts sobre lesão ou pausa",
         "x_evento_futuro": "tem um evento-alvo com data" if _n(l, "evento_futuro") else "sem evento-alvo",
         "x_publico_P2": "plano anual" if l.get("publico") == "P2" else "plano mensal",
         "x_zero_treino_2m": "sem treino há 2 meses" if _n(l, "zero_treino_2m") else "treinou nos últimos 2 meses",
         "x_treinos_3m": f"{pl(_n(l, 'treinos_3m'), 'treino', 'treinos')} em 3 meses", "x_pct_companhia": f"{pct(_n(l, 'pct_companhia', 2), 0)} dos treinos em companhia",
         "x_sessoes_app_mes": f"{pl(_n(l, 'sessoes_app_mes'), 'sessão', 'sessões')} no app por mês", "x_recusas_pagto_90d": f"{pl(_n(l, 'recusas_pagto_90d'), 'cobrança recusada', 'cobranças recusadas')}",
         "x_meses_assinante_3m": f"{num(_n(l, 'meses_assinante_3m'))} meses na janela",
         "x_evento_passou_90d": ("a prova ou meta com data que a pessoa tinha marcada já passou, nos últimos 90 dias (lido dos posts e metas do app)"
                                 if _n(l, "evento_passou_90d") else "nenhuma prova ou meta com data passou nos últimos 90 dias"),
         "x_dias_ate_evento": (f"{'falta' if _n(l, 'dias_ate_evento') == 1 else 'faltam'} {pl(_n(l, 'dias_ate_evento'), 'dia', 'dias')} para a prova ou meta marcada" if l.get("dias_ate_evento") == l.get("dias_ate_evento") and l.get("dias_ate_evento") is not None else "sem prova ou meta marcada"),
         "x_desligou_antes": "já desligou a renovação antes e voltou" if _n(l, "desligou_antes") else "nunca desligou a renovação",
         "x_relogio": "usa relógio conectado ao app" if _n(l, "relogio") else "sem relógio conectado",
         "x_sem_treino_3m": "sem treino registrado há 3 meses" if _n(l, "sem_treino_3m") else "treinou nos últimos 3 meses"}
    if var.startswith("x_canal_"):
        return "cobrança por " + {"x_canal_app_store": "App Store", "x_canal_google_play": "Google Play", "x_canal_web_cartao": "cartão no site"}[var]
    return f.get(var, _NOME.get(var, var))


def top_fatores(contrib, l, k=3):
    """Top-k fatores do SHAP vivo: (rótulo, frase, contribuição, variável)."""
    ordem = sorted(contrib.items(), key=lambda kv: -abs(kv[1]))[:k]
    return [(_NOME.get(v, v), _explica(v, l), float(c), v) for v, c in ordem]


_ASSOCIACAO = {"x_posts_3m", "x_pct_ar_livre", "x_treinos_3m", "x_minutos_mes", "x_dias_ativos_mes", "x_conexoes", "x_sessoes_app_mes", "x_pct_companhia", "x_treinos_companhia_3m"}

# ---------------------------------------------------------------- seleção do cliente
NOME = "[NOME CLIENTE]"  # o data room não tem nomes: o texto usa o placeholder {nome}, mostrado assim na tela


def seletor(D):
    """Seletor do cliente (widget em pt-BR). Devolve (lista, vista)."""
    from vitaliza import widgets
    lista = mo.ui.anywidget(widgets.clientes(D))
    n = num(len(D.CART))
    vista = mo.vstack([
        mo.Html('<div class="vz-q"><div class="vz-q-n">Passo 1 · escolha um assinante</div><h1>Quem vamos olhar?</h1>'
                f'<p>O modelo roda aqui, ao vivo, sobre qualquer um dos {n} assinantes da carteira de 30/09/2026. Comece por um dos três em destaque ou busque outro.</p></div>'),
        lista,
    ], gap=0.5)
    return lista, vista


def resolver(D, lista):
    """Id do cliente escolhido; sem escolha (ou id inexistente) devolve (None, aviso) e a tela não mostra ninguém."""
    sel = str((lista.value or {}).get("selecionado") or "").strip()
    if not sel:
        return None, None
    if D.cliente(sel) is None:
        return None, f'Não achei "{esc(sel)}" na carteira de 30/09. Confira o id (começa com u_) ou escolha outro cliente.'
    return sel, None


def sliders(D, user_id):
    """Controles de simulação (o modelo re-pontua ao vivo), iniciados com os valores do cliente."""
    r = D.cliente(user_id)

    def _v(c, teto):
        x = r.get(c)
        return int(min(round(x), teto)) if x == x and x is not None else 0
    return (mo.ui.slider(0, 31, step=1, value=_v("dias_ult_mes_taxa", 31), label="Dias com treino no último mês", show_value=True, full_width=True),
            mo.ui.slider(0, 30, step=1, value=_v("posts_3m", 30), label="Posts no feed em 3 meses", show_value=True, full_width=True),
            mo.ui.slider(0, 100, step=1, value=_v("conexoes", 100), label="Conexões no app", show_value=True, full_width=True))


def seletor_canal(D, user_id):
    """Canal da mensagem do cliente escolhido (o da regra vem marcado)."""
    from vitaliza import widgets
    return mo.ui.anywidget(widgets.canal(D.cliente(user_id)))


# ---------------------------------------------------------------- mensagens
def _nome(s) -> str:
    return str(s).replace("{nome}", NOME)


def _versao_do_canal(versoes, pr):
    """Mensagem pré-gerada em lote para o canal escolhido e a oferta da regra; senão None."""
    ordem = {"principal": 0, "canal_do_teste": 1}
    achadas = []
    for d in versoes:
        try:
            if M.normalizar_canal(d.get("canal")) == pr["canal"] and M.normalizar_oferta(d.get("oferta"), pr["plano"]) == pr["oferta"]:
                achadas.append(d)
        except ValueError:
            continue
    return min(achadas, key=lambda d: ordem.get(d.get("versao"), 2)) if achadas else None


def _bolha(d):
    t = _nome(esc(d.get("texto") or "")).replace("\n", "<br>")
    c = CANAL_ROT.get(d.get("canal"), d.get("canal"))
    if c == "WhatsApp":
        return ('<div class="vz-phone"><div class="vz-wa-top"><i></i><div><b>Vitaliza</b><span>conta comercial</span></div></div>'
                f'<div class="vz-wa-bg"><div class="vz-wa">{t}<span class="vz-wa-h">09:12 ✓✓</span></div>'
                + (f'<div class="vz-wa-cta">{esc(d.get("cta"))}</div>' if d.get("cta") else "") + "</div></div>")
    if c == "E-mail":
        s = _nome(esc(d.get("assunto") or ""))
        cta = f'<div class="vz-cta">{esc(d.get("cta"))}</div>' if d.get("cta") else ""
        return (f'<div class="vz-mail"><div class="vz-mail-h"><b>Vitaliza</b> &lt;oi@vitaliza.app&gt; · para {NOME}<span>{s}</span></div>'
                f'<div class="vz-mail-b">{t}<br>{cta}</div></div>')
    if c == "Ligação do time" and d.get("roteiro"):
        rt = d["roteiro"]
        t = _nome(f'<b>Abertura</b><br>{esc(rt.get("abertura", ""))}<br><br><b>Pontos</b><ul>' + "".join(f"<li>{esc(p)}</li>" for p in rt.get("pontos", []))
                  + f'</ul><b>Fechamento</b><br>{esc(rt.get("fechamento", ""))}')
        return f'<div class="vz-script">{t}</div>'
    return f'<div class="vz-push"><div class="vz-push-h"><span class="vz-dot"></span>VITALIZA · agora</div>{t}</div>'


_REGRA = {"tamanho": "tamanho do canal", "assunto": "assunto", "roteiro_estrutura": "estrutura do roteiro", "emoji_quantidade": "quantidade de emojis",
          "emoji_permitidos": "emojis permitidos", "canal": "formato do canal", "oferta_unica": "uma oferta só", "proibido_jargao_dados": "sem jargão de dados",
          "proibido_culpa": "sem culpa", "proibido_urgencia_falsa": "sem urgência falsa", "proibido_promessa_resultado": "sem promessa de resultado",
          "proibido_saude_lesao": "sem saúde ou lesão", "pii": "sem dado pessoal", "numeros_conferem": "números conferem", "cta": "botão (CTA)",
          "json_valido": "formato válido", "verif_sem_culpa": "verificador: sem culpa", "verif_voz": "verificador: voz da marca",
          "jev_sem_culpa": "verificador: sem culpa", "jev_voz": "verificador: voz da marca", "gancho_segmento": "gancho do segmento",
          "sem_travessao": "sem travessão", "sem_vicio_de_maquina": "sem cara de robô", "sem_grito": "sem gritar", "chama_pelo_nome": "chama pelo nome",
          "corpo_em_blocos": "texto em blocos", "poucos_numeros": "poucos números"}


def _chips(d):
    g = {k: v for k, v in (d.get("guardrails") or {}).items() if v is not None}
    ruins = [k for k, v in g.items() if not v]
    out = ""
    if g:
        out += (f'<span class="vz-chip ok">✓ {len(g) - len(ruins)} de {len(g)} checagens automáticas</span>'
                + "".join(f'<span class="vz-chip bad">✗ {_REGRA.get(k, k.replace("_", " "))}</span>' for k in ruins))
    cf = d.get("ver_confianca") if d.get("ver_confianca") is not None else d.get("jev_confianca")
    if d.get("revisar_humano"):
        out += '<span class="vz-chip warn">vai para revisão humana</span>'
    elif cf is not None:
        out += f'<span class="vz-chip ok">✓ verificador de culpa e voz: confiança {dec(cf)}</span>'
    if d.get("motivo_revisao"):
        out += f'<span class="vz-chip warn">{esc(d["motivo_revisao"])}</span>'
    lista = "".join(f'<span class="vz-chip {"ok" if v else "bad"}">{"✓" if v else "✗"} {_REGRA.get(k, k.replace("_", " "))}</span>' for k, v in g.items())
    return out + (f'<details class="vz-det"><summary>Ver as {len(g)} checagens</summary><div class="vz-chips">{lista}</div></details>' if g else "")


_ETAPA = {"rascunhos": ("Rascunhos", "a IA escreve duas versões, com ângulos diferentes"), "guardrails": ("Conferência", "regras automáticas de marca, oferta, números e estilo"),
          "revisor": ("Revisor", "outra IA dá nota e veta culpa ou dado sensível"), "entrega": ("Entrega", "vai a melhor nota")}


def _rastro(ao_vivo):
    """Linha do tempo da geração ao vivo: o que cada etapa fez (o texto vem do pipeline)."""
    et = ao_vivo.get("etapas") or []
    if not et:
        return ""
    itens = "".join(f'<li class="{"ok" if e["ok"] else "bad"}"><i>{i + 1}</i><div><b>{_ETAPA.get(e["etapa"], (e["etapa"], ""))[0]}'
                    + (f" · {e.get('tentativa')}ª tentativa" if (e.get("tentativa") or 1) > 1 else "") + f'</b><span>{esc(e["detalhe"])}</span></div></li>' for i, e in enumerate(et))
    return f'<ol class="vz-rastro">{itens}</ol>'


def _nota(a):
    if not a:
        return ""
    crit = " · ".join(f'{k} {a[k]}' for k in ("naturalidade", "especificidade", "convite", "voz"))
    return (f'<div class="vz-nota"><b>{dec(a["media"], 1)}</b><div><span>nota do revisor (de 1 a 5) · {crit}</span>'
            f'<em>“{esc(a.get("comentario") or "")}”</em></div></div>')


def _outros(ao_vivo):
    """Os rascunhos que não foram entregues, com o motivo (reprovado na conferência ou nota menor)."""
    cands, esc_ = ao_vivo.get("candidatas") or {}, ao_vivo.get("escolhida")
    resto = [(k, c) for k, c in cands.items() if k != esc_]
    if not resto:
        return ""
    blocos = ""
    for k, c in resto:
        porque = ("reprovado na conferência: " + "; ".join(c["motivos"])) if c.get("motivos") else (
            c["motivo_revisor"] + f' (nota {dec(c["revisor"]["media"], 1)})' if c.get("motivo_revisor") and c.get("revisor") else
            f'nota {dec(c["revisor"]["media"], 1)} do revisor' if c.get("revisor") else "não avaliado")
        blocos += (f'<div class="vz-outro"><div class="vz-lbl">Rascunho {esc(k)} · {esc(c.get("angulo") or "")} · {esc(porque)}</div>'
                   + (f'<b>{_nome(esc(c["assunto"]))}</b><br>' if c.get("assunto") else "") + _nome(esc(c["texto"])).replace("\n", "<br>") + "</div>")
    return f'<details class="vz-det"><summary>Ver {pl(len(resto), "rascunho que ficou", "rascunhos que ficaram")} de fora e por quê</summary>{blocos}</details>'


def painel_mensagem(D, pr, versoes, ao_vivo=None):
    """Mensagem do cliente no canal escolhido: gerada agora (se houver), pré-gerada em lote, ou o texto-padrão do segmento."""
    cambio = D.R["genai"]["custo"]["cambio"]
    if ao_vivo and ao_vivo.get("mensagem"):
        d = ao_vivo["mensagem"]
        st = ao_vivo["status"]
        selo = {"ok": ("ok", "Escrita agora pela IA"), "revisar": ("warn", "Escrita agora · vai para revisão humana"),
                "template": ("warn", "Texto-padrão seguro"), "erro": ("bad", "Texto-padrão seguro")}.get(st, ("ok", "Escrita agora"))
        topo = f'<div class="vz-origem {selo[0]}"><b>{selo[1]}</b><span>{esc(ao_vivo.get("aviso") or "")}</span></div>'
        return (topo + f'<div class="vz-msgwrap">{_bolha(d)}</div>' + (f'<div class="vz-lead">ângulo escolhido: <b>{esc(d["angulo"])}</b></div>' if d.get("angulo") else "")
                + _nota(d.get("revisor")) + f'<div class="vz-chips">{_chips(d)}</div>' + _rastro(ao_vivo) + _outros(ao_vivo))
    d = _versao_do_canal(versoes, pr)
    if d is not None and d.get("tom") != "template seguro":
        usd = d.get("custo_usd") or 0
        topo = ('<div class="vz-origem"><b>Pré-gerada em lote</b><span>escrita pela IA em 30/09 com o prompt anterior (v3) · custo '
                f'{brl(usd * cambio, 4)} · aperte o botão para a IA escrever uma nova agora</span></div>')
    else:
        d = {**M.template(pr["oferta"], pr["canal"]), "canal": pr["canal"], "oferta": pr["oferta"], "tom": "texto-padrão", "guardrails": {}, "custo_usd": 0.0}
        topo = ('<div class="vz-origem"><b>Modelo do canal, antes da IA</b><span>a IA ainda não escreveu para este cliente neste canal · '
                'aperte o botão para a IA escrever uma agora</span></div>')
    return topo + f'<div class="vz-msgwrap">{_bolha(d)}</div><div class="vz-chips">{_chips(d)}</div>'


# ---------------------------------------------------------------- tela
def _regua(p, publico, cob, t_star):
    """Régua do score: três zonas (sem contato, desafio, cupom) e o cliente deslizando até a sua posição."""
    teto = 0.6
    x = min(p, teto) / teto * 100
    z1, z2 = cob / teto * 100, t_star / teto * 100
    cupom = "" if publico == "P1" else '<span class="vz-rg-nota">o cupom só vale para o plano mensal</span>'
    return (f'<div class="vz-rg"><div class="vz-rg-b"><i style="width:{z1:.2f}%;background:#E2E8E4"></i><i style="width:{z2 - z1:.2f}%;background:#BFE9D8"></i>'
            f'<i style="width:{100 - z2:.2f}%;background:#FFE08A"></i><div class="vz-rg-pin" style="--x:{x:.2f}%"><b>{dec(p, 2)}</b><s></s></div></div>'
            f'<div class="vz-rg-l"><span class="ini" style="left:0">desafio ≥ {dec(cob, 3)}</span><span style="left:{z2:.2f}%">cupom ≥ {dec(t_star, 2)}</span></div>{cupom}</div>')


def _ganho(r):
    """Ganho esperado do cliente por ciclo, aberto em partes (recolhido: o detalhe da conta está no Excel de ROI)."""
    gt = r["ganho_esperado_brl"]
    if r["acao"] != "contatar" or r["ganho_desafio_brl"] != r["ganho_desafio_brl"]:
        return f'<div class="vz-kv"><span>Ganho esperado</span><b>{brl(gt, 2)}</b></div>'
    partes = [("Desafio (e-mail + push)", r["ganho_desafio_brl"])]
    if r["oferta"] == "cupom":
        partes.append(("Cupom além do desafio", r["ganho_cupom_extra_brl"]))
    resto = gt - sum(v for _, v in partes)
    if abs(resto) >= 0.005:
        partes.append(("Canais dos testes (ligação ou WhatsApp)", resto))
    linhas = "".join(f'<div class="vz-gl"><span>{n}</span><b class="{"neg" if v < 0 else "pos"}">{brl(v, 2)}</b></div>' for n, v in partes)
    teste = r["oferta"] == "cupom" or abs(resto) >= 0.005
    nota = ("O cupom e os canais escassos entram como <b>teste</b>: o ganho esperado de uma pessoa pode ser negativo, e quem mede se o efeito compensa é o teste, não este número."
            if teste else "Efeito do desafio sobre o risco × valor de reter, menos o custo do canal.")
    return (f'<div class="vz-kv"><span>Ganho esperado</span><b class="{"neg" if gt < 0 else ""}">{brl(gt, 2)} por ciclo</b></div>'
            f'<details class="vz-det"><summary>Abrir a conta</summary><div class="vz-ganho">{linhas}'
            f'<div class="vz-gl tot"><span>Total</span><b class="{"neg" if gt < 0 else "pos"}">{brl(gt, 2)}</b></div><p>{nota}</p></div></details>')


def calcular(D, user_id, rescore, s_dias, s_posts, s_con, canal=None):
    """Roda o modelo para o cliente (score ao vivo + SHAP) e monta o prompt do canal escolhido. Devolve tudo que a tela e a geração usam."""
    r = D.cliente(user_id)
    tem_p = r["p_churn"] == r["p_churn"]
    versoes = D.mensagens_do(user_id)
    ctx = {"r": r, "tem_p": tem_p, "versoes": versoes, "p": None, "p0": None, "p1": None, "fatores": [], "pr": None}
    if not tem_p:
        return ctx
    p0, _ = rescore(r)
    p1, c1 = rescore(r, s_dias.value, s_posts.value, s_con.value)
    mexeu = abs(p1 - p0) >= 5e-4
    ctx.update(p0=p0, p1=p1, mexeu=mexeu, p=p1 if mexeu else float(r["p_churn"]), fatores=top_fatores(c1, r))
    if r["acao"] == "contatar":
        # só fatores de comportamento entram no prompt: pagamento, lesão e evento pessoal ficam de fora por regra
        comp = [(M.FATORES_COMPORTAMENTO[v.removeprefix("x_")], "aumenta o risco" if c > 0 else "reduz o risco")
                for v, c in sorted(c1.items(), key=lambda kv: -abs(kv[1])) if v.removeprefix("x_") in M.FATORES_COMPORTAMENTO][:3]
        ctx["pr"] = P.montar(r, D, ctx["p"], comp, versoes, canal)
    return ctx


_COBRANCA = {"app_store": "App Store", "google_play": "Google Play", "web_cartao": "cartão no site", "web_pix": "Pix no site"}


def _passaporte(D, r, sg):
    """Faixa escura com quem é o assinante: segmento, plano, tempo de casa e o treino em quatro números."""
    def n(c, d=0):
        return _n(r, c, d)
    plano = "anual" if r.get("plano") == "anual" else "mensal"
    meses = n("tempo_casa_meses", 1)
    casa = pl(round(meses), "mês", "meses") if meses < 24 else f'{num(meses / 12, 1)} anos'
    fase = str(r.get("fase") or "").split(" (")[0]
    tags = [f"plano {plano}", f"{casa} de casa", f"paga por {_COBRANCA.get(r.get('canal_cobranca'), r.get('canal_cobranca'))}"]
    if _n(r, "relogio"):
        tags.append("relógio conectado")
    horas = n("minutos_mes") / 60
    stats = [(num(n("treinos_3m")), "treinos em 3 meses"), (num(n("dias_ativos_mes")), "dias ativos por mês"),
             (num(horas, 1 if horas < 10 else 0) + " h", "de treino por mês"), (num(n("conexoes")), "amigos no app")]
    gancho = f'<p>{esc(sg["gancho"])} <span>Tom: {esc(sg["tom"])}</span></p>' if sg else ""
    return ('<section class="vz-pass"><div class="vz-pass-a">'
            f'<div class="vz-pass-id">{esc(r["user_id"])} · assinante da carteira de 30/09/2026</div>'
            f'<h2>{esc(sg["segmento"] if sg else r["segmento_nome"])}</h2>'
            f'<div class="vz-pass-s">persona <b>{esc(r["persona"])}</b>' + (f' · fase <b>{esc(fase)}</b>' if fase else "") + "</div>"
            f'<div class="vz-pass-t">{"".join(f"<span>{esc(t)}</span>" for t in tags)}</div>{gancho}</div>'
            '<div class="vz-pass-n">' + "".join(f'<div><b>{v}</b><span>{t}</span></div>' for v, t in stats) + "</div></section>")


def detalhe(D, ctx, aviso_busca, botao, sims, n_gerado, canal_ui=None, painel=None):
    """Parte de cima da ficha: quem é, risco, motivo e decisão; depois o canal e o botão de geração."""
    r, tem_p, pr, versoes = ctx["r"], ctx["tem_p"], ctx["pr"], ctx["versoes"]
    cup, cob = D.R["threshold"]["cupom"], D.R["threshold"]["cobertura"]
    fio = next((f for f in D.FIO if f["user_id"] == r["user_id"]), None)
    sg = D.SEG.get(str(r["segmento"]))

    if tem_p:
        p, p0, p1, fatores = ctx["p"], ctx["p0"], ctx["p1"], ctx["fatores"]
        mx = max(abs(f[2]) for f in fatores) or 1
        barras = "".join(
            f'<div class="vz-f" style="--i:{i}"><div class="vz-f-t"><b>{esc(n)}</b><span>{esc(f)}</span></div><div class="vz-f-b"><div style="--w:{abs(c) / mx * 100:.0f}%;'
            f'background:{"#C43B15" if c > 0 else "#00876A"}"></div></div><em class="{"up" if c > 0 else "down"}">{"aumenta o risco" if c > 0 else "reduz o risco"}</em></div>'
            for i, (n, f, c, _v) in enumerate(fatores))
        pc, faixa = P.faixa_de(p, r["publico"], D)
        pub = {"P1": "mensais", "P2": "anuais"}[r["publico"]]
        delta = (f'<div class="vz-delta {"up" if p1 > p0 else "down"}">{"▲" if p1 > p0 else "▼"} {dec(abs(p1 - p0), 3)} em relação ao score de 30/09 ({dec(p0, 2)})</div>' if ctx["mexeu"] else "")
        risco = cartao("", f'<div class="vz-risco"><div class="vz-risco-n">{dec(p, 2)}</div><div><div class="vz-big">chance de sair em 60 dias:&nbsp;{pct(p, 0)}</div>'
                       f'<div class="vz-lead" style="margin:2px 0 0">mais arriscado que <b>{"mais de 99%" if pc >= 0.995 else pct(pc, 0)}</b> dos {pub} ativos {selo_faixa(faixa)}</div>{delta}</div></div>'
                       + _regua(p, r["publico"], cob["p_star_P1"], cup["t_operacional"]), "vz-c-risco", rotulo="1 · O risco · score do modelo")
        assoc = [f for f in fatores if f[2] > 0 and f[3] in _ASSOCIACAO]
        nota_assoc = ('<div class="vz-limite" style="margin-top:8px"><b>Mais atividade nem sempre protege.</b> O modelo aprendeu uma associação, não uma causa: quem posta ou treina mais ao ar livre '
                      'costuma estar perto de um evento-alvo, fase em que mais gente sai.</div>') if assoc else ""
        fat = cartao("", barras + '<div class="vz-lead" style="margin-top:10px">Quanto cada fator empurra o score deste cliente (' + G.termo("SHAP") + ', recalculado agora).</div>' + nota_assoc,
                     "", rotulo="2 · O motivo · os 3 fatores que mais pesam")
    else:
        risco = cartao("", '<div class="vz-big">sem score</div><p class="vz-lead">A renovação já está desligada: o desfecho é religar, e o modelo de risco '
                       'não se aplica (o e-mail de agosto não moveu o religamento).</p>', "vz-c-risco", rotulo="1 · O risco · score do modelo")
        fat = cartao("", '<p class="vz-lead">Sem score, não há fatores a mostrar.</p>', "", rotulo="2 · O motivo")

    canal = CANAL_ROT.get(r["canal"], r["canal"])
    ce = r.get("canal_extra")
    titulo_canal = canal + (f' + {CANAL_ROT.get(ce, ce).lower()} (teste)' if isinstance(ce, str) and ce in ("whatsapp", "ligacao_cs") and r["acao"] == "contatar" else "")
    cor_icone = "#C43B15" if canal == "Sem contato" else None  # "não acordar" é sempre o coral (SISTEMA §3)
    motivo = G.humanizar(esc(r["motivo"]))
    motivo = motivo[0].upper() + motivo[1:] if motivo[:1].islower() else motivo
    tom = {"deixar quieto": "bad", "contatar": "ok"}.get(r["acao"], "")
    extra = [e for e in (r.get("e1"), r.get("e2"), r.get("e3")) if isinstance(e, str) and e]
    dec_html = (f'<div class="vz-dec"><div class="vz-dec-h">{icone(canal, cor_icone, 26)}<div class="vz-big">{titulo_canal}</div>{chip(ACAO_ROT.get(r["acao"], r["acao"]), tom)}</div>'
                f'<div class="vz-kv"><span>Oferta</span><b>{esc(r["oferta"])}</b></div>'
                f'<div class="vz-kv"><span>Teste</span><b>{" + ".join(G.experimento(e) for e in extra) if extra else "nenhum"}</b></div>'
                f'{_ganho(r)}'
                f'<p class="vz-lead" style="margin:10px 0 0">{motivo}</p>'
                + (f'<p class="vz-limite"><b>Limite:</b> {esc(fio["limite"])}</p>' if fio else "") + "</div>")
    decisao = cartao("", dec_html, "", rotulo="3 · A decisão · da regra, não da IA")
    topo = f'<div class="vz-q vz-q2"><div class="vz-q-n">Passo 2 · o resumo do cliente</div></div>{_passaporte(D, r, sg)}'
    tres = f'<div class="vz-fgrid vz-tres">{risco}{fat}{decisao}</div>'
    p3 = painel if painel is not None else mo.Html("")
    aviso = f'<div class="vz-aviso">{aviso_busca}</div>' if aviso_busca else ""
    sim = mo.accordion({"Simule: mude o comportamento e o modelo re-pontua ao vivo (o prompt acompanha)": sims}) if tem_p else mo.Html("")
    if not pr:
        return mo.vstack([mo.Html(aviso + topo), p3, mo.Html(tres), sim], gap=0.8)
    cab_msg = ('<div class="vz-q vz-q2"><div class="vz-q-n">Passo 3 · a mensagem</div><h1>O que dizer a esta pessoa?</h1>'
               '<p>A regra já escolheu a oferta. Você escolhe o canal e a IA escreve agora, com o que o modelo sabe deste cliente.</p></div>')
    if pr["canal"] == "ligacao_cs":
        nota = "A ligação do time usa o roteiro pré-gerado abaixo. Para gerar ao vivo, escolha e-mail, WhatsApp ou push."
    elif not _chave():
        nota = "Modo demonstração (este ambiente está sem a chave da API): o botão não chama a IA nem cobra."
    else:
        from vitaliza.genai import LIMITE_SESSAO
        nota = f"Leva de 10 a 20 segundos: dois rascunhos, conferência e revisor. Nesta sessão: {n_gerado} de {LIMITE_SESSAO}."
    acao = mo.hstack([canal_ui if canal_ui is not None else mo.Html(""), botao, mo.Html(f'<span class="vz-lead" style="margin:0">{esc(nota)}</span>')],
                     justify="start", wrap=True, align="center", gap=1.2)
    return mo.vstack([mo.Html(aviso + topo), p3, mo.Html(tres), sim, mo.Html(cab_msg), acao], gap=0.8)


def mensagem(D, ctx, ao_vivo=None):
    """Parte de baixo da ficha: o que o cliente recebe (mensagem) ao lado do que a IA recebe (prompt em blocos)."""
    r, tem_p, pr, versoes = ctx["r"], ctx["tem_p"], ctx["pr"], ctx["versoes"]
    ce = r.get("canal_extra")
    motivo = G.humanizar(esc(r["motivo"]))
    motivo = motivo[0].upper() + motivo[1:] if motivo[:1].islower() else motivo
    if pr:
        alerta = (f'<div class="vz-aviso">{esc(ao_vivo["aviso"])}</div>' if ao_vivo and ao_vivo.get("aviso") and not ao_vivo.get("mensagem") else "")
        fora_regra = pr["canal"] != pr["canal_regra"] and not (isinstance(ce, str) and ce == pr["canal"])
        previa = ('<div class="vz-lead" style="margin-top:0"><b>Prévia em outro canal.</b> A regra manda este cliente por '
                  f'{CANAL_ROT.get(pr["canal_regra"], pr["canal_regra"]).lower()}; aqui você vê como a mesma oferta ficaria em {CANAL_ROT.get(pr["canal"], pr["canal"])}.</div>'
                  if fora_regra and pr["canal"] != "push" else "")
        prompt_html = ('<section class="vz-card vz-c-prompt"><div class="vz-lbl">O que a IA recebe · prompt montado para este cliente</div>'
                       '<p class="vz-lead" style="margin-top:0">Cinco blocos, montados na hora: o <b>segmento</b>, o <b>score</b> e as <b>variáveis</b> deste cliente, mais a oferta e os limites.</p>'
                       + P.html_blocos(pr, D.R["genai"]["guardrails"]["taxa_por_regra"]) + "</section>")
        msg_html = ('<section class="vz-card vz-c-msg"><div class="vz-lbl">O que o cliente recebe · '
                    f'{CANAL_ROT.get(pr["canal"], pr["canal"])}</div>{previa}{painel_mensagem(D, pr, versoes, ao_vivo)}</section>')
        corpo = alerta + f'<div class="vz-duo">{msg_html}{prompt_html}</div>'
    else:
        r4 = r["acao"] == "contatar" and not tem_p
        porque = ("sem score, não há prompt dinâmico: o e-mail de religamento (teste E4) usa o texto-padrão" if r4
                  else "sem score, a regra não contata este cliente" if not tem_p else "a decisão da regra é não contatar")
        extra_txt = ('<p class="vz-lead">Calar também é uma decisão do modelo: para o anual parado, qualquer mensagem aumentou o desligamento em agosto.</p>' if r["acao"] == "deixar quieto"
                     else '<p class="vz-lead">Este cliente faz parte do grupo de comparação: fica sem contato de propósito, para medir o efeito real da política.</p>' if r["acao"] == "holdout"
                     else "")
        corpo = (f'<section class="vz-card vz-silencio"><div class="vz-lbl">Passo 3 · a mensagem</div><div class="vz-big">Nenhuma mensagem: {porque}.</div>'
                 f'<p class="vz-lead">{motivo}</p>{extra_txt}<p class="vz-lead">Para ver a IA escrevendo, escolha um cliente com o filtro <b>Cupom por e-mail</b> ou <b>Desafio por e-mail</b>.</p></section>')
        if r4:  # R ativo do teste de religamento: o e-mail dele é o texto-padrão
            d4 = {**M.template("desafio", "email"), "canal": "email", "oferta": "religamento", "tom": "texto-padrão", "guardrails": {}, "custo_usd": 0.0}
            corpo += cartao("", f'<div class="vz-msgwrap">{_bolha(d4)}</div><div class="vz-lead">texto-padrão seguro: convite para seguir no plano anual com o desafio do mês · custo R$ 0</div>',
                            "vz-c-msg", rotulo="E-mail de religamento deste cliente")
    g2 = D.R.get("genai_v2")
    lote = (f' No lote de 30/09, {num(g2["n_mensagens"])} mensagens foram pré-geradas para {num(g2["n_clientes"])} clientes, a {brl(g2["custo_por_mil_brl"], 2)} por mil.' if g2 else "")
    rodape = fonte("O score vem do LightGBM de produção rodando neste app (árvores + calibração de Platt). A regra escolhe canal e oferta; a IA só escreve. "
                   f"Segmento, score e fatores orientam o tom e nunca aparecem no texto. {NOME} é o lugar do primeiro nome: o data room do case não traz nomes." + lote)
    return mo.Html(corpo + rodape)


def _chave():
    from vitaliza import genai
    return genai.chave_disponivel()
