"""Política v2 da S10 (após a Aula 7, 24/11): "um score, três cortes".

O mesmo score (LightGBM do backtest + Platt de produção, risco de 60 dias) decide três coisas diferentes, cada uma
com o seu preço do erro (decisões 87–90):

1. **Cobertura** (e-mail no dia 0 + 1 push no dia 3, com o desafio). O falso positivo custa quase nada (e-mail + fadiga
   [H]); o falso negativo custa a retenção que o desafio traria. Corte = break-even de cobertura
   p*_cob = custo do contato ÷ (uplift relativo do estrato × valor de reter) ≈ 2%: entra quase todo ativo. Pesa o
   **recall**. Fica de fora quem está parado (P2 parado = "não perturbe", decisão 30), o holdout e o R.
2. **Cupom** (30% por 3 meses, só no mensal). O falso positivo queima o resgate (r × R$ 35,91). Corte = fórmula de
   break-even, não o pico da curva: t* = r × R$ 35,91 ÷ (uplift relativo EXTRA do cupom sobre o desafio × valor de
   reter). Pesa a **precisão**. Opera por percentil dentro do P1 (robusto a deriva de calibração).
3. **WhatsApp e CS** não têm threshold de preço: são **testes top-N** dentro dos tetos do enunciado (o score ordena,
   a campanha de agosto não testou esses canais). Topo 300 → teste da ligação do CS (E3); próximos 1.500 → teste do
   WhatsApp (E2). Escada low/mid/high touch.

Tudo aqui é função pura de (carteira, premissas, cortes); sorteios por hash do user_id, com os mesmos sais da v1
(o holdout permanente continua o mesmo). Funções de avaliação aceitam qualquer dobra com (y, score, peso), para a
validação temporal da 1.1b reaproveitar.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from vitaliza import politica as pl

ALFA, PODER = 0.05, 0.80
Z80_UNI = float(norm.ppf(0.80))  # IC80% unilateral (regra dos gates de valor esperado, experimentos.gates.regra)
SAIS = {"holdout": "controle", "e1": "cupom", "e2": "whatsapp", "e3": "cs", "e4": "religamento", "e5": "texto"}  # v1 + E4/E5
CADENCIA_DIAS = 60  # cada cliente elegível recebe o ciclo uma vez a cada 60 dias (decisão 100)
MESES_POR_CICLO = 2  # a carteira roda em duas metades por hash, uma por mês


# ============================================================================================ valor (LTV)
def meses_mensal(c: dict) -> float:
    """Meses de margem esperados de um mensal retido no horizonte: Σ_{t<H} (1 − k)^t."""
    H, k = int(c["horizonte_meses"]), c["churn_pos_retencao_k"]
    return (1 - (1 - k) ** H) / k if k > 0 else float(H)


def ltv(plano, canal, c: dict) -> np.ndarray:
    """LTV de 12 meses, líquido de taxa do canal e do custo de servir, SEM φ (o valor de um assinante, não o de uma
    retenção). Mensal: margem × Σ (1 − k)^t. Anual: margem do ciclo × (1 − religamento). É o 'LTV' da fórmula da
    Aula 7 (perda por falso negativo)."""
    rec = pl.receita_liquida_mensal(plano, canal, c)
    margem = rec - c["custo_servir_mes"]
    plano = np.asarray(plano)
    return np.where(plano == "anual", (1 - c["religamento_anual"]) * margem * min(int(c["horizonte_meses"]), 12),
                    margem * meses_mensal(c))


def phi_do_plano(plano, c: dict) -> np.ndarray:
    """φ por plano: mensal = persistencia_phi; anual = persistencia_phi_anual (se definido) [H]."""
    return np.where(np.asarray(plano) == "anual", c.get("persistencia_phi_anual", c["persistencia_phi"]),
                    c["persistencia_phi"])


def valor_reter(plano, canal, c: dict) -> np.ndarray:
    """Valor de UMA saída evitada = φ × LTV (= politica.valor_retencao), com φ do plano. φ: fração do efeito medido
    em 51 dias que vira retenção real [H]."""
    return phi_do_plano(plano, c) * ltv(plano, canal, c)


def uplift_rel(c: dict, chave: str) -> float:
    return pl.uplift_relativo(c, chave)


def uplift_rel_extra_cupom(c: dict) -> float:
    """Uplift relativo EXTRA do cupom sobre o desafio no mensal (fração do churn sem contato que o cupom evita a mais).
    = (efeito do desafio − efeito do cupom) ÷ taxa do controle."""
    return uplift_rel(c, "uplift_mensal_cupom") - uplift_rel(c, "uplift_mensal_desafio")


def custo_contato_padrao(c: dict) -> float:
    """E-mail + push + fadiga [H]: o preço de um falso positivo na cobertura."""
    return c["custo_email"] + c["custo_push"] + c.get("custo_fadiga_contato", 0.0)


# ============================================================================================ break-evens
def p_star_cobertura(V, u_rel: float, c: dict):
    """Break-even da cobertura: p a partir do qual o desafio por e-mail + push se paga."""
    return custo_contato_padrao(c) / (u_rel * np.asarray(V, float))


def p_star_cupom(V, c: dict, r: float | None = None, du: float | None = None, phi_rel: float = 1.0):
    """t* do cupom = r × custo do cupom ÷ (uplift relativo extra × valor de reter). `phi_rel` escala o valor (φ do
    estado ÷ φ base) na matriz de payoff."""
    r = c["resgate_r"] if r is None else r
    du = uplift_rel_extra_cupom(c) if du is None else du
    with np.errstate(divide="ignore"):
        return r * c["custo_cupom_mensal"] / (du * np.asarray(V, float) * phi_rel)


def p_star_canal(custo_canal: float, V, u_rel: float, c: dict):
    """Precisão de break-even de um canal extra SE ele repetir o uplift relativo do desafio [H]."""
    return (custo_canal + c.get("custo_fadiga_contato", 0.0)) / (u_rel * np.asarray(V, float))


def uplift_minimo_canal(custo_canal: float, precisao: float, V: float, c: dict) -> float:
    """Uplift relativo incremental mínimo que um canal extra precisa ter, dada a precisão do top-N."""
    return (custo_canal + c.get("custo_fadiga_contato", 0.0)) / (precisao * V)


def be_reducao_cupom(V: float, c: dict, r: float | None = None) -> float:
    """Redução absoluta extra de saída (p.p./100) que paga o resgate (não depende de p): r × custo ÷ V."""
    r = c["resgate_r"] if r is None else r
    return r * c["custo_cupom_mensal"] / V


# ============================================================================================ cortes e métricas
def frac_acima(p, t: float, w=None) -> float:
    """Fração (ponderada) do público com score ≥ t."""
    p = np.asarray(p, float)
    w = np.ones_like(p) if w is None else np.asarray(w, float)
    return float(w[p >= t].sum() / w.sum())


def limiar_topo(p, frac: float, w=None) -> float:
    """Menor score do topo `frac` (ponderado) do público: o corte por percentil."""
    p = np.asarray(p, float)
    w = np.ones_like(p) if w is None else np.asarray(w, float)
    o = np.argsort(-p, kind="stable")
    cw = np.cumsum(w[o]) / w.sum()
    i = int(np.searchsorted(cw, frac - 1e-12))
    return float(p[o][min(i, len(p) - 1)])


def topo(p, frac: float, w=None) -> np.ndarray:
    """Máscara do topo `frac` (ponderado) por score, com desempate estável."""
    p = np.asarray(p, float)
    w = np.ones_like(p) if w is None else np.asarray(w, float)
    o = np.argsort(-p, kind="stable")
    cw = np.cumsum(w[o]) / w.sum()
    m = np.zeros(len(p), bool)
    m[o[cw <= frac + 1e-12]] = True
    if not m.any() and len(p):
        m[o[0]] = True
    return m


def metricas(y, sel, w=None) -> dict:
    """Precisão, recall e tamanho (ponderados) de uma seleção."""
    y = np.asarray(y, float)
    sel = np.asarray(sel, bool)
    w = np.ones_like(y) if w is None else np.asarray(w, float)
    pos = (w * y).sum()
    n_sel, vp = w[sel].sum(), (w * y)[sel].sum()
    return {"frac": float(n_sel / w.sum()), "n_w": float(n_sel), "precisao": float(vp / n_sel) if n_sel else np.nan,
            "recall": float(vp / pos) if pos else np.nan, "vp_w": float(vp), "fp_w": float(n_sel - vp),
            "fn_w": float(pos - vp), "vn_w": float(w.sum() - n_sel - (pos - vp)), "n_linhas": int(sel.sum()),
            "positivos_linhas": int(y[sel].sum())}


def bootstrap_topo(y, p, w, fracs, B: int = 2000, semente: int = 42) -> pd.DataFrame:
    """IC95% bootstrap (reamostra linhas) de precisão e recall do topo `frac` de uma dobra (y, score, peso)."""
    y, p, w = (np.asarray(a, float) for a in (y, p, w))
    rng = np.random.default_rng(semente)
    n = len(y)
    res = {f: {"precisao": [], "recall": []} for f in fracs}
    for _ in range(B):
        i = rng.integers(0, n, n)
        for f in fracs:
            m = metricas(y[i], topo(p[i], f, w[i]), w[i])
            res[f]["precisao"].append(m["precisao"])
            res[f]["recall"].append(m["recall"])
    out = []
    for f in fracs:
        m = metricas(y, topo(p, f, w), w)
        pr, rc = np.array(res[f]["precisao"]), np.array(res[f]["recall"])
        out.append({"frac": f, **m, "precisao_ic": [float(np.nanpercentile(pr, 2.5)), float(np.nanpercentile(pr, 97.5))],
                    "recall_ic": [float(np.nanpercentile(rc, 2.5)), float(np.nanpercentile(rc, 97.5))],
                    "precisao_boot": pr})
    return pd.DataFrame(out)


# ============================================================================================ lucro por cliente
def ganho_cupom_extra(p_ou_y, V, c: dict, r: float | None = None, du: float | None = None, phi_rel: float = 1.0):
    """Ganho do cupom NO LUGAR do desafio (mesmo canal): Δu × p × V − r × custo. Com y no lugar de p (dobra rotulada),
    é o lucro realizado esperado dado o desfecho sem contato."""
    r = c["resgate_r"] if r is None else r
    du = uplift_rel_extra_cupom(c) if du is None else du
    return du * np.asarray(p_ou_y, float) * np.asarray(V, float) * phi_rel - r * c["custo_cupom_mensal"]


def ganho_desafio(publico, p_ou_y, V, c: dict, u_p1: float | None = None, u_p2: float | None = None):
    """Ganho do desafio por e-mail + push contra não contatar (P1 e P2 ativos): u × p × V − e-mail − push − fadiga."""
    u_p1 = uplift_rel(c, "uplift_mensal_desafio") if u_p1 is None else u_p1
    u_p2 = uplift_rel(c, "uplift_anual_ativo_desafio") if u_p2 is None else u_p2
    u = np.where(np.asarray(publico) == "P1", u_p1, u_p2)
    return u * np.asarray(p_ou_y, float) * np.asarray(V, float) - custo_contato_padrao(c)


def curva_cupom(p_ou_y, V, ordem_score, c: dict, w=None, **kw) -> pd.DataFrame:
    """Lucro acumulado do cupom (sobre o desafio) dando cupom do maior score para o menor."""
    g = ganho_cupom_extra(p_ou_y, V, c, **kw)
    w = np.ones_like(g) if w is None else np.asarray(w, float)
    o = np.asarray(ordem_score)
    return pd.DataFrame({"frac": np.cumsum(w[o]) / w.sum(), "lucro": np.cumsum((g * w)[o])})


def sortear_uplifts(camp: dict, B: int, rng: np.random.Generator) -> pd.DataFrame:
    """Uplifts relativos sorteados a partir das taxas da campanha (tratado e controle ~ normal com erro-padrão
    binomial; o controle do mensal é o mesmo para desafio e cupom). Reproduz o IC95% Wald de `campanha`."""
    def taxa(chave, lado):
        p, n = camp[chave][f"p_{lado}"], camp[chave][f"n_{lado}"]
        return rng.normal(p, np.sqrt(p * (1 - p) / n), B)
    pc_m = taxa("mensal_desafio", "c")
    pt_d, pt_c = taxa("mensal_desafio", "t"), taxa("mensal_cupom", "t")
    pc_a, pt_a = taxa("anual_ligado_ativo_desafio", "c"), taxa("anual_ligado_ativo_desafio", "t")
    pc_r, pt_r = taxa("religamento_desligados_desafio", "c"), taxa("religamento_desligados_desafio", "t")
    return pd.DataFrame({"u_d": (pc_m - pt_d) / pc_m, "u_c": (pc_m - pt_c) / pc_m, "u_a": (pc_a - pt_a) / pc_a,
                         "ef_r": pt_r - pc_r})


# ============================================================================================ matriz de payoff
def estados_payoff(c: dict, camp: dict) -> pd.DataFrame:
    """Estados do mundo = resgate × persistência φ × uplift extra do cupom (3 × 3 × 3), cada valor com a origem."""
    clique = c["resgate_r"]
    du_c = camp["mensal_cupom_vs_desafio"]
    taxa_c = c["uplift_mensal_cupom__controle"]
    r_niv = [(0.5 * clique, "½ clique [H]: nem todo clique resgata"),
             (clique, "clique observado (campanha.taxa_clique_cupom)"),
             (2 * clique, "2 × clique [H] (premissas.resgate_r pessimista)")]
    phi_niv = [(0.25, "premissas.persistencia_phi pessimista [H]"), (0.5, "premissas.persistencia_phi base [H]"),
               (1.0, "premissas.persistencia_phi otimista [H]")]
    du_niv = [(max(0.0, -du_c["ic_hi"]) / taxa_c, "limite do IC95% mais perto de zero (campanha.mensal_cupom_vs_desafio)"),
              (-du_c["efeito"] / taxa_c, "ponto (campanha.mensal_cupom_vs_desafio)"),
              (-du_c["ic_lo"] / taxa_c, "limite do IC95% mais longe de zero (campanha.mensal_cupom_vs_desafio)")]
    rows = []
    for (r, ro), (ph, po), (du, duo) in [(a, b, d) for a in r_niv for b in phi_niv for d in du_niv]:
        rows.append({"resgate_r": r, "phi": ph, "du_rel": du, "origem_r": ro, "origem_phi": po, "origem_du": duo})
    e = pd.DataFrame(rows)
    nome_r = {0: "r baixo", 1: "r clique", 2: "r alto"}
    nome_p = {0: "φ 0,25", 1: "φ 0,5", 2: "φ 1"}
    nome_d = {0: "Δu ≈ 0", 1: "Δu ponto", 2: "Δu alto"}
    e["estado"] = [f"{nome_r[i // 9]} · {nome_p[(i // 3) % 3]} · {nome_d[i % 3]}" for i in range(len(e))]
    return e


def matriz_payoff(p, ltv_i, cortes, estados: pd.DataFrame, c: dict) -> pd.DataFrame:
    """Payoff (R$/onda) de dar cupom a quem tem score ≥ corte, no lugar do desafio, em cada estado:
    Σ (Δu × p × φ × LTV − r × custo do cupom). Linhas = cortes (ações), colunas = estados."""
    p, L = np.asarray(p, float), np.asarray(ltv_i, float)
    out = {}
    for t in cortes:
        m = p >= t
        sp, spl = m.sum(), (p * L)[m].sum()
        out[t] = [e.du_rel * e.phi * spl - e.resgate_r * c["custo_cupom_mensal"] * sp for e in estados.itertuples()]
    return pd.DataFrame(out, index=estados["estado"]).T


def criterios_decisao(M: pd.DataFrame) -> dict:
    """Maximin, Laplace, Maximax e minimax regret sobre a matriz (linhas = ações, colunas = estados)."""
    regret = M.max(axis=0) - M
    v = {"maximin": M.min(axis=1), "laplace": M.mean(axis=1), "maximax": M.max(axis=1),
         "minimax_regret": regret.max(axis=1)}
    esc = {"maximin": v["maximin"].idxmax(), "laplace": v["laplace"].idxmax(), "maximax": v["maximax"].idxmax(),
           "minimax_regret": v["minimax_regret"].idxmin()}
    return {"valores": {k: {str(a): float(x) for a, x in s.items()} for k, s in v.items()},
            "escolha": {k: (float(a) if not isinstance(a, str) else a) for k, a in esc.items()},
            "regret": regret}


# ============================================================================================ poder e ondas
def poder(p0: float, delta: float, n_t: float, n_c: float, alfa: float = ALFA) -> float:
    """Poder do teste z bicaudal para p_t − p_c = delta, com p_c = p0 (mesma função do notebook 14)."""
    p1 = p0 + delta
    pb = (n_t * p1 + n_c * p0) / (n_t + n_c)
    se0 = np.sqrt(pb * (1 - pb) * (1 / n_t + 1 / n_c))
    se1 = np.sqrt(p1 * (1 - p1) / n_t + p0 * (1 - p0) / n_c)
    z = norm.ppf(1 - alfa / 2)
    return float(norm.cdf((abs(delta) - z * se0) / se1) + norm.cdf((-abs(delta) - z * se0) / se1))


def mde(p0: float, n_t: float, n_c: float, sentido: int = -1, alvo: float = PODER) -> float:
    """Menor |delta| com poder ≥ alvo; sentido −1 = redução (churn)."""
    lo, hi = 1e-6, (p0 if sentido < 0 else 1 - p0) - 1e-6
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if poder(p0, sentido * m, n_t, n_c) < alvo else (lo, m)
    return float(hi)


def se_reducao(p0: float, delta: float, n_t: float, n_c: float) -> float:
    """Erro-padrão da redução estimada (controle − tratado), variância não combinada."""
    p1 = max(p0 - delta, 1e-6)
    return float(np.sqrt(p0 * (1 - p0) / n_c + p1 * (1 - p1) / n_t))


def prob_gate(p0: float, delta: float, be: float, n_t: float, n_c: float) -> dict:
    """Gate de valor esperado (experimentos.gates.regra): adota se a redução estimada ≥ break-even E o IC80%
    unilateral exclui dano (redução > 0); abandona se o limite superior do IC80% unilateral < break-even.
    Devolve P(adotar) e P(abandonar) quando a redução verdadeira é `delta`."""
    se = se_reducao(p0, delta, n_t, n_c)
    lim = max(be, Z80_UNI * se)
    return {"se": se, "p_adotar": float(1 - norm.cdf((lim - delta) / se)),
            "p_abandonar": float(norm.cdf((be - Z80_UNI * se - delta) / se))}


def ondas_para(fn, max_ondas: int = 24) -> int | None:
    """Menor número de ciclos k (1..max) com fn(k) verdadeiro (nome antigo mantido por compatibilidade)."""
    for k in range(1, max_ondas + 1):
        if fn(k):
            return k
    return None


def semana_conclusao(ciclos: int, janela_dias: int = 61, fechamento_dias: int = 7) -> float:
    """Semana (desde o 1º envio) em que um teste com `ciclos` ciclos de n fecha, na cadência de 60 dias por cliente:
    cada ciclo inscreve metade da carteira por mês (2 meses por ciclo); o último envio é no início do mês
    2 × ciclos e a leitura vem depois da janela de 60 dias + 1 semana de fechamento."""
    ultimo_envio = (ciclos * MESES_POR_CICLO - 1) * 30.44 / 7
    return float(ultimo_envio + (janela_dias + fechamento_dias) / 7)


def _bracos_estratificados(pop, estrato, u, frac):
    """Sorteio estratificado: dentro de cada estrato, ordena pelo hash e marca o braço B na proporção `frac`
    (contagem tipo Bresenham), o que deixa cada célula E2/E3 balanceada no E1."""
    b = np.zeros(len(pop), bool)
    for s in np.unique(estrato[pop]):
        idx = np.where(pop & (estrato == s))[0]
        idx = idx[np.argsort(u[idx], kind="stable")]
        r = np.arange(len(idx))
        b[idx] = np.floor((r + 1) * frac + 1e-9) > np.floor(r * frac + 1e-9)
    return b


# ============================================================================================ regra v2 por cliente
def decidir_v2(carteira: pd.DataFrame, c: dict, t_cupom: float, n_topo_cs: int = 300, n_topo_wa: int = 1500,
               frac_teste: float = 0.5, orcamento: float | None = None) -> pd.DataFrame:
    """Aplica "um score, três cortes" e os testes; 1 linha por cliente.

    Ordem (sorteios por hash, nunca por ganho):
    1. holdout permanente de 10% (mesmo sal da v1: mesmas pessoas);
    2. P2 parado → deixar quieto ("não perturbe"); P1 parado → não contatar (decisão 30); R → deixar ir (o e-mail de
       agosto não moveu o religamento e o score não cobre o R);
    3. cobertura: P1/P2 ativos com p ≥ p*_cob (ganho do desafio > 0) → desafio por e-mail + 1 push;
    4. E1 (oferta): P1 da cobertura com p ≥ t_cupom → 50/50 cupom × desafio (braço cupom reservado a 100% de resgate;
       se não couber no saldo, a fração cai ANTES do sorteio);
    5. E3 (high touch): topo `n_topo_cs` da cobertura por score → 50/50 ligação do CS (+ e-mail) × só e-mail;
    6. E2 (mid touch): os `n_topo_wa` seguintes → 50/50 WhatsApp (+ e-mail) × só e-mail;
    7. E4 (R ativo, fora do holdout): 50/50 e-mail de religamento × nada (ganho = efeito absoluto de agosto × V − custo);
    8. E5 (conteúdo, toda a cobertura): 50/50 texto da IA com o gancho do segmento × template genérico; a oferta e o
       canal não mudam, só o conteúdo (ganho igual no base [H]).
    O ganho de WhatsApp e CS é zero no base [H] (canais não testados): entram como custo do aprendizado.
    Unidade: UM ciclo de 60 dias da carteira inteira (cada cliente recebe o ciclo uma vez a cada 60 dias; a operação
    roda metade da carteira por mês). Tetos e orçamento mensais ficam folgados: em regime, metade por mês."""
    orcamento = float(c["orcamento_crm_mes"] if orcamento is None else orcamento)
    d = pl.preparar(carteira, c)
    n = len(d)
    pub, parado = d["publico"].to_numpy(), d["parado"].to_numpy()
    p = np.nan_to_num(d["p_churn"].to_numpy(float), nan=0.0)
    V = d["valor_retencao_brl"].to_numpy()
    u = {k: pl.sorteio(d["user_id"], s) for k, s in SAIS.items()}
    holdout = u["holdout"] < c["controle_permanente"]
    ativo = np.isin(pub, ["P1", "P2"]) & ~parado
    g_des = ganho_desafio(pub, p, V, c)
    g_cup_extra = np.where(pub == "P1", ganho_cupom_extra(p, V, c), np.nan)
    cobertura = ativo & (g_des > 0)
    contato = cobertura & ~holdout

    acao = np.full(n, "não contatar", dtype=object)
    motivo = np.full(n, "", dtype=object)
    camada = np.full(n, "nenhuma", dtype=object)
    oferta = np.full(n, "nenhuma", dtype=object)
    canal = np.full(n, "nenhum", dtype=object)
    canal_extra = np.full(n, "nenhum", dtype=object)
    e1 = np.full(n, "", dtype=object)
    e2 = np.full(n, "", dtype=object)
    e3 = np.full(n, "", dtype=object)

    acao[holdout] = "holdout"
    motivo[holdout] = "holdout permanente de 10%: nenhum contato; mede o lucro incremental da política (hash)"
    m = (pub == "P2") & parado & ~holdout
    acao[m], motivo[m] = "deixar quieto", "P2 parado: qualquer mensagem eleva o desligamento ('não perturbe')"
    m = (pub == "P1") & parado & ~holdout
    motivo[m] = "P1 parado: zero atividade em 2 meses; fora do contato (decisão 30)"
    m = (pub == "R") & ~holdout
    acao[m] = "deixar ir"
    motivo[m] = ("R (renovação desligada): o score não cobre o R e o e-mail de agosto não moveu o religamento de forma "
                 "mensurável; fica sem contato, salvo o teste E4")
    m = ativo & ~cobertura & ~holdout
    motivo[m] = "abaixo do break-even de cobertura (p < p*_cob): o e-mail não se paga"
    acao[contato], camada[contato], oferta[contato], canal[contato] = "contatar", "cobertura", "desafio", "e-mail"
    motivo[contato] = ("cobertura: desafio por e-mail no dia 0 + 1 push no dia 3, uma vez a cada 60 dias "
                       "(p ≥ p*_cob; pesa o recall)")
    # E4 · teste barato no R ativo: e-mail de religamento × nada (a decisão "deixar ir" depende da fadiga [H])
    e4 = np.full(n, "", dtype=object)
    pop_e4 = (pub == "R") & ~parado & ~holdout
    b4 = pop_e4 & (u["e4"] < frac_teste)
    e4[pop_e4] = np.where(b4[pop_e4], "E4-e-mail", "E4-controle")
    acao[b4], camada[b4], oferta[b4], canal[b4] = "contatar", "teste R", "religamento", "e-mail"
    motivo[b4] = "R ativo: e-mail de religamento (E4, 50/50 por hash); testa se a decisão 'deixar ir' se sustenta"
    motivo[pop_e4 & ~b4] = "R ativo: controle do E4 (deixar ir)"
    # E5 · conteúdo: na cobertura, texto da IA com o gancho do segmento × template genérico (mesma oferta, mesmo canal)
    e5 = np.where(contato, np.where(u["e5"] < frac_teste, "E5-IA", "E5-template"), "").astype(object)

    # 4. E1 — oferta (cupom × desafio) acima de t*
    pop_e1 = contato & (pub == "P1") & (p >= t_cupom)
    # 5–6. E3 e E2 — canais por posição no score dentro da cobertura
    ordem = np.lexsort((d["user_id"].to_numpy(), -p))
    ordem = ordem[contato[ordem]]
    rank = np.full(n, np.nan)
    rank[ordem] = np.arange(1, len(ordem) + 1)
    pop_e3 = contato & (rank <= n_topo_cs)
    pop_e2 = contato & (rank > n_topo_cs) & (rank <= n_topo_cs + n_topo_wa)
    cs = pop_e3 & (u["e3"] < frac_teste)
    wa = pop_e2 & (u["e2"] < frac_teste)
    assert cs.sum() <= c["teto_cs_mes"] and wa.sum() <= c["teto_whatsapp_mes"]
    e3[pop_e3] = np.where(cs[pop_e3], "E3-ligação", "E3-controle")
    e2[pop_e2] = np.where(wa[pop_e2], "E2-WhatsApp", "E2-controle")
    canal_extra[cs], canal_extra[wa] = "ligacao_cs", "whatsapp"

    custo_email = float(pl.custo_canal(["e-mail"], c)[0])
    # o ciclo de 60 dias se espalha por 2 meses: o teto do ciclo é 2 × (orçamento mensal − IA)
    saldo = (MESES_POR_CICLO * (orcamento - c["genai_mes"]) - custo_email * (contato.sum() + b4.sum())
             - c["custo_cs"] * cs.sum() - c["custo_whatsapp"] * wa.sum())
    reserva = c["resgate_reserva_orcamento"] * c["custo_cupom_mensal"]
    n_e1 = int(pop_e1.sum())
    f_max = saldo / (n_e1 * reserva) if (n_e1 and reserva > 0) else 1.0
    f_eff = float(max(0.0, min(frac_teste, f_max)))
    estrato = np.char.add(e2.astype(str), np.char.add("|", e3.astype(str)))
    braco_b = _bracos_estratificados(pop_e1, estrato, u["e1"], f_eff)
    e1[pop_e1] = np.where(braco_b[pop_e1], "E1-B", "E1-A")
    oferta[braco_b] = "cupom"
    motivo[braco_b] = ("acima de t* no P1: cupom de 30% por 3 meses no lugar do desafio (E1, braço B, 50/50 por hash, "
                       "estratificado por E2/E3; cupom no máximo 1 vez a cada 12 meses)")
    m = pop_e1 & ~braco_b
    motivo[m] = "acima de t* no P1: desafio (E1, braço A, 50/50 por hash, estratificado por E2/E3)"
    saldo -= reserva * braco_b.sum()
    assert saldo >= -1e-6, "orçamento estourado"

    ganho = np.where(oferta == "cupom", g_des + np.nan_to_num(g_cup_extra), g_des)
    custo_extra = np.where(canal_extra == "ligacao_cs", c["custo_cs"], np.where(canal_extra == "whatsapp",
                                                                                  c["custo_whatsapp"], 0.0))
    fadiga_extra = np.where(canal_extra != "nenhum", c.get("custo_fadiga_contato", 0.0), 0.0)
    ganho = ganho - custo_extra - fadiga_extra  # uplift do canal extra = 0 no base [H]
    g_r4 = c.get("uplift_email_R", 0.0) * V - custo_contato_padrao(c)  # religamento: efeito absoluto × V
    ganho = np.where(b4, g_r4, ganho)
    contato_total = contato | b4
    custo = (np.where(contato_total, custo_email, 0.0) + custo_extra
             + np.where(oferta == "cupom", c["resgate_r"] * c["custo_cupom_mensal"], 0.0))
    reservado = custo + np.where(oferta == "cupom", (reserva - c["resgate_r"] * c["custo_cupom_mensal"]), 0.0)
    pct = d.groupby("publico")["p_churn"].rank(pct=True, method="average").to_numpy()

    out = pd.DataFrame({
        "user_id": d["user_id"], "publico": pub, "plano": d["plano"], "canal_cobranca": d["canal_cobranca"],
        "persona": d.get("persona", pd.Series([None] * n)), "p_churn": d["p_churn"], "percentil_publico": pct,
        "parado": parado, "holdout": holdout, "camada": camada, "acao": acao, "oferta": oferta, "canal": canal,
        "canal_extra": canal_extra, "e1": e1, "e2": e2, "e3": e3, "e4": e4, "e5": e5, "rank_score": rank, "motivo": motivo,
        "valor_retencao_brl": V, "ganho_desafio_brl": np.where(ativo, g_des, np.nan),
        "ganho_cupom_extra_brl": g_cup_extra,
        "ganho_esperado_brl": np.where(contato_total, ganho, 0.0), "custo_brl": custo, "custo_reservado_brl": reservado,
        "fracao_e1_efetiva": f_eff,
    })
    out["fila"] = np.where((pub == "P2") & parado, "deixar quieto", pub)
    out["acima_t_cupom"] = pop_e1 | (holdout & ativo & (pub == "P1") & (p >= t_cupom) & cobertura)
    out["briefing"] = np.where(contato_total, out["persona"].map(pl.BRIEFING_PERSONA).fillna("Tom da marca.") + " "
                               + pl.NUNCA_DIZER, "")
    return out


def resumo_v2(s: pd.DataFrame, c: dict) -> dict:
    """Contagens, uso dos tetos e do orçamento da carteira v2."""
    ct = s["acao"].eq("contatar")
    n_cupom = int(s["oferta"].eq("cupom").sum())
    ia_ciclo = c["genai_mes"] * MESES_POR_CICLO
    reservado = float(s["custo_reservado_brl"].sum() + ia_ciclo)
    reservado_mes = reservado / MESES_POR_CICLO
    return {
        "n": int(len(s)),
        "por_acao": s.groupby("acao").size().to_dict(),
        "por_fila_acao": {f"{a} | {b}": int(k) for (a, b), k in s.groupby(["fila", "acao"]).size().items()},
        "contatados": int(ct.sum()),
        "contatados_pct_ativos": float(ct.mean()),
        "cobertura": {"P1": int((ct & s.publico.eq("P1")).sum()), "P2": int((ct & s.publico.eq("P2")).sum())},
        "e1": s[s.e1.ne("")].groupby("e1").size().to_dict(),
        "e2": s[s.e2.ne("")].groupby("e2").size().to_dict(),
        "e3": s[s.e3.ne("")].groupby("e3").size().to_dict(),
        "e4": s[s.e4.ne("")].groupby("e4").size().to_dict(),
        "e5": s[s.e5.ne("")].groupby("e5").size().to_dict(),
        "holdout": int(s["holdout"].sum()),
        "deixar_quieto": int(s["acao"].eq("deixar quieto").sum()),
        "deixar_ir_R": int(s["acao"].eq("deixar ir").sum()),
        "cadencia_dias": CADENCIA_DIAS, "unidade": "um ciclo de 60 dias (a carteira inteira; metade por mês)",
        "cupons": n_cupom,
        "whatsapp": int(s["canal_extra"].eq("whatsapp").sum()), "teto_whatsapp": int(c["teto_whatsapp_mes"]),
        "cs": int(s["canal_extra"].eq("ligacao_cs").sum()), "teto_cs": int(c["teto_cs_mes"]),
        "emails": int(s["canal"].eq("e-mail").sum()), "push_max_por_cliente": 1,
        "custo_esperado_ciclo_brl": float(s["custo_brl"].sum() + ia_ciclo),
        "custo_reservado_ciclo_brl": reservado,
        "custo_esperado_mes_brl": float(s["custo_brl"].sum() + ia_ciclo) / MESES_POR_CICLO,
        "custo_reservado_mes_brl": reservado_mes,
        "orcamento_mes_brl": float(c["orcamento_crm_mes"]),
        "fracao_orcamento_reservada_mes": reservado_mes / float(c["orcamento_crm_mes"]),
        "fracao_e1_efetiva": float(s["fracao_e1_efetiva"].iloc[0]) if len(s) else None,
        "lucro_esperado_ciclo_brl": float(s["ganho_esperado_brl"].sum() - ia_ciclo),
    }
