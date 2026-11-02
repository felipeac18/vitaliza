# %% [markdown]
# # 06 · Sinais de texto (piloto por regex)
# Primeira leitura dos textos livres, só com expressões regulares, para decidir o que vale extrair com IA na S10
# (objetivo 5). Nada aqui é modelo: são cruzamentos, que apontam suspeitos e não provam causa.

# %%
import sys; sys.path.insert(0, "../src")
import pandas as pd
from vitaliza import io, viz

LESAO = r"les[aã]o|lesion|machuc|fisio|tor[cç]i|doendo|joelho|tornozelo|panturrilha|fascite|repouso|vou ter que dar uma pausa"
INTENCAO = r"dar um tempo do app|pausa nos treinos e no app|cancelei|vou cancelar"
EVENTO = r"prova|maratona|\b10k\b|\b5k\b|\b21k\b|desafio de|viagem|mochil|casamento|formatura|ver[aã]o|\bdia \d|\d{1,2}/\d{1,2}|janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro"

# %% [markdown]
# ## Posts: lesão/pausa × intenção de sair
# Cada autor entra uma vez (primeiro post do tipo), com a assinatura vigente na data do post. Só posts até 02/07/2026,
# para observar 90 dias completos até o corte.

# %%
f = io.tabela("feed_posts"); f["data_hora"] = pd.to_datetime(f.data_hora)
f = f[~f.user_id.isin(io.internos())]
f["intencao"] = f.texto.str.contains(INTENCAO, case=False)
f["lesao"] = f.texto.str.contains(LESAO, case=False) & ~f.intencao
a = io.assinaturas()
x = f.merge(a[["user_id", "inicio", "data_fim"]], on="user_id")
x = x[(x.inicio <= x.data_hora) & (x.data_fim.isna() | (x.data_fim >= x.data_hora.dt.normalize()))]
e = io.eventos()
t = e[e.evento.isin(["renovacao_automatica_desligada", "renovacao_automatica_religada", "renovacao", "assinatura_iniciada"])]
x = pd.merge_asof(x.sort_values("data_hora"), t[["user_id", "data_hora", "evento"]].rename(columns={"data_hora": "ev_t"}).sort_values("ev_t"),
                  left_on="data_hora", right_on="ev_t", by="user_id", direction="backward")
x["renovacao_ligada"] = x.evento.ne("renovacao_automatica_desligada")
x = x[x.data_hora <= pd.Timestamp("2026-07-02 23:59")]
x["sai_90d"] = x.data_fim.notna() & (x.data_fim <= x.data_hora + pd.Timedelta(days=90))

les = x[x.lesao].groupby("user_id").first()
intc = x[x.intencao].groupby("user_id").first()
outros = x[~x.lesao & ~x.intencao & ~x.user_id.isin(les.index) & ~x.user_id.isin(intc.index)].groupby("user_id").first()
res = pd.DataFrame({
    "grupo": ["lesão ou pausa", "intenção de sair", "demais autores"],
    "autores": [len(les), len(intc), len(outros)],
    "renovacao_ligada_no_post": [les.renovacao_ligada.mean(), intc.renovacao_ligada.mean(), outros.renovacao_ligada.mean()],
    "sai_90d": [les.sai_90d.mean(), intc.sai_90d.mean(), outros.sai_90d.mean()]}); res

# %% [markdown]
# Leitura: o post de lesão chega **antes** da decisão (renovação ainda ligada) e precede mais saídas: é sinal de
# prevenção. O post de "intenção de sair" chega quase sempre **depois** do desligamento: é eco, não entra na prevenção.

# %%
intencao_depois_desligar = 1 - float(x[x.intencao].renovacao_ligada.mean())

# %% [markdown]
# ## Onboarding: objetivo com evento e prazo

# %%
o = io.tabela("onboarding")
o = o[~o.user_id.isin(io.internos())]
obj = o.objetivo_texto.fillna("").str.strip()
util = obj.str.len() > 3
evento = obj.str.contains(EVENTO, case=False)
onb = {"respostas": int(len(o)), "objetivo_util_pct": float(util.mean()), "objetivo_evento_pct": float(evento.mean()),
       "objetivo_evento_pct_entre_uteis": float(evento[util].mean())}
onb

# %%
viz.record("texto", {
    "posts_lesao_autores": int(len(les)), "posts_lesao_renovacao_ligada_pct": float(les.renovacao_ligada.mean()),
    "posts_lesao_sai_90d": float(les.sai_90d.mean()),
    "posts_intencao_autores": int(len(intc)), "posts_intencao_sai_90d": float(intc.sai_90d.mean()),
    "posts_intencao_depois_desligar_pct": intencao_depois_desligar,
    "posts_demais_autores": int(len(outros)), "posts_demais_sai_90d": float(outros.sai_90d.mean()),
    **{f"onboarding_{k}": v for k, v in onb.items()},
    "metodo": "regex (piloto); 1 autor por grupo; posts até 02/07/2026; saída = data_fim em até 90 dias do post",
})
