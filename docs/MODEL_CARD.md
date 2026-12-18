# Model card · risco de churn da Vitaliza (S10, versão final)

**Grupo 12** (Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião) · MBA em IA e Dados · Inteli · Módulo 2.
**Versão:** S10 final, 25/11/2026, revista em 15/12/2026 (redação v4 do app e limitações apontadas na revisão) (substitui a v1, arquivada em `docs/arquivo/model_card_v1.md`). Estrutura de Mitchell et al. (2019): resumo e modelo (4), uso (1), dados (2 e 3), métricas e análises quantitativas (5 a 11), ética (13), ressalvas (14 e 15).
**Escopo:** este documento é a evidência técnica do modelo. A política de contato, o ROI e o plano de experimentos estão no Plano de Intervenção e no Excel; aqui só entra o que sustenta o score. Todo número vem de `outputs/results.json` e o arquivo é gerado por `tools/gerar_model_card.py` (nada digitado à mão; chaves no fim).

## Resumo em 5 linhas

1. **O que é.** Um LightGBM dá a cada assinante com renovação ligada a chance de sair nos próximos 60 dias. A chance ordena a fila de contato e escolhe quem recebe o cupom. Não decide preço, crédito nem o texto da mensagem.
2. **Quanto vale.** Em 3 dobras fora do tempo, o AUC agregado é 0,663 [0,653; 0,671], contra 0,598 só com calendário e 0,633 da logística. No decil de maior risco a saída é 2,2 vezes a média. Ordena o bastante para agir; não é um oráculo.
3. **Onde paga.** A precisão do cupom é 48,8% [44,6%; 52,4%], contra 30,3% de break-even. Na cobertura, pesa o recall (100%). O ganho do score sobre a regra de estrato é pequeno: R$ 743 por ciclo [IC90 −R$ 1.285; R$ 2.893].
4. **Leitura crítica.** 41% do peso das variáveis é calendário. O score diz **quando** a pessoa pode sair, não **por quê**.
5. **Limites.** O dado de saúde (lesão) saiu do score por LGPD; a calibração desloca +3,4 p.p. entre ciclos; o efeito por pessoa nunca foi medido. "Modelo é foto, não filme": o monitoramento (seção 15) faz parte do modelo.

## 1. Uso pretendido e fora de escopo

**Uso.** Estimar, em cada corte, a chance de um assinante P1 (mensal) ou P2 (anual) com renovação ligada sair em 60 dias. O CRM usa o score no app para decidir quem entra na cobertura (e-mail + push), quem recebe cupom (topo do mensal) e quem ocupa o canal escasso (WhatsApp, ligação do CS). A oferta vem do estrato da campanha de 10/08 e o tom, da persona; o score não escolhe nenhum dos dois.

**Fora de escopo:** público R (renovação desligada: composição, não risco); efeito causal (quem **responde** à mensagem vem da campanha e dos experimentos); preço, crédito, elegibilidade ou qualquer decisão adversa ao cliente; texto que cite score, risco ou saúde.

## 2. Dados e janela

| Item | Valor |
|---|---|
| Corte de pontuação | 30/09/2026 (só dado anterior ao corte; fuso BRT) |
| Rótulo | saiu em 60 dias (janela de 01/10 a 30/11 para o corte de 30/09) |
| Carteira pontuada | 14.753 clientes: P1 (mensal, renovação ligada) 6.107 · P2 (anual, renovação ligada) 6.396 · R (renovação desligada) 2.250 |
| Rótulo do anual | **desligou a renovação ou saiu**: com "saiu em 60 dias", 84% dos anuais teriam rótulo vazio por construção e o AUC sairia inflado |
| Treino | 60.326 linhas (cliente × corte) de 16.298 pessoas, cortes de 01/02 a 01/06 |
| Fica fora | R (modelo); holdout permanente de 1.504 (mede o efeito); 549 anuais parados ("não perturbe": qualquer mensagem elevou o desligamento em 22,0 p.p. [16,9; 27,0] p.p.); R parado (442) |
| Nunca entram | sexo, nascimento, cadastro, o braço da campanha e, desde a decisão 107, **lesão em posts** |

**Sem vazamento.** Toda variável usa só dado anterior ao corte; a CI apaga o dado posterior e confere que nada muda (`tests/test_leakage.py`). 

**Os 254 que saíram antes do sorteio** (entre 01 e 09/08) nunca entram como controle: a mensagem altera o desfecho de quem a recebeu, então a dobra C usa só o braço controle, com peso IPW.


## 3. Variáveis por grupo (26 no score de produção)

| Grupo (nº) | Variáveis | O que representa |
| --- | --- | --- |
| **Calendário** (4) | tempo de casa, dias até a cobrança, meses assinante (3m), plano anual | onde a pessoa está no ciclo de assinatura (quando pode sair) |
| **Comportamento** (14) | dias ativos no mês, dias ativos, último mês × média, tendência de treino, minutos no mês, treinos (3m), % treinos ao ar livre, % treinos em companhia, treinos em companhia (3m), zero treino em 2 meses, sessões no app, sem treino em 3 meses, relógio conectado, conexões sociais, posts no feed (3m) | uso do app e dos treinos (o que o CRM consegue mover) |
| **Texto** (3) | evento-alvo futuro, dias até o evento-alvo, evento-alvo passou há < 90 dias | onboarding e posts lidos por regex; sinais raros e fortes |
| **Pagamento** (5) | recusas de pagamento (90d), já desligou a renovação antes, cobrança pela App Store, cobrança pelo Google Play, cobrança web com cartão | falha e meio de cobrança |

O texto entra como **variável** (regex sobre o onboarding), com regra pré-registrada: só entra se o IC do ganho de AUC na validação excluir zero (ganho de 0,014 [0,009; 0,020] para o conjunto de texto da época). Posts de "intenção de sair" ficam fora: 93% vêm depois do desligamento, são eco. 

**Lesão fora do score (decisão 107).** Post de lesão é dado de saúde (LGPD, art. 11); para decisão automatizada de marketing só caberia consentimento específico, que o data room não registra. O modelo de produção foi retreinado sem essa variável. Custo medido: ΔAUC agregado de **−0,0015** [−0,0035; 0,0002], desprezível. Os números deste card já são os do modelo sem lesão.

## 4. Modelo e baselines

- **Produção:** LightGBM, 470 árvores (hiperparâmetros congelados do backtest), com Platt refeito no controle de 31/07 para o horizonte de 60 dias.
- **Baseline 1, só calendário:** o mesmo LightGBM com tempo de casa, dias até a renovação e plano; é a régua do que o comportamento acrescenta. **Baseline 2:** logística com todas as variáveis.
- **LLM como motor de risco:** em 2.000 clientes, LLMs zero-shot tiveram AUC de 0,54 a 0,56, contra 0,70 do LightGBM. Nenhum entra no score. **Três AUCs, três amostras:** 0,663 é o agregado das 3 dobras fora do tempo (a manchete); 0,687 é só a dobra 01/08 (controle inteiro, com IPW); 0,70 é o AUC cru numa amostra de 2.000 clientes do torneio, sem o peso das dobras. São medidas do mesmo modelo em populações diferentes, não resultados concorrentes.

## 5. Validação temporal (3 dobras)

**Pré-registro** (escrito antes de rodar): cada dobra treina só com cortes cuja janela de rótulo termina antes do corte de teste; 01/07 fica fora porque a janela atravessa a campanha. A manchete é o **agregado** (média das dobras ponderada pelas saídas, IC95% por bootstrap); não se escolhe a melhor dobra.

| Dobra | Cortes de treino | Linhas de treino | Teste (n) | Saídas | Taxa-base |
| --- | ---: | ---: | ---: | ---: | ---: |
| **A** · teste 01/05 | 01/02 a 01/03 | 24.064 | 12.081 | 1.901 | 15,7% |
| **B** · teste 01/06 | 01/02 a 01/04 | 36.280 | 11.965 | 1.820 | 15,2% |
| **C** · teste 01/08 (só controle, IPW) | 01/02 a 01/06 | 60.326 | 2.949 | 342 | 11,6% |

AUC [IC95%]. O AUC é a chance de o modelo dar nota maior a quem sai do que a quem fica: 0,50 é sorteio, 1,00 é perfeito. Lift é quantas vezes a saída do decil de maior risco supera a média.

| Modelo | Dobra A | Dobra B | Dobra C | **Agregado** | PR-AUC agr. | Lift topo 10% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **LightGBM (produção)** | 0,649 [0,636; 0,662] | 0,672 [0,659; 0,686] | 0,687 [0,656; 0,718] | **0,663** [0,653; 0,671] | 0,283 | 2,24× |
| Logística | 0,630 [0,617; 0,643] | 0,636 [0,622; 0,650] | 0,632 [0,599; 0,665] | **0,633** [0,624; 0,642] | 0,249 | 1,92× |
| Só calendário | 0,590 [0,577; 0,604] | 0,602 [0,588; 0,616] | 0,625 [0,592; 0,658] | **0,598** [0,588; 0,608] | 0,200 | 1,59× |

- O comportamento acrescenta **0,064** de AUC sobre o calendário [0,057; 0,072], nas três dobras. O LightGBM supera a logística em 0,030 [0,024; 0,036].
- A dobra C é outra população (só controle, IPW): o AUC maior nela não prova aprendizado.

## 6. Matriz de confusão nos cortes de operação (pessoas e R$)

O contrafactual é "não fazer nada"; a soma das células é o lucro realizado da camada (positivo = lucro, negativo = custo queimado). Pessoas da dobra, reescaladas para a carteira operada, por ciclo de 60 dias.

**Cupom, score ≥ 0,30 (topo 5,3% do mensal; 283 clientes por ciclo)**

| Célula | Pessoas | Lucro por cliente | Lucro no ciclo |
| --- | ---: | ---: | ---: |
| VP (sairia e recebeu cupom) | 144 | R$ 43,92 | R$ 6.324 |
| FP (ficaria e recebeu cupom) | 141 | −R$ 6,42 | −R$ 905 |
| FN (sairia e recebeu só o desafio) | 582 | R$ 30,75 | R$ 17.882 |
| VN (ficaria e recebeu só o desafio) | 4.542 | −R$ 0,51 | −R$ 2.316 |
| **Soma = lucro da camada** |  |  | **R$ 20.985** |

O falso positivo do cupom custa R$ 5,91 de resgate mais R$ 0,51 de e-mail e fadiga (−R$ 6,42 na matriz).

**Cobertura (e-mail + push a todo ativo com score a partir de 0,017; dobra C)**

| Célula | Pessoas | Lucro por cliente | Lucro no ciclo |
| --- | ---: | ---: | ---: |
| VP (sairia e foi contatado) | 1.243 | R$ 34,94 | R$ 43.423 |
| FP (ficaria e foi contatado) | 9.356 | −R$ 0,51 | −R$ 4.772 |
| FN (sairia e não foi contatado) | 0 | R$ 0,00 | R$ 0 |
| VN (ficaria e não foi contatado) | 4 | R$ 0,00 | R$ 0 |
| **Soma = lucro da camada** |  |  | **R$ 38.651** |

Na cobertura o recall é 100% **por construção** (quase todo ativo é contatado); a precisão baixa (11,8%) é aceita porque um alarme falso custa R$ 0,51.

## 7. Trade-off precisão × recall na retenção

> Na cobertura, pesa o recall: deixar passar quem vai sair custa R$ 30,73 no mensal e o alarme falso, R$ 0,51; nas três dobras fora do tempo, a cobertura pegou 100,0% de quem saiu (pior das três). No cupom do mensal, pesa a precisão: cada falso positivo queima R$ 5,91 e o acerto rende R$ 19,40 a mais que o desafio, mas também paga o resgate; no topo de 5,3% do mensal, a precisão foi 46,5% em 01/05, 50,8% em 01/06, 50,5% em 01/08 (controle), contra 30,3% de break-even. Queremos verificar no E1 se o cupom reduz a saída desse grupo além do desafio o bastante para pagar o resgate.

**Regra.** Contato barato e omissão cara: priorizar **recall**. Contato caro ou comissão cara: priorizar **precisão**. O valor de reter parte do LTV: LTV de 12 meses do mensal: R$ 259; contra o CAC de R$ 118, LTV/CAC = 2,2. O corte sai da conta: p\*_cob = custo do contato ÷ (uplift × valor de reter) na cobertura; t\* = (resgate × R$ 35,91) ÷ (uplift extra do cupom × valor de reter) no cupom.

| Camada | Pesa | Preço do erro | Corte | Resultado |
|---|---|---|---|---|
| Cobertura (e-mail + push) | **Recall** | FN R$ 30,73; FP R$ 0,51 (razão 60:1) | score ≥ 0,017 | recall 100%, precisão 11,8% |
| Cupom (topo do mensal) | **Precisão** | FP R$ 5,91; acerto rende R$ 19,40 a mais que o desafio | score ≥ 0,30 (lucro ≥ 90% do máximo entre 0,26 e 0,38) | precisão 48,8% nas 3 dobras, break-even 30,3% |
| Ligação do CS (300/mês) | **Precisão** | R$ 18 por ligação | topo 300 | 48,5% [36,7%; 59,0%] contra 55,2% necessários: **não paga hoje**, vira teste |
| WhatsApp (1.500/mês) | Precisão | R$ 0,40 por mensagem | 1.500 seguintes | 18,1% contra 2,6%: pagaria **se** o efeito existir; nunca medido |

**Precisão canônica do cupom.** A precisão é 48,8% [44,6%; 52,4%], média das três dobras fora do tempo ponderada pelas saídas: 46,5% em 01/05, 50,8% em 01/06 e 50,5% em 01/08 (controle), todas acima do break-even de 30,3%. Na carteira de 30/09, o score calibrado **prevê** 43,7% para o mesmo topo (valor esperado); a **meta** do KPI para escalar o cupom é 45,4%. A "01/08 (controle)" é a dobra C, com só 70 linhas no topo; por isso a manchete é a média das três dobras e não a melhor delas. O cupom para todo o mensal perde R$ 16.716 por ciclo contra a regra de estrato.

## 8. Calibração (k → k+1) e gatilho

O Platt ajustado na dobra k foi testado na k+1 com o mesmo modelo, contra o ajuste in-sample (perfeito por construção).

| Calibra → testa | Taxa-base k | Taxa-base k+1 | Deriva (p.p.) | Viés, Platt de k (p.p.) | Viés, Platt do treino (p.p.) | Viés in-sample (p.p.) | ECE, Platt de k |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A → B | 15,7% | 15,2% | −0,5 | 1,0 | 1,7 | 0,0 | 0,011 |
| B → C | 15,2% | 11,6% | −3,6 | 3,4 | 4,3 | 0,0 | 0,034 |

- A taxa de saída em 60 dias caiu de 16,4% (corte de 01/04) para 11,9% (01/08); um Platt velho superestima o risco.
- Recalibrado no ciclo anterior, o score superestima a saída em até +3,4 p.p. (+6,0 no mensal); sem recalibrar, o Platt do treino chegava a +3,8 p.p. no backtest. Acima de 2 p.p., o gatilho manda recalibrar. Os 3,8 p.p. são do backtest (notebook 08, modelo v1); na tabela acima, o Platt do treino do score de produção aplicado na dobra C dá 4,3 p.p.
- **Gatilho pré-registrado:** refazer o Platt no último ciclo rotulado quando o viés passar de 2,0 p.p. ou a taxa-base mudar mais de 3,0 p.p. Nas dobras **teria disparado** (sim): recalibrar a cada ciclo é rotina.

## 9. Importância das variáveis (SHAP agrupado) e leitura crítica

| Grupo | Dobra C | Carteira 30/09 | Mensal (P1) | Anual (P2) | Fator nº 1 de quantos clientes |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Calendário** | 41% | 41% | 38% | 43% | 66% |
| **Comportamento** | 40% | 39% | 40% | 39% | 23% |
| **Texto** | 9% | 10% | 12% | 8% | 7% |
| **Pagamento** | 11% | 11% | 11% | 11% | 4% |

Maiores variáveis na carteira de 30/09 (|SHAP| médio): tempo de casa 0,292; dias até a cobrança 0,256; posts no feed (3m) 0,172; % treinos ao ar livre 0,138; cobrança pela App Store 0,097; dias ativos, último mês × média 0,072.

**Leitura.** O calendário responde por 41% do |SHAP| na carteira de 30/09 (38% no mensal) e é o fator nº 1 de 66% dos clientes: o score diz sobretudo QUANDO a pessoa pode sair (perto da cobrança, nos primeiros meses). O comportamento soma 39% e é a parte que o CRM move; texto e pagamento são sinais raros e fortes. Por isso o score ordena e escolhe o momento, o estrato da campanha escolhe a oferta, e o comportamento entra no briefing da mensagem; e o baseline só-calendário fica no model card como a régua honesta do que o comportamento acrescenta.

- Importância não é causa. Na Ficha, o top-3 pode trazer fatores que o CRM não move; o briefing da GenAI só usa os de **comportamento**.

**Drivers por segmento testados (nenhum causal).** As hipóteses de "por quê" foram testadas com diferença em diferenças. Natureza: todos correlacionais (nenhum vem de sorteio nem de braço tratado); DiD = quase-experimental.

| Segmento | Hipótese de driver [H] | Efeito [IC95%] | Veredito |
| --- | --- | --- | --- |
| Estúdio | Conteúdo e novidade | −4,5 p.p. [−6,2; −2,9] (DiD) | **refuta** |
| Pedal | Sazonalidade e clima | 2,7 p.p. [−0,5; 5,7] (DiD) | **inconclusivo** |
| Corredor de prova | Fim do objetivo | razão de chances 1,26 [0,94; 1,67] (logística) | **inconclusivo** |

Os demais seguem [H], lidos no E1 e no E5.

## 10. Análise de erros

FN = saiu e o corte não pegou; FP = ficou e o corte pegou. Três dobras agrupadas.

**Leitura.** No mensal, o topo do cupom acerta quem chegou há pouco (4,4 meses de casa nos acertos contra 8,2 em quem escapa) e quem está perdendo ritmo (tendência −0,30 contra 0,00): quem sai com uso estável e mais tempo de casa passa batido. No contato escasso (topo de 10%), escapam 68% das saídas do mensal e 90% do anual, que decide na renovação, longe do corte. Ainda no contato escasso, por fase: Chegando 68%, Firmando 88%, Veterano 97%. Por persona (dobra C): Em pausa 16%, Perdendo o ritmo 25%, Rotina firme 79%, Treina em companhia 88%. O canal de cobrança quase não muda o escape (84% na App Store, 84% no Web Pix): o erro mora no tempo de casa e na tendência.

**O que a política faz com os erros**
- **FN do cupom:** saiu sem cupom, mas recebeu o desafio da cobertura: perde-se só o efeito extra do cupom (Δu × V).
- **FN do contato escasso:** quem sai longe da cobrança e com uso ainda estável: o score (calendário) não vê; o canal escasso fica no topo, e esses recebem o e-mail da cobertura.


## 11. Desafiante: tickets de suporte

Um só desafiante, definido antes: o mesmo LightGBM com 3 variáveis dos tickets dos 90 dias antes do corte e árvores por parada antecipada. **Regra pré-registrada:** só entra se o ganho de lucro da política tiver IC95% acima de zero **e** o AUC não piorar.

| Dobra | AUC produção | AUC desafiante | Lucro v2 produção | Lucro v2 desafiante |
| --- | ---: | ---: | ---: | ---: |
| A | 0,649 | 0,647 | R$ 55.392 | R$ 55.343 |
| B | 0,672 | 0,675 | R$ 53.375 | R$ 53.325 |
| C | 0,687 | 0,682 | R$ 39.743 | R$ 39.587 |
| **Agregado** | 0,663 | 0,663 | · | · |

No agregado, o lucro de dobras de tamanhos diferentes não se soma: a comparação agregada é a diferença abaixo.

| Δ desafiante − produção | Estimativa | IC95% |
| --- | ---: | ---: |
| AUC agregado | 0,000 | [−0,001; 0,002] |
| Lucro da política v2 por ciclo | −R$ 58 | [−R$ 147; R$ 79] |

**Veredito:** MANTÉM o modelo de produção: Δ lucro da política v2 −R$ 58 por ciclo [IC95% −R$ 147; R$ 79], Δ AUC agregado 0,000 [−0,001; 0,002]; no contato escasso, Δ R$ 253 [−R$ 9; R$ 565]. O ganho não passa da régua pré-registrada: os tickets cobrem poucos clientes e o ajuste de árvores não muda a ordem do topo o bastante para mudar o lucro. Só 2,1% dos clientes do primeiro corte têm ticket. Poder do critério baixo, porque o lucro do score muda só nas ~300 decisões de cupom por ciclo (topo do mensal), então o IC do Δ lucro é largo; a evidência principal contra a troca é o Δ AUC agregado, pequeno e com IC colado em zero.

## 12. GenAI: prompt dinâmico, guardrails, verificação e custo

A integração preditivo-generativa acontece no prompt: o **segmento** do cliente, o **score** do LightGBM (com percentil e faixa) e as **variáveis** reais do treino entram em blocos, junto com a oferta e o canal que a regra escolheu. O app ([Hugging Face Space](https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba), duas abas: Capa e Cliente) mostra esse prompt ao lado da mensagem gerada ao vivo.

- **Prompt dinâmico** (`mensagens.montar_prompt`, versão v3): parte fixa com voz da marca e regras; parte variável em JSON por cliente com **persona** (tom), **plano**, **canal**, **oferta única**, **fatos reais do treino** (os únicos números citáveis) e `contexto_do_modelo` (**segmento**, gancho do segmento, fase de tempo de casa, faixa de risco, até 3 fatores de comportamento). O contexto só orienta foco e tom e **nunca pode ser citado**.
- **Gerador:** openai/gpt-6-luna. **Travas:** 19 checagens por mensagem (17 determinísticas e 2 do verificador), todas em 100% na saída final. As determinísticas cobrem: tamanho, assunto, emojis, oferta única, canal, jargão de dados, culpa, urgência falsa, promessa de resultado, **saúde e lesão**, dados pessoais, números que conferem, CTA, JSON válido.
- **Verificador de culpa e voz:** google/gemini-3.1-flash-lite (o Jev não entrou nesta rodada). O tom vem de rodízio determinístico entre variantes compatíveis.
- **Lote de 30/09 (`genai_v2`):** 2.580 mensagens para 1.818 clientes. Aprovação na 1ª tentativa 77,0%; após nova tentativa 82,7%; 447 (17,3%) caíram em template; guardrails em 100% na saída final.
- **Regeração do gancho (decisão 112):** 1.527 mensagens refeitas por falha no gancho do segmento ou oferta alterada; 723 removidas (fora de escopo ou canal mudou); gancho correto em 100% das saídas do LLM no lote final.
- **Custo** (tabela do provedor, câmbio de R$ 5,50 por dólar): **R$ 2,42 por mil mensagens** (US$ 0,44); lote de R$ 6,24 (US$ 1,13), dentro do teto de R$ 11,00 (US$ 2,00); a regeração do gancho custou mais R$ 3,88 (US$ 0,71).
- **Redação v4, a do app ao vivo (`genai_v4`, `src/vitaliza/redacao.py`):** o redator (openai/gpt-6-luna) escreve dois rascunhos por chamada, em JSON estrito, seguindo um guia de redação; uma conferência determinística (marca, oferta, números, canal, estilo e gancho do segmento) reprova o que foge da regra; um revisor de outra família (google/gemini-3.1-flash-lite) dá nota de 1 a 5 e veta culpa ou dado sensível; vai o rascunho com a melhor nota. Se a conferência reprova os dois, ou se o revisor veta ou dá nota abaixo de 3, o redator reescreve com esses motivos (até 4 tentativas); só então entra o texto-padrão seguro. Se o revisor principal não responde, entram os reservas (GPT-6.1 Terra e Claude Haiku 5.5), também com retenção zero de dados. Medida em 22 clientes contatados (amostra estratificada por segmento, rodízio de e-mail, WhatsApp e push): aprovação na 1ª tentativa 100,0% (lote v3: 77,0%); final 100,0% (v3: 82,7%); texto-padrão 0,0% (v3: 17,3%); nota média do revisor 4,39 (mínima 3,00); R$ 4,52 por mil mensagens (v3: R$ 2,42); latência mediana de 4,1 s (v3: 4,6 s). **Os dois lados:** a v4 confere mais (estilo, gancho do segmento e uma segunda leitura independente) e custa cerca do dobro por mensagem; em troca, mais textos passam de primeira e nenhum cai no texto-padrão. Limite registrado na própria medição: amostra pequena, medida pelo próprio pipeline (o revisor é uma IA): compara o processo, não substitui leitura humana nem teste A/B. As 2.580 mensagens pré-geradas em lote continuam sendo da v3.
- **Nome do cliente:** o data room não traz nomes; o texto usa um marcador que o app e os entregáveis mostram como **[NOME CLIENTE]**.
- **Limite do verificador:** a confiança média é 1,00, quase 1,0 em tudo. Isso mostra que ele quase nunca discorda, **não** que a revisão humana seja desnecessária: um verificador que não discrimina não prova ausência de culpa ou de tom errado. Amostragem humana antes do envio continua recomendada.
- **E5, o teste da personalização:** o texto da IA com o gancho do segmento aumenta a adesão ao desafio (e não piora a saída) contra o template. Sorteio 50/50 por hash (sal 'texto'); desfecho primário: adesão ao desafio em 14 dias (clique/inscrição); base = clique do desafio em agosto; guarda: saída em 60 dias. Com 5.254 contra 5.349 por ciclo, o efeito mínimo detectável é de 1,9 p.p. de adesão. A referência de [H] +15% relativos na adesão é hipótese.

## 13. Ética e LGPD

- **Saúde fora do score e fora do texto.** A lesão em posts saiu do modelo (decisão 107) e o guardrail impede qualquer menção a saúde na mensagem. A pausa de até 60 dias é opção de **autoatendimento**: quem a pede declara o motivo (base: consentimento); o post de lesão não escolhe quem a recebe. Status: [H] não testada; opção de autoatendimento no playbook, com o motivo declarado pelo cliente (base: consentimento, LGPD art. 11, I); o post de lesão não é usado para escolher quem recebe; fora do ROI.
- **Idade e gênero não decidem.** Sexo e nascimento ficam fora do modelo; a oferta não varia por canal de cobrança (pode carregar renda [H]).
- **"Não perturbe" também é ética:** o anual parado reage mal a qualquer mensagem (+22,0 p.p. de desligamento); a política o deixa quieto.
- **Sem efeito adverso.** Nenhum preço, crédito ou elegibilidade usa o score. Cupom só opt-in, no máximo 1 vez a cada 12 meses, em experimento com guardrail de dano.
- **Privacidade.** Fichas enviadas aos LLMs são tipadas e **sem identificadores**; chamadas com retenção zero e sem treino nos dados; dados brutos fora do repositório.

## 14. Limitações honestas

1. **Poder moderado.** O score ordena, não prevê com segurança cada pessoa. A dobra C é pequena (2.949 pessoas, 342 saídas; o cupom nela tem 70 linhas).
2. **Precisão na carteira de 30/09.** O score calibrado prevê 43,7% para o topo do cupom, abaixo da manchete histórica; a meta para escalar o cupom é 45,4% (1,5 × break-even) e só o E1 diz se ela é atingida.
3. **Uplift por pessoa não existe.** "Risco em nível" e a persistência φ = 0,5 são [H]; cupom, WhatsApp e CS não foram testados no P1/P2, e o custo desses canais é aprendizado.
4. **Janelas e dobras.** Rótulo de 60 dias contra uplift de 51 (φ cobre a diferença [H]); a dobra B é levemente otimista.
5. **Extração do onboarding por regex:** 88% da linha inteira [76,2%; 94,4%] em 50 casos, medida contra **rótulos feitos à mão por um integrante**: Luca Gatti rotulou as 50 respostas só pelo texto, sem ver os rótulos da IA nem o regex (decisão 137; protocolo em `outputs/piloto/rotulagem_grupo/` e `tools/juntar_rotulos.py`). Com essa referência, o regex empata com o GPT pelo McNemar e vence pelo custo. É a referência de uma pessoa: uma segunda pessoa rotulando parte das respostas mediria a concordância entre rotuladores.
6. **GenAI sem juiz independente:** no lote v3, o verificador é um LLM leve e não discrimina; na v4, o revisor dá notas que variam, mas também é uma IA e foi medido em só 22 clientes. A qualidade vem de regras automáticas, leitura humana por amostra e, para o efeito, do E5.
7. **Segmento "Treina em companhia" depende essencialmente de uma variável.** O uso que o separa do resto é o treino em grupo (mediana de 4 treinos em companhia em 3 meses, contra 0 na base); se essa variável mudar de definição, o segmento muda junto. Por isso o grupo decidiu descrevê-lo como regra declarada (quem treina acompanhado), não como descoberta estatística; a composição do segmento não mudou (decisão 126).
8. **Robustez do k-means: duas personas são firmes, duas são leitura.** Na análise de robustez (sementes, k e variáveis; notebook 23), "Em pausa" aparece em todas as versões; "Perdendo o ritmo" só se separa com k a partir de 5. O grupo manteve as 4 personas e passou a descrever "Perdendo o ritmo" como alerta e "Treina em companhia" como regra declarada (decisão 126). O score não usa a persona; ela orienta o tom da mensagem e a leitura dos segmentos.

O domínio do calendário (seção 9) e a deriva de calibração (seção 8) são limitações do modelo e já estão tratadas nessas seções.

## 15. Monitoramento: "modelo é foto, não filme"

A taxa de saída foi de 16,4% para 11,9% em quatro meses. O score de 30/09 é uma foto; o holdout permanente de 1.504 clientes dá o rótulo limpo a cada ciclo. Para cada KPI: o **esperado** é o valor do cenário base; a **meta para escalar** é o valor com que o ciclo ainda rende ROI ≥ 2×; o **gatilho** é o pior aceitável, que dispara a ação da última coluna:

| KPI | Esperado | Meta para escalar | Gatilho | O que fazer no gatilho |
| --- | --- | --- | --- | --- |
| Uplift da política | 3,5 p.p. | 2,6 p.p. | 0,9 p.p. | abaixo do uplift que zera o lucro do ciclo por 2 leituras → parar e rever oferta e canal |
| Retenção em 60 dias da cobertura | 92,3% | 91,4% | 89,8% | na retenção que zera o lucro do ciclo → parar e rever |
| Payback do ciclo | 1 mês | 2 meses | 4 meses | no payback do pessimista ou pior → rever custo de canal e cupom |
| Payback do projeto | 8 meses | 11 meses | 12 meses | sem payback em 12 meses → rever escopo da implantação (no pessimista o projeto não se paga em 36) |
| Custo por retido incremental (caixa) | R$ 25 | R$ 34 | R$ 118 | ≥ CAC: reter custaria mais que adquirir → cortar o canal mais caro |
| Custo por retido incremental (com fadiga) | R$ 57 | R$ 78 | R$ 118 | ≥ CAC → reduzir a frequência de contato |
| Precisão do cupom (topo do mensal acima de t*) | 43,7% | 45,4% | 30,3% | abaixo do break-even por 2 ciclos → subir o percentil do cupom ou recalibrar |
| Resgate do cupom (r) | 16,4% | 15,8% | 32,9% | acima de 2 × clique → recalcular t* |
| Descadastro por envio (fadiga) | sem linha de base [H] | 0,20% | 0,50% | acima do gatilho em um dia → pausar o envio e rever texto e frequência |
| Mensagens que caem no template seguro | 17,3% | 10,0% | 25,0% | acima do gatilho → pausar o lote e rever briefing, gancho e guardrails |
| Uso do orçamento | 11,3% | 17,7% | 100,0% | reserva acima do teto: o braço cupom encolhe antes do sorteio |

Também: AUC no holdout a cada 2 meses (abaixo de 0,653, retreinar [H]); calibração (viés acima de 2,0 p.p. ou deriva acima de 3,0 p.p., refazer o Platt); PSI > 0,2 no top-10 SHAP [H].

**Artefato:** `outputs/cache/modelo_final.pkl` (modelo "producao"), 14.753 clientes pontuados em 30/09. Reprodução: `tools/treinar_producao_v2.py`, notebooks `18_validacao_v2` e `19_desafiante`, `pytest -q tests`.

## Rastreabilidade

Gerado em 18/12/2026 por `tools/gerar_model_card.py` a partir de 222 chaves de `outputs/results.json` (`validacao` 84; `threshold` 27; `genai_v2` 19; `roi_v2` 14; `desafiante` 11; `genai_v4` 11; `canonicos` 8; `experimentos_v2` 8; `politica_v2` 7; `backtest` 6; `base` 5; `drivers` 4; `torneio_risco` 4; `campanha` 3; `extracao_torneio` 3; `treino_final` 3; `genai` 2; `perfil_segmentos` 2; `texto` 1). Lista completa em `docs/MODEL_CARD_chaves.json`.
