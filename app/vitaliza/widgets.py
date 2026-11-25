"""Widgets do app (anywidget): o que precisa de interação no navegador, sem ida ao servidor por quadro.

- `Pelotao`: a carteira em 5 passos (aba 1). Slot do widget 3D do palco (`palco.py`).
- `Corte`: slider do corte do cupom com matriz de confusão viva (aba 3).
O Python manda os dados uma vez; o JavaScript (js/*.js) só lê os vetores e a grade já calculados.
"""
from pathlib import Path

import anywidget
import traitlets

from vitaliza import glossario
from vitaliza.dados import DATA, estado_pelotao
from vitaliza.formatos import brl, dec, num, pct

JS = Path(__file__).parent / "js"


class Pelotao(anywidget.AnyWidget):
    """Painel 2D animado: os 14.753 assinantes trocam de bloco conforme a regra é aplicada (um passo = uma frase de prova)."""
    _esm = JS / "pelotao.js"
    _css = JS / "pelotao.css"
    dados = traitlets.Dict().tag(sync=True)
    textos = traitlets.Dict().tag(sync=True)
    passo = traitlets.Unicode("silencio").tag(sync=True)
    autoplay = traitlets.Bool(False).tag(sync=True)


class Palco3D(anywidget.AnyWidget):
    """Casca do widget 3D `widget_carteira.mjs` do palco: mesmo contrato de dados do `Pelotao` (dados, textos, passo)."""
    _css = JS / "pelotao.css"
    dados = traitlets.Dict().tag(sync=True)
    textos = traitlets.Dict().tag(sync=True)
    passo = traitlets.Unicode("silencio").tag(sync=True)
    autoplay = traitlets.Bool(False).tag(sync=True)


class Clientes(anywidget.AnyWidget):
    """Seletor de cliente em pt-BR: os clientes-fio em destaque e, em "Outro cliente", busca e lista paginada (`js/clientes.js`)."""
    _esm = JS / "clientes.js"
    _css = JS / "clientes.css"
    dados = traitlets.Dict().tag(sync=True)
    selecionado = traitlets.Unicode("").tag(sync=True)
    outro = traitlets.Bool(False).tag(sync=True)


def clientes(D, n_linhas: int = 3500) -> Clientes:
    """Seletor com os clientes-fio e até `n_linhas` clientes (todos com mensagem pré-gerada primeiro, depois os de maior risco)."""
    from vitaliza.componentes import CANAL_ROT
    papeis = {"cupom": "recebe o cupom", "só desafio": "só o desafio", "silêncio": "fica em silêncio"}
    fio = [{"id": f["user_id"], "rotulo": f'C{i + 1} · {papeis.get(f["papel"], f["papel"])}', "sub": f["persona"].lower()} for i, f in enumerate(D.FIO)]
    c = D.CART.assign(tem_msg=D.CART["user_id"].isin(set(D.MSG)))
    c = c.sort_values(["tem_msg", "p_churn"], ascending=[False, False]).head(n_linhas)
    linhas = [[r.user_id, r.segmento_nome, r.persona, CANAL_ROT.get(r.canal, r.canal), str(r.oferta).replace("nenhuma", "—"), r.acao,
               None if r.p_churn != r.p_churn else round(float(r.p_churn), 2), int(r.tem_msg)] for r in c.itertuples()]
    return Clientes(dados={"fio": fio, "linhas": linhas}, selecionado=D.FIO[0]["user_id"])


class Corte(anywidget.AnyWidget):
    """Slider do corte do cupom: precisão, recall, % acima, matriz (pessoas e R$) e lucro, tudo no navegador."""
    _esm = JS / "corte.js"
    _css = JS / "corte.css"
    dados = traitlets.Dict().tag(sync=True)
    corte = traitlets.Float(0.3).tag(sync=True)


def contagens(R) -> dict:
    """Todas as contagens que a aba 1 e o pelotão mostram, numa só fonte (results.json): o mesmo número nos passos, na legenda e nos cartões."""
    res = R["politica_v2"]["carteira"]["resumo"]
    ff = R["politica_v2"]["quem_fica_de_fora"]
    cup = R["threshold"]["cupom"]
    e1 = res["e1"]["E1-A"] + res["e1"]["E1-B"]
    return {
        "n": res["n"], "cobertura": sum(res["cobertura"].values()), "r4": res["e4"]["E4-e-mail"], "contatados": res["contatados"],
        "e1": e1, "e1_a": res["e1"]["E1-A"], "e1_b": res["e1"]["E1-B"],
        "pct_e1_mensal": cup.get("pct_P1_operado", cup["percentil_operacao_P1"]),
        "wa": res["e2"]["E2-WhatsApp"], "cs": res["e3"]["E3-ligação"], "ctrl_testes": res["e2"]["E2-controle"] + res["e3"]["E3-controle"],
        "testes": res["e2"]["E2-WhatsApp"] + res["e2"]["E2-controle"] + res["e3"]["E3-ligação"] + res["e3"]["E3-controle"],
        "teto_wa": res["teto_whatsapp"], "teto_cs": res["teto_cs"], "silencio": ff["nao_perturbe_P2_parado"], "holdout": res["holdout"],
        "r_parado": ff["R_parado_deixar_ir"], "r_ctrl": ff["R_controle_E4"], "p1_parado": ff["P1_parado"], "abaixo": ff["abaixo_p_star_cobertura"],
        "pct_contatados": res["contatados_pct_ativos"]}


def textos_pelotao(D) -> dict:
    """Textos dos 5 passos, com os números lidos do results.json (nada digitado) e em linguagem de não técnico."""
    R = D.R
    th, k = R["threshold"], contagens(R)
    t_star = th["cupom"]["t_operacional"]
    t_ = glossario.termo
    return {
        "passos": [
            {"id": "score", "curto": "Um score", "titulo": "Cada assinante tem um score de risco; o score ordena a carteira.",
             "texto": f"Os {num(k['n'])} assinantes aparecem do maior risco (esquerda) ao menor. Quanto mais coral, maior a "
                      "chance de sair em 60 dias. É só um número por pessoa: o que fazer com ele vem a seguir."},
            {"id": "cobertura", "curto": "Cobertura", "titulo": f"Corte 1 · cobertura: {num(k['cobertura'])} recebem o desafio por e-mail e push.",
             "texto": f"Errar o desafio custa centavos, então o {t_('p*_cob')} é baixo (score a partir de {dec(th['cobertura']['p_star_P1'], 3)} no mensal): "
                      f"fica de fora só quem a regra protege ou mede. Mais {num(k['r4'])} assinantes com a renovação desligada recebem um e-mail de religamento ({t_('E4')}); "
                      f"no total, {pct(k['pct_contatados'], 0)} da base é contatada no ciclo."},
            {"id": "cupom", "curto": "Cupom", "titulo": f"Corte 2 · cupom: só quem tem score a partir de {dec(t_star)} entra no teste do cupom.",
             "texto": f"São {num(k['e1'])} clientes do mensal ({pct(k['pct_e1_mensal'], 1)} dos mensais contatados), sorteados 50/50: {num(k['e1_a'])} ficam no desafio e "
                      f"{num(k['e1_b'])} recebem o cupom de 30%. Cada cupom desperdiçado custa mais, por isso o corte é alto."},
            {"id": "testes", "curto": "Testes de canal", "titulo": f"Corte 3 · canais escassos: {num(k['testes'])} clientes entram nos testes de WhatsApp e ligação.",
             "texto": f"Teto de {num(k['teto_wa'])} WhatsApp e {num(k['teto_cs'])} ligações do time por mês: {num(k['wa'])} recebem WhatsApp, {num(k['cs'])} recebem ligação e "
                      f"{num(k['ctrl_testes'])} ficam de controle. Os {num(k['e1'])} do cupom também estão aqui: os testes são sorteados dentro do teste do cupom."},
            {"id": "silencio", "curto": "Quem fica quieto", "titulo": "Quem recebe o quê: cada assinante tem uma decisão, e alguns ficam em silêncio de propósito.",
             "texto": f"{num(k['silencio'])} anuais parados não recebem nada (qualquer mensagem aumentou o desligamento); {num(k['holdout'])} formam o {t_('holdout')}. "
                      f"Sem contato também ficam {num(k['r_parado'])} com renovação desligada e parados, {num(k['r_ctrl'])} de controle do teste de religamento, "
                      f"{num(k['p1_parado'])} mensais parados ({t_('decisão 30')}) e {num(k['abaixo'])} abaixo do {t_('p*_cob')}."},
        ],
        "grupos": {"todos": "carteira de 30/09", "contato": "desafio por e-mail e push", "fora": "sem contato", "e1": "teste do cupom",
                   "teste": "testes de WhatsApp e ligação", "padrao": "desafio padrão", "r4": "e-mail de religamento (teste E4)", "holdout": "grupo de comparação (holdout)",
                   "silencio": "silêncio (anual parado)", "rc": "controle do teste de religamento", "r": "renovação desligada e parada",
                   "pnc": "mensais parados (regra do parado)", "nao": "abaixo do corte de cobertura"},
        # régua do score no chão do 3D: os dois cortes marcados (SISTEMA §3.5), lidos das mesmas chaves das frases
        "regua": {"cob": th["cobertura"]["p_star_P1"], "cob_txt": dec(th["cobertura"]["p_star_P1"], 3), "cup": t_star, "cup_txt": dec(t_star)},
        "grupos_por_passo": {"testes": {"teste": "testes de WhatsApp e ligação (inclui os do cupom)"},
                             "silencio": {"teste": f"testes de canal (os {num(k['e1'])} do cupom estão no bloco amarelo)"}},
    }


def pelotao(D, autoplay=False) -> anywidget.AnyWidget:
    """Painel da aba 1: usa o widget 3D do palco se `data/widget_carteira.mjs` existir; senão o 2D animado."""
    from vitaliza import palco
    textos = textos_pelotao(D)  # a régua 3D e o painel 2D usam os mesmos grupos exclusivos e os mesmos rótulos
    return palco.carteira(D, Pelotao, Palco3D, autoplay=autoplay, dados=estado_pelotao(D.CART), textos=textos)


def corte(D) -> Corte:
    """Slider da aba 3, com a grade, a faixa e as notas lidas dos resultados."""
    th, G = D.R["threshold"], D.GRADE
    cup = th["cupom"]
    pontos = [{"nome": "cobertura", "precisao": r["precisao"], "recall": r["recall"]} for r in th["tabela_cortes"] if r["corte"].startswith("Cobertura (p")]
    pontos += [{"nome": "top 10%", "precisao": r["precisao"], "recall": r["recall"], "lado": "esq"} for r in th["tabela_cortes"] if r["corte"].startswith("Só o topo")]
    pontos += [{"nome": f"t* {dec(cup['t_operacional'])}", "precisao": r["precisao"], "recall": r["recall"]}
               for r in th["tabela_cortes"] if r["camada"] == "cupom" and abs(r["score_min"] - cup["t_operacional"]) < 1e-9]
    t = {
        "rotulo_corte": "Cupom só para quem tem score ≥", "atalho_tstar": f"corte da fórmula ({dec(cup['t_operacional'])})",
        "atalho_lo": f"início da faixa ({dec(cup['faixa']['lo'])})", "atalho_hi": f"fim da faixa ({dec(cup['faixa']['hi'])})",
        "atalho_todos": f"corte mínimo ({dec(G['linhas'][0]['t'])})",
        "k_precisao": "Precisão · dobra 01/08", "k_precisao_sub": "ponto de equilíbrio {be} · média das 3 dobras em {t}: {m}", "k_recall": "Recall", "k_recall_sub": "de {n} que sairiam",
        "k_clientes": "Clientes com cupom", "k_clientes_sub": "{a} dos mensais contatados · {b} da base",
        "k_lucro": "Lucro esperado", "k_lucro_sub": "no pico: {max}",
        "frase_a": "De cada 100 cupons, {acertos} vão a quem sairia (cada acerto rende {vp} a mais que o desafio) e {erros} queimam {fp} de resgate em quem ficaria.",
        "frase_b": "{escapam} de quem sairia fica sem cupom (continua com o desafio).",
        "lado_baixo": "Corte baixo demais: o cupom vira regra de desperdício e a precisão cai perto do ponto de equilíbrio.",
        "lado_alto": "Corte conservador: sobra ganho na mesa porque o cupom chega a poucos.",
        "lado_dentro": "Dentro da faixa: lucro de pelo menos 90% do máximo. Aqui o trade-off está equilibrado.",
        "mat_titulo": "Matriz de confusão do cupom", "mat_pessoas": "pessoas", "mat_brl": "R$",
        "col_cupom": "recebe cupom", "col_desafio": "só o desafio", "lin_sairia": "sairia", "lin_ficaria": "ficaria",
        "vp": "sairia e recebeu o cupom", "fn": "sairia e ficou só com o desafio", "fp": "ficaria e recebeu o cupom", "vn": "ficaria e ficou só com o desafio",
        "nota_pessoas": "Dobra 01/08 (controle) reescalada para {n} clientes do mensal. A área de cada bloco é proporcional ao número de pessoas.",
        "nota_brl": "Soma das quatro células: {l}, o lucro do mensal neste ciclo contra não fazer nada. Área proporcional ao valor; negativo = custo do contato (e-mail, fadiga ou resgate).",
        "graf_pr": "Precisão × recall: cada corte é um ponto da curva", "graf_lucro": "Lucro esperado do cupom por corte",
        "eixo_recall": "recall (quem sairia e foi coberto)", "eixo_precisao": "precisão", "break_even": "ponto de equilíbrio",
        "eixo_corte": "corte do cupom (score mínimo)", "eixo_lucro": "lucro esperado (R$ mil)",
    }
    pc = D.R["validacao"].get("precisao_cupom") or {}
    t["k_precisao_sub"] = t["k_precisao_sub"].replace("{t}", dec(cup["t_operacional"])).replace("{m}", pct(pc["manchete"], 1)) if pc.get("manchete") else "ponto de equilíbrio {be}"
    dados = {"grade": G["linhas"], "t_star": cup["t_operacional"], "faixa": cup["faixa"], "pico": cup["t_argmax_curva"],
             "break_even": cup["precisao_break_even"], "valores": G["valor_por_cliente_brl"], "texto_valores": G["valores_do_texto_brl"], "pontos": pontos,
             "lucro_max": cup["lucro_maximo_brl"], "t_min": G["linhas"][0]["t"], "t_max": G["linhas"][-1]["t"],
             "n_p1": G["n_p1_operados"], "textos": t}
    return Corte(dados=dados, corte=cup["t_operacional"])
