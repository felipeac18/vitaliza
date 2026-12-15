"""Decks no sistema Papel e Palco (estilo/SISTEMA.md): o Board Deck e a Apresentação da Tecnologia, no mesmo motor.
   python estilo/deck/montar_deck.py [board|tec|todos]   (padrão: todos)
     board -> palco/saida/Vitaliza_Board_Deck.html             (fontes em deck/slides + deck/*.js)
     tec   -> palco/saida/Vitaliza_Apresentacao_Tecnologia.html (fontes em deck/tec/slides + deck/tec/*.js + deck/tec/tec.css)
Números: {{chave|formato}} resolvidos pelo montar.py do palco (dados/numeros.json); séries de dados/series.json;
pontos de dados/carteira.bin e dados/teste.bin; fluxo de caixa de outputs/results.json. Chave faltante = erro."""
import base64, importlib.util, json, re, shutil, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
EST = AQUI.parent
PALCO = EST.parent

def modulo(nome, caminho):
    sp = importlib.util.spec_from_file_location(nome, caminho); m = importlib.util.module_from_spec(sp)
    sys.path.insert(0, str(Path(caminho).parent)); sp.loader.exec_module(m); return m

P = modulo("palco_montar", PALCO / "montar.py")          # resolver, N, SERIES, faltas
S = modulo("estilo_montar", EST / "src" / "montar.py")   # dados(), fontes, three, logos
N, SER = P.N, P.SERIES
N["deriv.genai_v2_custo_total_brl"] = N["genai_v2.custo_total_usd"] * N["genai.custo.cambio"]   # custo de IA sempre em R$ (câmbio da chave)


# ---------------------------------------------------------------- Board Deck
def payback():
    """Acumulado do projeto, mês a mês: um ciclo novo por mês (metade da carteira), menos equipe e implantação.
    Reconstrói roi_v2.payback_projeto a partir de roi_v2.fluxo_caixa e confere com as chaves."""
    r = json.loads((PALCO.parent / "outputs" / "results.json").read_text(encoding="utf-8"))["roi_v2"]
    pr = r["payback_projeto"]["premissas"]; eq = pr["revisao_humana_mes_brl"] + pr["mlops_mes_brl"]; out = {}
    for cen, alvo in (("base", "com_implantacao_revisao_mlops"), ("pessimista", "pessimista_com_custos")):
        cx = r["fluxo_caixa"][cen]["caixa"]; tot = -pr["implantacao_brl"]; acc = [tot]
        for m in range(1, 13):
            tot += sum(r["regime"]["fator"] * cx[m - s] for s in range(1, m + 1) if m - s < len(cx)) - eq; acc.append(tot)
        assert abs(acc[-1] - r["payback_projeto"][alvo]["acumulado_12m_brl"]) < 1, (cen, acc[-1])
        pb = next((i for i, a in enumerate(acc) if i and a >= 0), None)
        assert pb == r["payback_projeto"][alvo]["payback_meses"], (cen, pb)
        out[cen] = [round(a) for a in acc]
    return out


def derivadas_comuns():
    """Derivadas usadas pelos dois decks (mesma frase nos dois)."""
    for k, v in list(N.items()):   # textos prontos das chaves: sinal de menos tipográfico e nunca "-0,00"
        if isinstance(v, str) and not k.startswith("_"):
            N[k] = re.sub(r"(?<![\w,/.])-(?=\d)", "−", re.sub(r"(?<![\w,/.])-0,0+(?![\d])", lambda m: m.group(0)[1:], v))
    N["deriv.board.llm_nomes"] = " e ".join(N[f"torneio_risco.modelos.{m}"].split("/")[-1] for m in ("gpt", "jev"))
    N["deriv.board.canal_fio"] = {"email": "e-mail"}.get(N["msg_fio.prompt.canal"], N["msg_fio.prompt.canal"])
    # mensagem de exemplo: o nome do cliente nunca aparece (pedido de professor); o marcador fica explícito
    for k in [k for k in N if k.startswith("msg_fio.") and isinstance(N[k], str)]:
        N[k] = N[k].replace("{nome}", "[NOME CLIENTE]")
    N["deriv.tec.erros_leitura"] = re.sub(r"(?<![\w,])-(?=\d)", "−", re.sub(r"-0,00(?!\d)", "0,00", N["validacao.erros.leitura"]))


def derivadas_board():
    """Frases e somas derivadas só de chaves (nada digitado); booleanos viram texto."""
    N["deriv.board.saidas_mes_jun_set"] = N["churn.pesquisa.encerradas_jun_set_total"] / 4
    assert abs(N["deriv.board.saidas_mes_jun_set"] / 3 - N["deriv.saidas_site_mes"]) < 3, "site = 1/3 das saídas de jun–set"
    N["deriv.board.churn_delta"] = N["base.churn_medio_2026"] - N["base.churn_medio_2025"]
    N["deriv.board.canal_fio"] = {"email": "e-mail"}.get(N["msg_fio.prompt.canal"], N["msg_fio.prompt.canal"])
    # contatos por mês: truncado (5.692), a mesma regra do Excel e do app (o ciclo de 60 dias tem 11.385)
    N["deriv.board.contatados_mes_trunc"] = int(N["roi_v2.regime.contatados_mes"])
    # nota do s4: manchete 48,8% nas três dobras, com a dobra 01/08 rotulada e sem chave crua
    pc = lambda x: f"{x*100:.1f}".replace(".", ",") + "%"
    _t = N["politica_v2.tese"]; _a = "a precisão é 50,5% contra 30,3% de break-even (estável nas três dobras: validacao.cupom_dobras)"
    assert _a in _t, "texto da tese mudou: revisar a nota do s4"
    N["deriv.board.tese"] = _t.replace(_a, f"a precisão é {pc(N['validacao.precisao_cupom.manchete'])} nas três dobras ({pc(N['validacao.precisao_cupom.dobra_01_08_controle'])} na dobra 01/08), contra {pc(N['validacao.precisao_cupom.break_even'])} de break-even")
    derivadas_comuns()
    assert N["validacao.calibracao.gatilho.dispararia_nas_dobras"] is True, "o texto do risco 4 do s6 diz que o gatilho já dispararia"
    soma = N["threshold.cobertura.clientes_ciclo"] + N["politica_v2.quem_fica_de_fora.R_email_E4"] + N["deriv.fora_total"]
    assert soma == N["base.ativos_30_09"], ("a conta do s4 não fecha", soma)


def dados_board():
    derivadas_board()
    D = S.dados(); g = lambda k: N[k]
    D["churn"] = [[x["mes"], round(x["churn"], 5)] for x in SER["churn"]]
    D["tornado"] = [{"p": x["premissa"], "lo": round(x["lucro_baixo_brl"]), "hi": round(x["lucro_alto_brl"]), "vlo": x["ver_baixo"], "vhi": x["ver_alto"]} for x in SER["tornado"]]
    D["payback"] = payback()
    D["k"].update({
        "churn26": g("base.churn_medio_2026"), "churn25": g("base.churn_medio_2025"), "churn_pico": g("base.churn_abr26"),
        "site": g("deriv.saidas_site_pct"), "loja": g("deriv.saidas_loja_pct"),
        "cob_pct": g("threshold.cobertura.pct_ativos"),
        "b": g("roi_v2.cenarios.base.lucro_ciclo_brl"), "b_lo": g("roi_v2.cenarios.pessimista.lucro_ciclo_brl"), "b_hi": g("roi_v2.cenarios.otimista.lucro_ciclo_brl"),
        "rec": g("roi_v2.regime.beneficio_mes_brl"), "caixa": g("roi_v2.regime.custo_caixa_mes_brl"), "fadiga": g("roi_v2.regime.custo_fadiga_mes_brl"),
        "antes_eq": g("roi_v2.regime.lucro_mes_brl"), "equipe": g("deriv.equipe_mes_brl"), "liq": g("roi_v2.lucro_mes_liquido_revisao_mlops_brl"),
        "contat": g("roi_v2.regime.contatados_mes"), "evit": g("roi_v2.regime.saidas_evitadas_mes"), "retid": g("roi_v2.regime.retidos_persistentes_mes"),
        "implant": g("roi_v2.payback_projeto.premissas.implantacao_brl"), "pb": g("roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses"),
        "base_ciclo": g("roi_v2.ciclo.lucro_ciclo_brl"), "phi025": g("canonicos.sensibilidade_phi.mensal_025_brl"),
        "sem": [g(f"experimentos_v2.cronograma.{i}.semana") for i in (0, 2, 4, 5)],
        "lucro_min": min(c[1] for c in D["curva"]), "parado_hold": g("politica_v2.silencio.no_holdout"), "ia": g("roi_v2.regime.custos_caixa_mes_brl.ia"),
    })
    return D


# ---------------------------------------------------------------- Apresentação da Tecnologia
def derivadas_tec():
    """Chaves derivadas só de outras chaves (nada digitado)."""
    derivadas_comuns()
    m = re.search(r"(\d\d/\d\d) fora \(([^)]+)\)", N["validacao.pre_registro.dobras"])
    N["deriv.tec.dobra_fora"] = m.group(1)
    N["deriv.tec.n_guardrails"] = sum(1 for k in N if k.startswith("genai_v2.guardrails_final."))
    N["deriv.tec.guardrails_min"] = min(N[k] for k in N if k.startswith("genai_v2.guardrails_final."))
    for c in ("vp", "fp", "fn", "vn"):
        N[f"deriv.tec.conf.{c}"] = round(N[f"validacao.confusao.cupom.C.{c}.n"])
    N["deriv.tec.conf.saiu"] = N["deriv.tec.conf.vp"] + N["deriv.tec.conf.fn"]
    N["deriv.tec.conf.total"] = sum(N[f"deriv.tec.conf.{c}"] for c in ("vp", "fp", "fn", "vn"))
    N["deriv.tec.conf.fp_queima_brl"] = -N["validacao.confusao.cupom.C.fp.brl_por_cliente"]
    N["deriv.board.canal_fio"] = {"email": "e-mail"}.get(N["msg_fio.prompt.canal"], N["msg_fio.prompt.canal"])
    v = N["desafiante.veredito"]; cab, _, det = v.partition(":")   # "MANTÉM o modelo…: detalhes" -> manchete + detalhe, com menos tipográfico
    N["deriv.tec.desafiante_veredito"] = cab.strip().capitalize() + "."
    N["deriv.tec.desafiante_detalhe"] = re.sub(r"(?<![\w])-(?=\d)", "−", det.strip().replace("-0,000", "0,000"))


ROTULO_VAR = {"tempo_casa_meses": "tempo de casa", "dias_ate_renovacao": "dias até a renovação", "posts_3m": "posts em 3 meses",
              "pct_ar_livre": "% ao ar livre", "canal_app_store": "canal App Store", "dias_ult_mes_taxa": "dias ativos no último mês",
              "dias_ate_evento": "dias até a prova", "evento_futuro": "prova marcada", "publico_P2": "plano anual", "tendencia": "tendência de treino"}
ROTULO_CHK = {"tamanho": "tamanho", "assunto": "assunto", "emoji_quantidade": "quantidade de emojis", "emoji_permitidos": "emojis permitidos",
              "canal": "canal", "oferta_unica": "oferta única", "proibido_jargao_dados": "sem jargão de dados", "proibido_culpa": "sem culpa",
              "proibido_urgencia_falsa": "sem urgência falsa", "proibido_promessa_resultado": "sem promessa de resultado",
              "proibido_saude_lesao": "sem saúde ou lesão", "pii": "sem dado pessoal", "numeros_conferem": "números conferem",
              "cta": "chamada para ação", "json_valido": "formato válido", "gancho_segmento": "gancho do segmento",
              "verif_sem_culpa": "verificador: sem culpa", "verif_voz": "verificador: voz", "roteiro_estrutura": "estrutura do roteiro"}


def top_variaveis():
    """As 5 variáveis de maior |SHAP| médio na carteira de 30/09 (nome legível; valor pela chave)."""
    ks = [k for k in N if k.startswith("validacao.shap_agrupado.top10_variaveis_30_09.")]
    ks = sorted(ks, key=lambda k: -N[k])[:5]
    itens = [f'<b>{ROTULO_VAR.get(k.rsplit(".", 1)[1], k.rsplit(".", 1)[1].replace("_", " "))}</b> {P.formatar(N[k], "dec2")[0]}' for k in ks]
    return "As 5 variáveis que mais pesam (|SHAP| médio, log-odds): " + " · ".join(itens) + "."


def guardrails():
    """Pílulas das checagens automáticas da mensagem, uma por chave genai_v2.guardrails_final.* (nome legível da própria chave)."""
    nomes = []
    for k in [k for k in N if k.startswith("genai_v2.guardrails_final.")]:
        bruto = k.rsplit(".", 1)[1]; nm = ROTULO_CHK.get(bruto, bruto.replace("_", " "))
        nomes.append(f'<span class="chk6"><i>✓</i>{nm}</span>')
    cab = f'<div class="k sobe" data-p="3" data-t="0" style="margin-bottom:10px">{N["deriv.tec.n_guardrails"]} checagens automáticas · na versão final, todas em {round(N["deriv.tec.guardrails_min"] * 100)}% das mensagens</div>'
    return cab + '<div class="lista6">' + "".join(nomes) + "</div>"


def precisao_recall_carteira(D):
    """Precisão e recall ESPERADOS no mensal de 30/09 para cada corte: com o score calibrado, a chance de sair de quem
    está acima do corte é a média do score; o recall é a fração do risco total que fica acima. Confere com a chave."""
    sc = D["score"]; m = (D["fila"] == 0) & (sc >= 0); s = np.sort(sc[m])[::-1]; cs = np.cumsum(s); tot = cs[-1]
    out = []
    for t in np.round(np.arange(0.005, 0.7201, 0.005), 3):
        k = int(np.searchsorted(-s, -t, side="right"))
        out.append([float(t), round(float(cs[k - 1] / k), 4) if k else None, round(float(cs[k - 1] / tot), 4) if k else 0.0])
    ref = N["threshold.cupom.precisoes.esperada_carteira_30_09"]; p30 = next(x[1] for x in out if abs(x[0] - .3) < 1e-9)
    assert abs(p30 - ref) < .01, ("precisão esperada em 0,30 não confere", p30, ref)
    return out


def enxame_teste():
    """Dobra de teste (arena_teste): fator nº 1 de cada cliente e o SHAP dele. Devolve x (SHAP) e um deslocamento vertical
    em forma de violino (densidade local), por grupo, para o enxame 2D do slide 5."""
    n = SER["teste"]["n"]; b = (PALCO / "dados" / "teste.bin").read_bytes(); assert len(b) == 15 * n
    sh = np.frombuffer(b[8 * n:12 * n], np.float32).astype(float); g = np.frombuffer(b[14 * n:15 * n], np.uint8)
    rng = np.random.default_rng(7); jit = np.zeros(n)
    for k in range(4):
        i = np.where(g == k)[0]
        if not len(i): continue
        x = sh[i]; bw = .035; dens = np.array([np.exp(-.5 * ((x - v) / bw) ** 2).sum() for v in x]); dens /= dens.max()
        jit[i] = (rng.random(len(i)) * 2 - 1) * np.sqrt(dens)
    return {"n": n, "grupos": SER["teste"]["grupos"], "g": base64.b64encode(g.tobytes()).decode(),
            "x": base64.b64encode(np.round(sh * 1000).astype(np.int16).tobytes()).decode(),
            "y": base64.b64encode(np.round(jit * 1000).astype(np.int16).tobytes()).decode()}


def dados_tec():
    derivadas_tec()
    D = S.dados(); g = lambda k: N[k]
    # o carteira.bin já vem empacotado em S.dados(); para a conta da precisão esperada, desempacota aqui também
    u16 = np.frombuffer(base64.b64decode(D["score_u16"]), np.uint16); cf = np.frombuffer(base64.b64decode(D["cat_fila"]), np.uint8)
    arr = {"score": np.where(u16 == 65535, -1, u16 / 65000), "fila": cf >> 3}
    dob = {}
    for d in "ABC":
        dob[d] = {"nome": g(f"validacao.dobras.{d}.nome").split(" ")[0], "corte": g(f"validacao.dobras.{d}.corte"),
                  "treino": [g(f"validacao.dobras.{d}.treino.{i}") for i in range(12) if f"validacao.dobras.{d}.treino.{i}" in N],
                  "auc": {m: g(f"validacao.metricas.{m}.{d}.auc") for m in ("calendario", "logistica", "lgbm")},
                  "ic": [g(f"validacao.metricas.lgbm.{d}.auc_ic.0"), g(f"validacao.metricas.lgbm.{d}.auc_ic.1")]}
    roc = [{"d": x["dobra"], "fpr": [round(v, 3) for v in x["fpr"]], "tpr": [round(v, 4) for v in x["tpr"]], "auc": x["auc"]} for x in SER["roc"]]
    for x in roc:
        assert abs(x["auc"] - g(f"validacao.metricas.lgbm.{x['d']}.auc")) < .02, x["d"]
    medidos = [{"t": g(f"threshold.cupom.validacao_arena.por_corte.{i}.t"), "p": g(f"threshold.cupom.validacao_arena.por_corte.{i}.precisao"),
                "lo": g(f"threshold.cupom.validacao_arena.por_corte.{i}.precisao_ic.0"), "hi": g(f"threshold.cupom.validacao_arena.por_corte.{i}.precisao_ic.1")}
               for i in range(12) if f"threshold.cupom.validacao_arena.por_corte.{i}.t" in N]
    D["tec"] = {
        "dobras": dob, "fora": g("deriv.tec.dobra_fora"), "agregado": g("validacao.agregado.lgbm.auc"), "agregado_cal": g("validacao.agregado.calendario.auc"),
        "roc": roc, "pr": precisao_recall_carteira(arr), "medidos": medidos,
        "conf": {c: g(f"deriv.tec.conf.{c}") for c in ("vp", "fp", "fn", "vn")},
        "cortes": {"desafio": g("threshold.cobertura.p_star_P1"), "cupom": g("threshold.cupom.t_operacional"), "cs": g("threshold.canais.cs.score_min"),
                   "be_cupom": g("threshold.cupom.precisao_break_even"), "be_cs": g("threshold.canais.cs.p_star_se_uplift_desafio")},
        "enxame": enxame_teste(),
        "participacao": {k: g(f"validacao.shap_agrupado.participacao.carteira_30_09.{k}") for k in ("calendário", "comportamento", "pagamento", "texto")},
        "fator1": {k: g(f"validacao.shap_agrupado.fator1_por_grupo_30_09.{k}") for k in ("calendário", "comportamento", "pagamento", "texto")},
        "fio": {"score": g("msg_fio.prompt.score")},
    }
    return D


def mensagem_grifada():
    """Mensagem do cliente-fio com o trecho que veio de cada bloco do prompt sublinhado na cor do bloco.
    As âncoras saem das próprias chaves do prompt (variável de comportamento, segmento, oferta, tom)."""
    t = N["msg_fio.texto"]
    esc = lambda s: re.sub(r"(\d%?) (?=\w)", "\\1" + chr(160), s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))   # número e unidade nunca se separam
    regras = []
    num = re.search(r":\s*(\d+)", N["msg_fio.prompt.var0"]).group(1)
    regras.append(("az", rf"\b{num} treinos\b"))                                            # comportamento (var0)
    seg = N["msg_fio.prompt.segmento"].split()[-1]
    regras.append(("vd", rf"momentos em {seg}|em {seg}"))                                     # segmento
    regras.append(("vd", rf"a {N['msg_fio.prompt.tom']} vem junto"))                          # tom do segmento
    regras.append(("sl", rf"{N['msg_fio.prompt.oferta']}[^.?!]*"))                             # oferta travada pela regra
    spans = []
    for cls, rx in regras:
        m = re.search(rx, t)
        assert m, ("âncora da mensagem não encontrada", rx)
        spans.append((m.start(), m.end(), cls))
    spans.sort(); out, i = [], 0
    for a, b, cls in spans:
        assert a >= i, "trechos sobrepostos"
        out.append(esc(t[i:a])); out.append(f'<span class="gr {cls}" data-gr="{cls}">{esc(t[a:b])}</span>'); i = b
    out.append(esc(t[i:]))
    return "".join(out)


S2_GRUPOS = [("Rotina firme", ["estudio", "corrida_10k", "caminhada", "pedal", "corrida_5k", "corrida_longa", "forca", "corrida_prova"]),
             ("Treina em companhia", ["companhia"]), ("Perdendo o ritmo", ["perdendo"]), ("Em pausa", ["pausa"])]
S2_DECISAO = {"Priorizar": ("v", "Intervir"), "Manter": ("", "Manter barato"), "Não acordar": ("c", "Deixar quieto")}


def tabela_s2():
    """Slide 2: pessoas primeiro (quem é, como treina, uso medido), o risco entra no passo 2 e a decisão no 3.
    Todo número e texto vem por chave (perfil_segmentos.* e segmentos.quadrante_canonico.*)."""
    ps, qc = "perfil_segmentos.por_segmento", "segmentos.quadrante_canonico.por_id"
    linhas, i = [], 0
    for persona, sids in S2_GRUPOS:
        for j, sid in enumerate(sids):
            q = N[f"{qc}.{sid}.quadrante_canonico"]; cls, verbo = S2_DECISAO[q]
            val = " <small>a validar</small>" if N.get(f"{qc}.{sid}.marcador") else ""
            per = (f'<td class="per" rowspan="{len(sids)}">{persona}</td>' if j == 0 else "")
            destaque = ' class="dest"' if sid == "perdendo" else ' class="quieto"' if sid == "pausa" else ""
            linhas.append(
                f'<tr{destaque} data-p="1" data-t="{350 + i * 150}">{per}'
                f'<td class="seg">{{{{{qc}.{sid}.segmento}}}}</td><td class="nn">{{{{{ps}.{sid}.n|int}}}}</td>'
                f'<td>{{{{{ps}.{sid}.quem_curto}}}}</td><td>{{{{{ps}.{sid}.modo}}}}</td><td class="uso">{{{{{ps}.{sid}.uso_curto}}}}</td>'
                f'<td class="ris"><span data-p="2" data-t="{300 + i * 110}">{{{{{qc}.{sid}.lift|x2}}}} · {{{{{qc}.{sid}.valor_em_risco_por_pessoa_brl|brl2}}}}</span></td>'
                f'<td class="dec {cls}"><span data-p="3" data-t="{200 + i * 90}" title="quadrante {q}">{verbo}{val}</span></td></tr>')
            i += 1
    cab = ('<tr data-t="1200"><th style="width:130px">Persona</th><th style="width:262px">Segmento</th><th class="nn" style="width:76px">n</th>'
           '<th style="width:340px">Quem é (diferença real)</th><th style="width:220px">Como treina</th><th style="width:300px">Uso medido</th>'
           '<th class="ris" style="width:200px"><span data-p="2" data-t="0">Leitura de risco</span></th><th class="dec" style="width:200px"><span data-p="3" data-t="0">Decisão</span></th></tr>')
    return f'<table class="t gente">{cab}{"".join(linhas)}</table>'


DECKS = {
    "board": {"saida": "Vitaliza_Board_Deck.html", "pasta": AQUI, "titulo": "Board Deck · Vitaliza",
              "descricao": "Recomendação ao Conselho: agir antes, gastar onde se paga, calar quem acorda.",
              "folio": "Plano de Inteligência de Retenção", "mapa": "Board Deck · mapa", "dados": dados_board, "css": [],
              "slides": ["capa", "s1", "s2", "s3", "s4", "s5", "s6", "contra", "anA", "anB", "anC", "anD", "anE", "anF"],
              "js": ["motor.js", "palco3d.js", "capa.js", "s1.js", "s3.js", "s4.js", "s5.js", "s6.js", "contra.js", "anexos.js", "anF.js"]},
    "tec": {"saida": "Vitaliza_Apresentacao_Tecnologia.html", "pasta": AQUI / "tec", "titulo": "Tecnologia · Vitaliza",
            "descricao": "Apresentação executiva da tecnologia: do dado à mensagem, um modelo que sabe quando se calar.",
            "folio": "Apresentação executiva da Tecnologia", "mapa": "Tecnologia · mapa", "dados": dados_tec, "css": ["tec/tec.css"],
            "slides": ["capa", "t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8"],
            "js": ["motor.js", "palco3d.js", "tec/base.js", "tec/capa.js", "tec/t1.js", "tec/t2.js", "tec/t3.js", "tec/t4.js", "tec/t5.js", "tec/t6.js", "tec/t7.js", "tec/t8.js"]},
}


def montar(chave):
    cfg = DECKS[chave]; P.faltas.clear()
    D = cfg["dados"]()   # antes dos slides: as chaves derivadas entram em N
    folio = lambda m: (lambda rot, ctx: f'<header class="folio"><span class="lock">{S.svg_limpo("vitaliza-mark-color.svg")}<span>{rot}</span></span><span>{cfg["folio"]}</span><span>{ctx}</span></header>')(*[x.strip() for x in m.group(1).split("|")])
    secoes = []
    for nome in cfg["slides"]:
        h = (cfg["pasta"] / "slides" / f"{nome}.html").read_text(encoding="utf-8")
        h = re.sub(r"\[\[FOLIO (.+?)\]\]", folio, h)
        h = h.replace("[[LOCKUP_REV]]", S.svg_limpo("vitaliza-lockup-reverse.svg")).replace("[[LOCKUP]]", S.svg_limpo("vitaliza-lockup-color.svg"))
        if "[[TOP_VARIAVEIS]]" in h:
            h = h.replace("[[TOP_VARIAVEIS]]", top_variaveis())
        for i in range(1, 6):   # telas reais do app de duas abas (tools/qa_app.py --deck grava deck/tec/app/aba1..5.jpg)
            if f"[[APP{i}]]" in h:
                h = h.replace(f"[[APP{i}]]", f'<img alt="tela {i} do app (capturada do app de duas abas por tools/qa_app.py --deck)" src="data:image/jpeg;base64,{base64.b64encode((AQUI / "tec" / "app" / f"aba{i}.jpg").read_bytes()).decode()}">')
        if "[[S2_TABELA]]" in h:
            h = h.replace("[[S2_TABELA]]", tabela_s2())
        if "[[GUARDRAILS]]" in h:
            h = h.replace("[[GUARDRAILS]]", guardrails())
        if "[[MSG_GRIFADA]]" in h:
            h = h.replace("[[MSG_GRIFADA]]", mensagem_grifada())
        h = P.resolver(h)
        h = re.sub(r'<span class="n"( data-n="[^"]+">)([^<]{33,})</span>', lambda m: '<span class="n longo"' + m.group(1) + m.group(2) + '</span>', h)   # texto longo por chave pode quebrar linha
        h = re.sub(r'(R\$|US\$) (?=[\d−])', lambda m: m.group(1) + chr(160), h)   # R$ e o número ficam juntos
        h = h.replace(' · ', ' ·' + chr(160))   # o ponto mediano nunca sobra no fim da linha
        secoes.append(h)
    if P.faltas:
        raise SystemExit("CHAVES FALTANTES: " + ", ".join(sorted(P.faltas)))
    js = "\n".join((AQUI / f).read_text(encoding="utf-8") for f in cfg["js"])
    css = "".join((AQUI / f).read_text(encoding="utf-8") for f in ["deck.css"] + cfg["css"])
    html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{cfg['titulo']}</title>
<meta name="description" content="{cfg['descricao']}">
<style>{S.fontes_css()}</style>
<style>{css}</style>
</head><body>
<div id="palco">
<canvas id="c3d" aria-hidden="true"></canvas><canvas id="c2d" aria-hidden="true"></canvas>
{''.join(secoes)}
<div class="grao"></div>
<nav id="hud" aria-label="navegação"><svg viewBox="0 0 180 22" aria-hidden="true"><path id="hud-trilho" d="M6 11H174" stroke-width="3" stroke-linecap="round"/><path id="hud-prog" d="M6 11H6" stroke="#00C389" stroke-width="3" stroke-linecap="round"/><circle cx="6" cy="11" r="6" fill="#FF5A47"/><circle id="hud-fim" cx="174" cy="11" r="5" stroke-width="2.5"/></svg><span id="hud-pag">00 / 07</span>
<button data-acao="volta" title="voltar (←)">←</button><button data-acao="avanca" title="avançar (→)">→</button><button data-acao="mapa" title="mapa (M)">M</button><button data-acao="notas" title="notas (N)">N</button><button data-acao="origem" title="origem dos números (?)">?</button></nav>
<div id="notas" class="vazio" role="note"></div>
<div id="origem"></div>
<div id="mapa"><h2>{cfg['mapa']}<small>clique num slide · Esc fecha</small></h2><div class="grade"></div></div>
</div>
<script type="application/json" id="dados">{json.dumps(D, ensure_ascii=False, separators=(',', ':'))}</script>
<script>{S.three_classico()}</script>
<script>{S.addons_classico()}</script>
<script>{js}
window.DECK = VZ.Deck(CENAS);</script>
</body></html>"""
    saida = PALCO / "saida" / cfg["saida"]
    v1 = saida.with_name("_v1_" + cfg["saida"])
    if saida.exists() and not v1.exists():
        shutil.copy2(saida, v1); print("guardado:", v1.name)
    saida.write_text(html, encoding="utf-8")
    import hashlib, datetime
    reg = AQUI / "build_decks.json"; bj = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {}
    bj[chave] = {"arquivo": saida.name, "sha1": hashlib.sha1(saida.read_bytes()).hexdigest()[:12], "bytes": saida.stat().st_size,
                 "motor": "estilo/deck/montar_deck.py (Papel e Palco)", "em": datetime.datetime.now().isoformat(timespec="seconds")}
    reg.write_text(json.dumps(bj, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{saida.name}: {saida.stat().st_size / 1e6:.2f} MB · {len(cfg['slides'])} slides · sha1 {bj[chave]['sha1']}")


if __name__ == "__main__":
    alvo = (sys.argv[1:] or ["todos"])[0]
    for k in (DECKS if alvo == "todos" else [alvo]):
        montar(k)
