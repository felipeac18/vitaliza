"""Features de comportamento por assinante numa data de corte (sem olhar o futuro).

Regra: só entram dados com data < corte. O uso mensal entra pelos 3 meses-calendário completos antes do
corte (corte 01/08 -> mai, jun, jul). Mês sem linha em uso_mensal = zero uso.
Plano e canal de cobrança NÃO são features (são rótulos de público, ver plano elevado, seção 6).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import asof, io

# Variáveis que entram no k-means (as demais são descritivas)
KMEANS_VARS = ["dias_ativos_mes", "tendencia", "minutos_mes", "pct_ar_livre", "sessoes_app_mes",
               "conexoes", "posts_3m", "treinos_companhia_3m"]
# Transformação: log1p nas contagens; proporções e tendência ficam na escala original
LOG_VARS = ["dias_ativos_mes", "minutos_mes", "sessoes_app_mes", "conexoes", "posts_3m", "treinos_companhia_3m"]
AR_LIVRE = {"corrida", "caminhada", "pedal"}  # forca, funcional, yoga e hiit = treino em vídeo/indoor

ROTULO = {"dias_ativos_mes": "Dias ativos/mês", "tendencia": "Tendência (último mês)",
          "minutos_mes": "Minutos/mês", "pct_ar_livre": "% ao ar livre", "sessoes_app_mes": "Sessões no app/mês",
          "conexoes": "Conexões (seguidores + seguindo)", "posts_3m": "Posts no feed (3 meses)",
          "treinos_companhia_3m": "Treinos com companhia (3 meses)", "pct_companhia": "% treinos com companhia", "relogio": "Relógio conectado"}


def features_em(corte) -> pd.DataFrame:
    """Uma linha por assinante ativo em `corte` (asof.status_em), com features de comportamento."""
    corte = pd.Timestamp(corte)
    s = asof.status_em(corte)[["user_id", "plano", "publico", "tempo_casa_meses", "renovacao_ligada"]]
    ids = set(s["user_id"])
    fim = corte.to_period("M") - 1  # último mês completo antes do corte
    meses = pd.period_range(fim - 2, fim, freq="M")
    ini3 = meses[0].start_time

    # --- treinos: atividades.parquet (todas as origens). uso_mensal.csv conta só treinos gravados no app
    # (assinante com Garmin/Apple Watch aparece com ~5 treinos em 3 meses no uso_mensal e ~27 no parquet),
    # então frequência, minutos e mix vêm do parquet; do uso_mensal só sai sessoes_app.
    at = io.atividades()
    at = at[(at["inicio"] >= ini3) & (at["inicio"] < corte) & at["user_id"].isin(ids)].copy()
    at["mes"] = at["inicio"].dt.to_period("M")
    at["dia"] = at["inicio"].dt.normalize()
    at["ar_livre"] = at["tipo"].isin(AR_LIVRE)
    idx = pd.Index(sorted(ids), name="user_id")
    dias = at.groupby(["user_id", "mes"])["dia"].nunique().unstack(fill_value=0).reindex(
        index=idx, columns=meses, fill_value=0)
    ga = at.groupby("user_id")
    f = pd.DataFrame(index=idx)
    f["dias_ativos_mes"] = dias.mean(axis=1)
    f["dias_ult_mes"] = dias[fim]
    # tendência: log da razão (dias no último mês + 1) / (média de 3 meses + 1); 0 = estável, < 0 = caindo
    f["tendencia"] = np.log((f["dias_ult_mes"] + 1) / (f["dias_ativos_mes"] + 1))
    f["minutos_mes"] = ga["duracao_min"].sum().reindex(idx, fill_value=0) / 3
    f["treinos_3m"] = ga.size().reindex(idx, fill_value=0)
    f["ar_livre_3m"] = ga["ar_livre"].sum().reindex(idx, fill_value=0)
    f["pct_ar_livre"] = (f["ar_livre_3m"] / f["treinos_3m"]).where(f["treinos_3m"] > 0)
    f["treinos_companhia_3m"] = ga["treino_com"].count().reindex(idx, fill_value=0)
    f["pct_companhia"] = (f["treinos_companhia_3m"] / f["treinos_3m"]).where(f["treinos_3m"] > 0)
    # zero treino nos 2 últimos meses completos (ex.: jun–jul para o corte 01/08)
    f["zero_treino_2m"] = dias[meses[-2:]].sum(axis=1).eq(0).astype(int)

    # --- sessões no app (uso_mensal; mês sem linha = 0)
    um = io.uso_mensal()
    um = um[um["mes"].isin(meses) & um["user_id"].isin(ids)]
    f["sessoes_app_mes"] = um.groupby("user_id")["sessoes_app"].sum().reindex(idx, fill_value=0) / 3

    # --- social: grafo de amizades com desde < corte
    am = io.tabela("amizades", parse_dates=["desde"])
    am = am[am["desde"] < corte]
    f["seguidores"] = am.groupby("seguido_id").size().reindex(f.index, fill_value=0)
    f["seguindo"] = am.groupby("seguidor_id").size().reindex(f.index, fill_value=0)
    f["conexoes"] = f["seguidores"] + f["seguindo"]

    # --- posts no feed nos 3 meses antes do corte
    fp = io.tabela("feed_posts", usecols=["user_id", "data_hora"])
    fp["data_hora"] = io.to_brt(fp["data_hora"])
    fp = fp[(fp["data_hora"] >= ini3) & (fp["data_hora"] < corte)]
    f["posts_3m"] = fp.groupby("user_id").size().reindex(f.index, fill_value=0)

    # --- relógio conectado (cadastro)
    u = io.usuarios().set_index("user_id")
    f["relogio_tipo"] = u["relogio_conectado"].reindex(f.index)
    f["relogio"] = f["relogio_tipo"].ne("nenhum").astype(int)

    f = f.reset_index().merge(s, on="user_id", how="left")
    f["corte"] = corte
    return f


def matriz(f: pd.DataFrame, vars=KMEANS_VARS, fill: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Aplica log1p e preenche proporções indefinidas (sem treino) com o valor de referência da coorte de
    ajuste (`fill`), para que 'sem treino' seja descrito pelas contagens e não por um mix inventado."""
    X = f[vars].copy()
    if fill is None:
        fill = {c: float(X[c].mean()) for c in ["pct_ar_livre"] if c in X}
    for c, v in fill.items():
        X[c] = X[c].fillna(v)
    for c in LOG_VARS:
        if c in X:
            X[c] = np.log1p(X[c])
    return X, fill
