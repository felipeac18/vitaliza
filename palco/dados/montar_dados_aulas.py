"""Dados só dos vídeos-aula (ARQUITETURA §6), chamados no fim de montar_dados.py.
Derivadas novas (com fórmula em _formulas) e binários das cenas didáticas:
  campanha.bin   14.120 sorteados de 10/08: braço, estrato, saiu, desligou (src/vitaliza/campaign.base_campanha)
  teste_feat.bin 4 variáveis cruas do teste 01/08 (arena_teste) para sigmoide/árvore
  clusters.bin   PCA 2D das 8 medidas do k-means + rótulo por iteração (seed fixa)
  series.didaticos: sigmoide, arvore, floresta, boosting (modelos de ILUSTRAÇÃO ajustados aqui; nunca 'modelo de produção')
"""
import math
from pathlib import Path
import numpy as np
import pandas as pd


def _src(VTZ):
    import sys
    for k in [k for k in sys.modules if k == "vitaliza" or k.startswith("vitaliza.")]:
        del sys.modules[k]
    sys.path.insert(0, str(VTZ / "src"))


def _limpa_src(VTZ):
    import sys
    if str(VTZ / "src") in sys.path:
        sys.path.remove(str(VTZ / "src"))
    for k in [k for k in sys.modules if k == "vitaliza" or k.startswith("vitaliza.")]:
        del sys.modules[k]


def montar(r, num, form, series, AQUI, VTZ, CACHE, cart):
    g = lambda k: num[k]

    # ---- premissas do enunciado (premissas.json) -> premissas.<nome>.valor (+ faixa); Aula 0 (ARQUITETURA §13)
    import json as _json
    pj = _json.loads((VTZ / "premissas.json").read_text(encoding="utf-8")).get("premissas", {})
    def _ach(o, p, fonte):
        if isinstance(o, dict):
            for k2, v2 in o.items():
                _ach(v2, f"{p}.{k2}", fonte)
        elif isinstance(o, (int, float)) and not isinstance(o, bool) and not (isinstance(o, float) and (math.isnan(o) or math.isinf(o))):
            num[p] = o; form[p] = fonte
    for nome, spec in pj.items():
        if isinstance(spec, dict):
            _ach({k2: v2 for k2, v2 in spec.items() if k2 in ("valor", "faixa")}, "premissas." + nome, "premissas.json: " + str(spec.get("fonte", "")))

    def deriv(k, f, texto):
        try:
            v = f()
            if v is None or (isinstance(v, float) and math.isnan(v)):
                return
            num["deriv." + k] = v; form["deriv." + k] = texto
        except (KeyError, ZeroDivisionError, IndexError, TypeError, ValueError):
            pass

    deriv("crescimento_base", lambda: g("base.reconciliacao.2.ativos") / g("base.reconciliacao.0.ativos") - 1, "base.reconciliacao.2.ativos ÷ base.reconciliacao.0.ativos − 1 (jan/25 → set/26)")
    deriv("fracao_cs", lambda: g("premissas.teto_cs_mes.valor") / g("base.ativos_30_09"), "premissas.teto_cs_mes ÷ pagantes em 30/09")
    deriv("custo_teto_whatsapp", lambda: g("premissas.teto_whatsapp_mes.valor") * g("premissas.custo_whatsapp.valor"), "teto de WhatsApp × custo por mensagem")
    deriv("custo_teto_cs", lambda: g("premissas.teto_cs_mes.valor") * g("premissas.custo_cs.valor"), "teto de CS × custo por ligação")
    deriv("u_rel_desafio_mensal", lambda: -g("campanha.mensal_desafio.efeito") / g("campanha.mensal_desafio.p_c"), "−efeito do desafio no mensal ÷ saída do controle")
    deriv("n_estados_payoff", lambda: len(r["payoff"]["estados"]), "len(payoff.estados)")
    deriv("n_features_producao", lambda: len(r["backtest"]["features_modelo"]) - 1, "len(backtest.features_modelo) − 1 (lesão fora, decisão 107)")
    deriv("matriz_t_star_soma_brl", lambda: sum(g(f"threshold.matriz_confusao_t_star.{c}.brl_total") for c in ("vp", "fp", "fn", "vn")), "Σ threshold.matriz_confusao_t_star.{vp,fp,fn,vn}.brl_total")
    deriv("dias_campanha", lambda: (pd.Timestamp(r["campanha"]["janela_fim"]) - pd.Timestamp(r["campanha"]["janela_inicio"])).days, "campanha.janela_fim − janela_inicio (dias)")
    cli = r.get("clientes", {}).get("lista", [])
    def shap_var(i, var):
        for x in cli[i]["top3_shap"]:
            if x["variavel"] == var:
                return x["valor"]
    deriv("c1.dias_ate_evento", lambda: shap_var(0, "dias_ate_evento"), "clientes.lista[0].top3_shap, variável dias_ate_evento (pelo nome)")
    deriv("c3.treinos_3m", lambda: shap_var(2, "treinos_3m"), "clientes.lista[2].top3_shap, variável treinos_3m (pelo nome)")
    for i, nome in ((0, "c1"), (1, "c2"), (2, "c3")):
        if i < len(cli):
            linha = cart[cart["user_id"] == cli[i]["user_id"]]
            for col in ("ganho_cupom_extra_brl", "ganho_desafio_brl", "custo_brl"):
                if len(linha) and col in linha:
                    num[f"deriv.{nome}.{col}"] = float(linha[col].iloc[0]); form[f"deriv.{nome}.{col}"] = f"carteira_v2_30_09.{col} do cliente {cli[i]['user_id']}"

    # ---- teste_feat.bin + modelos didáticos (ilustração)
    ar = pd.read_parquet(CACHE / "arena_teste.parquet")
    feats = ["dias_ativos_mes", "tempo_casa_meses", "dias_ate_renovacao", "tendencia"]
    X = ar[feats].fillna(0).astype(np.float32).values; y = ar["rotulo"].astype(int).values; w = ar["peso_ipw"].astype(float).values
    (AQUI / "teste_feat.bin").write_bytes(X.T.copy().tobytes())
    did = {"aviso": "ilustração com poucas variáveis; não é o modelo de produção", "vars": feats}
    try:
        from sklearn.linear_model import LogisticRegression
        from sklearn.tree import DecisionTreeClassifier
        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
        x1 = ar[["dias_ativos_mes"]].fillna(0).values
        lr = LogisticRegression().fit(x1, y, sample_weight=w)
        did["sigmoide"] = {"var": "dias_ativos_mes", "coef": float(lr.coef_[0][0]), "intercepto": float(lr.intercept_[0])}
        t = DecisionTreeClassifier(max_depth=3, min_samples_leaf=200, random_state=0).fit(X, y, sample_weight=w)
        tr = t.tree_
        nos = [{"var": feats[tr.feature[k]] if tr.feature[k] >= 0 else None, "lim": float(tr.threshold[k]), "esq": int(tr.children_left[k]), "dir": int(tr.children_right[k]),
                "taxa": float(tr.value[k][0][1] / tr.value[k][0].sum()), "n": int(tr.n_node_samples[k])} for k in range(tr.node_count)]
        did["arvore"] = {"nos": nos}
        folhas = [n["taxa"] for n in nos if n["var"] is None]
        num["deriv.arvore.raiz.variavel"] = nos[0]["var"]; num["deriv.arvore.raiz.pergunta"] = f"{nos[0]['var']} ≤ {nos[0]['lim']:.1f}".replace(".", ",")
        num["deriv.arvore.folha_min.taxa"] = min(folhas); num["deriv.arvore.folha_max.taxa"] = max(folhas)
        for k in ("raiz.variavel", "raiz.pergunta", "folha_min.taxa", "folha_max.taxa"):
            form["deriv.arvore." + k] = "árvore didática (sklearn, prof. 3, mín. 200 por folha, peso IPW) sobre 4 variáveis do teste 01/08"
        rf = RandomForestClassifier(n_estimators=30, max_depth=3, min_samples_leaf=100, random_state=0).fit(X, y, sample_weight=w)
        c1 = cli[0]["user_id"] if cli else None
        if c1 and (ar["user_id"] == c1).any():
            xc = X[(ar["user_id"] == c1).values][:1]
        else:
            feat = pd.read_parquet(CACHE / "features_30_09.parquet")
            xc = feat.loc[feat["user_id"] == c1, feats].fillna(0).values[:1] if c1 else X[:1]
        did["floresta"] = {"c1_notas": [float(e.predict_proba(xc)[0][1]) for e in rf.estimators_]}
        gb = GradientBoostingClassifier(n_estimators=60, max_depth=2, learning_rate=0.1, random_state=0).fit(x1, y, sample_weight=w)
        grade = np.linspace(0, 20, 41).reshape(-1, 1)
        did["boosting"] = {"var": "dias_ativos_mes", "grade": grade.ravel().tolist(),
                           "etapas": [[float(v) for v in p[:, 1]] for k, p in enumerate(gb.staged_predict_proba(grade)) if k in (0, 1, 2, 4, 9, 19, 39, 59)],
                           "k": [1, 2, 3, 5, 10, 20, 40, 60]}
    except Exception as e:
        print("didáticos indisponíveis:", e)
    series["didaticos"] = did
    # comparações da campanha com p e p de Holm (cena sorteio, 3.1)
    series["holm"] = sorted([{"nome": k, "efeito": v.get("efeito"), "p": v.get("p"), "p_holm": v.get("p_holm")} for k, v in r.get("campanha", {}).items()
                             if isinstance(v, dict) and v.get("p_holm") is not None and v.get("p") is not None], key=lambda x: x["p"])
    # payoff completo (4 cortes × N cenários) para a cena payoff (3.4)
    pm = r.get("payoff", {}).get("matriz", [])
    cortes = sorted({x["corte"] for x in pm}); estados = list(dict.fromkeys(x["estado"] for x in pm))
    series["payoff_matriz"] = {"cortes": cortes, "estados": estados,
                               "v": [[next(x["payoff_brl"] for x in pm if x["corte"] == c and x["estado"] == e) for e in estados] for c in cortes]}

    # ---- clusters.bin: PCA 2D das 8 medidas + rótulo por iteração do k-means
    try:
        from sklearn.cluster import KMeans
        from sklearn.decomposition import PCA
        vars8 = r["clusters"]["variaveis"]; logv = set(r["clusters"].get("log1p", []))
        f = pd.read_parquet(CACHE / "features_30_09.parquet")
        f = f.set_index("user_id").reindex(cart["user_id"])
        M = np.column_stack([np.log1p(f[v].fillna(0).clip(lower=0)) if v in logv else f[v].fillna(f[v].median()) for v in vars8]).astype(float)
        M = (M - M.mean(0)) / (M.std(0) + 1e-9)
        xy = PCA(n_components=2, random_state=0).fit_transform(M).astype(np.float32)
        rot = []
        rng = np.random.RandomState(7); ini = M[rng.choice(len(M), 5, replace=False)]
        for it in (1, 2, 3, 4):
            km = KMeans(n_clusters=5, init=ini, n_init=1, max_iter=it, random_state=0).fit(M)
            rot.append(km.labels_.astype(np.uint8))
        (AQUI / "clusters.bin").write_bytes(xy.T.copy().tobytes() + b"".join(x.tobytes() for x in rot))
        series["clusters_bin"] = {"n": int(len(M)), "iteracoes": 4, "k": 5, "vars": vars8}
    except Exception as e:
        print("clusters indisponível:", e)

    # ---- campanha.bin: braço, estrato, saiu, desligou (cálculo do src, só leitura)
    try:
        _src(VTZ)
        from vitaliza import campaign
        d = campaign.base_campanha()
        bra = ["controle", "desafio", "cupom", "conteudo"]
        est = np.where(d["plano"].eq("mensal"), 0, np.where(~d["renovacao_ligada"], 3, np.where(d["uso"].eq("parado"), 2, 1)))
        b = (d["grupo"].map({k: i for i, k in enumerate(bra)}).fillna(0).astype(np.uint8).values.tobytes() + est.astype(np.uint8).tobytes()
             + d["saiu"].astype(np.uint8).values.tobytes() + d["desligou"].astype(np.uint8).values.tobytes())
        (AQUI / "campanha.bin").write_bytes(b)
        series["campanha_bin"] = {"n": int(len(d)), "bracos": bra, "estratos": ["mensal", "anual ligado ativo", "anual ligado parado", "renovação desligada"]}
    except Exception as e:
        print("campanha indisponível:", e)
    finally:
        _limpa_src(VTZ)
