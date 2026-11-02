# %% [markdown]
# # 07 · Piloto de extração do onboarding (objetivo 5)
# Prepara a extração por LLM (Claude Haiku 5.5, Batch) e mede o baseline por regex. **Nenhuma API é chamada**:
# as chaves só entram na S10. Os rótulos manuais são feitos pelo grupo na planilha
# `outputs/piloto/onboarding_50_para_rotular.csv`; a avaliação abaixo fica "pendente" até lá.
#
# Esquema, regex, prompt e custo moram em `src/vitaliza/extracao.py`.

# %%
import sys; sys.path.insert(0, "../src")
import json
from pathlib import Path
import pandas as pd
from vitaliza import io, viz, asof
from vitaliza import extracao as ex

SEMENTE = 20261102
N_POS, N_NEG = 20, 30
CAMBIO = 5.50          # R$/US$: premissa ilustrativa; trocar pelo câmbio do dia na S10
N_ATIVAS_ENUNCIADO = 14_753
PILOTO = io.REPO / "outputs" / "piloto"; PILOTO.mkdir(parents=True, exist_ok=True)
CSV = PILOTO / "onboarding_50_para_rotular.csv"

# %% [markdown]
# ## Base e regex na base inteira
# Sem contas internas. O regex novo separa motivo (categoria) de evento, resolve a data em relação a `respondido_em`
# e não conta "baixar meu tempo nos 10k" como evento (o regex do notebook 06 contava).

# %%
o = io.tabela("onboarding")
o = o[~o.user_id.isin(io.internos())].reset_index(drop=True)
R = ex.extrair_regex_df(o)
b = pd.concat([o, R], axis=1)
len(b)

# %%
EVENTO_06 = (r"prova|maratona|\b10k\b|\b5k\b|\b21k\b|desafio de|viagem|mochil|casamento|formatura|ver[aã]o|\bdia \d|"
             r"\d{1,2}/\d{1,2}|janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro")
cat = b.regex_objetivo_categoria
cobertura = {
    "respostas": int(len(b)),
    "objetivo_util_pct": float((~cat.isin(["vazio"])).mean()),
    "objetivo_classificado_pct": float(cat.notna().mean()),
    "objetivo_util_sem_categoria_pct": float(cat.isna().mean()),
    "evento_pct": float(b.regex_tipo_evento.notna().mean()),
    "evento_com_prazo_pct": float(b.regex_tem_evento_com_prazo.mean()),
    "evento_regex_06_pct": float(b.objetivo_texto.fillna("").str.contains(EVENTO_06, case=False).mean()),
    "dias_numericos_pct": float(b.regex_dias_por_semana_num.notna().mean()),
    "canal_informativo_pct": float((~b.regex_canal_conheceu.isin(["vazio", "outro"])).mean()),
    "canal_outro_pct": float(b.regex_canal_conheceu.eq("outro").mean()),
}
pd.Series(cobertura)

# %%
dist = {c: b[f"regex_{c}"].value_counts(dropna=False, normalize=True).round(4) for c in
        ["objetivo_categoria", "tipo_evento", "canal_conheceu"]}
pd.concat(dist, axis=1)

# %% [markdown]
# ## Amostra de 50 para rótulo manual
# Estratificada pelo regex: ~20 com evento detectado e ~30 sem. Semente fixa. Os 3 exemplos do few-shot ficam de fora.
# A ordem final é embaralhada para o grupo não rotular em blocos.

# %%
pool = b[~b.onboarding_id.isin(ex.FEW_SHOT_IDS)]
pos = pool[pool.regex_tipo_evento.notna()].sample(N_POS, random_state=SEMENTE)
neg = pool[pool.regex_tipo_evento.isna()].sample(N_NEG, random_state=SEMENTE)
amostra = pd.concat([pos.assign(estrato="regex_evento"), neg.assign(estrato="regex_sem_evento")])
amostra = amostra.sample(frac=1, random_state=SEMENTE).reset_index(drop=True)

base_cols = ["onboarding_id", "user_id", "respondido_em", "objetivo_texto", "como_conheceu", "dias_por_semana"]
regex_cols = [f"regex_{c}" for c in ex.CAMPOS]
planilha = amostra[base_cols + ["estrato"] + regex_cols].copy()
for pref in ("manual_", "llm_"):
    for c in ex.CAMPOS:
        planilha[pref + c] = ""
planilha["manual_obs"] = ""

# não sobrescreve rótulos já feitos pelo grupo
ja_rotulado = CSV.exists() and pd.read_csv(CSV, dtype=str)["manual_objetivo_categoria"].notna().any()
if not ja_rotulado:
    planilha.to_csv(CSV, index=False, encoding="utf-8-sig")
print("rótulos manuais já existentes; CSV preservado" if ja_rotulado else f"gravado {CSV.name}")
planilha[["estrato"]].value_counts()

# %%
dist_amostra = {
    "estrato": planilha.estrato.value_counts().to_dict(),
    "regex_objetivo_categoria": planilha.regex_objetivo_categoria.fillna("(nao_decidiu)").value_counts().to_dict(),
    "regex_tipo_evento": planilha.regex_tipo_evento.fillna("(nenhum)").value_counts().to_dict(),
    "regex_canal_conheceu": planilha.regex_canal_conheceu.value_counts().to_dict(),
    "regex_tem_evento_com_prazo": int(planilha.regex_tem_evento_com_prazo.sum()),
}
dist_amostra

# %%
planilha[["respondido_em", "objetivo_texto", "regex_objetivo_categoria", "regex_tipo_evento", "regex_data_evento"]]

# %% [markdown]
# ## Prompt
# System em pt-BR com o esquema e as convenções de data, 3 exemplos few-shot reais (turnos user/assistant)
# e o turno do usuário. Saída: JSON estrito, validado por `ex.validar`.

# %%
(PILOTO / "prompt_extracao.md").write_text(ex.prompt_markdown(), encoding="utf-8")
exemplo = ex.montar_mensagens(*planilha.loc[0, ["respondido_em", "objetivo_texto", "como_conheceu", "dias_por_semana"]])
print(exemplo["messages"][-1]["content"])

# %% [markdown]
# ## Tokens e custo
# Premissas: **~4 caracteres por token** (aproximação; o tokenizador real só na S10); preço do Haiku 5.5 do plano
# elevado (**US$ 0,10 / 0,50 por MTok** de entrada/saída, conferido em 02/11/2026); **Batch pela metade**;
# câmbio **R$ 5,50/US$** (ilustrativo, parâmetro). Cada requisição leva system + few-shot + a resposta; não conto
# cache de prompt (que baratearia ainda mais). Saída ≈ o JSON do esquema.

# %%
fixo = ex.montar_mensagens("2026-01-01", "", "", "")
tok_fixo = ex.tokens_aprox(fixo["system"]) + sum(ex.tokens_aprox(m["content"]) for m in fixo["messages"][:-1])
tok_user = b.apply(lambda r: ex.tokens_aprox(ex.montar_user(r.respondido_em, r.objetivo_texto, r.como_conheceu,
                                                             r.dias_por_semana)), axis=1)
tok_out = planilha[regex_cols].rename(columns=lambda c: c[6:]).apply(
    lambda r: ex.tokens_aprox(json.dumps({k: (None if pd.isna(v) else (bool(v) if k == "tem_evento_com_prazo" else
                                          (int(v) if k == "dias_por_semana_num" else v))) for k, v in r.items()},
                                         ensure_ascii=False)), axis=1)
TOK_IN = float(tok_fixo + tok_user.mean())
TOK_OUT = float(tok_out.mean())
print(f"tokens fixos {tok_fixo} | usuário médio {tok_user.mean():.1f} | entrada/req {TOK_IN:.0f} | saída/req {TOK_OUT:.0f}")

# %%
ativos = asof.ativos_em("2026-10-01")
n_ativas_onb = int(o.user_id.isin(ativos.user_id).sum())
cenarios = {
    "base_inteira": len(b),
    "ativas_14753": N_ATIVAS_ENUNCIADO,
    "piloto_50": len(planilha),
}
custos = {f"{k}_{'batch' if bt else 'sem_batch'}": ex.estimar_custo(n, TOK_IN, TOK_OUT, batch=bt, cambio=CAMBIO)
          for k, n in cenarios.items() for bt in (True, False)}
tab_custo = pd.DataFrame(custos).T[["n_textos", "batch", "usd", "brl", "usd_por_mil_textos"]]
print(f"respostas de onboarding de assinantes ativos em 01/10/2026: {n_ativas_onb} (custo usa {N_ATIVAS_ENUNCIADO})")
tab_custo

# %% [markdown]
# Leitura: mesmo sem Batch e sem cache, a base inteira custa poucos reais. A GenAI é irrelevante no P&L; o que decide
# o escopo do objetivo 5 é o **acerto** do LLM contra o rótulo manual, não o preço.

# %% [markdown]
# ## Avaliação (pronta; roda quando o grupo preencher `manual_*` e a S10 preencher `llm_*`)
# Acerto por campo e da linha inteira, só nas linhas com `manual_objetivo_categoria` preenchida. Datas comparadas
# exatas (AAAA-MM-DD); célula vazia = null.

# %%
rot = pd.read_csv(CSV, dtype=str, encoding="utf-8-sig")
aval = {"regex_x_manual": ex.avaliar(rot, "regex", "manual"), "llm_x_manual": ex.avaliar(rot, "llm", "manual")}
for k, v in aval.items():
    print(k, "->", v if isinstance(v, str) else "\n" + v.to_string(index=False))

# %%
def _aval_json(v):
    return v if isinstance(v, str) else {r.campo: round(r.acerto, 4) for r in v.itertuples()}

viz.record("extracao", {
    "amostra_n": int(len(planilha)), "amostra_semente": SEMENTE,
    "amostra_estratos": dist_amostra["estrato"], "amostra_distribuicao_regex": dist_amostra,
    "amostra_exclui_few_shot": ex.FEW_SHOT_IDS,
    "cobertura_regex_base": cobertura,
    "tokens": {"entrada_por_req": round(TOK_IN, 1), "saida_por_req": round(TOK_OUT, 1), "fixo_system_fewshot": int(tok_fixo),
               "usuario_medio": round(float(tok_user.mean()), 1)},
    "custo": {k: {"usd": v["usd"], "brl": v["brl"], "n_textos": v["n_textos"], "batch": v["batch"]} for k, v in custos.items()},
    "onboarding_de_ativos_01_10_2026": n_ativas_onb,
    "premissas": {
        "modelo": ex.MODELO,
        "preco_usd_por_mtok": {"entrada": ex.PRECO_IN_POR_MTOK, "saida": ex.PRECO_OUT_POR_MTOK,
                               "fonte": "02_Plano_Elevado.md, seção 4 (preço oficial conferido em 02/11/2026)"},
        "batch": "Message Batches API = 50% do preço",
        "cambio_brl_por_usd": CAMBIO, "cambio_obs": "ilustrativo; parâmetro de estimar_custo",
        "tokens": "chars/4; 1 requisição por resposta com system + 3 few-shot; sem cache de prompt",
        "convencao_datas": "dia/mês sem ano = próxima ocorrência; em/até <mês> = dia 15; começo 05, meados 15, fim 25; "
                           "daqui N semanas = 7N dias; verão sem data = 21/12",
    },
    "avaliacao": {k: _aval_json(v) for k, v in aval.items()},
    "status": "rótulos manuais pendentes; LLM pendente (chave só na S10)",
    "arquivos": ["outputs/piloto/onboarding_50_para_rotular.csv", "outputs/piloto/prompt_extracao.md"],
})
