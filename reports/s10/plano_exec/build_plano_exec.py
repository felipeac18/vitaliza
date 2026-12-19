"""Plano de Intervenção de Risco (Churn) · Vitaliza · S10 · versão EXECUTIVA (até 3 páginas A4).

Gera `Plano_de_Intervencao_Vitaliza.html`: autocontido, offline (fontes subset em base64), imprimível em A4.
Ordem: quem são as pessoas → o que fazer com cada grupo (playbook) → como aprendemos (testes) → quanto rende (ROI, KPIs)
→ quando (10 semanas) → como segmento, modelo e app se amarram. A explicação de tese, objeção e pedido é do Board Deck;
a conta inteira é do Excel. Aqui se repete o número, nunca a explicação.

Regra de ouro: nenhum número digitado. Todo número sai de `outputs/results.json` por chave (`R*`) ou é derivado de chaves
na hora (`der`); a chave vai no atributo `data-k` (passe o mouse). Chave faltante vira ⟨falta: chave⟩ e quebra o QA.

Uso: python build_plano_exec.py   ·   QA: python qa_plano_exec.py (tela 1440/1024/390 + PDF A4 temporário: ≤ 3 páginas)
Substitui o plano de 17 telas (movido para Suporte/Apoio S10/plano_17_telas_15-12/ em 15/12/2026).
"""
from __future__ import annotations

import base64
import html
import io
import json
import re
from pathlib import Path

from fontTools import subset as ft_subset
from fontTools.ttLib import TTFont

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[2]
RESULTS = REPO / "outputs" / "results.json"
FONTES = AQUI.parent / "decks" / "deck_engine" / "fonts"
LOGO = REPO.parent / "Marca Vitaliza" / "logos" / "vitaliza-lockup-color.svg"
SAIDA = AQUI / "Plano_de_Intervencao_Vitaliza.html"
QA = AQUI / "_qa"
APP = "https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba"

D = json.loads(RESULTS.read_text(encoding="utf-8"))
FALTANTES: list[str] = []
USADAS: set[str] = set()
_MISS = object()


# ------------------------------------------------------------------------------------------------ leitura por chave
def _resolve(obj, toks):
    if not toks:
        return obj
    for j in range(len(toks), 0, -1):                     # guloso: aceita chaves com ponto
        cand = ".".join(toks[:j])
        m = re.fullmatch(r"(.*?)((?:\[\d+\])*)", cand)
        base, idx = m.group(1), [int(i) for i in re.findall(r"\[(\d+)\]", m.group(2))]
        if isinstance(obj, dict) and base in obj:
            v = obj[base]
            try:
                for i in idx:
                    v = v[i]
            except (IndexError, TypeError, KeyError):
                continue
            r = _resolve(v, toks[j:])
            if r is not _MISS:
                return r
    return _MISS


def V(key: str):
    v = _resolve(D, key.split("."))
    if v is _MISS or v is None:
        if key not in FALTANTES:
            FALTANTES.append(key)
        return None
    USADAS.add(key)
    return v


def OPT(key):
    v = _resolve(D, key.split("."))
    if v is _MISS or v is None:
        return None
    USADAS.add(key)
    return v


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def fnum(v: float, d: int = 0) -> str:
    s = f"{abs(v):,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if v < 0 and round(abs(v), d) != 0 else "") + s


def _span(txt, key):
    return f'<span class="k" data-k="{esc(key)}" title="results.json · {esc(key)}">{txt}</span>'


def _fmt(key, f):
    v = V(key)
    return f'<span class="miss">⟨falta: {esc(key)}⟩</span>' if v is None else _span(f(v), key)


def brl_txt(v: float, mil: bool | None = None, d: int = 0) -> str:
    if abs(v) < 0.005:
        return "R$\u00a00"
    if mil is None:
        mil = abs(v) >= 10000
    s = fnum(abs(v) / 1000, 1) + "\u00a0mil" if mil else fnum(abs(v), d)
    return ("−" if v < 0 else "") + "R$\u00a0" + s


RN = lambda k, d=0: _fmt(k, lambda v: fnum(v, d))                                   # noqa: E731
RB = lambda k, mil=None, d=0: _fmt(k, lambda v: brl_txt(v, mil, d))                  # noqa: E731
RP = lambda k, d=1: _fmt(k, lambda v: fnum(v * 100, d) + "%")                        # noqa: E731
RD = lambda k, d=2: _fmt(k, lambda v: fnum(v, d))                                   # noqa: E731
RX = lambda k, d=1: _fmt(k, lambda v: fnum(v, d) + "×")                             # noqa: E731
RW = lambda k: _fmt(k, lambda v: fnum(round(v), 0))                                 # noqa: E731
RPP = lambda k, d=1, s=False: _fmt(k, lambda v: (("+" if v > 0 else "") if s else "") + fnum(v * 100 if s else abs(v) * 100, d) + "\u00a0p.p.")  # noqa: E731


def RT(key):
    return _fmt(key, lambda v: esc(v)).replace('class="k"', 'class="k tx"', 1)


def RIC(key, f="pct", d=1):
    def g(v):
        a, b = v
        if f == "pp":
            return f"[{fnum(a * 100, d)}; {fnum(b * 100, d)}]\u00a0p.p."
        return f"[{fnum(a, d)}; {fnum(b, d)}]"
    return _fmt(key, g)


def der(fn, keys, fmt):
    vals = [V(k) for k in keys]
    if any(v is None for v in vals):
        return f'<span class="miss">⟨falta: {esc(" + ".join(k for k, v in zip(keys, vals) if v is None))}⟩</span>'
    lab = "derivado de " + " , ".join(keys)
    return f'<span class="k d" data-k="{esc(lab)}" title="{esc(lab)}">{fmt(fn(*vals))}</span>'


def H():
    return '<span class="h" title="Hipótese ou premissa do grupo, ainda não medida">H</span>'


def seg_idx(sid):
    return next(i for i, s in enumerate(D["segmentos"]["lista"]) if s.get("segmento_id") == sid)


SK = lambda sid, c: f"segmentos.lista[{seg_idx(sid)}].{c}"                            # noqa: E731
CQ = lambda sid, c: f"segmentos.quadrante_canonico.por_id.{sid}.{c}"                 # noqa: E731
PS = lambda sid, c: f"perfil_segmentos.por_segmento.{sid}.{c}"                       # noqa: E731
EQ = ["roi_v2.payback_projeto.premissas.revisao_humana_mes_brl", "roi_v2.payback_projeto.premissas.mlops_mes_brl"]


def kpi(prefixo):
    for i, k in enumerate(V("roi_v2.kpis") or []):
        if str(k.get("kpi", "")).startswith(prefixo):
            return f"roi_v2.kpis[{i}]"
    FALTANTES.append(f"roi_v2.kpis[{prefixo}]")
    return "roi_v2.kpis[0]"


# ------------------------------------------------------------------------------------------------ conteúdo do Plano
# Ordem do playbook = pessoas primeiro: dentro de cada persona, do maior grupo ao menor
GRUPOS = [("Rotina firme", ["estudio", "corrida_10k", "caminhada", "pedal", "corrida_5k", "corrida_longa", "forca", "corrida_prova"]),
          ("Treina em companhia", ["companhia"]), ("Perdendo o ritmo", ["perdendo"]), ("Em pausa", ["pausa"])]
# Driver [H] em uma frase · métrica · refuta se (o Plano é o dono desta explicação; o deck só cita)
DRIVERS = {
    "perdendo": ("uma quebra de rotina (lesão, viagem, fim de ciclo) sem retomada em 2 a 3 semanas leva à saída", "retomada de 2 treinos em 14 dias", "quem retoma sai tanto quanto quem não retoma"),
    "corrida_prova": ("passada a prova, some o motivo para pagar", "saída em 60 dias após a prova × prova por vir", "IC95% inclui zero"),
    "corrida_longa": ("quer evolução e métrica; compara com apps de corrida", "adesão ao longão guiado", "quem completa sai tanto quanto quem não completa"),
    "pedal": ("o uso cai fora da temporada", "saída por mês do ano × demais", "a saída não varia com a estação"),
    "corrida_10k": ("platô: corre sempre igual e fica sensível a preço", "variação de ritmo em 3 meses; resposta ao cupom (E1)", "quem evolui sai tanto quanto quem está em platô"),
    "caminhada": ("para caminhar, um app gratuito parece bastar", "uso de recurso pago em 60 dias", "quem usa sai tanto quanto quem não usa"),
    "corrida_5k": ("hábito frágil: poucas sessões, fácil de trocar", "sessões por semana após o contato", "subir de patamar não reduz a saída"),
    "estudio": ("a troca de catálogo de abr/26 tirou novidade", "saída antes × depois de abr/26 (DiD)", "DiD zero, com IC"),
    "forca": ("sai quando a biblioteca de treinos se repete", "saída antes × depois de um ciclo novo", "a saída não muda após o ciclo novo"),
    "companhia": ("fica enquanto o grupo fica", "saída de um parceiro nos 30 dias anteriores", "a saída do parceiro não eleva a da pessoa"),
    "pausa": ("paga sem usar; a mensagem lembra a cobrança", "desligamento após contato", "os parados do holdout desligam tanto quanto os contatados"),
}
# Conteúdo (gancho do desafio) e reforço de canal, dentro do teto de 1 push por semana; KPI próprio do segmento
CONTEUDO = {
    "perdendo": ("meta de retorno: dois treinos curtos nesta semana", "push no dia 3", "% que retoma em 14 dias"),
    "corrida_prova": ("a próxima meta logo depois da prova", "e-mail pós-prova", "renovação pós-prova"),
    "corrida_longa": ("volume e longão guiado", "e-mail semanal", "adesão ao longão"),
    "pedal": ("quilometragem do mês e rotas do fim de semana", "push na sexta", "km no mês do contato"),
    "corrida_10k": ("4 semanas para baixar o tempo dos 10 km", "e-mail com o plano", "conclusão do desafio"),
    "caminhada": ("passos e dias seguidos, com metas pequenas", "push de sequência", "dias seguidos ativos"),
    "corrida_5k": ("constância: 3 corridas por semana por um mês", "push semanal", "sessões por semana"),
    "estudio": ("série nova de aulas em casa", "e-mail da série", "aulas da série concluídas"),
    "forca": ("ciclo novo de força de 6 semanas", "e-mail do ciclo", "início do ciclo novo"),
    "companhia": ("em dupla ou em grupo", "convite compartilhável", "desafios em dupla"),
    "pausa": ("nenhum para o anual parado", "—", "desligamento no holdout de parados"),
}


def resultado_driver(sid):
    b = f"drivers.por_segmento.{sid}"
    if OPT(b + ".veredito") is None:
        return ""
    ver = V(b + ".veredito")
    num = (f"RC {RD(b + '.odds_ratio_ajustado')} {RIC(b + '.odds_ratio_ic', 'num', 2)}" if sid == "corrida_prova"
           else f"DiD {_fmt(b + '.efeito_pp', lambda v: ('+' if v > 0 else '') + fnum(v, 1) + ' p.p.')}")
    return f" <span class='{'ref' if ver == 'refuta' else 'inc'}'>já testado: {esc(ver)}</span> ({num})"


def persona_cards():
    out = []
    for persona, sids in GRUPOS:
        p = f"perfil_segmentos.por_persona.{persona}"
        quem = V(p + ".diferencas_reais") or []
        q = "; ".join(esc(x) for x in quem[:2]) if quem else "perfil igual ao da base"
        if len(sids) > 1:
            lifts = [CQ(s, "lift") for s in sids]
            risco = (f"risco de {der(lambda *a: min(a), lifts, lambda v: fnum(v, 2) + '×')} a {der(lambda *a: max(a), lifts, lambda v: fnum(v, 2) + '×')} a média, "
                     f"conforme a modalidade")
            seg = f"{len(sids)} segmentos pela modalidade"
        else:
            risco = f"risco {RX(CQ(sids[0], 'lift'), 2)} a média"
            seg = "1 segmento"
        uso = {"Rotina firme": f"{RN(p + '.uso.dias_ativos_mes')} dias ativos/mês e {RN(p + '.uso.minutos_mes')} min (base {RN('perfil_segmentos.base.uso.dias_ativos_mes')} e {RN('perfil_segmentos.base.uso.minutos_mes')})",
               "Treina em companhia": f"{RN(p + '.uso.treinos_3m')} treinos em 3 meses, parte com outras pessoas (base {RN('perfil_segmentos.base.uso.treinos_3m')})",
               "Perdendo o ritmo": f"caiu para {RN(p + '.uso.dias_ativos_mes')} dias ativos/mês (base {RN('perfil_segmentos.base.uso.dias_ativos_mes')})",
               "Em pausa": f"{RN(p + '.uso.dias_ativos_mes')} dias ativos/mês e {RN(p + '.uso.minutos_mes')} min: paga sem treinar"}[persona]
        out.append(f"<div class='pc'><h3>{esc(persona)} <b>{RN(p + '.n')}</b></h3><p class='quem'>{q}</p><p>{uso}</p>"
                   f"<p class='lei'>{seg} · lido pelo modelo: {risco}</p></div>")
    return "<div class='personas'>" + "".join(out) + "</div>"


def playbook():
    linhas = []
    for persona, sids in GRUPOS:
        linhas.append(f"<tr class='grp'><td colspan='5'>{esc(persona)}</td></tr>")
        for sid in sids:
            af, met, ref = DRIVERS[sid]
            gan, canal, kp = CONTEUDO[sid]
            q = V(CQ(sid, "quadrante_canonico"))
            dec = {"Priorizar": "<b class='v'>Intervir</b>", "Manter": "<b>Manter barato</b>", "Não acordar": "<b class='c'>Deixar quieto</b>"}.get(q, esc(q))
            val = " <small>a validar</small>" if OPT(CQ(sid, "marcador")) else ""
            fora = f"holdout {RN(f'plano_s10.segmentos.por_id.{sid}.holdout')}"
            if (OPT(CQ(sid, "nao_perturbe_v2")) or 0) > 0:
                fora += f"; silêncio {RN(CQ(sid, 'nao_perturbe_v2'))}"
            if sid == "pausa":
                oferta = f"{dec}: nenhuma mensagem ao parado (com contato, {RP('campanha.anual_ligado_parado_qualquer.p_c')} → {RP('campanha.anual_ligado_parado_qualquer.p_t')} saem); ativos seguem a regra comum"
                teste = f"holdout de parados ({RN('politica_v2.silencio.no_holdout')}) · KPI: {kp}"
            else:
                oferta = f"{dec}{val}: desafio · {gan} · {canal}"
                teste = ("E5 e E1" if sid == "corrida_10k" else "E5") + f" · {kp}"
            linhas.append(
                f"<tr><td class='qs'><b>{RT(CQ(sid, 'segmento'))}</b> {RN(PS(sid, 'n'))}<br><span>{RT(PS(sid, 'quem_curto'))}; {RT(PS(sid, 'modo'))}</span>"
                f"<br><span class='lei'>risco {RX(CQ(sid, 'lift'), 2)} · {RB(CQ(sid, 'valor_em_risco_por_pessoa_brl'), False, 2)}/pessoa</span></td>"
                f"<td>{H()}{af}.<br><span class='mt'>Mede: {met}. Refuta se {ref}.</span>{resultado_driver(sid)}</td>"
                f"<td>{oferta}</td><td>{fora}</td><td>{teste}</td></tr>")
    rq = "politica_v2.quem_fica_de_fora"
    linhas.append(f"<tr class='grp'><td colspan='5'>Renovação já desligada (R, sem score)</td></tr>"
                  f"<tr><td class='qs'><b>R ativo</b> {RN(rq + '.R_email_E4')} + {RN(rq + '.R_controle_E4')}<br><span>já desligou a renovação e ainda treina</span></td>"
                  f"<td>{H()}a decisão já foi tomada; contato barato não reverte.<br><span class='mt'>Mede: religamento em 60 dias. Refuta se o E4 passa do break-even de {RPP(rq + '.R_evidencia.break_even_com_fadiga', 2)}.</span></td>"
                  f"<td>e-mail de religamento (E4); nunca citar renovação</td><td>R parado: deixar ir ({RN(rq + '.R_parado_deixar_ir')})</td><td>E4: segurança na S{RW('experimentos_v2.cronograma[4].semana')}, leitura na S{RW('experimentos_v2.cronograma[5].semana')}</td></tr>")
    return ("<table class='t pb'><colgroup><col style='width:22%'><col style='width:32%'><col style='width:24%'><col style='width:9%'><col style='width:13%'></colgroup>"
            "<thead><tr><th>Quem é · leitura de risco</th><th>Hipótese de driver · métrica · refutação</th><th>Decisão · oferta · canal</th><th>Fica de fora</th><th>Teste · KPI do segmento</th></tr></thead>"
            f"<tbody>{''.join(linhas)}</tbody></table>")


def testes():
    e = "experimentos_v2"
    def lin(k, nome, quem):
        b = f"{e}.{k}"
        ciclos = RN(b + ".ciclos_para_concluir") if OPT(b + ".ciclos_para_concluir") is not None else "sem poder"
        sem = (RW(b + ".semana_conclusao") if OPT(b + ".semana_conclusao") is not None else f"{RW(e + '.cronograma[4].semana')}/{RW(e + '.cronograma[5].semana')}")
        bev = V(b + ".break_even_reducao")
        be = (_span("≈ 0", b + ".break_even_reducao") if bev is not None and abs(bev) * 100 < .05 else RPP(b + ".break_even_reducao"))
        return (f"<tr><td><b>{nome}</b> <span>{quem}</span></td><td class='r'>{RN(b + '.n_t_por_ciclo')} × {RN(b + '.n_c_por_ciclo')}</td>"
                f"<td class='r'>{RPP(b + '.delta_esperado')}</td><td class='r'>{be}</td><td class='r'>{_fmt(b + '.mde_pp_1_ciclo', lambda v: fnum(v, 1) + chr(160) + 'p.p.')}</td>"
                f"<td class='r'>{ciclos}</td><td class='r'>S{sem}</td></tr>")
    tb = (lin("holdout", "Holdout 10%", "política × nada") + lin("e5", "E5", "texto da IA com gancho × genérico")
          + lin("e3", "E3", f"ligação do CS, topo {RN('threshold.canais.cs.n')}") + lin("e2", "E2", f"WhatsApp, {RN('threshold.canais.whatsapp.n')} seguintes")
          + lin("e1", "E1", "cupom × desafio acima de t*") + lin("e4", "E4", "e-mail de religamento (R)"))
    return ("<table class='t ts'><thead><tr><th>Teste</th><th class='r'>n por ciclo (T × C)</th><th class='r'>Efeito esperado</th><th class='r'>Break-even</th>"
            "<th class='r'>MDE 1 ciclo</th><th class='r'>Ciclos</th><th class='r'>Decide</th></tr></thead>"
            f"<tbody>{tb}</tbody></table>")


def cenarios():
    cen = "roi_v2.cenarios"
    cl = lambda campo, f: "".join(f"<td class='r'>{f(f'{cen}.{c}.{campo}')}</td>" for c in ["pessimista", "base", "otimista"])  # noqa: E731
    depois = lambda k: der(lambda a, b, c: a - b - c, [k] + EQ, lambda v: brl_txt(v, True))  # noqa: E731
    return ("<table class='t ce'><thead><tr><th>Cenário (só a reversão muda)</th><th class='r'>Pessimista</th><th class='r'>Base</th><th class='r'>Otimista</th></tr></thead><tbody>"
            f"<tr><td>Efeito do desafio no mensal</td>{cl('uplifts.uplift_mensal_desafio', lambda k: RPP(k, 1, True))}</tr>"
            f"<tr><td>Lucro/mês antes da equipe</td>{cl('lucro_mes_regime_brl', lambda k: RB(k, True))}</tr>"
            f"<tr class='hl'><td><b>Lucro/mês depois da equipe</b></td>{cl('lucro_mes_regime_brl', depois)}</tr>"
            f"<tr><td>ROI do ciclo · custo por retido (caixa)</td>{cl('roi_lucro_sobre_custo_total', lambda k: RX(k, 1) + ' · ' + RB(k.replace('roi_lucro_sobre_custo_total', 'custo_por_retido_caixa_brl')))}</tr>"
            "</tbody></table>")


def kpis():
    itens = [("Uplift", "Uplift contra o holdout"), ("Retenção", None), ("Custo por retido incremental (caixa)", "Custo por retido (caixa)"),
             ("Payback do projeto", None), ("Precisão", "Precisão do cupom"), ("Descadastro", None), ("Mensagens", "Texto que cai no template")]
    rows = []
    for pref, nome in itens:
        b = kpi(pref)
        un = V(b + ".unidade") or ""
        def fm(c, b=b, un=un):
            v = OPT(b + "." + c)
            if v is None:
                return "—"
            if un.startswith("fração"):
                return _span(fnum(v * 100, 1) + ("\u00a0p.p." if "p.p." in un else "%"), b + "." + c)
            if un == "R$":
                return _span(brl_txt(v, False), b + "." + c)
            if un == "meses":
                return _span(f"mês {fnum(v)}", b + "." + c)
            return _span(fnum(v, 2), b + "." + c)
        rows.append(f"<tr><td>{esc(nome) if nome else RT(b + '.kpi')}</td><td class='r'>{fm('valor_esperado')}</td><td class='r'><b>{fm('meta')}</b></td>"
                    f"<td class='r c'>{fm('gatilho')}</td><td class='ac'>{RT(b + '.gatilho_regra')}</td></tr>")
    return ("<table class='t kp'><thead><tr><th>KPI</th><th class='r'>Esperado</th><th class='r'>Meta</th><th class='r'>Gatilho</th><th>Se disparar</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>")


def linha_do_tempo():
    cro = "experimentos_v2.cronograma"
    marcos = [(0, "largada", "metade A: ciclo 1; sorteio e holdout"), (2, "", "metade B: ciclo 1; resgate do cupom"),
              (4, "gate", "segurança: só pode parar"), (5, "decisão", "holdout e E3, E5: escalar, ajustar ou parar"),
              (6, "", "E2 (WhatsApp)"), (7, "", "E1 (cupom)")]
    it = "".join(f"<li class='{c}'><b>S{RW(f'{cro}[{i}].semana')}</b><span>{t}</span></li>" for i, c, t in marcos)
    return f"<ol class='tl'>{it}</ol>"


def fontes_css(texto: str) -> str:
    chars = set(texto) | set("0123456789.,;:%R$−-–—×·()[]{}/+*=<>≥≤→←…“”‘’'\"?!ªºáàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ ")
    uni = sorted({ord(c) for c in chars if ord(c) >= 32})
    out = []
    for fam, w, st, arq in [("Archivo", 400, "normal", "Archivo-Regular.ttf"), ("Archivo", 600, "normal", "Archivo-SemiBold.ttf"),
                            ("Archivo", 700, "normal", "Archivo-Bold.ttf"), ("Archivo", 800, "normal", "Archivo-ExtraBold.ttf"),
                            ("Archivo Cond", 800, "normal", "Archivo-ExtraBoldCond.ttf"), ("JetBrains Mono", 400, "normal", "JetBrainsMono-Regular.ttf")]:
        f = TTFont(str(FONTES / arq))
        opt = ft_subset.Options(); opt.flavor = "woff"; opt.layout_features = ["kern", "liga", "tnum", "lnum"]; opt.notdef_outline = True
        s = ft_subset.Subsetter(opt); s.populate(unicodes=uni); s.subset(f)
        buf = io.BytesIO(); f.flavor = "woff"; f.save(buf)
        out.append(f'@font-face{{font-family:"{fam}";font-weight:{w};font-style:{st};font-display:block;'
                   f'src:url(data:font/woff;base64,{base64.b64encode(buf.getvalue()).decode()}) format("woff")}}')
    return "\n".join(out)


CSS = r"""
:root{--bg:#F5F8F6;--ink:#0D1B2A;--muted:#4A5A68;--line:#DCE3DF;--line2:#C5CEC9;--vital:#00C389;--vt:#007653;--pulso:#FF5A47;--pt:#C43B15;
--sol:#FFC83D;--solsoft:#FFF1C9;--f:"Archivo","Helvetica Neue",Arial,sans-serif;--fc:"Archivo Cond","Archivo",sans-serif;--fm:"JetBrains Mono",ui-monospace,Consolas,monospace}
*{box-sizing:border-box}html{background:var(--bg)}
body{margin:0;color:var(--ink);font:400 15px/1.45 var(--f);-webkit-font-smoothing:antialiased;font-feature-settings:"kern","liga","lnum"}
.doc{max-width:1180px;margin:0 auto;padding:28px clamp(16px,4vw,48px) 56px}
a{color:var(--vt)}
.top{display:flex;align-items:center;justify-content:space-between;gap:20px;border-bottom:1.5px solid var(--ink);padding-bottom:10px;font:400 11.5px/1.3 var(--fm);letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.top svg{height:20px;width:auto;display:block}
h1{margin:18px 0 8px;font:800 34px/1.06 var(--f);letter-spacing:-.03em;max-width:1000px}
h1 mark{background:var(--sol);color:var(--ink);padding:0 .1em;border-radius:5px}
.lead{margin:0 0 6px;font-size:16.5px;line-height:1.5;color:var(--muted);max-width:1060px}.lead b{color:var(--ink);font-weight:600}
h2{margin:22px 0 6px;font:800 20px/1.2 var(--f);letter-spacing:-.015em;border-top:2px solid var(--ink);padding-top:10px}
h2 .n{display:inline-block;margin-right:12px;font:400 12px/1 var(--fm);letter-spacing:.14em;color:var(--vt);text-transform:uppercase;white-space:nowrap;vertical-align:2px}
.edai{margin:0 0 8px;color:var(--muted);font-size:14.5px}.edai b{color:var(--ink);font-weight:600}
h3{margin:0 0 4px;font:800 16px/1.15 var(--f)}h3 b{font:800 16px var(--fc);color:var(--vt);margin-left:4px}
p{margin:0 0 6px}small{color:var(--muted)}
.k{border-bottom:1px dotted #A8BDB4;font-variant-numeric:tabular-nums;white-space:nowrap}.k.d{border-bottom-style:dashed}.k.tx{border-bottom:none;white-space:normal}
.miss{background:#FFE3DE;color:var(--pt);font:400 12px var(--fm);padding:1px 4px}
.h{display:inline-block;font:400 10.5px/1 var(--fm);border:1px solid var(--line2);color:var(--muted);border-radius:3px;padding:2px 3px;margin-right:4px;vertical-align:1px}
.personas{display:grid;grid-template-columns:repeat(4,1fr);gap:0 22px;margin:8px 0 4px}
.pc{border-top:3px solid var(--ink);padding-top:8px;font-size:14px}.pc .quem{color:var(--ink)}.pc p{color:var(--muted);margin-bottom:4px}
.pc .lei,.lei{font:400 12.5px/1.35 var(--fm);color:var(--muted)}
.dec3{display:grid;grid-template-columns:repeat(3,1fr) 1.35fr;gap:0 22px;margin:10px 0 2px;border-top:1px solid var(--line2)}
.dec3>div{padding:8px 0 2px}.dec3 .nn{display:block;font:800 30px/1 var(--fc);font-feature-settings:"tnum"}.dec3 .nn .k{border:none}
.dec3 .v .nn{color:var(--vt)}.dec3 .s .nn{background:var(--sol);display:inline-block;padding:0 6px;border-radius:5px}.dec3 .c .nn{color:var(--pt)}
.dec3 p{font-size:13.5px;color:var(--muted);margin:4px 0 0}.dec3 .pede{font-size:13.5px;color:var(--ink);border-left:4px solid var(--sol);padding-left:10px}
table.t{width:100%;border-collapse:collapse;font-size:13px;line-height:1.35;margin:6px 0 6px}
.t th{font:400 10.5px/1.25 var(--fm);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);text-align:left;padding:6px 8px 5px 0;border-bottom:1.5px solid var(--ink);vertical-align:bottom}
.t td{padding:5px 8px 5px 0;border-bottom:1px solid var(--line);vertical-align:top}
.t .r{text-align:right;padding-left:10px}.t td.r{font:800 14.5px/1.2 var(--fc);white-space:nowrap;font-feature-settings:"tnum"}
.t td.c{color:var(--pt)}.t tr.hl td{background:var(--solsoft)}
.t.pb td{font-size:12.6px}.t.pb td.qs span{color:var(--muted)}.t.pb .mt{color:var(--muted)}
.t.pb tr.grp td{font:400 10.5px/1 var(--fm);letter-spacing:.12em;text-transform:uppercase;color:var(--vt);padding:9px 0 4px;border-bottom:1px solid var(--line2)}
.t b.v{color:var(--vt)}.t b.c{color:var(--pt)}
.ref,.inc{font:400 11px/1.3 var(--fm);padding:1px 4px;border-radius:3px}.ref{background:#FFE3DE;color:#A3290C}.inc{background:var(--solsoft);color:#7A5A00}
.t.ts td span{color:var(--muted)}.t.kp td.ac{color:var(--muted);font-size:12px}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:0 28px;align-items:start}
ul.roi{margin:4px 0;padding-left:16px;font-size:13.5px}ul.roi li{margin:3px 0}ul.roi b{font-weight:600}
.note{font-size:12.5px;color:var(--muted);line-height:1.45}.note b{color:var(--ink);font-weight:600}
ol.tl{list-style:none;margin:8px 0 2px;padding:0;display:grid;grid-template-columns:repeat(6,1fr);border-top:3px solid var(--vital)}
ol.tl li{position:relative;padding:12px 10px 0 0;font-size:12.5px;line-height:1.3;color:var(--muted)}
ol.tl li::before{content:"";position:absolute;left:0;top:-8px;width:13px;height:13px;border-radius:50%;background:var(--bg);border:3px solid var(--ink)}
ol.tl li.largada::before{background:var(--pulso);border-color:var(--pulso)}ol.tl li.decisão::before{border-color:var(--vt);background:var(--vt)}
ol.tl b{display:block;font:800 17px/1 var(--fc);color:var(--ink);margin-bottom:3px}
.laco{display:grid;grid-template-columns:repeat(5,1fr);gap:0 16px;margin:6px 0}
.laco div{border-top:2px solid var(--ink);padding-top:6px;font-size:12.8px;color:var(--muted);position:relative}
.laco div b{display:block;color:var(--ink);font-size:13.5px}
.laco div:not(:last-child)::after{content:"→";position:absolute;right:-13px;top:-12px;color:var(--ink)}
.app{display:flex;gap:14px;align-items:baseline;flex-wrap:wrap;border-left:5px solid var(--vital);padding:6px 0 6px 12px;margin:10px 0;font-size:14px;color:var(--muted);background:#fff}
.app b{color:var(--ink);font-weight:800}.app a{font-weight:700}
footer.src{margin-top:14px;border-top:1px solid var(--line2);padding-top:8px;font:400 11.5px/1.5 var(--fm);color:var(--muted)}
.pg{break-before:page}
@media screen and (max-width:900px){.personas,.dec3{grid-template-columns:1fr 1fr}.g2,.laco{grid-template-columns:1fr}ol.tl{grid-template-columns:repeat(3,1fr);row-gap:14px}
.tw{overflow-x:auto}.tw table.t{min-width:760px}h1{font-size:28px}}
@media screen and (max-width:520px){.personas,.dec3{grid-template-columns:1fr}}
@page{size:A4;margin:10mm 10mm 10mm 10mm}
@media print{html,body{background:#fff}body{font-size:9.6pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}.doc{max-width:none;padding:0}
h1{font-size:20pt;margin:8px 0 4px}.lead{font-size:10pt}h2{font-size:12.5pt;margin:10px 0 4px;padding-top:6px}.edai{font-size:9.2pt;margin-bottom:4px}
.pc{font-size:8.6pt}.pc .lei,.lei{font-size:7.6pt}h3,h3 b{font-size:10pt}.dec3 .nn{font-size:17pt}.dec3 p,.dec3 .pede{font-size:8.4pt}
table.t{font-size:8.2pt;margin:3px 0}.t th{font-size:6.8pt;padding:3px 6px 3px 0}.t td{padding:2.5px 6px 2.5px 0}.t td.r{font-size:9pt}
.t.pb td{font-size:7.5pt;line-height:1.25}.t.pb td{padding:2px 5px 2px 0}.t.pb tr.grp td{font-size:6.8pt;padding:4px 0 2px}.ref,.inc,.h{font-size:6.6pt}
ul.roi{font-size:8.4pt}ul.roi li{margin:1px 0}.note{font-size:7.9pt}.t.kp td.ac{font-size:7.6pt}
ol.tl li{font-size:7.9pt}ol.tl b{font-size:10pt}.laco div{font-size:7.9pt}.laco div b{font-size:8.4pt}.app{font-size:8.6pt;margin:6px 0}
footer.src{font-size:7pt}tr,.laco,ol.tl,.app{break-inside:avoid}h2{break-after:avoid}.k{border-bottom:none}.tw{overflow:visible}}
"""


def main():
    q = "politica_v2.quem_fica_de_fora"
    fora_total = der(lambda a, b, c, d: a + b + c + d, [q + ".holdout", q + ".nao_perturbe_P2_parado", q + ".R_deixar_ir", "politica_v2.carteira.resumo.por_acao.não contatar"], fnum)
    corpo = f"""
<header class="top"><span>{re.sub(r"<\\?xml.*?\\?>", "", LOGO.read_text(encoding="utf-8"))}</span><span>Plano de Intervenção de Risco (Churn) · resumo para a diretoria</span><span>Grupo 12 · MBA Inteli · dez/2026</span></header>

<h1>Os {RN("base.ativos_30_09")} assinantes se parecem em idade e gênero; o que os separa é <mark>como treinam</mark>, e é isso que decide quem recebe o quê</h1>
<p class="lead">{RT("perfil_segmentos.leitura")} O modelo lê o risco depois, por cima desses grupos. Daí a regra: <b>desafio grátis para quase todos</b>, <b>cupom só onde se paga</b> e <b>silêncio para quem o contato acorda</b>; cada hipótese entra testada.</p>

{persona_cards()}

<div class="dec3">
 <div class="v"><span class="nn">{RN("threshold.cobertura.clientes_ciclo")}</span><p>recebem o desafio do mês, uma vez por ciclo de 60 dias (score ≥ {RD("threshold.cobertura.p_star_P1", 3)} no mensal)</p></div>
 <div class="s"><span class="nn">{RN("threshold.cupom.clientes_ciclo")}</span><p>no teste do cupom: só o mensal com score ≥ {RD("threshold.cupom.t_operacional")}, onde o modelo acertou {RP("validacao.precisao_cupom.manchete")} no histórico e deve acertar {RP("threshold.cupom.precisoes.esperada_carteira_30_09")} na carteira de 30/09 (break-even {RP("validacao.precisao_cupom.break_even")})</p></div>
 <div class="c"><span class="nn">{RN("politica_v2.silencio.canonico")}</span><p>anuais parados em silêncio; ao todo {fora_total} ficam de fora de propósito (holdout, parados, R parado, abaixo do corte)</p></div>
 <div><p class="pede"><b>Pedido ao Conselho</b> (Board Deck, slide 4): {RB("roi_v2.payback_projeto.premissas.implantacao_brl", True)} de implantação, {der(lambda a, b: a + b, EQ, lambda v: brl_txt(v, True))}/mês de equipe e até {RB("roi_v2.orcamento.reservado_mes_brl", True)}/mês dos {RB("roi_v2.orcamento.orcamento_mes_brl", True)} do CRM; decisão na semana {RW("experimentos_v2.holdout.semana_conclusao")}. Em regime: <b>{RB("roi_v2.lucro_mes_liquido_revisao_mlops_brl", True)}/mês</b> depois da equipe, payback no mês {RN("roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses")}.</p></div>
</div>

<h2><span class="n">1 · Playbook</span>Um incentivo comum, onze conversas: o segmento muda o conteúdo, e cada hipótese tem o critério que a derruba</h2>
<p class="edai">O incentivo segue o público e o score, porque foi o público que reagiu diferente em agosto: desafio para P1 e P2 ativos acima do break-even; cupom de 30% só no mensal acima de t* (E1 sorteia 50/50); topo {RN("threshold.canais.cs.n")} na ligação do CS (E3) e os {RN("threshold.canais.whatsapp.n")} seguintes no WhatsApp (E2); no máximo {RN("politica_v2.carteira.resumo.push_max_por_cliente")} push por semana. <b>O que muda por segmento é o gancho e o reforço de canal</b>, testado no E5 (texto com gancho × genérico, leitura na semana {RW("experimentos_v2.e5.semana_conclusao")}). Oferta do anual excluída: {_fmt("threshold.oferta_anual.efeito_cupom_anual_ativo_pp", lambda v: ("+" if v > 0 else "") + fnum(v, 1) + chr(160) + "p.p.")} {RIC("threshold.oferta_anual.ic_pp", "num", 1)} contra o controle, pior que o desafio.</p>
<div class="tw">{playbook()}</div>

<h2><span class="n">2 · Teste e aprendizado</span>Nada escala sem o holdout: o valor se lê na semana {RW("experimentos_v2.holdout.semana_conclusao")}, o WhatsApp na {RW("experimentos_v2.e2.semana_conclusao")} e o cupom na {RW("experimentos_v2.e1.semana_conclusao")}</h2>
<p class="edai">Poder declarado antes de começar (α = {RD("experimentos_v2.convencoes.alfa")}, poder {RP("experimentos_v2.convencoes.poder", 0)}); sorteio por hash do ID; IC80% unilateral nos testes de canal e IC95% no holdout, que decide a política inteira; para por futilidade se o IC80% ficar abaixo do break-even. O E3 conclui em um ciclo, mas só {RP("experimentos_v2.e3.p_adotar_se_esperado_na_conclusao", 0)} de chance no efeito esperado: o mais provável é o CS sair.</p>
<div class="tw">{testes()}</div>

<h2><span class="n">3 · ROI</span>Em regime, {RB("roi_v2.lucro_mes_liquido_revisao_mlops_brl", True)}/mês depois da equipe; o retido custa {RB("roi_v2.ciclo.custo_por_retido_caixa_brl")} contra um CAC de {RB("roi_v2.kpi_cac_brl")}</h2>
<div class="g2"><div>
<ul class="roi">
 <li><b>Em risco:</b> {RB("segmentos.valor_em_risco_total_brl", True)} na carteira (risco × valor de reter; LTV de 12 meses {RB("threshold.ltv.mensal_mix_brl")} no mensal, líquido da taxa de loja de {RP("mercado.taxa_loja", 0)} e do custo de servir de {RB("mercado.custo_servir_mes", False, 2)}/mês).</li>
 <li><b>Conversão esperada, nunca 100%:</b> {RPP("roi_v2.cenarios.base.uplifts.uplift_mensal_desafio")} de saída a menos no mensal (ago/26; não significativo após Holm, p = {RD("campanha.mensal_desafio.p_holm")}: o holdout mede de novo) → {RN("roi_v2.regime.saidas_evitadas_mes")} saídas evitadas e {RN("roi_v2.regime.retidos_persistentes_mes")} retidos por mês (persistência φ = {RD("threshold.valor_reter.phi", 1)} {H()}); resgate do cupom {RP("threshold.cupom.resgate_r")}. Só receita incremental entra.</li>
 <li><b>Custo da intervenção:</b> {RB("roi_v2.regime.custo_caixa_mes_brl", True)}/mês de caixa (canais, cupom e IA) + {RB("roi_v2.regime.custo_fadiga_mes_brl", True)} de fadiga {H()}; usa {RP("roi_v2.orcamento.fracao_esperada_mes", 0)} dos {RB("roi_v2.orcamento.orcamento_mes_brl", True)} do CRM.</li>
 <li><b>Custo de IA:</b> linha de {RB("roi_v2.regime.custos_caixa_mes_brl.ia")}/mês, que cobre por ciclo {RB("roi_v2.ia.tokens_brl")} de tokens, {RB("roi_v2.ia.infraestrutura_brl")} de infraestrutura e {RB("roi_v2.ia.reserva_brl")} de reserva ({RB("genai_v2.custo_por_mil_brl", False, 2)} por mil mensagens); revisão humana de {RP("roi_v2.payback_projeto.premissas.fracao_mensagens_revisadas", 0)} dos textos e MLOps na equipe.</li>
 <li><b>Payback:</b> do ciclo, mês {RN("roi_v2.cenarios.base.payback_ciclo_meses")}; do projeto com implantação ({RB("roi_v2.payback_projeto.premissas.implantacao_brl", True)}), revisão humana e MLOps, mês {RN("roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses")}. No pessimista o projeto não se paga em 12 meses ({RB("roi_v2.payback_projeto.pessimista_com_custos.acumulado_12m_brl", True)}): é para isso que existem os gates. Lucro positivo em {RP("roi_v2.bootstrap.integrado.p_lucro_positivo", 0)} das simulações.</li>
</ul></div>
<div>{cenarios()}<p class="note">A conta inteira, com fórmulas vivas, cenários, payoff e fluxo de caixa mês a mês, está no <a href="Vitaliza_Modelo_de_ROI.xlsx">Modelo de ROI (Excel)</a>. Devolve {RP("roi_v2.dimensionamento.pct_churn_devolvido_60d", 0)} do churn da janela: alavanca, não solução.</p></div></div>

<h2><span class="n">4 · KPIs</span>Poucos números, cada um com a meta para escalar e o gatilho que manda parar</h2>
<div class="tw">{kpis()}</div>
<p class="note"><b>Meta</b> = valor em que o ciclo ainda rende ROI ≥ {RX("roi_v2.kpis_regra.roi_escala", 0)}; <b>gatilho</b> = valor que dispara a ação da última coluna. O cupom já nasce abaixo da meta de precisão no cenário base: por isso segue em teste até a semana {RW("experimentos_v2.e1.semana_conclusao")}.</p>

<h2><span class="n">5 · 10 semanas</span>Um gate de segurança e uma data de decisão já marcados; o resto do aprendizado continua depois</h2>
{linha_do_tempo()}
<p class="note">Dados (R) e CRM (A) conduzem; o comitê de retenção aprova o gate; Jurídico/DPO acompanha LGPD e consentimento.</p>

<h2><span class="n">6 · Segmento, modelo e app</span>O segmento escreve o briefing da IA e volta a ler o modelo; o app mostra a cadeia para cada pessoa</h2>
<div class="laco">
 <div><b>Segmento → briefing</b>gancho, tom e o que nunca dizer (risco, score, saúde, “cancelar”)</div>
 <div><b>Score → prompt</b>faixa de risco, oferta travada pela regra e os 3 fatores do cliente</div>
 <div><b>IA → mensagem</b>{RN("canonicos.travas_genai.total_checagens")} travas automáticas; {RP("genai_v2.taxa_template")} caem no texto seguro</div>
 <div><b>Medida → briefing</b>E5 e holdout por segmento dizem que gancho fica (S{RW("experimentos_v2.e5.semana_conclusao")})</div>
 <div><b>Medida → modelo</b>viés de {RD("canonicos.vies_calibracao.manchete_pp", 1)} p.p. passa do gatilho ({RD("validacao.calibracao.gatilho.limiar_vies_pp", 0)}): recalibrar antes do 1º envio; o segmento explica {RP("segmentos.alinhamento.eta2_score.P1.segmento_11", 0)} do score e o esporte fica fora dele (ΔAUC {RD("segmentos.esporte_no_modelo.dif_auc", 3)})</div>
</div>
<div class="app"><b>Veja ao vivo no app</b><a href="{APP}">huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba</a><span>aba Cliente → escolha um assinante → veja risco, motivo e decisão → gere a mensagem ao vivo (e-mail, WhatsApp ou push)</span></div>
<p class="note"><b>LGPD:</b> idade e gênero descrevem os grupos e nunca são gatilho de ação, oferta ou valor; lesão (dado de saúde) está fora do score e do texto; o prompt não leva nome, e-mail nem ID (o texto usa [NOME CLIENTE]). <b>Limites:</b> drivers são hipóteses {H()} correlacionais até o E5; φ é a premissa que mais move o lucro; o modelo é foto, não filme (AUC {RD("validacao.agregado.lgbm.auc", 3)} fora do tempo).</p>

<footer class="src">Todo número vem de <code>outputs/results.json</code> por chave (passe o mouse); H = hipótese do grupo. Perfil: <code>perfil_segmentos</code> (nascimento-padrão como ausente; contas de teste fora). Tese e riscos: <a href="Vitaliza_Board_Deck.html">Board Deck</a>. Conta: <a href="Vitaliza_Modelo_de_ROI.xlsx">Excel</a>. Modelo: <a href="../Trilha%20de%20Tecnologia/Vitaliza_Model_Card.html">Model Card</a>. Vídeo-resumo na raiz.</footer>
"""
    pagina = (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
              f'<title>Plano de Intervenção · Vitaliza</title><meta name="description" content="Plano de Intervenção de Risco (Churn) da Vitaliza, versão executiva: quem são os assinantes, o que fazer com cada grupo, testes, ROI, KPIs e 10 semanas.">'
              f'<style>/*FONTES*/\n{CSS}</style></head><body><main class="doc">{corpo}</main></body></html>')
    pagina = re.sub(r"(\d) (?=(?:p\.p\.|mil\b|%))", "\\1\u00a0", pagina)
    pagina = pagina.replace("/*FONTES*/", fontes_css(re.sub(r"<[^>]+>", "", pagina)))
    SAIDA.write_text(pagina, encoding="utf-8")
    QA.mkdir(exist_ok=True)
    (QA / "chaves_faltantes.txt").write_text("\n".join(FALTANTES) + ("\n" if FALTANTES else ""), encoding="utf-8")
    (QA / "chaves_usadas.txt").write_text("\n".join(sorted(USADAS)) + "\n", encoding="utf-8")
    print(f"OK {SAIDA.name}: {SAIDA.stat().st_size / 1024:.0f} KB · chaves usadas {len(USADAS)} · faltantes {len(FALTANTES)}")
    for k in FALTANTES:
        print("  FALTA", k)
    if FALTANTES:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
