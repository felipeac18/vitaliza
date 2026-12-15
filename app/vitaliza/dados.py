"""Carga dos dados do app v2 (tudo vem de `app/data/`, gerado por `tools/export_app_data.py`; nenhum número é digitado)."""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

# bits do estado de cada assinante enviado ao painel do pelotão (widget 2D e, depois, o 3D do palco)
BIT = {"contatar": 1, "acima_t": 2, "cupom": 4, "teste_canal": 8, "silencio": 16, "holdout": 32, "r": 64, "nao_contatar": 128, "r4": 256, "parado_nc": 512, "r_ctrl": 1024}


@dataclass
class Dados:
    """Tudo que as telas precisam, carregado uma vez por sessão."""
    R: dict            # recorte do results.json (seções v2)
    CART: pd.DataFrame  # 1 linha por assinante (decisão v2 + variáveis + matriz do modelo)
    MOD: dict          # modelo de produção (variáveis, Platt)
    PREM: dict         # premissas.json
    GRADE: dict        # grade do slider de corte
    SEG: dict          # segmentos por id
    MSG: dict          # user_id -> [JSON de cada versão pré-gerada]
    FIO: list          # os 3 clientes-fio (results.clientes.lista)

    def cliente(self, user_id):
        """Linha do assinante (Series) ou None."""
        try:
            return self.IDX.loc[user_id]
        except KeyError:
            return None

    @property
    def IDX(self):
        if not hasattr(self, "_idx"):
            self._idx = self.CART.set_index("user_id", drop=False)
        return self._idx

    def mensagens_do(self, user_id):
        """Versões pré-geradas do cliente, já como dict."""
        return [json.loads(x) for x in self.MSG.get(user_id, [])]


def carregar() -> Dados:
    """Lê `app/data/` e devolve `Dados`. Falha com instrução clara se o pacote de dados não foi exportado."""
    if not (DATA / "results_app.json").exists():
        raise FileNotFoundError("app/data/ incompleto: rode `python tools/export_app_data.py`")
    R = json.loads((DATA / "results_app.json").read_text(encoding="utf-8"))
    CART = pd.read_parquet(DATA / "carteira_app.parquet").reset_index(drop=True)
    from vitaliza import mensagens as _m  # faixa de risco = tercis do score dentro do público (mesma regra do prompt)
    CART["faixa_risco"] = _m.faixas_risco(CART)
    MOD = json.loads((DATA / "modelo_app.json").read_text(encoding="utf-8"))
    PREM = json.loads((DATA / "premissas.json").read_text(encoding="utf-8"))["premissas"]
    GRADE = json.loads((DATA / "grade_cortes.json").read_text(encoding="utf-8")) if (DATA / "grade_cortes.json").exists() else {}
    msg = {}
    if (DATA / "mensagens.parquet").exists():
        m = pd.read_parquet(DATA / "mensagens.parquet")
        for u, r in zip(m["user_id"], m["resultado"]):
            msg.setdefault(u, []).append(r)
    return Dados(R=R, CART=CART, MOD=MOD, PREM=PREM, GRADE=GRADE, SEG=R["segmentos"]["por_id"], MSG=msg,
                 FIO=R["clientes"]["lista"])


def estado_pelotao(CART: pd.DataFrame) -> dict:
    """Vetores compactos (1 posição por assinante) para o painel do pelotão: escore em milésimos (-1 = sem escore), e
    máscara de estado (`BIT`). É o mesmo contrato que o widget 3D do palco recebe."""
    contatar = CART["acao"].eq("contatar")
    flags = (contatar.astype(int) * BIT["contatar"]
             + (contatar & CART["acima_t_cupom"].fillna(False).astype(bool)).astype(int) * BIT["acima_t"]
             + CART["oferta"].eq("cupom").astype(int) * BIT["cupom"]
             + (CART["e2"].fillna("").ne("") | CART["e3"].fillna("").ne("")).astype(int) * BIT["teste_canal"]
             + CART["acao"].eq("deixar quieto").astype(int) * BIT["silencio"]
             + CART["acao"].eq("holdout").astype(int) * BIT["holdout"]
             + CART["acao"].eq("deixar ir").astype(int) * BIT["r"]
             + CART["acao"].eq("não contatar").astype(int) * BIT["nao_contatar"]
             + (contatar & CART["publico"].eq("R")).astype(int) * BIT["r4"]
             + (CART["acao"].eq("não contatar") & CART["parado"].fillna(False).astype(bool)).astype(int) * BIT["parado_nc"]  # P1 parado (decisão 30)
             + (CART["acao"].eq("deixar ir") & CART["e4"].fillna("").eq("E4-controle")).astype(int) * BIT["r_ctrl"])  # R ativo, braço controle do E4
    score = np.where(CART["p_churn"].notna(), np.round(CART["p_churn"].fillna(0) * 1000), -1).astype(int)
    pub = CART["publico"].map({"P1": 0, "P2": 1, "R": 2}).fillna(2).astype(int)
    return {"n": int(len(CART)), "score": score.tolist(), "flags": flags.astype(int).tolist(), "publico": pub.tolist()}
