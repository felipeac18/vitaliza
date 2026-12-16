"""Testes do app em duas abas (app/vitaliza): dados, seletor, canal, gráfico da carteira, prompt dinâmico, geração ao vivo (com API simulada) e telas.

O app tem um pacote próprio chamado `vitaliza`, homônimo de `src/vitaliza`. Para não sombrear o pacote dos outros testes,
o pacote do app só existe dentro de uma fixture (por teste): ela guarda `sys.path` e os módulos `vitaliza*` já carregados,
importa os do app e, no fim, devolve tudo como estava. Nada muda na coleta.
"""
import importlib
import json
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
pytestmark = pytest.mark.sem_dados  # só precisam de app/data (versionado): rodam no CI sem o data room
pytest.importorskip("marimo")
pytest.importorskip("anywidget")
if not (APP / "data" / "results_app.json").exists():
    pytest.skip("rode python tools/export_app_data.py", allow_module_level=True)

MODULOS = ["dados", "formatos", "componentes", "glossario", "prompt", "genai", "redacao", "widgets", "risco",
           "telas.capa", "telas.ficha", "telas.rodape"]


def _do_pacote(nome: str) -> bool:
    return nome == "vitaliza" or nome.startswith("vitaliza.")


@contextmanager
def pacote_do_app():
    """Troca temporariamente `vitaliza` (src) pelo `vitaliza` do app e restaura no fim."""
    path_salvo = list(sys.path)
    mods_salvos = {m: sys.modules.pop(m) for m in [m for m in sys.modules if _do_pacote(m)]}
    sys.path.insert(0, str(APP))
    try:
        yield
    finally:
        for m in [m for m in sys.modules if _do_pacote(m)]:
            del sys.modules[m]
        sys.modules.update(mods_salvos)
        sys.path[:] = path_salvo


@pytest.fixture
def app():
    with pacote_do_app():
        mods = {n.split(".")[-1]: importlib.import_module(f"vitaliza.{n}") for n in MODULOS}
        assert Path(mods["dados"].__file__).resolve().is_relative_to(APP), "importou o pacote errado"
        mods["D"] = mods["dados"].carregar()
        yield SimpleNamespace(**mods)


class Sl:
    """Slider falso (só `.value`)."""
    def __init__(self, v):
        self.value = v


def _ctx(app, uid, canal=None):
    r = app.D.cliente(uid)
    resc = app.risco.criar_rescore(app.dados.DATA, app.D.MOD)
    sl = [Sl(int(r.get(c) or 0)) for c in ("dias_ult_mes_taxa", "posts_3m", "conexoes")]
    return app.ficha.calcular(app.D, uid, resc, *sl, canal)


def test_formatos(app):
    f = app.formatos
    assert f.brl(1234.5, 2) == "R$ 1.234,50" and f.pct(0.1234) == "12,3%" and f.brl_mil(-31300) == "−R$ 31,3 mil"  # R$ com espaço inseparável
    assert f.pp(0.034) == "+3,4 p.p." and f.dec(0.3) == "0,30" and f.num(14753) == "14.753"


def test_dados_batem_com_o_contrato(app):
    D = app.D
    res = D.R["politica_v2"]["carteira"]["resumo"]
    assert len(D.CART) == res["n"] == D.R["base"]["ativos_30_09"]
    assert D.CART["acao"].value_counts().to_dict() == res["por_acao"]
    assert len(D.FIO) == 3 and all(D.cliente(f["user_id"]) is not None for f in D.FIO)
    assert D.CART["faixa_risco"].notna().sum() == D.CART["p_churn"].notna().sum()


def _txt(v) -> str:
    return v.text if hasattr(v, "text") else str(v)


def test_prompt_dinamico_leva_segmento_score_e_variaveis(app):
    """Rubrica de Tecnologia: o prompt muda com o segmento, o score e as variáveis de cada cliente."""
    for fio in app.D.FIO:
        ctx = _ctx(app, fio["user_id"])
        if fio["decisao"]["acao"] != "contatar":
            assert ctx["pr"] is None
            continue
        pr = ctx["pr"]
        usuario = json.loads(pr["mensagens"][1]["content"])
        c = usuario["contexto_do_modelo"]
        assert c["score_60d"] == pytest.approx(round(fio["score"], 3)) and c["segmento_v3"] == fio["segmento"] and c["faixa_risco"] in ("alta", "média", "baixa")
        assert "fatores_comportamento_e_momento" in c and "fatores_comportamento" not in c
        assert usuario["fatos_do_treino"] and usuario["oferta"] == fio["decisao"]["oferta"]
        html = app.prompt.html_blocos(pr, app.D.R["genai"]["guardrails"]["taxa_por_regra"])
        for nome, _, _ in app.prompt.BLOCOS.values():
            assert nome in html
        assert "NUNCA citar" in html and pr["versao"] == app.redacao.VERSAO


def test_prompt_acompanha_o_canal_escolhido(app):
    uid = app.D.FIO[0]["user_id"]
    for canal in ("email", "whatsapp", "push"):
        pr = _ctx(app, uid, canal)["pr"]
        assert pr["canal"] == canal and pr["canal_regra"] == "email"
        assert json.loads(pr["mensagens"][1]["content"])["canal"] == canal


def test_score_ao_vivo_bate_com_a_carteira_e_com_os_clientes_fio(app):
    for fio in app.D.FIO:
        ctx = _ctx(app, fio["user_id"])
        assert ctx["p"] == pytest.approx(fio["score"], abs=1e-6)
        assert [f[0] for f in ctx["fatores"]], "sem fatores"


def _api_falsa(app, texto_a, texto_b, chamadas):
    """Simula o redator (duas candidatas) e o revisor (notas) sem chamar a rede."""
    def falso(apelido, msgs, tarefa, **k):
        chamadas.append(apelido)
        props = k["json_schema"]["schema"]["properties"] if "schema" in k["json_schema"] else k["json_schema"]["properties"]
        if "candidata_a" in props:
            c = lambda t, ang: {"angulo": ang, "assunto": "Seu cupom chegou", "texto": t, "cta": "Ativar meu cupom"}
            js = {"candidata_a": c(texto_a, "treinos"), "candidata_b": c(texto_b, "turma")}
        else:
            nota = {"naturalidade": 4, "especificidade": 4, "convite": 4, "voz": 4, "culpa_ou_sensivel": False, "comentario": "ok"}
            js = {k2: nota for k2 in props if k2 != "melhor"} | {"melhor": [k2 for k2 in props if k2 != "melhor"][0]}
        return {"json": js, "custo_usd": 0.0003, "latencia_s": 0.1, "modelo_usado": "simulado"}
    return falso


def test_geracao_ao_vivo_modo_demo_limite_teto_e_api_simulada(app, monkeypatch, tmp_path):
    g = app.genai
    ctx = _ctx(app, app.D.FIO[0]["user_id"], "email")
    pr = ctx["pr"]
    monkeypatch.setattr(g, "BASE", tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert g.gerar(pr, ctx["r"], 0)["status"] == "demo"
    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-de-teste")
    assert g.gerar(pr, ctx["r"], g.LIMITE_SESSAO)["status"] == "limite"
    n = pr["fatos"]["treinos nos últimos 3 meses"]
    boa = (f"Oi, {{nome}}! Foram {n} treinos nos últimos 3 meses, e isso merece um próximo passo.\n\n"
           "Seu cupom de 30% por 3 meses na assinatura mensal está pronto. Que tal chamar alguém da turma e marcar o treino da semana? 🏃")
    ruim = "Oi, {nome}! Não perca: ÚLTIMA CHANCE de não desistir. Seu risco de cancelar está alto."
    chamadas = []
    monkeypatch.setattr(app.redacao.llm, "chamar", _api_falsa(app, boa, ruim, chamadas))
    r = g.gerar(pr, ctx["r"], 0)
    assert r["status"] in ("ok", "revisar", "template"), r.get("aviso")
    assert r["mensagem"]["origem_app"] == "gerada agora" and [e["etapa"] for e in r["etapas"]][0] == "rascunhos"
    if r["status"] != "template":  # a candidata ruim nunca é entregue
        assert r["escolhida"] == "A" and r["candidatas"]["B"]["motivos"]
    html = app.ficha.painel_mensagem(app.D, pr, ctx["versoes"], r)
    assert "vz-rastro" in html and "[NOME CLIENTE]" in html and "{nome}" not in html
    # teto diário: com gasto acima do teto, não chama
    antes = len(chamadas)
    (tmp_path / "custos_app.jsonl").write_text(json.dumps({"quando": __import__("datetime").datetime.now().isoformat(), "custo_usd": 1.0}) + "\n")
    assert g.gerar(pr, ctx["r"], 0)["status"] == "teto" and len(chamadas) == antes


def test_ligacao_nao_gera_ao_vivo(app, monkeypatch):
    D = app.D
    uid = D.CART[(D.CART.acao == "contatar") & (D.CART.canal_extra == "ligacao_cs")].user_id.iloc[0]
    ctx = _ctx(app, uid, "ligacao_cs")
    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-de-teste")
    assert app.genai.gerar(ctx["pr"], ctx["r"], 0)["status"] == "demo"


def test_capa_e_ficha_renderizam(app):
    import marimo as mo
    D = app.D
    capa = _txt(app.capa.vista(D, mo.Html("b")))
    assert "14.753" in capa and "Como usar" in capa and "Plano de Intervenção" in capa
    for fio in D.FIO:
        ctx = _ctx(app, fio["user_id"])
        cima = _txt(app.ficha.detalhe(D, ctx, None, mo.Html("b"), mo.Html("s"), 0))
        baixo = _txt(app.ficha.mensagem(D, ctx, None))
        assert "vz-pass" in cima and "Ana" not in baixo.split()
        assert ("vz-duo" in baixo) == (ctx["pr"] is not None)
        assert ("Nenhuma mensagem" in baixo) == (ctx["pr"] is None)


def test_pacote_de_src_intacto_depois():
    """Depois do módulo, `vitaliza` volta a ser o de src (os outros testes dependem disso)."""
    import vitaliza
    assert not Path(vitaliza.__file__).resolve().is_relative_to(APP)


def test_ficha_do_r_contatado_mostra_o_religamento_e_holdout_nao_cala(app):
    D = app.D
    uid = D.CART[(D.CART.publico == "R") & (D.CART.acao == "contatar")].user_id.iloc[0]
    assert "religamento" in _txt(app.ficha.mensagem(D, _ctx(app, uid), None))
    uid2 = D.CART[(D.CART.acao == "holdout") & (D.CART.publico == "P1")].user_id.iloc[0]
    h = _txt(app.ficha.mensagem(D, _ctx(app, uid2), None))
    assert "Calar também" not in h and "grupo de comparação" in h


def test_resolver_sem_escolha_nao_mostra_ninguem(app):
    class W:  # seletor falso: só `.value` (dict de traits)
        def __init__(self, sel):
            self.value = {"selecionado": sel}
    assert app.ficha.resolver(app.D, W("")) == (None, None)
    uid, aviso = app.ficha.resolver(app.D, W("u_inexistente"))
    assert uid is None and "Não achei" in aviso
    assert app.ficha.resolver(app.D, W(app.D.FIO[1]["user_id"])) == (app.D.FIO[1]["user_id"], None)


def test_seletor_canal_e_grafico_da_carteira(app):
    D = app.D
    w = app.widgets.clientes(D)
    assert [f["id"] for f in w.dados["fio"]] == [f["user_id"] for f in D.FIO] and w.selecionado == D.FIO[0]["user_id"]
    assert len(w.dados["linhas"]) == 4000 and all(len(l) == 7 for l in w.dados["linhas"][:50])
    assert sum(n for k, n in w.dados["total"].items() if k != "todos") == len(D.CART)
    c = app.widgets.canal(D.cliente(D.FIO[0]["user_id"]))
    assert c.canal == "email" and {"email", "whatsapp", "push"} <= {o["id"] for o in c.opcoes}
    p3 = app.widgets.carteira(D, "t", "s")
    assert len(p3.dados["s"]) == len(p3.dados["g"]) == len(D.CART) == sum(g["n"] for g in p3.grupos)
    assert [round(c["v"], 2) for c in p3.cortes][1] == D.R["threshold"]["cupom"]["t_operacional"]
    assert app.widgets.posicao(D, D.FIO[0]["user_id"]) >= 0 and app.widgets.posicao(D, "u_nao_existe") == -1


def test_textos_em_portugues_simples(app):
    assert "risco alto" in app.componentes.selo_faixa("alta") and "risco alta" not in app.componentes.selo_faixa("alta")
    assert app.formatos.pl(1, "mês", "meses") == "1 mês" and app.formatos.pl(3, "mês", "meses") == "3 meses"
    h = app.glossario.humanizar("cupom acima de t* no teste E1-B com p*_cob e holdout")
    assert h.count("<abbr") == 4 and "decisão 30" not in h


def test_ficha_nao_quebra_para_cliente_com_texto_padrao_pre_gerado(app):
    ids = [u for u, vs in app.D.MSG.items() if any(json.loads(v).get("tom") == "template seguro" for v in vs)]
    assert ids, "sem cliente com template seguro no lote"
    for uid in ids[:5]:
        ctx = _ctx(app, uid)
        assert ctx["pr"] is not None and "vz-duo" in _txt(app.ficha.mensagem(app.D, ctx, None))


def test_redacao_do_app_e_copia_da_de_src():
    raiz = APP.parent
    assert (APP / "vitaliza" / "redacao.py").read_text(encoding="utf-8") == (raiz / "src" / "vitaliza" / "redacao.py").read_text(encoding="utf-8")


def test_veto_do_revisor_reescreve_e_revisor_reserva_entra(app, monkeypatch):
    """Veto ou nota baixa do revisor não vira texto-padrão: o redator reescreve com o comentário. Se o revisor
    principal falha (ex.: 404 de provedor), o reserva avalia e a mensagem sai sem revisão humana."""
    RD = app.redacao
    ctx = _ctx(app, app.D.FIO[0]["user_id"], "email")
    pr = ctx["pr"]
    n = pr["fatos"]["treinos nos últimos 3 meses"]
    boa = (f"Oi, {{nome}}! Foram {n} treinos nos últimos 3 meses, e isso merece um próximo passo.\n\n"
           "Seu cupom de 30% por 3 meses na assinatura mensal está pronto, para seguir no seu ritmo com a turma de sempre.\n\n"
           "Que tal chamar alguém da turma e marcar o treino da semana? É só ativar no app e escolher o dia que fica melhor para vocês. 🏃")
    chamadas, revisoes = [], []
    falso = _api_falsa(app, boa, boa, chamadas)

    def api(apelido, msgs, tarefa, **k):
        props = k["json_schema"]["properties"]
        if "candidata_a" in props:
            return falso(apelido, msgs, tarefa, **k)
        revisoes.append(apelido)
        if apelido == RD.REVISOR:
            raise RuntimeError("Error code: 404 - No endpoints found matching your data policy")
        r = falso(apelido, msgs, tarefa, **k)
        if len(revisoes) <= 2:  # primeira avaliação do reserva: veta tudo
            r["json"] = {k2: (v | {"culpa_ou_sensivel": True, "comentario": "cita dinheiro"} if isinstance(v, dict) else v) for k2, v in r["json"].items()}
        return r
    monkeypatch.setattr(RD.llm, "chamar", api)
    r = RD.gerar(pr["persona"], pr["tom"], pr["oferta"], pr["canal"], pr["plano"], pr["fatos"], "teste", pr.get("publico"), pr["ctx"],
                 pr.get("segmento_id"), pr.get("gancho"), msgs=pr["mensagens"])
    assert r["status"] == "ok" and not r["revisar_humano"], [(k, c["motivos"], len(c["texto"])) for k, c in r["candidatas"].items()]
    assert r["candidatas"][r["escolhida"]]["tentativa"] == 2
    assert any("o revisor vetou" in (c.get("motivo_revisor") or "") for c in r["candidatas"].values())
    assert revisoes[:2] == [RD.REVISOR, RD.REVISOR_RESERVA]  # 404 no principal: não repete, vai direto ao reserva
