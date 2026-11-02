# Notas para a revisão do Felipe (S10)

Leia só no final. Cada item diz o que revisar, onde e quanto tempo leva.

| # | O que revisar | Onde | Tempo |
|---|---|---|---|
| 1 | Conferir 10 dos 50 rótulos de onboarding feitos pela IA (decisão 33) | `outputs/piloto/` | ~10 min |
| 2 | Space está **privado**: liberar só depois de o professor confirmar que o material do case pode ser público | huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba | 2 min |
| 3 | Perguntas da S5 ao professor ainda sem resposta; o projeto seguiu o plano e registrou premissas | `reports/s5/Revisao_Grupo.md` | — |
| 4 | O "Jev Router" do OpenRouter não é o Jev: ele repassa para LLMs gerais (Grok). Usamos o Jev nativo (Decisions API) — decisão 34 | `decisoes.md` | 1 min |
| 5 | Onboarding: o regex acerta 98% da linha inteira nos 50; o ganho do LLM é pequeno porque os textos do case são regulares. Leitura honesta no model card | `outputs/results/extracao_torneio.json` | 3 min |
| 6 | Haiku 5.5 devolveu 4 de 50 respostas sem JSON válido (saída cortada em 300 tokens). Atenção na geração das mensagens: validar e ter fallback | `outputs/custos_api.jsonl` | 2 min |
| 7 | Backtest: LightGBM calibrado com AUC 0,671 [0,641; 0,701] fora do tempo, mas **superestima o nível** do risco (15,4% previsto × 11,7% observado), provavelmente pelo choque do reajuste de mar–mai no treino [H]. O treino final recalibra com o controle de 31/07 | `outputs/results/backtest.json` | 5 min |
| 8 | **Jev não ganhou no risco.** Com a mesma ficha tabular, Jev e os LLMs ordenam o risco perto do acaso (AUC ~0,53 × 0,68 do LightGBM) e não ajudam empilhados. Jev ficou onde decide bem: texto, guardrails, tom e roteamento (decisão 36). É um bom resultado de banca: escolha por teste, não por marca | `outputs/results/torneio_risco.json` | 3 min |
