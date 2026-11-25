"""Glossário: termo técnico -> palavra simples + dica (tooltip). O texto fica legível para quem não é técnico e a banca ainda vê o termo original."""
import re

from vitaliza.formatos import texto as _texto

# termo técnico: (palavra simples, dica)
TERMOS = {
    "p*_cob": ("corte de cobertura", "p*_cob: score mínimo para receber o desafio por e-mail e push; abaixo dele, errar custa mais do que acertar."),
    "t*": ("corte do cupom", "t*: score mínimo a partir do qual o cupom se paga; sai da fórmula resgate × R$ 35,91 ÷ (efeito extra do cupom × valor de reter)."),
    "E1-A": ("teste do cupom, braço desafio", "E1-A: quem está acima do corte do cupom e foi sorteado para ficar só com o desafio."),
    "E1-B": ("teste do cupom, braço cupom", "E1-B: quem está acima do corte do cupom e foi sorteado para receber o cupom de 30% por 3 meses."),
    "E1": ("teste do cupom", "E1: sorteio 50/50 entre cupom e desafio, só para quem está acima de t*."),
    "E2": ("teste de WhatsApp", "E2: sorteio 50/50 entre WhatsApp e só e-mail, nos 1.500 seguintes da cobertura."),
    "E3": ("teste de ligação", "E3: sorteio 50/50 entre ligação do time e só e-mail, nos 300 maiores scores."),
    "E4": ("teste de religamento", "E4: sorteio 50/50 entre e-mail de religamento e nada, para quem está com a renovação desligada e ainda treina."),
    "holdout": ("grupo de comparação", "holdout: 10% permanente da carteira que não recebe contato; é com ele que se mede o efeito real da política."),
    "decisão 30": ("regra do cliente parado", "Decisão 30 do projeto: quem está parado (sem treinar há 2 meses) fora do anual não é contatado, porque o contato não o move."),
    "SHAP": ("peso de cada fator", "SHAP: método que reparte o score entre os fatores; mostra quanto cada um empurra o risco para cima ou para baixo."),
    "IPW": ("peso amostral", "IPW: peso que corrige o fato de só parte da carteira ter sido sorteada para o controle da campanha de agosto."),
    "Platt": ("calibração", "Platt: ajuste que faz o score virar uma probabilidade de verdade (quem tem 20% sai em ~20% dos casos)."),
    "AUC": ("poder de ordenação (AUC)", "AUC: chance de o modelo dar score maior a quem sai do que a quem fica. 0,50 = acaso; 1,00 = perfeito."),
    "break-even": ("ponto de equilíbrio", "Break-even: o valor a partir do qual a ação deixa de dar prejuízo."),
    "[H]": ("hipótese", "[H]: premissa assumida, ainda sem teste que a comprove."),
}
_PADRAO = re.compile(r"(?<![\w*-])(" + "|".join(re.escape(k) for k in sorted(TERMOS, key=len, reverse=True)) + r")(?![\w-])")


def termo(chave: str, rotulo: str | None = None) -> str:
    """`<abbr>` com a palavra simples (ou `rotulo`) e a dica do termo técnico."""
    simples, dica = TERMOS[chave]
    return f'<abbr class="vz-ab" title="{dica}">{rotulo or simples}</abbr>'


def humanizar(texto: str) -> str:
    """Troca cada termo técnico do texto por uma palavra simples com tooltip (uma passada só: não aninha dicas)."""
    texto = re.sub(r"\(t\* da fórmula\)", "(o da fórmula)", _texto(texto))
    texto = _PADRAO.sub(lambda m: termo(m.group(1)), texto)
    # "acima de t*" virou "acima de corte do cupom": concorda a preposição
    return re.sub(r"\b(acima|abaixo) de (<abbr[^>]*>corte do cupom</abbr>)", r"\1 do \2", texto)


EXPERIMENTOS = {
    "E1-A": ("teste do cupom · fica no desafio", "E1-A"), "E1-B": ("teste do cupom · recebe o cupom", "E1-B"),
    "E2-WhatsApp": ("teste de WhatsApp · recebe WhatsApp", "E2-WhatsApp"), "E2-controle": ("teste de WhatsApp · controle (só e-mail)", "E2-controle"),
    "E3-ligação": ("teste de ligação · recebe ligação", "E3-ligação"), "E3-controle": ("teste de ligação · controle (só e-mail)", "E3-controle"),
    "E4-e-mail": ("teste de religamento · recebe o e-mail", "E4-e-mail"), "E4-controle": ("teste de religamento · controle (nada)", "E4-controle"),
}


def experimento(codigo: str) -> str:
    """Nome simples do braço do teste, com o código técnico na dica."""
    rot, cod = EXPERIMENTOS.get(codigo, (codigo, codigo))
    return f'<abbr class="vz-ab" title="Código técnico: {cod}">{rot}</abbr>'
