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


def test_orcamento_so_ajusta_o_braco_cupom(c):
    """Ninguém elegível da política fica sem contato por orçamento: só o braço cupom encolhe (e volta ao desafio)."""
    cart = _carteira(6000, 3)
    s = pl.decidir(cart, c, orcamento=3000)
    pol = s[s.elegivel_pi & (s.braco != "holdout")]
    assert (pol.acao == "contatar").all()
    assert not s.motivo.str.contains("orçamento de R\\$ 40 mil esgotado").any()
    assert s.fracao_e1_efetiva.iloc[0] < c["fracao_braco_cupom_P1"]


def test_cupom_so_no_braco_de_teste(saida):
    cup = saida[saida.oferta == "cupom"]
    assert len(cup) > 0
    assert (cup.braco == "teste cupom").all() and (cup.experimento == "E1-B").all()
    assert (cup.publico == "P1").all()
    assert not saida.braco.isin(["holdout", "controle E2"]).pipe(lambda m: m & (saida.acao == "contatar")).any()


def test_braco_de_teste_nunca_cortado_por_ganho(c):
    """E1 e E2 dependem só do hash do user_id: trocar p (e portanto o ganho) não muda quem cai no braço."""
    cart = _carteira()
    a = pl.decidir(cart, c)
    b = pl.decidir(cart.assign(p_churn=np.where(cart.publico == "R", np.nan, 0.9)), c)
    e1 = a.experimento.isin(["E1-A", "E1-B"]) & b.experimento.isin(["E1-A", "E1-B"])
    assert (a.experimento[e1] == b.experimento[e1]).all()
    assert (a.experimento[a.publico == "R"] == b.experimento[b.publico == "R"]).all()
    # o braço B tem gente com ganho do cupom negativo: entra pelo sorteio, não pelo ganho
    u = pl.sorteio(a.user_id, "cupom")
    f = a.fracao_e1_efetiva.iloc[0]
    e1a = a.experimento.isin(["E1-A", "E1-B", "E1-excedente"])
    assert ((u[e1a] < f) == a.experimento[e1a].isin(["E1-B", "E1-excedente"])).all()


def test_e2_sorteio_50_50_fora_do_holdout(saida):
    r = saida[(saida.publico == "R") & (saida.braco != "holdout")]
    frac = r.braco.eq("teste whatsapp").mean()
    assert 0.4 < frac < 0.6
    assert (r.loc[r.braco == "controle E2", "acao"] == "controle E2").all()


def test_deterministica(c):
    cart = _carteira()
    a = pl.decidir(cart, c)
    b = pl.decidir(cart.sample(frac=1, random_state=1).reset_index(drop=True), c)
    a, b = a.sort_values("user_id").reset_index(drop=True), b.sort_values("user_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)
    pd.testing.assert_frame_equal(a, pl.decidir(cart, c).sort_values("user_id").reset_index(drop=True))


def test_persona_nao_muda_ganho(c):
    cart = _carteira()
    a = pl.decidir(cart, c)
    b = pl.decidir(cart.assign(persona="Em pausa"), c)
    assert np.allclose(a.ganho_esperado_brl, b.ganho_esperado_brl)
    assert (a.acao == b.acao).all()


def test_pnl_fecha(c):
    cart = _carteira()
    s = pl.decidir(cart, c)
    r = pl.pnl(s, cart, c)
    assert r["lucro_realizado_brl"] == pytest.approx(r["lucro_politica_brl"] - r["custo_aprendizado_brl"]["total"])
    assert r["lucro_realizado_brl"] == pytest.approx(pl.resumo(s, c)["lucro_esperado_brl"])


def test_canal_explicito_e_tetos(c):
    cart = _carteira(6000, 5)
    s = pl.decidir(cart, c, teto_cs=40)
    assert set(s.canal) <= set(pl.CANAIS_CONTATO)
    ct = s[s.acao == "contatar"]
    assert (ct.canal != "nenhum").all() and (ct.plano_contato != "Sem contato").all()
    assert (s.loc[s.acao != "contatar", "canal"] == "nenhum").all()
    assert (s.canal == "ligacao_cs").sum() <= 40
    assert (s.canal == "whatsapp").sum() <= c["teto_whatsapp_mes"]
    assert (s.n_push <= c["teto_push_semana"]).all()
    assert (s.loc[s.canal == "ligacao_cs", "publico"] == "R").all()


def test_ligados_nunca_entram_no_e2(c):
    s = pl.decidir(_carteira(6000, 5), c)
    e3 = s.experimento.str.startswith("E3")
    assert e3.sum() > 0
    assert not s.loc[e3, "braco"].isin(["teste whatsapp", "controle E2"]).any()
    assert not s.loc[s.experimento.str.startswith("E2"), "canal"].eq("ligacao_cs").any()
    assert e3.sum() <= c["n_grupo_cs_E3"]
