"""Widgets do app (anywidget): o que precisa de interação no navegador, sem ida ao servidor a cada clique.

- `Clientes`: seletor de cliente (destaques, busca, filtros pela decisão da regra, sorteio e cartões paginados).
- `Canal`: canal da mensagem (e-mail, WhatsApp, push; ligação quando o cliente está nesse teste).
- `Ir`: botão da capa que abre a aba "Cliente".
O Python manda os dados uma vez; o JavaScript (js/*.js) só desenha e devolve a escolha.
"""
from pathlib import Path

import anywidget
import traitlets

JS = Path(__file__).parent / "js"

# decisão da regra em uma etiqueta curta e num grupo de filtro (ordem = ordem dos filtros na tela)
FILTROS = [("todos", "Todos"), ("cupom", "Cupom por e-mail"), ("desafio", "Desafio por e-mail"), ("whatsapp", "Teste de WhatsApp"),
           ("ligacao", "Teste de ligação"), ("religamento", "E-mail de religamento"), ("silencio", "Silêncio"), ("comparacao", "Grupo de comparação"),
           ("sem", "Sem contato")]


def decisao_curta(r) -> tuple[str, str]:
    """(etiqueta, grupo do filtro) da decisão da regra para um assinante."""
    acao, oferta, extra = r["acao"], str(r["oferta"]), r.get("canal_extra")
    if acao == "contatar":
        if extra == "ligacao_cs":
            return ("cupom + ligação" if oferta == "cupom" else "desafio + ligação"), "ligacao"
        if extra == "whatsapp":
            return ("cupom + WhatsApp" if oferta == "cupom" else "desafio + WhatsApp"), "whatsapp"
        if oferta == "cupom":
            return "cupom por e-mail", "cupom"
        if oferta == "religamento":
            return "e-mail de religamento", "religamento"
        return "desafio por e-mail", "desafio"
    if acao == "deixar quieto":
        return "silêncio", "silencio"
    if acao == "holdout":
        return "grupo de comparação", "comparacao"
    return "sem contato", "sem"


class Clientes(anywidget.AnyWidget):
    """Seletor de cliente em pt-BR (`js/clientes.js`)."""
    _esm = JS / "clientes.js"
    _css = JS / "clientes.css"
    dados = traitlets.Dict().tag(sync=True)
    selecionado = traitlets.Unicode("").tag(sync=True)


class Canal(anywidget.AnyWidget):
    """Seletor segmentado do canal da mensagem (`js/canal.js`)."""
    _esm = JS / "canal.js"
    _css = JS / "clientes.css"
    opcoes = traitlets.List().tag(sync=True)
    canal = traitlets.Unicode("email").tag(sync=True)


class Carteira3D(anywidget.AnyWidget):
    """A carteira em 3D (`js/carteira3d.js`): posição = score, pilha = quantos têm aquele score, cor = decisão da regra."""
    _esm = JS / "carteira3d.js"
    _css = JS / "clientes.css"
    dados = traitlets.Dict().tag(sync=True)
    grupos = traitlets.List().tag(sync=True)
    cortes = traitlets.List().tag(sync=True)
    destaque = traitlets.Int(-1).tag(sync=True)
    rotulo_destaque = traitlets.Unicode("").tag(sync=True)
    titulo = traitlets.Unicode("").tag(sync=True)
    sub = traitlets.Unicode("").tag(sync=True)
    altura = traitlets.Int(420).tag(sync=True)


class Ir(anywidget.AnyWidget):
    """Botão que abre uma aba do app pelo nome (`js/ir.js`)."""
    _esm = JS / "ir.js"
    _css = JS / "clientes.css"
    rotulo = traitlets.Unicode("Abrir").tag(sync=True)
    aba = traitlets.Unicode("Cliente").tag(sync=True)


_HISTORIA = {"cupom": ("Alto risco, recebe o cupom", "mensal recém-chegado, com prova marcada: o caso em que o desconto se paga"),
             "só desafio": ("Risco baixo, só o desafio", "rotina firme: um cupom aqui seria desconto dado a quem já ia ficar"),
             "silêncio": ("Fica em silêncio", "anual parado: em agosto, qualquer mensagem aumentou o desligamento")}


def clientes(D, n_linhas: int = 4000) -> Clientes:
    """Seletor com os clientes em destaque e até `n_linhas` assinantes: todos os que têm mensagem pré-gerada, depois os de maior risco."""
    fio = []
    for i, f in enumerate(D.FIO):
        r = D.cliente(f["user_id"])
        titulo, sub = _HISTORIA.get(f["papel"], (f["papel"], f["persona"]))
        p = None if r is None or r["p_churn"] != r["p_churn"] else round(float(r["p_churn"]), 2)
        fio.append({"id": f["user_id"], "rotulo": f"Cliente {i + 1} · {f['segmento']}", "titulo": titulo, "sub": sub, "score": p})
    c = D.CART.assign(tem_msg=D.CART["user_id"].isin(set(D.MSG)))
    grupo_de = {u: decisao_curta(r) for u, r in zip(D.CART["user_id"], D.CART.to_dict("records"))}
    contagem = {k: 0 for k, _ in FILTROS}
    for _, g in grupo_de.values():
        contagem[g] += 1
    contagem["todos"] = len(c)
    c = c.sort_values(["tem_msg", "p_churn"], ascending=[False, False]).head(n_linhas).sort_values("p_churn", ascending=False, na_position="last")
    linhas = [[r.user_id, r.segmento_nome, r.persona, "plano " + ("anual" if r.plano == "anual" else "mensal"), grupo_de[r.user_id][0],
               None if r.p_churn != r.p_churn else round(float(r.p_churn), 2), grupo_de[r.user_id][1]] for r in c.itertuples()]
    na_lista = {k: 0 for k, _ in FILTROS}
    for l in linhas:
        na_lista[l[6]] += 1
    na_lista["todos"] = len(linhas)
    filtros = [[k, rot, na_lista[k]] for k, rot in FILTROS if na_lista[k]]
    return Clientes(dados={"fio": fio, "linhas": linhas, "filtros": filtros, "total": contagem}, selecionado=D.FIO[0]["user_id"])


_CANAL_ROT = {"email": "E-mail", "whatsapp": "WhatsApp", "push": "Push", "ligacao_cs": "Ligação"}


def canais_de(r) -> list[dict]:
    """Canais oferecidos para um assinante contatado: o da regra primeiro, o do teste (se houver) e as prévias."""
    extra = r.get("canal_extra") if isinstance(r.get("canal_extra"), str) else None
    ops = [{"id": "email", "rotulo": _CANAL_ROT["email"], "selo": "canal da regra"}]
    if extra == "whatsapp":
        ops.append({"id": "whatsapp", "rotulo": _CANAL_ROT["whatsapp"], "selo": "canal do teste"})
    else:
        ops.append({"id": "whatsapp", "rotulo": _CANAL_ROT["whatsapp"], "selo": "prévia"})
    ops.append({"id": "push", "rotulo": _CANAL_ROT["push"], "selo": "dia 3 da regra"})
    if extra == "ligacao_cs":
        ops.append({"id": "ligacao_cs", "rotulo": _CANAL_ROT["ligacao_cs"], "selo": "canal do teste"})
    return ops


def canal(r) -> Canal:
    return Canal(opcoes=canais_de(r), canal="email")


# cor de cada decisão no painel 3D (sobre o fundo escuro; contraste conferido)
_COR3D = {"desafio": ("desafio por e-mail", "#1FD69B"), "cupom": ("cupom por e-mail", "#FFD25E"), "whatsapp": ("teste de WhatsApp", "#7C96FF"),
          "ligacao": ("teste de ligação", "#C9A2FF"), "religamento": ("e-mail de religamento", "#7FE3F0"), "silencio": ("silêncio", "#FF7563"),
          "comparacao": ("grupo de comparação", "#9AAAB8"), "sem": ("sem contato", "#5C7183")}


def carteira3d(D, titulo: str, sub: str, altura: int = 420) -> Carteira3D:
    """Painel 3D com todos os assinantes. O índice de `destaque` é a posição do assinante em `D.CART`."""
    from vitaliza.formatos import dec
    grupo = [decisao_curta(r)[1] for r in D.CART.to_dict("records")]
    score = [(-1 if p != p else int(round(float(p) * 1000))) for p in D.CART["p_churn"]]
    n = {k: grupo.count(k) for k in _COR3D}
    grupos = [{"id": k, "rotulo": rot, "cor": cor, "n": n[k]} for k, (rot, cor) in _COR3D.items() if n[k]]
    th = D.R["threshold"]
    cob, cup = th["cobertura"]["p_star_P1"], th["cupom"]["t_operacional"]
    cortes = [{"v": cob, "rotulo": f"desafio a partir de {dec(cob, 3)}", "cor": "#1FD69B", "lado": "esq"},
              {"v": cup, "rotulo": f"cupom a partir de {dec(cup, 2)}", "cor": "#FFD25E", "lado": "dir"}]
    return Carteira3D(dados={"s": score, "g": grupo}, grupos=grupos, cortes=cortes, titulo=titulo, sub=sub, altura=altura)


def posicao(D, user_id) -> int:
    """Índice do assinante em `D.CART` (-1 se não existe)."""
    if not hasattr(D, "_pos"):
        D._pos = {u: i for i, u in enumerate(D.CART["user_id"])}
    return D._pos.get(user_id, -1)
