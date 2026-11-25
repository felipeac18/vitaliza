"""Modelo de produção v2: o mesmo LightGBM do backtest SEM a variável de lesão (decisão 107, LGPD art. 11).

Lesão em posts é dado pessoal sensível (saúde). Sem consentimento específico, não há base legal do art. 11 para usá-lo em
decisão automatizada de marketing; por isso sai do score. Mesmo desenho da produção v1 (notebook 11): treino empilhado nos
cortes de 01/02 a 01/06 (P1 e P2, rótulo de 60 dias, 470 árvores) + Platt global no controle de 31/07 com IPW.
Antes de treinar a v2, o script refaz a v1 pelo mesmo caminho e confere que reproduz o pickle (coeficientes do Platt).
Grava: outputs/cache/modelo_final.pkl (v2) e guarda a v1 em modelo_final_v1_com_lesao.pkl; depois regera o score de 30/09.
Uso: PYTHONPATH=src python tools/treinar_producao_v2.py
"""
import json
import pickle
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vitaliza import io, modelo as M, treino_final as T, validacao as V  # noqa: E402

CACHE = io.REPO / "outputs" / "cache"
N_ARVORES = 470


def dados():
    arq = CACHE / "base_empilhada_v2.parquet"
    if arq.exists():
        base = pd.read_parquet(arq)
    else:
        base = M.base_empilhada(V.CORTES_DISPONIVEIS + [V.DOBRAS["C"]["corte"]])
        base["corte"] = pd.to_datetime(base["corte"]).dt.strftime("%Y-%m-%d")
        base = base[base["publico"].isin(M.PUBLICOS_RISCO)].reset_index(drop=True)
        base["rotulo"] = base["rotulo"].astype(int)
    arena = pd.read_parquet(CACHE / "arena_teste.parquet")[["user_id", "peso_ipw", "rotulo", "persona"]]
    camp = io.campanha()[["user_id", "grupo"]]
    return V.dados_dobra(base, "C", arena, camp)


def main():
    tr, ctrl = dados()
    v1 = T.ModeloProducao(N_ARVORES).fit(tr, ctrl, ctrl["w"].to_numpy())
    bt = json.loads((io.REPO / "outputs" / "results" / "backtest.json").read_text(encoding="utf-8"))
    ref = bt["calibracao_producao"]["coeficientes"]["None"]
    assert np.isclose(v1.cal.m.a_, ref["a"]) and np.isclose(v1.cal.m.b_, ref["b"]), "o caminho não reproduz a v1"
    v2 = T.ModeloProducao(N_ARVORES, vars=M.VARS_MODELO_V2, versao="s10-producao-v2-sem-lesao").fit(tr, ctrl, ctrl["w"].to_numpy())
    assert "x_lesao_posts_90d" not in v2.vars
    antigo, guarda = CACHE / "modelo_final.pkl", CACHE / "modelo_final_v1_com_lesao.pkl"
    if antigo.exists() and not guarda.exists():
        shutil.copy2(antigo, guarda)
    with open(antigo, "wb") as fh:
        pickle.dump(v2, fh)
    print("ok: v1 reproduzida (Platt a = %.4f, b = %.4f); v2 gravada sem lesão (%d variáveis)" % (v1.cal.m.a_, v1.cal.m.b_, len(v2.vars)))
    from regerar_score_30_09 import main as regerar  # noqa: E402
    regerar()


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
