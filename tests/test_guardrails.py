"""Camada determinística dos guardrails das mensagens de retenção (sem API e sem data room)."""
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
