"""Segmentação unificada (v3): a mesma árvore serve à persona (como falar) e ao risco (quem priorizar).

Feedback do professor (aula de 09/11/2026): persona e segmentação de risco deveriam ser parecidas; na v2 a persona
era de comportamento (4 grupos, 73% numa só) e o risco vinha só do estrato e do score. A v3 mantém as 4 personas
(nível 1, decisão 21) e abre a maior delas em níveis que também separam o risco:

  nível 1  persona v2 ............ Rotina firme · Treina em companhia · Perdendo o ritmo · Em pausa
  nível 2  modalidade principal .. só dentro de Rotina firme: corrida, pedal, caminhada, força, estúdio
  nível 3  tipo de corredor ...... só dentro de corrida: de prova · longa · 10 km · 5 km

Regras (todas com dado anterior ao corte, mesma janela de `features.features_em`):
- modalidade principal = tipo com mais treinos nos 3 meses-calendário completos antes do corte, depois do início da
  assinatura vigente. Funcional, HIIT e yoga formam "estúdio" (o rótulo HIIT só existe a partir de abr/26, quando
  parte do funcional foi renomeada: juntos a série é contínua);
- corredor de prova = objetivo com data no onboarding, ainda por vir ou vencido há até 90 dias
  (`modelo.texto_em`: evento_futuro ou evento_passou_90d);
- distância = percentil 95 da distância das corridas na janela ("longão"): até 8 km, de 8 a 16 km, acima de 16 km.

O segmento não entra no modelo de risco nem muda a oferta (quem decide a oferta é o estrato da campanha).
Ele descreve onde o risco mora e escolhe o gancho e o tom da mensagem.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import asof, io

ESTUDIO = {"funcional", "hiit", "yoga"}
MODALIDADES = ["corrida", "pedal", "caminhada", "forca", "estudio"]
CORTE_KM = (8.0, 16.0)  # longão (p95 da distância): até 8 = 5 km; 8 a 16 = 10 km; acima = longa
Q_LONGAO = 0.95

# ordem = ordem de exibição; (id, nome, nível 1, nível 2, cor)
SEGMENTOS = [
    ("corrida_prova", "Corredor de prova", "Rotina firme", "Corrida", "#C43B15"),
    ("corrida_longa", "Corredor de longa distância", "Rotina firme", "Corrida", "#D9682B"),
    ("corrida_10k", "Corredor de 10 km", "Rotina firme", "Corrida", "#E39A3B"),
    ("corrida_5k", "Corredor de 5 km", "Rotina firme", "Corrida", "#C08000"),
    ("pedal", "Ciclista", "Rotina firme", "Pedal", "#3A5BD9"),
    ("caminhada", "Caminhante", "Rotina firme", "Caminhada", "#00876A"),
    ("forca", "Força", "Rotina firme", "Força", "#5B6B7A"),
    ("estudio", "Estúdio", "Rotina firme", "Estúdio", "#7A8F2A"),
    ("companhia", "Treina em companhia", "Treina em companhia", "—", "#6A4BC9"),
    ("perdendo", "Perdendo o ritmo", "Perdendo o ritmo", "—", "#1C86B8"),
    ("pausa", "Em pausa", "Em pausa", "—", "#C2417F"),
]
IDS = [s[0] for s in SEGMENTOS]
NOME = {s[0]: s[1] for s in SEGMENTOS}
NIVEL1 = {s[0]: s[2] for s in SEGMENTOS}
NIVEL2 = {s[0]: s[3] for s in SEGMENTOS}
COR = {s[0]: s[4] for s in SEGMENTOS}
NOME_MODALIDADE = {"corrida": "Corrida", "pedal": "Pedal", "caminhada": "Caminhada", "forca": "Força",
                   "estudio": "Estúdio"}

# Ficha de intervenção por segmento. A oferta continua vindo do estrato (mensal, anual ativo, anual parado, R);
# o segmento escolhe o gancho do desafio, o tom e a hipótese de driver [H] que o experimento confirma.
FICHA = {
    "corrida_prova": {
        "quem": "Corre com uma prova ou meta com data: a assinatura serve ao treino para aquele dia.",
        "driver": "Fim do objetivo: passada a prova, some o motivo para pagar [H].",
        "gancho": "Próximo ciclo: plano de recuperação e a próxima meta logo depois da prova.",
        "tom": "Parceria de treinador: reconhecer a preparação e já propor o ciclo seguinte.",
        "teste": "E1 lido por segmento: desafio 'próxima meta' contra o desafio padrão.",
    },
    "corrida_longa": {
        "quem": "Faz longões acima de 16 km; alto volume semanal e rotina de quem treina sério.",
        "driver": "Evolução: quer planilha e métrica; compara com apps de corrida dedicados [H].",
        "gancho": "Desafio de volume com progressão semanal e longão guiado.",
        "tom": "Técnico e direto: números do próprio treino, sem motivacional genérico.",
        "teste": "E1 lido por segmento; acompanhar a renovação nos 60 dias seguintes ao pico de volume.",
    },
    "corrida_10k": {
        "quem": "Corre de 8 a 16 km no treino mais longo; o maior grupo da base.",
        "driver": "Platô: corre sempre o mesmo e perde a novidade; sensível a preço no mensal [H].",
        "gancho": "Desafio de 4 semanas para baixar o tempo dos 10 km.",
        "tom": "Parceria: reconhecer a constância e propor o próximo passo.",
        "teste": "E1 (cupom opt-in × desafio) tem aqui o maior n; leitura principal do experimento.",
    },
    "corrida_5k": {
        "quem": "Corridas curtas, até 8 km; hábito mais leve e menos dependente de meta.",
        "driver": "Hábito frágil: poucas sessões por semana, fácil de trocar por outra rotina [H].",
        "gancho": "Desafio de constância: três corridas por semana durante um mês.",
        "tom": "Leve e encorajador: celebrar a regularidade, sem cobrar desempenho.",
        "teste": "E1 lido por segmento.",
    },
    "pedal": {
        "quem": "Pedala ao ar livre como atividade principal.",
        "driver": "Sazonalidade e clima: o uso cai fora da temporada e o app compete com o ciclocomputador [H].",
        "gancho": "Desafio de quilometragem do mês e rotas do fim de semana.",
        "tom": "Parceria: falar de rota e de quilômetros, sem tom de academia.",
        "teste": "E1 lido por segmento; n menor, leitura como sinal.",
    },
    "caminhada": {
        "quem": "Caminha com regularidade; uso constante e de baixa intensidade.",
        "driver": "Valor percebido: para caminhar, um app gratuito parece bastar [H].",
        "gancho": "Desafio de passos e de dias seguidos, com metas pequenas.",
        "tom": "Acolhedor e simples: celebrar a sequência de dias.",
        "teste": "E1 lido por segmento.",
    },
    "forca": {
        "quem": "Treina força como base, quase sempre com o treino em vídeo do app.",
        "driver": "Conteúdo: sai quando a biblioteca de treinos se repete [H]. É o menor risco entre os ativos.",
        "gancho": "Novo ciclo de treinos de força de 6 semanas.",
        "tom": "Objetivo: o que há de novo e quanto tempo leva.",
        "teste": "Holdout: confirmar que o contato não acorda quem não ia sair.",
    },
    "estudio": {
        "quem": "Funcional, HIIT e yoga em vídeo; treina em casa, com aula guiada.",
        "driver": "Conteúdo e novidade: a renomeação do funcional para HIIT em abr/26 coincide com a mudança de catálogo [H].",
        "gancho": "Série nova de treinos em casa e desafio de frequência semanal.",  # sem "aulas": é marcador da oferta conteúdo
        "tom": "Leve e prático: aula curta, resultado da semana.",
        "teste": "Holdout: confirmar que o contato não acorda quem não ia sair.",
    },
    "companhia": {
        "quem": "Treina com outras pessoas e usa a parte social do app.",
        "driver": "Rede: fica enquanto o grupo fica; o risco é o grupo migrar junto [H].",
        "gancho": "Desafio em dupla ou em grupo.",
        "tom": "Social: convite para fazer junto.",
        "teste": "Sem leitura na campanha (n < 100 por braço); E1 acumula n.",
    },
    "perdendo": {
        "quem": "Treinava e caiu no último mês; ainda aparece, cada vez menos.",
        "driver": "Quebra de rotina: lesão, viagem ou fim de um ciclo [H]. Maior risco previsto da base.",
        "gancho": "Meta pequena de retorno: dois treinos nesta semana.",
        "tom": "Leve e sem cobrança, sem citar ausência.",
        "teste": "Mensal e anual ativo: desafio pela π, com holdout de perto. Anual parado: quieto.",
    },
    "pausa": {
        "quem": "Quase sem treino nos últimos meses; boa parte já desligou a renovação.",
        "driver": "Esquecimento: paga sem usar; a mensagem lembra da cobrança.",
        "gancho": "Volta leve: um treino curto nesta semana, no ritmo da pessoa, sem citar ausência nem cobrança.",
        "tom": "Acolhedor, só quando a regra libera o contato (P1/P2 ativos na cobertura e R ativo no E4).",
        "teste": "P1/P2 ativos: cobertura e E1–E3 pelo score; R ativo: E4 (e-mail de religamento); anual parado: quieto.",
    },
}


def _janela(corte) -> tuple[pd.Timestamp, pd.Timestamp]:
    corte = pd.Timestamp(corte)
    fim = corte.to_period("M") - 1
    return (fim - 2).start_time, corte


def esporte_em(corte) -> pd.DataFrame:
    """Uma linha por assinante ativo em `corte`: modalidade principal e perfil de corrida, só com dado < corte.
    Mesma janela e mesmo filtro de `features.features_em` (3 meses completos, depois do início da assinatura)."""
    ini3, corte = _janela(corte)
    s = asof.status_em(corte).drop_duplicates("user_id", keep="last").set_index("user_id")
    idx = pd.Index(sorted(s.index), name="user_id")
    at = io.atividades()
    at = at[(at["inicio"] >= ini3) & (at["inicio"] < corte) & at["user_id"].isin(idx)].copy()
    at = at[at["inicio"] >= at["user_id"].map(s["inicio"])]
    at["mod"] = at["tipo"].where(~at["tipo"].isin(ESTUDIO), "estudio")
    n = at.groupby(["user_id", "mod"]).size().unstack(fill_value=0).reindex(columns=MODALIDADES, fill_value=0)
    n = n.reindex(idx, fill_value=0)
    tot = n.sum(axis=1)
    out = pd.DataFrame(index=idx)
    out["modalidade"] = n.idxmax(axis=1).where(tot > 0)
    out["pct_modalidade"] = (n.max(axis=1) / tot).where(tot > 0)
    out["n_modalidades"] = (n > 0).sum(axis=1)
    for m in MODALIDADES:
        out[f"n_{m}"] = n[m]
    r = at[at["tipo"].eq("corrida")].groupby("user_id")["distancia_km"]
    out["corrida_longao_km"] = r.quantile(Q_LONGAO).reindex(idx)
    out["corrida_km_semana"] = (r.sum() / 13.0).reindex(idx)
    return out.reset_index()


def atribuir(df: pd.DataFrame) -> pd.Series:
    """Segmento v3 a partir de: persona (v2), modalidade, corrida_longao_km, evento_futuro, evento_passou_90d."""
    per, mod = df["persona"], df["modalidade"]
    ev = (df["evento_futuro"].fillna(0).astype(int) == 1) | (df["evento_passou_90d"].fillna(0).astype(int) == 1)
    km = df["corrida_longao_km"]
    corrida = np.select([ev, km > CORTE_KM[1], km > CORTE_KM[0]], ["corrida_prova", "corrida_longa", "corrida_10k"],
                        default="corrida_5k")
    firme = np.where(mod.eq("corrida"), corrida, mod.fillna("estudio"))
    seg = np.select([per.eq("Treina em companhia"), per.eq("Perdendo o ritmo"), per.eq("Em pausa")],
                    ["companhia", "perdendo", "pausa"], default=firme)
    return pd.Series(pd.Categorical(seg, categories=IDS), index=df.index, name="segmento")


def segmentos_em(corte, personas: pd.DataFrame, texto: pd.DataFrame | None = None) -> pd.DataFrame:
    """user_id, persona, modalidade, perfil de corrida e segmento v3 no corte.
    `personas`: DataFrame(user_id, persona) do mesmo corte (clusters.personas_v2)."""
    from . import modelo
    e = esporte_em(corte)
    t = modelo.texto_em(corte) if texto is None else texto
    d = (personas[["user_id", "persona"]].merge(e, on="user_id", how="left")
         .merge(t[["user_id", "evento_futuro", "evento_passou_90d"]], on="user_id", how="left"))
    d["segmento"] = atribuir(d)
    d["segmento_nome"] = d["segmento"].astype(str).map(NOME)
    return d


def eta2(valor: pd.Series, grupo: pd.Series) -> float:
    """Parcela da variância de `valor` explicada pelas médias de `grupo` (0 a 1)."""
    v = pd.DataFrame({"v": valor, "g": grupo.astype(str)}).dropna()
    m = v["v"].mean()
    entre = (v.groupby("g")["v"].transform("mean") - m).pow(2).sum()
    tot = (v["v"] - m).pow(2).sum()
    return float(entre / tot) if tot > 0 else float("nan")


def taxa_ic(y: pd.Series, z: float = 1.96) -> dict:
    """Taxa com IC95% de Wilson."""
    n = int(len(y))
    if n == 0:
        return {"n": 0, "taxa": None, "ic_lo": None, "ic_hi": None}
    p = float(np.mean(y))
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return {"n": n, "taxa": p, "ic_lo": float(c - h), "ic_hi": float(c + h)}
