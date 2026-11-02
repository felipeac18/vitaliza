# S10 · o que foi entregue

Entrega em 20/12/2026, com nota. O plano de partida é `../../02_Plano_Elevado.md`; cada desvio do plano, com o motivo, está em `../decisoes.md` (decisões 28 a 58). Os números ficam em `outputs/results.json` (seções `backtest`, `torneio_risco`, `treino_final`, `extracao_torneio`, `genai`, `politica`, `experimentos`, `roi`, `plano_s10`); este resumo não repete valores.

## Modelagem (notebooks 08 a 11)
- **Backtest:** treino empilhado com cortes de jan a mai/26; teste fora do tempo em 31/07, só com não tratados (IPW).
- **Torneio de motores** no mesmo teste: LightGBM calibrado × Jev (Decisions API) × GPT × Gemini × Claude Haiku, todos via OpenRouter. **Venceu o LightGBM**: AUC maior e mais lucro na regra π com contato escasso; nenhum LLM zero-shot entra no score (decisões 31, 34, 36 e 48).
- **Score de produção** = modelo do backtest (com texto e canal de cobrança) + Platt de produção no controle de 31/07; horizonte de 60 dias. O "treino final" do plano (coorte de 31/07, sorteados, braço como covariável, 50 dias) ordenou pior e virou exibição de robustez (decisões 41 e 51).
- **Objetivo 5:** a extração do onboarding é por **regex** (empata com GPT e Gemini nos 50 rótulos, a custo zero; GPT-6 Luna fica de reserva); as variáveis de texto entram no modelo; os **heatmaps ficam fora** (ganho de AUC n.s.) e servem só ao texto da mensagem (decisões 33, 38, 40 e 52).

## Regra de decisão π (notebook 12)
- O estrato decide **se** contatar e **com qual** oferta; o risco ordena a fila; a persona só muda o tom.
- P1: desafio como padrão; cupom opt-in só no braço B do E1. **P2 ativo recebe o desafio**; P2 parado (zero atividade em `atividades.parquet`, todas as origens, nos 2 meses antes do corte) fica em "deixar quieto". R só no E2 (decisões 28 a 30).
- "Não perturbe": φ_dano = 1 [H] e uma só manchete de dano evitado, com a ponte 721 → 609 → 549 pessoas (decisão 57).
- Restrições: pico da curva de lucro, WhatsApp 1.500/mês, CS 300/mês, 1 push por semana, orçamento de cupom de R$ 40 mil reservado com resgate de 100% (decisões 49 e 54).

## Plano de Intervenção e ROI (negócios; notebooks 14 e 15)
- PDF em `reports/s10/` e Excel de ROI de 6 abas, com fórmulas vivas e a mesma `premissas.json` do app.
- **P&L em dois blocos:** Política × Custo do aprendizado (E1, E2 e custo de oportunidade do holdout); cenários pessimista, base e otimista e P(lucro > 0) (decisões 55 e 56).
- **Experimentos:** E1 = 80/20 dentro do P1 (desafio × cupom opt-in); E2 = 50/50 por hash dentro do R (WhatsApp × nada); holdout permanente de 10% (decisão 53).

## GenAI e app (notebook 13 e `app/`)
- Mensagens geradas pelo **GPT-6 Luna** (no lugar do Haiku do plano), com guardrails conferidos pelo Jev (limiar 0,65; abaixo, revisão humana) e juiz cego Gemini (decisões 44 a 46).
- 3.000 mensagens pré-geradas (1.000 por fila: P1, P2 e R); o restante usa template seguro (decisão 58).
- App Marimo no Hugging Face Space "Vitaliza Mod 2 MBA", privado até o professor confirmar: Carteira, Ficha e ROI (decisão 32).
- Todas as chamadas de LLM passam pelo OpenRouter (`src/vitaliza/llm.py`), com teto de gasto e log em `outputs/custos_api.jsonl`.
