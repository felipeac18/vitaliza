"""Cliente único de LLM via OpenRouter, com log de custo em JSONL e teto de gasto.

- Chaves só por variável de ambiente (nunca em arquivo, log ou commit):
  OPENROUTER_API_KEY (mensagens, extração, juiz) e TYPESAFE_API_KEY (Jev, para separar o gasto).
  No Windows, se o processo começou antes do `setx`, lê a variável do registro do usuário.
- Custo de cada chamada vem do campo `usage.cost` do OpenRouter (US$); o Jev Router tem preço variável.
- Todo gasto vai para outputs/custos_api.jsonl (uma linha por chamada, sem conteúdo do prompt).
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LOG = REPO / "outputs" / "custos_api.jsonl"
BASE_URL = "https://openrouter.ai/api/v1"

# Concorrentes do torneio de motores de decisão (decisão 31); ids conferidos em openrouter.ai/models em 02/11
MODELOS = {
    "jev_router": "typesafe/jev-router",
    "gpt": "openai/gpt-6-luna",
    "gemini": "google/gemini-3.1-flash-lite",
    "haiku": "anthropic/claude-haiku-5.5",
    "terra": "openai/gpt-6.1-terra",
}
CHAVE_POR_MODELO = {"jev": "TYPESAFE_API_KEY"}
# Privacidade (obrigatório em toda chamada): zero retenção, sem treino com os dados, sem fallback para provedor sem ZDR
PROVEDOR_ZDR = {"zdr": True, "data_collection": "deny", "allow_fallbacks": False}
TETO_RODADA_USD = 2.0  # acima disso, avisar o Felipe antes (kickoff)
_TRAVA = threading.Lock()  # chamadas em paralelo gravam no mesmo JSONL


def _chave(nome: str) -> str:
    v = os.environ.get(nome)
    if not v and os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                v = winreg.QueryValueEx(k, nome)[0]
        except OSError:
            v = None
    if not v:
        raise RuntimeError(f"variável {nome} não definida")
    return v


def cliente(apelido: str = "haiku"):
    from openai import OpenAI
    return OpenAI(base_url=BASE_URL, api_key=_chave(CHAVE_POR_MODELO.get(apelido, "OPENROUTER_API_KEY")))


def gasto_total(tarefa: str | None = None) -> float:
    if not LOG.exists():
        return 0.0
    tot = 0.0
    for linha in LOG.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(linha)
        except json.JSONDecodeError:
            continue
        if tarefa is None or r.get("tarefa") == tarefa:
            tot += r.get("custo_usd") or 0.0
    return tot


JEV = "~typesafe/jev-latest"  # modelo de decisões (não gera texto); o jev-router repassa a LLMs gerais (Grok)


def _registrar(reg: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with _TRAVA, LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(reg, ensure_ascii=False) + "\n")


def decidir(estado, perguntas: dict, tarefa: str, teto_usd: float | None = None) -> dict:
    """Jev via Decisions API do OpenRouter. `perguntas` no formato {nome: {type: noul|choice|score,
    instructions, criteria}}. Devolve {answers, custo_usd, latencia_s, modelo_usado}."""
    import requests
    if teto_usd is not None and gasto_total(tarefa) >= teto_usd:
        raise RuntimeError(f"teto de US$ {teto_usd} atingido na tarefa {tarefa}")
    t0 = time.perf_counter()
    r = requests.post("https://openrouter.ai/api/alpha/decisions",
                      headers={"Authorization": "Bearer " + _chave("TYPESAFE_API_KEY")},
                      json={"model": JEV, "state": estado, "questions": perguntas, "provider": PROVEDOR_ZDR}, timeout=60)
    lat = time.perf_counter() - t0
    r.raise_for_status()
    d = r.json()
    u = d.get("usage", {})
    reg = {"quando": datetime.now().isoformat(timespec="seconds"), "tarefa": tarefa, "apelido": "jev",
           "modelo": JEV, "modelo_usado": d.get("model"), "tokens_in": u.get("input_tokens"),
           "tokens_out": u.get("output_tokens"), "custo_usd": u.get("cost"), "latencia_s": round(lat, 3),
           "json_ok": True}
    _registrar(reg)
    return {**reg, "answers": d["answers"]}


def chamar(apelido: str, mensagens: list[dict], tarefa: str, json_schema: dict | None = None,
           max_tokens: int = 400, temperature: float = 0.0, teto_usd: float | None = None, **kw) -> dict:
    """Uma chamada; devolve {texto, json, custo_usd, latencia_s, modelo_usado, tokens_in, tokens_out}."""
    if teto_usd is not None and gasto_total(tarefa) >= teto_usd:
        raise RuntimeError(f"teto de US$ {teto_usd} atingido na tarefa {tarefa}")
    modelo = MODELOS.get(apelido, apelido)
    extra = {"usage": {"include": True}, **kw.pop("extra_body", {}), "provider": PROVEDOR_ZDR}  # ex.: {"reasoning": {...}}
    rf = None
    if json_schema is not None:
        rf = {"type": "json_schema", "json_schema": {"name": "saida", "strict": True, "schema": json_schema}}
    t0 = time.perf_counter()
    r = cliente(apelido).chat.completions.create(
        model=modelo, messages=mensagens, max_tokens=max_tokens, temperature=temperature,
        response_format=rf, extra_body=extra, **kw)
    lat = time.perf_counter() - t0
    u = r.usage
    custo = getattr(u, "cost", None)
    if custo is None and hasattr(u, "model_extra"):
        custo = (u.model_extra or {}).get("cost")
    texto = r.choices[0].message.content or ""
    try:
        js = json.loads(texto) if json_schema is not None else None
    except json.JSONDecodeError:
        js = None
    reg = {"quando": datetime.now().isoformat(timespec="seconds"), "tarefa": tarefa, "apelido": apelido,
           "modelo": modelo, "modelo_usado": getattr(r, "model", modelo),
           "tokens_in": u.prompt_tokens, "tokens_out": u.completion_tokens,
           "custo_usd": float(custo) if custo is not None else None, "latencia_s": round(lat, 3),
           "json_ok": js is not None if json_schema is not None else None}
    _registrar(reg)
    return {**reg, "texto": texto, "json": js}
