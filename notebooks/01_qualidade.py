# %% [markdown]
# # 01 · Qualidade dos dados
# Conferência de cada arquivo do data room antes de qualquer conta. Ninguém limpou os dados na exportação
# (dicionário, seção 01): fusos, formatos de valor e grafias de categoria variam por sistema de origem.
# Cada problema encontrado vira uma regra em `src/vitaliza/io.py`.

# %%
import sys; sys.path.insert(0, "../src")
import pandas as pd, numpy as np, altair as alt
from vitaliza import io, viz

# %% [markdown]
# ## Inventário: linhas por arquivo contra o dicionário

# %%
esperado = {"usuarios": 64948, "assinaturas": 32643, "amizades": 113480, "campanha_ago26": 14120,
            "eventos_assinatura": 275565, "pagamentos": 165548, "uso_mensal": 591662, "onboarding": 63929,
            "pesquisa_saida": 643, "feed_posts": 119309, "tickets_suporte": 4422}
inv = []
for k, n in esperado.items():
    df = io.tabela(k, low_memory=False)
    inv.append({"arquivo": k, "linhas": len(df), "esperado": n, "bate": len(df) == n,
                "colunas": df.shape[1], "nulos_pct": float(df.isna().mean().mean())})
atv = io.atividades()
inv.append({"arquivo": "atividades.parquet", "linhas": len(atv), "esperado": 1254475, "bate": len(atv) == 1254475,
            "colunas": atv.shape[1] - 1, "nulos_pct": float(atv.isna().mean().mean())})
inv = pd.DataFrame(inv); inv

# %% [markdown]
# ## Fusos horários
# Lojas mandam UTC com "Z"; o site grava em horário de Brasília. Lido cru, um evento de 30/09 às 21h (BRT)
# vira 01/10 00h e sai do corte.

# %%
e_brt, e_raw = io.eventos(), io.eventos(bruto=True)
fuso_30_09 = int(((e_brt.data_hora.dt.strftime("%Y-%m-%d") == "2026-09-30") &
                  (e_raw.data_hora.dt.strftime("%Y-%m-%d") == "2026-10-01")).sum())
pct_utc = float(e_raw.data_hora_raw.str.endswith("Z").mean())
print("eventos de 30/09 (BRT) que caem em 01/10 se lidos crus:", fuso_30_09, "| % eventos em UTC:", round(pct_utc, 3))

# %% [markdown]
# Garmin grava em UTC **sem** "Z". A evidência é a hora média de início: Garmin cru fica ~2,4h depois do app.
# Depois de converter, as duas origens se alinham.

# %%
raw_h = pd.to_datetime(atv.inicio_raw, format="mixed")
hora = pd.DataFrame({"origem": atv.origem, "hora_crua": raw_h.dt.hour + raw_h.dt.minute / 60,
                     "hora_brt": atv.inicio.dt.hour + atv.inicio.dt.minute / 60})
hora_media = hora.groupby("origem")[["hora_crua", "hora_brt"]].mean().round(2); hora_media

# %% [markdown]
# ## Formatos e categorias

# %%
p = io.pagamentos()
valor_fmt_br = int(p.valor_raw.str.strip().str.startswith("R$").sum())
valores = p.valor.abs().round(2).value_counts().sort_index()
u = io.usuarios()
sexo_grafias = u.sexo_raw.value_counts(dropna=False)
tipos_en = pd.read_parquet(io.DATA / "atividades.parquet", columns=["tipo"]).tipo.isin(io.TIPO_PT).sum()
print("cobranças em 'R$ 34,90':", valor_fmt_br, "| valores distintos após limpeza:", valores.to_dict())
print("grafias de sexo:", sexo_grafias.to_dict()); print("treinos com tipo em inglês:", tipos_en)

# %% [markdown]
# **Não há cobrança com desconto em `pagamentos`.** Os únicos valores são 34,90, 39,90, 239,90 e 299,90
# (e seus estornos). O cupom de agosto (30% por 3 meses = R$ 27,93) nunca foi cobrado: o resgate é premissa.

# %%
desconto = p[p.valor.abs().round(2).isin([27.93, 24.43])]
print("cobranças com valor de cupom:", len(desconto))

# %% [markdown]
# ## Contas internas e duplicidades

# %%
a_all = io.assinaturas(incluir_internos=True)
ativas = int((a_all.status_atual == "ativa").sum())
ativas_int = int(((a_all.status_atual == "ativa") & (a_all.canal_aquisicao == "interno")).sum())
dup_user = int(a_all.user_id.duplicated().sum())
print("ativas no retrato:", ativas, "| internas:", ativas_int, "| base:", ativas - ativas_int, "| user_id duplicado em assinaturas:", dup_user)

# %%
viz.record("qualidade", {
    "inventario": inv.to_dict("records"),
    "eventos_30_09_viram_01_10_crus": fuso_30_09,
    "pct_eventos_utc": pct_utc,
    "hora_media_treino": hora_media.to_dict(),
    "cobrancas_formato_rs": valor_fmt_br,
    "cobrancas_valor_cupom": int(len(desconto)),
    "valores_distintos": [float(v) for v in valores.index],
    "sexo_grafias": {str(k): int(v) for k, v in sexo_grafias.items()},
    "treinos_tipo_ingles": int(tipos_en),
    "ativas_retrato": ativas, "ativas_internas": ativas_int, "base_ativa": ativas - ativas_int,
})
