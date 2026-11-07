"""Qualidade: dedup dos treinos de relógio gravados duas vezes (app x garmin/apple_health), decisão 69.
Rodar: PYTHONPATH=src python -m pytest -q tests
"""
import pandas as pd
import pytest

from vitaliza import io


def test_dedup_conta_e_mantem_o_relogio():
    cru, d = io.atividades(dedup=False), io.atividades()
    assert len(cru) == 1254475  # dicionário
    p = io.pares_app_relogio(cru)
    assert len(p) == 9383 and len(cru) - len(d) == 9383
    assert p.atividade_id_app.is_unique and p.atividade_id_relogio.is_unique  # 1 para 1
    assert set(p.atividade_id_relogio) <= set(d.atividade_id)  # fica o relógio
    assert not (set(p.atividade_id_app) & set(d.atividade_id))  # sai a cópia "app"
    removidos = cru[~cru.atividade_id.isin(d.atividade_id)]
    assert removidos.origem.eq("app").all()


def test_dedup_idempotente_e_sem_par_que_sobre():
    d = io.atividades()
    assert len(io.dedup_atividades(d)) == len(d)
    # nenhum par app x relógio dentro da janela sobra, nem com janela mais larga e duração com folga
    assert len(io.pares_app_relogio(d)) == 0
    app = d.loc[d.origem == "app", ["user_id", "tipo", "inicio", "duracao_min"]]
    rel = d.loc[d.origem.isin(io.RELOGIOS), ["user_id", "tipo", "inicio", "duracao_min"]]
    m = app.merge(rel, on=["user_id", "tipo"], suffixes=("_a", "_r"))
    perto = (m.inicio_r - m.inicio_a).abs() <= pd.Timedelta(minutes=io.DEDUP_JANELA_MIN)
    mesma_dur = (m.duracao_min_r - m.duracao_min_a).abs() < 1e-9
    assert not (perto & mesma_dur).any()


def test_dedup_depende_do_fuso_do_garmin():
    """Lido cru (Garmin sem converter de UTC), quase nenhum par Garmin aparece: o alinhamento confirma o fuso."""
    cru = io.atividades(dedup=False)
    lido_cru = cru.assign(inicio=pd.to_datetime(cru.inicio_raw, format="mixed"))
    p = io.pares_app_relogio(lido_cru).merge(cru[["atividade_id", "origem"]], left_on="atividade_id_relogio",
                                             right_on="atividade_id")
    assert (p.origem == "garmin").sum() < 100
    assert (p.origem == "apple_health").sum() == 4184


def test_dedup_nao_muda_dias_ativos():
    """Os pares caem no mesmo dia: dias com treino não mudam, só contagem e minutos."""
    cru, d = io.atividades(dedup=False), io.atividades()
    dias = lambda x: x.assign(dia=x.inicio.dt.normalize()).groupby("user_id").dia.nunique()
    a, b = dias(cru), dias(d)
    assert a.reindex(b.index).equals(b) and len(a) == len(b)


@pytest.mark.sem_dados
def test_dedup_sintetico():
    t0 = pd.Timestamp("2026-03-01 07:00")
    d = pd.DataFrame({
        "atividade_id": ["a1", "g1", "a2", "h2", "a3", "g3", "a4"],
        "user_id": ["u1", "u1", "u2", "u2", "u3", "u3", "u4"],
        "origem": ["app", "garmin", "app", "apple_health", "app", "garmin", "app"],
        "tipo": ["corrida", "corrida", "yoga", "yoga", "pedal", "pedal", "corrida"],
        "duracao_min": [30.0, 30.0, 20.0, 20.0, 45.0, 44.0, 30.0],
        "inicio": [t0, t0 + pd.Timedelta(minutes=2), t0, t0 - pd.Timedelta(minutes=1), t0, t0, t0],
    })
    out = io.dedup_atividades(d)
    assert set(out.atividade_id) == {"g1", "h2", "a3", "g3", "a4"}  # a3 x g3: duração diferente, fica
    assert io.dedup_atividades(out).equals(out)
