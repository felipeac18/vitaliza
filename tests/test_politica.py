"""Regra de decisão π (src/vitaliza/politica.py): roda sem o data room, só com premissas.json."""
import numpy as np
import pandas as pd
import pytest

from vitaliza import politica as pl

pytestmark = pytest.mark.sem_dados

PERSONAS = list(pl.BRIEFING_PERSONA)
CANAIS = ["app_store", "google_play", "web_cartao", "web_pix", None]


def _carteira(n=4000, semente=7):
    rng = np.random.default_rng(semente)
    pub = rng.choice(["P1", "P2", "R"], n, p=[0.42, 0.43, 0.15])
    return pd.DataFrame({
        "user_id": [f"u_{i:05d}" for i in range(n)],
        "publico": pub,
        "p_churn": np.where(pub == "R", np.nan, rng.beta(2, 12, n)),
        "persona": rng.choice(PERSONAS, n),
        "zero_treino_2m": rng.random(n) < 0.12,
        "dias_ate_renovacao": rng.integers(0, 365, n),
        "canal_cobranca": rng.choice(CANAIS, n),
        "valor_mensal_brl": np.where(rng.random(n) < 0.3, np.nan, 33.9),
    })


@pytest.fixture(scope="module")
def c():
    return pl.cenario(pl.carregar_premissas(), "base")


@pytest.fixture(scope="module")
def saida(c):
    return pl.decidir(_carteira(), c)


def test_p2_parado_nunca_contatado(saida):
    p2p = saida[(saida.publico == "P2") & saida.parado]
    assert len(p2p) > 0
    assert (p2p.acao != "contatar").all()
    assert set(p2p.fila) == {"deixar quieto"}
    # mesmo com p muito alto e orçamento folgado
    assert (p2p.ganho_se_contatar_brl < 0).all()


def test_uma_oferta_por_cliente(saida):
    assert saida.user_id.is_unique
    ct = saida[saida.acao == "contatar"]
    assert ct.oferta.isin(["desafio", "cupom"]).all()
    assert (saida.loc[saida.acao != "contatar", "oferta"] == "nenhuma").all()
    assert (saida.n_push <= 1).all()  # teto de 1 push por semana


def test_tetos_respeitados(c):
    cart = _carteira(6000, 3)
    s = pl.decidir(cart, c, teto_whatsapp=25, orcamento=3000)
    assert (s.canal == "whatsapp").sum() <= 25
    assert (s.canal == "cs").sum() <= c["teto_cs_mes"]
    assert s.custo_reservado_brl.sum() + c["genai_mes"] <= 3000 + 1e-6
    r = pl.resumo(pl.decidir(cart, c), c)
    assert r["whatsapp"] <= c["teto_whatsapp_mes"]
    assert r["custo_reservado_brl"] <= c["orcamento_crm_mes"]


def test_cupom_so_no_braco_de_teste(saida):
    cup = saida[saida.oferta == "cupom"]
    assert len(cup) > 0
    assert (cup.braco == "teste cupom").all()
    assert (cup.publico == "P1").all()
    assert not ((saida.braco == "controle") & (saida.acao == "contatar")).any()


def test_deterministica(c):
    cart = _carteira()
    a = pl.decidir(cart, c)
    b = pl.decidir(cart.sample(frac=1, random_state=1).reset_index(drop=True), c)
    a, b = a.sort_values("user_id").reset_index(drop=True), b.sort_values("user_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(a.drop(columns="prioridade"), b.drop(columns="prioridade"))
    pd.testing.assert_frame_equal(a, pl.decidir(cart, c).sort_values("user_id").reset_index(drop=True))


def test_persona_nao_muda_ganho(c):
    cart = _carteira()
    a = pl.decidir(cart, c)
    b = pl.decidir(cart.assign(persona="Em pausa"), c)
    assert np.allclose(a.ganho_esperado_brl, b.ganho_esperado_brl)
    assert (a.acao == b.acao).all()
