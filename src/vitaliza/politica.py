"""Regra de decisão π da S10: quem contatar, com qual oferta, por qual canal, e quem deixar quieto.

Três camadas (plano elevado, seção 2; decisões 28–30 e 42):
1. **O estrato decide se contatar e qual oferta.**
   - P1 (mensal, renovação ligada) → desafio, padrão no mensal (decisão 29, [H]).
   - P2 ativo (anual ligado com atividade) → desafio (decisão 28).
   - P2 parado (zero atividade em todas as origens nos 2 meses antes do corte, decisão 30) → deixar quieto.
   - R (renovação desligada) → braço de teste por WhatsApp (uplift não testado: zero no base).
   - Cupom só no braço de teste do P1 (regra do cientista de dados: IC de cupom − desafio encosta em zero).
   - Controle permanente de 10% fora de todo contato.
2. **O risco ordena a fila.** Ganho esperado = p × uplift relativo do estrato × valor − custo (p em nível, [H],
   decisão 42); a alternativa conservadora (`modo_p = "absoluto"`) usa o uplift absoluto do estrato e p só ordena.
   O corte é o pico da curva de lucro esperado (contata enquanto o ganho marginal é > 0); tetos de WhatsApp, CS,
   1 push por semana e orçamento de R$ 40 mil (com a GenAI de R$ 500/mês dentro) são respeitados.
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
CANAL_PADRAO = "push+e-mail"
FILAS = ["P1", "P2", "R", "deixar quieto"]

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
    """Achata as premissas num cenário: {nome: valor}. `troca` sobrepõe valores (ex.: persistencia_phi=1.0)
    ou escolhe outro cenário para uma premissa (ex.: resgate_r="pessimista")."""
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
    taxa = taxa.fillna(taxa_mix).to_numpy(float)
    bruto = np.where(plano.eq("anual"), c["preco_anual"] / 12, c["preco_mensal"])
    return bruto * (1 - taxa)


def valor_retencao(plano, receita_mes, c: dict) -> np.ndarray:
    """Valor em R$ de uma saída (P1) ou de um desligamento (P2) evitado, no horizonte.
    Mensal: φ × margem × Σ_{t<H} (1 − k)^t. Anual: φ × (1 − religamento) × margem de um ciclo (H = 12)."""
    plano = np.asarray(plano)
    margem = np.asarray(receita_mes, float) - c["custo_servir_mes"]
    H, k, phi = int(c["horizonte_meses"]), c["churn_pos_retencao_k"], c["persistencia_phi"]
    meses_mensal = (1 - (1 - k) ** H) / k if k > 0 else H
    v_mensal = phi * margem * meses_mensal
    v_anual = phi * (1 - c["religamento_anual"]) * margem * min(H, 12)
    return np.where(plano == "anual", v_anual, v_mensal)


def uplift_relativo(c: dict, chave: str) -> float:
    """Redução relativa da saída no estrato (positivo = contato reduz a saída): −efeito / taxa do controle."""
    return -c[chave] / c[f"{chave}__controle"]


def ganho_contato(publico, parado, oferta, p, valor, c: dict, modo: str | None = None) -> np.ndarray:
    """Ganho esperado em R$ de contatar cada cliente com a oferta/canal da π.
    modo 'nivel': p × uplift relativo × valor; 'absoluto': uplift absoluto do estrato × valor (p só ordena)."""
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
    # P2 parado: o contato eleva o desligamento para todos do estrato (dano absoluto; não escala com p)
    dano = (publico == "P2") & parado.astype(bool)
    g = np.where(dano, -c["uplift_anual_parado_qualquer"] * valor, g)
    # R: religamento por WhatsApp (não testado; zero no base)
    g = np.where(publico == "R", c["uplift_whatsapp_R"] * valor, g)
    custo_canal = np.where(publico == "R", c["custo_whatsapp"], c["custo_push"] + c["custo_email"])
    custo_oferta = np.where(oferta == "cupom", c["resgate_r"] * np.where(publico == "P1", c["custo_cupom_mensal"],
                                                                        c["custo_cupom_anual"]), 0.0)
    return g - custo_canal - custo_oferta


# --------------------------------------------------------------------------------------------- sorteio
def sorteio(user_id, sal: str) -> np.ndarray:
    """Número em [0, 1) fixo por (user_id, sal): sorteio determinístico e auditável."""
    return np.array([int(hashlib.md5(f"{sal}|{u}".encode()).hexdigest()[:12], 16) / 16 ** 12 for u in user_id])


# --------------------------------------------------------------------------------------------- regra π
def preparar(carteira: pd.DataFrame, c: dict) -> pd.DataFrame:
    """Completa plano, receita mensal e valor de retenção. Contrato mínimo: user_id, publico, p_churn, persona,
    zero_treino_2m, dias_ate_renovacao, canal_cobranca; valor_mensal_brl (receita líquida/mês) opcional."""
    d = carteira.copy().reset_index(drop=True)
    if "plano" not in d:
        d["plano"] = np.where(d["publico"].eq("P1"), "mensal", "anual")  # R sem plano: anual (92,5% de R) [H]
    rec = receita_liquida_mensal(d["plano"], d["canal_cobranca"], c)
    if "valor_mensal_brl" in d:
        rec = d["valor_mensal_brl"].astype(float).fillna(pd.Series(rec)).to_numpy()
    d["receita_mes_brl"] = rec
    d["valor_retencao_brl"] = valor_retencao(d["plano"], rec, c)
    d["parado"] = d["zero_treino_2m"].fillna(0).astype(bool)
    return d


def decidir(carteira: pd.DataFrame, c: dict, modo: str | None = None,
            teto_whatsapp: int | None = None, teto_cs: int | None = None, orcamento: float | None = None) -> pd.DataFrame:
    """Aplica a π e devolve 1 linha por cliente: acao, oferta, canal, ganho_esperado_brl, motivo, fila (+ apoio)."""
    teto_whatsapp = int(c["teto_whatsapp_mes"] if teto_whatsapp is None else teto_whatsapp)
    teto_cs = int(c["teto_cs_mes"] if teto_cs is None else teto_cs)
    orcamento = float(c["orcamento_crm_mes"] if orcamento is None else orcamento)
    d = preparar(carteira, c)

    controle = sorteio(d["user_id"], "controle") < c["controle_permanente"]
    braco_cupom = (d["publico"].eq("P1") & ~controle
                   & (sorteio(d["user_id"], "cupom") < c["fracao_braco_cupom_P1"]))
    d["fila"] = np.where(d["publico"].eq("P2") & d["parado"], "deixar quieto", d["publico"])
    d["braco"] = np.select([controle, braco_cupom, d["publico"].eq("R")],
                           ["controle", "teste cupom", "teste whatsapp"], "padrão")
    d["oferta_prevista"] = np.where(braco_cupom, "cupom", "desafio")
    d["canal_previsto"] = np.where(d["publico"].eq("R"), "whatsapp", CANAL_PADRAO)
    d["ganho_se_contatar_brl"] = ganho_contato(d["publico"], d["parado"], d["oferta_prevista"], d["p_churn"],
                                               d["valor_retencao_brl"], c, modo)
    custo_canal = np.where(d["canal_previsto"].eq("whatsapp"), c["custo_whatsapp"], c["custo_push"] + c["custo_email"])
    # reserva de orçamento: cupom como se todos resgatassem (r de reserva), para o teto nunca estourar
    reserva = custo_canal + np.where(braco_cupom, c["resgate_reserva_orcamento"] * c["custo_cupom_mensal"], 0.0)
    d["custo_reservado_brl"] = reserva

    acao = np.full(len(d), "", dtype=object)
    motivo = np.full(len(d), "", dtype=object)
    acao[controle] = "controle"
    motivo[controle] = "controle permanente de 10%: mede o efeito real da π"
    quieto = (d["fila"].eq("deixar quieto") & ~controle).to_numpy()
    acao[quieto] = "deixar quieto"
    motivo[quieto] = "P2 parado: qualquer mensagem eleva o desligamento (não perturbe)"

    saldo = orcamento - c["genai_mes"]
    usado_wa = usado_cs = 0
    # ordem de consumo do orçamento: padrão (ganho > 0) → teste WhatsApp (R) → teste cupom (P1)
    blocos = [
        ("padrão", lambda x: x.sort_values(["ganho_se_contatar_brl", "p_churn", "user_id"], ascending=[False, False, True])),
        ("teste whatsapp", lambda x: x.sort_values(["dias_ate_renovacao", "user_id"], na_position="last")),
        ("teste cupom", lambda x: x.sort_values(["ganho_se_contatar_brl", "user_id"], ascending=[False, True])),
    ]
    rank = np.zeros(len(d), dtype=int)
    pos = 0
    for braco, ordenar in blocos:
        sel = d[(d["braco"] == braco) & (acao == "")]
        for i in ordenar(sel).index:
            pos += 1
            rank[i] = pos
            g = d.at[i, "ganho_se_contatar_brl"]
            if braco == "padrão" and g <= 0:
                acao[i], motivo[i] = "não contatar", "abaixo do corte: ganho esperado ≤ 0 (depois do pico)"
                continue
            if d.at[i, "canal_previsto"] == "whatsapp" and usado_wa >= teto_whatsapp:
                acao[i], motivo[i] = "não contatar", "teto de WhatsApp atingido"
                continue
            if reserva[i] > saldo:
                acao[i], motivo[i] = "não contatar", "orçamento de R$ 40 mil esgotado"
                continue
            saldo -= reserva[i]
            usado_wa += d.at[i, "canal_previsto"] == "whatsapp"
            acao[i] = "contatar"
            motivo[i] = {
                "padrão": ("P1 mensal: desafio é o padrão (decisão 29, [H])" if d.at[i, "publico"] == "P1"
                           else "P2 ativo: desafio reduz o desligamento (decisão 28)"),
                "teste whatsapp": "R: braço de teste por WhatsApp (uplift não medido; custo de aprendizado)",
                "teste cupom": "P1: braço de teste cupom opt-in × desafio (cupom só em teste)",
            }[braco]
    assert usado_cs <= teto_cs  # CS não é usado pela π até haver teste (uplift_cs = 0 no base)

    contata = acao == "contatar"
    d["acao"] = acao
    d["oferta"] = np.where(contata, d["oferta_prevista"], "nenhuma")
    d["canal"] = np.where(contata, d["canal_previsto"], "nenhum")
    d["n_push"] = np.where(contata & d["canal"].eq(CANAL_PADRAO), 1, 0)
    d["ganho_esperado_brl"] = np.where(contata, d["ganho_se_contatar_brl"], 0.0)
    d["custo_brl"] = np.where(contata, custo_canal + np.where(d["oferta"].eq("cupom"),
                                                             c["resgate_r"] * c["custo_cupom_mensal"], 0.0), 0.0)
    d["custo_reservado_brl"] = np.where(contata, reserva, 0.0)
    d["motivo"] = motivo
    d["prioridade"] = np.where(rank > 0, rank, np.nan)
    d["briefing"] = np.where(contata, d["persona"].map(BRIEFING_PERSONA).fillna("Tom da marca.") + " " + NUNCA_DIZER, "")
    cols = ["user_id", "fila", "acao", "oferta", "canal", "ganho_esperado_brl", "motivo", "braco", "publico",
            "persona", "p_churn", "parado", "valor_retencao_brl", "ganho_se_contatar_brl", "custo_brl",
            "custo_reservado_brl", "n_push", "prioridade", "briefing"]
    return d[cols]


def resumo(saida: pd.DataFrame, c: dict) -> dict:
    """Contagens por fila e ação, uso de canais e orçamento, lucro esperado (com a GenAI)."""
    ct = saida["acao"].eq("contatar")
    return {
        "n": int(len(saida)),
        "por_fila": saida.groupby("fila").size().to_dict(),
        "por_fila_acao": {f"{a} | {b}": int(n) for (a, b), n in saida.groupby(["fila", "acao"]).size().items()},
        "por_braco_contatados": saida[ct].groupby("braco").size().to_dict(),
        "contatados": int(ct.sum()),
        "whatsapp": int(saida["canal"].eq("whatsapp").sum()), "teto_whatsapp": int(c["teto_whatsapp_mes"]),
        "cs": int(saida["canal"].eq("cs").sum()), "teto_cs": int(c["teto_cs_mes"]),
        "push_max_por_cliente": int(saida["n_push"].max()) if len(saida) else 0,
        "cupons": int(saida["oferta"].eq("cupom").sum()),
        "custo_esperado_brl": float(saida["custo_brl"].sum() + c["genai_mes"]),
        "custo_reservado_brl": float(saida["custo_reservado_brl"].sum() + c["genai_mes"]),
        "orcamento_brl": float(c["orcamento_crm_mes"]), "genai_brl": float(c["genai_mes"]),
        "lucro_esperado_brl": float(saida["ganho_esperado_brl"].sum() - c["genai_mes"]),
        "dano_evitado_brl": float(-saida.loc[saida["acao"].eq("deixar quieto"), "ganho_se_contatar_brl"].sum()),
    }


def reavaliar(saida: pd.DataFrame, carteira: pd.DataFrame, c: dict, modo: str | None = None) -> float:
    """Lucro esperado das MESMAS decisões sob outro cenário de premissas (decisão fixa, mundo muda)."""
    d = preparar(carteira, c).set_index("user_id").loc[saida["user_id"]].reset_index()
    g = ganho_contato(d["publico"], d["parado"], saida["oferta"].where(saida["oferta"].ne("nenhuma"), "desafio"),
                      d["p_churn"], d["valor_retencao_brl"], c, modo)
    return float(np.where(saida["acao"].eq("contatar"), g, 0.0).sum() - c["genai_mes"])


# --------------------------------------------------------------------------------------------- avaliação na arena
def valor_realizado(publico, parado, y, valor, c: dict) -> pd.DataFrame:
    """Lucro realizado (esperado dado o desfecho sem contato y) de contatar com o desafio por push + e-mail,
    e os destinos de Siegel. Ativos: só quem sairia (y = 1) pode ser persuadido, na fração do uplift relativo
    (p em nível). P2 parado: quem ficaria (y = 0) passa a desligar com prob. efeito / (1 − taxa do controle)."""
    publico, parado = np.asarray(publico), np.asarray(parado).astype(bool)
    y, valor = np.asarray(y, float), np.asarray(valor, float)
    u = np.where(publico == "P1", uplift_relativo(c, "uplift_mensal_desafio"),
                 uplift_relativo(c, "uplift_anual_ativo_desafio"))
    h = c["uplift_anual_parado_qualquer"] / (1 - c["uplift_anual_parado_qualquer__controle"])
    np_ = (publico == "P2") & parado
    custo = c["custo_push"] + c["custo_email"]
    lucro = np.where(np_, -(1 - y) * h * valor, y * u * valor) - custo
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
