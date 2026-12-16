"""Prompt dinâmico: junta segmento, score e variáveis do cliente com a oferta e os guardrails, e o mostra em blocos coloridos.

O conteúdo dinâmico é o mesmo do lote (`mensagens.contexto_modelo` + fatos do treino), com o score e o percentil. A geração
ao vivo usa a redação v4 (`redacao.montar_prompt`: guia de redação e dois rascunhos); a ligação do time segue o roteiro da v3.
"""
import json

import numpy as np

from vitaliza import mensagens as M
from vitaliza import redacao as RD
from vitaliza.componentes import esc
from vitaliza.formatos import dec, num, pct

# cor de cada bloco (bate com a legenda da tela)
BLOCOS = {"segmento": ("Briefing do segmento", "#00C389", "tom, o que valorizar, o que evitar, gancho do segmento e fase"),
          "score": ("Score do modelo", "#FF5A47", "risco calibrado, percentil no público e fatores de comportamento e momento da assinatura"),
          "variaveis": ("Variáveis do cliente", "#3A5BD9", "números reais do treino que a mensagem pode citar"),
          "oferta": ("Oferta permitida", "#FFC83D", "uma única oferta, definida pela regra, e as regras do canal"),
          "guardrails": ("Guardrails", "#0D1B2A", "o que nunca pode aparecer no texto; conferido por regras e pelo verificador")}


def faixa_de(p, publico, D):
    """Percentil do score dentro do público e a faixa (tercis), lidos da própria carteira."""
    if p is None or p != p:
        return None, None
    if not hasattr(D, "_ps"):
        D._ps = {k: np.sort(g.dropna().to_numpy()) for k, g in D.CART.groupby("publico")["p_churn"]}
    arr = D._ps.get(publico)
    if arr is None or not len(arr):
        return None, None
    pc = float(np.searchsorted(arr, p) / len(arr))
    return pc, ("alta" if pc >= 2 / 3 else "média" if pc >= 1 / 3 else "baixa")


def tom_padrao(persona, oferta, versoes):
    """Tom da mensagem pré-gerada (a regra escolhe pelo Jev); sem mensagem, a primeira variante compatível."""
    for v in versoes:
        if v.get("tom") in M.VARIANTES.get(persona, {}):  # o texto-padrão ("template seguro") não tem variante de tom
            return v["tom"]
    return next(iter(M.variantes_compativeis(persona, oferta)))


def montar(linha, D, p, fatores, versoes, canal=None):
    """Prompt do cliente. `p`: score (o re-score, se a pessoa mexeu nos controles); `fatores`: [(rótulo, direção)] do top-3 vivo;
    `canal`: o canal escolhido na tela (padrão: o da regra). Devolve as mensagens da API, os blocos para a tela e os parâmetros."""
    plano = M.plano_de(linha)
    oferta = M.normalizar_oferta(linha["oferta"], plano)
    canal_regra = M.normalizar_canal(linha["canal"])
    canal = M.normalizar_canal(canal) if canal else canal_regra
    persona = linha["persona"]
    tom = tom_padrao(persona, oferta, versoes)
    v4 = canal != "ligacao_cs"
    fts = RD.fatos(linha) if v4 else M.fatos(linha)
    ctx = M.contexto_modelo(linha)
    pc, faixa = faixa_de(p, linha["publico"], D)
    ctx["score_60d"] = round(float(p), 3)
    ctx["percentil_no_publico"] = round(pc, 2) if pc is not None else None
    ctx["faixa_risco"] = faixa or ctx.get("faixa_risco")
    ctx["fatores_comportamento_e_momento"] = [{"fator": r, "direcao": d} for r, d in fatores if r] or ctx.get("fatores_comportamento_e_momento", [])
    msgs = (RD.montar_prompt(persona, tom, oferta, canal, plano, fts, None, linha["publico"], ctx, linha.get("segmento")) if v4
            else M.montar_prompt(persona, tom, oferta, canal, plano, fts, None, linha["publico"], ctx))
    u = json.loads(msgs[1]["content"])
    b = M.PERSONAS[persona]
    return {
        "mensagens": msgs, "tom": tom, "oferta": oferta, "canal": canal, "canal_regra": canal_regra, "plano": plano, "persona": persona,
        "fatos": fts, "ctx": ctx, "publico": linha["publico"], "segmento_id": linha.get("segmento"), "gancho": ctx.get("gancho_do_segmento"),
        "versao": RD.VERSAO if v4 else M.VERSAO_PROMPT,
        "blocos": {
            "segmento": {"persona": persona, "quem_e": b["quem"], "tom_da_persona": b["tom"], "valorizar": b["valorizar"], "evitar": b["evitar"],
                         "variante_de_tom": u["variante_de_tom"], "segmento": ctx.get("segmento_v3"), "gancho_do_segmento": ctx.get("gancho_do_segmento"),
                         "fase": ctx.get("fase_tempo_de_casa"), "orientacao_da_fase": ctx.get("orientacao_da_fase")},
            "score": {"score_60d": ctx["score_60d"], "percentil_no_publico": ctx["percentil_no_publico"], "faixa_risco": ctx["faixa_risco"],
                      "fatores_comportamento_e_momento": ctx["fatores_comportamento_e_momento"]},
            "variaveis": fts,
            "oferta": {"oferta": oferta, "descricao_da_oferta": u["descricao_da_oferta"], "canal": canal, "plano": plano,
                       "regra_do_canal": M.REGRAS_CANAL[canal]},
            "guardrails": {"uso_do_contexto": ctx["uso"]},
        },
    }


def _linhas(d: dict, nivel=0) -> str:
    """Pares `chave: valor` em mono, com os valores traduzidos para texto corrido."""
    out = []
    for k, v in d.items():
        if v is None or v == "" or v == []:
            continue
        if isinstance(v, float):
            v = dec(v, 3) if v < 1 else dec(v, 1)
        elif isinstance(v, int) and not isinstance(v, bool):
            v = num(v)
        elif isinstance(v, list):
            v = "; ".join(f'{x["fator"]} ({x["direcao"]})' if isinstance(x, dict) else str(x) for x in v)
        out.append(f'<span class="k">{esc(k)}</span>: <span class="v">{esc(v)}</span>')
    return "\n".join(out)


def html_blocos(pr: dict, taxas_guardrail: dict | None = None) -> str:
    """Os cinco blocos do prompt, na ordem em que entram, mais o texto completo enviado à API (recolhido)."""
    partes = []
    for i, (k, (rot, cor, sub)) in enumerate(BLOCOS.items()):
        conteudo = _linhas(pr["blocos"][k])
        extra = ""
        if k == "guardrails":
            regras = ["nunca citar score, risco, faixa, fator, nome do segmento ou da fase", "uma oferta só (a da regra)",
                      "sem culpa, sem urgência falsa, sem promessa, sem saúde ou lesão", "só números do treino (nada inventado)",
                      "placeholder {nome}; sem e-mail, telefone ou link"]
            extra = '<div class="vz-pb-chips">' + "".join(f'<span class="vz-chip">{esc(r)}</span>' for r in regras) + "</div>"
            if taxas_guardrail:
                extra += f'<div class="vz-pb-nota">Cada rascunho passa pelas checagens automáticas e por um revisor de outra IA; se for reprovado ou vetado, a IA reescreve com os motivos (até 4 tentativas) e só então vai o texto-padrão seguro.</div>'
        partes.append(f'<div class="vz-pb" style="--c:{cor};--i:{i}"><div class="vz-pb-h"><i></i><b>{rot}</b><small>{sub}</small></div>'
                      f'<pre>{conteudo}</pre>{extra}</div>')
    cheio = "\n\n".join(f'[{m["role"].upper()}]\n{m["content"]}' for m in pr["mensagens"])
    return ('<div class="vz-pbs">' + "".join(partes) + '</div><details class="vz-det"><summary>Ver o texto exato enviado à API (sistema + usuário)</summary>'
            f'<pre class="vz-mono">{esc(cheio)}</pre></details>')
