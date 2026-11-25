"""Board Deck no sistema Papel e Palco (estilo/SISTEMA.md).
   python estilo/deck/montar_deck.py   ->  palco/saida/Vitaliza_Board_Deck.html (guarda o anterior como _v1_ na primeira vez)
Números: {{chave|formato}} resolvidos pelo montar.py do palco (dados/numeros.json); séries de dados/series.json;
pontos de dados/carteira.bin; fluxo de caixa de outputs/results.json. Chave faltante = erro."""
import importlib.util, json, re, shutil, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EST = AQUI.parent
PALCO = EST.parent
SAIDA = PALCO / "saida" / "Vitaliza_Board_Deck.html"

def modulo(nome, caminho):
    sp = importlib.util.spec_from_file_location(nome, caminho); m = importlib.util.module_from_spec(sp)
    sys.path.insert(0, str(Path(caminho).parent)); sp.loader.exec_module(m); return m

P = modulo("palco_montar", PALCO / "montar.py")          # resolver, N, SERIES, faltas
S = modulo("estilo_montar", EST / "src" / "montar.py")   # dados(), fontes, three, logos
N, SER = P.N, P.SERIES
N["deriv.genai_v2_custo_total_brl"] = N["genai_v2.custo_total_usd"] * N["genai.custo.cambio"]   # custo de IA sempre em R$ (câmbio da chave)
SLIDES = ["capa", "s1", "s2", "s3", "s4", "s5", "s6", "contra", "anA", "anB", "anC", "anD", "anE", "anF"]


def payback():
    """Acumulado do projeto, mês a mês: um ciclo novo por mês (metade da carteira), menos equipe e implantação.
    Reconstrói roi_v2.payback_projeto a partir de roi_v2.fluxo_caixa e confere com as chaves."""
    r = json.loads((PALCO.parent / "outputs" / "results.json").read_text(encoding="utf-8"))["roi_v2"]
    pr = r["payback_projeto"]["premissas"]; eq = pr["revisao_humana_mes_brl"] + pr["mlops_mes_brl"]; out = {}
    for cen, alvo in (("base", "com_implantacao_revisao_mlops"), ("pessimista", "pessimista_com_custos")):
        cx = r["fluxo_caixa"][cen]["caixa"]; tot = -pr["implantacao_brl"]; acc = [tot]
        for m in range(1, 13):
            tot += sum(r["regime"]["fator"] * cx[m - s] for s in range(1, m + 1) if m - s < len(cx)) - eq; acc.append(tot)
        assert abs(acc[-1] - r["payback_projeto"][alvo]["acumulado_12m_brl"]) < 1, (cen, acc[-1])
        pb = next((i for i, a in enumerate(acc) if i and a >= 0), None)
        assert pb == r["payback_projeto"][alvo]["payback_meses"], (cen, pb)
        out[cen] = [round(a) for a in acc]
    return out


def dados():
    D = S.dados(); g = lambda k: N[k]
    D["churn"] = [[x["mes"], round(x["churn"], 5)] for x in SER["churn"]]
    D["tornado"] = [{"p": x["premissa"], "lo": round(x["lucro_baixo_brl"]), "hi": round(x["lucro_alto_brl"]), "vlo": x["ver_baixo"], "vhi": x["ver_alto"]} for x in SER["tornado"]]
    D["payback"] = payback()
    D["k"].update({
        "churn26": g("base.churn_medio_2026"), "churn25": g("base.churn_medio_2025"), "churn_pico": g("base.churn_abr26"),
        "site": g("deriv.saidas_site_pct"), "loja": g("deriv.saidas_loja_pct"),
        "cob_pct": g("threshold.cobertura.pct_ativos"),
        "a_lo": g("deriv.caminho_a.valor_onda_lo_brl"), "a_hi": g("deriv.caminho_a.valor_onda_hi_brl"),
        "b": g("roi_v2.cenarios.base.lucro_ciclo_brl"), "b_lo": g("roi_v2.cenarios.pessimista.lucro_ciclo_brl"), "b_hi": g("roi_v2.cenarios.otimista.lucro_ciclo_brl"),
        "rec": g("roi_v2.regime.beneficio_mes_brl"), "caixa": g("roi_v2.regime.custo_caixa_mes_brl"), "fadiga": g("roi_v2.regime.custo_fadiga_mes_brl"),
        "antes_eq": g("roi_v2.regime.lucro_mes_brl"), "equipe": g("deriv.equipe_mes_brl"), "liq": g("roi_v2.lucro_mes_liquido_revisao_mlops_brl"),
        "contat": g("roi_v2.regime.contatados_mes"), "evit": g("roi_v2.regime.saidas_evitadas_mes"), "retid": g("roi_v2.regime.retidos_persistentes_mes"),
        "implant": g("roi_v2.payback_projeto.premissas.implantacao_brl"), "pb": g("roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses"),
        "base_ciclo": g("roi_v2.ciclo.lucro_ciclo_brl"), "phi025": g("canonicos.sensibilidade_phi.mensal_025_brl"),
        "sem": [g(f"experimentos_v2.cronograma.{i}.semana") for i in (0, 2, 4, 5)],
        "lucro_min": min(c[1] for c in D["curva"]),
    })
    return D


def folio(m):
    rot, ctx = [x.strip() for x in m.group(1).split("|")]
    marca = S.svg_limpo("vitaliza-mark-color.svg")
    return f'<header class="folio"><span class="lock">{marca}<span>{rot}</span></span><span>Plano de Inteligência de Retenção</span><span>{ctx}</span></header>'


def montar():
    secoes = []
    for nome in SLIDES:
        h = (AQUI / "slides" / f"{nome}.html").read_text(encoding="utf-8")
        h = re.sub(r"\[\[FOLIO (.+?)\]\]", folio, h)
        h = h.replace("[[LOCKUP_REV]]", S.svg_limpo("vitaliza-lockup-reverse.svg")).replace("[[LOCKUP]]", S.svg_limpo("vitaliza-lockup-color.svg"))
        h = P.resolver(h)
        h = re.sub(r'<span class="n"( data-n="[^"]+">)([^<]{33,})</span>', lambda m: '<span class="n longo"' + m.group(1) + m.group(2) + '</span>', h)   # texto longo por chave pode quebrar linha
        h = re.sub(r'(R\$|US\$) (?=[\d−])', lambda m: m.group(1) + chr(160), h)   # R$ e o número ficam juntos
        h = h.replace(' · ', ' ·' + chr(160))   # o ponto mediano nunca sobra no fim da linha
        secoes.append(h)
    if P.faltas:
        raise SystemExit("CHAVES FALTANTES: " + ", ".join(sorted(P.faltas)))
    js = "\n".join((AQUI / f).read_text(encoding="utf-8") for f in ["motor.js", "palco3d.js", "capa.js", "s1.js", "s2.js", "s3.js", "s4.js", "s5.js", "s6.js", "contra.js", "anexos.js"])
    html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Board Deck · Vitaliza</title>
<meta name="description" content="Recomendação ao Conselho: agir antes, gastar onde se paga, calar quem acorda.">
<style>{S.fontes_css()}</style>
<style>{(AQUI / 'deck.css').read_text(encoding='utf-8')}</style>
</head><body>
<div id="palco">
<canvas id="c3d" aria-hidden="true"></canvas><canvas id="c2d" aria-hidden="true"></canvas>
{''.join(secoes)}
<div class="grao"></div>
<nav id="hud" aria-label="navegação"><svg viewBox="0 0 180 22" aria-hidden="true"><path id="hud-trilho" d="M6 11H174" stroke-width="3" stroke-linecap="round"/><path id="hud-prog" d="M6 11H6" stroke="#00C389" stroke-width="3" stroke-linecap="round"/><circle cx="6" cy="11" r="6" fill="#FF5A47"/><circle id="hud-fim" cx="174" cy="11" r="5" stroke-width="2.5"/></svg><span id="hud-pag">00 / 07</span>
<button data-acao="volta" title="voltar (←)">←</button><button data-acao="avanca" title="avançar (→)">→</button><button data-acao="mapa" title="mapa (M)">M</button><button data-acao="notas" title="notas (N)">N</button><button data-acao="origem" title="origem dos números (?)">?</button></nav>
<div id="notas" class="vazio" role="note"></div>
<div id="origem"></div>
<div id="mapa"><h2>Board Deck · mapa<small>clique num slide · Esc fecha</small></h2><div class="grade"></div></div>
</div>
<script type="application/json" id="dados">{json.dumps(dados(), ensure_ascii=False, separators=(',', ':'))}</script>
<script>{S.three_classico()}</script>
<script>{S.addons_classico()}</script>
<script>{js}
window.DECK = VZ.Deck(CENAS);</script>
</body></html>"""
    v1 = SAIDA.with_name("_v1_Vitaliza_Board_Deck.html")
    if SAIDA.exists() and not v1.exists():
        shutil.copy2(SAIDA, v1); print("guardado:", v1.name)
    SAIDA.write_text(html, encoding="utf-8")
    print(f"{SAIDA.name}: {SAIDA.stat().st_size / 1e6:.2f} MB · {len(SLIDES)} slides")


if __name__ == "__main__":
    montar()
