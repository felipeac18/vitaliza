"""Extrai do pipeline tudo o que o palco mostra. Nenhum número é digitado aqui.

Saídas (nesta pasta):
  numeros.json  - escalares achatados (chave pontilhada -> valor) de results.json + derivados (deriv.*) + externos (ext.*)
                  e "_formulas" com a origem de cada derivado
  series.json   - vetores para curvas e tabelas (já recortados)
  carteira.bin  - 14.753 assinantes de 30/09 (carteira_v2_30_09 + segmentos + features)
  teste.bin     - 2.949 clientes da dobra de teste fora do tempo (arena_teste)
Re-rodável: se o notebook 17/18 regravar results.json ou a carteira, basta rodar de novo.
"""
import json, math, struct
from pathlib import Path
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
VTZ = AQUI.parents[1]
RES = VTZ / "outputs" / "results.json"
CACHE = VTZ / "outputs" / "cache"

r = json.loads(RES.read_text(encoding="utf-8"))
ext = json.loads((AQUI / "externos.json").read_text(encoding="utf-8"))

SECOES = ["clusters", "texto", "treino_final", "base", "churn", "mercado", "campanha", "threshold", "politica_v2", "payoff", "roi_v2", "validacao",
          "clientes", "genai", "genai_v2", "drivers", "canonicos", "qualidade", "extracao_torneio", "torneio_risco", "plano_s10", "experimentos_v2", "desafiante",
          "backtest", "segmentos"]
PULAR = {"churn.serie_mensal", "churn.serie_por_plano", "churn.serie_por_canal", "validacao.roc", "validacao.trade_off",
         "roi_v2.carteira_agregada", "roi_v2.fluxo_caixa", "churn.did", "backtest.curva_calibracao", "backtest.arena"}

num = {}


def achata(o, p):
    if p in PULAR:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            achata(v, f"{p}.{k}" if p else str(k))
    elif isinstance(o, list):
        if len(o) > 60:
            return
        for i, v in enumerate(o):
            achata(v, f"{p}.{i}")
    elif isinstance(o, (int, float, str, bool)) or o is None:
        if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
            return
        if isinstance(o, str) and len(o) > 900:
            o = o[:900]
        num[p] = o


for s in SECOES:
    if s in r:
        achata(r[s], s)

form = {}


def g(k):
    return num[k]


def deriv(k, f, texto):
    """f() pode falhar se a chave de origem não existir: aí o derivado fica ausente e vira placeholder no deck."""
    try:
        v = f()
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return
        num["deriv." + k] = v
        form["deriv." + k] = texto
    except (KeyError, ZeroDivisionError, IndexError, TypeError):
        pass


# externos (marcados [ext] no slide)
for k, v in ext.items():
    if k.startswith("_"):
        continue
    if isinstance(v, dict):
        for kk, vv in v.items():
            if kk == "fonte":
                form["ext." + k] = vv
            elif kk == "fontes" and isinstance(vv, dict):
                for kf, vf in vv.items():
                    form[f"ext.{k}.{kf}"] = vf
            elif isinstance(vv, (int, float, str)):
                num[f"ext.{k}.{kk}"] = vv

# ---------- derivados (todos de chaves do results.json; fórmula registrada) ----------
P = "churn.pesquisa."
deriv("saidas_loja_pct", lambda: g(P + "encerradas_jun_set_loja") / g(P + "encerradas_jun_set_total"), "loja ÷ total das saídas jun–set")
deriv("saidas_site_pct", lambda: g(P + "encerradas_jun_set_site") / g(P + "encerradas_jun_set_total"), "site ÷ total das saídas jun–set")
deriv("saidas_site_mes", lambda: g(P + "encerradas_jun_set_site") / 4, "saídas pelo site jun–set ÷ 4 meses")
deriv("saidas_icones_site", lambda: round(100 * num["deriv.saidas_site_pct"]), "100 × saídas pelo site ÷ total")
deriv("churn_por_100", lambda: 100 * g("base.churn_medio_2026"), "100 × churn médio mensal 2026")
deriv("churn_por_100_2025", lambda: 100 * g("base.churn_medio_2025"), "100 × churn médio mensal 2025")
deriv("reposicao_cac_mes_brl", lambda: g("roi_v2.dimensionamento.saidas_mes_2026") * g("mercado.cac"), "saídas/mês 2026 × CAC")
deriv("pct_voluntario_2026", lambda: g("churn.composicao_perdas_share.2026.voluntário"), "churn.composicao_perdas_share.2026.voluntário")
V1 = "threshold.valor_reter.P1_mix_brl"
for nome, rk in (("lo", "ext.recuperacao_a.lo"), ("hi", "ext.recuperacao_a.hi")):
    deriv(f"caminho_a.valor_onda_{nome}_brl",
          lambda rk=rk: 2 * num["deriv.saidas_site_mes"] * g(rk) * (g(V1) - g("threshold.cupom.custo_cupom_brl")),
          "2 meses × saídas do site/mês × recuperação [ext] × (valor de reter P1 − cupom R$ 35,91)")
deriv("caminho_a.valor_onda_mid_brl", lambda: (num["deriv.caminho_a.valor_onda_lo_brl"] + num["deriv.caminho_a.valor_onda_hi_brl"]) / 2, "meio da faixa de A")
deriv("b_sobre_a_x", lambda: g("roi_v2.ciclo.lucro_ciclo_brl") / num["deriv.caminho_a.valor_onda_mid_brl"], "lucro da onda B ÷ meio da faixa de A")
deriv("contato_icones_b", lambda: 100 - round(100 * g("politica_v2.carteira.resumo.holdout") / g("base.ativos_30_09")), "100 − holdout em % da base")
deriv("receita_por_retido_brl", lambda: g("roi_v2.ciclo.beneficio_incremental_brl") / g("roi_v2.ciclo.retidos_persistentes"), "benefício incremental ÷ retidos persistentes")
deriv("retidos_inteiros", lambda: round(g("roi_v2.ciclo.retidos_persistentes")), "retidos persistentes arredondado")
deriv("evitadas_inteiras", lambda: round(g("roi_v2.ciclo.saidas_evitadas_60d")), "saídas evitadas arredondado")
deriv("fora_total", lambda: g("politica_v2.carteira.resumo.n") - g("politica_v2.carteira.resumo.contatados"), "base − contatados")
deriv("quietos_universo", lambda: g("plano_s10.fila.quieto.n"), "plano_s10.fila.quieto.n")
deriv("teto_10sem_brl", lambda: g("roi_v2.orcamento.reservado_mes_brl") * 10 / 4.345, "reserva mensal × 10 semanas ÷ 4,345 semanas/mês")
deriv("pct_ia_no_custo", lambda: g("roi_v2.ia.total_brl") / g("roi_v2.ciclo.custo_caixa_total_brl"), "linha de IA ÷ custo de caixa da onda")
deriv("ativo_sem_contato_100", lambda: 100 * g("campanha.anual_ligado_ativo_desafio.p_c"), "100 × saída do controle (anual ativo)")
deriv("ativo_com_contato_100", lambda: 100 * g("campanha.anual_ligado_ativo_desafio.p_t"), "100 × saída com desafio (anual ativo)")
deriv("parado_sem_contato_100", lambda: 100 * g("campanha.anual_ligado_parado_qualquer.p_c"), "100 × saída do controle (anual parado)")
deriv("parado_com_contato_100", lambda: 100 * g("campanha.anual_ligado_parado_qualquer.p_t"), "100 × saída com qualquer mensagem (anual parado)")
deriv("mensal_sem_contato_100", lambda: 100 * g("campanha.mensal_desafio.p_c"), "100 × saída do controle (mensal)")
deriv("mensal_com_contato_100", lambda: 100 * g("campanha.mensal_desafio.p_t"), "100 × saída com desafio (mensal)")
deriv("auc_c_lgbm", lambda: g("validacao.metricas.lgbm.C.auc"), "validacao.metricas.lgbm.C.auc")
deriv("cupom_x_cobertura_custo", lambda: g("threshold.cupom.custo_falso_positivo_brl") / g("threshold.cobertura.custo_falso_positivo_brl"), "custo do FP no cupom ÷ na cobertura")
deriv("ingenua_perde_brl", lambda: -g("politica_v2.comparacao.carteira.ingenua_menos_so_estrato_brl"), "−(ingênua − só estrato)")
deriv("vies_pre_pp", lambda: g("backtest.calibracao_producao.antes.total.vies_pp"), "viés do Platt de treino (p.p.)")
def _n_testes():
    import subprocess, os, re as _re, sys as _sys
    env = dict(os.environ, PYTHONPATH=str(VTZ / "src"))
    out = subprocess.run([_sys.executable, "-m", "pytest", "--collect-only", "-q", str(VTZ / "tests")], capture_output=True, text=True, cwd=VTZ, env=env, timeout=300).stdout
    m = _re.search(r"(\d+) tests? collected", out)
    return int(m.group(1)) if m else None
deriv("n_testes", _n_testes, "pytest --collect-only em tests/ (contado no build)")
deriv("equipe_mes_brl", lambda: g("roi_v2.payback_projeto.premissas.revisao_humana_mes_brl") + g("roi_v2.payback_projeto.premissas.mlops_mes_brl"), "revisão humana + MLOps por mês (payback_projeto.premissas)")
def _n_vars_v2():
    import sys as _s; _s.path.insert(0, str(VTZ / "src"))
    try:
        from vitaliza import modelo as _m
        return len(_m.VARS_MODELO_V2)
    finally:  # não deixa o pacote do src no lugar do pacote do app (usado no prompt do fio)
        _s.path.remove(str(VTZ / "src"))
        for _k in [k for k in _s.modules if k == "vitaliza" or k.startswith("vitaliza.")]:
            del _s.modules[_k]
deriv("n_features", _n_vars_v2, "len(src/vitaliza/modelo.VARS_MODELO_V2): modelo de produção v2, sem lesão")
deriv("n_arquivos", lambda: len(r["qualidade"]["inventario"]), "len(qualidade.inventario)")
for nome, d in (("A", "A"), ("B", "B"), ("C", "C")):
    deriv(f"auc_{nome}", lambda d=d: g(f"validacao.metricas.lgbm.{d}.auc"), "")

# KPIs por nome (a ordem da lista pode mudar)
_KPI = [("uplift", "Uplift"), ("retencao", "Retenção"), ("payback_ciclo", "Payback do ciclo"), ("payback_projeto", "Payback do projeto"),
        ("custo_caixa", "Custo por retido incremental (caixa"), ("custo_fadiga", "Custo por retido incremental (com fadiga"), ("precisao", "Precisão"),
        ("resgate", "Resgate"), ("template", "Mensagens que caem no template"), ("orcamento", "Uso do orçamento")]
for k in r.get("roi_v2", {}).get("kpis", []):
    for slug, pref in _KPI:
        if k["kpi"].startswith(pref):
            for c in ("meta", "gatilho", "valor_esperado"):
                if k.get(c) is not None:
                    num[f"deriv.kpi.{slug}.{c}"] = k[c]; form[f"deriv.kpi.{slug}.{c}"] = f"roi_v2.kpis[{k['kpi']}].{c}"

# tornado: veredito por ponta (regra declarada)
sens = r.get("roi_v2", {}).get("sensibilidade", [])
base_lucro = r.get("roi_v2", {}).get("ciclo", {}).get("lucro_ciclo_brl")
tornado = []
for s in sens:
    def ver(v):
        if v <= 0:
            return "para"
        return "segue" if v >= 0.5 * base_lucro else "encolhe"
    tornado.append({**s, "ver_baixo": ver(s["lucro_baixo_brl"]), "ver_alto": ver(s["lucro_alto_brl"])})
form["series.tornado.veredito"] = "segue se lucro ≥ 50% do base; encolhe se 0 < lucro < 50%; para se ≤ 0"

# ---------- carteira (um ponto = um assinante) ----------
cart = pd.read_parquet(CACHE / "carteira_v2_30_09.parquet")
feat = pd.read_parquet(CACHE / "features_30_09.parquet", columns=["user_id", "tempo_casa_meses"])
cart = cart.merge(feat, on="user_id", how="left")
N = len(cart)
cod = lambda col, ordem: cart[col].map({v: i for i, v in enumerate(ordem)}).fillna(len(ordem)).astype(np.uint8).values
PERS = ["Rotina firme", "Perdendo o ritmo", "Treina em companhia", "Em pausa"]
ACAO = ["contatar", "holdout", "deixar quieto", "deixar ir", "não contatar"]
FILA = ["P1", "P2", "R", "deixar quieto"]
SEGS = sorted(cart["segmento_nome"].dropna().unique().tolist())
score = cart["p_churn"].fillna(-1).astype(np.float32).values
chegando = (cart["tempo_casa_meses"] <= 6).astype(np.uint8).values
e1 = cart["e1"].map({"E1-A": 1, "E1-B": 2}).fillna(0).astype(np.uint8).values
extra = cart["canal_extra"].map({"whatsapp": 1, "ligacao_cs": 2}).fillna(0).astype(np.uint8).values
campos = [cod("publico", ["P1", "P2", "R"]), cod("fila", FILA), cod("acao", ACAO), cod("persona", PERS),
          cod("plano", ["mensal", "anual"]), e1, cart["parado"].astype(np.uint8).values, chegando,
          cod("segmento_nome", SEGS), extra, cart["acima_t_cupom"].astype(np.uint8).values,
          cart["holdout"].astype(np.uint8).values]
CAMPOS = ["publico", "fila", "acao", "persona", "plano", "e1", "parado", "chegando", "segmento", "extra", "acima_t", "holdout"]
SEGS_ORD = SEGS
buf = score.tobytes() + b"".join(c.tobytes() for c in campos)
(AQUI / "carteira.bin").write_bytes(buf)

ids = cart["user_id"].tolist()
cli = r.get("clientes", {}).get("lista", [])
idx_cli = [ids.index(c["user_id"]) if c["user_id"] in ids else -1 for c in cli]

# grupos por persona/fase (cartões do Slide 2): contagem, risco médio previsto (onde há score), valor em risco = Σ p × valor de reter
cart["grupo"] = np.where(cart["persona"] == "Rotina firme",
                         np.where(cart["tempo_casa_meses"] <= 6, "Rotina firme · chegando", "Rotina firme · veterana"),
                         cart["persona"])
grupos = []
for nome, d in cart.groupby("grupo", sort=False):
    s = d[d["p_churn"].notna()]
    grupos.append({"grupo": nome, "n": int(len(d)), "pct": len(d) / N, "p_medio": float(s["p_churn"].mean()),
                   "valor_em_risco_brl": float((s["p_churn"] * s["valor_retencao_brl"]).sum()),
                   "quietos": int((d["fila"] == "deixar quieto").sum()), "sem_score": int(d["p_churn"].isna().sum())})
ordem_g = ["Perdendo o ritmo", "Rotina firme · chegando", "Rotina firme · veterana", "Treina em companhia", "Em pausa"]
grupos.sort(key=lambda x: ordem_g.index(x["grupo"]) if x["grupo"] in ordem_g else 9)
for gg in grupos:
    chave = {"Perdendo o ritmo": "perdendo", "Rotina firme · chegando": "chegando", "Rotina firme · veterana": "veterana",
             "Treina em companhia": "companhia", "Em pausa": "pausa"}.get(gg["grupo"])
    if chave:
        for k in ("n", "pct", "p_medio", "valor_em_risco_brl", "quietos", "sem_score"):
            num[f"deriv.grupo.{chave}.{k}"] = gg[k]
            form[f"deriv.grupo.{chave}.{k}"] = "carteira_v2_30_09 (+ tempo de casa de features_30_09): grupo = persona; Rotina firme dividida em ≤ 6 meses de casa"
s_all = cart[cart["p_churn"].notna()]
num["deriv.grupo.p_base"] = float(s_all["p_churn"].mean()); form["deriv.grupo.p_base"] = "média do score dos ativos com score"
num["deriv.grupo.perdendo_x"] = num["deriv.grupo.perdendo.p_medio"] / num["deriv.grupo.p_base"]; form["deriv.grupo.perdendo_x"] = "risco médio de Perdendo o ritmo ÷ risco médio da base"
num["deriv.n_rotina"] = int((cart["persona"] == "Rotina firme").sum())
num["deriv.n_sem_score"] = int(cart["p_churn"].isna().sum()); form["deriv.n_sem_score"] = "público R: sem score"

# ---------- Slide 2: segmentos do Plano (mesmos rótulos) ----------
# grupos = os 4 segmentos com mais R$ em risco + Perdendo o ritmo (maior risco) + Em pausa (silêncio) + demais
# x = risco médio previsto; y = R$ em risco por assinante com score (risco × valor de reter); área = pessoas
s_sc = cart[cart["p_churn"].notna()].copy(); s_sc["vr"] = s_sc["p_churn"] * s_sc["valor_retencao_brl"]
vr_seg = s_sc.groupby("segmento_nome")["vr"].sum().sort_values(ascending=False)
top = list(vr_seg.index[:4]) + [x for x in ("Perdendo o ritmo", "Em pausa") if x not in vr_seg.index[:4]]
cart["seg_s2"] = cart["segmento_nome"].where(cart["segmento_nome"].isin(top), "Demais segmentos")
s_sc["seg_s2"] = cart.loc[s_sc.index, "seg_s2"]
p_base = float(s_sc["p_churn"].mean()); vr_base = float(s_sc["vr"].mean())
segs = []
for nome in top + ["Demais segmentos"]:
    d = cart[cart["seg_s2"] == nome]; ss = s_sc[s_sc["seg_s2"] == nome]
    p_, vpp = float(ss["p_churn"].mean()), float(ss["vr"].mean())
    quad = ("Priorizar" if vpp >= vr_base else "Monitorar") if p_ >= p_base else ("Proteger" if vpp >= vr_base else "Manter")
    item = {"grupo": nome, "n": int(len(d)), "n_score": int(len(ss)), "p_medio": p_, "vr_total_brl": float(ss["vr"].sum()), "vr_por_pessoa_brl": vpp,
            "quadrante": quad, "quietos": int(((d["fila"] == "deixar quieto") & (d["acao"] == "deixar quieto")).sum()), "sem_score": int(d["p_churn"].isna().sum())}
    segs.append(item)
    slug = {"Demais segmentos": "demais"}.get(nome, nome.lower().replace(" ", "_").replace("ú", "u").replace("ó", "o"))
    for k, v in item.items():
        num[f"deriv.s2.{slug}.{k}"] = v; form[f"deriv.s2.{slug}.{k}"] = "carteira_v2_30_09: grupo = segmento_nome do Plano; quadrante = risco × R$ em risco por pessoa contra a média da base"
num["deriv.s2.p_base"] = p_base; num["deriv.s2.vr_base"] = vr_base
num["deriv.s2.perdendo_x"] = [x for x in segs if x["grupo"] == "Perdendo o ritmo"][0]["p_medio"] / p_base
form["deriv.s2.perdendo_x"] = "risco médio de Perdendo o ritmo ÷ risco médio da base"
cart["fase3"] = pd.cut(cart["tempo_casa_meses"], [-1, 6, 24, 1e9], labels=["Chegando", "Firmando", "Veterano"])
for fz, dd in cart[cart["p_churn"].notna()].groupby("fase3", observed=True):
    num[f"deriv.fase.{fz}.p_medio"] = float(dd["p_churn"].mean()); form[f"deriv.fase.{fz}.p_medio"] = "fase = tempo de casa (até 6 m, 6–24 m, 24 m ou mais), como no Plano"

# ---------- teste (dobra C, rotulada) ----------
ar = pd.read_parquet(CACHE / "arena_teste.parquet")
GRUPOS_SHAP = r.get("validacao", {}).get("shap_agrupado", {}).get("grupos", {})
var2g = {}
for gname, vs in GRUPOS_SHAP.items():
    for v in vs:
        var2g[v] = gname
GN = ["calendário", "comportamento", "texto", "pagamento"]
g1 = ar["fator1"].map(lambda v: GN.index(var2g.get(v, "comportamento")) if var2g.get(v, "comportamento") in GN else 1).astype(np.uint8).values
sh = (ar["shap1"] * np.where(ar["direcao1"].astype(str).str.startswith("reduz"), -1, 1)).astype(np.float32).values
tb = (ar["p_lgbm_recal"].astype(np.float32).values.tobytes() + ar["peso_ipw"].astype(np.float32).values.tobytes() + sh.tobytes()
      + ar["rotulo"].astype(np.uint8).values.tobytes() + ar["publico"].map({"P1": 0, "P2": 1}).astype(np.uint8).values.tobytes()
      + g1.tobytes())
(AQUI / "teste.bin").write_bytes(tb)
num["deriv.teste.n"] = int(len(ar)); num["deriv.teste.saidas"] = int(ar["rotulo"].sum())

# ---------- mensagem real do cliente-fio do cupom (mensagens v2) e o prompt dele (mesma função do app) ----------
def mensagem_fio():
    import sys
    fio = (r.get("clientes", {}).get("lista") or [{}])[0].get("user_id")
    arq = VTZ / (r.get("genai_v2", {}).get("arquivo") or "outputs/cache/mensagens_30_09_v2.parquet")
    if not fio or not arq.exists():
        return
    m = pd.read_parquet(arq)
    m = m[(m["user_id"] == fio) & (m["canal"] == "email")]
    if m.empty:
        return
    x = m.iloc[0]
    for k in ("user_id", "canal", "oferta", "tom", "assunto", "texto", "cta", "origem"):
        num[f"msg_fio.{k}"] = str(x[k]); form[f"msg_fio.{k}"] = f"{arq.name}: cliente-fio do cupom (clientes.lista[0]), versão principal"
    try:  # prompt montado com a mesma função do app (app/vitaliza/prompt.py)
        sys.path.insert(0, str(VTZ / "app"))
        from vitaliza import dados as AD, prompt as AP
        D = AD.carregar(); linha = D.cliente(fio)
        pr = AP.montar(linha, D, float(linha["p_churn"]), [], D.mensagens_do(fio))
        bl = pr["blocos"]
        num["msg_fio.prompt.segmento"] = str(bl["segmento"].get("segmento") or bl["segmento"]["persona"])
        num["msg_fio.prompt.persona"] = str(bl["segmento"]["persona"])
        num["msg_fio.prompt.fase"] = str(bl["segmento"].get("fase") or "")
        num["msg_fio.prompt.faixa_risco"] = str(bl["score"]["faixa_risco"])
        num["msg_fio.prompt.score"] = float(bl["score"]["score_60d"])
        num["msg_fio.prompt.percentil"] = float(bl["score"]["percentil_no_publico"] or 0)
        fc = bl["score"].get("fatores_comportamento") or bl["score"].get("fatores_comportamento_e_momento") or []
        num["msg_fio.prompt.fator"] = str(fc[0]["fator"]) if fc else "sem fator de comportamento no topo"
        num["msg_fio.prompt.oferta"] = str(bl["oferta"]["oferta"]); num["msg_fio.prompt.canal"] = str(bl["oferta"]["canal"])
        num["msg_fio.prompt.tom"] = str(pr["tom"])
        fts = bl["variaveis"] or {}
        for j, (k, v) in enumerate(list(fts.items())[:3]):
            num[f"msg_fio.prompt.var{j}"] = f"{k}: {v}"
        for k in [k for k in num if k.startswith("msg_fio.prompt")]:
            form[k] = "app/vitaliza/prompt.montar (o mesmo prompt do app, sobre app/data)"
    except Exception as e:  # sem app/data: só a mensagem
        print("prompt do fio indisponível:", e)


mensagem_fio()

# ---------- séries ----------
V = r.get("validacao", {})
roc = [x for x in V.get("roc", []) if x.get("modelo") == "lgbm"]
series = {
    "_versao": RES.stat().st_mtime,
    "carteira": {"n": N, "campos": CAMPOS, "personas": PERS, "acoes": ACAO, "filas": FILA, "segmentos": SEGS, "clientes_idx": idx_cli},
    "teste": {"n": int(len(ar)), "grupos": GN},
    "churn": [{"mes": x["mes"], "churn": x["churn"]} for x in r["churn"]["serie_mensal"]],
    "cupom_curva": r["threshold"]["cupom"]["curva"],
    "roc": roc,
    "trade_off": V.get("trade_off", [])[:400],
    "tornado": tornado,
    "payoff": r.get("payoff", {}).get("criterios", {}),
    "cronograma": r.get("experimentos_v2", {}).get("cronograma", []),
    "kpis": r.get("roi_v2", {}).get("kpis", []),
    "tabela_cortes": r["threshold"]["tabela_cortes"],
    "grupos": grupos,
    "segs_s2": segs,
    "segs_canon": r.get("segmentos", {}).get("quadrante_canonico", {}).get("lista", []),
    "vpp_carteira": r.get("segmentos", {}).get("quadrante_canonico", {}).get("criterio", {}).get("valor_por_pessoa_carteira_brl"),
    "seg_s2_nomes": top + ["Demais segmentos"],
    "clientes": cli,
    "erros_persona": r.get("backtest", {}).get("erros_persona", []),
    "cupom_dobras": V.get("cupom_dobras", {}).get("por_dobra", []),
}
import montar_dados_aulas  # vídeos-aula (ARQUITETURA §6)
montar_dados_aulas.montar(r, num, form, series, AQUI, VTZ, CACHE, cart)
(AQUI / "series.json").write_text(json.dumps(series, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
num["_formulas"] = form
num["_versao"] = {"results_mtime": RES.stat().st_mtime, "carteira_n": N}
(AQUI / "numeros.json").write_text(json.dumps(num, ensure_ascii=False, indent=0), encoding="utf-8")
print(f"numeros: {len(num)} chaves · carteira {N} · teste {len(ar)} · clientes {idx_cli} · desafiante {'desafiante.veredito' in num}")
