# %% [markdown]
# # 14 · Desenho dos experimentos: E1, E2, E3 e holdout permanente (S10)
#
# **Pergunta:** com a base de 30/09, quais efeitos os 3 experimentos (E1, E2, E3) do plano conseguem detectar, em quanto tempo, e
# com que regra a decisão muda?
#
# - **E1 · cupom opt-in × desafio no mensal (P1), 80/20.** Objetivo primário: **medir o resgate r**, o desconhecido
#   que decide se o cupom paga; a saída entra como guardrail e como gate de valor esperado.
# - **E2 · WhatsApp para o público com renovação desligada (R), 50/50.** O desfecho é o religamento.
# - **E3 · ligação do CS nos R de maior valor com renovação em 60 dias, 50/50 [H].** Separado antes do E2.
# - **Holdout permanente de 10%.** Ninguém dele recebe contato; mede o lucro incremental da política π.
# - **Interação braço × tercil de p̂.** É a regra do CFO (cupom só para p̂ alto), tratada como hipótese **[H]**
#   (plano, seção 6).
#
# **Mesmo desenho da π.** Os braços saem de `politica.decidir` na carteira de 30/09 (sorteios por hash do user_id,
# holdout retirado antes): os tamanhos aqui são os da carteira gravada pelo notebook 12, não uma conta à parte.
# O valor de um cliente retido é **um só**, `politica.valor_retencao` com `premissas.json`, no E1, E2, E3 e holdout.
#
# **Gates.** Um gate "limite inferior do IC acima do break-even" quase nunca passa com efeitos do tamanho de agosto.
# Por isso cada teste reporta o **poder contra o gate** e decide por **valor esperado**: estimativa pontual acima do
# break-even, com o IC80% unilateral excluindo dano (efeito < 0) [H: tolerância de 20% de risco de dano].
#
# **Convenções**
# - Teste z bicaudal para diferença de proporções, α = 5%, poder de 80%.
#   - Variância combinada sob H0 e não combinada sob H1.
#   - MDE = menor efeito absoluto com 80% de poder.
# - Toda taxa-base vem de `outputs/results.json`; a chave fica gravada ao lado do número.
# - A janela da campanha de 10/08 tem 51 dias; os experimentos usam 2 meses-calendário (`backtest.rotulo.janela`).
#   A taxa-base de 51 dias é um **piso** da de 61 dias, e o MDE calculado é ligeiramente conservador.

# %%
import sys; sys.path.insert(0, "../src")
import json
import numpy as np
import pandas as pd
import altair as alt
from scipy.stats import norm
from vitaliza import io, politica as pl, viz
from vitaliza.viz import DATA

RES = io.REPO / "outputs" / "results"
C = json.loads((RES / "campanha.json").read_text(encoding="utf-8"))
B = json.loads((RES / "backtest.json").read_text(encoding="utf-8"))
BASE = json.loads((RES / "base.json").read_text(encoding="utf-8"))
PREM = pl.carregar_premissas()
c = pl.cenario(PREM, "base")

ALFA, PODER = 0.05, 0.80
Z_A, Z_B = norm.ppf(1 - ALFA / 2), norm.ppf(PODER)
HOLDOUT = c["controle_permanente"]                       # 0,10 (plano, seção 2)
JANELA_DIAS = 61                                         # 2 meses-calendário (backtest.rotulo.janela)
FECHAMENTO_DIAS = 7                                      # [H] tempo para fechar pagamentos e eventos da janela
SEMANAS = round((JANELA_DIAS + FECHAMENTO_DIAS) / 7, 1)

score = pd.read_parquet(io.REPO / "outputs" / "cache" / "score_30_09.parquet")
cart = pl.decidir(score, c)  # mesmo desenho e mesmos sorteios da carteira do notebook 12
cart["plano"] = cart.user_id.map(score.set_index("user_id")["plano"])
N_EXP = cart[cart.experimento.ne("")].groupby("experimento").size().to_dict()
N = {"P1": BASE["publico_P1"], "P2": BASE["publico_P2"], "R": BASE["publico_R"], "total": BASE["ativos_30_09"]}
N, N_EXP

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
# ## E1 · cupom opt-in × desafio no mensal (P1), 80/20
#
# **Hipótese.** Entre os mensais que a π contataria, o cupom opt-in reduz a saída em 2 meses além do que o desafio já
# reduz, o bastante para pagar o resgate.
# - H0 da decisão: o cupom **não** supera o desafio pelo break-even. O desafio segue padrão (decisão 29).
#
# **Desenho (o mesmo de `politica.decidir`)**
# - Unidade: assinante P1 elegível na π (ganho do desafio > 0), fora do holdout.
# - Braços: A = desafio (padrão, custo zero); B = **só cupom opt-in** (uma oferta por cliente).
# - Sorteio 80/20 por hash do user_id (`premissas.fracao_braco_cupom_P1`). A fração é reduzida antes do sorteio se o
#   braço B não couber no orçamento com resgate de 100%; o excedente (por hash) volta ao desafio e sai da análise.
# - O uplift do braço B é o do cupom de agosto, que foi enviado junto do push/e-mail da campanha: premissa [H].
#
# **Desfecho primário e janela.** Saiu em 2 meses-calendário após o envio (rótulo P1 do modelo, `backtest.rotulo.P1`).
#
# **Taxa-base.** Saída do braço desafio no mensal: `campanha.mensal_desafio.p_t`.
#
# **Break-even (o único, de `politica.break_even_cupom`).** Redução extra de saída que paga o resgate =
# r × custo do cupom ÷ valor de retenção do mensal (φ, k e horizonte de 12 meses de `premissas.json`). É também o
# **critério de parada**: o cupom só vira padrão se o limite inferior do IC da redução cupom − desafio passar dele.

# %%
p0_e1 = C["mensal_desafio"]["p_t"]
obs_e1 = C["mensal_cupom_vs_desafio"]
be = pl.break_even_cupom(c)
be_pess = pl.break_even_cupom(pl.cenario(PREM, "base", resgate_r="pessimista"))
print(f"taxa-base desafio {p0_e1:.4f} | cupom − desafio observado {obs_e1['efeito']*100:+.2f} p.p. "
      f"[{obs_e1['ic_lo']*100:.2f}; {obs_e1['ic_hi']*100:.2f}] | break-even {be['reducao_extra_necessaria']*100:.2f} p.p. "
      f"(r base) e {be_pess['reducao_extra_necessaria']*100:.2f} p.p. (r pessimista)")

n_b, n_a = N_EXP.get("E1-B", 0), N_EXP.get("E1-A", 0)
n_elig_P1 = n_a + n_b
e1 = []
for esc, frac in {"P1 elegível (fora do holdout)": 1.0, "2/3 do P1 (T2 + T3)": 2 / 3, "1/3 do P1 (T3)": 1 / 3}.items():
    for a, (nb, na) in {"80/20 (desenho da π)": (n_b, n_a),
                        "50/50 (referência)": (n_elig_P1 // 2, n_elig_P1 - n_elig_P1 // 2)}.items():
        nb_, na_ = round(nb * frac), round(na * frac)
        r = linha(f"{esc} · {a}", nb_, na_, p0_e1, -1, efeito_ref=obs_e1["efeito"])
        se = se_dif(p0_e1 + obs_e1["efeito"], p0_e1, nb_, na_)
        # P(o IC95% do ganho do cupom fica todo abaixo do break-even | efeito real = observado)
        r["p_confirmar_desafio"] = float(norm.cdf((be["reducao_extra_necessaria"] - (-obs_e1["efeito"])) / se - Z_A))
        r["escopo"], r["alocacao"] = esc, a
        e1.append(r)
e1 = pd.DataFrame(e1)
e1_rec = e1.iloc[0]
e1[["desenho", "n_t", "n_c", "mde_pp", "mde_relativo", "poder_no_efeito_ref", "p_confirmar_desafio"]].round(3)

# %% [markdown]
# **Leitura** (números em `results.json: experimentos.e1`)
# - O 80/20 custa poder: o MDE sobe em relação ao 50/50, em troca de um braço cupom que cabe no orçamento.
# - Com o r do clique, o break-even fica acima do efeito de agosto: se o efeito real for esse, o teste tende a
#   **descartar** o cupom (`p_confirmar_desafio`). Mas o break-even depende de r, que ninguém observou: por isso o
#   objetivo primário do E1 passa a ser medir r (seção "Poder contra o gate").

# %% [markdown]
# ### Interação braço × tercil de p̂ (regra do CFO) [H]
#
# **Hipótese [H] do CFO.** O ganho do cupom sobre o desafio é maior no tercil de maior risco (T3) do que no T1.
# Medida: (cupom − desafio no T3) − (cupom − desafio no T1); a análise principal é a interação contínua braço ×
# logit(p̂). Taxas: `backtest.uplift_por_tercil.estratos.mensal.{desafio,cupom}.tercis[*].taxa_t`.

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
for a, (nb, na) in {"80/20 (desenho da π)": (n_b, n_a), "50/50 (referência)": (n_elig_P1 // 2, n_elig_P1 - n_elig_P1 // 2)}.items():
    se_i = se_interacao(nb, na)
    inter.append({"alocacao": a, "n_t": nb, "n_c": na, "se_interacao_pp": 100 * se_i,
                  "mde_interacao_pp": 100 * (Z_A + Z_B) * se_i,
                  "poder_na_interacao_observada": float(norm.cdf(abs(inter_obs) / se_i - Z_A)),
                  "mde_cupom_menos_desafio_T3_pp": 100 * mde(taxa["desafio"]["T3"], nb / 3, na / 3, -1),
                  "poder_T3_no_efeito_observado": poder(taxa["desafio"]["T3"], t3_obs, nb / 3, na / 3)})
inter = pd.DataFrame(inter)
print(f"interação observada (cupom − desafio, T3 − T1) {inter_obs*100:+.2f} p.p.; cupom − desafio no T3 {t3_obs*100:+.2f} p.p.")
inter.round(3)

# %% [markdown]
# **Leitura.** A interação tem pouco poder (MDE várias vezes a interação de agosto): fica como hipótese exploratória
# [H] e não muda a regra.

# %% [markdown]
# ## E2 · WhatsApp para o público R, 50/50
#
# **Hipótese.** Uma mensagem de WhatsApp aumenta o religamento da renovação entre quem já desligou. Push e e-mail não
# mexeram no religamento em agosto (`campanha.religamento_desligados_desafio`, n.s.).
#
# **Desenho (o mesmo de `politica.decidir`)**
# - Unidade: assinante R em 30/09 fora do holdout e fora do grupo do E3 (separado antes do sorteio).
# - Sorteio 50/50 por hash do user_id (`premissas.fracao_braco_whatsapp_R`): WhatsApp × nenhum contato.
# - Teto de 1.500 mensagens por mês (`premissas.teto_whatsapp_mes`): o braço cabe com folga.
#
# **Desfecho.** Religou a renovação em 2 meses-calendário ou até a data de renovação, o que vier antes.
# **Taxa-base.** `campanha.religamento_desligados_desafio.p_c`.
# **Break-even.** (custo do WhatsApp + custo de fadiga [H]) ÷ valor de retenção do R (`politica.valor_retencao`).

# %%
p0_e2 = C["religamento_desligados_desafio"]["p_c"]
push_e2 = C["religamento_desligados_desafio"]
r_fora = cart[(cart.publico == "R") & cart.experimento.str.startswith("E2")]
v_R = float(r_fora.valor_retencao_brl.mean())
be_e2 = (c["custo_whatsapp"] + c["custo_fadiga_contato"]) / v_R
nt2, nc2 = N_EXP.get("E2-WhatsApp", 0), N_EXP.get("E2-controle", 0)
ra = r_fora[r_fora.plano == "anual"]
desenhos_e2 = {
    "R fora do holdout · 50/50 (desenho da π)": (nt2, nc2),
    "R só anual · 50/50": (int(ra.braco.eq("teste whatsapp").sum()), int(ra.braco.eq("controle E2").sum())),
}
e2 = pd.DataFrame([linha(k, nt, nc, p0_e2, +1) for k, (nt, nc) in desenhos_e2.items()])
print(f"taxa-base religamento {p0_e2:.4f} | push/e-mail {push_e2['efeito']*100:+.2f} p.p. "
      f"[{push_e2['ic_lo']*100:.2f}; {push_e2['ic_hi']*100:.2f}] | break-even {be_e2*100:.2f} p.p. | WhatsApps {nt2}")
e2.round(3)

# %% [markdown]
# **Leitura**
# - O break-even é pequeno, porque um religamento vale um ciclo anual: a pergunta do E2 não é se o WhatsApp paga, e
#   sim se ele funciona sem efeito colateral.
# - Só um efeito grande em relação à taxa-base aparece em uma onda (ver `mde_relativo`).
# - O braço WhatsApp usa menos que o teto mensal e deixa folga no canal.

# %% [markdown]
# ## E3 · ligação do CS nos R de maior valor [H]
#
# **Hipótese.** Uma ligação do time de CS aumenta o religamento entre os R de maior valor com renovação próxima.
# A ligação nunca foi testada: uplift zero no base (`premissas.uplift_cs`); o custo entra no custo do aprendizado.
#
# **Desenho (o mesmo de `politica.decidir`).** Os `premissas.n_grupo_cs_E3` R fora do holdout de maior valor de
# retenção, com renovação em até `premissas.janela_renovacao_cs_dias`, separados **antes** do sorteio do E2.
# Duas opções de controle, escolhidas pelo MDE:
# - **A · 50/50 dentro do grupo** (sorteio por hash): metade liga, metade é controle.
# - **B · todos ligam, controle = holdout** com o mesmo perfil (R no holdout, renovação na janela, valor ≥ o menor
#   valor do grupo).
#
# **Desfecho.** Religou a renovação até a data de renovação. **Break-even** = (custo do CS + fadiga) ÷ valor de
# retenção médio do grupo.

# %%
g3 = cart[cart.experimento.isin(["E3-ligação", "E3-controle", "E3-excedente"])]
nt3, nc3 = int((g3.experimento == "E3-ligação").sum()), int((g3.experimento == "E3-controle").sum())
v_E3 = float(g3.valor_retencao_brl.mean())
be_e3 = (c["custo_cs"] + c["custo_fadiga_contato"]) / v_E3
sc = score.set_index("user_id")
hold_R = cart[(cart.publico == "R") & (cart.braco == "holdout")]
hold_R = hold_R[(hold_R.user_id.map(sc["dias_ate_renovacao"]) <= c["janela_renovacao_cs_dias"])
                & (hold_R.valor_retencao_brl >= g3.valor_retencao_brl.min())]
n_hold_e3 = int(len(hold_R))
e3 = pd.DataFrame([linha("A · 50/50 dentro do grupo (desenho da π)", nt3, nc3, p0_e2, +1),
                   linha("B · todos ligam, controle do holdout", len(g3), max(n_hold_e3, 1), p0_e2, +1)])
e3_escolha = e3.loc[e3.mde_pp.idxmin(), "desenho"]
print(f"grupo {len(g3)} | ligações {nt3} | controle {nc3} | holdout com o mesmo perfil {n_hold_e3} | "
      f"break-even {be_e3*100:.1f} p.p. | escolha pelo MDE: {e3_escolha}")
e3.round(3)

# %% [markdown]
# **Leitura**
# - O holdout tem poucos R com o mesmo perfil: o controle interno (A) dá o menor MDE e é o desenho da π.
# - Com R$ 18 por ligação, o break-even é alto: o E3 só paga se a ligação mudar muito o religamento. É um teste de
#   aprendizado, com custo declarado no P&L; o CS usa só a parte do teto que o desenho pede.

# %% [markdown]
# ## Holdout permanente de 10%
#
# **Hipótese.** A política π gera lucro incremental contra não contatar ninguém.
#
# **Desenho.** 10% de toda a base ativa por hash do user_id (`politica.sorteio(user_id, "controle")`), fora de todo
# contato de retenção até a revisão anual; novos assinantes entram no 1º corte em que aparecem.
#
# **Desfecho.** Lucro incremental por cliente em 2 meses (Δ desfecho × valor de retenção da π), por público.
# Efeito de referência: P1 = desafio × controle; P2 = desafio do anual ativo diluído pela fração de parados (que a π
# não contata); R = zero até o E2 responder. O custo de oportunidade do holdout vem de `politica.pnl`.

# %%
frac_parado_P2 = float(((score.publico == "P2") & score.zero_treino_2m.astype(bool)).sum() / N["P2"])
ref = {"P1": C["mensal_desafio"]["efeito"], "P2": C["anual_ligado_ativo_desafio"]["efeito"] * (1 - frac_parado_P2)}
taxas_h = {"P1": B["taxa_base"]["P1"]["taxa_controle_ipw"], "P2": B["taxa_base"]["P2"]["taxa_controle_ipw"], "R": p0_e2}
valor = cart.groupby("publico").valor_retencao_brl.mean().to_dict()  # politica.valor_retencao, premissas.json
custo_holdout = pl.pnl(cart, score, c)["custo_aprendizado_brl"]["holdout_oportunidade"]
hold = []
for pub in ("P1", "P2", "R"):
    n_c = int(((cart.publico == pub) & (cart.braco == "holdout")).sum())
    n_t = int((cart.publico == pub).sum()) - n_c
    r = linha(f"{pub} · 90/10", n_t, n_c, taxas_h[pub], -1 if pub != "R" else +1, efeito_ref=ref.get(pub))
    r["publico"] = pub
    r["valor_retencao_brl"] = valor[pub]
    r["mde_lucro_por_cliente_brl"] = r["mde_pp"] / 100 * valor[pub]
    r["mde_lucro_onda_brl"] = r["mde_lucro_por_cliente_brl"] * n_t
    if pub in ref:
        r["efeito_ref_pp"] = 100 * ref[pub]
        r["ondas_para_80pct"] = int(np.ceil((r["mde_pp"] / abs(100 * ref[pub])) ** 2))  # [H] ondas independentes; piso
    hold.append(r)
p_tot = B["taxa_base"]["total"]["taxa_controle_ipw"]
n_c = int((cart.publico.isin(["P1", "P2"]) & (cart.braco == "holdout")).sum())
n_t = int(cart.publico.isin(["P1", "P2"]).sum()) - n_c
ref_tot = (ref["P1"] * N["P1"] + ref["P2"] * N["P2"]) / (N["P1"] + N["P2"])
r = linha("P1 + P2 · 90/10", n_t, n_c, p_tot, -1, efeito_ref=ref_tot)
r.update({"publico": "P1+P2", "efeito_ref_pp": 100 * ref_tot,
          "ondas_para_80pct": int(np.ceil((r["mde_pp"] / abs(100 * ref_tot)) ** 2))})
hold.append(r)
hold = pd.DataFrame(hold)
print(f"custo de oportunidade do holdout (base): R$ {custo_holdout:,.0f}")
hold.round(3)

# %% [markdown]
# **Leitura**
# - Por público, uma onda só detecta efeitos da ordem dos de agosto; com P1 e P2 somados o poder sobe.
# - Por ser permanente, o holdout acumula ondas; `ondas_para_80pct` supõe ondas independentes e é um **piso** [H]. A
#   leitura oficial usa o desfecho acumulado por pessoa e erro-padrão agrupado por usuário.
# - Ele é a medida do **lucro da política em 6–12 meses**; o custo de oportunidade entra no P&L como custo do
#   aprendizado (`politica.carteira_30_09.custo_aprendizado_brl`).

# %% [markdown]
# ## Poder contra o gate
# - **Gate antigo (IC):** o limite inferior do IC95% bicaudal do efeito passa o break-even. Poder =
#   Φ((δ − be)/se − z_0,975); efeito para 80% = be + (z_0,975 + z_0,80) × se.
# - **Gate de valor esperado [H]:** estimativa pontual ≥ break-even **e** IC80% unilateral acima de zero (exclui dano).
#   Poder = Φ((δ − max(be, z_0,80 × se))/se); efeito para 80% = max(be, z_0,80 × se) + z_0,80 × se.
# - **E1, objetivo primário = r.** O cupom vira candidato a padrão se o limite superior do IC95% unilateral de r̂
#   ficar abaixo do r de break-even (calculado com o efeito de agosto e refeito com o do teste). Reporta-se a precisão de
#   r̂, o poder para afirmar r < r_be e o poder para afirmar r > r_be se o verdadeiro for o clique.

# %%
Z80, Z95U = norm.ppf(0.80), norm.ppf(0.95)


def gates(nome, p0, delta_ref, be_, n_t, n_c, sentido):
    p1 = p0 + sentido * delta_ref
    se = se_dif(p1, p0, n_t, n_c)
    lim = max(be_, Z80 * se)
    return {"teste": nome, "n_t": n_t, "n_c": n_c, "efeito_ref_pp": 100 * delta_ref, "break_even_pp": 100 * be_,
            "se_pp": 100 * se,
            "poder_gate_ic_no_ref": float(norm.cdf((delta_ref - be_) / se - Z_A)),
            "efeito_80pct_gate_ic_pp": 100 * (be_ + (Z_A + Z_B) * se),
            "poder_gate_valor_no_ref": float(norm.cdf((delta_ref - lim) / se)),
            "efeito_80pct_gate_valor_pp": 100 * (lim + Z80 * se),
            "poder_gate_valor_no_break_even": float(norm.cdf((be_ - lim) / se))}


ref_e1 = -obs_e1["efeito"]                        # redução extra cupom − desafio em agosto
ref_e2 = max(push_e2["efeito"], 0.0)              # religamento por push/e-mail em agosto (n.s.)
gate_tab = pd.DataFrame([
    gates("E1 · cupom − desafio (saída)", p0_e1, ref_e1, be["reducao_extra_necessaria"], n_b, n_a, -1),
    gates("E2 · WhatsApp (religamento)", p0_e2, ref_e2, be_e2, nt2, nc2, +1),
    gates("E3 · ligação CS (religamento)", p0_e2, ref_e2, be_e3, nt3, nc3, +1)])

# E1: medir r
r_clique, r_be = c["resgate_r"], be["r_break_even"]
se_r = lambda r: np.sqrt(r * (1 - r) / n_b)
r_80 = r_be
for _ in range(60):  # r verdadeiro com 80% de poder para concluir r < r_be
    r_80 = r_be - (Z95U + Z_B) * se_r(max(r_80, 1e-4))
e1_r = {"n_braco_B": n_b, "r_clique": r_clique, "r_break_even": r_be,
        "meia_largura_ic95_no_clique_pp": 100 * Z_A * se_r(r_clique),
        "poder_r_acima_break_even_se_r_igual_clique": float(norm.cdf((r_clique - r_be) / se_r(r_clique) - Z95U)),
        "r_max_com_80pct_para_concluir_abaixo_do_break_even": float(r_80),
        "nota": "r_be usa a redução extra de agosto; no fim do teste é refeito com a redução medida no E1"}
gate_tab.round(3), e1_r

# %% [markdown]
# **Leitura**
# - O gate antigo exigiria efeitos bem acima dos de agosto (`efeito_80pct_gate_ic_pp`): na prática nunca passaria.
# - O gate de valor esperado tem ~50% de poder quando o efeito real é exatamente o break-even (é o ponto de
#   indiferença) e passa a ter 80% logo acima dele; abaixo do break-even, não passar é a resposta certa.
# - No E1, medir r é o que separa "cupom paga" de "cupom não paga": com o braço B, r̂ tem precisão de poucos p.p.,
#   suficiente para distinguir o clique do r de break-even.

# %% [markdown]
# ## Duração, guardrails e critério de decisão

# %%
duracao = {
    "E1": {"ondas": 1, "semanas": SEMANAS,
           "nota": "sorteio + envio na semana 0; janela de 2 meses-calendário; +1 semana de fechamento [H]. "
                   "Leitura de guardrail no dia 30, sem olhar eficácia"},
    "E2": {"ondas": 1, "semanas": SEMANAS, "nota": "1 envio de WhatsApp na semana 0 (cabe no teto mensal); mesma janela do E1"},
    "E3": {"ondas": 1, "semanas": SEMANAS, "nota": "ligações até o dia 7 (cabe no teto de 300/mês); desfecho até a renovação"},
    "holdout": {"ondas": "contínuo", "semanas": "leitura a cada 2 meses; leitura de lucro em 6 e 12 meses",
                "nota": "permanente; revisão do tamanho em 12 meses"},
}
guardrails = {
    "todos": [
        "SRM: qui-quadrado da alocação (80/20 no E1, 50/50 no E2, 90/10 no holdout) com p < 0,001 interrompe e audita "
        "o sorteio (a campanha de 10/08 passou: campanha.srm_p)",
        "contaminação: cliente do holdout ou do controle que recebe contato de retenção > 1% do braço [H] interrompe "
        "o envio e corrige a lista",
    ],
    "E1": [
        "dano: saída do braço cupom acima da do desafio com IC95% unilateral acima de zero no dia 30 [H]",
        "orçamento: o braço B já nasce dimensionado para resgate de 100% (premissas.resgate_reserva_orcamento); "
        "resgate observado acima de 2 × o clique [H] dispara revisão do r no P&L",
        "opt-out de push/e-mail ou reclamação no braço cupom ≥ 2× o desafio [H]",
    ],
    "E2": [
        "não perturbe: saída antecipada ou pedido de reembolso no braço WhatsApp acima do controle com IC95% "
        "unilateral acima de zero (o sinal de agosto no anual parado: campanha.anual_ligado_parado_qualquer)",
        "bloqueio ou denúncia do número de WhatsApp > 2% dos envios [H]",
        "texto: mensagem reprovada nos guardrails da GenAI não sai. O gate vale para a reprovação FINAL (depois de "
        "retry e fallback de template): > 1% pausa o lote [H]. A reprovação na 1ª tentativa (genai.guardrails."
        "aprovacao_deterministica_json_valido) é só alerta para revisar o prompt se passar de 5% [H]: com ~60 "
        "mensagens, 1 reprovação já dá 1,6%, e o cliente só vê a versão final",
    ],
    "E3": [
        "não perturbe: saída antecipada ou reembolso no braço ligação acima do controle (IC95% unilateral > 0)",
        "reclamação sobre a ligação > 2% dos atendidos [H]",
    ],
    "holdout": [
        "nenhum de parada por eficácia: o holdout só é revisto na revisão anual",
        "pausa se o churn do TRATADO superar o do holdout com IC95% unilateral acima de zero em 2 ondas seguidas [H] "
        "(sinal de dano da π)",
    ],
}
criterios = {
    "E1": "Objetivo primário: medir o resgate r. O cupom vira candidato a padrão se o limite superior do IC95% "
          "unilateral de r̂ ficar abaixo do r de break-even (refeito com a redução medida) E o gate de valor esperado "
          "passar: redução cupom − desafio pontual ≥ break-even (politica.break_even_cupom com r̂) e IC80% unilateral "
          "acima de zero. Guardrail: saída do braço cupom acima da do desafio (IC95% unilateral > 0) para o teste. "
          "Caso contrário, o desafio fica confirmado (decisão 29).",
    "E1_interacao": "Exploratória [H]. Se a interação contínua braço × logit(p̂) tiver p < 0,05 e o cupom pagar no "
                    "T3, a π passa a oferecer cupom só acima do limiar de p̂. Caso contrário, a regra do cientista de "
                    "dados (limite inferior do IC > 0) continua.",
    "E2": "Gate de valor esperado: WhatsApp entra na π para o R se o aumento de religamento pontual ≥ break-even e o "
          "IC80% unilateral ficar acima de zero, sem guardrail disparado. Caso contrário, o R fica fora de contato "
          "(efeito zero no base, premissas.uplift_whatsapp_R).",
    "E3": "Gate de valor esperado, como no E2, com o break-even da ligação (custo do CS + fadiga ÷ valor do grupo). "
          "Sem passar, o CS volta para fora da π; o custo do teste fica no custo do aprendizado.",
    "holdout": "Lucro incremental acumulado (tratado − holdout) por cliente, com IC95% agrupado por usuário. A π "
               "segue se o IC do lucro em 6 meses excluir perda maior que o custo da IA (premissas.genai_mes) [H]; "
               "se o IC ficar todo abaixo de zero, a π volta para revisão.",
}
duracao

# %% [markdown]
# ## Gráfico: poder × efeito real, nos desenhos da π

# %%
curvas = []
for d in np.linspace(0, 0.07, 71):
    curvas.append({"exp": "E1 · cupom − desafio (P1, 80/20)", "efeito_pp": d * 100, "poder": poder(p0_e1, -d, n_b, n_a)})
for d in np.linspace(0, 0.07, 71):
    curvas.append({"exp": "E2 · WhatsApp − controle (R, 50/50)", "efeito_pp": d * 100, "poder": poder(p0_e2, d, nt2, nc2)})
for d in np.linspace(0, 0.14, 141):
    curvas.append({"exp": "E3 · ligação CS − controle (R de maior valor, 50/50)", "efeito_pp": d * 100,
                   "poder": poder(p0_e2, d, nt3, nc3)})
curvas = pd.DataFrame(curvas)
base_ch = alt.Chart(curvas).encode(
    x=alt.X("efeito_pp:Q", title="Efeito real (p.p., em módulo)"),
    y=alt.Y("poder:Q", title="Poder", axis=alt.Axis(format="%")),
    color=alt.Color("exp:N", title=None, scale=alt.Scale(range=[DATA["valor"], DATA["retencao"], viz.PERSONAS[0]]),
                    legend=alt.Legend(orient="bottom", direction="vertical", labelLimit=400)))
regra = alt.Chart(pd.DataFrame({"y": [PODER]})).mark_rule(strokeDash=[4, 4], color=DATA["neutro"]).encode(y="y:Q")
be_rule = alt.Chart(pd.DataFrame({"x": [100 * be["reducao_extra_necessaria"]], "rot": ["break-even do cupom (r base)"]})).mark_rule(
    color=DATA["risco"]).encode(x="x:Q")
be_txt = be_rule.mark_text(align="left", dx=4, dy=-120, color=DATA["risco"], fontSize=12).encode(text="rot:N")
f = lambda v: f"{v:.1f}".replace(".", ",")
mde_e1, mde_e2 = e1_rec["mde_pp"], e2.iloc[0]["mde_pp"]
graf = (base_ch.mark_line(strokeWidth=2.5) + regra + be_rule + be_txt).properties(
    width=620, height=300,
    title=alt.Title(f"E1, E2 e E3 têm 80% de poder a partir de {f(mde_e1)}, {f(mde_e2)} e {f(e3.iloc[0]['mde_pp'])} p.p.; "
                    f"o cupom só paga acima de {f(100 * be['reducao_extra_necessaria'])} p.p.",
                    subtitle="Base de 30/09, braços de politica.decidir (holdout de 10% fora); α = 5% bicaudal"))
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
                   "desenho": "braços de politica.decidir na carteira de 30/09 (sorteio por hash do user_id)",
                   "valor_retencao": "politica.valor_retencao com premissas.json (um só valor no E1, E2 e holdout)",
                   "n_base_30_09": N, "n_por_experimento": N_EXP},
    "e1": {
        "hipotese": "cupom opt-in reduz a saída do P1 além do desafio, o bastante para pagar o resgate",
        "unidade": "assinante P1 elegível na π (ganho do desafio > 0), fora do holdout",
        "bracos": {"A": "desafio (padrão, custo zero)", "B": "só cupom opt-in (uma oferta por cliente)"},
        "alocacao": "80/20 por hash do user_id; fração reduzida antes do sorteio se não couber no orçamento",
        "fracao_efetiva": float(cart.fracao_e1_efetiva.iloc[0]),
        "uplift_braco_B": "cupom de agosto (campanha.mensal_cupom), premissa [H]",
        "desfecho": "saiu em 2 meses-calendário após o envio (rótulo P1 do modelo)",
        "taxa_base": p0_e1, "taxa_base_fonte": "campanha.mensal_desafio.p_t",
        "efeito_observado_agosto": {k: obs_e1[k] for k in ("efeito", "ic_lo", "ic_hi", "p")},
        "efeito_observado_fonte": "campanha.mensal_cupom_vs_desafio",
        "break_even": be, "break_even_r_pessimista": be_pess,
        "break_even_fonte": "politica.break_even_cupom (mesmo valor de retenção da π; = politica.break_even)",
        "n_elegivel": int(n_elig_P1), "desenhos": _df(e1),
        "recomendado": "P1 elegível (fora do holdout) · 80/20 (desenho da π)",
        "objetivo_primario": "medir o resgate r (break-even r contra clique observado); saída como guardrail e gate "
                             "de valor esperado",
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
        "alocacao": "50/50 por hash do user_id",
        "desfecho": "religou a renovação em 2 meses-calendário ou até a renovação, o que vier antes",
        "taxa_base": p0_e2, "taxa_base_fonte": "campanha.religamento_desligados_desafio.p_c",
        "push_email_agosto": {k: push_e2[k] for k in ("efeito", "ic_lo", "ic_hi", "p")},
        "push_email_fonte": "campanha.religamento_desligados_desafio",
        "valor_retencao_R_brl": v_R,
        "break_even_aumento": be_e2,
        "break_even_fonte": "(premissas.custo_whatsapp + premissas.custo_fadiga_contato) ÷ politica.valor_retencao (R)",
        "teto_whatsapp_mes": c["teto_whatsapp_mes"], "n_whatsapp": int(nt2), "n_controle": int(nc2),
        "nota_e3": "os R do E3 saem antes do sorteio; o E2 sorteia no restante do R fora do holdout",
        "desenhos": _df(e2), "recomendado": "R fora do holdout · 50/50 (desenho da π)",
        "duracao": duracao["E2"], "guardrails": guardrails["todos"] + guardrails["E2"], "criterio": criterios["E2"],
    },
    "e3": {
        "hipotese": "[H] a ligação do CS aumenta o religamento entre os R de maior valor com renovação próxima",
        "unidade": "os n_grupo_cs_E3 R de maior valor de retenção, fora do holdout, renovação em até "
                   "janela_renovacao_cs_dias; separados antes do sorteio do E2",
        "bracos": {"A": "nenhum contato", "B": "ligação do time de CS (e-mail de apoio se não atender)"},
        "alocacao": "50/50 por hash dentro do grupo (escolhido pelo MDE contra o controle do holdout)",
        "n_grupo": int(len(g3)), "n_ligacao": nt3, "n_controle": nc3, "n_holdout_mesmo_perfil": n_hold_e3,
        "desenhos": _df(e3), "escolha": e3_escolha,
        "taxa_base": p0_e2, "taxa_base_fonte": "campanha.religamento_desligados_desafio.p_c",
        "valor_retencao_grupo_brl": v_E3, "break_even_aumento": be_e3,
        "break_even_fonte": "(premissas.custo_cs + premissas.custo_fadiga_contato) ÷ politica.valor_retencao (grupo)",
        "uplift_base": "zero (premissas.uplift_cs, [H]); custo no custo do aprendizado",
        "duracao": duracao["E3"], "guardrails": guardrails["todos"] + guardrails["E3"], "criterio": criterios["E3"],
    },
    "gates": {"regra": "valor esperado: estimativa pontual ≥ break-even e IC80% unilateral > 0 [H]; o gate antigo "
                       "(limite inferior do IC95% > break-even) fica só como referência de poder",
              "tabela": _df(gate_tab), "e1_resgate": e1_r},
    "holdout": {
        "hipotese": "a política π gera lucro incremental contra não contatar ninguém",
        "unidade": "assinante ativo (P1, P2, R), sorteio por hash; novos entram no 1º corte",
        "desfecho": "lucro incremental por cliente = Δ desfecho do público × valor de retenção da π; 2 meses por onda, "
                    "acumulado em 6 e 12 meses",
        "taxas_fonte": {"P1": "backtest.taxa_base.P1.taxa_controle_ipw", "P2": "backtest.taxa_base.P2.taxa_controle_ipw",
                        "R": "campanha.religamento_desligados_desafio.p_c",
                        "P1+P2": "backtest.taxa_base.total.taxa_controle_ipw"},
        "valor_fonte": "politica.valor_retencao com premissas.json (média por público na carteira de 30/09)",
        "efeito_ref_fonte": {"P1": "campanha.mensal_desafio.efeito",
                             "P2": "campanha.anual_ligado_ativo_desafio.efeito × (1 − fração de P2 parado em 30/09, "
                                   "todas as origens)"},
        "fracao_parado_P2": frac_parado_P2,
        "custo_oportunidade_base_brl": custo_holdout,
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
