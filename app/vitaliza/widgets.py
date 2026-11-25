"""Widgets do app (anywidget): o que precisa de interação no navegador, sem ida ao servidor por quadro.

- `Pelotao`: a carteira em 5 passos (aba 1). Slot do widget 3D do palco (`palco.py`).
- `Corte`: slider do corte do cupom com matriz de confusão viva (aba 3).
O Python manda os dados uma vez; o JavaScript (js/*.js) só lê os vetores e a grade já calculados.
"""
from pathlib import Path

import anywidget
import traitlets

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


class Corte(anywidget.AnyWidget):
    """Slider do corte do cupom: precisão, recall, % acima, matriz (pessoas e R$) e lucro, tudo no navegador."""
    _esm = JS / "corte.js"
    _css = JS / "corte.css"
    dados = traitlets.Dict().tag(sync=True)
    corte = traitlets.Float(0.3).tag(sync=True)


def textos_pelotao(D) -> dict:
    """Textos dos 5 passos, com os números lidos do results.json (nada digitado)."""
    res = D.R["politica_v2"]["carteira"]["resumo"]
    th = D.R["threshold"]
    ff = D.R["politica_v2"]["quem_fica_de_fora"]
    t_star, n_cup = th["cupom"]["t_operacional"], res["e1"]["E1-A"] + res["e1"]["E1-B"]
    n_cob = sum(res["cobertura"].values())
    n_r4 = res["e4"]["E4-e-mail"]
    return {
        "passos": [
            {"id": "score", "curto": "Um score", "titulo": "Cada assinante tem um score de risco; o score ordena a carteira.",
             "texto": f"Os {num(res['n'])} assinantes aparecem do maior risco (esquerda) ao menor. Quanto mais coral, maior a "
                      "chance de sair em 60 dias. É só um número por pessoa: o que fazer com ele vem a seguir."},
            {"id": "cobertura", "curto": "Cobertura", "titulo": f"Corte 1 · cobertura: {num(n_cob)} recebem o desafio por e-mail e push.",
             "texto": f"Errar o desafio custa centavos, então o corte é baixo (score ≥ {dec(th['cobertura']['p_star_P1'], 3)} no mensal): "
                      f"fica de fora só quem a regra protege ou mede. Com os {num(n_r4)} e-mails de religamento do teste E4 (renovação desligada), {pct(res['contatados_pct_ativos'], 0)} da base é contatada no ciclo."},
            {"id": "cupom", "curto": "Cupom", "titulo": f"Corte 2 · cupom: só quem tem score ≥ {dec(t_star)} entra no teste do cupom.",
             "texto": f"São {num(n_cup)} clientes do mensal ({pct(th['cupom']['percentil_operacao_P1'], 1)} do mensal), sorteados 50/50 entre desafio ({num(res['e1']['E1-A'])}) "
                      f"e cupom de 30% ({num(res['e1']['E1-B'])}). Cada cupom desperdiçado custa mais, por isso o corte é alto."},
            {"id": "testes", "curto": "Testes de canal", "titulo": "Corte 3 · canais escassos: os maiores scores viram testes de WhatsApp e ligação.",
             "texto": f"Teto de {num(res['teto_whatsapp'])} WhatsApp e {num(res['teto_cs'])} ligações do time por mês: os melhores scores "
                      f"entram num teste 50/50 ({num(res['e2']['E2-WhatsApp'])} recebem WhatsApp, {num(res['e3']['E3-ligação'])} ligação), com controle."},
            {"id": "silencio", "curto": "Quem fica quieto", "titulo": "Quem recebe o quê: cada assinante tem uma decisão, e alguns ficam em silêncio de propósito.",
             "texto": f"{num(ff['nao_perturbe_P2_parado'])} anuais parados não são contatados (qualquer mensagem aumentou o desligamento), "
                      f"{num(res['holdout'])} formam o holdout que mede a política e {num(res['deixar_ir_R'])} com renovação desligada e parados ficam sem contato."},
        ],
        "grupos": {"todos": "carteira de 30/09", "contato": "desafio por e-mail e push", "fora": "sem contato", "e1": "teste do cupom (≥ t*)",
                   "teste": "testes WhatsApp e ligação", "padrao": "desafio padrão", "r4": "e-mail de religamento (teste E4)", "holdout": "holdout (mede a política)",
                   "silencio": "silêncio (não perturbe)", "r": "renovação desligada e parada", "nao": "abaixo do break-even"},
    }


def pelotao(D, autoplay=False) -> anywidget.AnyWidget:
    """Painel da aba 1: usa o widget 3D do palco se `data/widget_carteira.mjs` existir; senão o 2D animado."""
    from vitaliza import palco
    return palco.carteira(D, Pelotao, Palco3D, autoplay=autoplay, dados=estado_pelotao(D.CART), textos=textos_pelotao(D))


def corte(D) -> Corte:
    """Slider da aba 3, com a grade, a faixa e as notas lidas dos resultados."""
    th, G = D.R["threshold"], D.GRADE
    cup = th["cupom"]
    pontos = [{"nome": "cobertura", "precisao": r["precisao"], "recall": r["recall"]} for r in th["tabela_cortes"] if r["corte"].startswith("Cobertura (p")]
    pontos += [{"nome": "top 10%", "precisao": r["precisao"], "recall": r["recall"]} for r in th["tabela_cortes"] if r["corte"].startswith("Só o topo")]
    pontos += [{"nome": f"t* {dec(cup['t_operacional'])}", "precisao": r["precisao"], "recall": r["recall"]}
               for r in th["tabela_cortes"] if r["camada"] == "cupom" and abs(r["score_min"] - cup["t_operacional"]) < 1e-9]
    t = {
        "rotulo_corte": "Cupom só para quem tem score ≥", "atalho_tstar": f"t* da fórmula ({dec(cup['t_operacional'])})",
        "atalho_lo": f"início da faixa ({dec(cup['faixa']['lo'])})", "atalho_hi": f"fim da faixa ({dec(cup['faixa']['hi'])})",
        "atalho_todos": f"corte mínimo ({dec(G['linhas'][0]['t'])})",
        "k_precisao": "Precisão", "k_precisao_sub": "break-even {be}", "k_recall": "Recall", "k_recall_sub": "de {n} que sairiam",
        "k_clientes": "Clientes com cupom", "k_clientes_sub": "{a} do mensal · {b} dos ativos",
        "k_lucro": "Lucro esperado", "k_lucro_sub": "no pico: {max}",
        "frase_a": "De cada 100 cupons, {acertos} vão a quem sairia (cada acerto rende {vp} a mais que o desafio) e {erros} queimam {fp} de resgate em quem ficaria.",
        "frase_b": "{escapam} de quem sairia fica sem cupom (continua com o desafio).",
        "lado_baixo": "Corte baixo demais: o cupom vira regra de desperdício e a precisão cai perto do break-even.",
        "lado_alto": "Corte conservador: sobra ganho na mesa porque o cupom chega a poucos.",
        "lado_dentro": "Dentro da faixa: lucro de pelo menos 90% do máximo. Aqui o trade-off está equilibrado.",
        "mat_titulo": "Matriz de confusão do cupom", "mat_pessoas": "pessoas", "mat_brl": "R$",
        "col_cupom": "recebe cupom", "col_desafio": "só o desafio", "lin_sairia": "sairia", "lin_ficaria": "ficaria",
        "vp": "acertou o cupom", "fn": "sairia e ficou sem cupom", "fp": "cupom queimado", "vn": "resgate poupado",
        "nota_pessoas": "Dobra de 31/07 reescalada para {n} clientes do mensal. A área de cada bloco é proporcional ao número de pessoas.",
        "nota_brl": "Soma das quatro células: {l}, o lucro do mensal neste ciclo contra não fazer nada. Área proporcional ao valor em R$.",
        "graf_pr": "Precisão × recall: cada corte é um ponto da curva", "graf_lucro": "Lucro esperado do cupom por corte",
        "eixo_recall": "recall (quem sairia e foi coberto)", "eixo_precisao": "precisão", "break_even": "break-even",
        "eixo_corte": "corte do cupom (score mínimo)", "eixo_lucro": "lucro esperado (R$)",
    }
    dados = {"grade": G["linhas"], "t_star": cup["t_operacional"], "faixa": cup["faixa"], "pico": cup["t_argmax_curva"],
             "break_even": cup["precisao_break_even"], "valores": G["valor_por_cliente_brl"], "texto_valores": G["valores_do_texto_brl"], "pontos": pontos,
             "lucro_max": cup["lucro_maximo_brl"], "t_min": G["linhas"][0]["t"], "t_max": G["linhas"][-1]["t"],
             "n_p1": G["n_p1_operados"], "textos": t}
    return Corte(dados=dados, corte=cup["t_operacional"])
