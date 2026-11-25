"""Aba 1 · "Quem recebe o quê neste ciclo?": a carteira em um painel animado, os três cortes, o silêncio, o holdout e os tetos."""
import marimo as mo

from vitaliza.componentes import cartao, chip, fonte, grade_kpis, kpi, medidor, pergunta, tabela
from vitaliza.formatos import brl, brl_mil, dec, num, pct

_FILA = {"P1": "Mensal (P1)", "P2": "Anual treinando (P2)", "R": "Renovação desligada (R)", "deixar quieto": "Anual parado"}
_ACAO = {"contatar": ("Contatar", "ok"), "holdout": ("Holdout", ""), "não contatar": ("Fora do contato", "warn"),
         "deixar ir": ("Sem contato ativo", ""), "deixar quieto": ("Silêncio", "bad")}
_PORQUE = {
    "P1 | contatar": "desafio por e-mail e push; cupom para quem passa de t*",
    "P1 | holdout": "10% sem contato: é o grupo de comparação",
    "P1 | não contatar": "score abaixo do break-even da cobertura",
    "P2 | contatar": "desafio por e-mail e push (reduziu o desligamento em agosto)",
    "P2 | holdout": "10% sem contato: é o grupo de comparação",
    "P2 | não contatar": "score abaixo do break-even da cobertura",
    "R | deixar ir": "R parado: o contato não move; monitorado pelo holdout",
    "R | contatar": "R ativo: e-mail de religamento contra nada (teste E4, metade recebe)",
    "R | holdout": "10% sem contato: é o grupo de comparação",
    "deixar quieto | deixar quieto": "qualquer mensagem aumentou o desligamento: calar é o lucro",
    "deixar quieto | holdout": "silêncio medido dentro do holdout",
}


def vista(D, painel):
    """Aba inteira: pergunta, painel do pelotão (`painel`: widget 2D ou 3D), cortes, tetos e tabela de decisões."""
    R = D.R
    res = R["politica_v2"]["carteira"]["resumo"]
    th, ff = R["threshold"], R["politica_v2"]["quem_fica_de_fora"]
    cup, cob = th["cupom"], th["cobertura"]
    n_cup = res["e1"]["E1-A"] + res["e1"]["E1-B"]
    n_cob = sum(res["cobertura"].values())

    cortes = grade_kpis(
        kpi("Corte 1 · cobertura", num(n_cob),
            f'e-mail no dia 0 e 1 push para o mensal e o anual treinando, com score ≥ {dec(cob["p_star_P1"], 3)} no mensal: errar custa {brl(cob["custo_falso_positivo_brl"], 2)}. Com o religamento do R, {pct(res["contatados_pct_ativos"], 0)} da base é contatada', True),
        kpi("Corte 2 · cupom", num(n_cup),
            f'só o mensal com score ≥ {dec(cup["t_operacional"])} ({pct(cup["percentil_operacao_P1"], 1)} do mensal): {num(res["e1"]["E1-A"])} seguem no desafio e {num(res["e1"]["E1-B"])} recebem o cupom (50/50)'),
        kpi("Corte 3 · testes de canal", f'{num(res["e2"]["E2-WhatsApp"])} + {num(res["e3"]["E3-ligação"])}',
            f'WhatsApp e ligação do time nos maiores scores, contra controles de {num(res["e2"]["E2-controle"])} e {num(res["e3"]["E3-controle"])}; mais {num(res["e4"]["E4-e-mail"])} e-mails de religamento no R (E4)'),
        kpi("Silêncio", num(ff["nao_perturbe_P2_parado"]),
            f'anuais parados ficam sem mensagem (o contato aumentou o desligamento); mais {num(res["holdout"])} formam o holdout de 10%', tom="risco"),
    )
    medidores = ('<div class="vz-ms">'
                 + medidor("E-mail", res["emails"], 0, "um por contato; custo por envio nas premissas")
                 + medidor("Push", n_cob, 0, f'no máximo {res["push_max_por_cliente"]} por cliente por semana')
                 + medidor("WhatsApp", res["whatsapp"], res["teto_whatsapp"], "teto mensal do enunciado; só no teste")
                 + medidor("Ligação do time", res["cs"], res["teto_cs"], "capacidade do time por mês; só no teste")
                 + medidor("Orçamento do mês", res["custo_reservado_mes_brl"], res["orcamento_mes_brl"], "reserva em regime (metade da carteira por mês) com resgate de 100%", brl)
                 + "</div>")
    linhas = []
    for k, n in sorted(res["por_fila_acao"].items(), key=lambda kv: -kv[1]):
        fila, acao = [x.strip() for x in k.split("|")]
        rot, tom = _ACAO.get(acao, (acao, ""))
        linhas.append([_FILA.get(fila, fila), chip(rot, tom), f'<b>{num(n)}</b>', f'{pct(n / res["n"], 1)}', _PORQUE.get(k, "")])
    tab = tabela(["Público", "Decisão", "Clientes", "Da base", "Por quê"], linhas, ["", "", "num", "num", ""])
    regra = R["politica_v2"]["regra"]
    regras = "".join(f'<li><b>{t}</b> {regra[k]}</li>' for t, k in [("Cadência:", "cadencia"), ("Cobertura:", "cobertura"), ("Cupom:", "cupom"), ("Canais escassos:", "canais"), ("Renovação desligada:", "R"), ("Fora do contato:", "fora")])
    return mo.vstack([
        mo.Html(pergunta(1, "Quem recebe o quê neste ciclo?",
                         f'Um score por assinante e três cortes decidem {num(res["n"])} pessoas: quem recebe o desafio, quem entra no teste do cupom e quem fica em silêncio. '
                         'Aperte Reproduzir e veja os mesmos pontos trocarem de lugar a cada regra.')),
        painel,
        mo.Html(cortes
                + cartao("Tetos e orçamento do ciclo", medidores, "vz-bloco",
                         rotulo=f'{res["unidade"]} · reserva {pct(res["fracao_orcamento_reservada_mes"], 0)} do orçamento mensal; o orçamento é teto, não meta')
                + cartao("Cada público tem uma decisão e um motivo", tab, "vz-bloco", rotulo="Quem recebe o quê")
                + cartao("A regra em seis linhas", f'<ul class="vz-regras">{regras}</ul>', "vz-bloco", rotulo="Política v2")
                + fonte("Fonte: política v2 sobre o score de produção de 30/09 (notebook 17; chaves politica_v2.* e threshold.*). "
                        "Holdout = 10% permanente sem contato; E1, E2 e E3 são testes 50/50 com leitura aos 60 dias.")),
    ], gap=1.0)
