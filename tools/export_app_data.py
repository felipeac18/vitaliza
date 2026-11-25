"""Exporta para app/ só o que o app precisa: agregados de results, carteira de 30/09 com score, SHAP e segmento, mensagens
pré-geradas, premissas e os módulos de mensagem (para a geração ao vivo). Sem dado bruto do data room.
Uso: python tools/export_app_data.py            (gera tudo o que o cache permite; o resto vem do Space)
     python tools/export_app_data.py --space    (força carteira_app.parquet e mensagens.parquet a virem do Space)
Origem dos dois parquets pesados: dependem de score_30_09/features_30_09 (notebook 11) e de mensagens_30_09_v2 (geração
por LLM, paga e não determinística). Quando faltam no cache, baixa a versão publicada em
FelipeCordeiro/vitaliza-mod2-mba (data/) com huggingface_hub (precisa do login do `hf` se o Space for privado)."""
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

SPACE = "FelipeCordeiro/vitaliza-mod2-mba"
FORCAR_SPACE = "--space" in sys.argv


def do_space(nome):
    """Baixa data/<nome> do Space para app/data/ (versão publicada; fonte documentada no README do app)."""
    from huggingface_hub import hf_hub_download
    hf_hub_download(repo_id=SPACE, repo_type="space", filename=f"data/{nome}", local_dir=APP)
    print(f"  {nome}: baixado do Space {SPACE}")

REPO = Path(__file__).resolve().parents[1]
APP = REPO / "app"
OUT = APP / "data"
OUT.mkdir(parents=True, exist_ok=True)
RES = REPO / "outputs" / "results"
CACHE = REPO / "outputs" / "cache"
MARCA = REPO.parent / "Marca Vitaliza"
sys.path.insert(0, str(REPO / "src"))  # pacote vitaliza do repo (mensagens, modelo)

secoes = {}
for s in ["backtest", "torneio_risco", "extracao_torneio", "politica", "treino_final", "genai", "experimentos", "roi", "plano_s10", "segmentos"]:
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

# carteira de hoje + score/SHAP + features legíveis e matriz do modelo (m_x_*) para o re-score ao vivo
_precisa = [CACHE / n for n in ["carteira_30_09.parquet", "score_30_09.parquet", "features_30_09.parquet"]]
if FORCAR_SPACE or not all(x.exists() for x in _precisa):
    print("carteira_app: cache incompleto (falta score/features do notebook 11) ->", end="")
    do_space("carteira_app.parquet")
    cart = pd.read_parquet(OUT / "carteira_app.parquet")
else:
    c = pd.read_parquet(CACHE / "carteira_30_09.parquet")
    s = pd.read_parquet(CACHE / "score_30_09.parquet")
    f = pd.read_parquet(CACHE / "features_30_09.parquet")
    cart = c.merge(s[[x for x in s.columns if x not in c.columns or x == "user_id"]], on="user_id", how="left")
    cart = cart.merge(f[[x for x in f.columns if x not in cart.columns or x == "user_id"]], on="user_id", how="left")
    # segmentação v3 (decisão 78): segmento, nome e modalidade por cliente; o gancho vai junto para o prompt ao vivo
    _seg = CACHE / "segmentos_0930.parquet"
    if _seg.exists():
        sg = pd.read_parquet(_seg)[["user_id", "segmento", "segmento_nome", "modalidade"]]
        sg["segmento"] = sg["segmento"].astype(str)
        _ficha = secoes.get("segmentos", {}).get("por_id", {})
        sg["segmento_gancho"] = sg["segmento"].map({k: v.get("gancho") for k, v in _ficha.items()})
        cart = cart.drop(columns=[x for x in sg.columns if x != "user_id" and x in cart.columns]).merge(sg, on="user_id", how="left")
        assert cart["segmento_nome"].notna().all(), "carteira e segmentos_0930 não casam"
    # fase de tempo de casa (segundo eixo dos segmentos): mesma regra do notebook 16 e do prompt
    sys.path.insert(0, str(REPO / "src"))
    from vitaliza import mensagens as _msg  # noqa: E402
    cart["fase"] = cart["tempo_casa_meses"].map(_msg.fase_tempo_de_casa)
    cart.to_parquet(OUT / "carteira_app.parquet", index=False)

# modelo de produção em forma leve: árvores do LightGBM em texto + Platt + regras da matriz (só lightgbm no Space)
import pickle  # noqa: E402
from vitaliza import modelo as M  # noqa: E402
mp = pickle.loads((CACHE / "modelo_final.pkl").read_bytes())
(OUT / "lgbm.txt").write_text(mp.m.booster_.model_to_string(), encoding="utf-8")
(OUT / "modelo_app.json").write_text(json.dumps({
    "versao": mp.versao, "vars": mp.vars, "log": M.LOG, "fill": mp.fill,
    "platt_a": float(mp.cal.m.a_), "platt_b": float(mp.cal.m.b_), "horizonte": "60 dias"}, ensure_ascii=False),
    encoding="utf-8")

_v2 = CACHE / "mensagens_30_09_v2.parquet"
if FORCAR_SPACE or not _v2.exists():
    print("mensagens: v2 (LLM) ausente do cache ->", end="")
    do_space("mensagens.parquet")
else:
    # mensagens: v2 (principal + alternativa + roteiro CS) e a prévia em WhatsApp de P1/P2 (canal escasso, só ilustrativa)
    partes = [pd.read_parquet(CACHE / n) for n in ["mensagens_30_09_v2.parquet", "mensagens_30_09_previa_wa.parquet"]
              if (CACHE / n).exists()]
    if not partes and (CACHE / "mensagens_30_09.parquet").exists():
        partes = [pd.read_parquet(CACHE / "mensagens_30_09.parquet")]
    if partes:
        msg = pd.concat(partes, ignore_index=True)[["user_id", "canal", "resultado"]]
        # decisão 71: mensagens que citam um nº de treinos calculado antes da deduplicação vão para revisão humana
        afet = CACHE / "mensagens_afetadas_dedup.csv"
        if afet.exists():
            a = pd.read_csv(afet)
            a = a[a["cita_numero_que_muda"].astype(str).str.lower() == "true"]
            ids = set(zip(a["user_id"].astype(str), a["canal"].astype(str)))
            def _marca(row):
                if (row.user_id, str(row.canal)) not in ids:
                    return row.resultado
                d = json.loads(row.resultado)
                d["revisar_humano"] = True
                d["motivo_revisao"] = "cita nº de treinos calculado antes da deduplicação app × relógio (decisão 71)"
                return json.dumps(d, ensure_ascii=False)
            msg["resultado"] = msg.apply(_marca, axis=1)
        msg.to_parquet(OUT / "mensagens.parquet", index=False)

# módulos para geração ao vivo (o app roda sem eles em modo demo)
pkg = APP / "vitaliza"
pkg.mkdir(exist_ok=True)
(pkg / "__init__.py").write_text("", encoding="utf-8")
for f in ["llm.py", "mensagens.py"]:
    shutil.copy(REPO / "src" / "vitaliza" / f, pkg / f)

for f in ["vitaliza-lockup-reverse.svg", "vitaliza-mark-color.svg"]:
    shutil.copy(MARCA / "logos" / f, OUT / f)
print("ok:", sorted(x.name for x in OUT.iterdir()), len(cart))
