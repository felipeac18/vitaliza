# Notas para a revisão do Felipe (S10)

Leia só no final. Cada item diz o que revisar, onde e quanto tempo leva.

| # | O que revisar | Onde | Tempo |
|---|---|---|---|
| 1 | Conferir 10 dos 50 rótulos de onboarding feitos pela IA (decisão 33) | `outputs/piloto/` | ~10 min |
| 2 | Space está **privado**: liberar só depois de o professor confirmar que o material do case pode ser público | huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba | 2 min |
| 3 | Perguntas da S5 ao professor ainda sem resposta; o projeto seguiu o plano e registrou premissas | `reports/s5/Revisao_Grupo.md` | — |
| 4 | O "Jev Router" do OpenRouter não é o Jev: ele repassa para LLMs gerais (Grok). Usamos o Jev nativo (Decisions API) — decisão 34 | `decisoes.md` | 1 min |
| 5 | Onboarding: regex, GPT e Gemini empatam (McNemar); vence o regex, a R$ 0 (decisão 38). O texto extraído **melhora o modelo de risco** (+0,016 de AUC, decisão 40) | `outputs/results/extracao_torneio.json` | 3 min |
| 6 | Haiku 5.5 devolveu 4 de 50 respostas sem JSON válido na extração; a causa foi o raciocínio adaptativo gastando o limite de tokens (configuração, não o modelo). Nas mensagens, o raciocínio fica desligado e o GPT-6 Luna venceu (decisão 44) | `outputs/custos_api.jsonl` | 2 min |
| 7 | Backtest: LightGBM calibrado com AUC 0,671 [0,641; 0,701] fora do tempo, mas superestimava o nível (15,4% × 11,7%); corrigido com recalibração no controle de 31/07 (decisão 41). AUC final 0,687 com as variáveis de texto | `outputs/results/backtest.json` | 5 min |
| 8 | **Jev não ganhou no risco.** Com a mesma ficha tabular, Jev e os LLMs ordenam o risco perto do acaso (AUC 0,53–0,56 × 0,70 do LightGBM na arena) e não ajudam empilhados. Jev ficou onde decide bem: texto, guardrails, tom e roteamento (decisão 36). É um bom resultado de banca: escolha por teste, não por marca | `outputs/results/torneio_risco.json` | 3 min |
| 9 | Gasto de API até aqui: US$ 5.43 no total (torneios, mensagens, prévias e narração do vídeo); nenhuma rodada passou de US$ 2. Tudo em `outputs/custos_api.jsonl` | `outputs/custos_api.jsonl` | 1 min |
| 10 | Leia 3 mensagens reais (com emojis) e o placar do juiz cego (4,86 × 3,90 dos templates); veja se a voz está como você quer | app, aba Ficha; `outputs/results/genai.json` | 5 min |
| 11 | **Mudança de desenho com base nos dados:** o modelo do "treino final" do plano ordenava pior o grupo controle (AUC 0,627 × 0,689); o score de produção passou a ser o modelo do backtest recalibrado (decisão 51). Confirme que concorda | `notebooks/11_treino_final.ipynb` | 5 min |
| 12 | Chaves gravadas como secrets no Space (autorizado em 02/11). Mensagens com GenAI: 3.028 clientes (principal + alternativa) + 2.000 prévias em WhatsApp; os outros 8.605 contatos usam template seguro. Gerar o resto custaria ~US$ 2,90: decidir se vale | Hugging Face → Settings | 2 min |
| 13 | Vídeos oficiais (S5 Negócios, S5 Tecnologia, S10 demo) narrados com **Kokoro local, voz pf_dora** (decisão 73); versões ElevenLabs/gpt-audio em `archive (old)/`. **Ouça e assista inteiros antes de compartilhar**; a narração é rotulada como gerada por IA | `Entregaveis Semana 5/` e `Entregaveis Semana 10/` | 10 min |
| 14 | **Acesso do professor ao app:** o Space é privado e a conta pessoal não aceita convidados; para liberar, crie uma organização no HF (eu movo o Space) ou torne-o público depois de confirmar com o professor | HF | 5 min |
| 15 | Revisão do Grupo 13 aplicada (decisões 69–76): pendências 4 (personas v2), 5 (desafio padrão no mensal) e 6 (score de produção recalibrado) **decididas pelo grupo** em 07/11 | `decisoes.md` | — |
| 16 | Decisão 70 (escolha do k restrita a ≥ 4 depois da dedup) é julgamento: o grupo deve confirmar; sem a restrição a regra escolheria k = 3 | `reports/s5` p. 6 | 5 min |
| 17 | Chaves de API ainda carregadas no ambiente desta sessão do Claude (removidas do Windows): feche e reabra o app do Claude | — | 1 min |
| 18 | Vídeo longo do case (`../Video_Explicativo/Vitaliza_Case_Explicado_v2.mp4`, 12:59): narração Kokoro local (pf_dora, pt-br), números pós-dedup, rótulo de IA e Grupo 13. O v1 (15:40, ElevenLabs, números antigos) fica ao lado como reserva. **Ouça inteiro antes de compartilhar.** O `tools/tts.py` (ElevenLabs) foi desativado; a narração usa `tools/tts_kokoro.py` | `Video_Explicativo/` | 15 min |
