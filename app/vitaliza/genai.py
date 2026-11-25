"""Geração ao vivo da mensagem (OpenRouter) com teto de custo; sem chave, modo demo (nada é chamado, nada é cobrado)."""
import json
import os
from datetime import date

from vitaliza import llm
from vitaliza import mensagens as M
from vitaliza.dados import BASE, DATA
from vitaliza.formatos import usd_brl

LIMITE_SESSAO = 5          # gerações ao vivo por sessão
TETO_DIA_USD = 0.50        # gasto diário do app (log próprio)
MODELO = "gpt"             # GPT-6 Luna (vencedor do torneio de modelos de texto)


def cambio() -> float:
    """Câmbio da chave `genai.custo.cambio` (o mesmo da conta do ROI)."""
    try:
        return float(json.loads((DATA / "results_app.json").read_text(encoding="utf-8"))["genai"]["custo"]["cambio"])
    except (OSError, KeyError, ValueError):
        return 5.5


def chave_disponivel() -> bool:
    return bool(os.environ.get("OPENROUTER_API_KEY"))


def gasto_hoje() -> float:
    """US$ gastos hoje pelo app (linhas do log `custos_app.jsonl`)."""
    llm.LOG = BASE / "custos_app.jsonl"
    if not llm.LOG.exists():
        return 0.0
    hoje, tot = str(date.today()), 0.0
    for ln in llm.LOG.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if str(r.get("quando", "")).startswith(hoje):
            tot += r.get("custo_usd") or 0.0
    return tot


def gerar(pr: dict, linha, n_sessao: int) -> dict:
    """Uma chamada ao vivo com o prompt montado na tela. Devolve {status, aviso, mensagem?}.
    status: demo | limite | teto | erro | reprovada | ok."""
    if pr["canal"] == "ligacao_cs":
        return {"status": "demo", "aviso": "A ligação do time usa roteiro: gere o e-mail ou o WhatsApp ao vivo."}
    if not chave_disponivel():
        return {"status": "demo", "aviso": "Modo demo: sem OPENROUTER_API_KEY neste ambiente. Nada foi chamado e nada foi cobrado."}
    if n_sessao >= LIMITE_SESSAO:
        return {"status": "limite", "aviso": f"Limite de {LIMITE_SESSAO} gerações ao vivo por sessão atingido."}
    if gasto_hoje() >= TETO_DIA_USD:
        return {"status": "teto", "aviso": f"Teto diário de {usd_brl(TETO_DIA_USD, cambio())} de geração ao vivo atingido."}
    r = llm.chamar(MODELO, pr["mensagens"], "app_ao_vivo", json_schema=M._schema(pr["canal"], pr["oferta"]), max_tokens=M.MAX_TOKENS,
                   temperature=0.7, teto_usd=TETO_DIA_USD, extra_body=M.SEM_RACIOCINIO)
    js = r["json"]
    if not isinstance(js, dict) or "texto" not in js:
        return {"status": "erro", "aviso": "A resposta não veio no JSON pedido; nada foi mostrado."}
    guard, motivos = M.checar_deterministico(js, pr["oferta"], pr["canal"], pr["fatos"], pr["plano"])
    guard["json_valido"] = True
    msg = {**js, "canal": pr["canal"], "oferta": pr["oferta"], "guardrails": guard, "tom": pr["tom"], "custo_usd": r["custo_usd"] or 0.0,
           "modelo": r["modelo_usado"], "origem_app": "gerada agora", "revisar_humano": not all(guard.values())}
    if not all(guard.values()):
        return {"status": "reprovada", "aviso": "Reprovada pelos guardrails: " + "; ".join(motivos), "mensagem": msg}
    return {"status": "ok", "aviso": f'Gerada agora por {msg["modelo"]} · custo {usd_brl(msg["custo_usd"], cambio(), 4, 5)}', "mensagem": msg}
