"""Exporta para app/data/ só o que o app precisa (agregados de results + amostra da arena), sem dado bruto.
Uso: python tools/export_app_data.py"""
import json
import shutil
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "app" / "data"
OUT.mkdir(parents=True, exist_ok=True)
RES = REPO / "outputs" / "results"
MARCA = REPO.parent / "Marca Vitaliza"

secoes = {}
for s in ["backtest", "torneio_risco", "extracao_torneio", "politica", "treino_final"]:
    p = RES / f"{s}.json"
    if p.exists():
        secoes[s] = json.loads(p.read_text(encoding="utf-8"))
(OUT / "results_app.json").write_text(json.dumps(secoes, ensure_ascii=False), encoding="utf-8")

a = pd.read_parquet(REPO / "outputs" / "cache" / "arena_teste.parquet")
cols = ["user_id", "publico", "persona", "canal_cobranca", "p_lgbm_recal", "dias_ativos_mes", "tendencia",
        "tempo_casa_meses", "dias_ate_renovacao", "zero_treino_2m", "conexoes", "posts_3m", "evento_futuro",
        "lesao_posts_90d", "fator1", "valor1", "direcao1", "fator2", "valor2", "direcao2", "fator3", "valor3", "direcao3"]
a[[c for c in cols if c in a.columns]].to_parquet(OUT / "arena_app.parquet", index=False)

for nome in ["carteira_30_09.parquet"]:
    p = REPO / "outputs" / "cache" / nome
    if p.exists():
        shutil.copy(p, OUT / nome)

for f in ["vitaliza-lockup-reverse.svg", "vitaliza-mark-color.svg"]:
    shutil.copy(MARCA / "logos" / f, OUT / f)
print("ok:", sorted(x.name for x in OUT.iterdir()))
