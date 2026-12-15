"""Aba "Capa": o que o app faz, como usar em três passos e o que acontece por trás (todos os números vêm de `results_app.json`)."""
import marimo as mo

from vitaliza.formatos import dec, num, pct

ENTREGAVEIS = "https://huggingface.co/spaces/FelipeCordeiro/vitaliza-s10-entregaveis"
REPO = "https://github.com/felipeac18/vitaliza"

_SETA = '<svg class="vz-flux-s" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h15M13 6l6 6-6 6"/></svg>'


def vista(D, botao, painel=None):
    """Capa do app. `botao`: widget que abre a aba "Cliente"; `painel`: o gráfico da carteira inteira."""
    R = D.R
    res = R["politica_v2"]["carteira"]["resumo"]
    fora = R["politica_v2"]["quem_fica_de_fora"]
    v = R["validacao"]["agregado"]["lgbm"]
    cup = R["threshold"]["cupom"]
    n = res["n"]
    heroi = ('<section class="vz-capa"><div class="vz-capa-t"><div class="vz-q-n">App preditivo-generativo · case Vitaliza · Grupo 12</div>'
             '<h1>Quem está prestes a sair, por quê, e <mark>o que dizer</mark> a essa pessoa.</h1>'
             f'<p>Este app roda o modelo de churn da Vitaliza sobre os <b>{num(n)} assinantes</b> da carteira de 30/09/2026 e escreve, ao vivo, '
             'a mensagem de retenção de cada um. O modelo aponta o risco, a regra decide a ação e a IA escreve o texto.</p></div></section>')
    passos = [("1", "Escolha um assinante", "Três clientes em destaque mostram as três decisões possíveis. Você também pode buscar, filtrar ou sortear qualquer um."),
              ("2", "Leia o resumo", "Quem é a pessoa, a chance de sair em 60 dias, os três fatores que mais pesam e o que a regra decidiu fazer."),
              ("3", "Gere a mensagem ao vivo", "Escolha o canal (e-mail, WhatsApp ou push) e veja a IA escrever agora, com o prompt montado para este cliente.")]
    como = ('<section class="vz-card"><div class="vz-lbl">Como usar · três passos, menos de um minuto</div><div class="vz-passos">'
            + "".join(f'<div class="vz-passo"><i>{k}</i><b>{t}</b><p>{s}</p></div>' for k, t, s in passos) + "</div></section>")
    elos = [("Dados", num(n), "assinantes pagantes em 30/09", "uso do app, plano, tempo de casa e rede"),
            ("Modelo", dec(v["auc"], 3), "de AUC fora do tempo", f"LightGBM calibrado · os 10% de maior score saem {dec(v['lift_top10'], 1)}× mais que a média"),
            ("Regra", num(res["contatados"]), f"contatados ({pct(res['contatados_pct_ativos'], 0)} da base)",
             f"{num(res['cupons'])} com cupom (score a partir de {dec(cup['t_operacional'])}) · {num(fora['nao_perturbe_P2_parado'])} em silêncio · {num(res['holdout'])} só para comparar"),
            ("IA", "2", "rascunhos por mensagem", "prompt com segmento, score e variáveis · conferência automática · revisor de outra IA"),
            ("Mensagem", "3", "canais", "e-mail, WhatsApp e push, na voz da marca e sem citar risco")]
    fluxo = ('<section class="vz-card"><div class="vz-lbl">O que acontece por trás · do dado à mensagem</div><div class="vz-flux">'
             + _SETA.join(f'<div class="vz-elo" style="--i:{i}"><span>{t}</span><b>{k}</b><em>{u}</em><p>{s}</p></div>' for i, (t, k, u, s) in enumerate(elos))
             + '</div><p class="vz-lead" style="margin-top:16px">A IA não decide nada: quem recebe, por qual canal e com qual oferta é decisão da regra, medida por testes com grupo de controle. '
             'A IA só escreve, e o que ela escreve passa por regras automáticas antes de aparecer.</p></section>')
    links = [("Board Deck", "a recomendação à diretoria em seis slides"), ("Plano de Intervenção", "o executivo de 3 páginas: segmentos, ofertas, testes e ROI"),
             ("Apresentação da Tecnologia", "modelo, validação, erros e o corte do cupom"), ("Model card e notebooks", "métricas, limites e o código narrado")]
    mais = ('<section class="vz-card"><div class="vz-lbl">Para ir mais fundo · o que não está neste app</div><div class="vz-links">'
            + "".join(f'<a href="{ENTREGAVEIS}" target="_blank" rel="noopener"><b>{t}</b><span>{s}</span></a>' for t, s in links)
            + f'<a href="{REPO}" target="_blank" rel="noopener"><b>Repositório</b><span>código, testes e decisões do grupo</span></a></div>'
            '<p class="vz-src">Dados fictícios do case Vitaliza (MBA Inteli, Módulo 2). O data room não traz nomes: nas mensagens, [NOME CLIENTE] marca o lugar do primeiro nome.</p></section>')
    return mo.vstack([mo.Html(heroi), botao, mo.Html('<div style="height:26px"></div>'), painel if painel is not None else mo.Html(""), mo.Html(como + fluxo + mais)], gap=0.6)
