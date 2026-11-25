"""Blocos de HTML compartilhados pelas telas (as classes `vz-*` estão em `custom.css`). Cada função devolve uma string."""
from html import escape

from vitaliza.formatos import num
from vitaliza.tema import C, FAIXA

CANAL_ROT = {"email": "E-mail", "e-mail": "E-mail", "push": "Push", "whatsapp": "WhatsApp", "ligacao_cs": "Ligação do time",
             "push+e-mail": "E-mail + push", "nenhum": "Sem contato"}
ACAO_ROT = {"contatar": "Contatar", "deixar quieto": "Silêncio (não perturbar)", "holdout": "Grupo de comparação (sem contato)",
            "deixar ir": "Sem contato", "não contatar": "Sem contato"}
_ICONES = {"E-mail": '<path d="M3 6h18v12H3z M3 7l9 6 9-6"/>', "Push": '<path d="M7 3h10v18H7z M11 18h2"/>',
           "WhatsApp": '<path d="M4 20l1.5-4A8 8 0 1 1 8 18.5z"/>',
           "Ligação do time": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
           "Sem contato": '<path d="M5 5l14 14 M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z"/>'}


def icone(nome, cor=None, tam=20):
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" stroke="{cor or C["vital_strong"]}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ICONES.get(nome, "")}</svg>')


def cabecalho(logo_svg: str, subtitulo: str, selos: list[str]) -> str:
    """Barra de marca (Asfalto) com o lockup reverso, o nome do app e selos de versão."""
    pills = "".join(f'<span class="vz-pill">{s}</span>' for s in selos)
    return (f'<header class="vz-top"><div class="vz-top-in"><div class="vz-logo">{logo_svg}</div>'
            f'<div class="vz-top-t"><b>Motor de retenção</b><span>{subtitulo}</span></div><div class="vz-pills">{pills}</div></div>'
            '<svg class="vz-rota" viewBox="0 0 420 70" preserveAspectRatio="none" aria-hidden="true"><path d="M6 56 C 90 56, 110 14, 190 20 S 300 62, 410 12" '
            f'fill="none" stroke="{C["vital"]}" stroke-width="7" stroke-linecap="round" opacity=".55"/><circle cx="6" cy="56" r="6" fill="{C["pulso"]}"/>'
            '<circle cx="410" cy="12" r="6.5" fill="none" stroke="#fff" stroke-width="3" opacity=".7"/></svg></header>')


def pergunta(n: int, titulo: str, sub: str) -> str:
    """Cabeçalho de aba: cada aba responde a uma pergunta (título = pergunta; subtítulo = o "e daí?")."""
    return (f'<div class="vz-q"><div class="vz-q-n">Pergunta {n} de 5</div><h1>{titulo}</h1><p>{sub}</p></div>')


def kpi(rotulo: str, valor: str, sub: str = "", destaque: bool = False, tom: str = "") -> str:
    v = f'<mark>{valor}</mark>' if destaque else valor
    return (f'<div class="vz-k {tom}"><div class="vz-k-t">{rotulo}</div><div class="vz-k-n">{v}</div>'
            f'<div class="vz-k-s">{sub}</div></div>')


def grade_kpis(*kpis: str) -> str:
    return f'<div class="vz-ks">{"".join(kpis)}</div>'


def cartao(titulo: str, corpo: str, cls: str = "", rotulo: str = "") -> str:
    r = f'<div class="vz-lbl">{rotulo}</div>' if rotulo else ""
    t = f'<h3>{titulo}</h3>' if titulo else ""
    return f'<section class="vz-card {cls}">{r}{t}{corpo}</section>'


def chip(txt: str, tom: str = "") -> str:
    return f'<span class="vz-chip {tom}">{txt}</span>'


def fonte(txt: str) -> str:
    return f'<div class="vz-src">{txt}</div>'


def selo_faixa(f) -> str:
    if f not in FAIXA:
        return chip("sem score", "")
    c, b = FAIXA[f]
    nome = {"alta": "alto", "média": "médio", "baixa": "baixo"}[f]
    return f'<span class="vz-tag" style="background:{b};color:{c}">risco {nome}</span>'


def medidor(nome: str, usado, teto, sub: str, fmt=num, cor=None) -> str:
    """Barra de uso contra um teto; sem teto vira só um número."""
    w = 100 if not teto else min(usado / teto, 1) * 100
    corb = cor or (C["pulso"] if teto and w >= 99.5 else C["vital"])
    n = f"{fmt(usado)} / {fmt(teto)}" if teto else fmt(usado)
    return (f'<div class="vz-m"><div class="vz-m-h">{icone(nome)}<span>{nome}</span></div><div class="vz-m-n">{n}</div>'
            f'<div class="vz-bar"><div style="--w:{w:.1f}%;background:{corb if teto else "#BFE9D8"}"></div></div><div class="vz-m-s">{sub}</div></div>')


def tabela(cabecalho: list[str], linhas: list[list[str]], classes: list[str] | None = None) -> str:
    """Tabela HTML simples (valores já formatados)."""
    cl = classes or [""] * len(cabecalho)
    th = "".join(f'<th class="{c}">{h}</th>' for h, c in zip(cabecalho, cl))
    tr = "".join("<tr>" + "".join(f'<td class="{c}">{v}</td>' for v, c in zip(l, cl)) + "</tr>" for l in linhas)
    return f'<table class="vz-t"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def barra_h(rotulo: str, v: float, vmax: float, texto: str, cor: str, atraso: float = 0.0, sub: str = "") -> str:
    """Barra horizontal que cresce da esquerda (animação CSS: o comprimento é a magnitude)."""
    w = 0 if not vmax else max(0, min(v / vmax, 1)) * 100
    s = f'<small>{sub}</small>' if sub else ""
    return (f'<div class="vz-bh"><div class="vz-bh-l">{rotulo}{s}</div><div class="vz-bh-b"><div style="--w:{w:.1f}%;--d:{atraso:.2f}s;background:{cor}"></div></div>'
            f'<div class="vz-bh-v">{texto}</div></div>')


def esc(s) -> str:
    return escape(str(s), quote=False)


def dobra_rot(V: dict, cod: str, longo: bool = True) -> str:
    """Nome único da dobra em todo o app, o do contrato: 'dobra 01/05', 'dobra 01/06', 'dobra 01/08 (controle)'."""
    return f'dobra {V["dobras"][cod]["nome"]}'


def precisao_variantes(R: dict) -> dict:
    """Leituras da precisão acima de t*. A de referência é `validacao.precisao_cupom.manchete` (média das 3 dobras, ponderada pelas saídas);
    enquanto o núcleo não a publica, usa a média de `validacao.cupom_dobras`."""
    V, cup = R["validacao"], R["threshold"]["cupom"]
    pc = V.get("precisao_cupom") or {}
    ag = V["cupom_dobras"]["agregado"]["precisao"]
    return {"canonica": pc.get("manchete", ag), "fonte_canonica": "média das três dobras, ponderada pelas saídas",
            "frase_oficial": pc.get("frase_oficial"), "esperada_carteira": pc.get("esperada_carteira_30_09"),
            "dobra_controle": pc.get("dobra_01_08_controle", V["cupom_dobras"]["por_dobra"][-1]["precisao"]),
            "politica_C": cup["validacao_arena"]["precisao"], "break_even": cup["precisao_break_even"],
            "meta_escalar": next((k["meta"] for k in R["roi_v2"].get("kpis", []) if k["kpi"].startswith("Precisão do cupom")), None)}


def frase_precisao(R: dict) -> str:
    """A frase oficial da precisão do cupom (do núcleo) ou, sem ela, uma que explica as leituras."""
    p = precisao_variantes(R)
    f = lambda v: f"{v * 100:.1f}".replace(".", ",") + "%"  # noqa: E731
    if p["frase_oficial"]:
        t = p["frase_oficial"]
        if p.get("meta_escalar") is not None:
            t = t.replace("(é a meta do KPI)", f"(é o valor esperado do KPI; a meta para escalar é {f(p['meta_escalar'])})")
        return t
    return (f'A precisão acima do corte do cupom tem mais de uma leitura, todas acima do ponto de equilíbrio de {f(p["break_even"])}: '
            f'<b>{f(p["canonica"])}</b> é a de referência ({p["fonte_canonica"]}); {f(p["politica_C"])} é a da política na dobra 01/08 (controle), que a aba 3 usa, e '
            f'{f(p["dobra_controle"])} é a mesma dobra recalculada no pré-registro das dobras: duas contas da mesma amostra pequena, com ponderação própria.')
