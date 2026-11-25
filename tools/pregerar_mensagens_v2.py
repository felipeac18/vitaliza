"""Pré-geração das mensagens da política v2 (prompt dinâmico: segmento + score + variáveis + oferta permitida + guardrails).

Escopo priorizado (o resto usa o "modelo de mensagem do segmento", o template seguro por oferta × canal):
  1. os 3 clientes-fio · 2. todos os clientes acima de t* (teste do cupom, E1) · 3. os 300 do teste de CS (E3) ·
  4. os 1.500 do teste de WhatsApp (E2) · 5. amostra estratificada (segmento × fase) da cobertura.
Cada cliente recebe a mensagem principal (e-mail); quem está no braço de WhatsApp ou de ligação recebe também o texto desse canal.
Pipeline: `mensagens.gerar_texto` (GPT-6 Luna, prompt com score e percentil), guardrails determinísticos, verificador de culpa e voz,
nova tentativa com o motivo e, se reprovar duas vezes, template. O verificador é um LLM barato (Gemini Flash Lite) quando o Jev
(TYPESAFE_API_KEY) não está disponível; a confiança < 0,65 manda a mensagem para revisão humana.

Gasto: log em outputs/custos_genai_v2.jsonl; teto TOTAL de US$ 2,00 (aborta). Piloto de 24 pedidos estima o custo antes do lote.
Saídas: outputs/cache/mensagens_30_09_v2.parquet (user_id, canal, resultado JSON) e a seção `genai_v2` do results.json.
Uso: PowerShell: $env:OPENROUTER_API_KEY=[Environment]::GetEnvironmentVariable('OPENROUTER_API_KEY','User'); python tools/pregerar_mensagens_v2.py
     --piloto  só o piloto e a estimativa; --retomar reaproveita o cache (padrão)
"""
import argparse
import hashlib
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from vitaliza import llm, viz  # noqa: E402
from vitaliza import mensagens as M  # noqa: E402

TAREFA = "genai_v2"
TETO_USD = 2.0
CAMBIO = 5.5
SAIDA = REPO / "outputs" / "cache" / "mensagens_30_09_v2.parquet"
LOG = REPO / "outputs" / "custos_genai_v2.jsonl"
VERIFICADOR = "gemini"
SCHEMA_VER = {"type": "object", "additionalProperties": False, "required": ["culpa_ou_sensivel", "voz_da_marca", "confianca"],
              "properties": {"culpa_ou_sensivel": {"type": "boolean"}, "voz_da_marca": {"type": "boolean"}, "confianca": {"type": "number"}}}
_trava = threading.Lock()


class TetoAtingido(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------ dados e seleção
def carregar() -> pd.DataFrame:
    c = pd.read_parquet(REPO / "app" / "data" / "carteira_app.parquet")
    s = pd.read_parquet(REPO / "outputs" / "cache" / "score_30_09.parquet")
    cols = [f"{p}{i}" for i in (1, 2, 3) for p in ("fator", "direcao")]
    c = c.merge(s[["user_id", *[x for x in cols if x in s]]], on="user_id", how="left", validate="1:1")
    c["faixa_risco"] = M.faixas_risco(c, "p_churn", "publico")
    return c


def selecionar(c: pd.DataFrame, fio: list[str], n_amostra: int = 600, semente: int = 42) -> pd.DataFrame:
    """Devolve as linhas selecionadas, com `_escopo` (primeiro grupo que pegou o cliente) na ordem de prioridade."""
    k = c[(c["acao"] == "contatar") & c["publico"].isin(["P1", "P2"])].copy()
    grupos = [("fio", k["user_id"].isin(fio)), ("cupom", k["acima_t_cupom"].fillna(False).astype(bool)),
              ("cs", k["e3"].fillna("").ne("")), ("whatsapp", k["e2"].fillna("").ne(""))]
    k["_escopo"] = ""
    for nome, m in grupos:
        k.loc[m & k["_escopo"].eq(""), "_escopo"] = nome
    resto = k[k["_escopo"].eq("")]
    frac = n_amostra / len(resto)
    est = resto.groupby(["segmento_nome", "fase"], dropna=False, group_keys=False).apply(
        lambda g: g.sample(min(len(g), max(1, round(len(g) * frac))), random_state=semente))
    est = est.sort_values("user_id").head(n_amostra) if len(est) >= n_amostra else pd.concat(
        [est, resto.drop(est.index).sample(n_amostra - len(est), random_state=semente)])
    est = est.head(n_amostra)
    k.loc[est.index, "_escopo"] = "amostra"
    ordem = {"fio": 0, "cupom": 1, "cs": 2, "whatsapp": 3, "amostra": 4}
    sel = k[k["_escopo"].ne("")].copy()
    sel["_o"] = sel["_escopo"].map(ordem)
    return sel.sort_values(["_o", "user_id"]).drop(columns="_o")


def pedidos(sel: pd.DataFrame) -> list[dict]:
    """Principal (e-mail) para todos; mais o canal do braço de teste (WhatsApp ou ligação) quando há."""
    out = []
    for _, r in sel.iterrows():
        out.append({"linha": r, "canal": r["canal"], "versao": "principal"})
        if r["canal_extra"] in ("whatsapp", "ligacao_cs"):
            out.append({"linha": r, "canal": r["canal_extra"], "versao": "canal_do_teste"})
    return out


# ------------------------------------------------------------------------------------------------ geração
def gasto() -> float:
    return llm.gasto_total(TAREFA)


def tom_de(user_id: str, persona: str, oferta: str) -> str:
    """Tom por rodízio determinístico entre as variantes compatíveis (o Jev, que escolhia, não está disponível)."""
    v = list(M.variantes_compativeis(persona, oferta))
    return v[int(hashlib.md5(user_id.encode()).hexdigest(), 16) % len(v)]


def verificar(msg: dict, persona: str) -> dict:
    """Verificador de culpa/dado sensível e de voz da marca (LLM barato). Falha de API → revisão humana."""
    estado = {"canal": msg.get("canal"), "assunto": msg.get("assunto") or "", "texto": msg.get("texto"), "cta": msg.get("cta"),
              "persona_do_destinatario": persona,
              "voz_da_marca": "Direta, animada sem gritar, sempre do lado de quem treina; verbos de movimento; números reais do treino; "
                              "frases curtas. Proibido: culpa, urgência falsa, promessa de resultado, jargão de dados, dado de saúde."}
    msgs = [{"role": "system", "content": "Você revisa mensagens de retenção do app Vitaliza. Responda só com o JSON pedido: "
                                          "culpa_ou_sensivel = true se a mensagem culpa a pessoa (cobra, aponta ausência ou queda, sugere que paga e não usa) "
                                          "ou cita dado sensível (saúde, lesão, peso, corpo, dinheiro da pessoa, dado pessoal além do primeiro nome); "
                                          "voz_da_marca = true se está na voz descrita; confianca = de 0 a 1 o quanto você tem certeza das duas respostas."},
            {"role": "user", "content": json.dumps(estado, ensure_ascii=False)}]
    try:
        r = llm.chamar(VERIFICADOR, msgs, TAREFA, json_schema=SCHEMA_VER, max_tokens=120, temperature=0.0, teto_usd=TETO_USD, extra_body=M.SEM_RACIOCINIO)
        j = r["json"]
        if not isinstance(j, dict):
            raise ValueError("json_invalido")
        conf = max(0.0, min(1.0, float(j["confianca"])))
        return {"ok_culpa": not j["culpa_ou_sensivel"], "ok_voz": bool(j["voz_da_marca"]), "confianca": conf, "revisar": conf < M.LIMIAR_CONFIANCA,
                "custo_usd": r["custo_usd"] or 0.0, "erro": None}
    except Exception as e:  # noqa: BLE001
        return {"ok_culpa": None, "ok_voz": None, "confianca": None, "revisar": True, "custo_usd": 0.0, "erro": str(e)[:160]}


def contexto(r) -> dict:
    """`contexto_do_modelo` do prompt: o do pipeline (segmento, gancho, fase, faixa, fatores) + score e percentil."""
    ctx = M.contexto_modelo(r)
    ctx["score_60d"] = round(float(r["p_churn"]), 3)
    ctx["percentil_no_publico"] = round(float(r["percentil_publico"]), 2)
    return ctx


def gerar_um(ped: dict) -> dict:
    """Uma mensagem: tom → texto → guardrails → verificador → (2ª tentativa) → template."""
    if gasto() >= TETO_USD:
        raise TetoAtingido(f"gasto US$ {gasto():.2f} >= teto US$ {TETO_USD:.2f}")
    t0 = time.perf_counter()
    r = ped["linha"]
    persona, plano = r["persona"], M.plano_de(r)
    oferta, canal = M.normalizar_oferta(r["oferta"], plano), M.normalizar_canal(ped["canal"])
    fts, ctx = M.fatos(r), contexto(r)
    tom = tom_de(r["user_id"], persona, oferta)
    custo, tentativas, correcao, final, guard, ver = 0.0, [], None, None, None, None
    if str(r.get("segmento")) in M.GANCHO_LEXICO:  # decisão 112: o gancho do segmento é obrigatório desde a 1ª tentativa
        from vitaliza import segmentos as _sg
        _seg = str(r.get("segmento"))
        correcao = [f"use na mensagem o gancho do segmento, sem citar o nome do segmento: {_sg.FICHA[_seg]['gancho']}"]
        if M.GANCHO_LEXICO[_seg]["evitar"]:
            correcao.append("não use estas palavras, que não combinam com quem é: " + ", ".join(w.strip() for w in M.GANCHO_LEXICO[_seg]["evitar"]))
        if _seg == "estudio":
            correcao.append("não fale em aulas nem em vídeos: isso é outra oferta; fale do desafio de frequência com a série nova de treinos em casa")
    for _ in range(2):
        g = M.gerar_texto("gpt", persona, tom, oferta, canal, plano, fts, TAREFA, correcao, TETO_USD, r["publico"], ctx)
        custo += g["custo_usd"]
        if g["msg"] is None:
            tentativas.append({"erro": g["erro"]})
            correcao = ["a resposta não veio no JSON pedido"]
            continue
        gd, motivos = M.checar_deterministico(g["msg"], oferta, canal, fts, plano)
        gd["json_valido"] = True
        ok_g, mot_g = M.checar_gancho_segmento(g["msg"], r.get("segmento"))  # decisão 112
        if ok_g is not None:
            gd["gancho_segmento"] = ok_g
            if not ok_g:
                motivos.append(mot_g)
        v = None
        if all(gd.values()):
            v = verificar(g["msg"], persona)
            custo += v["custo_usd"]
            gd["verif_sem_culpa"], gd["verif_voz"] = v["ok_culpa"], v["ok_voz"]
            if v["ok_culpa"] is False:
                motivos.append("o verificador apontou culpa ou dado sensível; escreva sem cobrar e sem dado sensível")
            if v["ok_voz"] is False:
                motivos.append("o verificador apontou que o texto foge da voz da marca")
        tentativas.append({"guardrails": gd, "motivos": motivos})
        if all(x is not False for x in gd.values()):
            final, guard, ver = g["msg"], gd, v
            break
        correcao = motivos
    origem = "llm" if final is not None else "template"
    if final is None:
        final = M.template(oferta, canal)
        guard, _ = M.checar_deterministico(final, oferta, canal, fts, plano)
        guard["json_valido"] = True
    revisar = bool(ver and ver["revisar"]) or (origem == "llm" and ver is None)
    return {"user_id": r["user_id"], "versao": ped["versao"], "escopo": r["_escopo"], "persona": persona, "plano": plano, "oferta": oferta, "canal": canal,
            "fila": r["fila"], "experimento": " + ".join(x for x in (r["e1"], r["e2"], r["e3"]) if isinstance(x, str) and x), "p_churn": float(r["p_churn"]),
            "assunto": final.get("assunto") or "", "texto": final["texto"], "cta": final.get("cta", ""), "roteiro": final.get("roteiro"),
            "emojis": M.emojis(final["texto"]), "contexto_modelo": ctx, "fatos": fts, "tom": tom if origem == "llm" else "template seguro",
            "guardrails": guard, "revisar_humano": revisar, "aprovado_1a": bool(tentativas and "guardrails" in tentativas[0]
                                                                                  and all(x is not False for x in tentativas[0]["guardrails"].values())),
            "n_tentativas": len(tentativas), "origem": origem, "ver_confianca": ver["confianca"] if ver else None,
            "ver_modelo": llm.MODELOS[VERIFICADOR] if ver else None, "modelo": llm.MODELOS["gpt"], "prompt": "v3 + score e percentil",
            "custo_usd": round(custo, 7), "latencia_s": round(time.perf_counter() - t0, 3)}


def chave(ped: dict) -> str:
    return f'{ped["linha"]["user_id"]}|{M.normalizar_canal(ped["canal"])}'


def gravar(res: dict) -> None:
    # colunas planas (consultas, testes de guardrail) + `resultado` com o JSON completo (o app lê este)
    linhas = [{"user_id": r["user_id"], "canal": r["canal"], "versao": r["versao"], "escopo": r["escopo"], "oferta": r["oferta"], "tom": r["tom"],
               "assunto": r["assunto"], "texto": r["texto"], "cta": r["cta"], "origem": r["origem"], "revisar_humano": r["revisar_humano"],
               "aprovado_1a": r["aprovado_1a"], "n_tentativas": r["n_tentativas"], "custo_usd": r["custo_usd"],
               "resultado": json.dumps(r, ensure_ascii=False, default=str)} for r in res.values()]
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(linhas).to_parquet(SAIDA, index=False)


def carregar_cache() -> dict:
    if not SAIDA.exists():
        return {}
    return {f'{r.user_id}|{r.canal}': json.loads(r.resultado) for r in pd.read_parquet(SAIDA).itertuples()}


# ------------------------------------------------------------------------------------------------ estatísticas
def estatisticas(res: dict, sel: pd.DataFrame, n_pedidos: int, inicio: str) -> dict:
    d = pd.DataFrame(res.values())
    n = len(d)
    custo = float(d["custo_usd"].sum())
    taxas = {}
    for r in res.values():
        for k, v in (r["guardrails"] or {}).items():
            taxas.setdefault(k, []).append(v)
    por_regra = {k: float(np.mean([bool(x) for x in v if x is not None])) for k, v in taxas.items() if any(x is not None for x in v)}
    llm_ok = d[d["origem"] == "llm"]
    return {
        "fonte": "tools/pregerar_mensagens_v2.py (prompt v3 + score e percentil; carteira v2 de 30/09)", "gerado_em": inicio, "teto_total_usd": TETO_USD,
        "modelo_texto": llm.MODELOS["gpt"], "verificador": llm.MODELOS[VERIFICADOR] + " (Jev indisponível: sem TYPESAFE_API_KEY neste ambiente)",
        "tom": "rodízio determinístico entre as variantes compatíveis com a persona e a oferta (no lugar da escolha do Jev)",
        "n_clientes": int(d["user_id"].nunique()), "n_mensagens": n, "n_pedidos_planejados": n_pedidos,
        "por_escopo": sel["_escopo"].value_counts().to_dict(), "por_versao": d["versao"].value_counts().to_dict(),
        "por_canal": d["canal"].value_counts().to_dict(), "por_oferta": d["oferta"].value_counts().to_dict(),
        "aprovacao_1a": float(d["aprovado_1a"].mean()), "aprovacao_final_llm": float((d["origem"] == "llm").mean()),
        "taxa_template": float((d["origem"] == "template").mean()), "n_template": int((d["origem"] == "template").sum()),
        "revisar_humano": float(d["revisar_humano"].mean()), "n_revisar_humano": int(d["revisar_humano"].sum()),
        "tentativas_media": float(d["n_tentativas"].mean()), "verificador_confianca_media": float(llm_ok["ver_confianca"].dropna().mean()),
        "custo_total_usd": custo, "custo_por_mil_usd": custo / n * 1000, "custo_por_mil_brl": custo / n * 1000 * CAMBIO,
        "gasto_log_usd": gasto(), "lat_p50_s": float(d["latencia_s"].median()), "guardrails_final": por_regra,
        "cobertura": "demais contatos (e o R) usam o modelo de mensagem do segmento (template seguro por oferta × canal)",
        "arquivo": "outputs/cache/mensagens_30_09_v2.parquet", "log": "outputs/custos_genai_v2.jsonl"}


# ------------------------------------------------------------------------------------------------ principal
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--piloto", action="store_true", help="só o piloto e a estimativa")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--regerar-gancho", action="store_true",
                    help="refaz só o que falha no gancho do segmento, o 'Em pausa' e o que a carteira nova invalidou")
    ap.add_argument("--teto-extra", type=float, default=0.80, help="teto da regeração, em US$ além do gasto já feito")
    ap.add_argument("--simular", action="store_true", help="só conta o que seria refeito (sem chamar a API)")
    a = ap.parse_args()
    if a.regerar_gancho:
        return regerar_gancho(a)
    llm.LOG = LOG
    inicio = datetime.now().isoformat(timespec="seconds")
    c = carregar()
    fio = [x["user_id"] for x in json.loads((REPO / "app" / "data" / "results_app.json").read_text(encoding="utf-8"))["clientes"]["lista"]]
    sel = selecionar(c, fio)
    peds = pedidos(sel)
    res = carregar_cache()
    falta = [p for p in peds if chave(p) not in res]
    print(f"clientes {len(sel)} ({sel['_escopo'].value_counts().to_dict()}); pedidos {len(peds)}; no cache {len(peds) - len(falta)}; faltam {len(falta)}; gasto já feito US$ {gasto():.4f}", flush=True)
    if not falta:
        print("nada a gerar")
        gravar(res)
    else:
        # piloto: 24 pedidos espalhados pelos escopos, para estimar custo e aprovação antes do lote
        idx = np.linspace(0, len(falta) - 1, min(24, len(falta))).astype(int)
        piloto = [falta[i] for i in sorted(set(idx))]
        with ThreadPoolExecutor(a.workers) as ex:
            for r in ex.map(gerar_um, piloto):
                res[f'{r["user_id"]}|{r["canal"]}'] = r
        gravar(res)
        custo_p = np.mean([res[chave(p)]["custo_usd"] for p in piloto])
        restantes = [p for p in falta if chave(p) not in res]
        est = gasto() + custo_p * len(restantes)
        print(f"piloto: {len(piloto)} msgs, custo médio US$ {custo_p:.6f}, aprovação 1ª {np.mean([res[chave(p)]['aprovado_1a'] for p in piloto]):.0%}, "
              f"revisão {np.mean([res[chave(p)]['revisar_humano'] for p in piloto]):.0%}; estimativa do lote US$ {est:.2f} (+10% = {est * 1.1:.2f})", flush=True)
        if est * 1.1 > TETO_USD:
            sys.exit(f"estimativa com margem passa do teto de US$ {TETO_USD:.2f}; não rodei o lote")
        if not a.piloto:
            feitos = 0
            try:
                with ThreadPoolExecutor(a.workers) as ex:
                    for r in ex.map(gerar_um, restantes):
                        res[f'{r["user_id"]}|{r["canal"]}'] = r
                        feitos += 1
                        if feitos % 250 == 0:
                            gravar(res)
                            print(f"  {feitos}/{len(restantes)} · gasto US$ {gasto():.4f}", flush=True)
            except TetoAtingido as e:
                print("TETO ATINGIDO, parei:", e, flush=True)
            gravar(res)
    st = estatisticas(res, sel, len(peds), inicio)
    if not a.piloto:
        viz.record("genai_v2", st)
        viz.merge_results()
    print(json.dumps({k: v for k, v in st.items() if k not in ("guardrails_final", "fonte", "tom", "cobertura")}, ensure_ascii=False, indent=1))


def regerar_gancho(a) -> None:
    """Regeração dirigida (decisão 112): refaz só as mensagens que (1) falham no gancho do segmento, (2) são do segmento
    'Em pausa' (gancho reescrito) ou (3) ficaram com a oferta errada na carteira nova; apaga as de quem saiu do escopo
    ou do canal. Teto: gasto já feito + `teto_extra`."""
    global TETO_USD
    llm.LOG = LOG
    inicio = datetime.now().isoformat(timespec="seconds")
    TETO_USD = gasto() + a.teto_extra
    c = carregar()
    fio = [x["user_id"] for x in json.loads((REPO / "outputs" / "results.json").read_text(encoding="utf-8"))["clientes"]["lista"]]
    sel = selecionar(c, fio)
    linhas = {r["user_id"]: r for _, r in sel.iterrows()}
    res = carregar_cache()
    refazer, remover = [], []
    for k, msg in list(res.items()):
        uid, canal = k.split("|")
        r = linhas.get(uid)
        if r is None:
            remover.append((k, "saiu do escopo"))
            continue
        validos = {M.normalizar_canal(r["canal"])}
        if r["canal_extra"] in ("whatsapp", "ligacao_cs"):
            validos.add(M.normalizar_canal(r["canal_extra"]))
        if canal not in validos:
            remover.append((k, "canal mudou"))
            continue
        oferta = M.normalizar_oferta(r["oferta"], M.plano_de(r))
        motivo = None
        if msg.get("oferta") != oferta:
            motivo = "oferta mudou"
        elif str(r.get("segmento")) == "pausa":
            motivo = "gancho do 'Em pausa' reescrito"
        elif M.checar_gancho_segmento(msg, r.get("segmento"))[0] is False:
            motivo = "falha no gancho do segmento"
        if motivo:
            refazer.append(({"linha": r, "canal": canal, "versao": msg.get("versao", "principal")}, motivo))
    prioridade = {"oferta mudou": 0, "gancho do 'Em pausa' reescrito": 1, "falha no gancho do segmento": 2}
    refazer.sort(key=lambda x: prioridade[x[1]])
    for k, _ in remover:
        res.pop(k)
    sem_msg = [u for u in linhas if not any(kk.startswith(u + "|") for kk in res)]
    print(f"refazer {len(refazer)} ({pd.Series([m for _, m in refazer]).value_counts().to_dict()}); remover {len(remover)}; "
          f"clientes do escopo sem mensagem (ficam com template) {len(sem_msg)}; teto US$ {TETO_USD:.2f}", flush=True)
    custo_med = float(pd.DataFrame(res.values())["custo_usd"].mean()) if res else 0.0005
    print(f"custo médio por mensagem US$ {custo_med:.6f}; estimativa US$ {len(refazer) * custo_med:.3f}", flush=True)
    if a.simular:
        return
    if len(refazer) * custo_med * 1.2 > a.teto_extra:
        refazer = refazer[: int(a.teto_extra / (custo_med * 1.2))]
        print(f"cortei para {len(refazer)} pedidos para caber no teto", flush=True)
    feitos, gasto0 = [], gasto()
    try:
        with ThreadPoolExecutor(a.workers) as ex:
            for (ped, mot), r in zip(refazer, ex.map(gerar_um, [p for p, _ in refazer])):
                r["motivo_regeracao"] = mot
                res[f'{r["user_id"]}|{r["canal"]}'] = r
                feitos.append(r)
    except TetoAtingido as e:
        print("TETO ATINGIDO, parei:", e, flush=True)
    gravar(res)
    peds = pedidos(sel)
    st = estatisticas(res, sel, len(peds), inicio)
    dfx = pd.DataFrame(feitos)
    st["regeracao_gancho"] = {
        "decisao": "112", "gerado_em": inicio, "teto_extra_usd": a.teto_extra, "custo_usd": gasto() - gasto0,
        "n_refeitas": len(feitos), "por_motivo": pd.Series([m for _, m in refazer[:len(feitos)]]).value_counts().to_dict(),
        "n_removidas": len(remover), "removidas_por_motivo": pd.Series([m for _, m in remover]).value_counts().to_dict(),
        "clientes_sem_mensagem_template": len(sem_msg),
        "gancho_ok_nas_refeitas": float(np.mean([bool((x.get("guardrails") or {}).get("gancho_segmento", True)) for x in feitos])) if feitos else None,
        "origem_template_nas_refeitas": float((dfx["origem"] == "template").mean()) if len(dfx) else None}
    todas_gancho = [M.checar_gancho_segmento(m, linhas[m["user_id"]].get("segmento"))[0] for m in res.values() if m["origem"] == "llm"]
    st["gancho_segmento_ok_llm"] = float(np.mean([x for x in todas_gancho if x is not None])) if todas_gancho else None
    viz.record("genai_v2", st)
    viz.merge_results()
    print(json.dumps(st["regeracao_gancho"], ensure_ascii=False, indent=1), "gancho ok nas mensagens da IA:", st["gancho_segmento_ok_llm"])


if __name__ == "__main__":
    main()
