"""Treino final do modelo de risco (S10) e pontuação da base de 30/09.

Desenho (plano elevado, seção 5, risco 2):
- coorte de 31/07 (corte 2026-08-01 00:00 BRT), **só os sorteados** da campanha de 10/08, públicos P1 e P2;
- rótulo na janela [10/08, 29/09), 50 dias, declarado: P1 = saiu; P2 = desligou a renovação ou saiu;
- o braço da campanha entra como covariável (controle = referência; desafio, cupom e conteúdo em one-hot);
  na pontuação, **todo mundo entra como controle** (braços = 0);
- os 254 ativos em 31/07 que saíram entre 01 e 09/08 não foram sorteados: ficam fora e nunca são controle; R fica fora;
- LightGBM com os hiperparâmetros e o número de árvores do backtest (notebook 08), mesmas features (inclusive texto e
  canal), mais os heatmaps se passarem na regra pré-registrada;
- calibração: Platt global (decisão 41) ajustado nas predições **fora da dobra** do braço controle.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from . import asof, heatmaps as H, io
from . import modelo as M

CORTE = "2026-08-01"
INI_ROTULO = "2026-08-10"
FIM_ROTULO = "2026-09-29"  # exclusivo: [10/08 00:00, 29/09 00:00) = 50 dias
CORTE_SCORE = "2026-10-01"
BRACOS = ["desafio", "cupom", "conteudo"]  # controle = referência
VARS_BRACO = [f"x_braco_{b}" for b in BRACOS]
VARS_HM = [f"x_{c}" for c in H.VARS]
N_SPLITS = 5

# Rótulo legível (pt-BR) de cada fator para o app e para a fila
ROTULO_FATOR = {
    "dias_ativos_mes": "Dias com treino por mês", "dias_ult_mes_taxa": "Dias com treino no último mês",
    "tendencia": "Tendência de treino (último mês × média)", "minutos_mes": "Minutos de treino por mês",
    "treinos_3m": "Treinos nos últimos 3 meses", "pct_ar_livre": "% de treinos ao ar livre",
    "pct_companhia": "% de treinos com companhia", "treinos_companhia_3m": "Treinos com companhia (3 meses)",
    "zero_treino_2m": "Parado há 2 meses", "sessoes_app_mes": "Sessões no app por mês",
    "conexoes": "Conexões no app", "posts_3m": "Posts no feed (3 meses)", "relogio": "Relógio conectado",
    "tempo_casa_meses": "Tempo de casa (meses)", "meses_assinante_3m": "Meses como assinante (dos últimos 3)",
    "dias_ate_renovacao": "Dias até a próxima cobrança", "recusas_pagto_90d": "Cobranças recusadas (90 dias)",
    "desligou_antes": "Já desligou a renovação antes", "sem_treino_3m": "Nenhum treino em 3 meses",
    "publico_P2": "Plano anual com renovação ligada", "canal_app_store": "Cobrança pela App Store",
    "canal_google_play": "Cobrança pelo Google Play", "canal_web_cartao": "Cobrança no site com cartão",
    "evento_futuro": "Tem evento-alvo marcado (onboarding)", "dias_ate_evento": "Dias até o evento-alvo",
    "evento_passou_90d": "Evento-alvo passou há menos de 90 dias", "lesao_posts_90d": "Posts sobre lesão ou pausa (90 dias)",
    "hm_tem": "Tem mapa de rotas ao ar livre", "hm_pct_px": "Área percorrida no mapa de rotas",
    "hm_intensidade_total": "Volume no mapa de rotas", "hm_intensidade_media": "Repetição do mesmo trajeto",
    "hm_pct_celulas": "Abrangência das rotas", "hm_concentracao": "Rotas concentradas num ponto",
    "hm_dispersao": "Alcance das rotas", "hm_pct_parque": "% da rota em parque",
    "hm_pct_agua_praia": "% da rota em orla (água/praia)", "hm_pct_avenida": "% da rota em avenida",
    "braco_desafio": "Braço desafio", "braco_cupom": "Braço cupom", "braco_conteudo": "Braço conteúdo",
}


# ----------------------------------------------------------------------------------------------- dados
def coorte_treino(corte=CORTE, ini=INI_ROTULO, fim=FIM_ROTULO, com_heatmap=True) -> pd.DataFrame:
    """Sorteados da campanha ativos no corte, P1 e P2, com features (< corte), braço e rótulo da janela [ini, fim)."""
    b = M.base_em(corte, com_rotulo=False)
    r = M.rotulos_em(corte, fim=fim, ini=ini)[["user_id", "saiu", "desligou", "rotulo"]]
    b = b.merge(r, on="user_id", how="left")
    camp = io.campanha()[["user_id", "grupo"]]
    b = b.merge(camp, on="user_id", how="left")
    b = b[b["publico"].isin(M.PUBLICOS_RISCO) & b["grupo"].notna()].reset_index(drop=True)
    b["rotulo"] = b["rotulo"].astype(int)
    if com_heatmap:
        b = b.merge(H.features_em(corte, b["user_id"]), on="user_id", how="left")
    return b


def base_score(corte=CORTE_SCORE) -> pd.DataFrame:
    """Todos os ativos no corte de pontuação (P1, P2 e R), features (< corte) e heatmaps do retrato da véspera."""
    b = M.base_em(corte, com_rotulo=False)
    s = asof.status_em(corte).drop_duplicates("user_id", keep="last")[["user_id", "assinatura_id"]]
    b = b.merge(s, on="user_id", how="left")
    b = b.merge(H.features_em(corte, b["user_id"]), on="user_id", how="left")
    b["grupo"] = "controle"  # pontuação no braço controle
    return b


def matriz(df: pd.DataFrame, fill: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Matriz do backtest (modelo.matriz) + braço da campanha (one-hot, controle = 0) + heatmaps (x_hm_*)."""
    X, fill = M.matriz(df, fill)
    g = df["grupo"].fillna("controle") if "grupo" in df else pd.Series("controle", index=df.index)
    for b in BRACOS:
        X[f"x_braco_{b}"] = g.eq(b).astype(int).values
    for c in H.VARS:
        if c in df:
            X[f"x_{c}"] = df[c].astype(float).fillna(0.0).values
    return X, fill


def legivel(df: pd.DataFrame) -> pd.DataFrame:
    """Valores em escala original para o top-3 SHAP (nome sem o prefixo x_)."""
    L = df[[c for c in M.LEGIVEIS + M.LEGIVEIS_TEXTO + H.VARS if c in df]].copy()
    L["sem_treino_3m"] = df["treinos_3m"].eq(0).astype(int)
    L["publico_P2"] = df["publico"].eq("P2").astype(int)
    for c in M.CANAIS[:-1]:
        L[f"canal_{c}"] = df["canal_cobranca"].eq(c).astype(int)
    return L


def dobras(df: pd.DataFrame, n_splits=N_SPLITS, seed=M.SEED):
    """Dobras estratificadas por público × braço × rótulo (uma linha por usuário: sem vazamento entre dobras)."""
    strat = df["publico"].astype(str) + "|" + df["grupo"].astype(str) + "|" + df["rotulo"].astype(str)
    return list(StratifiedKFold(n_splits, shuffle=True, random_state=seed).split(df, strat))


def oof_lgbm(X: pd.DataFrame, y, folds, n_estimators) -> np.ndarray:
    s = np.zeros(len(X))
    y = np.asarray(y)
    for tr, te in folds:
        m = M.novo_modelo("lgbm", n_estimators=n_estimators).fit(X.iloc[tr], y[tr])
        s[te] = m.predict_proba(X.iloc[te])[:, 1]
    return s


# ----------------------------------------------------------------------------------------------- modelo
class ModeloFinal:
    """LightGBM (hiperparâmetros do backtest) + Platt global no OOF do controle. Guarda `fill` e a lista de variáveis
    para re-pontuar ao vivo: `predict_controle(df)` recebe features legíveis (como `base_score`) e devolve p calibrado."""

    def __init__(self, vars: list, n_estimators: int, versao: str = "s10-treino-final"):
        self.vars, self.n_estimators, self.versao = list(vars), int(n_estimators), versao

    def fit(self, df: pd.DataFrame, folds=None):
        X, self.fill = matriz(df)
        X = X[self.vars]
        y = df["rotulo"].values
        self.folds = folds or dobras(df)
        self.s_oof = oof_lgbm(X, y, self.folds, self.n_estimators)
        ctrl = df["grupo"].eq("controle").values
        self.cal = M.Calibrador("platt").fit(self.s_oof[ctrl], y[ctrl])
        self.m = M.novo_modelo("lgbm", n_estimators=self.n_estimators).fit(X, y)
        return self

    def matriz_controle(self, df: pd.DataFrame) -> pd.DataFrame:
        d = df.assign(grupo="controle")
        return matriz(d, self.fill)[0][self.vars]

    def score(self, X: pd.DataFrame) -> np.ndarray:
        return self.m.predict_proba(X[self.vars])[:, 1]

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return self.cal.transform(self.score(X))

    def predict_controle(self, df: pd.DataFrame) -> np.ndarray:
        return self.predict(self.matriz_controle(df))

    def shap_top(self, df: pd.DataFrame, k: int = 3) -> pd.DataFrame:
        """Top-k fatores SHAP (log-odds do escore bruto) na pontuação como controle. O braço é constante na pontuação
        e fica fora do ranking."""
        X = self.matriz_controle(df)
        sv = M.shap_lgbm(self.m, X)
        sv = sv.drop(columns=[c for c in VARS_BRACO if c in sv])
        t = M.top_fatores(sv, legivel(df).set_index(df.index), k=k)
        out = pd.DataFrame(index=df.index)
        for j in range(1, k + 1):
            out[f"fator{j}_var"] = t[f"fator{j}"]
            out[f"fator{j}"] = t[f"fator{j}"].map(ROTULO_FATOR).fillna(t[f"fator{j}"])
            out[f"valor{j}"] = pd.to_numeric(t[f"valor{j}"], errors="coerce")
            out[f"direcao{j}"] = t[f"direcao{j}"]
            out[f"shap{j}"] = t[f"shap{j}"]
        return out


class ModeloProducao(ModeloFinal):
    """Score de produção: LightGBM do backtest (empilhado nos cortes de jan–mai/26, `modelo.VARS_MODELO`, rótulo de 60 dias,
    hiperparâmetros e árvores do notebook 08) + Platt de produção global (decisão 41), refeito no braço controle da
    coorte de 31/07 com pesos IPW. Mesma interface do ModeloFinal (`predict_controle`, `shap_top`); não tem braço."""

    def __init__(self, n_estimators: int, vars: list | None = None, versao: str = "s10-producao-backtest-platt"):
        super().__init__(vars or M.VARS_MODELO, n_estimators, versao)
        self.horizonte_dias = "60 (janela [corte, corte + 2 meses))"

    def fit(self, base_treino: pd.DataFrame, controle: pd.DataFrame, w_controle):
        X, self.fill = M.matriz(base_treino)
        self.m = M.novo_modelo("lgbm", n_estimators=self.n_estimators).fit(X[self.vars], base_treino["rotulo"].astype(int))
        sc = self.score(M.matriz(controle, self.fill)[0])
        self.recal = M.RecalibradorProducao(por_publico=False).fit(sc, controle["rotulo"].astype(int), w_controle,
                                                                 controle["publico"])
        self.cal = self.recal.cal[None]
        return self

    def matriz_controle(self, df: pd.DataFrame) -> pd.DataFrame:
        return M.matriz(df, self.fill)[0][self.vars]


def valor_mensal_brl(plano: pd.Series, canal: pd.Series) -> pd.Series:
    """Receita líquida por mês (preço de tabela × (1 − taxa do canal)), mesma conta de campaign.base_campanha."""
    from .campaign import PRECO, TAXA_CANAL
    bruto = np.where(plano.eq("mensal"), PRECO["mensal"], PRECO["anual"] / 12)
    return pd.Series(bruto * (1 - canal.map(TAXA_CANAL).values), index=plano.index)
