"""Mede a redação v4 (dois rascunhos + conferência + revisor) numa amostra da carteira e grava `genai_v4` no results.json.

Uso (com OPENROUTER_API_KEY): python tools/avaliar_redacao_v4.py [--n 24] [--teto 0.10]
A amostra é determinística (semente fixa): clientes contatados com score, estratificados por segmento, com rodízio de canal
(e-mail, WhatsApp, push). Usa os mesmos módulos do app (prompt por cliente + `redacao.gerar`), então mede o que o app faz ao vivo.
Comparação: `genai_v2` (lote de 30/09, prompt v3, um rascunho por chamada). Custo esperado: cerca de US$ 0,001 por cliente.
"""
import argparse
import json
import statistics as st
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "app"))
RESULTS = RAIZ / "outputs" / "results.json"
CANAIS = ["email", "whatsapp", "push"]


class _Sl:
    def __init__(self, v):
        self.value = v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--teto", type=float, default=0.10, help="teto de gasto desta medição, em US$")
    a = ap.parse_args()
    from vitaliza import dados, genai, redacao
    from vitaliza.risco import criar_rescore
    from vitaliza.telas import ficha
    if not genai.chave_disponivel():
        sys.exit("sem OPENROUTER_API_KEY: nada foi chamado")
    D = dados.carregar()
    resc = criar_rescore(dados.DATA, D.MOD)
    c = D.CART[(D.CART.acao == "contatar") & D.CART.p_churn.notna()]
    por_seg = max(1, round(a.n / c.segmento.nunique()))
    amostra = (c.sort_values("user_id").groupby("segmento", group_keys=False).apply(lambda g: g.sample(min(por_seg, len(g)), random_state=12))
               .sort_values("user_id").head(a.n))
    linhas, gasto = [], 0.0
    for i, uid in enumerate(amostra.user_id):
        if gasto >= a.teto:
            print("teto atingido; parando"); break
        r = D.cliente(uid)
        sl = [_Sl(int(r.get(k) or 0)) for k in ("dias_ult_mes_taxa", "posts_3m", "conexoes")]
        canal = CANAIS[i % 3]
        pr = ficha.calcular(D, uid, resc, *sl, canal)["pr"]
        g = redacao.gerar(pr["persona"], pr["tom"], pr["oferta"], pr["canal"], pr["plano"], pr["fatos"], "avaliacao_v4", pr.get("publico"), pr["ctx"],
                          pr.get("segmento_id"), pr.get("gancho"), teto_usd=None, msgs=pr["mensagens"])  # o teto desta medição é o `gasto` acima
        gasto += g["custo_usd"]
        tent = max((e.get("tentativa") or 1) for e in g["etapas"]) if g["etapas"] else 1
        nota = (g["mensagem"].get("revisor") or {}).get("media")
        linhas.append({"user_id": uid, "segmento": r["segmento_nome"], "canal": canal, "oferta": pr["oferta"], "status": g["status"], "tentativas": tent,
                       "nota": nota, "custo_usd": g["custo_usd"], "latencia_s": g["latencia_s"], "texto": g["mensagem"].get("texto")})
        print(f'{i + 1:02d} {canal:9s} {g["status"]:9s} tent={tent} nota={nota} US$ {g["custo_usd"]:.5f}', flush=True)
    n = len(linhas)
    ia = [l for l in linhas if l["status"] in ("ok", "revisar")]
    notas = [l["nota"] for l in ia if l["nota"] is not None]
    cambio = genai.cambio()
    custo_mil = sum(l["custo_usd"] for l in linhas) / n * 1000
    saida = {
        "fonte": "tools/avaliar_redacao_v4.py (mesmo pipeline do app: dois rascunhos, conferência, revisor de outra família)",
        "gerado_em": datetime.now().isoformat(timespec="seconds"), "versao": redacao.VERSAO, "n_clientes": n,
        "amostra": "contatados com score, estratificada por segmento, semente fixa; rodízio de canal (e-mail, WhatsApp, push)",
        "redator": redacao.llm.MODELOS[redacao.REDATOR] if hasattr(redacao.llm, "MODELOS") else redacao.REDATOR,
        "revisor": redacao.llm.MODELOS[redacao.REVISOR] if hasattr(redacao.llm, "MODELOS") else redacao.REVISOR,
        "aprovacao_1a": sum(1 for l in ia if l["tentativas"] == 1) / n, "aprovacao_final_llm": len(ia) / n,
        "taxa_template": sum(1 for l in linhas if l["status"] in ("template", "erro")) / n,
        "revisar_humano": sum(1 for l in linhas if l["status"] == "revisar") / n,
        "nota_revisor_media": st.mean(notas) if notas else None, "nota_revisor_min": min(notas) if notas else None,
        "custo_total_usd": sum(l["custo_usd"] for l in linhas), "custo_por_mil_usd": custo_mil, "custo_por_mil_brl": custo_mil * cambio,
        "lat_p50_s": st.median(l["latencia_s"] for l in linhas), "lat_max_s": max(l["latencia_s"] for l in linhas),
        "por_canal": {k: {"n": sum(1 for l in linhas if l["canal"] == k), "ia": sum(1 for l in ia if l["canal"] == k)} for k in CANAIS},
        "limite": "amostra pequena, medida pelo próprio pipeline (o revisor é uma IA): compara o processo, não substitui leitura humana nem teste A/B",
    }
    R = json.loads(RESULTS.read_text(encoding="utf-8"))
    R["genai_v4"] = saida
    RESULTS.write_text(json.dumps(R, ensure_ascii=False, indent=2), encoding="utf-8")
    (RAIZ / "outputs" / "avaliacao_redacao_v4.json").write_text(json.dumps(linhas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in saida.items() if k not in ("fonte", "amostra", "limite")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
