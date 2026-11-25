"""Aba 2 · "Por que este cliente e o que dizer?": score, fatores, decisão, prompt montado e mensagem."""
import json

import marimo as mo
import numpy as np  # noqa: F401

from vitaliza import glossario as G
from vitaliza import mensagens as M
from vitaliza import prompt as P
from vitaliza.componentes import ACAO_ROT, CANAL_ROT, cartao, chip, esc, fonte, icone, pergunta, selo_faixa
from vitaliza.formatos import brl, dec, num, pct, pl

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
def seletor(D):
    """Clientes-fio em destaque, busca por id e tabela. Devolve (fio, busca, tabela, vista)."""
    papeis = {"cupom": "recebe o cupom", "só desafio": "só o desafio", "silêncio": "fica em silêncio"}
    opcoes = {f'C{i + 1} · {papeis.get(f["papel"], f["papel"])} ({f["persona"]})': f["user_id"] for i, f in enumerate(D.FIO)}
    opcoes["Outro cliente (busque ou escolha na tabela)"] = ""
    fio = mo.ui.radio(opcoes, value=next(iter(opcoes)), inline=True, label="")
    busca = mo.ui.text(placeholder="id do cliente, ex.: " + D.FIO[0]["user_id"], label="Buscar por id", full_width=False)
    com = {u for u, v in D.MSG.items() if v}
    c = D.CART[D.CART["acao"] == "contatar"].assign(_m=lambda x: x.user_id.isin(com)).sort_values(["_m", "p_churn"], ascending=[False, False]).head(300)
    t = c.assign(Cliente=c.user_id, Segmento=c.segmento_nome, Persona=c.persona, Canal=c.canal.map(lambda x: CANAL_ROT.get(x, x)),
                 Oferta=c.oferta, Risco=c.p_churn.map(lambda v: pct(v, 0)), Mensagem=c._m.map({True: "pré-gerada", False: "template"}))
    tabela = mo.ui.table(t[["Cliente", "Segmento", "Persona", "Canal", "Oferta", "Risco", "Mensagem"]].reset_index(drop=True), selection="single",
                         page_size=5, show_column_summaries=False, show_data_types=False, show_download=False, label="")
    vista = mo.vstack([
        mo.Html(pergunta(2, "Por que este cliente e o que dizer?",
                         "O modelo roda aqui, ao vivo, sobre o cliente escolhido: mostra o risco, o motivo, a decisão da regra e o prompt que vai para a IA.")
                + '<div class="vz-lbl" style="margin:6px 0 4px">Escolha um cliente</div>'),
        mo.hstack([fio, busca], justify="start", wrap=True, gap=1.2),
        mo.accordion({"Ver a lista de clientes (300 maiores riscos com mensagem pronta primeiro)": tabela}),
    ], gap=0.5)
    return fio, busca, tabela, vista


def resolver(D, fio, busca, tabela):
    """Id do cliente: busca por id > tabela (se 'Outro') > cliente-fio escolhido."""
    b = (busca.value or "").strip()
    if b and D.cliente(b) is not None:
        return b, None
    if b:
        return None, f'Não achei "{esc(b)}" na carteira de 30/09. Confira o id (começa com u_) ou escolha um cliente acima.'
    if fio.value:
        return fio.value, None
    sel = tabela.value
    if sel is not None and len(sel):
        return str(sel["Cliente"].iloc[0]), None
    return None, None  # "Outro cliente" sem escolha: não mostra ninguém


def sliders(D, user_id):
    """Controles de simulação (o modelo re-pontua ao vivo), iniciados com os valores do cliente."""
    r = D.cliente(user_id)

    def _v(c, teto):
        x = r.get(c)
        return int(min(round(x), teto)) if x == x and x is not None else 0
    return (mo.ui.slider(0, 31, step=1, value=_v("dias_ult_mes_taxa", 31), label="Dias com treino no último mês", show_value=True, full_width=True),
            mo.ui.slider(0, 30, step=1, value=_v("posts_3m", 30), label="Posts no feed em 3 meses", show_value=True, full_width=True),
            mo.ui.slider(0, 100, step=1, value=_v("conexoes", 100), label="Conexões no app", show_value=True, full_width=True))


# ---------------------------------------------------------------- mensagens
def _versao_compativel(versoes, pr):
    """Versão pré-gerada que cobre a decisão atual (mesmo canal e oferta); senão None."""
    for d in versoes:
        try:
            if d.get("versao") != "previa_whatsapp" and M.normalizar_canal(d.get("canal")) == pr["canal"] and M.normalizar_oferta(d.get("oferta"), pr["plano"]) == pr["oferta"]:
                return d
        except ValueError:
            continue
    return None


def _bolha(d):
    t = esc(d.get("texto") or "").replace("{nome}", "Ana").replace("\n", "<br>")
    c = CANAL_ROT.get(d.get("canal"), d.get("canal"))
    if c == "WhatsApp":
        return f'<div class="vz-phone"><div class="vz-wa-top">Vitaliza</div><div class="vz-wa-bg"><div class="vz-wa">{t}<span class="vz-wa-h">09:12 ✓✓</span></div></div></div>'
    if c == "E-mail":
        s = esc(d.get("assunto") or "").replace("{nome}", "Ana")
        cta = f'<div class="vz-cta">{esc(d.get("cta"))}</div>' if d.get("cta") else ""
        return (f'<div class="vz-mail"><div class="vz-mail-h"><b>Vitaliza</b> &lt;oi@vitaliza.app&gt;<span>{s}</span></div>'
                f'<div class="vz-mail-b">{t}<br>{cta}</div></div>')
    if c == "Ligação do time" and d.get("roteiro"):
        rt = d["roteiro"]
        t = (f'<b>Abertura</b><br>{esc(rt.get("abertura", ""))}<br><br><b>Pontos</b><ul>' + "".join(f"<li>{esc(p)}</li>" for p in rt.get("pontos", []))
             + f'</ul><b>Fechamento</b><br>{esc(rt.get("fechamento", ""))}').replace("{nome}", "Ana")
        return f'<div class="vz-script">{t}</div>'
    return f'<div class="vz-push"><div class="vz-push-h"><span class="vz-dot"></span>VITALIZA · agora</div>{t}</div>'


_REGRA = {"tamanho": "tamanho do canal", "assunto": "assunto", "roteiro_estrutura": "estrutura do roteiro", "emoji_quantidade": "quantidade de emojis",
          "emoji_permitidos": "emojis permitidos", "canal": "formato do canal", "oferta_unica": "uma oferta só", "proibido_jargao_dados": "sem jargão de dados",
          "proibido_culpa": "sem culpa", "proibido_urgencia_falsa": "sem urgência falsa", "proibido_promessa_resultado": "sem promessa de resultado",
          "proibido_saude_lesao": "sem saúde ou lesão", "pii": "sem dado pessoal", "numeros_conferem": "números conferem", "cta": "botão (CTA)",
          "json_valido": "formato válido", "verif_sem_culpa": "verificador: sem culpa", "verif_voz": "verificador: voz da marca",
          "jev_sem_culpa": "verificador: sem culpa", "jev_voz": "verificador: voz da marca"}


def _chips(d):
    out = "".join(f'<span class="vz-chip {"ok" if v else "bad"}">{"✓" if v else "✗"} {_REGRA.get(k, k.replace("_", " "))}</span>' for k, v in (d.get("guardrails") or {}).items() if v is not None)
    cf = d.get("ver_confianca") if d.get("ver_confianca") is not None else d.get("jev_confianca")
    quem = "Verificador" if d.get("ver_confianca") is not None else "Jev"
    if d.get("revisar_humano"):
        out += '<span class="vz-chip warn">vai para revisão humana' + (f' ({quem}: confiança {dec(cf)} &lt; 0,65)' if cf is not None else "") + "</span>"
    elif cf is not None:
        out += f'<span class="vz-chip ok">{quem}: confiança {dec(cf)}</span>'
    if d.get("motivo_revisao"):
        out += f'<span class="vz-chip warn">{esc(d["motivo_revisao"])}</span>'
    return out


def _extra_do_teste(versoes, canal_extra):
    """Mensagem do canal do braço de teste (WhatsApp ou ligação), se foi pré-gerada."""
    if canal_extra not in ("whatsapp", "ligacao_cs"):
        return None
    return next((d for d in versoes if d.get("versao") == "canal_do_teste" and d.get("canal") == canal_extra), None)


def painel_mensagem(D, pr, versoes, ao_vivo=None, canal_extra=None):
    """Mensagem do cliente: gerada agora (se houver), pré-gerada que cobre a decisão, ou o modelo de mensagem do segmento."""
    if ao_vivo and ao_vivo.get("mensagem"):
        d, origem = ao_vivo["mensagem"], "gerada agora com o prompt acima"
    else:
        d = _versao_compativel(versoes, pr)
        origem = "pré-gerada em lote com este mesmo prompt (segmento + score + variáveis)" if d and d.get("prompt") else "pré-gerada em lote (prompt anterior, com a faixa de risco no lugar do score)"
        if d is None:
            d = {**M.template(pr["oferta"], pr["canal"]), "canal": pr["canal"], "oferta": pr["oferta"], "tom": "modelo do segmento", "guardrails": {}, "custo_usd": 0.0}
            origem = ("modelo de mensagem do segmento (texto-padrão seguro por oferta × canal): este cliente está fora do escopo da pré-geração; "
                      "com chave de API, o botão acima escreve uma mensagem só para ele")
    usd = d.get("custo_usd") or 0
    meta = (f'<div class="vz-lead">{origem} · tom: <b>{esc(d.get("tom"))}</b> · custo US$ {dec(usd, 5)} (≈ {brl(usd * 5.5, 4)}) · '
            f'{"vai para revisão humana" if d.get("revisar_humano") else "liberada"}</div>')
    ex = _extra_do_teste(versoes, canal_extra)
    extra_html = (f'<div class="vz-lbl" style="margin-top:16px">Canal do teste · {CANAL_ROT.get(ex["canal"], ex["canal"])} (braço de teste {esc(ex.get("experimento") or "")})</div>'
                  f'<div class="vz-msgwrap">{_bolha(ex)}</div><div class="vz-chips">{_chips(ex)}</div>') if ex else ""
    return (f'<div class="vz-msgwrap">{_bolha(d)}</div>{meta}<div class="vz-chips">{_chips(d)}</div>{extra_html}'
            '<details class="vz-det"><summary>JSON da mensagem, com guardrails e custo</summary><pre class="vz-mono">'
            + esc(json.dumps({k: d.get(k) for k in ["canal", "oferta", "assunto", "texto", "cta", "tom", "guardrails", "modelo", "custo_usd"] if d.get(k) is not None},
                             ensure_ascii=False, indent=1, default=str)) + "</pre></details>")


# ---------------------------------------------------------------- tela
def _regua(p, publico, cob, t_star):
    """Régua do score: três zonas (sem contato, desafio, cupom) e o cliente deslizando até a sua posição."""
    teto = 0.6
    x = min(p, teto) / teto * 100
    z1, z2 = cob / teto * 100, t_star / teto * 100
    cupom = "" if publico == "P1" else f'<span class="vz-rg-nota">o cupom só vale para o mensal</span>'
    return (f'<div class="vz-rg"><div class="vz-rg-b"><i style="width:{z1:.2f}%;background:#E2E8E4"></i><i style="width:{z2 - z1:.2f}%;background:#BFE9D8"></i>'
            f'<i style="width:{100 - z2:.2f}%;background:#FFE08A"></i><div class="vz-rg-pin" style="--x:{x:.2f}%"><b>{pct(p, 0)}</b><s></s></div></div>'
            f'<div class="vz-rg-l"><span class="ini" style="left:0">cobertura {pct(cob, 1)}</span><span style="left:{z2:.2f}%">cupom {pct(t_star, 0)}</span></div>{cupom}</div>')


def _ganho(r):
    """Ganho esperado do cliente por ciclo, aberto em partes (o total pode ser negativo: cupom e canais escassos entram como teste)."""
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
    nota = ("O cupom e os canais escassos entram aqui como <b>teste</b> (E1, E2, E3): o ganho esperado de uma pessoa pode ser negativo, e quem mede se o efeito compensa é o teste, "
            "não este número. Não é lucro garantido por cliente." if teste else "Ganho esperado do contato por ciclo: efeito do desafio sobre o risco × valor de reter, menos o custo do canal.")
    return (f'<div class="vz-ganho"><div class="vz-lbl">Ganho esperado deste cliente, por ciclo</div>{linhas}'
            f'<div class="vz-gl tot"><span>Total</span><b class="{"neg" if gt < 0 else "pos"}">{brl(gt, 2)}</b></div><p>{nota}</p></div>')


def calcular(D, user_id, rescore, s_dias, s_posts, s_con):
    """Roda o modelo para o cliente (score ao vivo + SHAP) e monta o prompt. Devolve dict com tudo que a tela e a geração usam."""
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
        ctx["pr"] = P.montar(r, D, ctx["p"], comp, versoes)
    return ctx


def detalhe(D, ctx, aviso_busca, ao_vivo, botao, sims, n_gerado):
    """Ficha completa: score, fatores, decisão, segmento, prompt em blocos, botão de geração e mensagem."""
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
        delta = (f'<div class="vz-delta {"up" if p1 > p0 else "down"}">{"▲" if p1 > p0 else "▼"} {pct(abs(p1 - p0))} vs. o score de 30/09 ({pct(p0)})</div>' if ctx["mexeu"] else "")
        risco = cartao("", f'<div class="vz-risco"><div class="vz-risco-n">{pct(p, 0)}</div><div><div class="vz-big">chance de sair em 60 dias</div>'
                       f'<div class="vz-lead" style="margin:2px 0 0">mais arriscado que <b>{'mais de 99%' if pc >= 0.995 else pct(pc, 0)}</b> dos {pub} ativos {selo_faixa(faixa)}</div>{delta}</div></div>'
                       + _regua(p, r["publico"], cob["p_star_P1"], cup["t_operacional"]), "vz-c-risco", rotulo="Score do modelo · calibrado")
        assoc = [f for f in fatores if f[2] > 0 and f[3] in _ASSOCIACAO]
        nota_assoc = ('<div class="vz-limite" style="margin-top:8px"><b>Mais atividade nem sempre protege.</b> O modelo só aprendeu uma associação, não uma causa: quem posta ou treina mais ao ar livre '
                      'costuma estar numa fase ou perto de um evento-alvo em que mais gente sai. Treinar mais continua sendo bom; o score apenas ordena quem tem mais chance de sair.</div>') if assoc else ""
        fora_prompt = any(f[3] not in {"x_" + k for k in M.FATORES_COMPORTAMENTO} for f in fatores)
        nota_prompt = ('<div class="vz-lead" style="margin-top:6px">Por que esta lista pode diferir dos fatores do prompt: o prompt usa só fatores de comportamento e momento da assinatura; '
                       'pagamento e eventos pessoais pesam no score, mas ficam fora da mensagem por regra.</div>') if fora_prompt else ""
        fat = cartao("", barras + '<div class="vz-lead" style="margin-top:10px">Quanto cada fator empurra o score deste cliente (' + G.termo("SHAP") + ' do modelo de produção, recalculado agora).</div>' + nota_prompt + nota_assoc,
                     "", rotulo="Por que este score · os 3 fatores que mais pesam")
    else:
        risco = cartao("", '<div class="vz-big">sem score</div><p class="vz-lead">A renovação já está desligada: o desfecho é religar, e o modelo de risco '
                       'não se aplica (o e-mail de agosto não moveu o religamento).</p>', "vz-c-risco", rotulo="Score do modelo")
        fat = ""

    canal = CANAL_ROT.get(r["canal"], r["canal"])
    tom = {"deixar quieto": "bad", "contatar": "ok"}.get(r["acao"], "")
    extra = [e for e in (r.get("e1"), r.get("e2"), r.get("e3")) if isinstance(e, str) and e]
    dec_html = (f'<div class="vz-dec"><div class="vz-dec-h">{icone(canal)}<div class="vz-big">{canal}</div>{chip(ACAO_ROT.get(r["acao"], r["acao"]), tom)}</div>'
                f'<div class="vz-kv"><span>Oferta</span><b>{esc(r["oferta"])}</b></div>'
                f'<div class="vz-kv"><span>Teste</span><b>{" + ".join(G.experimento(e) for e in extra) if extra else "nenhum"}</b></div>'
                f'{_ganho(r)}'
                f'<p class="vz-lead" style="margin:8px 0 0">{G.humanizar(esc(r["motivo"]))}</p>'
                + (f'<p class="vz-limite"><b>Limite:</b> {esc(fio["limite"])}</p>' if fio else "") + "</div>")
    decisao = cartao("", dec_html, "", rotulo="Decisão da regra" + (f" · cliente-fio {D.FIO.index(fio) + 1}" if fio else ""))
    seg = ""
    if sg:
        nivel = " → ".join(x for x in (sg.get("nivel1"), sg.get("nivel2")) if x and x != "—")
        seg = cartao("", f'<div class="vz-seg"><div class="vz-big">{esc(sg["segmento"])}</div></div>'
                     f'<div class="vz-lead" style="margin:4px 0 8px">{esc(nivel)} · persona <b>{esc(r["persona"])}</b> · fase <b>{esc(str(r.get("fase") or "").split(" (")[0])}</b></div>'
                     f'<div class="vz-kv"><span>Gancho</span><b>{esc(sg["gancho"])}</b></div><div class="vz-kv"><span>Tom</span><b>{esc(sg["tom"])}</b></div>',
                     "", rotulo="Segmento · alimenta o briefing da IA")
    topo = f'<div class="vz-fgrid">{risco}{fat}{decisao}{seg}</div>'
    aviso = f'<div class="vz-aviso">{aviso_busca}</div>' if aviso_busca else ""

    if pr:
        prompt_html = cartao("", P.html_blocos(pr, D.R["genai"]["guardrails"]["taxa_por_regra"])
                             + '<div class="vz-leg">' + "".join(f'<span class="vz-leg-i"><i style="background:{c}"></i>{n}</span>' for n, c, _ in P.BLOCOS.values()) + "</div>",
                             "vz-c-prompt", rotulo="O prompt montado para este cliente · segmento + score + variáveis")
        msg_html = cartao("", painel_mensagem(D, pr, versoes, ao_vivo, r.get("canal_extra")), "vz-c-msg", rotulo="Mensagem para este cliente")
        if ao_vivo and ao_vivo.get("aviso"):
            nota = ao_vivo["aviso"]
        elif not _chave():
            nota = "Modo demo (sem chave de API): o botão não chama a IA nem cobra; a mensagem abaixo é a pré-gerada (ou o modelo de mensagem do segmento)."
        else:
            nota = f"Chave detectada: a IA escreve com este prompt (até 5 por sessão, US$ 0,50 por dia). Nesta sessão: {n_gerado}."
        acao = mo.hstack([botao, mo.Html(f'<span class="vz-lead" style="margin:0">{esc(nota)}</span>')], justify="start", wrap=True, align="center")
    else:
        r4 = r["acao"] == "contatar" and not tem_p
        porque = ("sem score, não há prompt dinâmico: o e-mail de religamento (teste E4) usa o modelo de mensagem do segmento" if r4
                  else "sem score, a regra não contata este cliente" if not tem_p else "a decisão desta regra é não contatar")
        extra_txt = ('<p class="vz-lead">Calar também é uma decisão do modelo: para o anual parado, qualquer mensagem aumentou o desligamento.</p>' if r["acao"] == "deixar quieto"
                     else '<p class="vz-lead">Este cliente faz parte do grupo de comparação: fica sem contato de propósito, para medir o efeito real da política.</p>' if r["acao"] == "holdout"
                     else "")
        prompt_html = cartao("", f'<div class="vz-big">Nenhum prompt: {porque}.</div><p class="vz-lead">{G.humanizar(esc(r["motivo"]))}</p>{extra_txt}',
                             "vz-c-prompt", rotulo="O prompt")
        msg_html, acao = "", mo.Html("")
        if r4:  # R ativo do teste de religamento: o e-mail dele é o modelo de mensagem do segmento
            d4 = {**M.template("desafio", "email"), "canal": "email", "oferta": "religamento", "tom": "modelo do segmento", "guardrails": {}, "custo_usd": 0.0}
            msg_html = cartao("", f'<div class="vz-msgwrap">{_bolha(d4)}</div><div class="vz-lead">modelo de mensagem do segmento (texto-padrão seguro): convite para seguir no plano anual com o desafio do mês; '
                              'sem score, não há prompt dinâmico para o religamento · custo US$ 0 · liberada</div>', "vz-c-msg", rotulo="E-mail de religamento deste cliente")
    sim = mo.accordion({"Simule: mude o comportamento e o modelo re-pontua ao vivo (o prompt acompanha)": sims}) if tem_p else mo.Html("")
    g2 = D.R.get("genai_v2")
    lote = (f' Pré-geração v2: {num(g2["n_mensagens"])} mensagens para {num(g2["n_clientes"])} clientes (todo o teste do cupom, os testes de CS e WhatsApp e uma amostra da cobertura): '
            f'{pct(g2["aprovacao_1a"], 0)} aprovadas na 1ª tentativa, {pct(g2["revisar_humano"], 1)} para revisão humana, {brl(g2["custo_por_mil_brl"], 2)} por mil mensagens. '
            "Os demais clientes veem o modelo de mensagem do segmento." if g2 else "")
    rodape = fonte("O score vem do LightGBM de produção rodando neste app (árvores + calibração de Platt); a regra escolhe canal e oferta; a IA só escreve. "
                   "Segmento, score e fatores orientam o tom e nunca aparecem no texto. “Ana” é só exemplo: o texto usa o placeholder {nome}." + lote)
    return mo.vstack([mo.Html(aviso + topo), sim, mo.Html(prompt_html), acao, mo.Html(msg_html + rodape)], gap=0.8)


def _chave():
    from vitaliza import genai
    return genai.chave_disponivel()
