"""Gera premissas.json (raiz do repo): JSON único de premissas da S10, compartilhado com o Excel e o app.

Cada premissa traz valor (= cenário base), unidade, fonte e faixa pessimista / base / otimista.
- Fonte "enunciado, seção 03": valores do financeiro e do CRM da Vitaliza.
- Fonte "results.json: <seção>.<chave>": número medido nos notebooks (lido aqui, nunca digitado).
- Fonte "premissa [H]": hipótese sem dado que a sustente; a faixa mostra o quanto ela pode mudar a decisão.
"Pessimista" e "otimista" são do ponto de vista do lucro da regra π.

Uso: python tools/gerar_premissas.py
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
R = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
C, B, BASE, T = R["campanha"], R["backtest"], R["base"], R["torneio_risco"]
ENUN = "enunciado, seção 03"


def item(valor, unidade, fonte, pess=None, otim=None, nota=None):
    d = {"valor": valor, "unidade": unidade, "fonte": fonte,
         "faixa": {"pessimista": valor if pess is None else pess, "base": valor,
                   "otimista": valor if otim is None else otim}}
    if nota:
        d["nota"] = nota
    return d


def uplift(chave, nota):
    """Efeito absoluto da campanha (tratado − controle) com IC95% como faixa; negativo = menos saída."""
    e = C[chave]
    return {
        "valor": e["efeito"], "unidade": "fração (p.p./100), tratado − controle", "fonte": f"results.json: campanha.{chave}",
        "faixa": {"pessimista": e["ic_hi"], "base": e["efeito"], "otimista": e["ic_lo"]},
        "taxa_controle": e["p_c"], "n_t": e["n_t"], "n_c": int(e["n_c"]), "p": e["p"], "sig_holm": e.get("sig_holm"),
        "nota": nota,
    }


taxa_p1_2m = B["taxa_base"]["P1"]["taxa_controle_ipw"]
k_base = 1 - (1 - taxa_p1_2m) ** 0.5  # rótulo de 2 meses -> taxa mensal equivalente
clique = C["taxa_clique_cupom"]
_n_cupom = C["n_por_grupo"]["cupom"]
clique_ic_hi = clique + 1.96 * (clique * (1 - clique) / _n_cupom) ** 0.5

P = {
    # ---------------- preço e receita
    "preco_mensal": item(39.90, "R$/mês", ENUN),
    "preco_anual": item(299.90, "R$/ano", ENUN),
    "taxa_canal_app_store": item(0.15, "fração da cobrança", ENUN),
    "taxa_canal_google_play": item(0.15, "fração da cobrança", ENUN),
    "taxa_canal_web_cartao": item(0.035, "fração da cobrança", ENUN),
    "taxa_canal_web_pix": item(0.0099, "fração da cobrança", ENUN, nota="Pix Automático; mesmo valor da S5 (campaign.TAXA_CANAL)"),
    "mix_canal": {"valor": BASE["canal_pct"], "unidade": "fração dos ativos em 30/09",
                  "fonte": "results.json: base.canal_pct",
                  "nota": "usado só quando o canal do cliente não é conhecido"},
    "custo_servir_mes": item(4.20, "R$/assinante/mês", ENUN),
    "margem": {"valor": "receita líquida do canal − custo de servir", "unidade": "R$/mês",
               "fonte": ENUN,
               "nota": "mensal: 39,90 × (1 − taxa) − 4,20; anual: 299,90 × (1 − taxa) − 12 × 4,20 por ciclo"},
    "cac": item(118.0, "R$/assinante novo", ENUN, nota="referência; não entra no ganho da regra π"),
    # ---------------- custo por contato
    "custo_push": item(0.0, "R$/envio", ENUN, nota="custo desprezível; teto de 1 por semana por assinante"),
    "custo_email": item(0.01, "R$/envio", ENUN),
    "custo_whatsapp": item(0.40, "R$/mensagem", ENUN),
    "custo_cs": item(18.00, "R$/atendimento", ENUN),
    # ---------------- ofertas
    "custo_cupom_mensal": item(35.91, "R$ por resgate (30% × 3 meses)", ENUN),
    "custo_cupom_anual": item(25.00, "R$ por resgate (1 mês grátis)", ENUN),
    "custo_desafio": item(0.0, "R$", ENUN, nota="plano de treino ou conteúdo personalizado, sem custo direto"),
    "resgate_r": {
        "valor": clique, "unidade": "fração dos que recebem o cupom",
        "fonte": "premissa [H] ancorada em results.json: campanha.taxa_clique_cupom (clique observado; o resgate não "
                 "foi observado, campanha.cobrancas_com_desconto = 0)",
        "faixa": {"pessimista": 2 * clique, "base": clique, "otimista": clique},
        "limite_superior_ic_clique": clique_ic_hi,
        "nota": "pessimista = 2 × o clique [H] (mais prudente que o limite superior do IC95% do clique); otimista = base, "
                "porque só resgata quem clica [H]. r = 100% fica só no estresse de caixa (resgate_estresse_caixa). "
                "O r de break-even sai em results.json: politica.break_even",
    },
    "resgate_reserva_orcamento": item(1.0, "fração", "premissa [H]",
                                      nota="o braço cupom é dimensionado antes do sorteio como se todos resgatassem: "
                                           "o teto de R$ 40 mil nunca estoura, qualquer que seja o r"),
    "resgate_estresse_caixa": item(1.0, "fração", "premissa [H]",
                                   nota="estresse de reserva de caixa (todos resgatam); não é cenário de lucro"),
    "custo_cupom_liquido_taxa": {"valor": "nota", "unidade": "—", "fonte": ENUN + " [H]",
                                 "nota": "o desconto abate a cobrança bruta; como a loja/operadora fica com a taxa do "
                                         "canal, a perda econômica é 35,91 × (1 − taxa) (≈ R$ 30,52 na loja). Usamos "
                                         "R$ 35,91 cheio (enunciado), o que é conservador"},
    # ---------------- efeito (uplift) da campanha de 10/08, por estrato
    "uplift_mensal_desafio": uplift("mensal_desafio", "P1; significativo sem ajuste, n.s. após Holm (decisão 9); "
                                                       "desafio padrão no mensal é premissa [H] (decisão 29)"),
    "uplift_mensal_cupom": uplift("mensal_cupom", "P1; só no braço B do E1 (regra do cientista de dados, plano seção 6). "
                                                   "O uplift do braço B = cupom de agosto é premissa [H]: o E1 oferece "
                                                   "só o cupom, uma oferta por cliente"),
    "uplift_anual_ativo_desafio": uplift("anual_ligado_ativo_desafio", "P2 ativo; significativo após Holm (decisão 28)"),
    "uplift_anual_parado_qualquer": {
        **uplift("anual_ligado_parado_qualquer", "P2 parado: qualquer mensagem eleva o desligamento ('não perturbe'); "
                                                 "o estrato decide, o dano não escala com p (decisão 42)"),
        "faixa": {"pessimista": C["anual_ligado_parado_qualquer"]["ic_hi"],
                  "base": C["anual_ligado_parado_qualquer"]["efeito"],
                  "otimista": C["anual_ligado_parado_qualquer"]["ic_lo"]},
    },
    "uplift_cupom_menos_desafio_mensal": uplift("mensal_cupom_vs_desafio",
                                                "IC encosta em zero: a regra do cientista de dados dá cupom zero em prevenção"),
    "uplift_whatsapp_R": {
        "valor": 0.0, "unidade": "fração (religamento, tratado − controle)", "fonte": "premissa [H]",
        "faixa": {"pessimista": C["religamento_desligados_desafio"]["ic_lo"], "base": 0.0,
                  "otimista": C["religamento_desligados_desafio"]["ic_hi"]},
        "nota": "WhatsApp não foi testado: efeito zero no base (plano, risco 4). Faixa = IC do religamento por "
                "push/e-mail (results.json: campanha.religamento_desligados_desafio). Sinal positivo = mais religamento",
    },
    "modo_p": {"valor": "nivel", "alternativa": "absoluto", "unidade": "—", "fonte": "decisoes.md, decisão 42 [H]",
               "nota": "nivel: ganho = p × uplift relativo do estrato × valor − custo; alternativa 'absoluto': p só "
                       "ordena e o ganho usa o uplift absoluto do estrato. É uma alternativa de modelagem, não um "
                       "cenário pessimista"},
    # ---------------- valor no tempo
    "horizonte_meses": item(12, "meses", "plano elevado, seção 2 (ROI com horizonte de 12 meses)"),
    "persistencia_phi": item(0.5, "fração do efeito de 51 dias que vira retenção real", "premissa [H]", pess=0.25, otim=1.0,
                             nota="a janela da campanha tem 51 dias; parte do efeito pode ser churn adiado (plano, "
                                  "risco 4). Otimista = S5 (efeito persiste no horizonte)"),
    "churn_pos_retencao_k": item(k_base, "fração por mês (mensal retido)",
                                 "results.json: backtest.taxa_base.P1.taxa_controle_ipw (2 meses → mensal) [H]",
                                 pess=2 * k_base, otim=BASE["churn_medio_2025"],
                                 nota="retido sai depois na taxa do P1 controle; pessimista = o dobro [H]; otimista = "
                                      "churn médio de 2025 (results.json: base.churn_medio_2025). Não se aplica ao "
                                      "anual, que paga o ciclo inteiro"),
    "persistencia_phi_dano": item(1.0, "fração do dano de 51 dias que vira perda real", "premissa [H]", pess=0.5, otim=1.0,
                                  nota="φ próprio do dano 'não perturbe': o desligamento induzido só é desfeito pelo "
                                       "religamento (já descontado). Pessimista = metade [H] (menos dano evitado); "
                                       "não entra no lucro da π, que nunca contata o P2 parado"),
    "desconto_temporal": item(0.0, "taxa ao mês", "premissa [H]", pess=0.0, otim=0.0,
                              nota="valores de 12 meses sem desconto; com o horizonte curto, o efeito é pequeno"),
    "ondas_nao_aditivas": {"valor": "nota", "unidade": "—", "fonte": "premissa [H]",
                           "nota": "o lucro é de UMA onda de contato; ondas seguidas na mesma pessoa não somam "
                                   "uplift (a campanha mediu uma onda)"},
    "R_sem_plano_anual": {"valor": "anual", "unidade": "—", "fonte": "premissa [H] (results.json: base.publico_R_anual)",
                          "nota": "se a carteira não traz o plano, R é tratado como anual (92,5% do R)"},
    "religamento_anual": item(C["religamento_observado_anual_desligou_janela"], "fração dos anuais que desligaram",
                              "results.json: campanha.religamento_observado_anual_desligou_janela",
                              nota="o desligamento evitado vale um ciclo × (1 − religamento)"),
    # ---------------- tetos e orçamento
    "teto_whatsapp_mes": item(1500, "mensagens/mês", ENUN),
    "teto_cs_mes": item(300, "atendimentos/mês", ENUN),
    "teto_push_semana": item(1, "push/assinante/semana", ENUN),
    "orcamento_crm_mes": item(40000.0, "R$/mês (inclui descontos e IA)", ENUN),
    "genai_mes": item(500.0, "R$/mês", "plano elevado, seção 4 (linha conservadora no ROI, 1,25% do orçamento)"),
    # ---------------- desenho da política e dos testes
    "controle_permanente": item(0.10, "fração sorteada fora de todo contato", "plano elevado, seção 2 (2 experimentos)"),
    "fracao_braco_cupom_P1": item(0.20, "fração do P1 elegível (fora do holdout) no braço B do E1", "premissa [H]",
                                  nota="E1 em 80/20: B = só cupom, A = desafio. A fração é reduzida ANTES do sorteio "
                                       "se o braço não couber no orçamento com resgate_reserva_orcamento; o excedente "
                                       "por hash volta ao desafio"),
    "fracao_braco_whatsapp_R": item(0.50, "fração do R (fora do holdout) no braço WhatsApp do E2", "plano elevado, "
                                    "seção 2 (E2) [H: 50/50]", nota="o resto do R fora do holdout é o controle do E2"),
    "custo_fadiga_contato": item(0.50, "R$ por contato", "premissa [H]", pess=2.00, otim=0.0,
                                 nota="custo de fadiga/opt-out de cada contato (canal perdido para ondas futuras, "
                                      "reclamação); sem medida no data room. Move o corte e o pico da curva"),
    "uplift_cs": {
        "valor": 0.0, "unidade": "fração (religamento, ligação − controle)", "fonte": "premissa [H]",
        "faixa": {"pessimista": C["religamento_desligados_desafio"]["ic_lo"], "base": 0.0,
                  "otimista": C["religamento_desligados_desafio"]["ic_hi"]},
        "nota": "a ligação do CS nunca foi testada: efeito zero no base; só entra no E3 (R), como custo do aprendizado. "
                "Faixa = IC do religamento por push/e-mail (results.json: campanha.religamento_desligados_desafio)"},
    "n_grupo_cs_E3": item(300, "clientes", "pedido do Felipe (02/11) e teto de CS do enunciado [H]",
                          nota="os 300 de maior valor de retenção do R fora do holdout, com renovação nos próximos "
                               "janela_renovacao_cs_dias; separados ANTES do sorteio do E2"),
    "janela_renovacao_cs_dias": item(60, "dias até a renovação", "pedido do Felipe (02/11) [H]"),
    "fracao_braco_cs_E3": item(0.50, "fração do grupo E3 que recebe a ligação", "premissa [H] escolhida pelo MDE "
                               "(notebook 14: 50/50 dentro dos 300 × controle do holdout)",
                               nota="o controle vem do próprio grupo: o holdout tem poucos clientes com o mesmo perfil (contagem no notebook 14)"),
    # ---------------- motores do torneio
    "cambio_brl_usd": item(T["cambio_brl_usd"], "R$/US$", "results.json: torneio_risco.cambio_brl_usd"),
    "custo_inferencia_dia_base": {
        "valor": {m: v["brl_por_dia_base"] for m, v in T["placar"].items()}, "unidade": "R$/dia (re-score diário de 14.753)",
        "fonte": "results.json: torneio_risco.placar.<motor>.brl_por_dia_base"},
    "dias_mes": item(30, "dias", "premissa [H]", nota="converte o custo diário de inferência em mensal"),
    "fracao_contato_escasso": item(1500 / BASE["ativos_30_09"], "fração da base", "enunciado (1.500 WhatsApp / "
                                   "results.json: base.ativos_30_09)",
                                   nota="capacidade de um canal escasso (≈ 1 em 10 pagantes): ponto em que a ordem da fila decide"),
}

CANAIS = ["app_store", "google_play", "web_cartao", "web_pix"]
P["preco_liquido_mensal"] = {
    "valor": {c: round(39.90 * (1 - P[f"taxa_canal_{c}"]["valor"]), 4) for c in CANAIS},
    "unidade": "R$/mês", "fonte": ENUN + " (conta: preço × (1 − taxa do canal))"}
P["preco_liquido_anual"] = {
    "valor": {c: round(299.90 * (1 - P[f"taxa_canal_{c}"]["valor"]), 4) for c in CANAIS},
    "unidade": "R$/ano", "fonte": ENUN + " (conta: preço × (1 − taxa do canal))"}

out = {
    "versao": 1, "data": "2026-11-02", "moeda": "BRL",
    "convencao": "valor = cenário base; faixa pessimista/otimista do ponto de vista do lucro da regra π",
    "gerado_por": "tools/gerar_premissas.py a partir de outputs/results.json e do enunciado",
    "premissas": P,
}
(REPO / "premissas.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("ok premissas.json", len(P), "premissas")
