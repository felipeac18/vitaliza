"""Gera docs/MODEL_CARD.md a partir de docs/model_card_template.md e outputs/results.json.

Uso: python tools/gerar_model_card.py            (grava docs/MODEL_CARD.md e docs/MODEL_CARD_chaves.json)
     python tools/gerar_model_card.py --check    (falha se o arquivo gravado estiver desatualizado)

Regras
- Nenhum número é digitado à mão. O template só tem texto e marcadores:
    {{chave.com.pontos|formato}}   valor de results.json (índices de lista como .0 .1)
    {{@bloco}}                     tabela montada por uma função `bloco_*` deste arquivo
- Todo acesso a results.json passa por `Resultados.get`, que registra a chave. A lista final vai para o fim do
  card e para docs/MODEL_CARD_chaves.json. Chave ausente = erro (o card nunca sai com número inventado).
- Formatos: n0..n3 (decimal com vírgula), p0/p1 (fração → %), pp1 (fração → p.p.), brl, brl2, brlabs, ic3/icp1/icbrl
  (intervalo), janela, len, simnao, txt.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTADOS = REPO / "outputs" / "results.json"
TEMPLATE = REPO / "docs" / "model_card_template.md"
SAIDA = REPO / "docs" / "MODEL_CARD.md"
SAIDA_CHAVES = REPO / "docs" / "MODEL_CARD_chaves.json"

# ---------------------------------------------------------------- nomes legíveis (rótulos, não números)
NOME_VAR = {
    "tempo_casa_meses": "tempo de casa", "dias_ate_renovacao": "dias até a cobrança", "meses_assinante_3m": "meses assinante (3m)",
    "publico_P2": "plano anual", "dias_ativos_mes": "dias ativos no mês", "dias_ult_mes_taxa": "dias ativos, último mês × média",
    "tendencia": "tendência de treino", "minutos_mes": "minutos no mês", "treinos_3m": "treinos (3m)",
    "pct_ar_livre": "% treinos ao ar livre", "pct_companhia": "% treinos em companhia",
    "treinos_companhia_3m": "treinos em companhia (3m)", "zero_treino_2m": "zero treino em 2 meses",
    "sessoes_app_mes": "sessões no app", "sem_treino_3m": "sem treino em 3 meses", "relogio": "relógio conectado",
    "conexoes": "conexões sociais", "posts_3m": "posts no feed (3m)", "evento_futuro": "evento-alvo futuro",
    "dias_ate_evento": "dias até o evento-alvo", "evento_passou_90d": "evento-alvo passou há < 90 dias",
    "lesao_posts_90d": "posts de lesão ou pausa (90d)", "recusas_pagto_90d": "recusas de pagamento (90d)",
    "desligou_antes": "já desligou a renovação antes", "canal_app_store": "cobrança pela App Store",
    "canal_google_play": "cobrança pelo Google Play", "canal_web_cartao": "cobrança web com cartão",
}
GRUPO_DESC = {
    "calendário": "onde a pessoa está no ciclo de assinatura (quando pode sair)",
    "comportamento": "uso do app e dos treinos (o que o CRM consegue mover)",
    "texto": "onboarding e posts lidos por regex; sinais raros e fortes",
    "pagamento": "falha e meio de cobrança",
}
NOME_PERFIL = {"tempo_casa_meses": "Tempo de casa (meses)", "dias_ate_renovacao": "Dias até a cobrança",
               "dias_ativos_mes": "Dias ativos no mês", "tendencia": "Tendência de treino",
               "recusas_pagto_90d": "Recusas de pagamento (90d)", "posts_3m": "Posts (3m)"}
NOME_CANAL = {"app_store": "App Store", "google_play": "Google Play", "web_cartao": "Web cartão", "web_pix": "Web Pix"}


# ---------------------------------------------------------------- formatação pt-BR
def _sep(s: str) -> str:
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def n(x: float, d: int = 0) -> str:
    x = 0.0 if round(x, d) == 0 else x  # nunca "−0,000"
    return _sep(f"{x:,.{d}f}").replace("-", "−")


def pct(x: float, d: int = 1) -> str:
    return n(x * 100, d) + "%"


def brl(x: float, d: int = 0) -> str:
    return ("−" if x < 0 else "") + "R$ " + n(abs(x), d)


_TROCAS = [
    (re.compile(r"R\$ (\d+)\.(\d{1,2})\b"), r"R$ \1,\2"),          # "R$ 5.91" -> "R$ 5,91"
    (re.compile(r"[−-](0,0+)(?!\d)"), r"\1"),                       # "−0,00" -> "0,00" (sem zero negativo)
    (re.compile(r"(?<![\w/])-(?=\d)"), "−"),                        # hífen antes de número -> menos tipográfico
    (re.compile(r"acima de (\d),(\d)% de risco"), lambda m: f"com score a partir de 0,0{m.group(1)}{m.group(2)}"),  # score em decimal
    (re.compile(r"\bPor fase: "), "Ainda no contato escasso, por fase: "),  # a frase anterior é do contato escasso (não do cupom)
]


def corrigir_texto(s: str) -> str:
    """Textos prontos do results.json: vírgula decimal ('R$ 5.91'), menos tipográfico, sem '−0,00', score em decimal."""
    for padrao, troca in _TROCAS:
        s = padrao.sub(troca, s)
    return s.strip()


def fmt(valor, f: str) -> str:
    if f == "txt":
        return corrigir_texto(str(valor))
    if f == "janela":
        m = re.search(r"(\d\d/\d\d) a (\d\d/\d\d)", str(valor))
        return f"{m.group(1)} a {m.group(2)}"
    if f == "txt2":  # "baixo: o lucro..." -> "baixo, porque o lucro..."
        return corrigir_texto(str(valor)).replace(": ", ", porque ", 1)
    if f == "modelo":  # nome do modelo sem nota de ambiente entre parênteses
        return str(valor).split(" (")[0]
    if f == "len":
        return str(len(valor))
    if f == "simnao":
        return "sim" if valor else "não"
    if f in ("ic3", "ic4", "icp1", "icbrl"):
        a, b = valor
        if f in ("ic3", "ic4"):
            d = int(f[-1])
            return f"[{n(a, d)}; {n(b, d)}]"
        if f == "icp1":
            return f"[{pct(a)}; {pct(b)}]"
        return f"{brl(a)}; {brl(b)}"
    m = re.fullmatch(r"n(\d)", f)
    if m:
        return n(valor, int(m.group(1)))
    m = re.fullmatch(r"p(\d)", f)
    if m:
        return pct(valor, int(m.group(1)))
    if f == "brl":
        return brl(valor)
    if f == "brl2":
        return brl(valor, 2)
    if f == "ppn1":  # só o número, para intervalos "[a; b] p.p."
        return n(valor * 100, 1)
    if f == "brlabs":
        return brl(abs(valor))
    m = re.fullmatch(r"pp(\d)", f)  # fração -> pontos percentuais
    if m:
        return n(valor * 100, int(m.group(1))) + " p.p."
    raise ValueError(f"formato desconhecido: {f}")


# ---------------------------------------------------------------- acesso rastreado ao results.json
class Resultados:
    def __init__(self, dados: dict):
        self.dados = dados
        self.usadas: set[str] = set()

    def get(self, caminho: str):
        o = self.dados
        for k in caminho.split("."):
            if isinstance(o, list):
                o = o[int(k)]
            else:
                o = o[k]
        self.usadas.add(caminho)
        return o


def tabela(cab: list[str], linhas: list[list[str]], alinha_dir: bool = True) -> str:
    sep = ["---"] + ["---:" if alinha_dir else "---"] * (len(cab) - 1)
    return "\n".join(["| " + " | ".join(cab) + " |", "| " + " | ".join(sep) + " |"]
                     + ["| " + " | ".join(str(c) for c in l) + " |" for l in linhas])


def dmy(iso: str) -> str:
    a, m, d = iso.split("-")
    return f"{d}/{m}"


# ---------------------------------------------------------------- blocos (tabelas)
FORA_DO_SCORE = {"lesao_posts_90d"}  # decisão 107: dado de saúde (LGPD art. 11) fora do score de produção


def bloco_n_vars(R: Resultados) -> str:
    gs = R.get("validacao.shap_agrupado.grupos")
    return str(sum(1 for g in gs.values() for v in g if v not in FORA_DO_SCORE))


def bloco_kpis(R: Resultados) -> str:
    def f(x, u):
        if x is None:
            return "sem linha de base [H]"
        if u.startswith("fração (p.p."):
            return n(x * 100, 1) + " p.p."
        if u == "R$":
            return brl(x, 0)
        if u == "meses":
            return n(x, 0) + (" mês" if round(x) == 1 else " meses")
        return pct(x, 2 if abs(x) < 0.01 else 1)
    lin = []
    for i, k in enumerate(R.get("roi_v2.kpis")):
        R.get(f"roi_v2.kpis.{i}")
        lin.append([k["kpi"].replace(" r̂", " (r)"), f(k["valor_esperado"], k["unidade"]), f(k["meta"], k["unidade"]), f(k["gatilho"], k["unidade"]),
                    corrigir_texto(k["gatilho_regra"])])
    return tabela(["KPI", "Esperado", "Meta para escalar", "Gatilho", "O que fazer no gatilho"], lin, alinha_dir=False)


def bloco_drivers(R: Resultados) -> str:
    nomes = {"estudio": "Estúdio", "pedal": "Pedal", "corrida_prova": "Corredor de prova"}
    lin = []
    for k, nome in nomes.items():
        v = R.get(f"drivers.por_segmento.{k}")
        if v.get("efeito_pp") is not None:
            ef = f"{n(v['efeito_pp'], 1)} p.p. [{n(v['ic_pp'][0], 1)}; {n(v['ic_pp'][1], 1)}] (DiD)"
        elif v.get("odds_ratio_ajustado") is not None:
            ef = f"razão de chances {n(v['odds_ratio_ajustado'], 2)} [{n(v['odds_ratio_ic'][0], 2)}; {n(v['odds_ratio_ic'][1], 2)}] (logística)"
        else:
            ef = "sem estimativa (n insuficiente)"
        lin.append([nome, v["hipotese"].split(":")[0], ef, f"**{v['veredito']}**"])
    return tabela(["Segmento", "Hipótese de driver [H]", "Efeito [IC95%]", "Veredito"], lin, alinha_dir=False)


def bloco_grupos(R: Resultados) -> str:
    lin = []
    for g in ["calendário", "comportamento", "texto", "pagamento"]:
        vs = [v for v in R.get(f"validacao.shap_agrupado.grupos.{g}") if v not in FORA_DO_SCORE]
        lin.append([f"**{g.capitalize()}** ({len(vs)})", ", ".join(NOME_VAR.get(v, v) for v in vs), GRUPO_DESC[g]])
    return tabela(["Grupo (nº)", "Variáveis", "O que representa"], lin, alinha_dir=False)


def bloco_dobras(R: Resultados) -> str:
    lin = []
    for k in "ABC":
        d = R.get(f"validacao.dobras.{k}")
        tr = d["treino"]
        lin.append([f"**{k}** · teste {dmy(d['corte'])}" + (" (só controle, IPW)" if d["controle_ipw"] else ""),
                    f"{dmy(tr[0])} a {dmy(tr[-1])}", n(d["n_treino"]), n(d["n"]), n(d["n_pos"]), pct(d["taxa_base"])])
    return tabela(["Dobra", "Cortes de treino", "Linhas de treino", "Teste (n)", "Saídas", "Taxa-base"], lin)


def bloco_auc(R: Resultados) -> str:
    nomes = {"lgbm": "**LightGBM (produção)**", "logistica": "Logística", "calendario": "Só calendário"}
    lin = []
    for m, nome in nomes.items():
        cel = []
        for k in "ABC":
            x = R.get(f"validacao.metricas.{m}.{k}")
            cel.append(f"{n(x['auc'], 3)} {fmt(x['auc_ic'], 'ic3')}")
        a = R.get(f"validacao.agregado.{m}")
        lin.append([nome, *cel, f"**{n(a['auc'], 3)}** {fmt(a['auc_ic'], 'ic3')}", n(a["pr_auc"], 3), n(a["lift_top10"], 2) + "×"])
    return tabela(["Modelo", "Dobra A", "Dobra B", "Dobra C", "**Agregado**", "PR-AUC agr.", "Lift topo 10%"], lin)


ROT_CUPOM = {"vp": "VP (sairia e recebeu cupom)", "fp": "FP (ficaria e recebeu cupom)",
             "fn": "FN (sairia e recebeu só o desafio)", "vn": "VN (ficaria e recebeu só o desafio)"}
ROT_COB = {"vp": "VP (sairia e foi contatado)", "fp": "FP (ficaria e foi contatado)",
           "fn": "FN (sairia e não foi contatado)", "vn": "VN (ficaria e não foi contatado)"}


def _conf_linhas(R: Resultados, base: str, nomes: dict) -> list[list[str]]:
    lin = []
    for c, nome in nomes.items():
        x = R.get(f"{base}.{c}")
        lin.append([nome, n(x["n"]), brl(x["brl_por_cliente"], 2), brl(x["brl_total"])])
    return lin


def bloco_conf_cupom(R: Resultados) -> str:
    lin = _conf_linhas(R, "threshold.matriz_confusao_t_star", ROT_CUPOM)
    lin.append(["**Soma = lucro da camada**", "", "", f"**{brl(R.get('threshold.matriz_confusao_t_star.soma_brl'))}**"])
    return tabela(["Célula", "Pessoas", "Lucro por cliente", "Lucro no ciclo"], lin)


def bloco_conf_cobertura(R: Resultados) -> str:
    lin = _conf_linhas(R, "validacao.confusao.cobertura.C", ROT_COB)
    lin.append(["**Soma = lucro da camada**", "", "", f"**{brl(R.get('validacao.confusao.cobertura.C.soma_brl'))}**"])
    return tabela(["Célula", "Pessoas", "Lucro por cliente", "Lucro no ciclo"], lin)


def bloco_conf_dobras(R: Resultados) -> str:
    lin = []
    for k in "ABC":
        c = R.get(f"validacao.confusao.cupom.{k}")
        b = R.get(f"validacao.confusao.cobertura.{k}")
        lin.append([k, pct(c["precisao"]), pct(c["recall"]), brl(c["soma_brl"]), pct(b["precisao"]), pct(b["recall"]), brl(b["soma_brl"])])
    return tabela(["Dobra", "Cupom: precisão", "Cupom: recall (no P1)", "Cupom: lucro", "Cobertura: precisão",
                   "Cobertura: recall", "Cobertura: lucro"], lin)


def bloco_cortes(R: Resultados) -> str:
    linhas = R.get("threshold.tabela_cortes")
    lin = []
    for i, r in enumerate(linhas):
        if i not in (0, 1, 3, 5, 7, 8):
            continue
        R.get(f"threshold.tabela_cortes.{i}")
        f = lambda k, g: g(r[k]) if r.get(k) is not None else "·"
        nome = r["corte"].replace("(t*)", "(t\\*)")
        lin.append([nome, n(r["clientes_ciclo"]), pct(r["precisao"]), pct(r["recall"]),
                    f("perda_fn_liquida_brl", brl), f("lucro_esperado_brl", brl)])
    return tabela(["Corte", "Clientes por ciclo", "Precisão", "Recall", "Perda por FN (líquida)", "Lucro esperado"], lin)


def bloco_calibracao(R: Resultados) -> str:
    lin = []
    for i in range(2):
        t = R.get(f"validacao.calibracao.transferencias.{i}")
        lin.append([f"{t['de']} → {t['para']}", pct(t["taxa_base_k"]), pct(t["taxa_base_k1"]), n(t["drift_taxa_base_pp"], 1),
                    n(t["vies_pp_platt_k"], 1), n(t["vies_pp_platt_treino"], 1), n(t["vies_pp_in_sample"], 1),
                    n(t["ece_platt_k"], 3)])
    return tabela(["Calibra → testa", "Taxa-base k", "Taxa-base k+1", "Deriva (p.p.)", "Viés, Platt de k (p.p.)",
                   "Viés, Platt do treino (p.p.)", "Viés in-sample (p.p.)", "ECE, Platt de k"], lin)


def bloco_shap(R: Resultados) -> str:
    cols = [("dobra_C", "Dobra C"), ("carteira_30_09", "Carteira 30/09"), ("carteira_30_09_P1", "Mensal (P1)"),
            ("carteira_30_09_P2", "Anual (P2)")]
    lin = []
    for g in ["calendário", "comportamento", "texto", "pagamento"]:
        lin.append([f"**{g.capitalize()}**"] + [pct(R.get(f"validacao.shap_agrupado.participacao.{c}.{g}"), 0) for c, _ in cols]
                   + [pct(R.get(f"validacao.shap_agrupado.fator1_por_grupo_30_09.{g}"), 0)])
    return tabela(["Grupo"] + [t for _, t in cols] + ["Fator nº 1 de quantos clientes"], lin)


def bloco_shap_top(R: Resultados) -> str:
    top = R.get("validacao.shap_agrupado.top10_variaveis_30_09")
    return "; ".join(f"{NOME_VAR.get(k, k)} {n(v, 3)}" for k, v in list(top.items())[:6])


def bloco_erros_perfil(R: Resultados) -> str:
    vars_ = list(NOME_PERFIL)
    lin = []
    for c in ["VP", "FP", "FN", "VN"]:
        p = R.get(f"validacao.erros.cupom.perfil_medio.{c}")
        lin.append([c] + [n(p[v], 2) for v in vars_])
    return tabela(["Grupo"] + [NOME_PERFIL[v] for v in vars_], lin)


def bloco_erros_escape(R: Resultados) -> str:
    lin = []
    for pop, nome in [("cupom", "Cupom (topo 5,5% do mensal)"), ("escasso", "Contato escasso (topo 10%)")]:
        for dim, rot in [("por_fase", "fase"), ("por_estrato", "público")]:
            if dim == "por_estrato" and pop == "cupom":
                continue
            for k, v in R.get(f"validacao.erros.{pop}.{dim}").items():
                lin.append([nome, f"{rot}: {k}", pct(v["taxa_escape"], 0), pct(v["fp_sobre_selecionados"], 0), pct(v["pct_dos_fn"], 0)])
    return tabela(["Corte", "Grupo", "Taxa de escape", "FP entre os selecionados", "Parte de todos os FN"], lin)


def bloco_lucro_dobras(R: Resultados) -> str:
    lin = []
    for k in "ABC":
        x = R.get(f"validacao.lucro_dobras.{k}")
        lin.append([k, brl(x["cobertura"]), brl(x["cupom"]), brl(x["politica_v2"]), brl(x["escasso"])])
    return tabela(["Dobra", "Cobertura", "Cupom", "Política v2 (cobertura + cupom)", "Se o canal escasso funcionar [H]"], lin)


def bloco_desafiante(R: Resultados) -> str:
    lin = []
    for k in "ABC":
        a = R.get(f"desafiante.metricas.auc_por_dobra.{k}")
        l = R.get(f"desafiante.lucro.por_dobra.{k}")
        lin.append([k, n(a["producao"], 3), n(a["desafiante"], 3), brl(l["producao"]["politica_v2"]), brl(l["desafiante"]["politica_v2"])])
    m = R.get("desafiante.metricas")
    lg = R.get("desafiante.lucro.agregado")
    lin.append(["**Agregado**", n(m["auc_agregado_producao"], 3), n(m["auc_agregado_desafiante"], 3), "·", "·"])
    t1 = tabela(["Dobra", "AUC produção", "AUC desafiante", "Lucro v2 produção", "Lucro v2 desafiante"], lin)
    dif = [["AUC agregado", n(m["delta_auc_agregado"], 3), fmt(m["delta_auc_ic"], "ic3")],
           ["Lucro da política v2 por ciclo", brl(lg["delta_politica_v2_brl"]), f"[{fmt(lg['delta_politica_v2_ic'], 'icbrl')}]"]]
    t2 = tabela(["Δ desafiante − produção", "Estimativa", "IC95%"], dif)
    return (t1 + "\n\nNo agregado, o lucro de dobras de tamanhos diferentes não se soma: a comparação agregada é a diferença abaixo.\n\n" + t2)


def bloco_custo_ia(R: Resultados) -> str:
    """Custo de IA em R$ por mil mensagens (a mesma chave do Board); US$ só entre parênteses, pelo câmbio de `genai.custo.cambio`."""
    c = R.get("genai.custo.cambio")
    g = lambda k: R.get(f"genai_v2.{k}")  # noqa: E731
    rr = lambda usd: f"{brl(usd * c, 2)} (US$ {n(usd, 2)})"  # noqa: E731
    return (f"**Custo** (tabela do provedor, câmbio de {brl(c, 2)} por dólar): **{brl(g('custo_por_mil_brl'), 2)} por mil mensagens** "
            f"(US$ {n(g('custo_por_mil_usd'), 2)}); lote de {rr(g('custo_total_usd'))}, dentro do teto de {rr(g('teto_total_usd'))}; "
            f"a regeração do gancho custou mais {rr(g('regeracao_gancho.custo_usd'))}.")


BLOCOS = {k[len("bloco_"):]: v for k, v in globals().items() if k.startswith("bloco_")}


# ---------------------------------------------------------------- montagem
PLACEHOLDER = re.compile(r"\{\{\s*([^{}|]+?)\s*(?:\|\s*(\w+))?\s*\}\}")


def renderizar(template: str, R: Resultados) -> tuple[str, list[str]]:
    sobras: list[str] = []

    def sub(m: re.Match) -> str:
        chave, f = m.group(1), m.group(2)
        if chave.startswith("@"):
            nome = chave[1:]
            if nome in ("data", "n_chaves", "chaves"):
                return f"@@{nome}@@"
            return BLOCOS[nome](R)
        if f is None:
            sobras.append(chave)
            return m.group(0)
        return fmt(R.get(chave), f)

    return PLACEHOLDER.sub(sub, template), sobras


def lista_chaves(usadas: set[str]) -> str:
    """Resumo por seção de results.json (o JSON completo vai para MODEL_CARD_chaves.json)."""
    por: dict[str, int] = {}
    for c in usadas:
        por[c.split(".")[0]] = por.get(c.split(".")[0], 0) + 1
    return "; ".join(f"`{k}` {v}" for k, v in sorted(por.items(), key=lambda kv: (-kv[1], kv[0])))


def gerar() -> tuple[str, dict]:
    dados = json.loads(RESULTADOS.read_text(encoding="utf-8"))
    R = Resultados(dados)
    texto, sobras = renderizar(TEMPLATE.read_text(encoding="utf-8"), R)
    if sobras:
        raise SystemExit(f"marcadores sem formato: {sobras}")
    # o bloco de rastreabilidade só conhece o conjunto final de chaves depois de tudo renderizado
    usadas = sorted(R.usadas)
    texto = (texto.replace("@@data@@", date.today().strftime("%d/%m/%Y")).replace("@@n_chaves@@", str(len(usadas)))
             .replace("@@chaves@@", lista_chaves(R.usadas)))
    texto = texto.replace("R$ ", "R$\u00a0")  # espaço inseparável: "−R$" nunca fica longe do número
    return texto, {"gerado_por": "tools/gerar_model_card.py", "template": "docs/model_card_template.md",
                   "fonte": "outputs/results.json", "n_chaves": len(usadas), "chaves": usadas}


def main() -> int:
    texto, chaves = gerar()
    if "--check" in sys.argv:
        atual = SAIDA.read_text(encoding="utf-8") if SAIDA.exists() else ""
        # a data muda a cada dia; compara sem ela
        norm = lambda s: re.sub(r"gerado em \d\d/\d\d/\d{4}", "gerado em X", s, flags=re.I)
        if norm(atual) != norm(texto):
            print("MODEL_CARD.md desatualizado: rode python tools/gerar_model_card.py")
            return 1
        print("MODEL_CARD.md em dia")
        return 0
    SAIDA.write_text(texto, encoding="utf-8")
    SAIDA_CHAVES.write_text(json.dumps(chaves, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ok: {SAIDA.relative_to(REPO)} ({len(texto.split())} palavras, {chaves['n_chaves']} chaves)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
