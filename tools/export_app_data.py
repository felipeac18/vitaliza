"""Exporta para `app/data/` tudo o que o app v2 precisa, sem número digitado: o app só lê o que este script grava.

Fontes (somente leitura): `outputs/results.json` (contrato `docs/contrato_numeros_s10.md`), `outputs/cache/*.parquet`,
`premissas.json`, `Marca Vitaliza/` e as fontes TTF do motor de decks.

Saídas em `app/data/`:
- `results_app.json`   recorte do results.json (seções v2: politica_v2, threshold, validacao, clientes, roi_v2, genai...)
- `grade_cortes.json`  grade do slider da aba "O corte": a cada 0,01 de score, precisão, recall, matriz de confusão
                       (pessoas e R$) e lucro; calculada da dobra de 31/07 com as mesmas funções do notebook 17
- `carteira_app.parquet`  1 linha por assinante: decisão da política v2 + variáveis legíveis + matriz do modelo (m_x_*)
- `lgbm.txt`, `modelo_app.json`  modelo de produção em forma leve (árvores + Platt) para o score ao vivo
- `mensagens.parquet`  mensagens pré-geradas (mantém o arquivo atual; `--space` baixa a versão publicada no Space)
- `fontes.css`, logos, `manifesto.json`
Também copia `llm.py` e `mensagens.py` de `src/vitaliza/` para `app/vitaliza/` (geração ao vivo usa o núcleo do repo).

Uso: python tools/export_app_data.py            (idempotente; rodar de novo após regravar o results.json)
     python tools/export_app_data.py --space    (baixa mensagens.parquet do Space FelipeCordeiro/vitaliza-mod2-mba)
"""
import base64
import hashlib
import io
import json
import pickle
import shutil
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
APP = REPO / "app"
OUT = APP / "data"
CACHE = REPO / "outputs" / "cache"
MARCA = REPO.parent / "Marca Vitaliza"
FONTES = REPO / "reports" / "s10" / "decks" / "deck_engine" / "fonts"
SPACE = "FelipeCordeiro/vitaliza-mod2-mba"
sys.path.insert(0, str(REPO / "src"))  # pacote `vitaliza` do repo (politica_v2, modelo, mensagens)

# seções do results.json que o app usa (cada chave pode ser recortada: ("secao", {"campo", ...}) ou inteira)
SECOES = {
    "base": None, "politica_v2": None, "threshold": None, "payoff": None, "experimentos_v2": None, "validacao": None,
    "clientes": None, "desafiante": {"veredito", "metricas", "lucro"}, "roi_v2": None,
    "genai": {"modelo", "guardrails", "juiz", "custo", "pregeracao", "exemplos_reais", "versao_prompt", "contrafactuais"}, "genai_v2": None,
    "segmentos": {"por_id", "lista", "tempo_de_casa", "nao_perturbe_total", "contatados_total"},
    "plano_s10": {"segmentos"}, "backtest": {"calibracao_producao", "features_modelo"},
}
DROP = {"roi_v2": {"carteira_agregada", "figuras", "fluxo_caixa"}, "validacao": {"figuras"}}

COLS_CART = [  # decisão da política v2
    "user_id", "publico", "plano", "canal_cobranca", "persona", "p_churn", "percentil_publico", "parado", "holdout", "camada",
    "acao", "oferta", "canal", "canal_extra", "e1", "e2", "e3", "e4", "rank_score", "motivo", "valor_retencao_brl",
    "ganho_desafio_brl", "ganho_cupom_extra_brl", "ganho_esperado_brl", "custo_brl", "fila", "acima_t_cupom", "briefing",
    "segmento", "segmento_nome"]
COLS_FEAT = [  # variáveis do cliente (legíveis) e matriz do modelo para o score ao vivo
    "assinatura_id", "dias_ate_renovacao", "tempo_casa_meses", "dias_ativos_mes", "tendencia", "dias_ult_mes_taxa",
    "minutos_mes", "treinos_3m", "pct_ar_livre", "pct_companhia", "treinos_companhia_3m", "sessoes_app_mes", "conexoes",
    "posts_3m", "relogio", "meses_assinante_3m", "recusas_pagto_90d", "desligou_antes", "evento_futuro", "dias_ate_evento",
    "evento_passou_90d", "lesao_posts_90d", "zero_treino_2m", "hm_pct_parque"]


def log(*a):
    print(*a, flush=True)


def _recortar(nome, sec):
    campos, drop = SECOES.get(nome), DROP.get(nome, set())
    return {k: v for k, v in sec.items() if (campos is None or k in campos) and k not in drop}


def exportar_results():
    R = json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))
    app = {n: _recortar(n, R[n]) for n in SECOES if n in R}
    (OUT / "results_app.json").write_text(json.dumps(app, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shutil.copy(REPO / "premissas.json", OUT / "premissas.json")
    log(f"  results_app.json: {len(app)} seções, {(OUT / 'results_app.json').stat().st_size / 1e3:.0f} KB")
    return R


def exportar_carteira(R):
    """Decisão v2 + SHAP/variáveis + segmento/fase por assinante (as colunas viram a ficha do cliente)."""
    from vitaliza import mensagens as msg
    v2 = pd.read_parquet(CACHE / "carteira_v2_30_09.parquet")
    f = pd.read_parquet(CACHE / "features_30_09.parquet")
    s = pd.read_parquet(CACHE / "score_30_09.parquet")
    cart = v2[[c for c in COLS_CART if c in v2.columns]].copy()
    cart["segmento"] = cart["segmento"].astype(str)
    feats = f[["user_id"] + [c for c in COLS_FEAT if c in f.columns] + [c for c in f.columns if c.startswith("m_x_")]]
    cart = cart.merge(feats, on="user_id", how="left", validate="1:1")
    shap = s[["user_id", "fator1_var", "fator2_var", "fator3_var", "shap1", "shap2", "shap3", "valor_mensal_brl"]]
    cart = cart.merge(shap, on="user_id", how="left", validate="1:1")
    ficha = R["segmentos"]["por_id"]
    cart["segmento_gancho"] = cart["segmento"].map({k: v.get("gancho") for k, v in ficha.items()})
    cart["fase"] = cart["tempo_casa_meses"].map(msg.fase_tempo_de_casa)
    assert len(cart) == R["base"]["ativos_30_09"], "carteira v2 não bate com a base de 30/09"
    assert cart["segmento_nome"].notna().all() and cart["user_id"].is_unique
    cart.to_parquet(OUT / "carteira_app.parquet", index=False)
    log(f"  carteira_app.parquet: {cart.shape}, {(OUT / 'carteira_app.parquet').stat().st_size / 1e6:.2f} MB")
    return cart


def exportar_modelo():
    from vitaliza import modelo as M
    mp = pickle.loads((CACHE / "modelo_final.pkl").read_bytes())
    (OUT / "lgbm.txt").write_text(mp.m.booster_.model_to_string(), encoding="utf-8")
    (OUT / "modelo_app.json").write_text(json.dumps({
        "versao": mp.versao, "vars": mp.vars, "log": M.LOG, "fill": mp.fill, "platt_a": float(mp.cal.m.a_),
        "platt_b": float(mp.cal.m.b_), "horizonte": "60 dias"}, ensure_ascii=False), encoding="utf-8")
    log("  lgbm.txt + modelo_app.json")


def exportar_grade(R, cart):
    """Grade do slider (cupom): publicada pelo notebook 17 em `threshold.cupom.grade` (contrato v4). O app consome só
    essa chave; aqui só repassamos e conferimos com a matriz do contrato no corte operacional."""
    T = R["threshold"]
    grade = T["cupom"]["grade"]
    conf = T["matriz_confusao_t_star"]
    (OUT / "grade_cortes.json").write_text(json.dumps(grade, ensure_ascii=False), encoding="utf-8")
    t_op = T["cupom"]["t_operacional"]
    g = next(x for x in grade["linhas"] if abs(x["t"] - t_op) < 1e-9)
    assert abs(g["n_vp"] - conf["vp"]["n"]) < 0.5 and abs(g["precisao"] - T["cupom"]["validacao_arena"]["precisao"]) < 1e-6         and abs(g["lucro_decisao_brl"] - conf["soma_brl"]) < 1, "a grade não reproduz a matriz do contrato no corte operacional"
    log(f"  grade_cortes.json: {len(grade['linhas'])} cortes; em t={t_op}: precisão {g['precisao']:.3f}, VP {g['n_vp']:.1f} (confere)")


def exportar_mensagens(cart):
    """Mantém as mensagens pré-geradas (pagas, não determinísticas): usa o cache v2 se existir, senão o arquivo atual
    ou o Space. Marca as que cobrem a decisão da v2 (mesmo canal e oferta) para o app avisar o resto."""
    alvo = OUT / "mensagens.parquet"
    v2 = CACHE / "mensagens_30_09_v2.parquet"
    if "--space" in sys.argv or (not v2.exists() and not alvo.exists()):
        from huggingface_hub import hf_hub_download
        hf_hub_download(repo_id=SPACE, repo_type="space", filename="data/mensagens.parquet", local_dir=APP)
        log(f"  mensagens.parquet: baixado do Space {SPACE}")
    elif v2.exists():
        partes = [pd.read_parquet(CACHE / n) for n in ("mensagens_30_09_v2.parquet", "mensagens_30_09_previa_wa.parquet")
                  if (CACHE / n).exists()]
        pd.concat(partes, ignore_index=True)[["user_id", "canal", "resultado"]].to_parquet(alvo, index=False)
        log("  mensagens.parquet: regerado do cache v2")
    m = pd.read_parquet(alvo)
    dec = cart[cart["acao"] == "contatar"].set_index("user_id")[["canal", "oferta"]]
    cobre = 0
    for r in m.itertuples():
        if r.user_id in dec.index:
            d = json.loads(r.resultado)
            cobre += int(d.get("versao") == "principal" and d.get("canal") == "email" and d.get("oferta") == dec.at[r.user_id, "oferta"])
    log(f"  mensagens.parquet: {len(m)} versões, {m.user_id.nunique()} clientes; principal e-mail com a oferta da v2 em {cobre}")


def exportar_fontes():
    """Subconjunto latino das fontes da marca em base64 (offline, sem Google Fonts)."""
    if not FONTES.exists():
        log("  fontes: pasta de TTF ausente, mantendo fontes.css atual")
        return
    from fontTools import subset
    from fontTools.ttLib import TTFont
    mapa = [("Archivo", 400, "normal", 100, "Archivo-Regular"), ("Archivo", 600, "normal", 100, "Archivo-SemiBold"),
            ("Archivo", 700, "normal", 100, "Archivo-Bold"), ("Archivo", 800, "normal", 100, "Archivo-ExtraBold"),
            ("Archivo Condensed", 800, "normal", 100, "Archivo-ExtraBoldCond"),
            ("Archivo", 800, "italic", 100, "Archivo-ExtraBoldItalic"), ("JetBrains Mono", 400, "normal", 100, "JetBrainsMono-Regular")]
    unic = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026,
                                                               0x2190, 0x2191, 0x2192, 0x2193, 0x2212, 0x2264, 0x2265, 0x00D7, 0x2248]
    css, total = [], 0
    for fam, peso, estilo, _, arq in mapa:
        opt = subset.Options(flavor="woff", layout_features=["*"], notdef_outline=True)
        f = TTFont(FONTES / f"{arq}.ttf")
        sub = subset.Subsetter(opt)
        sub.populate(unicodes=unic)
        sub.subset(f)
        buf = io.BytesIO()
        f.flavor = "woff"
        f.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        total += len(b64)
        css.append(f"@font-face{{font-family:'{fam}';font-weight:{peso};font-style:{estilo};font-display:swap;"
                   f"src:url(data:font/woff;base64,{b64}) format('woff');}}")
    (OUT / "fontes.css").write_text("\n".join(css), encoding="utf-8")
    log(f"  fontes.css: {len(mapa)} fontes, {total / 1e3:.0f} KB")


def copiar_nucleo_e_marca():
    pkg = APP / "vitaliza"
    pkg.mkdir(exist_ok=True)
    for f in ["llm.py", "mensagens.py", "redacao.py"]:
        shutil.copy(REPO / "src" / "vitaliza" / f, pkg / f)
    for f in ["vitaliza-lockup-reverse.svg", "vitaliza-lockup-color.svg", "vitaliza-mark-color.svg"]:
        shutil.copy(MARCA / "logos" / f, OUT / f)


_ANCORAS_ANTES = ("const ancoras = [['mensal', X0 + 0.5 * ESC, 2, Z[0] + 10], ['anual', X0 + 0.5 * ESC, 2, Z[1] - 8], ['sem score', X0 - 50, 36, 0], ['score →', X0 + 0.62 * ESC, -2, Z[0] + 20]];\n"
                   "    lab.innerHTML = ancoras.map((a) => `<div class=\"vzp-rot on\" data-a=\"${a[0]}\">${a[0]}</div>`).join('');")
_ANCORAS_DEPOIS = ("const RG = TX.regua, ancoras = [['mensal', X0 - 7, 2, Z[0], 'mensal', 'fileira'], ['anual', X0 - 7, 2, Z[1], 'anual', 'fileira'], ['sem score', X0 - 50, 36, 0, 'sem score', ''],\n"
                   "      ['score', X0 + 0.45 * ESC, -1, Z[0] + 18, 'score →', 'eixo']].concat(RG ? [['tcob', X0 + RG.cob * ESC, -1, Z[0] + 9, RG.cob_txt + ' · desafio', 'marca cob'], ['tcup', X0 + RG.cup * ESC, -1, Z[0] + 9, RG.cup_txt + ' · cupom', 'marca cup']] : []);\n"
                   "    lab.innerHTML = ancoras.map((a) => `<div class=\"vzp-rot on ${a[5]}\" data-a=\"${a[0]}\">${a[4]}</div>`).join('');")


def ajustar_widget3d():
    """Rótulos da régua 3D (app/data/widget_carteira.mjs, gerado pelo palco): "mensal" e "anual" presos ao início da própria fileira, fora dos pontos,
    e o chão com as marcas 0, corte do desafio e corte do cupom (lidos de `textos.regua`). Idempotente; a mesma troca vale para palco/app_widget/widget3d.js."""
    mjs = OUT / "widget_carteira.mjs"
    if not mjs.exists():
        return
    s = mjs.read_text(encoding="utf-8")
    if _ANCORAS_DEPOIS in s:
        log("  widget_carteira.mjs: rótulos da régua já ajustados")
    elif _ANCORAS_ANTES in s:
        mjs.write_text(s.replace(_ANCORAS_ANTES, _ANCORAS_DEPOIS), encoding="utf-8")
        log("  widget_carteira.mjs: rótulos da régua ajustados (fileiras e cortes no chão)")
    else:
        log("  AVISO widget_carteira.mjs: âncoras da régua não reconhecidas; confira os rótulos no app")


def manifesto():
    h = hashlib.sha256((REPO / "outputs" / "results.json").read_bytes()).hexdigest()[:16]
    (OUT / "manifesto.json").write_text(json.dumps({
        "gerado_em": datetime.now().isoformat(timespec="seconds"), "results_sha256_16": h,
        "arquivos": sorted(p.name for p in OUT.iterdir() if p.name != "manifesto.json")}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    log("export_app_data:")
    R = exportar_results()
    cart = exportar_carteira(R)
    exportar_modelo()
    # a grade do slider e o widget 3D saíram do app em 15/12 (app em 2 abas: Capa e Cliente); as funções ficam para consulta
    exportar_mensagens(cart)
    exportar_fontes()
    copiar_nucleo_e_marca()
    manifesto()
    log("ok:", sorted(p.name for p in OUT.iterdir()))
