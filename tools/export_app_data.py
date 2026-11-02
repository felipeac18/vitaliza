"""Exporta para app/ só o que o app precisa: agregados de results, carteira de 30/09 com score e SHAP, mensagens
pré-geradas, premissas e os módulos de mensagem (para a geração ao vivo). Sem dado bruto do data room.
Uso: python tools/export_app_data.py"""
import json
import shutil
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
APP = REPO / "app"
OUT = APP / "data"
OUT.mkdir(parents=True, exist_ok=True)
RES = REPO / "outputs" / "results"
CACHE = REPO / "outputs" / "cache"
MARCA = REPO.parent / "Marca Vitaliza"

secoes = {}
for s in ["backtest", "torneio_risco", "extracao_torneio", "politica", "treino_final", "genai", "experimentos", "roi"]:
    p = RES / f"{s}.json"
    if p.exists():
        secoes[s] = json.loads(p.read_text(encoding="utf-8"))
(OUT / "results_app.json").write_text(json.dumps(secoes, ensure_ascii=False), encoding="utf-8")
shutil.copy(REPO / "premissas.json", OUT / "premissas.json")

a = pd.read_parquet(CACHE / "arena_teste.parquet")
cols = ["user_id", "publico", "persona", "canal_cobranca", "p_lgbm_recal", "dias_ativos_mes", "tendencia",
        "tempo_casa_meses", "dias_ate_renovacao", "zero_treino_2m", "conexoes", "posts_3m", "evento_futuro",
        "lesao_posts_90d", "fator1", "valor1", "direcao1", "fator2", "valor2", "direcao2", "fator3", "valor3", "direcao3"]
a[[c for c in cols if c in a.columns]].to_parquet(OUT / "arena_app.parquet", index=False)

# carteira de hoje + score/SHAP/features (uma linha por assinante ativo em 30/09)
c = pd.read_parquet(CACHE / "carteira_30_09.parquet")
s = pd.read_parquet(CACHE / "score_30_09.parquet")
extra = [x for x in s.columns if x not in c.columns or x == "user_id"]
cart = c.merge(s[extra], on="user_id", how="left")
cart.to_parquet(OUT / "carteira_app.parquet", index=False)

m = CACHE / "mensagens_30_09.parquet"
if m.exists():
    shutil.copy(m, OUT / "mensagens.parquet")

# módulos para geração ao vivo (o app roda sem eles em modo demo)
pkg = APP / "vitaliza"
pkg.mkdir(exist_ok=True)
(pkg / "__init__.py").write_text("", encoding="utf-8")
for f in ["llm.py", "mensagens.py"]:
    shutil.copy(REPO / "src" / "vitaliza" / f, pkg / f)

for f in ["vitaliza-lockup-reverse.svg", "vitaliza-mark-color.svg"]:
    shutil.copy(MARCA / "logos" / f, OUT / f)
print("ok:", sorted(x.name for x in OUT.iterdir()), len(cart))
