"""Modelo de risco de churn (S10): rótulos por corte, base empilhada, treino, calibração, métricas e SHAP.

Convenção de corte: o corte "31/07" é 2026-08-01 00:00 (BRT). Features usam só dado com data < corte
(`features.features_em`); o rótulo olha só a janela [corte, corte + 2 meses-calendário), ~60 dias
(corte 01/08 -> 01/08 a 30/09).

Rótulo por público (asof.status_em no corte):
- P1 (mensal, renovação ligada): saiu (data_fim da assinatura vigente) na janela;
- P2 (anual, renovação ligada): desligou a renovação OU saiu na janela;
- R (renovação já desligada): composição, não risco -> fora do modelo (só contamos).

Plano e canal de cobrança não entram no k-means (são rótulos de público). No modelo de risco, o público entra
como feature (`publico_P2`) e o canal foi avaliado no backtest (notebook 08, regra: entra se o IC do ganho pareado de AUC
excluir zero); a lista final fica em `VARS_MODELO`.
O braço da campanha de 10/08 NUNCA entra como feature (vazaria o rótulo: quem saiu antes de 10/08 não foi sorteado).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.calibration import _SigmoidCalibration  # Platt (Platt, 1999), mesmo ajuste do CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from . import asof, io
from . import features as F

SEED = 42
HORIZONTE_MESES = 2
CORTES_TREINO = ["2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01", "2026-06-01"]  # fins de jan..mai
CORTE_TESTE = "2026-08-01"  # coorte de 31/07; janela 01/08–30/09
# Validação temporal: só cortes cuja janela de rótulo termina até o corte de validação (sem sobreposição)
CORTES_VAL_TREINO = ["2026-02-01", "2026-03-01", "2026-04-01"]
CORTE_VAL = "2026-06-01"
PUBLICOS_RISCO = ["P1", "P2"]
CANAIS = ["app_store", "google_play", "web_cartao", "web_pix"]

# Features legíveis (escala original) -> coluna do modelo. "log" = log1p; proporções preenchidas quando não há treino.
LEGIVEIS = ["dias_ativos_mes", "dias_ult_mes_taxa", "tendencia", "minutos_mes", "treinos_3m", "pct_ar_livre",
            "pct_companhia", "treinos_companhia_3m", "zero_treino_2m", "sessoes_app_mes", "conexoes", "posts_3m",
            "relogio", "tempo_casa_meses", "meses_assinante_3m", "dias_ate_renovacao", "recusas_pagto_90d",
            "desligou_antes"]
# Texto (objetivo 5): onboarding pelo regex de extracao.py (empatou com o melhor LLM nos 50 rótulos) e lesão em posts
LEGIVEIS_TEXTO = ["evento_futuro", "dias_ate_evento", "evento_passou_90d", "lesao_posts_90d"]
LOG = ["dias_ativos_mes", "dias_ult_mes_taxa", "minutos_mes", "treinos_3m", "treinos_companhia_3m",
       "sessoes_app_mes", "conexoes", "posts_3m", "tempo_casa_meses", "dias_ate_renovacao",
       "recusas_pagto_90d", "desligou_antes", "dias_ate_evento", "lesao_posts_90d"]
PROPORCOES = ["pct_ar_livre", "pct_companhia"]
VARS_BASE = [f"x_{c}" for c in LEGIVEIS] + ["x_sem_treino_3m", "x_publico_P2"]
VARS_CANAL = [f"x_canal_{c}" for c in CANAIS[:-1]]  # web_pix = referência
VARS_TEXTO = [f"x_{c}" for c in LEGIVEIS_TEXTO]
# Decisões do backtest (notebook 08), regra pré-registrada "entra se o IC95% do ganho pareado de AUC na validação
# excluir zero": canal entra (backtest.canal); texto: ver backtest.vars_texto. O notebook confere esta lista.
VARS_MODELO = VARS_BASE + VARS_CANAL + VARS_TEXTO
# S10 (decisão 107, LGPD art. 11): lesão em posts é dado de saúde; sem consentimento específico não entra em decisão
# automatizada. O modelo de produção v2 usa VARS_MODELO_V2; VARS_MODELO fica para reproduzir a v1.
VARS_SENSIVEIS = ["x_lesao_posts_90d"]
VARS_MODELO_V2 = [v for v in VARS_MODELO if v not in VARS_SENSIVEIS]
# Campos lidos sem data (não dá para reconstruir o valor no corte): ver backtest.campos_estaticos
CAMPOS_ESTATICOS = {
    "usuarios.relogio_conectado": "cadastro atual; entra como `relogio` em todos os cortes (pode ter sido conectado depois do corte)",
    "assinaturas.plano_atual": "fallback do plano em asof.status_em quando não há evento com plano antes do corte",
    "assinaturas.canal_cobranca": "canal da assinatura vigente; fixo por assinatura",
    "usuarios.data_cadastro, sexo, data_nascimento": "não entram no modelo",
}
# Regex do notebook 06 (lesão/pausa; posts de intenção de sair são eco e ficam fora)
LESAO = (r"les[aã]o|lesion|machuc|fisio|tor[cç]i|doendo|joelho|tornozelo|panturrilha|fascite|repouso|"
         r"vou ter que dar uma pausa")
INTENCAO = r"dar um tempo do app|pausa nos treinos e no app|cancelei|vou cancelar"

DESCRICAO = {
    "dias_ativos_mes": ("Dias com treino por mês (média dos 3 meses completos antes do corte, só no tempo como assinante; todas as origens)", "dias/mês"),
    "dias_ult_mes_taxa": ("Dias com treino no último mês completo antes do corte (taxa mensal)", "dias/mês"),
    "tendencia": ("Tendência: log((último mês + 1) / (média 3 meses + 1)); 0 = estável, negativo = caindo", "log-razão"),
    "minutos_mes": ("Minutos de treino por mês (3 meses)", "min/mês"),
    "treinos_3m": ("Treinos nos 3 meses antes do corte", "treinos"),
    "pct_ar_livre": ("% dos treinos ao ar livre (corrida, caminhada, pedal); vazio se não treinou", "proporção 0–1"),
    "pct_companhia": ("% dos treinos feitos com companhia; vazio se não treinou", "proporção 0–1"),
    "treinos_companhia_3m": ("Treinos com companhia nos 3 meses", "treinos"),
    "zero_treino_2m": ("1 = zero treino (todas as origens) nos 2 meses completos antes do corte (\"parado\", decisão 30)", "0/1"),
    "sessoes_app_mes": ("Sessões no app por mês (uso_mensal, 3 meses)", "sessões/mês"),
    "conexoes": ("Conexões sociais no app (seguidores + seguindo) até o corte", "pessoas"),
    "posts_3m": ("Posts no feed nos 3 meses antes do corte", "posts"),
    "relogio": ("1 = tem relógio conectado (cadastro)", "0/1"),
    "tempo_casa_meses": ("Meses desde o início da assinatura vigente", "meses"),
    "meses_assinante_3m": ("Meses (dos 3 da janela de uso) em que já era assinante", "meses 0–3"),
    "dias_ate_renovacao": ("Dias do corte até a próxima cobrança (aniversário mensal no P1, anual no P2)", "dias"),
    "recusas_pagto_90d": ("Cobranças recusadas nos 90 dias antes do corte", "recusas"),
    "desligou_antes": ("Vezes que desligou a renovação automática antes do corte (histórico)", "vezes"),
    "sem_treino_3m": ("1 = nenhum treino nos 3 meses (proporções preenchidas com a média do treino)", "0/1"),
    "publico_P2": ("1 = anual com renovação ligada (P2); 0 = mensal com renovação ligada (P1)", "0/1"),
    "evento_futuro": ("1 = onboarding (respondido antes do corte) cita evento com data ainda por vir (prova, viagem, casamento...)", "0/1"),
    "dias_ate_evento": ("Dias do corte até o evento do onboarding; vazio se não há evento futuro (no modelo: log1p, 0 se vazio)", "dias"),
    "evento_passou_90d": ("1 = o evento do onboarding aconteceu nos 90 dias antes do corte", "0/1"),
    "lesao_posts_90d": ("Posts com menção a lesão/pausa nos 90 dias antes do corte (regex do notebook 06)", "posts"),
    "canal_app_store": ("1 = cobrança pela App Store (referência: web_pix)", "0/1"),
    "canal_google_play": ("1 = cobrança pelo Google Play (referência: web_pix)", "0/1"),
    "canal_web_cartao": ("1 = cobrança no site com cartão (referência: web_pix)", "0/1"),
}


# ----------------------------------------------------------------------------------------------- rótulos
def fim_janela(corte) -> pd.Timestamp:
    return pd.Timestamp(corte) + pd.DateOffset(months=HORIZONTE_MESES)


def rotulos_em(corte, fim=None, ini=None) -> pd.DataFrame:
    """Uma linha por assinante ativo no corte: publico, plano, saiu, desligou e rotulo (NaN para R).
    Só usa eventos e data_fim dentro de [ini, fim); ini = corte por padrão (ex.: ini = 10/08 para o desfecho da campanha)."""
    corte = pd.Timestamp(corte)
    fim = fim_janela(corte) if fim is None else pd.Timestamp(fim)
    ini = corte if ini is None else pd.Timestamp(ini)
    s = asof.status_em(corte)[["user_id", "assinatura_id", "plano", "publico", "data_fim", "canal_cobranca"]]
    s = s.drop_duplicates("user_id", keep="last").copy()
    s["saiu"] = (s["data_fim"].notna() & (s["data_fim"] >= ini) & (s["data_fim"] < fim)).astype(int)
    e = io.eventos()
    desl = set(e.loc[(e["evento"] == "renovacao_automatica_desligada") & (e["data_hora"] >= ini)
                     & (e["data_hora"] < fim), "user_id"])
    s["desligou"] = s["user_id"].isin(desl).astype(int)
    s["rotulo"] = np.where(s["publico"].eq("P1"), s["saiu"],
                           np.where(s["publico"].eq("P2"), (s["saiu"] | s["desligou"]).astype(int), np.nan))
    s["corte"], s["fim_janela"] = corte, fim
    return s.drop(columns="data_fim").reset_index(drop=True)


# ----------------------------------------------------------------------------------------------- features
def _proxima_cobranca(inicio: pd.Series, corte: pd.Timestamp, meses: int) -> pd.Series:
    """Próximo aniversário de `inicio` (passo de `meses`) em ou depois do corte."""
    n = ((corte.year - inicio.dt.year) * 12 + (corte.month - inicio.dt.month)) // meses * meses
    out = pd.Series(pd.NaT, index=inicio.index, dtype="datetime64[ns]")
    for k in (0, meses, 2 * meses):
        cand = pd.Series([i + pd.DateOffset(months=int(m + k)) if pd.notna(i) else pd.NaT
                          for i, m in zip(inicio, n)], index=inicio.index)
        out = out.where(out.notna(), cand.where(cand >= corte))
    return out


def extras_em(corte) -> pd.DataFrame:
    """Features novas (S10) por assinante ativo no corte, só com dado < corte."""
    corte = pd.Timestamp(corte)
    s = asof.status_em(corte).drop_duplicates("user_id", keep="last").set_index("user_id")
    prox = _proxima_cobranca(s["inicio"], corte, 1).where(s["plano"].eq("mensal"),
                                                          _proxima_cobranca(s["inicio"], corte, 12))
    x = pd.DataFrame(index=s.index)
    x["dias_ate_renovacao"] = (prox - corte).dt.total_seconds() / 86400
    p = io.pagamentos()
    p = p[(p["data_hora"] < corte) & (p["data_hora"] >= corte - pd.Timedelta(days=90)) & p["status"].eq("recusado")]
    x["recusas_pagto_90d"] = p.groupby("user_id").size().reindex(x.index, fill_value=0)
    e = io.eventos()
    e = e[(e["data_hora"] < corte) & e["evento"].eq("renovacao_automatica_desligada")]
    x["desligou_antes"] = e.groupby("user_id").size().reindex(x.index, fill_value=0)
    x["canal_cobranca"] = s["canal_cobranca"]
    return x.reset_index()


def texto_em(corte) -> pd.DataFrame:
    """Sinais de texto por assinante ativo no corte, só com texto escrito antes do corte.
    - onboarding (respondido_em < corte), extraído pelo regex de `extracao`: evento futuro x já passado;
    - posts com lesão/pausa (regex do notebook 06) nos 90 dias antes do corte."""
    from . import extracao
    corte = pd.Timestamp(corte)
    ids = pd.Index(asof.status_em(corte)["user_id"].unique(), name="user_id")
    o = io.tabela("onboarding")
    o = o[o["user_id"].isin(ids) & (pd.to_datetime(o["respondido_em"]) < corte)]
    o = o.sort_values("respondido_em").drop_duplicates("user_id", keep="last")
    r = extracao.extrair_regex_df(o)
    data_ev = pd.to_datetime(r["regex_data_evento"]).where(r["regex_tem_evento_com_prazo"].astype(bool))
    ev = pd.Series(data_ev.values, index=pd.Index(o["user_id"].values, name="user_id")).reindex(ids)
    x = pd.DataFrame(index=ids)
    x["evento_futuro"] = (ev >= corte).astype(int)
    x["dias_ate_evento"] = ((ev - corte).dt.total_seconds() / 86400).where(ev >= corte)
    x["evento_passou_90d"] = ((ev < corte) & (ev >= corte - pd.Timedelta(days=90))).astype(int)
    fp = io.tabela("feed_posts", usecols=["user_id", "data_hora", "texto"])
    fp["data_hora"] = io.to_brt(fp["data_hora"])
    fp = fp[(fp["data_hora"] < corte) & (fp["data_hora"] >= corte - pd.Timedelta(days=90)) & fp["user_id"].isin(ids)]
    t = fp["texto"].fillna("")
    les = t.str.contains(LESAO, case=False, regex=True) & ~t.str.contains(INTENCAO, case=False, regex=True)
    x["lesao_posts_90d"] = fp[les].groupby("user_id").size().reindex(ids, fill_value=0)
    return x.reset_index()


def base_em(corte, com_rotulo=True) -> pd.DataFrame:
    """Features legíveis + extras + texto + rótulo, uma linha por assinante ativo no corte (inclui R; filtre depois)."""
    f = (F.features_em(corte).merge(extras_em(corte), on="user_id", how="left")
         .merge(texto_em(corte), on="user_id", how="left"))
    if com_rotulo:
        r = rotulos_em(corte)[["user_id", "saiu", "desligou", "rotulo", "fim_janela"]]
        f = f.merge(r, on="user_id", how="left")
    return f


def base_empilhada(cortes=CORTES_TREINO) -> pd.DataFrame:
    return pd.concat([base_em(c) for c in cortes], ignore_index=True)


def matriz(df: pd.DataFrame, fill: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Colunas do modelo (prefixo x_): log1p nas contagens, proporções sem treino preenchidas com a média da base de
    ajuste (`fill`), indicador sem_treino_3m, público e canal em one-hot."""
    X = pd.DataFrame(index=df.index)
    if fill is None:
        fill = {c: float(df[c].mean()) for c in PROPORCOES}
    for c in LEGIVEIS + [c for c in LEGIVEIS_TEXTO if c in df]:
        v = df[c].astype(float)
        if c in PROPORCOES:
            v = v.fillna(fill[c])
        X[f"x_{c}"] = np.log1p(v.clip(lower=0)) if c in LOG else v
    if "x_dias_ate_evento" in X:
        X["x_dias_ate_evento"] = X["x_dias_ate_evento"].fillna(0)  # sem evento futuro: 0 (lido junto com evento_futuro)
    X["x_sem_treino_3m"] = df["treinos_3m"].eq(0).astype(int)
    X["x_publico_P2"] = df["publico"].eq("P2").astype(int)
    for c in CANAIS[:-1]:
        X[f"x_canal_{c}"] = df["canal_cobranca"].eq(c).astype(int)
    return X, fill


# ----------------------------------------------------------------------------------------------- modelos
def novo_modelo(nome: str, n_estimators: int = 400):
    """Modelos na ordem do plano: logística -> árvore -> Random Forest -> LightGBM."""
    if nome == "logistica":
        return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000))
    if nome == "arvore":
        return DecisionTreeClassifier(max_depth=5, min_samples_leaf=200, random_state=SEED)
    if nome == "rf":
        return RandomForestClassifier(n_estimators=500, min_samples_leaf=50, max_features="sqrt",
                                      n_jobs=-1, random_state=SEED)
    if nome == "lgbm":
        from lightgbm import LGBMClassifier
        return LGBMClassifier(n_estimators=n_estimators, learning_rate=0.02, num_leaves=15, min_child_samples=100,
                              subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
                              random_state=SEED, verbose=-1)
    raise ValueError(nome)


MODELOS = ["logistica", "arvore", "rf", "lgbm"]


def _score(m, X):
    return m.predict_proba(X)[:, 1]


class Calibrador:
    """Platt (sigmoide no logit do escore) ou isotônica, ajustado em predições fora da dobra."""

    def __init__(self, metodo="platt"):
        self.metodo = metodo

    def fit(self, s, y, w=None):
        s = np.clip(np.asarray(s, float), 1e-6, 1 - 1e-6)
        if self.metodo == "platt":
            self.m = _SigmoidCalibration().fit(np.log(s / (1 - s)), np.asarray(y), sample_weight=w)
        else:
            self.m = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(s, np.asarray(y), sample_weight=w)
        return self

    def transform(self, s):
        s = np.clip(np.asarray(s, float), 1e-6, 1 - 1e-6)
        return self.m.predict(np.log(s / (1 - s))) if self.metodo == "platt" else self.m.predict(s)


def oof(nome, X, y, grupos, n_splits=5, **kw) -> np.ndarray:
    """Escore fora da dobra com GroupKFold por usuário: o mesmo user_id nunca está no treino e no teste da dobra."""
    s = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=n_splits).split(X, y, grupos):
        m = novo_modelo(nome, **kw).fit(X.iloc[tr], y.iloc[tr])
        s[te] = _score(m, X.iloc[te])
    return s


class ModeloCalibrado:
    """Modelo ajustado na base toda + calibrador ajustado no OOF por grupo de usuário."""

    def __init__(self, nome, metodo="platt", vars=None, **kw):
        self.nome, self.metodo, self.vars, self.kw = nome, metodo, vars or VARS_MODELO, kw

    def fit(self, X, y, grupos):
        X = X[self.vars]
        self.s_oof = oof(self.nome, X, y, grupos, **self.kw)
        self.cal = Calibrador(self.metodo).fit(self.s_oof, y)
        self.m = novo_modelo(self.nome, **self.kw).fit(X, y)
        return self

    def score(self, X):
        return _score(self.m, X[self.vars])

    def predict(self, X):
        return self.cal.transform(self.score(X))


# ----------------------------------------------------------------------------------------------- métricas
def _top(y, p, w, frac=0.1):
    o = np.argsort(-p, kind="stable")
    cw = np.cumsum(w[o])
    top = o[cw <= frac * w.sum() + 1e-9]
    taxa = np.average(y, weights=w)
    taxa_top = np.average(y[top], weights=w[top]) if len(top) else np.nan
    return taxa_top / taxa, (w[top] * y[top]).sum() / (w * y).sum()


def metricas(y, p, w=None, n_boot=1000, seed=SEED) -> dict:
    """AUC, PR-AUC, Brier (com IC95% bootstrap percentil para AUC e Brier), lift e captura no decil do topo, taxa-base.
    Com `w`, tudo ponderado (IPW); o bootstrap reamostra linhas e leva o peso junto."""
    y, p = np.asarray(y, int), np.asarray(p, float)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    lift, capt = _top(y, p, w)
    out = {"n": int(len(y)), "n_pos": int(y.sum()), "taxa_base": float(np.average(y, weights=w)),
           "p_media": float(np.average(p, weights=w)),
           "auc": float(roc_auc_score(y, p, sample_weight=w)),
           "pr_auc": float(average_precision_score(y, p, sample_weight=w)),
           "brier": float(brier_score_loss(y, p, sample_weight=w)),
           "lift_top10": float(lift), "captura_top10": float(capt)}
    if n_boot:
        rng = np.random.RandomState(seed)
        a, b = [], []
        for _ in range(n_boot):
            i = rng.randint(0, len(y), len(y))
            if y[i].min() == y[i].max():
                continue
            a.append(roc_auc_score(y[i], p[i], sample_weight=w[i]))
            b.append(brier_score_loss(y[i], p[i], sample_weight=w[i]))
        out.update(auc_ic=[float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))],
                   brier_ic=[float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))])
    return out


def curva_calibracao(y, p, w=None, bins=10) -> pd.DataFrame:
    """Decis da predição: média prevista × taxa observada (ponderadas)."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    q = pd.qcut(pd.Series(p).rank(method="first"), bins, labels=False)
    d = pd.DataFrame({"y": y, "p": p, "w": w, "bin": q})
    g = d.groupby("bin")
    return pd.DataFrame({"p_media": g.apply(lambda t: np.average(t.p, weights=t.w)),
                         "taxa_obs": g.apply(lambda t: np.average(t.y, weights=t.w)),
                         "n": g.size()}).reset_index()


def ece(y, p, w=None, bins=10) -> float:
    c = curva_calibracao(y, p, w, bins)
    return float(np.average((c["p_media"] - c["taxa_obs"]).abs(), weights=c["n"]))


# ----------------------------------------------------------------------------------------------- IPW
def pesos_ipw(df: pd.DataFrame, X: pd.DataFrame, tratado: pd.Series) -> pd.Series:
    """Peso do controle = 1 / P(controle | X, público) estimado entre os sorteados; normalizado para que a soma dos
    pesos no controle de cada público iguale o número de sorteados do público. Tratados recebem 0."""
    ctrl = (~tratado.astype(bool)).astype(int)
    lr = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000)).fit(X, ctrl)
    ps = pd.Series(lr.predict_proba(X)[:, 1], index=df.index)
    w = (1 / ps).where(ctrl.eq(1), 0.0)
    for pub, g in df.groupby("publico"):
        m = ctrl.loc[g.index].eq(1)
        w.loc[g.index[m]] *= len(g) / w.loc[g.index[m]].sum()
    return w.rename("peso_ipw"), ps.rename("p_controle")


def smd(x: pd.Series, grupo: pd.Series, w: pd.Series | None = None) -> float:
    """Diferença padronizada de médias (controle − tratados), opcionalmente com peso no controle."""
    a, b = x[grupo.eq(1)], x[grupo.eq(0)]
    wa = None if w is None else w[grupo.eq(1)]
    ma = np.average(a, weights=wa)
    sd = np.sqrt((a.var() + b.var()) / 2)
    return float((ma - b.mean()) / sd) if sd > 0 else 0.0


# ----------------------------------------------------------------------------------------------- SHAP
def shap_lgbm(modelo, X: pd.DataFrame) -> pd.DataFrame:
    """Valores SHAP (TreeSHAP, escala log-odds do escore bruto) do LightGBM; colunas = features + 'base'."""
    m = modelo.m if isinstance(modelo, ModeloCalibrado) else modelo
    vars = modelo.vars if isinstance(modelo, ModeloCalibrado) else list(X.columns)
    c = m.booster_.predict(X[vars], pred_contrib=True)
    return pd.DataFrame(c, index=X.index, columns=list(vars) + ["base"])


def importancia_global(sv: pd.DataFrame) -> pd.Series:
    return sv.drop(columns="base").abs().mean().sort_values(ascending=False)


def top_fatores(sv: pd.DataFrame, legivel: pd.DataFrame | None = None, k: int = 3) -> pd.DataFrame:
    """Top-k fatores por cliente (maior |SHAP|): nome legível, valor legível, SHAP e direção (aumenta/reduz risco)."""
    S = sv.drop(columns="base")
    nomes = np.array([c[2:] if c.startswith("x_") else c for c in S.columns])
    ordem = np.argsort(-S.abs().values, axis=1)[:, :k]
    out = pd.DataFrame(index=S.index)
    for j in range(k):
        idx = ordem[:, j]
        nm = nomes[idx]
        out[f"fator{j+1}"] = nm
        out[f"shap{j+1}"] = S.values[np.arange(len(S)), idx]
        out[f"direcao{j+1}"] = np.where(out[f"shap{j+1}"] > 0, "aumenta risco", "reduz risco")
        if legivel is not None:
            out[f"valor{j+1}"] = [legivel.at[i, n] if n in legivel.columns else np.nan for i, n in zip(S.index, nm)]
    return out


# ----------------------------------------------------------------------------------------------- recalibração de produção
def recalibrar_cv(s, y, w, publico, por_publico=False, n_splits=5, seed=SEED) -> np.ndarray:
    """Platt refeito numa coorte recente (controle de 31/07), com validação cruzada estratificada por público × rótulo:
    devolve a probabilidade recalibrada fora da dobra (cada cliente calibrado por um Platt que não viu o rótulo dele)."""
    from sklearn.model_selection import StratifiedKFold
    s, y, w, publico = np.asarray(s), np.asarray(y), np.asarray(w, float), np.asarray(publico)
    out = np.zeros(len(y))
    strat = pd.Series(publico).astype(str) + "|" + pd.Series(y).astype(str)
    for tr, te in StratifiedKFold(n_splits, shuffle=True, random_state=seed).split(s, strat):
        for g in (np.unique(publico) if por_publico else [None]):
            a = tr if g is None else tr[publico[tr] == g]
            b = te if g is None else te[publico[te] == g]
            out[b] = Calibrador("platt").fit(s[a], y[a], w[a]).transform(s[b])
    return out


class RecalibradorProducao:
    """Platt (global ou por público) ajustado em toda a coorte recente, para pontuar a carteira de hoje."""

    def __init__(self, por_publico=False):
        self.por_publico = por_publico

    def fit(self, s, y, w, publico):
        s, y, w, publico = np.asarray(s), np.asarray(y), np.asarray(w, float), np.asarray(publico)
        grupos = list(np.unique(publico)) if self.por_publico else [None]
        self.cal = {}
        for g in grupos:
            m = np.ones(len(s), bool) if g is None else publico == g
            self.cal[g] = Calibrador("platt").fit(s[m], y[m], w[m])
        return self

    def transform(self, s, publico):
        s, publico = np.asarray(s), np.asarray(publico)
        if not self.por_publico:
            return self.cal[None].transform(s)
        out = np.zeros(len(s))
        for g, c in self.cal.items():
            out[publico == g] = c.transform(s[publico == g])
        return out


# ----------------------------------------------------------------------------------------------- pontos de operação
def _top_k_mask(p, w, k):
    """Seleciona os de maior p até a soma dos pesos (população representada) chegar a k."""
    o = np.argsort(-p, kind="stable")
    cw = np.cumsum(w[o])
    m = np.zeros(len(p), bool)
    m[o[cw <= k + 1e-9]] = True
    return m


def confusao(y, sel, w) -> dict:
    """Matriz de confusão ponderada (em pessoas da população representada) + precisão e recall."""
    y, sel, w = np.asarray(y, bool), np.asarray(sel, bool), np.asarray(w, float)
    tp, fp = w[sel & y].sum(), w[sel & ~y].sum()
    fn, tn = w[~sel & y].sum(), w[~sel & ~y].sum()
    return {"vp": float(tp), "fp": float(fp), "fn": float(fn), "vn": float(tn),
            "precisao": float(tp / (tp + fp)) if tp + fp > 0 else float("nan"),
            "recall": float(tp / (tp + fn)) if tp + fn > 0 else float("nan")}


def ponto_operacao(y, p, w, k=None, frac=None, n_boot=1000, seed=SEED) -> dict:
    """Top-k pessoas da população (soma dos pesos IPW) ou top-fração; IC95% bootstrap de precisão e recall."""
    y, p, w = np.asarray(y, int), np.asarray(p, float), np.asarray(w, float)
    kk = (frac * w.sum()) if k is None else min(k, w.sum())
    sel = _top_k_mask(p, w, kk)
    out = confusao(y, sel, w)
    out.update(k_populacao=float(kk), frac_populacao=float(kk / w.sum()),
               limiar_p=float(p[sel].min()) if sel.any() else float("nan"))
    if n_boot:
        rng = np.random.RandomState(seed)
        pr, rc = [], []
        for _ in range(n_boot):
            i = rng.randint(0, len(y), len(y))
            c = confusao(y[i], _top_k_mask(p[i], w[i], kk / w.sum() * w[i].sum()), w[i])
            pr.append(c["precisao"]); rc.append(c["recall"])
        out.update(precisao_ic=[float(np.nanpercentile(pr, 2.5)), float(np.nanpercentile(pr, 97.5))],
                   recall_ic=[float(np.nanpercentile(rc, 2.5)), float(np.nanpercentile(rc, 97.5))])
    return out


# ----------------------------------------------------------------------------------------------- uplift por tercil
def uplift(yt, yc, n_boot=1000, seed=SEED) -> dict:
    """Uplift absoluto (tratado − controle, p.p.) com IC95% bootstrap percentil (reamostra cada braço)."""
    yt, yc = np.asarray(yt, float), np.asarray(yc, float)
    d = yt.mean() - yc.mean()
    se = np.sqrt(yt.var(ddof=1) / len(yt) + yc.var(ddof=1) / len(yc))
    rng = np.random.RandomState(seed)
    bt = [rng.choice(yt, len(yt)).mean() - rng.choice(yc, len(yc)).mean() for _ in range(n_boot)]
    return {"n_t": int(len(yt)), "n_c": int(len(yc)), "taxa_t": float(yt.mean()), "taxa_c": float(yc.mean()),
            "uplift_pp": float(d * 100), "se_pp": float(se * 100),
            "ic_lo_pp": float(np.percentile(bt, 2.5) * 100), "ic_hi_pp": float(np.percentile(bt, 97.5) * 100)}


def interacao_tercil(ups: list) -> dict:
    """Heterogeneidade do uplift entre tercis: Q de Cochran (gl = k − 1) e diferença T3 − T1 com teste z."""
    from scipy import stats
    u = np.array([r["uplift_pp"] for r in ups]); se = np.array([r["se_pp"] for r in ups])
    wv = 1 / se ** 2
    q = float((wv * (u - (wv * u).sum() / wv.sum()) ** 2).sum())
    d = u[-1] - u[0]; sd = np.sqrt(se[-1] ** 2 + se[0] ** 2)
    return {"Q": q, "gl": int(len(u) - 1), "p_Q": float(stats.chi2.sf(q, len(u) - 1)),
            "t3_menos_t1_pp": float(d), "t3_menos_t1_ic": [float(d - 1.96 * sd), float(d + 1.96 * sd)],
            "p_t3_t1": float(2 * stats.norm.sf(abs(d / sd)))}
