# %% [markdown]
# # 05 · Campanha de retenção de 10/08/2026
#
# **Pergunta:** a campanha de 10/08 funcionou? Para quem, e quanto vale em R$?
#
# A empresa sorteou os 14.120 pagantes de 10/08 em quatro grupos: desafio, cupom, conteúdo (push + e-mail) e
# controle (nada). Num cruzamento observacional, "quem recebeu saiu menos" não prova causa. Aqui o **sorteio**
# garante que os grupos têm, em média, o mesmo perfil, então a diferença para o controle pode ser atribuída à
# mensagem (Kohavi; Tang; Xu, 2020). Antes de atribuir, verificamos que o sorteio está íntegro (SRM).
#
# **Transparência:** a leitura por estrato (plano × uso) foi **achada** na exploração, não pré-registrada.
# Os estratos são de baixa dimensão e têm razão de desenho (a oferta difere por plano; o uso é o mecanismo do
# "não perturbe"), e aplicamos **Holm sobre todos os testes do notebook**. Mesmo assim, é hipótese a confirmar
# no próximo teste.

# %%
import sys; sys.path.insert(0, "../src")
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import altair as alt
from vitaliza import io, campaign as cp, viz
from vitaliza.viz import DATA

pd.set_option("display.float_format", lambda x: f"{x:,.4f}")
d = cp.base_campanha()
print(len(d), "sorteados;", int(d["novo_no_dia"].sum()), "começaram a assinar em 10/08 (estado preenchido pela assinatura nova)")
d.groupby(["grupo", "plano", "renovacao_ligada"]).size().unstack([1, 2])

# %% [markdown]
# ## 1. O sorteio está íntegro? (SRM)
# Se a contagem dos grupos fugir do esperado (25% cada), algo no envio ou no registro quebrou o sorteio e a
# comparação deixa de ser causal. Também conferimos o equilíbrio de plano, renovação e uso entre grupos.

# %%
n_grupo = d["grupo"].value_counts().reindex(["controle"] + cp.BRACOS)
srm = cp.srm(n_grupo.values)
print(n_grupo.to_dict(), srm)
equilibrio = d.groupby("grupo").agg(pct_anual=("plano", lambda s: s.eq("anual").mean()),
                                    pct_ligada=("renovacao_ligada", "mean"),
                                    pct_parado=("uso", lambda s: s.eq("parado").mean()),
                                    pct_loja=("canal_cobranca", lambda s: s.isin(["app_store", "google_play"]).mean()))
equilibrio

# %% [markdown]
# ## 2. Definição dos desfechos (janela 10/08 a 30/09, BRT)
# - **Mensal** (todos os mensais em 10/08): **saída** = `data_fim` na janela.
# - **Anual com renovação ligada** (P2): **desligou a renovação ou saiu**. O anual só expira no aniversário,
#   então "saída" em 51 dias é quase vazia; desligar a renovação é o sinal que antecede a perda.
# - **Renovação já desligada em 10/08** (R, ambos os planos): **religou** a renovação na janela.
# - **Base toda:** saída, para o efeito médio que esconde os sinais opostos.
#
# "Parado" = zero treinos (soma de `atividades`) em jun + jul/2026; mês sem linha em `uso_mensal` = 0.

# %%
testes = []

def add(familia, estrato, braco, sub, desfecho, ref="controle", bom_se="negativo"):
    t = sub[sub["grupo"] == braco][desfecho] if braco != "qualquer" else sub[sub["grupo"] != "controle"][desfecho]
    c = sub[sub["grupo"] == ref][desfecho]
    r = cp.efeito(t, c)
    r.update(familia=familia, estrato=estrato, braco=braco, ref=ref, desfecho=desfecho, bom_se=bom_se)
    testes.append(r)
    return r

mensal = d[d["plano"].eq("mensal")]
anual = d[d["plano"].eq("anual") & d["renovacao_ligada"]]
desl = d[~d["renovacao_ligada"]]

for b in cp.BRACOS:
    add("braço × plano", "Mensal", b, mensal, "saiu")
    add("braço × plano", "Anual ligado", b, anual, "desligou_ou_saiu")
for uso in ["parado", "ativo"]:
    for b in cp.BRACOS:
        add("plano × uso", f"Mensal {uso}", b, mensal[mensal["uso"] == uso], "saiu")
        add("plano × uso", f"Anual ligado {uso}", b, anual[anual["uso"] == uso], "desligou_ou_saiu")
add("plano × uso", "Anual ligado parado", "qualquer", anual[anual["uso"] == "parado"], "desligou_ou_saiu")
for b in cp.BRACOS:
    add("religamento", "Renovação desligada", b, desl, "religou", bom_se="positivo")
    add("base toda", "Base toda", b, d, "saiu")
add("comparação entre braços", "Mensal", "cupom", mensal, "saiu", ref="desafio")

# Interação (o efeito no anual parado difere do efeito no anual ativo?) – diferença de diferenças
for b in cp.BRACOS:
    rp = next(t for t in testes if t["estrato"] == "Anual ligado parado" and t["braco"] == b)
    ra = next(t for t in testes if t["estrato"] == "Anual ligado ativo" and t["braco"] == b)
    se = np.sqrt(((rp["ic_hi"] - rp["ic_lo"]) / 3.92) ** 2 + ((ra["ic_hi"] - ra["ic_lo"]) / 3.92) ** 2)
    dd = rp["efeito"] - ra["efeito"]
    z = dd / se
    testes.append(dict(familia="interação", estrato="Anual ligado parado − ativo", braco=b, ref="controle",
                       desfecho="desligou_ou_saiu", bom_se="negativo", n_t=rp["n_t"] + ra["n_t"], n_c=rp["n_c"] + ra["n_c"],
                       p_t=np.nan, p_c=np.nan, efeito=dd, ic_lo=dd - 1.96 * se, ic_hi=dd + 1.96 * se,
                       z=z, p=2 * cp.stats.norm.sf(abs(z))))

testes.append(dict(familia="SRM", estrato="4 grupos", braco="todos", ref="25% cada", desfecho="contagem",
                   bom_se="", n_t=len(d), n_c=np.nan, p_t=np.nan, p_c=np.nan, efeito=np.nan, ic_lo=np.nan,
                   ic_hi=np.nan, z=np.nan, p=srm["p"]))

T = pd.DataFrame(testes)
T["p_holm"] = cp.holm(T["p"])
T["sig_holm"] = T["p_holm"] < 0.05
N_TESTES = len(T)
print("Número de testes na família de Holm:", N_TESTES)
T[["familia", "estrato", "braco", "ref", "n_t", "n_c", "p_t", "p_c", "efeito", "ic_lo", "ic_hi", "z", "p", "p_holm", "sig_holm"]]

# %% [markdown]
# ## 3. Leitura
# **Mensal:** o cupom reduz a saída e o desafio (grátis) também; o conteúdo não se distingue de zero.
# A diferença cupom − desafio tem IC encostado no zero: o desafio entrega boa parte do efeito sem custo de oferta.
#
# **Anual ligado:** o sinal se inverte. Cupom e conteúdo **aumentam** o desligamento da renovação. Quebrando por
# uso, o efeito se concentra em quem estava parado: qualquer mensagem "lembra" quem paga e não usa que existe
# uma cobrança vindo (o "não perturbe" de Siegel), de ~8% para ~30%. No anual **ativo**, cupom e conteúdo não
# mudam o desfecho e o **desafio reduz** o desligamento (−3,4 p.p., sobrevive a Holm): no agregado do anual, o
# ganho do desafio nos ativos e o dano nos parados se anulam (efeito ≈ 0). Achado não previsto; a confirmar.
#
# **Holm (30 testes):** sobrevivem cupom no mensal, cupom no anual ligado, os três braços no anual parado, o
# desafio no anual ativo e a interação parado × ativo. O desafio no mensal (p = 0,005) e o conteúdo no anual
# (p = 0,008) ficam **n.s. após Holm** (p-Holm ≈ 0,09 e 0,12): o IC95% não ajustado exclui zero, mas a família
# de 30 testes pede cautela. O mesmo vale para o efeito médio do cupom na base toda (−1,9 p.p., p-Holm 0,09).
# O estrato "mensal parado" tem só ~45 por braço: sem poder estatístico.
#
# **Renovação já desligada:** push e e-mail não fazem ninguém religar.
#
# **Base toda:** o efeito médio do cupom (≈ −2 p.p.) é a soma de um ganho no mensal e de uma perda no anual.
# Decidir pela média levaria a mandar cupom para todos.

# %%
def linha(estrato, braco, ref="controle"):
    return T[(T["estrato"] == estrato) & (T["braco"] == braco) & (T["ref"] == ref)].iloc[0]

for est, b in [("Mensal", "cupom"), ("Mensal", "desafio"), ("Mensal", "conteudo"), ("Anual ligado", "cupom"),
               ("Anual ligado", "conteudo"), ("Anual ligado", "desafio"), ("Anual ligado parado", "qualquer"),
               ("Base toda", "cupom")]:
    r = linha(est, b)
    print(f"{est:22s} {b:9s} {r.p_c:6.1%} -> {r.p_t:6.1%}  efeito {r.efeito*100:+5.1f} p.p. "
          f"[{r.ic_lo*100:+.1f}; {r.ic_hi*100:+.1f}]  z {r.z:+.1f}  p-Holm {r.p_holm:.3g}")
r = linha("Mensal", "cupom", "desafio")
print(f"Mensal cupom − desafio: {r.efeito*100:+.1f} p.p. [{r.ic_lo*100:+.1f}; {r.ic_hi*100:+.1f}], p-Holm {r.p_holm:.3g}")

# %% [markdown]
# ### Conferência com os fatos verificados
# Mensal (cupom −5,6; desafio −3,5; conteúdo −1,0 n.s.), anual parado (+22 p.p., z 6,6), religamento (n.s.),
# base toda (−1,9) e cupom − desafio ([−4,4; 0,0]) batem com a referência. O anual ligado sai **+4,55 p.p.**
# (cupom, z 4,1) e **+2,86 p.p.** (conteúdo) com a janela começando em 10/08 00:00; a referência (+4,4 / +2,7)
# é reproduzida quando se excluem os eventos do próprio dia 10/08 (sensibilidade abaixo). A diferença, de
# 0,1–0,2 p.p., vem só do início da janela e fica muito dentro do IC. Mantemos a definição do desenho (janela
# inclusiva de 10/08). Os 48 que começaram a assinar em 10/08 entram com a assinatura nova (renovação ligada).

# %%
def efeito_anual(t0):
    e = io.eventos()
    w = e[(e["data_hora"] >= pd.Timestamp(t0)) & (e["data_hora"] <= cp.FIM_JANELA)]
    dl = set(w.loc[w["evento"] == "renovacao_automatica_desligada", "user_id"])
    y = anual["user_id"].isin(dl) | anual["saiu"]
    g = y.groupby(anual["grupo"]).mean()
    return {b: round((g[b] - g["controle"]) * 100, 2) for b in cp.BRACOS}

sens = pd.DataFrame({"janela desde 10/08 00:00": efeito_anual("2026-08-10"),
                     "desde o envio (10/08 10:00)": efeito_anual("2026-08-10 10:00"),
                     "desde 11/08 00:00": efeito_anual("2026-08-11")})
sens

# %% [markdown]
# ## 4. O cupom foi resgatado?
# Se alguém tivesse usado o cupom, haveria cobranças de R$ 27,93 (39,90 × 70%) no mensal ou um ciclo anual
# abatido (R$ 274,90 ou ausência de cobrança no mês grátis). Conferimos todos os valores de `pagamentos`.

# %%
p = io.pagamentos()
valores = p["valor"].round(2).value_counts().sort_index()
print(valores)
desc = p[p["valor"].round(2).isin([27.93, 274.90, 0.0])]
print("Cobranças com desconto:", len(desc))
cliques = d.groupby("grupo")["clicou"].mean()
clique_estrato = d[d["grupo"] == "cupom"].groupby(np.where(d.loc[d["grupo"] == "cupom", "plano"].eq("mensal"),
                                                           "mensal", "anual"))["clicou"].mean()
print(cliques.round(4).to_dict(), clique_estrato.round(4).to_dict())

# %% [markdown]
# Nenhuma cobrança com desconto: o resgate **não é observável** nos dados. Tratamos o resgate (r) como premissa,
# com dois cenários: **r = taxa de clique observada** no braço cupom (16,4% no total) e **r = 100%** (teto de custo).

# %% [markdown]
# ## 5. Gráficos

# %%
ROT = {"desafio": "desafio", "cupom": "cupom", "conteudo": "conteúdo", "qualquer": "qualquer mensagem"}
F = T[~T["familia"].isin(["SRM", "interação"])].copy()
F["rotulo"] = F.apply(lambda r: f"{r.estrato} · {ROT[r.braco]}" + (" vs desafio" if r.ref == "desafio" else ""), axis=1)
F["bom"] = np.where(F["bom_se"] == "positivo", F["efeito"] > 0, F["efeito"] < 0)
F["cor"] = np.where(~F["sig_holm"], "n.s. após Holm", np.where(F["bom"], "melhora retenção", "piora retenção"))
F["pp"], F["lo"], F["hi"] = F["efeito"] * 100, F["ic_lo"] * 100, F["ic_hi"] * 100
F["ns"] = np.where(F["sig_holm"], "", "n.s.")
ordem = F["rotulo"].tolist()
esc = alt.Scale(domain=["melhora retenção", "piora retenção", "n.s. após Holm"],
                range=[DATA["retencao"], DATA["risco"], DATA["neutro"]])
y = alt.Y("rotulo:N", sort=ordem, title=None, axis=alt.Axis(labelLimit=320))
base = alt.Chart(F).encode(y=y)
regra = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=DATA["neutro"], strokeDash=[4, 3]).encode(x="x:Q")
ic = base.mark_rule(strokeWidth=2).encode(x=alt.X("lo:Q", title="Efeito vs. referência (p.p.)"), x2="hi:Q",
                                         color=alt.Color("cor:N", scale=esc, title=None, legend=alt.Legend(orient="top")))
cheio = base.transform_filter("datum.sig_holm").mark_point(filled=True, size=80, opacity=1).encode(
    x="pp:Q", color=alt.Color("cor:N", scale=esc))
oco = base.transform_filter("!datum.sig_holm").mark_point(filled=False, size=80, strokeWidth=2, opacity=1).encode(
    x="pp:Q", color=alt.Color("cor:N", scale=esc))
txt = base.transform_filter("!datum.sig_holm").mark_text(align="left", dx=8, dy=-8, fontSize=12, color=viz.MUTED).encode(
    x="hi:Q", text="ns:N")
forest = (regra + ic + cheio + oco + txt).properties(width=380, height=alt.Step(22))
viz.save_svg(forest, "05_forest_estratos")
forest

# %% [markdown]
# Versão resumida para o report e o deck: só os 9 estratos que mudam a decisão (plano × uso × braço).

# %%
SEL = [("Mensal", "cupom"), ("Mensal", "desafio"), ("Mensal", "conteudo"),
       ("Anual ligado ativo", "desafio"), ("Anual ligado ativo", "cupom"), ("Anual ligado ativo", "conteudo"),
       ("Anual ligado parado", "desafio"), ("Anual ligado parado", "cupom"), ("Anual ligado parado", "conteudo")]
NOME = {"Mensal": "Mensal", "Anual ligado ativo": "Anual ativo", "Anual ligado parado": "Anual parado"}
S = pd.concat([F[(F.estrato == e) & (F.braco == b) & (F.ref == "controle")] for e, b in SEL])
S["rotulo"] = S.apply(lambda r: f"{NOME[r.estrato]} · {ROT[r.braco]}", axis=1)
S["val"] = S.apply(lambda r: (f"{r.pp:+.1f}".replace(".", ",").replace("-", "−") + " p.p.") + ("" if r.sig_holm else "  n.s.*" if r.p < 0.05 else "  n.s."), axis=1)
ordem_s = S["rotulo"].tolist()
ys = alt.Y("rotulo:N", sort=ordem_s, title=None, axis=alt.Axis(labelLimit=240, labelFontSize=13))
bs = alt.Chart(S).encode(y=ys)
icS = bs.mark_rule(strokeWidth=2.5).encode(x=alt.X("lo:Q", title="Efeito vs. controle (p.p.); negativo = menos saída",
                                                   scale=alt.Scale(domain=[-10, 30])), x2="hi:Q",
                                          color=alt.Color("cor:N", scale=esc, title=None, legend=alt.Legend(orient="top", labelLimit=300)))
chS = bs.transform_filter("datum.sig_holm").mark_point(filled=True, size=110, opacity=1).encode(x="pp:Q", color=alt.Color("cor:N", scale=esc))
ocS = bs.transform_filter("!datum.sig_holm").mark_point(filled=False, size=110, strokeWidth=2.2, opacity=1).encode(x="pp:Q", color=alt.Color("cor:N", scale=esc))
txS = bs.mark_text(align="left", dx=10, fontSize=12, color=viz.INK).encode(x="hi:Q", text="val:N")
forest_s = (regra + icS + chS + ocS + txS).properties(width=470, height=alt.Step(30))
viz.save_svg(forest_s, "05_forest_resumo")
forest_s

# %% [markdown]
# O "não perturbe" em barras: no anual ligado **parado**, qualquer mensagem multiplica o desligamento; no
# **ativo**, só o desafio se mexe, e para baixo. Barras com IC95%; cor de risco quando o braço aumenta o
# desligamento após Holm, de retenção quando reduz, cinza quando n.s.

# %%
B = (anual.groupby(["uso", "grupo"])["desligou_ou_saiu"].agg(["mean", "size"]).reset_index())
B["se"] = np.sqrt(B["mean"] * (1 - B["mean"]) / B["size"])
B["lo"], B["hi"] = B["mean"] - 1.96 * B["se"], B["mean"] + 1.96 * B["se"]
def cor_bar(r):
    if r.grupo == "controle":
        return "controle"
    t = linha(f"Anual ligado {r.uso}", r.grupo)
    if not t.sig_holm:
        return "n.s. após Holm"
    return "aumenta (Holm)" if t.efeito > 0 else "reduz (Holm)"
B["cor"] = B.apply(cor_bar, axis=1)
B["braco"] = B["grupo"].map({"controle": "controle", **ROT})
B["uso_rot"] = B["uso"].map({"parado": "Parado (0 treino jun–jul)", "ativo": "Ativo"})
B["rot"] = B.apply(lambda r: f"{r['mean']*100:.0f}%", axis=1)
esc_b = alt.Scale(domain=["controle", "aumenta (Holm)", "reduz (Holm)", "n.s. após Holm"],
                  range=[DATA["valor"], DATA["risco"], DATA["retencao"], DATA["neutro"]])
ordem_b = ["controle", "desafio", "cupom", "conteúdo"]
bb = alt.Chart(B).encode(x=alt.X("braco:N", sort=ordem_b, title=None, axis=alt.Axis(labelAngle=0)))
barras = bb.mark_bar(width=40).encode(
    y=alt.Y("mean:Q", title="Desligou a renovação ou saiu", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 0.45])),
    color=alt.Color("cor:N", scale=esc_b, title=None, legend=alt.Legend(orient="top", labelLimit=320)))
err = bb.mark_rule(color=viz.INK).encode(y="lo:Q", y2="hi:Q")
lab = bb.mark_text(dy=-8, fontSize=12, color=viz.INK).encode(y="hi:Q", text="rot:N")
fig2 = (barras + err + lab).properties(width=250, height=230).facet(
    column=alt.Column("uso_rot:N", sort=["Parado (0 treino jun–jul)", "Ativo"], title=None))
viz.save_svg(fig2, "05_anual_parado_vs_ativo")
fig2

# %% [markdown]
# ## 6. "Agosto revisto" em R$ (prelim.)
# Converte cada efeito em dinheiro. **Premissas** (todas declaradas, a fechar no Excel):
# 1. Receita líquida pelo canal de cobrança de cada assinante: loja 15%, cartão 3,5%, Pix 0,99%; custo de servir R$ 4,20/mês.
# 2. **Mensal:** cada assinante retido vale **3 meses** de margem (receita líquida − 4,20), horizonte igual ao do desconto;
#    supõe que o efeito medido em 30/09 persiste nesse horizonte.
# 3. **Anual:** cada desligamento incremental custa **um ciclo anual** de margem (anuidade líquida − 12 × 4,20), supondo
#    que quem desligou não religa antes do aniversário (religamento observado ≈ 5–6% em 51 dias, ignorado).
# 4. Custo da oferta só no braço cupom: mensal R$ 35,91 (30% × 3 meses), anual R$ 25,00 (1 mês grátis), pago por
#    **todos que resgatam** (retidos ou não). Resgate r não observado: cenários r = clique observado no estrato e r = 100%.
# 5. Custo de envio: e-mail R$ 0,01 por pessoa; push sem custo. Sem desconto temporal.
# 6. "Amostra" = o braço como foi sorteado (~1/4 da base). "Estrato inteiro" = mesmo efeito por pessoa aplicado a
#    todo o estrato sorteado (os 4 grupos), isto é, o que custaria/renderia disparar para todos.

# %%
H_MENSAL = 3
def margem(sub, plano):
    m = (sub["receita_liquida_mes"] - cp.CUSTO_SERVIR_MES).mean()
    return m * H_MENSAL if plano == "mensal" else m * 12

linhas = []
for plano, est, sub in [("mensal", "Mensal", mensal), ("anual", "Anual ligado", anual),
                        ("anual", "Anual ligado parado", anual[anual["uso"] == "parado"]),
                        ("anual", "Anual ligado ativo", anual[anual["uso"] == "ativo"])]:
    for b in cp.BRACOS:
        r = linha(est, b)
        arm = sub[sub["grupo"] == b]
        n, N = len(arm), len(sub)
        mg = margem(sub, plano)
        r_clique = arm["clicou"].mean()
        for cen, rr in [("r = clique", r_clique), ("r = 100%", 1.0)]:
            rr_eff = rr if b == "cupom" else 0.0
            custo_of = rr_eff * cp.CUSTO_OFERTA[plano]
            custo_env = cp.CUSTO_EMAIL
            # valor por pessoa contatada: -efeito (menos saídas/desligamentos) × margem
            v_pp = -r["efeito"] * mg
            v_lo, v_hi = -r["ic_hi"] * mg, -r["ic_lo"] * mg
            liq_pp = v_pp - custo_of - custo_env
            linhas.append(dict(estrato=est, braco=b, cenario_resgate=cen, r=rr_eff, n_braco=n, n_estrato=N,
                               efeito=r["efeito"], sig_holm=bool(r["sig_holm"]), incrementais_amostra=-r["efeito"] * n,
                               margem_unit=mg, valor_retencao_amostra=v_pp * n, custo_oferta_amostra=custo_of * n,
                               custo_envio_amostra=custo_env * n, resultado_amostra=liq_pp * n,
                               resultado_amostra_lo=(v_lo - custo_of - custo_env) * n,
                               resultado_amostra_hi=(v_hi - custo_of - custo_env) * n,
                               resultado_estrato_inteiro=liq_pp * N))
AG = pd.DataFrame(linhas)
pd.set_option("display.float_format", lambda x: f"{x:,.2f}")
AG

# %% [markdown]
# Leitura (prelim.): no **mensal**, o desafio é o melhor negócio (efeito grande sem custo de oferta); o cupom só
# empata se poucos resgatarem; com r = 100% o desconto come o ganho. No **anual ligado**, cupom e conteúdo
# **destroem** valor, e quase todo o dano vem do anual parado: é a conta do "não perturbe". As linhas "Anual ligado
# parado" e "Anual ligado ativo" são subconjuntos de "Anual ligado" (não somar as três). O desafio no anual ativo
# gera valor; disparado ao anual inteiro, o dano nos parados o anula.
#
# **Por que o resultado difere do ≈ R$ 43 mil do plano (prelim.):** pelas premissas acima, disparar o cupom a
# todo o anual ligado (6.216 sorteados) custa ≈ R$ 61 mil só em renovações perdidas (283 desligamentos extras ×
# R$ 215 de margem de um ciclo) e ≈ R$ 85 mil somando o mês grátis com r = clique (R$ 216 mil com r = 100%).
# Os ≈ R$ 43 mil coincidem com o dano de **qualquer** mensagem só no anual ligado **parado** (898 pessoas:
# ≈ 197 desligamentos extras × R$ 216), isto é, o "não perturbe" puro. A diferença está no escopo (anual
# inteiro vs. só parados) e em contar ou não o custo da oferta.
#
# **Conta do dano do cupom ao anual ligado** (referência do plano: ≈ R$ 43 mil, prelim.): efeito por pessoa ×
# margem de um ciclo anual × pessoas, mais o custo do mês grátis para quem resgata, aplicado ao estrato inteiro.

# %%
ref = AG[(AG["estrato"] == "Anual ligado") & (AG["braco"] == "cupom")].set_index("cenario_resgate")
np_ = AG[(AG["estrato"] == "Anual ligado parado")]
nao_perturbe = np_[np_["cenario_resgate"] == "r = clique"].set_index("braco")
print("Retenção perdida (sem oferta) cupom anual ligado, estrato inteiro: R$", round(-ref["efeito"].iloc[0] * ref["n_estrato"].iloc[0] * ref["margem_unit"].iloc[0]))
mg_anual = ref["margem_unit"].iloc[0]
print(f"Margem de um ciclo anual (mix de canal): R$ {mg_anual:,.2f}")
for cen in ref.index:
    x = ref.loc[cen]
    print(f"{cen}: {x.efeito*100:+.2f} p.p. × {x.n_estrato} anuais ligados = {x.efeito*x.n_estrato:,.0f} desligamentos "
          f"extras; resultado no estrato inteiro R$ {x.resultado_estrato_inteiro:,.0f}; na amostra R$ {x.resultado_amostra:,.0f}")
print(nao_perturbe[["n_braco", "efeito", "incrementais_amostra", "resultado_amostra", "resultado_estrato_inteiro"]])

# %% [markdown]
# ## 7. Registro dos números

# %%
def chave(r):
    est = {"Mensal": "mensal", "Anual ligado": "anual_ligado", "Mensal parado": "mensal_parado",
           "Mensal ativo": "mensal_ativo", "Anual ligado parado": "anual_ligado_parado",
           "Anual ligado ativo": "anual_ligado_ativo", "Renovação desligada": "religamento_desligados",
           "Base toda": "base_toda", "Anual ligado parado − ativo": "interacao_anual_parado_menos_ativo",
           "4 grupos": "srm"}[r.estrato]
    b = r.braco + ("_vs_desafio" if r.ref == "desafio" else "")
    return f"{est}_{b}"

out = {"n_sorteados": len(d), "n_novos_no_dia_10_08": int(d["novo_no_dia"].sum()),
       "n_por_grupo": n_grupo.to_dict(), "srm_chi2": srm["chi2"], "srm_p": srm["p"],
       "n_testes_holm": N_TESTES, "janela_inicio": "2026-08-10", "janela_fim": "2026-09-30",
       "taxa_clique_por_grupo": cliques.to_dict(), "taxa_clique_cupom": cliques["cupom"],
       "taxa_clique_cupom_por_plano": clique_estrato.to_dict(),
       "cobrancas_com_desconto": len(desc),
       "n_estrato": {"mensal": len(mensal), "anual_ligado": len(anual), "renovacao_desligada": len(desl),
                     "anual_ligado_parado": int((anual["uso"] == "parado").sum()),
                     "anual_ligado_ativo": int((anual["uso"] == "ativo").sum()),
                     "mensal_parado": int((mensal["uso"] == "parado").sum()),
                     "mensal_ativo": int((mensal["uso"] == "ativo").sum())},
       "sensibilidade_anual_inicio_janela_pp": sens.to_dict()}
for _, r in T.iterrows():
    k = chave(r)
    out[k] = {c: r[c] for c in ["n_t", "n_c", "p_t", "p_c", "efeito", "ic_lo", "ic_hi", "z", "p", "p_holm"]}
    out[k]["sig_holm"] = bool(r["sig_holm"])
out["agosto_revisto"] = AG.to_dict(orient="records")
out["dano_cupom_anual_ligado_estrato_inteiro_r_clique"] = ref.loc["r = clique", "resultado_estrato_inteiro"]
out["dano_cupom_anual_ligado_estrato_inteiro_r_100"] = ref.loc["r = 100%", "resultado_estrato_inteiro"]
out["dano_nao_perturbe_anual_parado_amostra"] = nao_perturbe["resultado_amostra"].to_dict()
out["dano_cupom_anual_ligado_estrato_inteiro_so_retencao"] = -ref["efeito"].iloc[0] * ref["n_estrato"].iloc[0] * mg_anual
out["dano_nao_perturbe_anual_parado_estrato_inteiro"] = nao_perturbe["resultado_estrato_inteiro"].to_dict()
out["margem_ciclo_anual"] = mg_anual
out["margem_mensal_3m"] = AG.loc[AG["estrato"] == "Mensal", "margem_unit"].iloc[0]
out["premissas_agosto_revisto"] = [
    "valores prelim.",
    "receita líquida por canal: loja 15%, cartão 3,5%, Pix 0,99%; custo de servir R$ 4,20/mês",
    "mensal: retido vale 3 meses de margem; efeito persiste no horizonte",
    "anual: desligamento incremental custa 1 ciclo anual de margem; religamento posterior ignorado",
    "custo da oferta só no braço cupom (mensal R$ 35,91; anual R$ 25,00) para todos que resgatam",
    "resgate não observado (0 cobranças com desconto); cenários r = clique observado e r = 100%",
    "e-mail R$ 0,01 por envio; push sem custo; sem desconto temporal",
    "estrato inteiro = efeito por pessoa aplicado a todos os sorteados do estrato (4 grupos)"]
out["heterogeneidade_pre_registrada"] = False
viz.record("campanha", out)
print("ok")

# %% [markdown]
# ## 7. Sensibilidade: "parado" contando treinos de relógio
# `uso_mensal` só conta treinos gravados no app (achado do notebook 04): quem treina com Garmin ou Apple Watch
# aparece "parado". Recalculamos o estrato com **todos** os treinos de `atividades.parquet` (qualquer origem) em
# jun–jul. Se o "não perturbe" for mecanismo de uso, o efeito deve se manter ou crescer entre os de fato parados.

# %%
atv = io.atividades()
jj = atv[(atv.inicio >= "2026-06-01") & (atv.inicio < "2026-08-01")].groupby("user_id").size()
anual_s = anual.assign(treinos_todos=anual.user_id.map(jj).fillna(0))
anual_s["parado_real"] = anual_s.treinos_todos.eq(0)
sens_rel = {}
for nome, m in {"parado_uso_mensal": anual_s.uso.eq("parado"),
                "parado_todas_origens": anual_s.parado_real,
                "parado_uso_mensal_mas_treinou_com_relogio": anual_s.uso.eq("parado") & ~anual_s.parado_real}.items():
    sub = anual_s[m]
    r = cp.efeito(sub[sub.grupo != "controle"]["desligou_ou_saiu"], sub[sub.grupo == "controle"]["desligou_ou_saiu"])
    sens_rel[nome] = {k: r[k] for k in ["n_t", "n_c", "p_t", "p_c", "efeito", "ic_lo", "ic_hi", "z", "p"]}
pd.DataFrame(sens_rel).T

# %%
viz.record("campanha", {"sensibilidade_parado_relogio": sens_rel,
                        "parados_uso_mensal_que_treinaram_com_relogio": int((anual_s.uso.eq("parado") & ~anual_s.parado_real).sum()),
                        "parados_uso_mensal_anual_ligado": int(anual_s.uso.eq("parado").sum())})

# %% [markdown]
# ## 8. Sensibilidade: desligar ≠ sair no anual
# A conta do "agosto revisto" trata cada desligamento incremental do anual como um ciclo anual perdido. Parte de quem
# desliga religa antes do aniversário. Medimos o religamento observado até 30/09 e recalculamos o dano com 25% e 50%
# de religamento (o dano escala por 1 − religamento).

# %%
desl_jan = anual[anual["desligou"]]
religou_obs = float(desl_jan["religou"].mean()) if "religou" in desl_jan else float("nan")
dano_base = {k: float(v) for k, v in out["dano_nao_perturbe_anual_parado_estrato_inteiro"].items()}
sens_relig = {f"{int(r*100)}pct": {k: v * (1 - r) for k, v in dano_base.items()} for r in [0.25, 0.5]}
print("religamento observado até 30/09 entre quem desligou na janela:", round(religou_obs, 3)); sens_relig

# %%
viz.record("campanha", {"religamento_observado_anual_desligou_janela": religou_obs,
                        "n_anual_desligou_janela": int(len(desl_jan)),
                        "sensibilidade_religamento_dano_nao_perturbe": sens_relig})

# %% [markdown]
# ## 9. Base de hoje: o mesmo estrato em 30/09
# O "por disparo" das seções 6 e 8 usa os sorteados de 10/08. Para decidir o próximo disparo, a base certa é a de 30/09:
# anuais com renovação ligada (P2) e zero treino nos 2 meses anteriores (ago–set), pela mesma regra do `uso_mensal`.
# O dano por pessoa é o do estrato na campanha; a conta só troca o n.

# %%
from vitaliza import asof
s30 = asof.status_em("2026-10-01")
um2 = io.uso_mensal()
um2 = um2[um2["mes"].astype(str).isin(["2026-08", "2026-09"])].groupby("user_id")["atividades"].sum()
p2 = s30[s30["publico"].eq("P2")].assign(treinos_ago_set=lambda d: d["user_id"].map(um2).fillna(0))
n_p2_parado_3009 = int(p2["treinos_ago_set"].eq(0).sum())
n_estr = out["n_estrato"]["anual_ligado_parado"]
dano_pp = {k: v / n_estr for k, v in out["dano_nao_perturbe_anual_parado_estrato_inteiro"].items()}
dano_3009 = {k: v * n_p2_parado_3009 for k, v in dano_pp.items()}
print(n_p2_parado_3009, {k: round(v) for k, v in dano_3009.items()})

# %%
viz.record("campanha", {"n_P2_parado_30_09": n_p2_parado_3009, "dano_nao_perturbe_por_pessoa": dano_pp,
                        "dano_nao_perturbe_base_30_09": dano_3009,
                        "nota_base": "estrato = P2 em 30/09 com zero atividades no uso_mensal em ago–set; dano por pessoa do estrato sorteado em 10/08"})
