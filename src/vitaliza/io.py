"""Leitura e limpeza do data room da Vitaliza.

Regras de limpeza (ver notebooks/01_qualidade.ipynb):
- Datas sempre em horário de Brasília (BRT, UTC-3, sem horário de verão em 2024-26), sem fuso.
  * Lojas (app_store, google_play) gravam em UTC com "Z" -> converte para BRT.
  * Site (web_cartao, web_pix) grava em BRT -> mantém.
  * Garmin em atividades.parquet grava em UTC SEM "Z" -> converte para BRT.
- pagamentos.valor mistura "34.90" e "R$ 34,90" -> float.
- Tipos de treino em inglês (run, walk, strength, ride) -> português.
- Treino de relógio gravado duas vezes (cópia "app" + original garmin/apple_health) -> fica o do relógio
  (9.383 pares; ver `atividades` e a decisão 69).
- sexo em 6 grafias -> F / M / NA.
- Canal de aquisição "interno" (contas de teste) fica fora da base.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
# Data room fora do repositório. Em outra máquina, aponte VITALIZA_DATA para a pasta "Exhibits - Módulo 2".
DATA = Path(os.environ["VITALIZA_DATA"]) if os.environ.get("VITALIZA_DATA") else (
    REPO.parent / "Case" / "Exhibits - Módulo 2-20261102T151406Z-1-001" / "Exhibits - Módulo 2")
BRT_OFFSET = pd.Timedelta(hours=3)
CORTE = pd.Timestamp("2026-09-30 23:59:59")

TIPO_PT = {"run": "corrida", "walk": "caminhada", "strength": "forca", "ride": "pedal"}
SEXO = {"F": "F", "Fem": "F", "feminino": "F", "M": "M", "Masc": "M", "masculino": "M"}


def to_brt(s: pd.Series) -> pd.Series:
    """Converte strings mistas: com 'Z' = UTC (subtrai 3h); sem 'Z' = já em BRT."""
    s = s.astype("string")
    is_utc = s.str.endswith("Z").fillna(False)
    out = pd.to_datetime(s.str.replace("Z", "", regex=False).str.replace("T", " ", regex=False),
                         errors="coerce", format="mixed")
    out = out.where(~is_utc, out - BRT_OFFSET)
    return out


def parse_valor(s: pd.Series) -> pd.Series:
    s = s.astype(str).str.strip()
    br = s.str.startswith("R$")
    s2 = s.where(~br, s.str.replace("R$", "", regex=False).str.replace(".", "", regex=False)
                 .str.replace(",", ".", regex=False).str.strip())
    return pd.to_numeric(s2, errors="coerce")


@lru_cache(None)
def usuarios() -> pd.DataFrame:
    u = pd.read_csv(DATA / "usuarios.csv")
    u["data_cadastro"] = pd.to_datetime(u["data_cadastro"], errors="coerce")
    u["data_nascimento"] = pd.to_datetime(u["data_nascimento"], errors="coerce")
    u["sexo_raw"] = u["sexo"]
    u["sexo"] = u["sexo"].map(SEXO)
    u["interno"] = u["canal_aquisicao"].eq("interno")
    return u


@lru_cache(None)
def internos() -> frozenset:
    u = usuarios()
    return frozenset(u.loc[u["interno"], "user_id"])


@lru_cache(None)
def assinaturas(incluir_internos: bool = False) -> pd.DataFrame:
    a = pd.read_csv(DATA / "assinaturas.csv")
    a["inicio"] = pd.to_datetime(a["inicio"])
    a["data_fim"] = pd.to_datetime(a["data_fim"])
    a = a.merge(usuarios()[["user_id", "canal_aquisicao"]], on="user_id", how="left")
    if not incluir_internos:
        a = a[a["canal_aquisicao"] != "interno"].copy()
    return a


@lru_cache(None)
def eventos(incluir_internos: bool = False, bruto: bool = False) -> pd.DataFrame:
    e = pd.read_csv(DATA / "eventos_assinatura.csv")
    e["data_hora_raw"] = e["data_hora"]
    e["data_hora"] = (pd.to_datetime(e["data_hora"].str.replace("Z", "").str.replace("T", " "), format="mixed")
                      if bruto else to_brt(e["data_hora"]))
    if not incluir_internos:
        e = e[~e["user_id"].isin(internos())]
    return e.sort_values(["user_id", "data_hora"]).reset_index(drop=True)


@lru_cache(None)
def pagamentos() -> pd.DataFrame:
    p = pd.read_csv(DATA / "pagamentos.csv", dtype={"valor": str})
    p["valor_raw"] = p["valor"]
    p["valor"] = parse_valor(p["valor"])
    p["data_hora"] = to_brt(p["data_hora"])
    return p[~p["user_id"].isin(internos())].reset_index(drop=True)


@lru_cache(None)
def uso_mensal() -> pd.DataFrame:
    m = pd.read_csv(DATA / "uso_mensal.csv")
    m["mes"] = pd.PeriodIndex(m["mes"], freq="M")
    return m


# Regra de duplicidade app x relógio (decisão 69). O dicionário não traz regra; ela vem dos dados.
DEDUP_JANELA_MIN = 5  # |início do app - início do relógio| em minutos, depois do Garmin em BRT
RELOGIOS = ("garmin", "apple_health")


def pares_app_relogio(d: pd.DataFrame, janela_min: float = DEDUP_JANELA_MIN) -> pd.DataFrame:
    """Pares (id_app, id_relogio) do mesmo treino gravado duas vezes.

    Par = mesmo user_id, mesmo tipo, mesma duracao_min (idêntica) e início a até `janela_min` minutos, com o
    Garmin já convertido para BRT. Cada registro entra em no máximo um par (o mais próximo no tempo).
    `d` precisa estar no formato de `atividades` (início em BRT, tipo em português)."""
    cols = ["atividade_id", "user_id", "tipo", "duracao_min", "inicio"]
    a = d.loc[d["origem"] == "app", cols]
    r = d.loc[d["origem"].isin(RELOGIOS), cols]
    m = a.merge(r, on=["user_id", "tipo", "duracao_min"], suffixes=("_app", "_relogio"))
    m["dt_min"] = (m["inicio_relogio"] - m["inicio_app"]).dt.total_seconds() / 60
    m = m[m["dt_min"].abs() <= janela_min]
    m = m.assign(_abs=m["dt_min"].abs()).sort_values(["_abs", "atividade_id_app", "atividade_id_relogio"])
    m = m.drop_duplicates("atividade_id_app").drop_duplicates("atividade_id_relogio")
    return m[["atividade_id_app", "atividade_id_relogio", "user_id", "tipo", "dt_min"]].reset_index(drop=True)


def dedup_atividades(d: pd.DataFrame, janela_min: float = DEDUP_JANELA_MIN) -> pd.DataFrame:
    """Remove a cópia "app" de cada par de `pares_app_relogio` e mantém o registro do relógio. Idempotente."""
    p = pares_app_relogio(d, janela_min)
    return d[~d["atividade_id"].isin(p["atividade_id_app"])].reset_index(drop=True)


@lru_cache(None)
def atividades(dedup: bool = True) -> pd.DataFrame:
    """Treinos de atividades.parquet, com início em BRT e tipo em português.

    Garmin grava em UTC sem "Z" -> subtrai 3h (decisão 1).

    dedup=True (padrão): tira os treinos de relógio gravados duas vezes. O mesmo treino aparece como
    garmin/apple_health e de novo como "app", com o mesmo user_id, tipo e duracao_min, início a até 2 minutos
    (janela usada: DEDUP_JANELA_MIN = 5 min, com o Garmin já em BRT) e todas as demais colunas idênticas
    (distância, ritmo, fc_media, gps_ok, treino_com). São 9.383 pares (5.199 Garmin, 4.184 Apple Health),
    todos 1 para 1, de 4.942 contas; a contagem é a mesma com janela de 2 ou 5 min (9.385 com 10 min e
    9.392 com 60 min: coincidências). Fica o registro do
    relógio (a fonte original, com fc_media); sai a cópia "app". Sem converter o Garmin, só 13 pares Garmin
    aparecem: o alinhamento dos pares confirma o fuso. O dicionário de dados não traz regra de duplicidade;
    a regra vem dos dados (decisão 69). dedup=False devolve o arquivo cru (1.254.475 linhas, inventário)."""
    d = pd.read_parquet(DATA / "atividades.parquet")
    d["inicio_raw"] = d["inicio"]
    ini = pd.to_datetime(d["inicio"], format="mixed")
    d["inicio"] = ini.where(d["origem"] != "garmin", ini - BRT_OFFSET)
    d["tipo"] = d["tipo"].replace(TIPO_PT)
    d["treino_com"] = d["treino_com"].replace("", np.nan)
    return dedup_atividades(d) if dedup else d


@lru_cache(None)
def campanha() -> pd.DataFrame:
    c = pd.read_csv(DATA / "campanha_ago26.csv")
    c["enviado_em"] = pd.to_datetime(c["enviado_em"])
    return c


def tabela(nome: str, **kw) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{nome}.csv", **kw)
