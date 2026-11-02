# %% [markdown]
# # 13 · Avaliação da camada generativa: mensagens de retenção, guardrails e custo
# A regra π decide **se** contatar, **qual oferta** e **qual canal**; a GenAI decide só **como falar**
# (`src/vitaliza/mensagens.py`). Este notebook mede:
#
# 1. **Modelo gerador:** Claude Haiku 5.5 × GPT-6 Luna em 20 clientes, pela taxa de aprovação nos guardrails e pelo custo.
# 2. **Guardrails determinísticos em 100%** das saídas do LLM (todas as tentativas): aprovação por regra.
# 3. **20 pares contrafactuais:** mesmo cliente com um atributo trocado (persona, canal ou plano). A oferta não pode mudar.
# 4. **30 avaliações cegas** por um juiz LLM de outra família (Gemini), com 10 templates fixos misturados; kappa juiz × Jev.
# 5. **Formatos v3** (n pequeno): emojis, duas versões por cliente (canal da π e alternativo) e roteiro de ligação do CS.
# 6. **Pré-geração real** na carteira de 30/09 (`mensagens.pregerar_v2`), com estimativa antes, seleção neutra entre
#    braços, custo por mil e projeção de ~3.000 mensagens/mês ao lado da linha de R$ 500/mês.
#
# Premissas:
# - As seções 1 a 5 usam a arena (coorte de 31/07) com **oferta e canal sintéticos de cobertura** (rodízio entre
#   desafio, cupom e conteúdo e entre os canais). Não é a π: serve para testar todas as combinações. A seção 6 usa a
#   carteira real de 30/09.
# - Emojis: o README da marca proíbe ícones em emoji no **design gráfico**; o texto das mensagens pode ter até 2, da
#   lista de permitidos (pedido do Felipe, 02/11).
# - O prompt recebe a faixa de risco (tercil de p no público) e os fatores SHAP de comportamento **só como contexto**.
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
C_JUIZ = CACHE / f"genai_juiz_{M.VERSAO_PROMPT}.parquet"  # juiz refeito a cada versão do prompt
CAMBIO = 5.50            # R$/US$ (mesmo do notebook 10)
MSG_MES = 3_000          # volume mensal do plano (seção 4)
LINHA_ROI_BRL = 500      # linha conservadora de GenAI no ROI
TETO_RODADA = 2.0
SEMENTE = 42
OFERTAS_T = ["desafio", "cupom", "conteudo"]
CANAIS_T = ["push", "whatsapp", "email"]
PERSONAS = list(M.PERSONAS)
gasto_ini = {t: llm.gasto_total(t) for t in ("genai_teste", "genai_avaliacao", "genai_pregeracao", "genai_pregeracao_v2")}

arena = pd.read_parquet(CACHE / "arena_teste.parquet")
arena["faixa_risco"] = M.faixas_risco(arena, "p_lgbm_recal", "publico")  # contexto do preditivo para o prompt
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
# ## 5. Novos formatos (v3): emojis, duas versões por cliente e roteiro de ligação do CS
# n pequeno, para não gastar: 12 clientes da arena, 3 por canal da π (e-mail, push, WhatsApp e ligação do CS), cada um
# com a versão principal e a alternativa (`gerar_versoes`; alternativa como na carteira: e-mail → push,
# WhatsApp → e-mail, ligação → WhatsApp). Mede a aprovação por regra, incluindo **emojis** e **estrutura do roteiro**.

# %%
ALT_CARTEIRA = {"e-mail": "push", "whatsapp": "e-mail", "ligacao_cs": "whatsapp", "push": "e-mail"}
novos = amostra(3, SEMENTE + 2, excluir=set(base20.user_id)).head(12).copy()
novos["canal"] = ["e-mail", "push", "whatsapp", "ligacao_cs"] * 3
novos["canal_alternativo"] = novos["canal"].map(ALT_CARTEIRA)
novos.loc[novos.canal == "ligacao_cs", "oferta"] = "desafio"  # na carteira, a ligação leva o desafio
ped_v3 = []
for _, r in novos.iterrows():
    ped_v3.append({"linha": r, "modelo": VENCEDOR, "rodada": "v3_principal", "versao": "principal"})
    ped_v3.append({"linha": r, "modelo": VENCEDOR, "rodada": "v3_alternativa", "versao": "alternativa",
                   "canal": r["canal_alternativo"]})
res_v3 = M.gerar_lote(ped_v3, C_AVAL, "genai_avaliacao", workers=8, teto_usd=TETO_RODADA)
saidas_v3 = [(r, t) for r in res_v3 for t in r["tentativas"]]
det_v3 = pd.DataFrame([{"canal": r["canal"], **({k: v for k, v in t["guardrails"].items() if not k.startswith("jev_")}
                                                if "guardrails" in t else {"json_valido": False})}
                       for r, t in saidas_v3])
regras_v3 = [c for c in det_v3.columns if c != "canal"]
taxa_v3 = det_v3[regras_v3].apply(lambda s: s.dropna().astype(bool).mean()).round(3)
fin_v3 = pd.DataFrame([{"canal": r["canal"], "versao": r.get("versao"), "origem": r["origem"],
                        "aprovado_1a": r["aprovado_1a"], "revisar_humano": r["revisar_humano"],
                        "n_emojis": len(r["emojis"]), "tamanho": M._len_com_nome(r["texto"]) if r["canal"] != "ligacao_cs"
                        else sum(M._len_com_nome(x) for x in M._roteiro_partes(r)), "custo_usd": r["custo_usd"]}
                       for r in res_v3])
emoji_ok = det_v3[["emoji_quantidade", "emoji_permitidos"]].dropna().astype(bool).all(axis=1)
print(len(det_v3), "saídas do LLM v3; aprovação dos emojis:", round(emoji_ok.mean(), 3))
fin_v3.groupby("canal").agg(n=("canal", "size"), aprov_1a=("aprovado_1a", "mean"), template=("origem", lambda s: (s == "template").mean()),
                            revisar=("revisar_humano", "mean"), emojis=("n_emojis", "mean"), tamanho_max=("tamanho", "max"),
                            custo=("custo_usd", "mean")).round(3)

# %%
taxa_v3

# %% [markdown]
# ## 6. Pré-geração na carteira real de 30/09 (v2)
# **Escopo:** ~3.000 clientes com mensagem escrita pela GenAI (1.000 por fila P1 e P2, toda a fila R de WhatsApp e os
# roteiros de ligação do CS), cada um com a versão principal e a alternativa. **Os demais contatos recebem template
# seguro** por oferta × canal.
#
# **Seleção neutra entre braços** (revisor 4, item 7): em cada fila, a cota é dividida entre os braços do experimento na
# proporção do tamanho de cada um, e dentro do braço a ordem é por p_churn (p não depende do braço). Antes, a seleção por
# ganho cobria 20% do braço A do E1 e 11% do braço B. Estima o custo antes; acima de US$ 2, só a principal para todos e
# a alternativa para os 300 primeiros de cada fila.

# %%
cart = pd.read_parquet(CACHE / "carteira_30_09.parquet")
# custo médio por mensagem no formato novo (inclui Jev e nova tentativa): o do próprio lote, se já houver, senão o da seção 5
custo_v3 = (float(pd.read_parquet(M.CACHE_CARTEIRA_V2).custo_usd.mean()) if M.CACHE_CARTEIRA_V2.exists()
            else float(fin_v3.custo_usd.mean()))
pre, info_pre = M.pregerar_v2(cart, custo_medio_usd=custo_v3, workers=16)
info_pre

# %%
assert pre is not None, f"pré-geração não rodou: {info_pre}"
cartf = M.com_fatos(cart)
cont = M.contataveis(cartf)
sel = M.selecionar_v2(cartf)
cobertura = (sel["experimento"].fillna("").replace("", "sem experimento").value_counts()
             / cont["experimento"].fillna("").replace("", "sem experimento").value_counts()).dropna().round(3)
prin = pre[pre.versao == "principal"]
pregeracao = {
    "arquivo": "outputs/cache/mensagens_30_09_v2.parquet", "plano": info_pre["plano"],
    "estimativa_total_usd": info_pre[info_pre["plano"]]["estimativa_total_usd"], "estimativa_antes": info_pre,
    "escopo": ("GenAI escreve a mensagem de ~3.000 clientes (1.000 por fila P1 e P2, toda a fila R de WhatsApp e os "
               "roteiros de ligação do CS), com versão principal e alternativa; os demais contatos recebem template "
               "seguro por oferta × canal"),
    "selecao": "neutra entre braços: cota proporcional ao braço dentro da fila; p_churn decrescente dentro do braço",
    "n_clientes": int(prin.user_id.nunique()), "n_mensagens": len(pre),
    "por_versao": pre.versao.value_counts().to_dict(), "por_fila": prin.fila.value_counts().to_dict(),
    "por_canal": pre.canal.value_counts().to_dict(), "n_contataveis": len(cont),
    "cobertura_por_braco": cobertura.to_dict(),
    "aprovacao_1a": float(pre.aprovado_1a.mean()), "revisar_humano": float(pre.revisar_humano.mean()),
    "n_template": int((pre.origem == "template").sum()), "taxa_template": float((pre.origem == "template").mean()),
    "custo_total_usd": float(pre.custo_usd.sum()), "custo_por_mil_usd": float(pre.custo_usd.mean() * 1000),
    "custo_por_mil_brl": float(pre.custo_usd.mean() * 1000 * CAMBIO), "lat_p50_s": float(pre.latencia_s.median()),
    "emojis_media": float(pre.emojis.map(len).mean()),
}
gr = pd.DataFrame(list(pre.guardrails))
pregeracao["guardrails_final"] = gr.apply(lambda s: s.dropna().astype(bool).mean()).round(4).to_dict()
pregeracao

# %%
c_med = float(pre.custo_usd.mean())
custo = {"modelo": llm.MODELOS[VENCEDOR], "n_mensagens": len(pre), "por_mensagem_usd": c_med,
         "por_mil_usd": c_med * 1000, "por_mil_brl": c_med * 1000 * CAMBIO,
         "mes_3000_usd": c_med * MSG_MES, "mes_3000_brl": c_med * MSG_MES * CAMBIO, "linha_roi_brl": LINHA_ROI_BRL,
         "fracao_da_linha_roi": c_med * MSG_MES * CAMBIO / LINHA_ROI_BRL, "cambio": CAMBIO,
         "nota": "pré-geração real de 30/09; inclui Jev (tom + verificação) e a nova tentativa; sem desconto de lote"}
gasto_rodada = {t: llm.gasto_total(t) - gasto_ini[t] for t in gasto_ini}
gasto_acum = {t: llm.gasto_total(t) for t in gasto_ini}
custo, gasto_acum

# %% [markdown]
# ## Exemplos reais da carteira (coerentes com a π, 3 personas diferentes)
# P1 com desafio por e-mail ou push; E1-B com cupom; R com WhatsApp no E2.

# %%
p_llm = prin[prin.origem == "llm"]
criterios = [("P1_desafio", (p_llm.fila == "P1") & (p_llm.oferta == "desafio") & p_llm.canal.isin(["email", "push"])
              & (p_llm.experimento == "E1-A")),
             ("E1B_cupom", (p_llm.experimento == "E1-B") & (p_llm.oferta == "cupom")),
             ("R_E2_whatsapp", (p_llm.fila == "R") & (p_llm.experimento == "E2-WhatsApp") & (p_llm.canal == "whatsapp"))]
exemplos_reais, usadas = {}, set()
for nome, filtro in criterios:
    cand = p_llm[filtro & ~p_llm.persona.isin(usadas) & ~p_llm.revisar_humano]
    if not len(cand):
        cand = p_llm[filtro & ~p_llm.persona.isin(usadas)]
    r = cand.sort_values("user_id").iloc[0]
    usadas.add(r.persona)
    exemplos_reais[nome] = {k: (r[k] if not isinstance(r[k], (np.floating, np.integer)) else r[k].item())
                            for k in ("user_id", "fila", "experimento", "persona", "plano", "oferta", "canal", "tom",
                                      "assunto", "texto", "cta", "revisar_humano")}
    exemplos_reais[nome]["contexto_modelo"] = r["contexto_modelo"]
cs_ex = prin[(prin.canal == "ligacao_cs") & (prin.origem == "llm")].sort_values("user_id").iloc[0]
exemplos_reais["roteiro_cs"] = {"user_id": cs_ex.user_id, "persona": cs_ex.persona, "experimento": cs_ex.experimento,
                                "oferta": cs_ex.oferta, "roteiro": cs_ex.roteiro}
for k, v in exemplos_reais.items():
    print(f"[{k}] {v.get('persona')} · {v.get('oferta')} · {v.get('canal', 'ligacao_cs')}\n  {v.get('assunto') or ''}\n"
          f"  {v.get('texto') or v.get('roteiro')}\n")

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
    "formatos_v3": {"n_clientes": len(novos), "n_saidas_llm": len(det_v3), "taxa_por_regra": taxa_v3.to_dict(),
                    "aprovacao_emojis": float(emoji_ok.mean()),
                    "por_canal": fin_v3.groupby("canal").agg(aprov_1a=("aprovado_1a", "mean"),
                                                             emojis=("n_emojis", "mean"),
                                                             tamanho_max=("tamanho", "max")).round(3)
                    .to_dict(orient="index"),
                    "regra_emoji": "até 2 no push, WhatsApp e corpo do e-mail; 0 no assunto e no roteiro de CS; só a "
                                   "lista de permitidos (movimento e conquista)",
                    "nota_marca": "o README proíbe ícones em emoji no design gráfico, não no texto das mensagens"},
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
    "exemplos_reais": exemplos_reais,
    "premissas": ["seções 1–5 usam a arena (coorte de 31/07) com oferta e canal sintéticos de cobertura; a seção 6 usa a "
                  "carteira real de 30/09",
                  "texto usa {nome}; tamanho medido em UTF-16 com nome de 10 caracteres",
                  f"câmbio R$ {CAMBIO:.2f}/US$; ~{MSG_MES} mensagens/mês",
                  "Jev noul descalibrado neste uso (decisão 34): o limiar de revisão é operacional, não probabilístico",
                  "o prompt recebe faixa de risco e fatores SHAP de comportamento só como contexto; o guardrail de "
                  "jargão bloqueia a citação"],
})
viz.merge_results()
