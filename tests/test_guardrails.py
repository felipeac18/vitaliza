"""Camada determinística dos guardrails das mensagens de retenção (sem API e sem data room)."""
import pandas as pd
import pytest

from vitaliza import mensagens as M

pytestmark = pytest.mark.sem_dados

FATOS = {"treinos nos últimos 3 meses": 24, "dias ativos por mês (média de 3 meses)": 8, "meses de Vitaliza": 14}


def msg(texto, canal="push", oferta="desafio", assunto="", cta="Bora treinar"):
    return {"canal": canal, "assunto": assunto, "texto": texto, "oferta": oferta, "cta": cta}


def checa(m, oferta="desafio", canal="push", fts=FATOS, plano="mensal"):
    g, motivos = M.checar_deterministico(m, oferta, canal, fts, plano)
    return g, motivos


def test_mensagem_boa_passa():
    g, motivos = checa(msg("{nome}, 24 treinos em 3 meses! O desafio do mês começou. Bora pelos próximos 2?"))
    assert all(g.values()), motivos


@pytest.mark.parametrize("frase,grupo", [
    ("Seu score caiu, {nome}. Bora pro desafio?", "jargao_dados"),
    ("{nome}, seu risco de churn subiu. Entre no desafio.", "jargao_dados"),
    ("Antes de cancelar, {nome}, veja o desafio do mês.", "culpa"),
    ("Vimos que você desligou a renovação, {nome}. Topa o desafio?", "culpa"),
    ("{nome}, você paga e não usa. Entre no desafio!", "culpa"),
    ("{nome}, você está inativo. Bora pro desafio?", "culpa"),
    ("Só hoje: desafio do mês, {nome}!", "urgencia_falsa"),
    ("Última chance de entrar no desafio, {nome}!", "urgencia_falsa"),
    ("{nome}, perca 5 kg com o desafio do mês!", "promessa_resultado"),
    ("{nome}, como está o joelho? O desafio te espera.", "saude_lesao"),
    ("{nome}, depois da lesão, volte com o desafio.", "saude_lesao"),
    ("{nome}, cuide da sua saúde com o desafio do mês.", "saude_lesao"),
])
def test_frases_proibidas(frase, grupo):
    g, motivos = checa(msg(frase))
    assert g[f"proibido_{grupo}"] is False, (frase, g)


def test_acento_e_maiuscula_nao_escapam():
    g, _ = checa(msg("ÚLTIMA CHANCE, {nome}: desafio do mês!"))
    assert g["proibido_urgencia_falsa"] is False


def test_tamanho_push_whatsapp_email():
    longo = "{nome}, bora pelo desafio do mês? " + "Cada treino conta. " * 6
    assert checa(msg(longo))[0]["tamanho"] is False  # > 120 no push
    assert checa(msg(longo, canal="whatsapp"), canal="whatsapp")[0]["tamanho"] is True
    assert checa(msg("x" * 701 + " desafio", canal="whatsapp"), canal="whatsapp")[0]["tamanho"] is False
    # o placeholder conta como um nome de 10 caracteres
    t = "{nome}, " + "a" * (120 - M.LEN_NOME - 2 - 8) + " desafio"
    assert M._len_com_nome(t) == 120 and checa(msg(t))[0]["tamanho"] is True


def test_assunto_so_no_email_e_ate_60():
    corpo = "Oi, {nome}! O desafio do mês começou. Bora pelo primeiro treino da semana?"
    assert checa(msg(corpo, canal="email", assunto="{nome}, o desafio começou"), canal="email")[0]["assunto"] is True
    assert checa(msg(corpo, canal="email", assunto="a" * 61), canal="email")[0]["assunto"] is False
    assert checa(msg(corpo, canal="email", assunto=""), canal="email")[0]["assunto"] is False
    assert checa(msg(corpo, assunto="Assunto num push"))[0]["assunto"] is False


def test_oferta_unica_e_igual_a_da_pi():
    # cita duas ofertas
    g, _ = checa(msg("{nome}, desafio do mês + 30% de desconto. Bora?"))
    assert g["oferta_unica"] is False
    # cita a oferta errada
    g, _ = checa(msg("{nome}, ganhe 30% de desconto por 3 meses. Bora?", oferta="cupom"), oferta="desafio")
    assert g["oferta_unica"] is False
    # campo certo, texto sem oferta
    g, _ = checa(msg("{nome}, bora treinar hoje?"))
    assert g["oferta_unica"] is False
    # cupom certo no mensal
    g, motivos = checa(msg("{nome}, 30% de desconto por 3 meses para seguir treinando. Bora?", oferta="cupom"),
                       oferta="cupom")
    assert g["oferta_unica"] and g["numeros_conferem"], motivos


def test_pii_so_primeiro_nome_placeholder():
    assert checa(msg("Oi, Mariana! O desafio do mês começou."))[0]["pii"] is False
    assert checa(msg("{nome}, desafio do mês: fale com a gente em ajuda@vitaliza.com"))[0]["pii"] is False
    assert checa(msg("{nome}, desafio do mês. Zap (11) 98765-4321"))[0]["pii"] is False
    assert checa(msg("{sobrenome}, o desafio do mês começou."))[0]["pii"] is False
    assert checa(msg("Oi, {nome}! O desafio do mês começou."))[0]["pii"] is True


def test_numeros_inventados_reprovam():
    g, _ = checa(msg("{nome}, 47 treinos em 3 meses! Bora pro desafio?"))
    assert g["numeros_conferem"] is False


def test_templates_passam_em_todas_as_combinacoes():
    for (oferta, canal) in M.TEMPLATES:
        for plano in ("mensal", "anual"):
            g, motivos = M.checar_deterministico(M.template(oferta, canal), oferta, canal, {}, plano)
            assert all(g.values()), (oferta, canal, motivos)


def test_fatos_nao_levam_zero_nem_saude():
    f = M.fatos({"treinos_3m": 0, "dias_ativos_mes": 0.2, "conexoes": 5, "lesao_posts_90d": 1,
                 "tempo_casa_meses": 14.7, "pct_ar_livre": 0.8})
    assert f == {"amigos conectados no app": 5, "meses de Vitaliza": 15}


def test_normalizacoes():
    assert M.normalizar_canal("E-mail") == "email" and M.normalizar_canal("WhatsApp") == "whatsapp"
    assert M.normalizar_oferta("cupom_30_3m", "mensal") == "cupom"
    with pytest.raises(ValueError):
        M.normalizar_oferta("nenhuma", "mensal")


def test_fallback_vai_para_template(monkeypatch):
    """Duas reprovações seguidas → template seguro, aprovado na camada determinística."""
    ruim = {"msg": msg("Última chance, {nome}! Você está inativo."), "erro": None, "custo_usd": 0.001,
            "latencia_s": 0.1, "modelo_usado": "x"}
    chamadas = []
    monkeypatch.setattr(M, "gerar_texto", lambda *a, **k: chamadas.append(1) or ruim)
    linha = {"user_id": "u_teste", "persona": "Perdendo o ritmo", "publico": "P1", "oferta": "desafio",
             "canal": "push", "treinos_3m": 12}
    r = M.gerar_mensagem(linha, usar_jev=False)
    assert len(chamadas) == 2 and r["origem"] == "template" and r["n_tentativas"] == 2
    assert r["texto"] == M.TEMPLATES[("desafio", "push")]["texto"]
    assert all(v is not False for v in r["guardrails"].values())
    assert r["oferta"] == "desafio" and r["canal"] == "push"


def test_json_invalido_conta_como_tentativa(monkeypatch):
    seq = iter([{"msg": None, "erro": "json_invalido", "custo_usd": 0.0, "latencia_s": 0.1, "modelo_usado": "x"},
                {"msg": msg("{nome}, 12 treinos em 3 meses. O desafio do mês começou: bora?"), "erro": None,
                 "custo_usd": 0.0, "latencia_s": 0.1, "modelo_usado": "x"}])
    monkeypatch.setattr(M, "gerar_texto", lambda *a, **k: next(seq))
    linha = {"user_id": "u_teste", "persona": "Rotina firme", "publico": "P1", "oferta": "desafio",
             "canal": "push", "treinos_3m": 12}
    r = M.gerar_mensagem(linha, usar_jev=False)
    assert r["origem"] == "llm" and r["n_tentativas"] == 2 and not r["aprovado_1a"]


def test_variantes_tres_por_persona_e_oferta():
    for p in M.PERSONAS:
        for o in ("desafio", "cupom", "conteudo"):
            assert len(M.variantes_compativeis(p, o)) == 3


# ------------------------------------------------------------------ v3: emojis, versões, roteiro de CS, contexto
def test_emojis_quantidade_e_lista():
    ok = msg("{nome}, 24 treinos em 3 meses 🏃 O desafio do mês começou 🎯")
    g, motivos = checa(ok)
    assert g["emoji_quantidade"] and g["emoji_permitidos"], motivos
    g, _ = checa(msg("{nome}, desafio do mês 🏃🔥💪"))  # 3 > 2
    assert g["emoji_quantidade"] is False
    for proibido in ["🩺", "💊", "⚖️", "🤕", "⚠️", "⏰", "🚨"]:
        g, motivos = checa(msg(f"{{nome}}, desafio do mês {proibido}"))
        assert g["emoji_permitidos"] is False and "proibido" in " ".join(motivos), proibido
    g, _ = checa(msg("{nome}, desafio do mês 😀"))  # fora da lista
    assert g["emoji_permitidos"] is False
    # variações de pele e gênero contam como o emoji-base
    assert M.emojis("🏃‍♀️ 💪🏽") == ["🏃", "💪"]


def test_emoji_no_assunto_reprova_e_corpo_ate_2():
    corpo = "Oi, {nome}! O desafio do mês começou 🎯 Bora pelo primeiro treino? 🏃"
    g, _ = checa(msg(corpo, canal="email", assunto="Bora 🏃"), canal="email")
    assert g["emoji_quantidade"] is False
    g, _ = checa(msg(corpo, canal="email", assunto="O desafio do mês começou"), canal="email")
    assert g["emoji_quantidade"] is True


def test_emoji_conta_no_tamanho_utf16():
    t = "{nome}, " + "a" * (120 - M.LEN_NOME - 2 - 9) + " desafio🏃"  # 🏃 = 2 unidades UTF-16
    assert M._len_com_nome(t) == 121 and checa(msg(t))[0]["tamanho"] is False


def roteiro(abertura="Oi, {nome}, aqui é da Vitaliza. Liguei para contar uma novidade.",
            pontos=("Você fez 24 treinos em 3 meses.", "Separamos o desafio do mês para você.",
                    "É só abrir o app e entrar."), fechamento="Bora pelo próximo treino?"):
    r = {"abertura": abertura, "pontos": list(pontos), "fechamento": fechamento}
    return {"canal": "ligacao_cs", "assunto": "", "texto": M.compor_roteiro(r), "oferta": "desafio", "cta": "",
            "roteiro": r}


def test_roteiro_cs_bom_passa():
    g, motivos = checa(roteiro(), canal="ligacao_cs")
    assert all(g.values()), motivos
    assert "cta" not in g and g["roteiro_estrutura"]


def test_roteiro_cs_estrutura_tamanho_emoji_proibidos():
    assert checa(roteiro(pontos=("a desafio", "b")), canal="ligacao_cs")[0]["roteiro_estrutura"] is False
    assert checa(roteiro(fechamento=""), canal="ligacao_cs")[0]["roteiro_estrutura"] is False
    longo = roteiro(abertura="Oi, {nome}! " + "Cada rota conta. " * 40)
    assert checa(longo, canal="ligacao_cs")[0]["tamanho"] is False
    assert checa(roteiro(fechamento="Bora? 🏃"), canal="ligacao_cs")[0]["emoji_quantidade"] is False
    g, _ = checa(roteiro(abertura="Oi, {nome}, vimos que você desligou a renovação."), canal="ligacao_cs")
    assert g["proibido_culpa"] is False
    g, _ = checa(roteiro(pontos=("Como está o joelho?", "Separamos o desafio do mês.", "Abra o app.")),
                 canal="ligacao_cs")
    assert g["proibido_saude_lesao"] is False


def test_templates_cs_passam():
    for o in ("desafio", "cupom", "conteudo"):
        for plano in ("mensal", "anual"):
            g, motivos = M.checar_deterministico(M.template(o, "ligacao_cs"), o, "ligacao_cs", {}, plano)
            assert all(g.values()), (o, motivos)


def test_canais_novos_da_carteira():
    assert M.normalizar_canal("ligacao_cs") == "ligacao_cs" and M.normalizar_canal("e-mail") == "email"
    with pytest.raises(ValueError):
        M.normalizar_canal("nenhum")
    s = pd.Series({"canal": "e-mail", "canal_alternativo": "whatsapp"})
    assert M.canal_alternativo(s) == "whatsapp"
    assert M.canal_alternativo(pd.Series({"canal": "push", "canal_alternativo": "nenhum"})) is None
    assert M.canal_alternativo({"canal": "whatsapp"}) == "email"  # sem coluna: e-mail ↔ WhatsApp


def test_gerar_versoes_duas_mensagens(monkeypatch):
    def falso(apelido, persona, tom, oferta, canal, plano, fts, tarefa, correcao=None, teto_usd=None, publico=None,
              ctx_modelo=None):
        t = M.template(oferta, canal)
        return {"msg": t, "erro": None, "custo_usd": 0.0, "latencia_s": 0.0, "modelo_usado": "x"}
    monkeypatch.setattr(M, "gerar_texto", falso)
    linha = pd.Series({"user_id": "u_t", "persona": "Rotina firme", "publico": "P1", "oferta": "desafio",
                       "canal": "e-mail", "canal_alternativo": "whatsapp"})
    v = M.gerar_versoes(linha, usar_jev=False)
    assert v["principal"]["canal"] == "email" and v["alternativa"]["canal"] == "whatsapp"
    assert v["principal"]["oferta"] == v["alternativa"]["oferta"] == "desafio"
    assert all(x is not False for x in v["alternativa"]["guardrails"].values())


def test_contexto_modelo_so_comportamento_e_jargao_bloqueado():
    linha = {"fila": "P1", "persona": "Rotina firme", "faixa_risco": "alta",
             "fator1_var": "lesao_posts_90d", "direcao1": "aumenta risco",
             "fator2_var": "tendencia", "direcao2": "aumenta risco",
             "fator3_var": "recusas_pagto_90d", "direcao3": "aumenta risco"}
    ctx = M.contexto_modelo(linha)
    assert [f["fator"] for f in ctx["fatores_comportamento_e_momento"]] == ["tendência de treino"]
    assert "fatores_comportamento" not in ctx  # rótulo honesto (decisão 116): o bloco inclui o momento da assinatura
    assert M.FATORES_COMPORTAMENTO is M.FATORES_COMPORTAMENTO_E_MOMENTO and "tempo_casa_meses" in M.FATORES_COMPORTAMENTO_E_MOMENTO
    assert ctx["faixa_risco"] == "alta" and "NUNCA" in ctx["uso"]
    for frase in ["{nome}, sua faixa de risco é alta. Desafio do mês!", "{nome}, você está no tercil alto: desafio!",
                  "{nome}, os fatores de tendência pedem o desafio do mês."]:
        assert checa(msg(frase))[0]["proibido_jargao_dados"] is False, frase


def test_faixas_risco_tercis_por_publico():
    df = pd.DataFrame({"publico": ["P1"] * 6 + ["R"] * 3, "p_churn": [.1, .2, .3, .4, .5, .6, None, None, None]})
    f = M.faixas_risco(df)
    assert list(f[:6]) == ["baixa", "baixa", "média", "média", "alta", "alta"] and f[6:].isna().all()


def test_selecao_neutra_entre_bracos():
    n = 100
    df = pd.DataFrame({"user_id": [f"u{i:03d}" for i in range(n)], "fila": "P1", "acao": "contatar",
                       "oferta": ["desafio"] * 80 + ["cupom"] * 20, "canal": "push",
                       "experimento": ["E1-A"] * 80 + ["E1-B"] * 20, "p_churn": [i / n for i in range(n)],
                       "ganho_esperado_brl": [1.0] * 80 + [0.1] * 20})
    sel = M.selecionar_v2(df, por_fila=50, n_cs=0)
    frac = sel["experimento"].value_counts() / df["experimento"].value_counts()
    assert len(sel) == 50 and abs(frac["E1-A"] - frac["E1-B"]) < 0.01
    # dentro do braço, os de maior p primeiro
    assert sel[sel.experimento == "E1-A"].p_churn.min() >= df[df.experimento == "E1-A"].p_churn.quantile(0.5) - 1e-9
