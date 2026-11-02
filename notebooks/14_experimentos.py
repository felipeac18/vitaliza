# %% [markdown]
# # 14 · Desenho dos experimentos: E1, E2 e holdout permanente (S10)
#
# **Pergunta:** com a base de 30/09, quais efeitos os 2 experimentos do plano conseguem detectar, em quanto tempo, e
# com que regra a decisão muda?
#
# - **E1 · cupom opt-in × desafio no mensal (P1).** Confirma a decisão 29: o desafio é o padrão no mensal.
# - **E2 · WhatsApp para o anual com renovação desligada (R).** O desfecho é o religamento.
# - **Holdout permanente de 10%.** Ninguém dele recebe contato; mede o lucro incremental da política π.
# - **Interação braço × tercil de p̂.** É a regra do CFO (cupom só para p̂ alto), tratada como hipótese **[H]**
#   (plano, seção 6).
#
# **Convenções**
# - Teste z bicaudal para diferença de proporções, α = 5%, poder de 80%.
#   - Variância combinada sob H0 e não combinada sob H1.
#   - MDE = menor efeito absoluto com 80% de poder.
# - Toda taxa-base vem de `outputs/results.json`; a chave fica gravada ao lado do número.
# - Custos e tetos vêm de `premissas.json` (enunciado, seção 03, ou premissa [H]).
# - Tamanhos = base de 30/09 (`base.publico_P1`, `base.publico_R`), com o holdout de 10% retirado antes do sorteio.
# - A janela da campanha de 10/08 tem 51 dias.
#   - Os experimentos usam 2 meses-calendário, a mesma janela do rótulo do modelo (`backtest.rotulo.janela`).
#   - A taxa-base de 51 dias é, portanto, um **piso** da taxa de 61 dias, e o MDE calculado é ligeiramente conservador.

# %%
import sys; sys.path.insert(0, "../src")
import json
import numpy as np
import pandas as pd
import altair as alt
from scipy.stats import norm, chi2
from vitaliza import io, viz
from vitaliza.viz import DATA

RES = io.REPO / "outputs" / "results"
C = json.loads((RES / "campanha.json").read_text(encoding="utf-8"))
B = json.loads((RES / "backtest.json").read_text(encoding="utf-8"))
BASE = json.loads((RES / "base.json").read_text(encoding="utf-8"))
PREM = json.loads((io.REPO / "premissas.json").read_text(encoding="utf-8"))["premissas"]

ALFA, PODER = 0.05, 0.80
Z_A, Z_B = norm.ppf(1 - ALFA / 2), norm.ppf(PODER)
HOLDOUT = PREM["controle_permanente"]["valor"]          # 0,10 (plano, seção 2)
JANELA_DIAS = 61                                         # 2 meses-calendário (backtest.rotulo.janela)
FECHAMENTO_DIAS = 7                                      # [H] tempo para fechar pagamentos e eventos da janela
SEMANAS = round((JANELA_DIAS + FECHAMENTO_DIAS) / 7, 1)

N = {"P1": BASE["publico_P1"], "P2": BASE["publico_P2"], "R": BASE["publico_R"], "R_anual": BASE["publico_R_anual"],
     "total": BASE["ativos_30_09"]}
N

# %% [markdown]
# ## Funções de poder

# %%
def poder(p0, delta, n_t, n_c, alfa=ALFA):
    """Poder do teste z bicaudal para p_t − p_c = delta, com p_c = p0."""
    p1 = p0 + delta
    pb = (n_t * p1 + n_c * p0) / (n_t + n_c)
    se0 = np.sqrt(pb * (1 - pb) * (1 / n_t + 1 / n_c))
    se1 = np.sqrt(p1 * (1 - p1) / n_t + p0 * (1 - p0) / n_c)
    z = norm.ppf(1 - alfa / 2)
    return float(norm.cdf((abs(delta) - z * se0) / se1) + norm.cdf((-abs(delta) - z * se0) / se1))


def mde(p0, n_t, n_c, sentido=-1, alvo=PODER):
    """Menor |delta| com poder >= alvo; sentido −1 = redução (churn), +1 = aumento (religamento)."""
    lo, hi = 1e-6, (p0 if sentido < 0 else 1 - p0) - 1e-6
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if poder(p0, sentido * m, n_t, n_c) < alvo else (lo, m)
    return float(hi)


def se_dif(p_t, p_c, n_t, n_c):
    return float(np.sqrt(p_t * (1 - p_t) / n_t + p_c * (1 - p_c) / n_c))


def linha(desenho, n_t, n_c, p0, sentido, efeito_ref=None):
    r = {"desenho": desenho, "n_t": int(n_t), "n_c": int(n_c), "p0": p0,
         "mde_pp": 100 * mde(p0, n_t, n_c, sentido)}
    r["mde_relativo"] = r["mde_pp"] / 100 / p0
    if efeito_ref is not None:
        r["poder_no_efeito_ref"] = poder(p0, efeito_ref, n_t, n_c)
    return r

# %% [markdown]
# ## E1 · cupom opt-in × desafio no mensal (P1)
#
# **Hipótese.** Entre os mensais com renovação ligada que a π contataria, o cupom opt-in reduz a saída em 2 meses
# além do que o desafio já reduz. A redução precisa ser grande o bastante para pagar o desconto.
# - H0 da decisão: o cupom **não** supera o desafio pelo break-even. O desafio segue padrão (decisão 29).
#
# **Desenho**
# - Unidade: assinante P1 elegível na π, depois de retirar o holdout.
# - Braços: A = desafio (padrão, custo zero) e B = cupom opt-in (desafio + oferta de desconto que o cliente ativa).
# - Sorteio estratificado por tercil de p̂ (Platt de produção, decisão 41) × canal de cobrança.
# - Alocação: 50/50 (máximo poder) ou 80/20 (`premissas.fracao_braco_cupom_P1` = 0,20 [H], limita o custo do cupom).
#
# **Desfecho primário e janela.** Saiu (data_fim da assinatura vigente) em 2 meses-calendário após o envio, igual ao
# rótulo P1 do modelo (`backtest.rotulo.P1`).
#
# **Taxa-base.** Taxa de saída do braço desafio no mensal: `campanha.mensal_desafio.p_t`.
#
# **Break-even do cupom contra o desafio**
# - Custo do cupom por contatado: linha "Mensal · cupom · r = clique" de `campanha.agosto_revisto`, dividindo
#   `custo_oferta_amostra` por `n_braco`.
# - Valor por retido: `campanha.margem_mensal_3m`.

# %%
p0_e1 = C["mensal_desafio"]["p_t"]
obs_e1 = C["mensal_cupom_vs_desafio"]
ag = pd.DataFrame(C["agosto_revisto"])
cup = ag[(ag.estrato == "Mensal") & (ag.braco == "cupom")].set_index("cenario_resgate")
valor_retido_P1 = C["margem_mensal_3m"]
be = {cen: float(cup.loc[cen, "custo_oferta_amostra"] / cup.loc[cen, "n_braco"] / valor_retido_P1) for cen in cup.index}
print(f"taxa-base desafio {p0_e1:.4f} | cupom − desafio observado {obs_e1['efeito']*100:+.2f} p.p. "
      f"[{obs_e1['ic_lo']*100:.2f}; {obs_e1['ic_hi']*100:.2f}] | break-even (redução) {be}")

n_elig_P1 = round(N["P1"] * (1 - HOLDOUT))
escopos = {"P1 inteiro (fora do holdout)": n_elig_P1, "2/3 do P1 (T2 + T3)": round(n_elig_P1 * 2 / 3),
           "1/3 do P1 (T3)": round(n_elig_P1 / 3)}
aloc = {"50/50": 0.5, "80/20 (cupom 20%)": PREM["fracao_braco_cupom_P1"]["valor"]}
e1 = []
for esc, n in escopos.items():
    for a, f in aloc.items():
        n_b, n_a = round(n * f), n - round(n * f)
        r = linha(f"{esc} · {a}", n_b, n_a, p0_e1, -1, efeito_ref=obs_e1["efeito"])
        se = se_dif(p0_e1 + obs_e1["efeito"], p0_e1, n_b, n_a)
        # P(o IC95% do ganho do cupom fica todo abaixo do break-even | efeito real = observado)
        r["p_confirmar_desafio_r_clique"] = float(norm.cdf((be["r = clique"] - (-obs_e1["efeito"])) / se - Z_A))
        r["escopo"], r["alocacao"] = esc, a
        e1.append(r)
e1 = pd.DataFrame(e1)
e1[["desenho", "n_t", "n_c", "mde_pp", "mde_relativo", "poder_no_efeito_ref", "p_confirmar_desafio_r_clique"]].round(3)

# %% [markdown]
# **Leitura**
# - Com o P1 inteiro em 50/50, o MDE fica perto da diferença cupom − desafio observada em agosto.
# - O break-even com r = clique é bem maior que o MDE: o teste tem folga para **descartar** o cupom se o efeito real for
#   o de agosto. É isso que confirma a decisão 29.
# - Em 80/20 o MDE sobe, mas o teste ainda separa "cupom paga" de "cupom não paga".

# %% [markdown]
# ### Interação braço × tercil de p̂ (regra do CFO) [H]
#
# **Hipótese [H] do CFO.** O ganho do cupom sobre o desafio é maior no tercil de maior risco (T3, p̂ médio perto do
# corte de 0,33 do CFO) do que no T1.
#
# **Medida.** Diferença em diferenças (cupom − desafio no T3) − (cupom − desafio no T1).
# - Taxas por tercil e braço: `backtest.uplift_por_tercil.estratos.mensal.{desafio,cupom}.tercis[*].taxa_t`.
# - A análise principal usa a interação contínua (logística com braço × logit(p̂), plano, risco 3); o cálculo por
#   tercis é a versão legível e dá o poder aproximado.

# %%
tc = {b: B["uplift_por_tercil"]["estratos"]["mensal"][b]["tercis"] for b in ("desafio", "cupom")}
taxa = {b: {t["tercil"]: t["taxa_t"] for t in tc[b]} for b in tc}
p_hat = {t["tercil"]: t["p_hat_medio"] for t in tc["desafio"]}
inter_obs = (taxa["cupom"]["T3"] - taxa["desafio"]["T3"]) - (taxa["cupom"]["T1"] - taxa["desafio"]["T1"])
t3_obs = taxa["cupom"]["T3"] - taxa["desafio"]["T3"]

def se_interacao(n_b, n_a):
    """SE da diferença em diferenças com n por braço dividido igualmente entre os 3 tercis."""
    nb, na = n_b / 3, n_a / 3
    return float(np.sqrt(sum(taxa["cupom"][t] * (1 - taxa["cupom"][t]) / nb + taxa["desafio"][t] * (1 - taxa["desafio"][t]) / na
                             for t in ("T1", "T3"))))

inter = []
for a, f in aloc.items():
    n_b, n_a = round(n_elig_P1 * f), n_elig_P1 - round(n_elig_P1 * f)
    se_i = se_interacao(n_b, n_a)
    se_t3 = se_dif(taxa["cupom"]["T3"], taxa["desafio"]["T3"], n_b / 3, n_a / 3)
    inter.append({"alocacao": a, "n_t": n_b, "n_c": n_a, "se_interacao_pp": 100 * se_i,
                  "mde_interacao_pp": 100 * (Z_A + Z_B) * se_i,
                  "poder_na_interacao_observada": float(norm.cdf(abs(inter_obs) / se_i - Z_A)),
                  "mde_cupom_menos_desafio_T3_pp": 100 * mde(taxa["desafio"]["T3"], n_b / 3, n_a / 3, -1),
                  "poder_T3_no_efeito_observado": poder(taxa["desafio"]["T3"], t3_obs, n_b / 3, n_a / 3)})
inter = pd.DataFrame(inter)
print(f"interação observada (cupom − desafio, T3 − T1) {inter_obs*100:+.2f} p.p.; cupom − desafio no T3 {t3_obs*100:+.2f} p.p.")
inter.round(3)

# %% [markdown]
# **Leitura**
# - A interação tem pouco poder: o MDE é quase 3 vezes a interação observada em agosto. Fica como hipótese
#   exploratória [H] e não muda a regra.
# - No T3 sozinho o MDE de cupom − desafio fica abaixo do break-even com r = clique: dá para responder ao CFO se o cupom
#   paga **no tercil de maior risco**, mesmo sem poder para a interação formal.

# %% [markdown]
# ## E2 · WhatsApp para o anual com renovação desligada (R)
#
# **Hipótese.** Uma mensagem de WhatsApp aumenta o religamento da renovação entre quem já desligou.
# - Push e e-mail não mexeram no religamento em agosto (`campanha.religamento_desligados_desafio`, n.s.).
# - O WhatsApp é um canal mais direto e não foi testado (plano, risco 4).
#
# **Desenho**
# - Unidade: assinante do público R em 30/09 (`base.publico_R`).
#   - Versão só anual: `base.publico_R_anual`.
#   - O holdout é retirado antes do sorteio.
# - Braços: WhatsApp (1 mensagem, texto da GenAI com guardrails) × nenhum contato. Sorteio estratificado por plano ×
#   dias até a renovação.
# - Teto: 1.500 mensagens por mês (`premissas.teto_whatsapp_mes`), compartilhado com a π.
#
# **Desfecho primário e janela.** Religou a renovação em 2 meses-calendário ou até a data de renovação, o que vier
# antes.
#
# **Taxa-base.** Religamento no controle entre os desligados: `campanha.religamento_desligados_desafio.p_c`.
#
# **Break-even.** Custo do WhatsApp (`premissas.custo_whatsapp`) ÷ margem de um ciclo anual (`campanha.margem_ciclo_anual`).

# %%
p0_e2 = C["religamento_desligados_desafio"]["p_c"]
push_e2 = C["religamento_desligados_desafio"]
be_e2 = PREM["custo_whatsapp"]["valor"] / C["margem_ciclo_anual"]
teto_wa = PREM["teto_whatsapp_mes"]["valor"]
n_elig_R = round(N["R"] * (1 - HOLDOUT))
n_elig_Ra = round(N["R_anual"] * (1 - HOLDOUT))
desenhos_e2 = {
    "R inteiro · 50/50": (n_elig_R // 2, n_elig_R - n_elig_R // 2),
    "R inteiro · WhatsApp no teto (1.500)": (min(teto_wa, n_elig_R), n_elig_R - min(teto_wa, n_elig_R)),
    "R inteiro · 2/3 WhatsApp": (round(n_elig_R * 2 / 3), n_elig_R - round(n_elig_R * 2 / 3)),
    "R só anual · 50/50": (n_elig_Ra // 2, n_elig_Ra - n_elig_Ra // 2),
}
e2 = pd.DataFrame([linha(k, nt, nc, p0_e2, +1) for k, (nt, nc) in desenhos_e2.items()])
print(f"taxa-base religamento {p0_e2:.4f} | push/e-mail {push_e2['efeito']*100:+.2f} p.p. "
      f"[{push_e2['ic_lo']*100:.2f}; {push_e2['ic_hi']*100:.2f}] | break-even {be_e2*100:.2f} p.p.")
e2.round(3)

# %% [markdown]
# **Leitura**
# - O break-even é minúsculo, porque um religamento vale um ciclo anual.
# - A pergunta do E2, portanto, não é se o WhatsApp paga, e sim se ele funciona sem efeito colateral.
# - O MDE de ~3 p.p. equivale a cerca de +60% sobre a taxa-base: só um efeito grande aparece em uma onda.
# - O teto de 1.500 mensagens por mês faz o desenho 50/50 caber em 1 mês. O desenho "no teto" consome todo o WhatsApp
#   do mês e deixa a π sem o canal.

# %% [markdown]
# ## Holdout permanente de 10%
#
# **Hipótese.** A política π (estrato decide, risco ordena, persona fala) gera lucro incremental contra não contatar
# ninguém.
#
# **Desenho**
# - Sorteio de 10% de toda a base ativa (`base.ativos_30_09`), estratificado por público × tercil de p̂.
# - Quem cai no holdout fica fora de todo contato de retenção até a revisão anual.
# - Novos assinantes entram no sorteio no 1º corte em que aparecem.
#
# **Desfecho primário.** Lucro incremental por cliente em 2 meses-calendário (Δ desfecho × valor do desfecho), lido
# por público. Desfechos e taxas-base:
# - P1: saiu. Taxa-base `backtest.taxa_base.P1.taxa_controle_ipw`.
# - P2: desligou ou saiu. Taxa-base `backtest.taxa_base.P2.taxa_controle_ipw`.
# - R: religou. Taxa-base `campanha.religamento_desligados_desafio.p_c`.
#
# **Efeito de referência para o poder**
# - P1: desafio × controle (`campanha.mensal_desafio.efeito`).
# - P2: o desafio do anual ativo (`campanha.anual_ligado_ativo_desafio.efeito`) diluído pela fração de parados, que a
#   π não contata (`campanha.n_P2_parado_30_09` ÷ `base.publico_P2`).
# - R: zero até o E2 responder.

# %%
frac_parado_P2 = C["n_P2_parado_30_09"] / N["P2"]
ref = {"P1": C["mensal_desafio"]["efeito"], "P2": C["anual_ligado_ativo_desafio"]["efeito"] * (1 - frac_parado_P2)}
taxas_h = {"P1": B["taxa_base"]["P1"]["taxa_controle_ipw"], "P2": B["taxa_base"]["P2"]["taxa_controle_ipw"], "R": p0_e2}
valor = {"P1": C["margem_mensal_3m"], "P2": C["margem_ciclo_anual"], "R": C["margem_ciclo_anual"]}
hold = []
for pub in ("P1", "P2", "R"):
    n_c = round(N[pub] * HOLDOUT); n_t = N[pub] - n_c
    r = linha(f"{pub} · 90/10", n_t, n_c, taxas_h[pub], -1 if pub != "R" else +1, efeito_ref=ref.get(pub))
    r["publico"] = pub
    r["mde_lucro_por_cliente_brl"] = r["mde_pp"] / 100 * valor[pub]
    r["mde_lucro_onda_brl"] = r["mde_lucro_por_cliente_brl"] * n_t
    if pub in ref:
        r["efeito_ref_pp"] = 100 * ref[pub]
        # ondas de 2 meses para 80% de poder no efeito de referência [H: ondas independentes; é piso]
        r["ondas_para_80pct"] = int(np.ceil((r["mde_pp"] / abs(100 * ref[pub])) ** 2))
    hold.append(r)
p_tot = B["taxa_base"]["total"]["taxa_controle_ipw"]
n_c = round((N["P1"] + N["P2"]) * HOLDOUT); n_t = N["P1"] + N["P2"] - n_c
ref_tot = (ref["P1"] * N["P1"] + ref["P2"] * N["P2"]) / (N["P1"] + N["P2"])
r = linha("P1 + P2 · 90/10", n_t, n_c, p_tot, -1, efeito_ref=ref_tot)
r.update({"publico": "P1+P2", "efeito_ref_pp": 100 * ref_tot,
          "ondas_para_80pct": int(np.ceil((r["mde_pp"] / abs(100 * ref_tot)) ** 2))})
hold.append(r)
hold = pd.DataFrame(hold)
hold.round(3)

# %% [markdown]
# **Leitura**
# - Por público, uma onda detecta só efeitos um pouco maiores que os de agosto (poder de 74–77% no efeito de referência).
# - Com P1 e P2 somados, uma onda já tem poder acima de 90% no efeito médio de agosto, se os dois públicos andarem na
#   mesma direção.
# - Por ser permanente, ele acumula ondas: o número de ondas de 2 meses para 80% de poder no efeito de agosto é um
#   **piso** [H]. A mesma pessoa aparece em várias ondas, então a leitura oficial usa o desfecho acumulado por pessoa
#   e erro-padrão agrupado por usuário.
# - Por isso o holdout é a medida do **lucro da política em 6–12 meses**, não um teste de 2 meses.

# %% [markdown]
# ## Duração, guardrails e critério de decisão

# %%
duracao = {
    "E1": {"ondas": 1, "semanas": SEMANAS,
           "nota": "sorteio + envio na semana 0; janela de 2 meses-calendário; +1 semana de fechamento [H]. "
                   "Leitura de guardrail no dia 30, sem olhar eficácia"},
    "E2": {"ondas": 1, "semanas": SEMANAS,
           "nota": "1 envio de WhatsApp na semana 0 (cabe no teto mensal em 50/50); mesma janela do E1"},
    "holdout": {"ondas": "contínuo", "semanas": "leitura a cada 2 meses; leitura de lucro em 6 e 12 meses",
                "nota": "permanente; revisão do tamanho em 12 meses"},
}
guardrails = {
    "todos": [
        "SRM: qui-quadrado da alocação com p < 0,001 interrompe e audita o sorteio (a campanha de 10/08 passou: "
        "campanha.srm_p)",
        "contaminação: cliente do holdout ou do controle que recebe contato de retenção > 1% do braço [H] interrompe "
        "o envio e corrige a lista",
    ],
    "E1": [
        "dano: saída do braço cupom acima da do desafio com IC95% unilateral acima de zero no dia 30 [H]",
        "orçamento: gasto com cupom (reservado como se todos resgatassem, premissas.resgate_reserva_orcamento) acima de "
        "R$ 40 mil no mês (premissas.orcamento_crm_mes)",
        "opt-out de push/e-mail ou reclamação no braço cupom ≥ 2× o desafio [H]",
    ],
    "E2": [
        "não perturbe: saída antecipada ou pedido de reembolso no braço WhatsApp acima do controle com IC95% "
        "unilateral acima de zero (o sinal de agosto no anual parado: campanha.anual_ligado_parado_qualquer)",
        "bloqueio ou denúncia do número de WhatsApp > 2% dos envios [H]",
        "texto: qualquer mensagem que reprove nos guardrails da GenAI (saúde no texto, score, 'vimos que você "
        "desligou') não sai; > 1% de reprovação pausa o lote [H]",
    ],
    "holdout": [
        "nenhum de parada por eficácia: o holdout só é revisto na revisão anual",
        "pausa se o churn do holdout passar o do tratado em mais de 2 MDE por 2 ondas seguidas [H] (sinal de dano da π)",
    ],
}
criterios = {
    "E1": "Cupom vira padrão no P1 (ou no T3) só se o limite inferior do IC95% da redução cupom − desafio superar o "
          "break-even com r = clique. Caso contrário, o desafio fica confirmado (decisão 29). O r de break-even é "
          "recalculado com o resgate observado no teste, que passa a ser medido.",
    "E1_interacao": "Exploratória [H]. Se a interação contínua braço × logit(p̂) tiver p < 0,05 e o cupom pagar no "
                    "T3, a π passa a oferecer cupom só acima do limiar de p̂. Caso contrário, a regra do cientista de "
                    "dados (limite inferior do IC > 0) continua.",
    "E2": "WhatsApp entra na π para o R se o religamento subir com IC95% acima de zero e nenhum guardrail disparar. "
          "Com efeito n.s., o R fica fora de contato (efeito zero no base, premissas.uplift_whatsapp_R).",
    "holdout": "Lucro incremental acumulado (tratado − holdout) por cliente, com IC95% agrupado por usuário. A π "
               "segue se o IC do lucro em 6 meses excluir perda maior que o custo da IA (premissas.genai_mes) [H]; "
               "se o IC ficar todo abaixo de zero, a π volta para revisão.",
}
duracao

# %% [markdown]
# ## Gráfico: poder × efeito real, nos desenhos recomendados

# %%
curvas = []
nb, na = round(n_elig_P1 * 0.5), n_elig_P1 - round(n_elig_P1 * 0.5)
for d in np.linspace(0, 0.07, 71):
    curvas.append({"exp": "E1 · cupom − desafio (P1, 50/50)", "efeito_pp": d * 100, "poder": poder(p0_e1, -d, nb, na)})
nt2, nc2 = desenhos_e2["R inteiro · 50/50"]
for d in np.linspace(0, 0.07, 71):
    curvas.append({"exp": "E2 · WhatsApp − controle (R, 50/50)", "efeito_pp": d * 100, "poder": poder(p0_e2, d, nt2, nc2)})
curvas = pd.DataFrame(curvas)
base_ch = alt.Chart(curvas).encode(
    x=alt.X("efeito_pp:Q", title="Efeito real (p.p., em módulo)"),
    y=alt.Y("poder:Q", title="Poder", axis=alt.Axis(format="%")),
    color=alt.Color("exp:N", title=None, scale=alt.Scale(range=[DATA["valor"], DATA["retencao"]]),
                    legend=alt.Legend(orient="bottom", direction="vertical")))
regra = alt.Chart(pd.DataFrame({"y": [PODER]})).mark_rule(strokeDash=[4, 4], color=DATA["neutro"]).encode(y="y:Q")
be_rule = alt.Chart(pd.DataFrame({"x": [100 * be["r = clique"]], "rot": ["break-even do cupom (r = clique)"]})).mark_rule(
    color=DATA["risco"]).encode(x="x:Q")
be_txt = be_rule.mark_text(align="left", dx=4, dy=-120, color=DATA["risco"], fontSize=12).encode(text="rot:N")
graf = (base_ch.mark_line(strokeWidth=2.5) + regra + be_rule + be_txt).properties(
    width=560, height=300,
    title=alt.Title("E1 e E2 têm 80% de poder a partir de ~2,3 e ~3,2 p.p.; o cupom só paga acima de ~6 p.p.",
                    subtitle="Base de 30/09, holdout de 10% retirado; α = 5% bicaudal"))
viz.save_svg(graf, "14_poder_experimentos")
graf

# %% [markdown]
# ## Gravar

# %%
def _df(d):
    return [{k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()} for r in d.to_dict("records")]

viz.record("experimentos", {
    "convencoes": {"alfa": ALFA, "poder": PODER, "teste": "z bicaudal para diferença de proporções; variância combinada "
                   "sob H0, não combinada sob H1", "holdout": HOLDOUT, "janela_dias": JANELA_DIAS,
                   "fechamento_dias_H": FECHAMENTO_DIAS,
                   "nota_janela": "taxas-base da campanha têm janela de 51 dias; os testes usam 2 meses-calendário: "
                                  "taxa-base é piso e o MDE é levemente conservador",
                   "n_base_30_09": N},
    "e1": {
        "hipotese": "cupom opt-in reduz a saída do P1 além do desafio, o bastante para pagar o desconto",
        "unidade": "assinante P1 elegível na π, fora do holdout",
        "bracos": {"A": "desafio (padrão, custo zero)", "B": "cupom opt-in (desafio + desconto ativado pelo cliente)"},
        "estratificacao": "tercil de p̂ (Platt de produção) × canal de cobrança",
        "desfecho": "saiu em 2 meses-calendário após o envio (rótulo P1 do modelo)",
        "taxa_base": p0_e1, "taxa_base_fonte": "campanha.mensal_desafio.p_t",
        "efeito_observado_agosto": {k: obs_e1[k] for k in ("efeito", "ic_lo", "ic_hi", "p")},
        "efeito_observado_fonte": "campanha.mensal_cupom_vs_desafio",
        "break_even_reducao": be, "break_even_fonte": "campanha.agosto_revisto (Mensal, cupom): custo_oferta_amostra / "
                                                      "n_braco ÷ campanha.margem_mensal_3m",
        "n_elegivel": n_elig_P1, "desenhos": _df(e1),
        "recomendado": "P1 inteiro (fora do holdout) · 50/50",
        "duracao": duracao["E1"], "guardrails": guardrails["todos"] + guardrails["E1"], "criterio": criterios["E1"],
    },
    "interacao_cfo": {
        "hipotese": "[H] o ganho do cupom sobre o desafio cresce com p̂ (regra do CFO: cupom se p̂ > 0,33)",
        "medida": "(cupom − desafio no T3) − (cupom − desafio no T1); análise principal = braço × logit(p̂) contínuo",
        "taxas_fonte": "backtest.uplift_por_tercil.estratos.mensal.{desafio,cupom}.tercis[*].taxa_t",
        "taxas_por_tercil": taxa, "p_hat_medio_por_tercil": p_hat,
        "interacao_observada_agosto": inter_obs, "cupom_menos_desafio_T3_agosto": t3_obs,
        "desenhos": _df(inter), "criterio": criterios["E1_interacao"],
    },
    "e2": {
        "hipotese": "WhatsApp aumenta o religamento da renovação entre quem já desligou",
        "unidade": "assinante do público R em 30/09, fora do holdout",
        "bracos": {"A": "nenhum contato", "B": "1 WhatsApp (texto da GenAI com guardrails)"},
        "estratificacao": "plano × dias até a renovação",
        "desfecho": "religou a renovação em 2 meses-calendário ou até a renovação, o que vier antes",
        "taxa_base": p0_e2, "taxa_base_fonte": "campanha.religamento_desligados_desafio.p_c",
        "push_email_agosto": {k: push_e2[k] for k in ("efeito", "ic_lo", "ic_hi", "p")},
        "push_email_fonte": "campanha.religamento_desligados_desafio",
        "break_even_aumento": be_e2, "break_even_fonte": "premissas.custo_whatsapp ÷ campanha.margem_ciclo_anual",
        "teto_whatsapp_mes": teto_wa, "n_elegivel": n_elig_R, "n_elegivel_so_anual": n_elig_Ra,
        "desenhos": _df(e2), "recomendado": "R inteiro · 50/50",
        "duracao": duracao["E2"], "guardrails": guardrails["todos"] + guardrails["E2"], "criterio": criterios["E2"],
    },
    "holdout": {
        "hipotese": "a política π gera lucro incremental contra não contatar ninguém",
        "unidade": "assinante ativo (P1, P2, R), estratificado por público × tercil de p̂; novos entram no 1º corte",
        "desfecho": "lucro incremental por cliente = Δ desfecho do público × valor do desfecho; 2 meses por onda, "
                    "acumulado em 6 e 12 meses",
        "taxas_fonte": {"P1": "backtest.taxa_base.P1.taxa_controle_ipw", "P2": "backtest.taxa_base.P2.taxa_controle_ipw",
                        "R": "campanha.religamento_desligados_desafio.p_c",
                        "P1+P2": "backtest.taxa_base.total.taxa_controle_ipw"},
        "valor_fonte": {"P1": "campanha.margem_mensal_3m", "P2": "campanha.margem_ciclo_anual",
                        "R": "campanha.margem_ciclo_anual"},
        "efeito_ref_fonte": {"P1": "campanha.mensal_desafio.efeito",
                             "P2": "campanha.anual_ligado_ativo_desafio.efeito × (1 − campanha.n_P2_parado_30_09 / "
                                   "base.publico_P2)"},
        "fracao_parado_P2": frac_parado_P2,
        "desenhos": _df(hold),
        "nota_ondas": "ondas_para_80pct supõe ondas independentes [H]; a mesma pessoa repete, então é piso. Leitura "
                      "oficial: desfecho acumulado por pessoa, erro-padrão agrupado por usuário",
        "duracao": duracao["holdout"], "guardrails": guardrails["todos"] + guardrails["holdout"],
        "criterio": criterios["holdout"],
    },
    "figura": "outputs/figures/14_poder_experimentos.svg",
})
viz.merge_results()
print("ok")
