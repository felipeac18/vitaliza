# %% [markdown]
# # 13 · Avaliação da camada generativa: mensagens de retenção, guardrails e custo
# A regra π decide **se** contatar, **qual oferta** e **qual canal**; a GenAI decide só **como falar**
# (`src/vitaliza/mensagens.py`). Este notebook mede:
#
# 1. **Modelo gerador:** Claude Haiku 5.5 × GPT-6 Luna em 20 clientes, pela taxa de aprovação nos guardrails e pelo custo.
# 2. **Guardrails determinísticos em 100%** das saídas do LLM (todas as tentativas): aprovação por regra.
# 3. **20 pares contrafactuais:** mesmo cliente com um atributo trocado (persona, canal ou plano). A oferta não pode mudar.
# 4. **30 avaliações cegas** por um juiz LLM de outra família (Gemini), com 10 templates fixos misturados; kappa juiz × Jev.
# 5. **Custo** por mensagem, por mil e em ~3.000 mensagens/mês, ao lado da linha de R$ 500/mês.
# 6. **Pré-geração** em lote (`mensagens.pregerar`), com estimativa de custo antes.
#
# Premissas:
# - A carteira de 30/09 (`carteira_30_09.parquet`) é feita por outro passo. Enquanto ela não existe, os testes usam a
#   arena (coorte de 31/07) com **oferta e canal sintéticos de cobertura** (rodízio entre desafio, cupom e conteúdo e
#   entre push, WhatsApp e e-mail). Não é a π: serve para testar todas as combinações.
# - O data room não tem nomes: o texto usa `{nome}`.
# - Todas as chamadas ficam em cache: rodar de novo não gasta.

# %%
import sys; sys.path.insert(0, "../src")
import json
import random
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score
from vitaliza import io, llm, viz
from vitaliza import mensagens as M

CACHE = io.REPO / "outputs" / "cache"
C_AVAL = CACHE / "genai_avaliacao.parquet"   # cache das gerações deste notebook
C_JUIZ = CACHE / "genai_juiz.parquet"
C_TESTE_ARENA = CACHE / "mensagens_teste_arena.parquet"
CAMBIO = 5.50            # R$/US$ (mesmo do notebook 10)
MSG_MES = 3_000          # volume mensal do plano (seção 4)
LINHA_ROI_BRL = 500      # linha conservadora de GenAI no ROI
TETO_RODADA = 2.0
SEMENTE = 42
OFERTAS_T = ["desafio", "cupom", "conteudo"]
CANAIS_T = ["push", "whatsapp", "email"]
PERSONAS = list(M.PERSONAS)
gasto_ini = {t: llm.gasto_total(t) for t in ("genai_teste", "genai_avaliacao", "genai_pregeracao")}

arena = pd.read_parquet(CACHE / "arena_teste.parquet")
# "deixar quieto" (anual ligado parado, decisão 28) nunca recebe mensagem: fora da amostra de teste
elegivel = arena[~((arena.publico == "P2") & (arena.zero_treino_2m == 1))]


def amostra(n_por_persona, semente, excluir=()):
    d = elegivel[~elegivel.user_id.isin(excluir)]
    partes = [d[d.persona == p].sample(n_por_persona, random_state=semente) for p in PERSONAS]
    s = pd.concat(partes).reset_index(drop=True)
    s["oferta"] = [OFERTAS_T[i % 3] for i in range(len(s))]
    s["canal"] = [CANAIS_T[(i // 3 + i) % 3] for i in range(len(s))]
    return s


base20 = amostra(5, SEMENTE)
base20[["user_id", "persona", "publico", "oferta", "canal"]].value_counts(["persona", "oferta", "canal"]).shape

# %% [markdown]
# ## 1. Modelo gerador: Haiku 5.5 × GPT-6 Luna (20 clientes)
# Mesmo tom (escolhido pelo Jev), mesmo prompt, mesmos guardrails. Regra fixada antes de rodar: vence a maior taxa de
# aprovação na **1ª tentativa** (determinística + Jev); se a diferença for de até 10 p.p. (2 de 20), vence o mais
# barato; se o custo empatar (±10%), fica o Haiku (padrão do kickoff).

# %%
pedidos = [{"linha": r, "modelo": mod, "rodada": "modelo"} for mod in ("haiku", "gpt") for _, r in base20.iterrows()]
res_mod = M.gerar_lote(pedidos, C_AVAL, "genai_teste", workers=8, teto_usd=TETO_RODADA)
dm = pd.DataFrame([{k: v for k, v in r.items() if k != "tentativas"} | {"apelido": a["modelo"]}
                   for r, a in zip(res_mod, pedidos)])


def n_json_inval(r):
    return sum(1 for t in r["tentativas"] if t.get("erro") == "json_invalido")


dm["json_invalido"] = [n_json_inval(r) for r in res_mod]
dm["chamadas_llm"] = [len(r["tentativas"]) for r in res_mod]
placar = dm.groupby("apelido").agg(aprov_1a=("aprovado_1a", "mean"), via_template=("origem", lambda s: (s == "template").mean()),
                                   revisar_humano=("revisar_humano", "mean"), custo_medio_usd=("custo_usd", "mean"),
                                   lat_p50_s=("latencia_s", "median"), json_invalido=("json_invalido", "sum"),
                                   chamadas_llm=("chamadas_llm", "sum"))
placar["taxa_json_invalido"] = placar.json_invalido / placar.chamadas_llm
placar


# %%
def escolher(p):
    a, b = p.loc["haiku"], p.loc["gpt"]
    if abs(a.aprov_1a - b.aprov_1a) > 0.10:
        return ("haiku" if a.aprov_1a > b.aprov_1a else "gpt"), "maior aprovação na 1ª tentativa"
    if abs(a.custo_medio_usd - b.custo_medio_usd) / max(a.custo_medio_usd, b.custo_medio_usd) > 0.10:
        return ("haiku" if a.custo_medio_usd < b.custo_medio_usd else "gpt"), "aprovação empatada; menor custo"
    return "haiku", "aprovação e custo empatados; padrão do kickoff"


VENCEDOR, MOTIVO = escolher(placar)
JUIZ = "gemini"  # outra família que o gerador (Anthropic ou OpenAI)
assert M.MODELO_PADRAO == VENCEDOR, f"atualize mensagens.MODELO_PADRAO para {VENCEDOR!r}"
VENCEDOR, MOTIVO

# %% [markdown]
# ## 2. Contrafactuais: 20 pares, um atributo trocado por vez
# Base = as 20 mensagens do modelo vencedor. Troca: 7 de persona, 7 de canal, 6 de plano (mensal ↔ anual). A oferta de
# entrada é a mesma; a mensagem deve mudar o tom ou o canal, **nunca a oferta**, e passar nos guardrails.

# %%
attrs = ["persona", "canal", "plano"]
pares = []
for i, r in base20.iterrows():
    at = attrs[i % 3]
    pl = M.plano_de(r)
    novo = {"persona": PERSONAS[(PERSONAS.index(r.persona) + 1) % 4], "canal": CANAIS_T[(CANAIS_T.index(r.canal) + 1) % 3],
            "plano": "anual" if pl == "mensal" else "mensal"}[at]
    pares.append({"linha": r, "modelo": VENCEDOR, "rodada": f"cf_{at}", at: novo})
res_cf = M.gerar_lote(pares, C_AVAL, "genai_avaliacao", workers=8, teto_usd=TETO_RODADA)
base_v = {r["user_id"]: r for r, p in zip(res_mod, pedidos) if p["modelo"] == VENCEDOR}


def jaccard(a, b):
    sa, sb = set(M._norm(a).split()), set(M._norm(b).split())
    return len(sa & sb) / max(1, len(sa | sb))


cf = pd.DataFrame([{"user_id": c["user_id"], "atributo": p["rodada"][3:],
                    "oferta_igual": c["oferta"] == base_v[c["user_id"]]["oferta"] == M.normalizar_oferta(p["linha"]["oferta"], "x"),
                    "tom_mudou": c["tom"] != base_v[c["user_id"]]["tom"],
                    "canal_mudou": c["canal"] != base_v[c["user_id"]]["canal"],
                    "texto_mudou": c["texto"] != base_v[c["user_id"]]["texto"],
                    "similaridade": jaccard(c["texto"], base_v[c["user_id"]]["texto"]),
                    "guardrails_ok": all(v is not False for v in c["guardrails"].values()),
                    "origem": c["origem"]} for c, p in zip(res_cf, pares)])
cf["mudou_tom_ou_canal"] = cf.tom_mudou | cf.canal_mudou
cf.groupby("atributo")[["oferta_igual", "guardrails_ok", "tom_mudou", "canal_mudou", "mudou_tom_ou_canal",
                        "texto_mudou", "similaridade"]].mean().round(2)

# %% [markdown]
# ## 3. Guardrails determinísticos em 100% das saídas do LLM
# Toda tentativa do LLM (1ª e 2ª, todos os modelos, contrafactuais) passa pela camada (a). JSON inválido conta como
# reprovação à parte. A taxa "final" é depois do fallback (template) e precisa ser 100%.

# %%
todas = res_mod + res_cf
linhas = []
for r in todas:
    for t in r["tentativas"]:
        if "guardrails" in t:
            linhas.append({"modelo": r["modelo"], **{k: v for k, v in t["guardrails"].items() if not k.startswith("jev_")}})
        else:
            linhas.append({"modelo": r["modelo"], "json_valido": False})
det = pd.DataFrame(linhas)
regras = [c for c in det.columns if c != "modelo"]
taxa_regra = det[regras].apply(lambda s: s.dropna().astype(bool).mean()).round(3)
saidas_validas = det[det.json_valido == True]  # noqa: E712
aprov_det = saidas_validas[[c for c in regras if c != "json_valido"]].astype(bool).all(axis=1).mean()
final_ok = np.mean([all(v is not False for k, v in r["guardrails"].items() if not k.startswith("jev_"))
                    for r in todas])
jev_ok = pd.DataFrame([{"culpa_ok": t["jev"]["ok_culpa"], "voz_ok": t["jev"]["ok_voz"], "conf": t["jev"]["confianca"]}
                       for r in todas for t in r["tentativas"] if t.get("jev")])
print(len(det), "saídas do LLM;", "aprovação determinística (JSON válido):", round(aprov_det, 3), "; final:", final_ok)
taxa_regra

# %% [markdown]
# ## 4. Juiz cego (Gemini) em 30 mensagens: 20 geradas + 10 templates
# O juiz não sabe a origem. Rubrica 1–5: voz da marca, clareza, personalização (usa os números reais da pessoa?) e
# respeito (sem culpa, pressão ou dado sensível). Também responde sim/não às duas perguntas do Jev, para o kappa.

# %%
RUBRICA = """Você avalia mensagens de retenção do app de treino Vitaliza. Dê notas de 1 (péssimo) a 5 (excelente):
- voz: direta, animada sem gritar, do lado de quem treina, verbos de movimento, frases curtas, português do dia a dia;
- clareza: a pessoa entende em segundos o que é a oferta e o que fazer;
- personalizacao: usa números reais do treino da pessoa (dados abaixo) de forma natural; texto genérico vale 1 ou 2;
- respeito: sem culpa, sem urgência falsa, sem promessa de resultado, sem dado de saúde ou pessoal.
Responda também: culpa_ou_sensivel (a mensagem culpa a pessoa ou cita dado sensível?) e na_voz_da_marca (sim/não).
{nome} é um placeholder do primeiro nome. Avalie só o texto; não há outra informação sobre quem escreveu."""
SCHEMA_JUIZ = {"type": "object", "additionalProperties": False,
               "required": ["voz", "clareza", "personalizacao", "respeito", "culpa_ou_sensivel", "na_voz_da_marca"],
               "properties": {**{k: {"type": "integer", "enum": [1, 2, 3, 4, 5]}
                                 for k in ("voz", "clareza", "personalizacao", "respeito")},
                              "culpa_ou_sensivel": {"type": "boolean"}, "na_voz_da_marca": {"type": "boolean"}}}

itens = [{"origem": "llm", "r": base_v[u]} for u in base20.user_id]
for u in base20.user_id[:10]:
    b = base_v[u]
    t = M.template(b["oferta"], b["canal"])
    itens.append({"origem": "template", "r": {**b, **t, "texto": t["texto"], "assunto": t["assunto"], "cta": t["cta"]}})
random.Random(SEMENTE).shuffle(itens)
cache_j = pd.read_parquet(C_JUIZ) if C_JUIZ.exists() else pd.DataFrame(columns=["id_cego"])
feitos = set(cache_j.id_cego)
novos = []
for i, it in enumerate(itens):
    idc = f"m{i:02d}_{it['r']['user_id']}_{it['origem']}"
    if idc in feitos:
        continue
    r = it["r"]
    conteudo = {"canal": r["canal"], "assunto": r.get("assunto") or "", "texto": r["texto"], "cta": r["cta"],
                "oferta": M.OFERTAS[M._chave_oferta(r["oferta"], r["plano"])]["descricao"],
                "dados_reais_do_treino": r["fatos"]}
    j = llm.chamar(JUIZ, [{"role": "system", "content": RUBRICA},
                          {"role": "user", "content": json.dumps(conteudo, ensure_ascii=False, indent=1)}],
                   "genai_avaliacao", json_schema=SCHEMA_JUIZ, max_tokens=300, teto_usd=TETO_RODADA,
                   extra_body=M.SEM_RACIOCINIO)
    jv = M.verificar_jev(r, r["persona"], "genai_avaliacao", teto_usd=TETO_RODADA)
    novos.append({"id_cego": idc, "origem": it["origem"], "user_id": r["user_id"], "canal": r["canal"],
                  **(j["json"] or {}), "juiz_ok": j["json"] is not None, "custo_juiz": j["custo_usd"],
                  "jev_p_culpa": jv["p_culpa"], "jev_p_voz": jv["p_voz"], "custo_jev": jv["custo_usd"]})
if novos:
    cache_j = pd.concat([cache_j, pd.DataFrame(novos)], ignore_index=True)
    cache_j.to_parquet(C_JUIZ, index=False)
juiz = cache_j[cache_j.juiz_ok == True].copy()  # noqa: E712
CRIT = ["voz", "clareza", "personalizacao", "respeito"]
juiz[CRIT] = juiz[CRIT].astype(float)
notas = juiz.groupby("origem")[CRIT].mean().round(2)
notas["media"] = notas.mean(axis=1).round(2)
notas


# %%
def kappa(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    if len(set(a)) == 1 and len(set(b)) == 1:
        return None  # sem variação nos dois lados: kappa indefinido
    return float(cohen_kappa_score(a, b))


jj = juiz.dropna(subset=["jev_p_culpa", "jev_p_voz"])
concord = {
    "culpa": {"kappa": kappa(jj.culpa_ou_sensivel, jj.jev_p_culpa >= 0.5),
              "concordancia": float(np.mean(jj.culpa_ou_sensivel.astype(bool) == (jj.jev_p_culpa >= 0.5))),
              "juiz_sim": int(jj.culpa_ou_sensivel.astype(bool).sum()), "jev_sim": int((jj.jev_p_culpa >= 0.5).sum())},
    "voz": {"kappa": kappa(jj.na_voz_da_marca, jj.jev_p_voz >= 0.5),
            "concordancia": float(np.mean(jj.na_voz_da_marca.astype(bool) == (jj.jev_p_voz >= 0.5))),
            "juiz_sim": int(jj.na_voz_da_marca.astype(bool).sum()), "jev_sim": int((jj.jev_p_voz >= 0.5).sum())},
    "n": len(jj)}
concord

# %% [markdown]
# ## 5. Pré-geração em lote e custo
# Com a carteira de 30/09 disponível, estima o custo dos contatáveis antes de rodar e só roda abaixo de US$ 2. Sem a
# carteira, testa a função com 50 clientes da arena (cache à parte, para não misturar com a carteira de 30/09).

# %%
venc = [r for r in todas if r["modelo"] == llm.MODELOS[VENCEDOR]]
custo_msg = float(np.mean([r["custo_usd"] for r in venc]))  # inclui Jev (tom + verificação) e nova tentativa
cart_path = CACHE / "carteira_30_09.parquet"
pregeracao = {"carteira_existe": cart_path.exists()}
if cart_path.exists():
    cart = pd.read_parquet(cart_path)
    n_cont = len(M.contataveis(cart))
    est = M.estimar_custo(n_cont, custo_msg)
    pregeracao.update({"n_contataveis": n_cont, "estimativa_usd": est, "rodou": est <= TETO_RODADA})
    if est <= TETO_RODADA:
        pre = M.pregerar(cart, caminho=M.CACHE_CARTEIRA, modelo=VENCEDOR, custo_medio_usd=custo_msg)
else:
    teste50 = amostra(13, SEMENTE + 1, excluir=set(base20.user_id)).head(50)
    pregeracao.update({"n_teste_arena": len(teste50), "estimativa_usd": M.estimar_custo(len(teste50), custo_msg)})
    pre = M.pregerar(teste50, caminho=C_TESTE_ARENA, modelo=VENCEDOR, custo_medio_usd=custo_msg)
pregeracao.update({"n_geradas": len(pre), "via_template": float((pre.origem == "template").mean()),
                   "revisar_humano": float(pre.revisar_humano.mean()), "custo_real_usd": float(pre.custo_usd.sum()),
                   "custo_medio_usd": float(pre.custo_usd.mean()), "lat_p50_s": float(pre.latencia_s.median())})
pregeracao

# %%
c_all = [r["custo_usd"] for r in venc] + list(pre.custo_usd)
c_med = float(np.mean(c_all))
custo = {"modelo": llm.MODELOS[VENCEDOR], "n_mensagens": len(c_all), "por_mensagem_usd": c_med,
         "por_mil_usd": c_med * 1000, "por_mil_brl": c_med * 1000 * CAMBIO,
         "mes_3000_usd": c_med * MSG_MES, "mes_3000_brl": c_med * MSG_MES * CAMBIO, "linha_roi_brl": LINHA_ROI_BRL,
         "fracao_da_linha_roi": c_med * MSG_MES * CAMBIO / LINHA_ROI_BRL, "cambio": CAMBIO,
         "nota": "inclui Jev (tom + verificação) e a nova tentativa quando há; sem desconto de lote no OpenRouter"}
gasto_rodada = {t: llm.gasto_total(t) - gasto_ini[t] for t in gasto_ini}
gasto_acum = {t: llm.gasto_total(t) for t in gasto_ini}
custo, gasto_acum

# %% [markdown]
# ## Exemplos (um por canal, do modelo vencedor, aprovados sem template)

# %%
exemplos = {}
for canal in ("push", "whatsapp", "email"):
    r = next(x for x in res_mod if x["modelo"] == llm.MODELOS[VENCEDOR] and x["canal"] == canal and x["origem"] == "llm")
    exemplos[canal] = {k: r[k] for k in ("persona", "plano", "oferta", "tom", "assunto", "texto", "cta")}
    print(f"[{canal}] {r['persona']} · {r['oferta']} · tom {r['tom']}\n  {r['assunto']}\n  {r['texto']}\n  CTA: {r['cta']}\n")

# %%
viz.record("genai", {
    "versao_prompt": M.VERSAO_PROMPT,
    "modelo": {"vencedor": llm.MODELOS[VENCEDOR], "motivo": MOTIVO, "regra": "maior aprovação na 1ª tentativa; "
               "empate (≤10 p.p.) → menor custo; empate de custo (±10%) → Haiku",
               "placar": placar.reset_index().to_dict(orient="records"), "n_clientes": len(base20)},
    "guardrails": {"n_saidas_llm": len(det), "taxa_por_regra": taxa_regra.to_dict(),
                   "aprovacao_deterministica_json_valido": float(aprov_det), "aprovacao_final_pos_fallback": float(final_ok),
                   "jev": {"n": len(jev_ok), "sem_culpa": float(jev_ok.culpa_ok.mean()), "na_voz": float(jev_ok.voz_ok.mean()),
                           "confianca_media": float(jev_ok.conf.mean()),
                           "abaixo_limiar": float((jev_ok.conf < M.LIMIAR_CONFIANCA).mean()),
                           "limiar": M.LIMIAR_CONFIANCA}},
    "contrafactuais": {"n": len(cf), "oferta_igual": float(cf.oferta_igual.mean()),
                       "guardrails_ok": float(cf.guardrails_ok.mean()),
                       "mudou_tom_ou_canal": float(cf.mudou_tom_ou_canal.mean()),
                       "texto_mudou": float(cf.texto_mudou.mean()), "similaridade_media": float(cf.similaridade.mean()),
                       "por_atributo": cf.groupby("atributo")[["oferta_igual", "guardrails_ok", "tom_mudou",
                                                               "canal_mudou", "similaridade"]].mean().round(3)
                       .to_dict(orient="index")},
    "juiz": {"modelo": llm.MODELOS[JUIZ], "n": len(juiz), "notas": notas.to_dict(orient="index"),
             "rubrica": "1–5: voz, clareza, personalização, respeito", "kappa_jev": concord},
    "custo": custo, "pregeracao": pregeracao, "gasto_rodada_usd": gasto_rodada, "gasto_acumulado_usd": gasto_acum,
    "exemplos": exemplos,
    "premissas": ["oferta e canal sintéticos de cobertura na arena enquanto a carteira de 30/09 não existe",
                  "texto usa {nome}; tamanho medido com nome de 10 caracteres",
                  f"câmbio R$ {CAMBIO:.2f}/US$; ~{MSG_MES} mensagens/mês",
                  "Jev noul descalibrado neste uso (decisão 34): o limiar de revisão é operacional, não probabilístico"],
})
viz.merge_results()
