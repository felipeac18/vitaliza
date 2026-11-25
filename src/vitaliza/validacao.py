"""Validação v2 da S10 (tarefa 1.1b): dobras fora do tempo, calibração k → k+1, SHAP agrupado, erros e lucro por dobra.

Dobras (decisão 95): o modelo de cada dobra só treina com cortes cuja janela de rótulo (2 meses) termina até o corte
de teste. O corte 01/07 fica fora: a janela dele (01/07–31/08) atravessa a campanha de 10/08.
- A · teste 01/05 (rótulo mai–jun), treino 01/02 e 01/03;
- B · teste 01/06 (rótulo jun–jul), treino 01/02 a 01/04;
- C · teste 01/08 só no braço controle com IPW (rótulo ago–set), treino 01/02 a 01/06 (o modelo de produção).
O número de manchete é pré-registrado (`AGREGADO`): média das dobras ponderada pelo número de positivos.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from vitaliza import io, modelo as M, politica_v2 as pv

CORTES_DISPONIVEIS = ["2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01", "2026-06-01"]
CORTE_CONTAMINADO = "2026-07-01"
DOBRAS = {"A": {"corte": "2026-05-01", "nome": "01/05", "controle": False},
          "B": {"corte": "2026-06-01", "nome": "01/06", "controle": False},
          "C": {"corte": "2026-08-01", "nome": "01/08 (controle)", "controle": True}}
AGREGADO = ("média das três dobras ponderada pelo número de positivos; IC95% por bootstrap reamostrando clientes "
            "dentro de cada dobra (B = 1.000); comparações pareadas (mesma reamostragem para os modelos)")
VARS_CALENDARIO = ["x_tempo_casa_meses", "x_dias_ate_renovacao", "x_publico_P2"]
GRUPOS_SHAP = {
    "calendário": ["x_tempo_casa_meses", "x_dias_ate_renovacao", "x_meses_assinante_3m", "x_publico_P2"],
    "comportamento": ["x_dias_ativos_mes", "x_dias_ult_mes_taxa", "x_tendencia", "x_minutos_mes", "x_treinos_3m",
                      "x_pct_ar_livre", "x_pct_companhia", "x_treinos_companhia_3m", "x_zero_treino_2m",
                      "x_sessoes_app_mes", "x_sem_treino_3m", "x_relogio", "x_conexoes", "x_posts_3m"],
    "texto": ["x_evento_futuro", "x_dias_ate_evento", "x_evento_passou_90d", "x_lesao_posts_90d"],
    "pagamento": ["x_recusas_pagto_90d", "x_desligou_antes", "x_canal_app_store", "x_canal_google_play",
                  "x_canal_web_cartao"],
}
FASES = [(0, 6, "Chegando"), (6, 24, "Firmando"), (24, np.inf, "Veterano")]  # decisão 84


def cortes_de_treino(corte_teste: str) -> list[str]:
    """Cortes cuja janela de rótulo termina até o corte de teste (sem sobreposição), sem o corte contaminado."""
    t = pd.Timestamp(corte_teste)
    out = [c for c in CORTES_DISPONIVEIS if M.fim_janela(c) <= t and c != CORTE_CONTAMINADO]
    assert out, f"sem corte de treino para {corte_teste}"
    return out


def dados_dobra(base: pd.DataFrame, k: str, arena: pd.DataFrame, camp: pd.DataFrame):
    """(treino, teste) da dobra k a partir da base empilhada (P1 e P2, rótulo inteiro, `corte` em AAAA-MM-DD).
    Na dobra de controle, o teste é o braço controle da campanha com o peso IPW da arena (notebook 08); `w` = peso."""
    corte = DOBRAS[k]["corte"]
    tr = base[base["corte"].isin(cortes_de_treino(corte))].reset_index(drop=True)
    te = base[base["corte"].eq(corte)].reset_index(drop=True)
    if DOBRAS[k]["controle"]:
        te = te.merge(camp, on="user_id", how="left")
        te = te[te["grupo"].eq("controle")].merge(arena, on="user_id", how="inner", suffixes=("", "_ar")).reset_index(drop=True)
        assert (te["rotulo"] == te["rotulo_ar"]).all(), "rótulo da dobra C ≠ arena"
        te["w"] = te["peso_ipw"]
    else:
        te["w"] = 1.0
        te["persona"] = np.nan
    return tr, te


def grupo_da_var(v: str) -> str:
    for g, vs in GRUPOS_SHAP.items():
        if v in vs:
            return g
    return "outros"


def shap_agrupado(sv: pd.DataFrame) -> pd.Series:
    """Participação de cada grupo na média do |SHAP| (soma das variáveis do grupo ÷ total)."""
    imp = sv.drop(columns="base").abs().mean()
    g = imp.groupby(imp.index.map(grupo_da_var)).sum()
    return g / g.sum()


def fase(tempo_casa_meses) -> np.ndarray:
    t = np.asarray(tempo_casa_meses, float)
    return np.select([(t >= a) & (t < b) for a, b, _ in FASES], [n for _, _, n in FASES], "sem dado")


def vies_pp(y, p, w=None) -> float:
    """Calibração no agregado: média prevista − taxa observada, em p.p. (ponderada)."""
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    return float(100 * (np.average(p, weights=w) - np.average(y, weights=w)))


def agregar(valores: dict, positivos: dict) -> float:
    """Agregado pré-registrado: média ponderada pelo número de positivos de cada dobra."""
    k = list(valores)
    return float(np.average([valores[d] for d in k], weights=[positivos[d] for d in k]))


def lucro_por_linha(publico, y, p, V, c: dict, frac_cupom: float, p1_ativo_mask=None, w=None) -> dict:
    """Lucro realizado da política v2 numa dobra rotulada, por linha (para bootstrap pareado):
    - cobertura: desafio para quem tem p ≥ p*_cob (ganho esperado do desafio > 0): u × y × V − e-mail/push/fadiga;
    - cupom: no topo `frac_cupom` do P1 ativo por score, Δu × y × V − r × R$ 35,91 (sobre o desafio);
    - contato escasso (referência): desafio só no topo de 10% da dobra por score.
    `y` é o desfecho sem contato (p em nível, [H]); `w` é o peso da linha (IPW na dobra C)."""
    publico, y, p, V = (np.asarray(a) for a in (publico, y, p, V))
    y, p, V = y.astype(float), p.astype(float), V.astype(float)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    p1 = (publico == "P1") if p1_ativo_mask is None else np.asarray(p1_ativo_mask, bool)
    g_hat = pv.ganho_desafio(publico, p, V, c)
    cob = g_hat > 0
    real_des = pv.ganho_desafio(publico, y, V, c)
    sel_cup = np.zeros(len(y), bool)
    idx = np.where(p1)[0]
    sel_cup[idx[pv.topo(p[idx], frac_cupom, w[idx])]] = True
    real_cup = pv.ganho_cupom_extra(y, V, c)
    escasso = pv.topo(p, 0.10, w)
    return {"cobertura": np.where(cob, real_des, 0.0), "cupom": np.where(sel_cup, real_cup, 0.0),
            "escasso": np.where(escasso, real_des, 0.0), "sel_cupom": sel_cup, "sel_cobertura": cob,
            "sel_escasso": escasso}


# --------------------------------------------------------------------------------------------- desafiante (1.1c)
def tickets_em(corte) -> pd.DataFrame:
    """Tickets de suporte abertos nos 90 dias ANTES do corte (aberto_em < corte), por categoria do atendente.
    Status e data de resolução ficam fora (são posteriores). Uma linha por user_id com ticket."""
    corte = pd.Timestamp(corte)
    t = io.tabela("tickets_suporte", usecols=["user_id", "aberto_em", "categoria_atendente"])
    t["aberto_em"] = pd.to_datetime(t["aberto_em"], errors="coerce")
    t = t[(t["aberto_em"] < corte) & (t["aberto_em"] >= corte - pd.Timedelta(days=90))]
    x = pd.DataFrame({"tickets_90d": t.groupby("user_id").size()})
    for cat in ["cancelamento", "cobranca"]:
        x[f"tickets_{cat}_90d"] = t[t["categoria_atendente"].eq(cat)].groupby("user_id").size()
    return x.fillna(0).astype(int).reset_index()


VARS_TICKETS = ["x_tickets_90d", "x_tickets_cancelamento_90d", "x_tickets_cobranca_90d"]


def com_tickets(df: pd.DataFrame, X: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta as features de tickets (log1p) à matriz do modelo, alinhadas por índice de `df`."""
    X = X.copy()
    for v in VARS_TICKETS:
        X[v] = np.log1p(df[v[2:]].fillna(0).astype(float).to_numpy())
    return X
