"""Carga dos dados do app (results, carteira, mensagens, modelo, premissas) e dos segmentos de risco."""
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"


def carregar():
    """Lê `app/data/` e devolve (R, CART, MSG, MOD, PREM)."""
    R = json.loads((DATA / "results_app.json").read_text(encoding="utf-8"))
    CART = pd.read_parquet(DATA / "carteira_app.parquet").reset_index(drop=True)
    MSG = pd.read_parquet(DATA / "mensagens.parquet") if (DATA / "mensagens.parquet").exists() else pd.DataFrame()
    MOD = json.loads((DATA / "modelo_app.json").read_text(encoding="utf-8"))
    PREM = json.loads((DATA / "premissas.json").read_text(encoding="utf-8"))["premissas"]
    return R, CART, MSG, MOD, PREM


def segmentos(R):
    """Segmentação v3 (decisão 78): devolve (SEGS, SEG_ID, SEG_NOMES) a partir dos results."""
    # Segmentação v3 (decisão 78): os mesmos 11 segmentos do Report da S5 e do Plano da S10
    SEGS = (R.get("segmentos") or {}).get("lista") or []
    SEG_ID = {x["segmento_id"]: x for x in SEGS}
    SEG_NOMES = [x["segmento"] for x in SEGS]
    return SEGS, SEG_ID, SEG_NOMES
