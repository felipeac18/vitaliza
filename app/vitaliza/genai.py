"""Geração ao vivo da mensagem (OpenRouter) com teto de custo; sem chave, modo demo (nada é chamado, nada é cobrado).

Usa a redação v4 (`redacao.gerar`): dois rascunhos do redator, conferência automática (guardrails + estilo + gancho do
segmento), revisor de outra família de modelo e entrega do melhor. O rastro de cada etapa volta para a tela.
"""
import json
import os
from datetime import date

from vitaliza import llm
from vitaliza import redacao as RD
from vitaliza.dados import BASE, DATA
from vitaliza.formatos import usd_brl

LIMITE_SESSAO = 8          # gerações ao vivo por sessão
TETO_DIA_USD = 0.50        # gasto diário do app (log próprio)
TAREFA = "app_ao_vivo"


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
    """Uma geração ao vivo com o prompt montado na tela. Devolve {status, aviso, mensagem?, etapas?, candidatas?}.
    status: demo | limite | teto | erro | template | revisar | ok."""
    if pr["canal"] == "ligacao_cs":
        return {"status": "demo", "aviso": "A ligação do time usa um roteiro pré-gerado. Escolha e-mail, WhatsApp ou push para gerar ao vivo."}
    if not chave_disponivel():
        return {"status": "demo", "aviso": "Modo demonstração: este ambiente está sem a chave da API. Nada foi chamado e nada foi cobrado."}
    if n_sessao >= LIMITE_SESSAO:
        return {"status": "limite", "aviso": f"Limite de {LIMITE_SESSAO} gerações ao vivo por sessão atingido. Recarregue a página para começar outra sessão."}
    if gasto_hoje() >= TETO_DIA_USD:
        return {"status": "teto", "aviso": f"Teto diário de {usd_brl(TETO_DIA_USD, cambio())} de geração ao vivo atingido."}
    try:
        r = RD.gerar(pr["persona"], pr["tom"], pr["oferta"], pr["canal"], pr["plano"], pr["fatos"], TAREFA, pr.get("publico"), pr["ctx"],
                     pr.get("segmento_id"), pr.get("gancho"), teto_usd=None, msgs=pr["mensagens"])  # o teto do dia já foi conferido acima
    except Exception as e:  # noqa: BLE001 — a tela nunca quebra por causa da API
        return {"status": "erro", "aviso": "A API não respondeu agora (" + str(e)[:120] + "). A mensagem abaixo é a pré-gerada."}
    m = r["mensagem"]
    msg = {**m, "canal": pr["canal"], "oferta": pr["oferta"], "custo_usd": r["custo_usd"], "origem_app": "gerada agora",
           "revisar_humano": r["revisar_humano"], "latencia_s": r["latencia_s"], "revisor_modelo": r.get("revisor_modelo")}
    base = {"mensagem": msg, "etapas": r["etapas"], "candidatas": r["candidatas"], "escolhida": r["escolhida"], "custo_usd": r["custo_usd"],
            "latencia_s": r["latencia_s"]}
    custo = usd_brl(r["custo_usd"], cambio(), 4, 5)
    if r["status"] == "erro":
        return {"status": "erro", "aviso": "A API não respondeu no formato pedido. A mensagem abaixo é o texto-padrão seguro.", **base}
    if r["status"] == "template":
        return {"status": "template", "aviso": f"Nenhum rascunho foi aprovado em {RD.TENTATIVAS} tentativas (conferência e revisor): vai o texto-padrão seguro · custo {custo}", **base}
    extra = " · marcada para revisão humana" if r["revisar_humano"] else ""
    return {"status": r["status"], "aviso": f'Escrita agora por {r["modelo"]} em {str(r["latencia_s"]).replace(".", ",")} s · custo {custo}{extra}', **base}
