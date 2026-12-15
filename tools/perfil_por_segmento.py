"""Quem são as pessoas de cada segmento (perfil × modo de uso), antes de qualquer leitura de risco.

Cruza os segmentos em uso na S10 (segmentação v3 do notebook 16: 11 segmentos dentro das 4 personas, carteira de 30/09)
com o perfil do notebook 22 (idade, sexo, UF, canal de aquisição, relógio, nível e objetivo declarados) e com o modo de
uso (features de 30/09). Grava `outputs/results/perfil_segmentos.json` e a seção `perfil_segmentos` no
`outputs/results.json` (só essa seção; o resto do arquivo não é tocado).

Regras (Board Deck, slide 2, e Plano executivo):
- Datas de nascimento-padrão (1900-01-01 e 2031-05-12) e vazias = idade ausente.
- Contas de teste (canal "interno", as mesmas 60 do domínio @vitaliza) fora; a conferência é gravada.
- Só é "diferença real" o que passa nos dois testes: tamanho (≥ 5 p.p. numa proporção; ≥ 3 anos na idade mediana;
  ≥ 25% numa mediana de uso) e acaso (p < 0,001 contra o resto da carteira; z de duas proporções ou Mann-Whitney).
  Se nada passa, o segmento é descrito como "perfil igual ao da base" e só pelo comportamento.
- Idade e gênero descrevem; nunca são gatilho de ação (LGPD). A frase vai junto em `nota_lgpd`.

Uso: PYTHONPATH=src python tools/perfil_por_segmento.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from vitaliza import io  # noqa: E402

CACHE = REPO / "outputs" / "cache"
PADRAO = pd.to_datetime(["1900-01-01", "2031-05-12"])
REF_IDADE = pd.Timestamp("2026-09-30")
P_MAX, PP_MIN, ANOS_MIN, REL_MIN = 0.001, 0.05, 3.0, 0.25

ROT = {  # rótulos legíveis (texto, não número)
    "sexo": {"F": "mulheres", "M": "homens"},
    "canal_aquisicao": {"organico": "orgânico", "influenciador": "influenciador", "meta_ads": "anúncio no Meta",
                        "indicacao": "indicação", "google_ads": "anúncio no Google", "parceria_corporativa": "parceria corporativa"},
    "relogio": {"com": "com relógio conectado", "garmin": "Garmin", "apple_watch": "Apple Watch"},
    "nivel": {"iniciante": "iniciante", "intermediario": "intermediário", "avancado": "avançado"},
    "objetivo": {"saude": "saúde", "bem_estar": "bem-estar", "estetica": "estética", "desempenho": "desempenho",
                 "social": "social", "evento": "prova marcada"},
    "plano": {"anual": "plano anual", "mensal": "plano mensal"},
}


def carregar() -> pd.DataFrame:
    c = pd.read_parquet(CACHE / "carteira_v2_30_09.parquet")[["user_id", "plano", "persona", "segmento", "segmento_nome", "publico", "parado"]]
    c["segmento"] = c["segmento"].astype(str)
    f = pd.read_parquet(CACHE / "features_30_09.parquet")[["user_id", "dias_ativos_mes", "minutos_mes", "treinos_3m", "pct_ar_livre",
                                                            "treinos_companhia_3m", "sessoes_app_mes", "conexoes", "tempo_casa_meses"]]
    s = pd.read_parquet(CACHE / "segmentos_0930.parquet")[["user_id", "corrida_km_semana", "corrida_longao_km"]]
    u = io.usuarios()[["user_id", "data_nascimento", "sexo", "uf", "canal_aquisicao", "relogio_conectado", "interno"]]
    b = c.merge(f, on="user_id", how="left").merge(s, on="user_id", how="left").merge(u, on="user_id", how="left")
    valida = b["data_nascimento"].notna() & ~b["data_nascimento"].isin(PADRAO)
    b["idade"] = np.where(valida, (REF_IDADE - b["data_nascimento"]).dt.days / 365.25, np.nan)
    b["idade_padrao"] = b["data_nascimento"].isin(PADRAO)
    # onboarding (texto livre): nível e objetivo pelo extrator por regras do projeto (o mesmo do notebook 22)
    from vitaliza import extracao as X
    ob = io.tabela("onboarding").drop_duplicates("user_id", keep="last")
    ob = ob[ob["user_id"].isin(b["user_id"])]
    ob = pd.concat([ob.reset_index(drop=True), X.extrair_regex_df(ob).reset_index(drop=True)], axis=1)
    b = b.merge(ob[["user_id", "nivel", "regex_objetivo_categoria"]], on="user_id", how="left")
    b["objetivo"] = b["regex_objetivo_categoria"].where(~b["regex_objetivo_categoria"].isin(["vazio"]), np.nan)
    b["com_relogio"] = b["relogio_conectado"].isin(["garmin", "apple_watch"])
    return b


def _z(k1, n1, k2, n2) -> float:
    if min(n1, n2) == 0:
        return 1.0
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    return float(2 * stats.norm.sf(abs((k1 / n1 - k2 / n2) / se)))


def proporcoes(g: pd.DataFrame, resto: pd.DataFrame, col: str, valores) -> list[dict]:
    """Proporção de cada valor no segmento × no resto (só quem tem o campo preenchido)."""
    out = []
    a, r = g[col].dropna(), resto[col].dropna()
    for v in valores:
        k1, n1, k2, n2 = int((a == v).sum()), len(a), int((r == v).sum()), len(r)
        if n1 == 0:
            continue
        p1, p2 = k1 / n1, k2 / max(n2, 1)
        pv = _z(k1, n1, k2, n2)
        out.append({"campo": col, "valor": str(v), "pct": p1, "pct_resto": p2, "dif_pp": p1 - p2, "n_validos": n1, "p_valor": pv,
                    "real": bool(abs(p1 - p2) >= PP_MIN and pv < P_MAX)})
    return out


def mediana(g, resto, col, rel=True, minimo=None):
    a, r = g[col].dropna(), resto[col].dropna()
    if len(a) < 5:
        return None
    ma, mr = float(a.median()), float(r.median())
    pv = float(stats.mannwhitneyu(a, r).pvalue)
    tam = abs(ma - mr) >= (minimo if minimo is not None else REL_MIN * max(abs(mr), 1e-9))
    return {"campo": col, "mediana": ma, "mediana_resto": mr, "dif": ma - mr, "n_validos": int(len(a)), "p_valor": pv, "real": bool(tam and pv < P_MAX)}


def frase_valor(d: dict) -> str:
    c, v = d["campo"], d["valor"]
    pct = f"{d['pct'] * 100:.0f}%".replace(".", ",")
    ref = f"{d['pct_resto'] * 100:.0f}%"
    if c == "sexo":
        return f"{pct} {ROT['sexo'].get(v, v)} ({ref} no resto)"
    if c == "plano":
        return f"{pct} no {ROT['plano'][v]} ({ref} no resto)"
    if c == "com_relogio":
        return f"{pct} com relógio conectado ({ref} no resto)"
    if c == "canal_aquisicao":
        return f"{pct} chegaram por {ROT['canal_aquisicao'].get(v, v)} ({ref} no resto)"
    if c == "nivel":
        return f"{pct} se declaram {ROT['nivel'].get(v, v)}s ({ref} no resto)"
    if c == "objetivo":
        return f"{pct} citam {ROT['objetivo'].get(v, v)} como objetivo ({ref} no resto)"
    if c == "uf":
        return f"{pct} em {v} ({ref} no resto)"
    return f"{v}: {pct}"


USO = [  # (coluna, rótulo, unidade, casas)
    ("dias_ativos_mes", "dias ativos no mês", "", 0), ("minutos_mes", "minutos de treino no mês", "", 0),
    ("treinos_3m", "treinos em 3 meses", "", 0), ("pct_ar_livre", "dos treinos ao ar livre", "%", 0),
    ("treinos_companhia_3m", "treinos em companhia em 3 meses", "", 0), ("sessoes_app_mes", "sessões no app no mês", "", 0),
    ("conexoes", "amigos conectados", "", 0), ("tempo_casa_meses", "meses de casa", "", 0),
]


def descrever(g: pd.DataFrame, resto: pd.DataFrame) -> dict:
    perfil = []
    perfil += proporcoes(g, resto, "sexo", ["F", "M"])
    perfil += proporcoes(g, resto, "plano", ["anual"])
    perfil += proporcoes(g, resto, "com_relogio", [True])
    perfil += proporcoes(g, resto, "canal_aquisicao", list(ROT["canal_aquisicao"]))
    perfil += proporcoes(g, resto, "nivel", list(ROT["nivel"]))
    perfil += proporcoes(g, resto, "objetivo", list(ROT["objetivo"]))
    perfil += proporcoes(g, resto, "uf", ["SP"])
    idade = mediana(g, resto, "idade", minimo=ANOS_MIN)
    uso = {col: mediana(g, resto, col) for col, *_ in USO}
    reais = sorted([d for d in perfil if d["real"]], key=lambda d: -abs(d["dif_pp"]))
    return {"perfil": perfil, "idade": idade, "uso": uso, "reais": reais}


def resumo(g: pd.DataFrame, r: dict, nome: str) -> dict:
    sx = g["sexo"].dropna()
    ida = r["idade"]
    out = {
        "nome": nome, "n": int(len(g)),
        "idade_mediana": ida["mediana"] if ida else None, "idade_n_validos": ida["n_validos"] if ida else 0,
        "idade_dif_anos": ida["dif"] if ida else None, "idade_real": bool(ida and ida["real"]),
        "pct_mulheres": float((sx == "F").mean()) if len(sx) else None, "sexo_n_validos": int(len(sx)),
        "pct_anual": float((g["plano"] == "anual").mean()), "pct_relogio": float(g["com_relogio"].mean()),
        "pct_sp": float((g["uf"] == "SP").mean()),
        "canal_top": ROT["canal_aquisicao"].get(g["canal_aquisicao"].mode().iat[0], ""),
        "canal_top_pct": float(g["canal_aquisicao"].value_counts(normalize=True).iat[0]),
        "objetivo_top": ROT["objetivo"].get(g["objetivo"].dropna().mode().iat[0], "") if g["objetivo"].notna().any() else "",
        "objetivo_top_pct": float(g["objetivo"].dropna().value_counts(normalize=True).iat[0]) if g["objetivo"].notna().any() else None,
        "objetivo_n_validos": int(g["objetivo"].notna().sum()),
        "uso": {c: (r["uso"][c]["mediana"] if r["uso"][c] else None) for c, *_ in USO},
        "uso_real": {c: bool(r["uso"][c] and r["uso"][c]["real"]) for c, *_ in USO},
        "n_diferencas_reais_perfil": len(r["reais"]) + (1 if ida and ida["real"] else 0),
        "demografia_igual_a_base": not (bool(ida and ida["real"]) or any(d["real"] for d in r["perfil"] if d["campo"] in ("sexo", "uf"))),
        "diferencas_reais": [frase_valor(d) for d in r["reais"][:3]]
                            + ([f"idade mediana de {ida['mediana']:.0f} anos ({ida['mediana_resto']:.0f} no resto)"] if ida and ida["real"] else []),
    }
    return out


def fmt_uso(col, v, un):
    if v is None:
        return "—"
    return f"{v * 100:.0f}%" if un == "%" else f"{v:.0f}".replace(".", ",")


def frase(seg: dict, base_uso: dict) -> str:
    """Frase 'quem é' (perfil + modo de uso), com o número; o risco não entra aqui."""
    partes = []
    if seg["n_diferencas_reais_perfil"] == 0:
        partes.append("perfil igual ao da base (idade, sexo, região, canal, relógio, nível e objetivo sem diferença real)")
    else:
        partes.append("; ".join(seg["diferencas_reais"][:2]))
    uso = []
    for col, rot, un, _ in USO:
        if seg["uso_real"][col]:
            uso.append(f"{fmt_uso(col, seg['uso'][col], un)} {rot} (base {fmt_uso(col, base_uso[col], un)})")
    if uso:
        partes.append("uso: " + "; ".join(uso[:2]))
    return ". ".join(p[0].upper() + p[1:] for p in partes) + "."


# Modo de uso que DEFINE o segmento (regra da segmentação v3, nb 16; texto, não número) e a métrica de uso que o mostra
MODO = {
    "estudio": ("aula guiada em casa", "pct_ar_livre"),
    "corrida_10k": ("longão de 8 a 16 km", "minutos_mes"),
    "caminhada": ("caminhada regular", "minutos_mes"),
    "pedal": ("pedal ao ar livre", "minutos_mes"),
    "corrida_5k": ("corridas até 8 km", "sessoes_app_mes"),
    "corrida_longa": ("longão acima de 16 km", "minutos_mes"),
    "forca": ("força em vídeo", "treinos_3m"),
    "corrida_prova": ("treina para uma prova", "dias_ativos_mes"),
    "companhia": ("treina em grupo", "treinos_companhia_3m"),
    "perdendo": ("caiu no último mês", "dias_ativos_mes"),
    "pausa": ("quase sem treino", "dias_ativos_mes"),
}
CURTO = {"dias_ativos_mes": "dias ativos/mês", "minutos_mes": "min/mês", "treinos_3m": "treinos em 3 meses", "pct_ar_livre": "ao ar livre",
         "treinos_companhia_3m": "em grupo em 3 meses", "sessoes_app_mes": "sessões/mês no app", "conexoes": "amigos conectados", "tempo_casa_meses": "meses de casa"}


def curto_quem(seg_reais: list[dict]) -> str:
    """A diferença real mais forte entre as que SOBRAM no grupo (o que o grupo tem a mais), em poucas palavras."""
    pos = [d for d in seg_reais if d["dif_pp"] > 0] or seg_reais
    if not pos:
        return "perfil igual ao da base"
    d = dict(pos[0])
    if d["campo"] == "plano" and d["dif_pp"] < 0:          # menos anual = mais mensal: descreve pelo que sobra
        d.update(valor="mensal", pct=1 - d["pct"], pct_resto=1 - d["pct_resto"], dif_pp=-d["dif_pp"])
    c, v, pct, ref = d["campo"], d["valor"], f"{d['pct'] * 100:.0f}%", f"{d['pct_resto'] * 100:.0f}%"
    txt = {"sexo": f"{pct} {ROT['sexo'].get(v, v)}", "plano": f"{pct} no plano {v}", "com_relogio": f"{pct} com relógio",
           "canal_aquisicao": f"{pct} por {ROT['canal_aquisicao'].get(v, v)}", "nivel": f"{pct} {ROT['nivel'].get(v, v)}s",
           "objetivo": f"{pct} citam {ROT['objetivo'].get(v, v)}", "uf": f"{pct} em {v}"}[c]
    return f"{txt} · resto {ref}"


def curto_uso(sid: str, seg: dict, base_uso: dict) -> str:
    modo, col = MODO[sid]
    v, b = seg["uso"][col], base_uso[col]
    f = (lambda x: f"{x * 100:.0f}%") if col == "pct_ar_livre" else (lambda x: f"{x:.0f}")
    return f"{f(v)} {CURTO[col]} · base {f(b)}"


def main():
    b = carregar()
    internos_na_coorte = int(b["interno"].fillna(False).sum())
    b = b[~b["interno"].fillna(False)]
    base_uso = {c: float(b[c].median()) for c, *_ in USO}
    out = {
        "fonte": "tools/perfil_por_segmento.py · carteira_v2_30_09 (segmento v3, nb 16) × usuarios.csv × onboarding (regex, nb 22) × features_30_09",
        "coorte": {"n": int(len(b)), "contas_teste_na_coorte": internos_na_coorte,
                   "contas_teste_regra": "canal 'interno' = domínio @vitaliza (60 contas na base); nenhuma está entre os pagantes de 30/09",
                   "idade_ausente": int(b["idade"].isna().sum()), "idade_padrao_na_coorte": int(b["idade_padrao"].sum()),
                   "idade_vazia_na_coorte": int(b["data_nascimento"].isna().sum())},
        "criterio": {"p_max": P_MAX, "dif_min_pp": PP_MIN, "dif_min_idade_anos": ANOS_MIN, "dif_min_uso_relativa": REL_MIN,
                     "texto": "diferença real = tamanho (≥ 5 p.p.; ≥ 3 anos na idade; ≥ 25% numa mediana de uso) e p < 0,001 contra o resto da carteira"},
        "nota_lgpd": "Idade e gênero descrevem quem é o grupo; nunca são gatilho de ação, oferta ou valor (LGPD).",
        "base": {"idade_mediana": float(b["idade"].median()), "pct_mulheres": float((b["sexo"].dropna() == "F").mean()),
                 "pct_anual": float((b["plano"] == "anual").mean()), "pct_relogio": float(b["com_relogio"].mean()),
                 "pct_sp": float((b["uf"] == "SP").mean()), "uso": base_uso},
        "por_segmento": {}, "por_persona": {},
    }
    for sid, g in b.groupby("segmento", observed=True):
        r = descrever(g, b[b["segmento"] != sid])
        seg = resumo(g, r, str(g["segmento_nome"].iat[0]))
        seg["persona"] = str(g["persona"].mode().iat[0])
        seg["frase"] = frase(seg, base_uso)
        seg["quem_curto"] = curto_quem(r["reais"])
        seg["uso_curto"] = curto_uso(sid, seg, base_uso)
        seg["modo"] = MODO[sid][0]
        out["por_segmento"][sid] = seg
    for pid, g in b.groupby("persona"):
        r = descrever(g, b[b["persona"] != pid])
        pe = resumo(g, r, pid)
        pe["frase"] = frase(pe, base_uso)
        pe["segmentos"] = sorted(g["segmento"].unique().tolist())
        out["por_persona"][pid] = pe
    sem = [s for s, v in out["por_segmento"].items() if v["n_diferencas_reais_perfil"] == 0]
    out["segmentos_sem_diferenca_de_perfil"] = sem
    dem = [s for s, v in out["por_segmento"].items() if v["demografia_igual_a_base"]]
    out["n_segmentos_demografia_igual"] = len(dem)
    out["n_segmentos"] = len(out["por_segmento"])
    ids = [v["idade_mediana"] for v in out["por_segmento"].values()]
    mul = [v["pct_mulheres"] for v in out["por_segmento"].values()]
    out["faixa_entre_segmentos"] = {"idade_mediana_min": min(ids), "idade_mediana_max": max(ids), "pct_mulheres_min": min(mul), "pct_mulheres_max": max(mul)}
    out["leitura"] = (f"Idade, sexo e região não separam os grupos: {len(dem)} de {len(out['por_segmento'])} segmentos são iguais à base nesses três "
                      f"(idade mediana de {min(ids):.0f} a {max(ids):.0f} anos; {min(mul)*100:.0f}% a {max(mul)*100:.0f}% de mulheres). "
                      "O que separa é o modo de uso e o que a pessoa declarou: modalidade, frequência, nível, objetivo, companhia e plano.")
    res = REPO / "outputs" / "results"
    (res / "perfil_segmentos.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=float), encoding="utf-8")
    rj = REPO / "outputs" / "results.json"
    R = json.loads(rj.read_text(encoding="utf-8"))
    R["perfil_segmentos"] = json.loads((res / "perfil_segmentos.json").read_text(encoding="utf-8"))
    rj.write_text(json.dumps(dict(sorted(R.items())), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"coorte {out['coorte']} · sem diferença de perfil: {sem}")
    for s, v in out["por_segmento"].items():
        print(f"{s:14s} n={v['n']:5d} idade={v['idade_mediana']:.0f} F={v['pct_mulheres']:.0%} anual={v['pct_anual']:.0%} | {v['frase']}")
    for s, v in out["por_persona"].items():
        print(f"[{s}] n={v['n']} | {v['frase']}")


if __name__ == "__main__":
    main()
