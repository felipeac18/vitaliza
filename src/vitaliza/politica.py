"""Regra de decisão π da S10: quem contatar, com qual oferta, por qual canal, e quem deixar quieto.

Três camadas (plano elevado, seção 2; decisões 28–30 e 42):
1. **O estrato decide se contatar e qual oferta.**
   - P1 (mensal, renovação ligada) → desafio, padrão no mensal (decisão 29, [H]).
   - P2 ativo (anual ligado com atividade) → desafio (decisão 28).
   - P2 parado (zero atividade em todas as origens nos 2 meses antes do corte, decisão 30) → deixar quieto.
   - R (renovação desligada) → E3 (ligação do CS nos 300 de maior valor com renovação em 60 dias) e E2 (WhatsApp
     × controle, 50/50 por hash no restante); uplift zero no base.
   - Cupom só no braço B do E1 (80/20 por hash; regra do cientista de dados: IC de cupom − desafio encosta em zero).
   - Holdout permanente de 10% fora de todo contato.
2. **O risco ordena a fila.** Ganho esperado = p × uplift relativo do estrato × valor − custo (p em nível, [H],
   decisão 42); a alternativa (`modo_p = "absoluto"`) usa o uplift absoluto do estrato e p só ordena.
   O corte é o pico da curva de lucro esperado (contata enquanto o ganho marginal, já com o custo de fadiga [H],
   é > 0). Tetos de WhatsApp, CS, 1 push por semana e orçamento de R$ 40 mil (com a GenAI de R$ 500/mês) valem;
   quem se ajusta ao orçamento é só o braço cupom, por hash, antes do sorteio.
3. **A persona decide como falar:** só um campo de briefing, sem efeito no ganho.

Tudo aqui é função pura de (carteira, premissas): mesma entrada → mesma saída. Sorteios são por hash do user_id.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
PREMISSAS = REPO / "premissas.json"
CANAIS = ["app_store", "google_play", "web_cartao", "web_pix"]
CENARIOS = ["pessimista", "base", "otimista"]
CANAL_PADRAO = "e-mail"  # desafio por e-mail no dia 0 + 1 push de lembrete no dia 3 (custo de push + e-mail)
CANAIS_CONTATO = ["e-mail", "push", "whatsapp", "ligacao_cs", "nenhum"]
FILAS = ["P1", "P2", "R", "deixar quieto"]
PLANO_CONTATO = {
    "e-mail": "E-mail no dia 0 com {oferta}; push de lembrete no dia 3 (1 push/semana)",
    "whatsapp": "WhatsApp no dia 0 com {oferta} (teto de 1.500/mês)",
    "ligacao_cs": "Ligação do time de CS até o dia 7 (teto de 300/mês); e-mail de apoio se não atender",
}


def custo_canal(canal, c: dict) -> np.ndarray:
    """Custo em caixa por contato, das premissas (e-mail inclui o push de lembrete, de custo desprezível)."""
    tab = {"e-mail": c["custo_email"] + c["custo_push"], "push": c["custo_push"], "whatsapp": c["custo_whatsapp"],
           "ligacao_cs": c["custo_cs"], "nenhum": 0.0}
    return np.array([tab[k] for k in np.asarray(canal)], dtype=float)

BRIEFING_PERSONA = {  # tom da mensagem; não muda o ganho nem a oferta
    "Rotina firme": "Tom de parceria: reconhecer a constância e propor o próximo passo do desafio.",
    "Perdendo o ritmo": "Tom leve e sem cobrança: convite curto para voltar com uma meta pequena.",
    "Em pausa": "Tom acolhedor: retomar no ritmo da pessoa, sem pressa e sem citar ausência.",
    "Treina em companhia": "Tom social: desafio para fazer junto com amigos ou grupo.",
}
NUNCA_DIZER = "Nunca citar score, risco, saúde, renovação desligada ou 'você paga e não usa'."


# --------------------------------------------------------------------------------------------- premissas
def carregar_premissas(path: Path | str | None = None) -> dict:
    """Lê premissas.json (bloco 'premissas')."""
    return json.loads(Path(path or PREMISSAS).read_text(encoding="utf-8"))["premissas"]


def cenario(premissas: dict, nome: str = "base", **troca) -> dict:
    """Achata as premissas num cenário: {nome: valor}. `troca` sobrepõe valores (ex.: persistencia_phi=1.0,
    modo_p="absoluto") ou escolhe outro cenário para uma premissa (ex.: resgate_r="pessimista")."""
    if nome not in CENARIOS:
        raise ValueError(f"cenário desconhecido: {nome}")
    out = {}
    for k, v in premissas.items():
        out[k] = v["faixa"][nome] if "faixa" in v else v["valor"]
        if k.startswith("uplift_"):
            out[f"{k}__controle"] = v.get("taxa_controle")
    for k, v in troca.items():
        out[k] = premissas[k]["faixa"][v] if (isinstance(v, str) and v in CENARIOS and "faixa" in premissas[k]) else v
    return out


# --------------------------------------------------------------------------------------------- valor
def receita_liquida_mensal(plano, canal, c: dict) -> np.ndarray:
    """Receita líquida por mês (anual = anuidade líquida / 12). Canal ausente → média pelo mix de canais."""
    plano = pd.Series(plano).reset_index(drop=True)
    canal = pd.Series(canal).reset_index(drop=True)
    taxa = canal.map({k: c[f"taxa_canal_{k}"] for k in CANAIS})
    taxa_mix = sum(c["mix_canal"][k] * c[f"taxa_canal_{k}"] for k in CANAIS)
    taxa = taxa.astype(float).fillna(taxa_mix).to_numpy(float)
    bruto = np.where(plano.eq("anual"), c["preco_anual"] / 12, c["preco_mensal"])
    return bruto * (1 - taxa)


def valor_retencao(plano, receita_mes, c: dict) -> np.ndarray:
    """Valor em R$ de uma saída (P1) ou de um desligamento (P2/R) evitado, no horizonte (sem desconto temporal [H]).
    Mensal: φ × margem × Σ_{t<H} (1 − k)^t. Anual: φ × (1 − religamento) × margem de um ciclo (H = 12)."""
    plano = np.asarray(plano)
    margem = np.asarray(receita_mes, float) - c["custo_servir_mes"]
    H, k, phi = int(c["horizonte_meses"]), c["churn_pos_retencao_k"], c["persistencia_phi"]
    phi_a = c.get("persistencia_phi_anual", phi)  # φ próprio do anual (S10, decisão 102); ausente = mesmo φ (v1)
    meses_mensal = (1 - (1 - k) ** H) / k if k > 0 else H
    v_mensal = phi * margem * meses_mensal
    v_anual = phi_a * (1 - c["religamento_anual"]) * margem * min(H, 12)
    return np.where(plano == "anual", v_anual, v_mensal)


def valor_dano(valor_retencao_brl, c: dict) -> np.ndarray:
    """Valor de um desligamento induzido no P2 parado: o mesmo ciclo anual, com φ próprio do dano (φ_dano)."""
    phi = c.get("persistencia_phi_anual", c["persistencia_phi"])  # o dano é do anual parado
    v = np.asarray(valor_retencao_brl, float)
    return v / phi * c["persistencia_phi_dano"] if phi > 0 else np.zeros_like(v)


def uplift_relativo(c: dict, chave: str) -> float:
    """Redução relativa da saída no estrato (positivo = contato reduz a saída): −efeito / taxa do controle."""
    return -c[chave] / c[f"{chave}__controle"]


def ganho_contato(publico, parado, oferta, p, valor, c: dict, modo: str | None = None, canal=None) -> np.ndarray:
    """Ganho esperado em R$ de contatar cada cliente com a oferta/canal da π (inclui o custo de fadiga [H]).
    modo 'nivel': p × uplift relativo × valor; 'absoluto': uplift absoluto do estrato × valor (p só ordena).
    canal 'ligacao_cs' (só em R, E3): uplift_cs × valor − custo do CS."""
    if canal is not None:
        cs = np.asarray(canal) == "ligacao_cs"
        if cs.any():
            base = ganho_contato(publico, parado, oferta, p, valor, c, modo)
            g_cs = (c["uplift_cs"] * np.asarray(valor, float) - c["custo_cs"] - c.get("custo_fadiga_contato", 0.0))
            return np.where(cs, g_cs, base)
    modo = modo or c.get("modo_p", "nivel")
    publico, parado, oferta = map(np.asarray, (publico, parado, oferta))
    p = np.nan_to_num(np.asarray(p, float), nan=0.0)
    valor = np.asarray(valor, float)
    chave = np.select([(publico == "P1") & (oferta == "cupom"), publico == "P1", publico == "P2"],
                      ["uplift_mensal_cupom", "uplift_mensal_desafio", "uplift_anual_ativo_desafio"], "")
    efeito_abs = np.array([-c[k] if k else 0.0 for k in chave])
    efeito_rel = np.array([uplift_relativo(c, k) if k else 0.0 for k in chave])
    reducao = efeito_rel * p if modo == "nivel" else efeito_abs
    g = reducao * valor
    # P2 parado: o contato eleva o desligamento para todos do estrato (dano absoluto; não escala com p; φ_dano)
    dano = (publico == "P2") & parado.astype(bool)
    g = np.where(dano, -c["uplift_anual_parado_qualquer"] * valor_dano(valor, c), g)
    # R: religamento por WhatsApp (não testado; zero no base)
    g = np.where(publico == "R", c["uplift_whatsapp_R"] * valor, g)
    custo_canal = np.where(publico == "R", c["custo_whatsapp"], c["custo_push"] + c["custo_email"])
    custo_oferta = np.where(oferta == "cupom", c["resgate_r"] * np.where(publico == "P1", c["custo_cupom_mensal"],
                                                                        c["custo_cupom_anual"]), 0.0)
    return g - custo_canal - custo_oferta - c.get("custo_fadiga_contato", 0.0)


def break_even_cupom(c: dict, valor_p1: float | None = None) -> dict:
    """Break-even do cupom − desafio no mensal, com o MESMO valor de retenção da π (mix de canais se valor_p1 = None).
    Redução absoluta extra de saída (p.p./100) que paga o resgate, e o r em que o cupom de agosto empataria."""
    if valor_p1 is None:
        valor_p1 = float(valor_retencao(["mensal"], receita_liquida_mensal(["mensal"], [None], c), c)[0])
    dif_obs = -(c["uplift_mensal_cupom"] - c["uplift_mensal_desafio"])  # redução extra observada em agosto
    return {"valor_retencao_P1_brl": valor_p1,
            "reducao_extra_necessaria": c["resgate_r"] * c["custo_cupom_mensal"] / valor_p1,
            "reducao_extra_observada_agosto": dif_obs,
            "r_break_even": dif_obs * valor_p1 / c["custo_cupom_mensal"], "r_base": c["resgate_r"]}


# --------------------------------------------------------------------------------------------- sorteio
def sorteio(user_id, sal: str) -> np.ndarray:
    """Número em [0, 1) fixo por (user_id, sal): sorteio determinístico e auditável."""
    return np.array([int(hashlib.md5(f"{sal}|{u}".encode()).hexdigest()[:12], 16) / 16 ** 12 for u in user_id])


# --------------------------------------------------------------------------------------------- regra π
def preparar(carteira: pd.DataFrame, c: dict) -> pd.DataFrame:
    """Completa plano, receita mensal e valor de retenção. Contrato mínimo: user_id, publico, p_churn, persona,
    zero_treino_2m, dias_ate_renovacao, canal_cobranca; valor_mensal_brl (receita líquida/mês) e plano opcionais."""
    d = carteira.copy().reset_index(drop=True)
    if "plano" not in d:
        d["plano"] = np.where(d["publico"].eq("P1"), "mensal", "anual")  # R sem plano = anual [H] (premissas)
    rec = receita_liquida_mensal(d["plano"], d["canal_cobranca"], c)
    if "valor_mensal_brl" in d:
        rec = d["valor_mensal_brl"].astype(float).fillna(pd.Series(rec)).to_numpy()
    d["receita_mes_brl"] = rec
    d["valor_retencao_brl"] = valor_retencao(d["plano"], rec, c)
    d["parado"] = d["zero_treino_2m"].fillna(0).astype(bool)
    return d


def decidir(carteira: pd.DataFrame, c: dict, modo: str | None = None,
            teto_whatsapp: int | None = None, teto_cs: int | None = None, orcamento: float | None = None) -> pd.DataFrame:
    """Aplica a π e os 3 experimentos; devolve 1 linha por cliente: acao, oferta, canal, plano_contato,
    canal_alternativo, ganho_esperado_brl, motivo, fila, braco, experimento (+ apoio).

    Canais: e-mail (dia 0, com 1 push de lembrete no dia 3; sem teto), whatsapp (≤ 1.500/mês), ligacao_cs (≤ 300/mês).
    Ordem (todos os sorteios por hash do user_id, nunca por ganho):
    1. holdout permanente de 10% (fora de todo contato);
    2. política: P1 e P2 ativos com ganho do desafio > 0 (corte = pico) recebem o desafio por e-mail + 1 push;
       P2 parado fica quieto;
    3. E3: os n_grupo_cs_E3 R de maior valor com renovação em até janela_renovacao_cs_dias, separados ANTES do E2;
       ligação × controle 50/50 por hash dentro do grupo (teto de CS);
    4. E2: o restante do R fora do holdout, 50/50 por hash; WhatsApp respeita teto e saldo (excedente por hash);
    5. E1: P1 elegível fora do holdout, 80/20; a fração do braço B (só cupom) é reduzida ANTES do sorteio para caber
       no saldo, com o cupom reservado a resgate_reserva_orcamento; excedente realizado cortado por hash → desafio.
    Ninguém da política fica sem contato por orçamento: só o braço cupom se ajusta."""
    teto_whatsapp = int(c["teto_whatsapp_mes"] if teto_whatsapp is None else teto_whatsapp)
    teto_cs = int(c["teto_cs_mes"] if teto_cs is None else teto_cs)
    orcamento = float(c["orcamento_crm_mes"] if orcamento is None else orcamento)
    d = preparar(carteira, c)
    n = len(d)
    pub, parado = d["publico"].to_numpy(), d["parado"].to_numpy()
    p, V = d["p_churn"].to_numpy(), d["valor_retencao_brl"].to_numpy()
    g_des = ganho_contato(pub, parado, np.full(n, "desafio"), p, V, c, modo)  # em R: WhatsApp
    g_cup = ganho_contato(pub, parado, np.full(n, "cupom"), p, V, c, modo)
    g_cs = ganho_contato(pub, parado, np.full(n, "desafio"), p, V, c, modo, canal=np.full(n, "ligacao_cs"))
    caixa_padrao = float(custo_canal([CANAL_PADRAO], c)[0])
    extra_cupom = c["resgate_reserva_orcamento"] * c["custo_cupom_mensal"]

    u_hold, u_wa, u_cup, u_cs, u_ord = (sorteio(d["user_id"], s) for s in ("controle", "whatsapp", "cupom", "cs", "cs_ordem"))
    holdout = u_hold < c["controle_permanente"]
    p2_parado = (pub == "P2") & parado
    elegivel = np.isin(pub, ["P1", "P2"]) & ~parado & (g_des > 0)

    acao = np.full(n, "não contatar", dtype=object)
    oferta = np.full(n, "nenhuma", dtype=object)
    canal = np.full(n, "nenhum", dtype=object)
    alt_ = np.full(n, "nenhum", dtype=object)
    braco = np.full(n, "padrão", dtype=object)
    exper = np.full(n, "", dtype=object)
    motivo = np.full(n, "", dtype=object)

    # 1. holdout
    acao[holdout], braco[holdout], exper[holdout] = "holdout", "holdout", "holdout"
    motivo[holdout] = "holdout permanente de 10%: nenhum canal; mede o lucro incremental da π (sorteio por hash)"
    # 2. política
    m = p2_parado & ~holdout
    acao[m] = "deixar quieto"
    motivo[m] = "P2 parado: nenhum canal; qualquer mensagem eleva o desligamento (não perturbe)"
    m = np.isin(pub, ["P1", "P2"]) & ~parado & ~holdout & ~elegivel
    motivo[m] = "abaixo do corte: ganho esperado ≤ 0 (depois do pico); nenhum canal"
    m = elegivel & ~holdout
    acao[m], oferta[m], canal[m], alt_[m] = "contatar", "desafio", CANAL_PADRAO, "push"
    motivo[m & (pub == "P1")] = ("P1 mensal: desafio por e-mail + 1 push (decisão 29, [H]); WhatsApp e CS reservados "
                                 "aos testes em R")
    motivo[m & (pub == "P2")] = ("P2 ativo: desafio por e-mail + 1 push (decisão 28); WhatsApp e CS reservados aos "
                                 "testes em R")
    saldo = orcamento - c["genai_mes"] - caixa_padrao * m.sum()

    # 3. E3: grupo da ligação, separado antes do E2
    r_ok = (pub == "R") & ~holdout
    dias = d["dias_ate_renovacao"].to_numpy(float)
    cand = np.where(r_ok & (dias <= c["janela_renovacao_cs_dias"]))[0]
    grupo = cand[np.lexsort((u_ord[cand], -V[cand]))][: int(c["n_grupo_cs_E3"])]
    no_e3 = np.zeros(n, bool)
    no_e3[grupo] = True
    liga = no_e3 & (u_cs < c["fracao_braco_cs_E3"])
    m = no_e3 & ~liga
    acao[m], braco[m], exper[m] = "controle E3", "controle E3", "E3-controle"
    motivo[m] = "E3: controle do teste de ligação do CS (R de maior valor, renovação em até 60 dias; 50/50 por hash)"
    usados_cs = 0
    for i in np.where(liga)[0][np.argsort(u_cs[liga], kind="stable")]:
        braco[i] = "teste cs"
        if usados_cs >= teto_cs or c["custo_cs"] > saldo:
            exper[i], motivo[i] = "E3-excedente", "E3: excedente do teto de CS/orçamento (corte por hash)"
            continue
        usados_cs += 1
        saldo -= c["custo_cs"]
        acao[i], oferta[i], canal[i], alt_[i], exper[i] = "contatar", "desafio", "ligacao_cs", "whatsapp", "E3-ligação"
        motivo[i] = ("R de maior valor, renovação em até 60 dias: ligação do CS (E3, teste; uplift não medido); "
                     "WhatsApp como alternativa")

    # 4. E2: o restante do R
    r_e2 = r_ok & ~no_e3
    braco_wa = r_e2 & (u_wa < c["fracao_braco_whatsapp_R"])
    m = r_e2 & ~braco_wa
    acao[m], braco[m], exper[m] = "controle E2", "controle E2", "E2-controle"
    motivo[m] = "E2: controle do teste de WhatsApp no R; nenhum canal (sorteio 50/50 por hash)"
    usados = 0
    for i in np.where(braco_wa)[0][np.argsort(u_wa[braco_wa], kind="stable")]:
        braco[i] = "teste whatsapp"
        if usados >= teto_whatsapp or c["custo_whatsapp"] > saldo:
            exper[i], motivo[i] = "E2-excedente", "E2: excedente do teto de WhatsApp/orçamento (corte por hash)"
            continue
        usados += 1
        saldo -= c["custo_whatsapp"]
        acao[i], oferta[i], canal[i], alt_[i], exper[i] = "contatar", "desafio", "whatsapp", "e-mail", "E2-WhatsApp"
        motivo[i] = "R: WhatsApp no braço do E2 (teste; uplift não medido); e-mail como alternativa"

    # 5. E1
    e1 = elegivel & ~holdout & (pub == "P1")
    n_e1 = int(e1.sum())
    f_max = saldo / (n_e1 * extra_cupom) if (n_e1 and extra_cupom > 0) else 1.0
    f_eff = float(max(0.0, min(c["fracao_braco_cupom_P1"], f_max)))
    exper[e1] = "E1-A"
    braco_b = e1 & (u_cup < f_eff)
    for i in np.where(braco_b)[0][np.argsort(u_cup[braco_b], kind="stable")]:
        if extra_cupom > saldo:
            exper[i], motivo[i] = "E1-excedente", "E1: excedente do orçamento (corte por hash) volta ao desafio por e-mail"
            continue
        saldo -= extra_cupom
        oferta[i], braco[i], exper[i] = "cupom", "teste cupom", "E1-B"
        motivo[i] = "P1 mensal: cupom opt-in por e-mail + 1 push (E1, braço B, sorteio 80/20 por hash)"

    contata = acao == "contatar"
    nome_oferta = np.where(oferta == "cupom", "o cupom opt-in (30% por 3 meses)", "o desafio")
    plano = np.array([PLANO_CONTATO[k].format(oferta=o) if k in PLANO_CONTATO else "Sem contato"
                      for k, o in zip(canal, nome_oferta)], dtype=object)
    d["acao"], d["oferta"], d["canal"], d["braco"], d["experimento"], d["motivo"] = acao, oferta, canal, braco, exper, motivo
    d["plano_contato"], d["canal_alternativo"] = plano, alt_
    d["fila"] = np.where(p2_parado, "deixar quieto", d["publico"])
    d["elegivel_pi"] = elegivel
    d["n_push"] = np.where(contata & (canal == CANAL_PADRAO), 1, 0)
    d["ganho_se_contatar_brl"] = np.where(oferta == "cupom", g_cup, np.where(canal == "ligacao_cs", g_cs, g_des))
    d["ganho_esperado_brl"] = np.where(contata, d["ganho_se_contatar_brl"], 0.0)
    cc = custo_canal(canal, c)
    d["custo_brl"] = cc + np.where(oferta == "cupom", c["resgate_r"] * c["custo_cupom_mensal"], 0.0)
    d["custo_reservado_brl"] = cc + np.where(oferta == "cupom", extra_cupom, 0.0)
    d["fracao_e1_efetiva"] = f_eff
    ordem = np.lexsort((d["user_id"].to_numpy(), -d["ganho_se_contatar_brl"].to_numpy()))
    rank = np.empty(n)
    rank[ordem] = np.arange(1, n + 1)
    d["prioridade"] = np.where(contata, rank, np.nan)
    d["briefing"] = np.where(contata, d["persona"].map(BRIEFING_PERSONA).fillna("Tom da marca.") + " " + NUNCA_DIZER, "")
    assert (canal == "ligacao_cs").sum() <= teto_cs and (canal == "whatsapp").sum() <= teto_whatsapp
    assert set(canal) <= set(CANAIS_CONTATO)
    cols = ["user_id", "fila", "acao", "oferta", "canal", "plano_contato", "canal_alternativo", "ganho_esperado_brl",
            "motivo", "braco", "experimento", "publico", "persona", "p_churn", "parado", "elegivel_pi",
            "valor_retencao_brl", "ganho_se_contatar_brl", "custo_brl", "custo_reservado_brl", "n_push", "prioridade",
            "fracao_e1_efetiva", "briefing"]
    return d[cols]


def resumo(saida: pd.DataFrame, c: dict) -> dict:
    """Contagens por fila, ação, canal e experimento, uso dos tetos e do orçamento, lucro esperado (com a GenAI)."""
    ct = saida["acao"].eq("contatar")
    return {
        "n": int(len(saida)),
        "por_fila": saida.groupby("fila").size().to_dict(),
        "por_fila_acao": {f"{a} | {b}": int(n) for (a, b), n in saida.groupby(["fila", "acao"]).size().items()},
        "por_canal": saida[ct].groupby("canal").size().to_dict(),
        "por_braco_contatados": saida[ct].groupby("braco").size().to_dict(),
        "por_experimento": saida[saida.experimento.ne("")].groupby("experimento").size().to_dict(),
        "fracao_e1_efetiva": float(saida["fracao_e1_efetiva"].iloc[0]) if len(saida) else None,
        "contatados": int(ct.sum()),
        "email": int(saida["canal"].eq("e-mail").sum()),
        "push": int(saida["n_push"].sum()),
        "whatsapp": int(saida["canal"].eq("whatsapp").sum()), "teto_whatsapp": int(c["teto_whatsapp_mes"]),
        "cs": int(saida["canal"].eq("ligacao_cs").sum()), "teto_cs": int(c["teto_cs_mes"]),
        "push_max_por_cliente": int(saida["n_push"].max()) if len(saida) else 0,
        "teto_push_semana": int(c["teto_push_semana"]),
        "cupons": int(saida["oferta"].eq("cupom").sum()),
        "custo_esperado_brl": float(saida["custo_brl"].sum() + c["genai_mes"]),
        "custo_reservado_brl": float(saida["custo_reservado_brl"].sum() + c["genai_mes"]),
        "orcamento_brl": float(c["orcamento_crm_mes"]), "genai_brl": float(c["genai_mes"]),
        "lucro_esperado_brl": float(saida["ganho_esperado_brl"].sum() - c["genai_mes"]),
    }


def pnl(saida: pd.DataFrame, carteira: pd.DataFrame, c: dict, modo: str | None = None) -> dict:
    """P&L em dois blocos, com as decisões fixas e as premissas do cenário c.
    - Política: a π aplicada a todo elegível (P1 e P2 ativos com ganho > 0), com desafio, menos a GenAI.
    - Custo do aprendizado: E1 (cupom no lugar do desafio no braço B), E2 (WhatsApp no R), E3 (ligação do CS no R),
      sem uplift no base, e o custo de oportunidade do holdout (elegíveis que a π deixou de contatar).
    lucro_realizado = política − aprendizado = Σ ganho dos contatados − GenAI."""
    d = preparar(carteira, c).set_index("user_id").loc[saida["user_id"]].reset_index()
    pub, parado, p = d["publico"].to_numpy(), d["parado"].to_numpy(), d["p_churn"].to_numpy()
    V = d["valor_retencao_brl"].to_numpy()
    n = len(d)
    g_des = ganho_contato(pub, parado, np.full(n, "desafio"), p, V, c, modo)
    g_cup = ganho_contato(pub, parado, np.full(n, "cupom"), p, V, c, modo)
    g_cs = ganho_contato(pub, parado, np.full(n, "desafio"), p, V, c, modo, canal=np.full(n, "ligacao_cs"))
    el = saida["elegivel_pi"].to_numpy(bool)
    ct = saida["acao"].eq("contatar").to_numpy()
    b = saida["braco"].to_numpy()
    cn = saida["canal"].to_numpy()
    politica = float(g_des[el].sum() - c["genai_mes"])
    e1 = float((g_des - g_cup)[b == "teste cupom"].sum())
    e2 = float(-g_des[(b == "teste whatsapp") & ct].sum())
    e3 = float(-g_cs[(cn == "ligacao_cs") & ct].sum())
    hold = float(g_des[el & (b == "holdout")].sum())
    g_real = np.where(saida["oferta"].eq("cupom").to_numpy(), g_cup, np.where(cn == "ligacao_cs", g_cs, g_des))
    realizado = float(g_real[ct].sum() - c["genai_mes"])
    total = e1 + e2 + e3 + hold
    assert abs(realizado - (politica - total)) < 1e-6 * max(1.0, abs(realizado))
    return {"lucro_politica_brl": politica,
            "custo_aprendizado_brl": {"E1_cupom": e1, "E2_whatsapp": e2, "E3_ligacao_cs": e3,
                                      "holdout_oportunidade": hold, "total": total},
            "lucro_realizado_brl": realizado}


def reavaliar(saida: pd.DataFrame, carteira: pd.DataFrame, c: dict, modo: str | None = None) -> float:
    """Lucro esperado das MESMAS decisões sob outro cenário de premissas (= política − custo do aprendizado)."""
    return pnl(saida, carteira, c, modo)["lucro_realizado_brl"]


def estresse_caixa(saida: pd.DataFrame, c: dict) -> dict:
    """Estresse de reserva de caixa: todos os cupons resgatados (resgate_estresse_caixa). Não é cenário de lucro."""
    contato = float(custo_canal(saida["canal"], c).sum())
    cupom = float(saida["oferta"].eq("cupom").sum() * c["resgate_estresse_caixa"] * c["custo_cupom_mensal"])
    total = contato + cupom + c["genai_mes"]
    return {"contatos_brl": contato, "cupons_brl": cupom, "genai_brl": float(c["genai_mes"]), "caixa_total_brl": total,
            "orcamento_brl": float(c["orcamento_crm_mes"]), "folga_brl": float(c["orcamento_crm_mes"] - total)}


# --------------------------------------------------------------------------------------------- avaliação na arena
def valor_realizado(publico, parado, y, valor, c: dict) -> pd.DataFrame:
    """Lucro realizado (esperado dado o desfecho sem contato y) de contatar com o desafio por e-mail + 1 push, e os
    destinos de Siegel IMPLÍCITOS PELAS PREMISSAS (não observados por pessoa). Ativos: só quem sairia (y = 1) pode ser
    persuadido, na fração do uplift relativo (p em nível). P2 parado: quem ficaria (y = 0) passa a desligar com prob.
    efeito / (1 − taxa do controle), valendo o ciclo com φ_dano."""
    publico, parado = np.asarray(publico), np.asarray(parado).astype(bool)
    y, valor = np.asarray(y, float), np.asarray(valor, float)
    u = np.where(publico == "P1", uplift_relativo(c, "uplift_mensal_desafio"),
                 uplift_relativo(c, "uplift_anual_ativo_desafio"))
    h = c["uplift_anual_parado_qualquer"] / (1 - c["uplift_anual_parado_qualquer__controle"])
    np_ = (publico == "P2") & parado
    custo = c["custo_push"] + c["custo_email"] + c.get("custo_fadiga_contato", 0.0)
    lucro = np.where(np_, -(1 - y) * h * valor_dano(valor, c), y * u * valor) - custo
    return pd.DataFrame({
        "lucro": lucro,
        "persuadivel": np.where(np_, 0.0, y * u),
        "perdido": np.where(np_, y, y * (1 - u)),
        "garantido": np.where(np_, (1 - y) * (1 - h), 1 - y),
        "nao_perturbe": np.where(np_, (1 - y) * h, 0.0),
    })


def curva(ordem: np.ndarray, real: pd.DataFrame, w: np.ndarray) -> pd.DataFrame:
    """Lucro acumulado contatando na ordem dada; x = % da população (ponderada) contatada."""
    o = np.asarray(ordem)
    w = np.asarray(w, float)[o]
    r = real.iloc[o].reset_index(drop=True)
    out = pd.DataFrame({"frac": np.cumsum(w) / w.sum(), "lucro": np.cumsum(r["lucro"].to_numpy() * w)})
    for k in ["persuadivel", "perdido", "garantido", "nao_perturbe"]:
        out[k] = np.cumsum(r[k].to_numpy() * w)
    return out
