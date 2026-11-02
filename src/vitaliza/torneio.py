"""Torneio de motores de decisão (decisão 31): quem estima melhor o risco de churn no teste fora do tempo.

Concorrentes: LightGBM calibrado (base) × Jev (Decisions API, probabilidade calibrada nativa) × LLMs gerais baratos
(GPT, Gemini, Haiku) recebendo a mesma "ficha tipada" do cliente. Os LLMs recebem a taxa-base do público no
treino (contexto legítimo, só passado) e nada posterior ao corte; o braço da campanha nunca entra.

Respostas ficam em cache (outputs/cache/torneio_respostas.parquet), então rodar de novo não gasta.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import llm

REPO = Path(__file__).resolve().parents[2]
CACHE = REPO / "outputs" / "cache" / "torneio_respostas.parquet"
TAREFA = "torneio_risco_v2"  # v2: ficha com as variáveis de texto (decisão 40)
TETO_USD = 2.0

PUBLICO_TXT = {"P1": "plano mensal, renovação automática ligada (sai se cancelar)",
               "P2": "plano anual, renovação automática ligada (o desfecho é desligar a renovação ou sair)"}
SISTEMA = ("Você estima o risco de um assinante do app de treino Vitaliza sair nos próximos 60 dias, a partir da "
           "ficha de comportamento dele. Use a taxa-base do público como âncora e ajuste pelo comportamento. "
           "Responda só com o JSON pedido: p_churn é a probabilidade (0 a 1) de sair em 60 dias.")
SCHEMA = {"type": "object", "properties": {"p_churn": {"type": "number"}}, "required": ["p_churn"],
          "additionalProperties": False}


def ficha(linha: pd.Series, dicionario: dict) -> dict:
    """Estado tipado do cliente: {descrição legível: valor}, arredondado, sem ids."""
    out = {"público": PUBLICO_TXT.get(linha["publico"], linha["publico"])}
    for col, desc in dicionario.items():
        if col in ("publico", "user_id") or col not in linha:
            continue
        v = linha[col]
        if isinstance(v, (float, np.floating)):
            v = None if pd.isna(v) else round(float(v), 2)
        elif isinstance(v, (np.integer,)):
            v = int(v)
        out[desc] = v
    return out


def _pergunta_texto(estado: dict, taxa_base: float) -> str:
    return (f"Taxa-base de saída em 60 dias deste público no histórico: {taxa_base:.1%}.\n"
            f"Ficha do assinante:\n{json.dumps(estado, ensure_ascii=False, indent=1)}")


def _um(motor: str, uid, estado: dict, taxa_base: float) -> dict:
    try:
        if motor == "jev":
            q = {"churn_60d": {"type": "noul",
                               "instructions": ("Este assinante do app de treino vai sair nos próximos 60 dias? "
                                                f"A taxa-base de saída do público dele é {taxa_base:.1%}."),
                               "criteria": {"true": "Sai (cancela, ou desliga a renovação no anual) em até 60 dias",
                                            "false": "Continua assinante com renovação ligada"}}}
            r = llm.decidir(estado, q, TAREFA, teto_usd=TETO_USD)
            p = r["answers"]["churn_60d"]["noul"]
        else:
            r = llm.chamar(motor, [{"role": "system", "content": SISTEMA},
                                   {"role": "user", "content": _pergunta_texto(estado, taxa_base)}],
                           TAREFA, json_schema=SCHEMA, max_tokens=400, teto_usd=TETO_USD)
            p = (r["json"] or {}).get("p_churn")
        return {"user_id": uid, "motor": motor, "p": None if p is None else float(np.clip(p, 0, 1)),
                "custo_usd": r["custo_usd"], "latencia_s": r["latencia_s"], "modelo_usado": r["modelo_usado"],
                "erro": None}
    except Exception as e:  # registra e segue; erro conta contra o motor no placar
        return {"user_id": uid, "motor": motor, "p": None, "custo_usd": None, "latencia_s": None,
                "modelo_usado": None, "erro": str(e)[:200]}


def rodar(arena: pd.DataFrame, dicionario: dict, taxa_base: dict, motores=("jev", "gpt", "gemini", "haiku"),
          workers: int = 16, limite: int | None = None) -> pd.DataFrame:
    """Roda os motores na amostra da arena, com cache por (user_id, motor)."""
    cache = pd.read_parquet(CACHE) if CACHE.exists() else pd.DataFrame(columns=["user_id", "motor"])
    if len(cache) and "erro" in cache:  # falhas voltam para a fila (erro de rede/log não é resposta do motor)
        cache = cache[cache["erro"].isna()]
    feitos = set(zip(cache["user_id"], cache["motor"])) if len(cache) else set()
    am = arena[arena["amostra_arena"]]
    if limite:
        am = am.head(limite)
    tarefas = [(m, r["user_id"], ficha(r, dicionario), taxa_base[r["publico"]])
               for m in motores for _, r in am.iterrows() if (r["user_id"], m) not in feitos]
    with ThreadPoolExecutor(workers) as ex:
        novos = list(ex.map(lambda t: _um(*t), tarefas))
    out = pd.concat([cache, pd.DataFrame(novos)], ignore_index=True) if novos else cache
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(CACHE, index=False)
    return out
