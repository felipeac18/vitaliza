# S10 · estrutura registrada (nada construído ainda)

Entrega em 20/12/2026, com nota. Fonte: `../../02_Plano_Elevado.md`, seções 2 a 5. O código de `src/vitaliza/` da S5 é a base.

## Modelagem
- **Backtest:** treino empilhado com cortes de 31/01 a 31/05; teste fora do tempo em 31/07, só com não tratados (IPW), reportado também sem peso.
- **Treino final:** coorte de 31/07, só os sorteados, rótulo de 10/08 a 29/09 (50 dias, declarado), braço como covariável e pontuação como controle. Os 254 que saíram entre 01 e 09/08 nunca entram como controle.
- **Pontuação:** 30/09.
- **Sequência de modelos:** regressão logística → árvore → RF → LightGBM.
- **Avaliação:** calibração, SHAP com top-3 por cliente, erros por plano e canal, precisão × recall em R$.
- **Objetivo 5:** onboarding (LLM × regex), posts (regex), heatmaps (pixels); 100 rótulos por fonte.

## Regra de decisão π
- O estrato decide **se** contatar e **com qual** oferta; o risco **ordena** a fila; a persona decide **como falar**.
- Desafio é o padrão no mensal; nenhum contato com P2; cupom só como braço de teste.
- Restrições que mandam: pico da curva de lucro, WhatsApp 1.500/mês, CS 300/mês, 1 push por semana; orçamento de R$ 40 mil não aperta com cupom opt-in (prelim.).

## Plano de Intervenção (negócios)
- Página de decisão do CFO; matriz em 3 camadas com a aba "deixar quieto".
- Curva de lucro de 3 políticas (por risco, por uplift, todos).
- ROI em cenários (r, φ, k) com P(lucro > 0); payback; KPIs.
- 2 experimentos (cupom opt-in × desafio no mensal; WhatsApp para anual desligado) + holdout de 10%, com MDE.

## Excel (6 abas)
Premissas · Economia unitária · Break-even · P&L e payback · Sensibilidade · Checks. JSON único de premissas compartilhado com o app.

## App (Marimo, HF Space PRO)
- **Telas:** Carteira (abas P1, P2, R e "deixar quieto", ordenada por lucro, toggle "por risco"); Ficha (re-score ao vivo, 3 fatores SHAP, briefing, mensagem em JSON com guardrails, custo em R$); ROI.
- **Mensagens:** pré-geradas em lote (Claude Haiku 5.5) + geração ao vivo limitada (5 por sessão, US$ 0,50/dia).
- **Engenharia:** CI com 4 testes (leakage, regra de decisão, guardrails, ROI Python = Excel); `experiments.csv`; log de custo JSONL; cron de `/health`.
- **Documentação:** model card; vídeo de 3 minutos; cache de uma chamada real.
- **Chaves de API e deploy:** só quando o app for montado.

## Atualizações depois da S5 (02/11)
O kickoff completo da S10 está em `../04_Kickoff_Entregavel_Semana_10.md` (fora do repo, na pasta do módulo).

- **Personas v2:** Rotina firme, Treina em companhia, Perdendo o ritmo e Em pausa. "Começando agora" saiu; ver decisões 21 e 26. Com a renovação ligada, saem no mesmo ritmo; o que difere é a reação à mensagem.
- **Decisões abertas para o início da S10:**
  - contato com o P2 ativo (o desafio reduziu o desligamento, ✓ Holm);
  - desafio como padrão no mensal (n.s. após Holm);
  - "parado" medido por todas as origens.
- **"Parado" na regra π:** usar `atividades.parquet` (todas as origens), não `uso_mensal` (decisão 14).
- **Piloto de extração:** pronto em `notebooks/07_piloto_extracao.py`. Faltam os 50 rótulos do grupo e a chamada ao LLM.
