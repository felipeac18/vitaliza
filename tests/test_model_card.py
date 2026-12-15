"""O model card é gerado de outputs/results.json: nada digitado à mão, nenhum marcador sobrando, arquivo em dia."""
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import gerar_model_card as G  # noqa: E402


@pytest.mark.skipif(not G.RESULTADOS.exists(), reason="results.json ausente")
def test_model_card_gera_sem_marcador_sobrando():
    texto, chaves = G.gerar()
    assert not re.search(r"\{\{|\}\}|@@", texto)
    assert chaves["n_chaves"] > 100 and len(chaves["chaves"]) == chaves["n_chaves"]
    for secao in ["Resumo em 5 linhas", "Validação temporal", "Matriz de confusão", "Trade-off precisão × recall", "Calibração",
                  "SHAP agrupado", "Análise de erros", "Desafiante", "GenAI", "Ética e LGPD", "Limitações", "Monitoramento"]:
        assert secao in texto, secao


@pytest.mark.skipif(not G.SAIDA.exists(), reason="MODEL_CARD.md ainda não gerado")
def test_model_card_em_dia_com_results_json():
    norm = lambda s: re.sub(r"gerado em \d\d/\d\d/\d{4}", "gerado em X", s, flags=re.I)
    assert norm(G.SAIDA.read_text(encoding="utf-8")) == norm(G.gerar()[0]), "rode python tools/gerar_model_card.py"
