"""Testes do app v2 (app/vitaliza): dados, grade do slider, pelotão, prompt dinâmico, geração ao vivo (com mock), telas e slot 3D.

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

MODULOS = ["dados", "formatos", "componentes", "glossario", "prompt", "genai", "widgets", "palco", "risco",
           "telas.carteira", "telas.ficha", "telas.corte", "telas.modelo", "telas.roi", "telas.rodape"]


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


def _ctx(app, uid):
    r = app.D.cliente(uid)
    resc = app.risco.criar_rescore(app.dados.DATA, app.D.MOD)
    sl = [Sl(int(r.get(c) or 0)) for c in ("dias_ult_mes_taxa", "posts_3m", "conexoes")]
    return app.ficha.calcular(app.D, uid, resc, *sl)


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


def test_grade_reproduz_a_matriz_do_contrato(app):
    th = app.D.R["threshold"]
    t = th["cupom"]["t_operacional"]
    g = next(x for x in app.D.GRADE["linhas"] if abs(x["t"] - t) < 1e-9)
    conf = th["matriz_confusao_t_star"]
    for k in ("vp", "fp", "fn", "vn"):
        assert g[f"n_{k}"] == pytest.approx(conf[k]["n"], abs=0.5)
    assert g["precisao"] == pytest.approx(th["cupom"]["validacao_arena"]["precisao"])
    assert g["lucro_decisao_brl"] == pytest.approx(conf["soma_brl"], abs=1)
    assert g["lucro_carteira_brl"] == pytest.approx(th["cupom"]["lucro_no_t_star_brl"], abs=1)
    # mais corte => menos clientes e mais precisão no trecho do cupom
    c = [x["clientes"] for x in app.D.GRADE["linhas"]]
    assert c == sorted(c, reverse=True)


def test_estado_do_pelotao_soma_a_carteira(app):
    e = app.dados.estado_pelotao(app.D.CART)
    assert e["n"] == len(e["score"]) == len(e["flags"]) == len(e["publico"])
    B, f = app.dados.BIT, e["flags"]
    cont = lambda b: sum(1 for x in f if x & b)  # noqa: E731
    res = app.D.R["politica_v2"]["carteira"]["resumo"]
    assert cont(B["contatar"]) == res["contatados"] and cont(B["cupom"]) == res["e1"]["E1-B"]
    assert cont(B["acima_t"]) == res["e1"]["E1-A"] + res["e1"]["E1-B"] and cont(B["holdout"]) == res["holdout"]
    assert cont(B["silencio"]) == res["deixar_quieto"] and cont(B["r"]) == res["deixar_ir_R"]
    assert cont(B["teste_canal"]) == res["e2"]["E2-WhatsApp"] + res["e2"]["E2-controle"] + res["e3"]["E3-ligação"] + res["e3"]["E3-controle"]


def test_telas_estaticas(app):
    import marimo as mo
    D = app.D
    for obj in (app.carteira.vista(D, mo.Html("x")), app.corte.vista(D, mo.Html("x")), app.modelo.vista(D), app.roi.vista(D), app.rodape.rodape()):
        assert obj is not None
    assert app.widgets.corte(D).dados["grade"] and app.widgets.pelotao(D).dados["n"] == len(D.CART)


def test_roi_le_o_regime_quando_o_nucleo_publica(app):
    assert app.roi._regime({}) == ""
    h = app.roi._regime({"regime": {"lucro_mensal_brl": 12345.0, "leitura": "mensal em regime"}}).replace(" ", " ")
    assert "R$ 12.345" in h and "mensal em regime" in h
    real = app.roi._regime(app.D.R["roi_v2"]).replace(" ", " ")  # formato publicado pelo núcleo (decisão 100+)
    lucro_mes = f'{app.D.R["roi_v2"]["regime"]["lucro_mes_brl"]:,.0f}'.replace(",", ".")  # lido do núcleo, não fixo
    assert "Lucro do mês" in real and f"R$ {lucro_mes}" in real


def test_prompt_dinamico_leva_segmento_score_e_variaveis(app):
    for fio in app.D.FIO:
        ctx = _ctx(app, fio["user_id"])
        if fio["decisao"]["acao"] != "contatar":
            assert ctx["pr"] is None
            continue
        pr = ctx["pr"]
        usuario = json.loads(pr["mensagens"][1]["content"])
        c = usuario["contexto_do_modelo"]
        assert c["score_60d"] == pytest.approx(round(fio["score"], 3)) and c["segmento_v3"] == fio["segmento"] and c["faixa_risco"] in ("alta", "média", "baixa")
        assert usuario["fatos_do_treino"] and usuario["oferta"] == fio["decisao"]["oferta"]
        html = app.prompt.html_blocos(pr, app.D.R["genai"]["guardrails"]["taxa_por_regra"])
        for nome, _, _ in app.prompt.BLOCOS.values():
            assert nome in html
        assert "NUNCA citar" in html


def test_score_ao_vivo_bate_com_a_carteira_e_com_os_clientes_fio(app):
    for fio in app.D.FIO:
        ctx = _ctx(app, fio["user_id"])
        assert ctx["p"] == pytest.approx(fio["score"], abs=1e-6)
        assert [f[0] for f in ctx["fatores"]], "sem fatores"


def test_geracao_ao_vivo_modo_demo_limite_e_mock(app, monkeypatch, tmp_path):
    g = app.genai
    ctx = _ctx(app, app.D.FIO[0]["user_id"])
    monkeypatch.setattr(g, "BASE", tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert g.gerar(ctx["pr"], ctx["r"], 0)["status"] == "demo"
    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-de-teste")
    assert g.gerar(ctx["pr"], ctx["r"], g.LIMITE_SESSAO)["status"] == "limite"
    chamadas = []
    pr = ctx["pr"]
    boa = {"canal": "email", "assunto": "Bora por um treino?", "oferta": pr["oferta"], "cta": "Começar o desafio",
           "texto": "Oi, {nome}! Você fez 9 treinos nos últimos 3 meses. Que tal ativar seu cupom de 30% por 3 meses e treinar hoje? 🏃"}

    def falso(*a, **k):
        chamadas.append(a)
        return {"json": boa, "custo_usd": 0.0003, "modelo_usado": "mock"}
    monkeypatch.setattr(g.llm, "chamar", falso)
    r = g.gerar(pr, ctx["r"], 0)
    assert len(chamadas) == 1 and r["status"] in ("ok", "reprovada") and r["mensagem"]["origem_app"] == "gerada agora"
    # teto diário: com gasto acima do teto, não chama
    (tmp_path / "custos_app.jsonl").write_text(json.dumps({"quando": __import__("datetime").datetime.now().isoformat(), "custo_usd": 1.0}) + "\n")
    assert g.gerar(pr, ctx["r"], 0)["status"] == "teto" and len(chamadas) == 1


def test_ficha_renderiza_para_os_tres_clientes_fio(app):
    import marimo as mo
    D = app.D
    for fio in D.FIO:
        ctx = _ctx(app, fio["user_id"])
        sims = mo.vstack([mo.Html("s")])
        v = app.ficha.detalhe(D, ctx, None, None, mo.Html("b"), sims, 0)
        assert v is not None


def test_slot_3d_usa_o_arquivo_do_palco_quando_existe(app, monkeypatch, tmp_path):
    D = app.D
    monkeypatch.setattr(app.palco, "MJS", tmp_path / "nao_existe.mjs")  # sem o arquivo do palco: painel 2D
    assert type(app.widgets.pelotao(D)).__name__ == "Pelotao"
    mjs = tmp_path / "widget_carteira.mjs"
    mjs.write_text("export default { render() {} }", encoding="utf-8")
    monkeypatch.setattr(app.palco, "MJS", mjs)
    w = app.widgets.pelotao(D)
    assert type(w).__name__ == "Palco3DMjs" and w.dados["n"] == len(D.CART)


def test_pacote_de_src_intacto_depois():
    """Depois do módulo, `vitaliza` volta a ser o de src (os outros testes dependem disso)."""
    import vitaliza
    assert not Path(vitaliza.__file__).resolve().is_relative_to(APP)


def test_mensagem_fora_do_escopo_diz_modelo_de_mensagem_do_segmento(app):
    ctx = _ctx(app, app.D.FIO[0]["user_id"])
    h = app.ficha.painel_mensagem(app.D, ctx["pr"], [], None, "nenhum")
    assert "modelo de mensagem do segmento" in h
    assert app.ficha._extra_do_teste([], "nenhum") is None
    wa = {"versao": "canal_do_teste", "canal": "whatsapp", "texto": "Oi {nome}", "oferta": "desafio", "guardrails": {}, "experimento": "E2-WhatsApp"}
    h2 = app.ficha.painel_mensagem(app.D, ctx["pr"], [wa], None, "whatsapp")
    assert "Canal do teste" in h2 and "WhatsApp" in h2


def test_ficha_do_r_contatado_mostra_a_mensagem_do_religamento_e_holdout_nao_cala(app):
    import marimo as mo
    D = app.D
    uid = D.CART[(D.CART.publico == "R") & (D.CART.acao == "contatar")].user_id.iloc[0]
    ctx = _ctx(app, uid)
    h = app.ficha.detalhe(D, ctx, None, None, mo.Html("b"), mo.Html("s"), 0)
    assert "religamento" in str(h.text if hasattr(h, "text") else h)
    uid2 = D.CART[(D.CART.acao == "holdout") & (D.CART.publico == "P1")].user_id.iloc[0]
    assert "Calar também" not in str(app.ficha.detalhe(D, _ctx(app, uid2), None, None, mo.Html("b"), mo.Html("s"), 0))


def test_resolver_outro_sem_escolha_nao_mostra_o_cliente_1(app):
    class W:  # seletor falso: só `.value` (dict de traits)
        def __init__(self, sel):
            self.value = {"selecionado": sel}
    uid, aviso = app.ficha.resolver(app.D, W(""))
    assert uid is None and aviso is None
    uid, aviso = app.ficha.resolver(app.D, W("u_inexistente"))
    assert uid is None and "Não achei" in aviso
    uid, aviso = app.ficha.resolver(app.D, W(app.D.FIO[1]["user_id"]))
    assert uid == app.D.FIO[1]["user_id"] and aviso is None


def test_seletor_de_clientes_tem_os_fio_e_a_lista(app):
    w = app.widgets.clientes(app.D)
    assert [f["id"] for f in w.dados["fio"]] == [f["user_id"] for f in app.D.FIO] and w.selecionado == app.D.FIO[0]["user_id"]
    assert 3000 <= len(w.dados["linhas"]) <= 3500 and all(len(l) == 8 for l in w.dados["linhas"][:50])


def test_textos_em_portugues_simples(app):
    D = app.D
    assert "risco alto" in app.componentes.selo_faixa("alta") and "risco alta" not in app.componentes.selo_faixa("alta")
    assert app.formatos.pl(1, "mês", "meses") == "1 mês" and app.formatos.pl(3, "mês", "meses") == "3 meses"
    h = app.glossario.humanizar("cupom acima de t* no teste E1-B com p*_cob e holdout")
    assert h.count("<abbr") == 4 and "decisão 30" not in h
    pelo = app.widgets.textos_pelotao(D)
    k = app.widgets.contagens(D.R)
    fora = D.R["politica_v2"]["quem_fica_de_fora"]  # lido do núcleo (o score v2 mudou o "abaixo de p*", decisão 107)
    assert k["r_parado"] == fora["R_parado_deixar_ir"] and k["p1_parado"] == fora["P1_parado"]
    assert k["abaixo"] == fora["abaixo_p_star_cobertura"] and k["r_ctrl"] == fora["R_controle_E4"]
    assert any("1.800" in p["titulo"] for p in pelo["passos"])


def test_prompt_usa_o_rotulo_fatores_de_comportamento_e_momento(app):
    pr = _ctx(app, app.D.FIO[0]["user_id"])["pr"]
    enviado = json.loads(pr["mensagens"][1]["content"])["contexto_do_modelo"]
    assert "fatores_comportamento_e_momento" in enviado and "fatores_comportamento" not in enviado
    html = app.prompt.html_blocos(pr, {})
    assert "fatores_comportamento_e_momento" in html and "momento da assinatura" in html


def test_ficha_nao_quebra_para_cliente_com_texto_padrao_pre_gerado(app):
    ids = [u for u, vs in app.D.MSG.items() if any(json.loads(v).get("tom") == "template seguro" for v in vs)]
    assert ids, "sem cliente com template seguro no lote"
    for uid in ids[:5]:
        assert _ctx(app, uid)["pr"] is not None
