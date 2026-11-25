# Model card · risco de churn da Vitaliza (S10, versão final)

**Grupo 12** (Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião) · MBA em IA e Dados · Inteli · Módulo 2 · trilha de Tecnologia.
**Versão:** S10 final, 25/11/2026 (substitui a v1, arquivada em `docs/arquivo/model_card_v1.md`). Estrutura de Mitchell et al. (2019): detalhes do modelo (resumo, 4), uso pretendido (1), fatores e métricas (5 a 10), dados (2 e 3), análises quantitativas (5 a 11), ética (13) e ressalvas (14 e 15).
**Como ler:** cada seção abre com a resposta em linguagem simples; as tabelas vêm depois. Todo número vem de `outputs/results.json` (notebooks 08 a 19). Este arquivo é gerado por `tools/gerar_model_card.py` a partir de `docs/model_card_template.md`; nada foi digitado à mão e as chaves usadas estão no fim.

## Resumo em 5 linhas

1. **O que é.** Um LightGBM dá a cada assinante com renovação ligada a chance de sair nos próximos 60 dias. A chance ordena a fila de contato e escolhe quem recebe o cupom. Ela não decide preço, crédito nem o texto da mensagem.
2. **Quanto vale.** Em 3 dobras fora do tempo, o AUC agregado é 0,663 [0,653; 0,671], contra 0,598 de um modelo só com calendário e 0,633 da logística. No decil de maior risco, a taxa de saída é 2,2 vezes a média. Ordena o bastante para agir, mas não é um oráculo.
3. **Onde paga.** No cupom, a precisão do topo é 48,8%, contra 30,3% de break-even. Na cobertura, o que importa é o recall (100%). O ganho do score sobre a regra de estrato sozinha é pequeno: R$ 743 por ciclo [IC90 −R$ 1.285; R$ 2.893].
4. **Leitura crítica.** 41% do peso das variáveis é de calendário (tempo de casa e dias até a cobrança). O score diz **quando** a pessoa pode sair, não **por quê**.
5. **Limites.** A calibração se desloca até 3,4 p.p. entre ciclos, o efeito da mensagem por pessoa nunca foi medido e o desafiante com tickets de suporte não entrou. "Modelo é foto, não filme": o monitoramento (seção 15) é parte do modelo.

## 1. Uso pretendido e fora de escopo

**Uso pretendido.** Estimar, em cada corte, a chance de um assinante P1 (mensal) ou P2 (anual) com renovação ligada sair em 60 dias. O time de CRM usa o score no app (Carteira e Ficha) para três decisões: quem entra na cobertura (e-mail + push), quem recebe cupom (topo do mensal) e quem ocupa o canal escasso (WhatsApp e ligação do CS). A oferta vem do estrato da campanha de 10/08 e o tom vem da persona; o score não escolhe nenhum dos dois.

**Fora de escopo**
- Público R (renovação já desligada): é composição, não risco; fica fora do modelo.
- Efeito causal: o modelo não diz quem **responde** à mensagem. Isso vem da campanha de 10/08 e dos experimentos E1 a E4.
- Preço, crédito, elegibilidade ou qualquer decisão adversa ao cliente.
- Texto ao cliente que cite score, risco ou dado de saúde.

## 2. Dados e janela

| Item | Valor |
|---|---|
| Corte de pontuação | 30/09/2026 (só dado anterior ao corte; fuso BRT) |
| Rótulo | saiu em 60 dias (2 meses-calendário, janela de 01/10 a 30/11 para o corte de 30/09) |
| Carteira pontuada | 14.753 clientes: P1 (mensal, renovação ligada) 6.107 · P2 (anual, renovação ligada) 6.396 · R (renovação desligada) 2.250 |
| Rótulo do anual | **desligou a renovação ou saiu**. Com "saiu em 60 dias", 84% dos anuais teriam rótulo vazio por construção e o AUC sairia inflado |
| Treino | 60.326 linhas (cliente × corte) de 16.298 pessoas, cortes de 01/02 a 01/06 |
| Fica fora do modelo ou do contato | R (modelo); holdout permanente de 1.504 (mede o efeito); 549 anuais parados ("não perturbe": qualquer mensagem elevou o desligamento em 22,0 p.p. [16,9; 27,0] p.p.); R parado (442); 22 abaixo do break-even de cobertura |
| Nunca entram no modelo | sexo, data de nascimento, data de cadastro e o braço da campanha (testado em `test_braco_da_campanha_nao_e_feature`) |

**Sem vazamento.** Toda variável usa só dado anterior ao corte; a CI apaga o dado posterior e confere que nada muda (`tests/test_leakage.py`). Treinos duplicados entre app e relógio foram removidos antes (9.383 pares).

**Os 254 que saíram antes do sorteio.** A campanha de 10/08 sorteou quase toda a coorte de 31/07, e a mensagem altera o desfecho de quem a recebeu. Por isso a dobra C usa só o braço controle, com peso IPW (inverso da chance de ser controle); quem saiu entre 01 e 09/08 nunca entra como controle.

## 3. Variáveis por grupo (27 no total)

| Grupo (nº) | Variáveis | O que representa |
| --- | --- | --- |
| **Calendário** (4) | tempo de casa, dias até a cobrança, meses assinante (3m), plano anual | onde a pessoa está no ciclo de assinatura (quando pode sair) |
| **Comportamento** (14) | dias ativos no mês, dias ativos, último mês × média, tendência de treino, minutos no mês, treinos (3m), % treinos ao ar livre, % treinos em companhia, treinos em companhia (3m), zero treino em 2 meses, sessões no app, sem treino em 3 meses, relógio conectado, conexões sociais, posts no feed (3m) | uso do app e dos treinos (o que o CRM consegue mover) |
| **Texto** (4) | evento-alvo futuro, dias até o evento-alvo, evento-alvo passou há < 90 dias, posts de lesão ou pausa (90d) | onboarding e posts lidos por regex; sinais raros e fortes |
| **Pagamento** (5) | recusas de pagamento (90d), já desligou a renovação antes, cobrança pela App Store, cobrança pelo Google Play, cobrança web com cartão | falha e meio de cobrança |

O texto entra como **variável** (regex sobre onboarding e posts), com regra pré-registrada: só entra se o IC do ganho de AUC na validação excluir zero (ganho de 0,014 [0,009; 0,020]). Posts de "intenção de sair" ficam fora: 93% vêm depois do desligamento, são eco e não sinal. Variáveis de esporte e de heatmap foram testadas e ficaram fora do score (o IC inclui zero).

## 4. Modelo e baselines

- **Produção:** LightGBM com 470 árvores (hiperparâmetros congelados do backtest) e calibração de Platt refeita no controle da coorte de 31/07, com horizonte de 60 dias.
- **Baseline 1, só calendário:** o mesmo LightGBM com 3 variáveis (tempo de casa, dias até a renovação, plano). É a régua honesta de "o que o comportamento acrescenta".
- **Baseline 2, logística** com todas as variáveis.
- **Escada de complexidade** (dobra C): logística 0,634, árvore 0,647, random forest 0,668, LightGBM 0,688.
- **LLM como motor de risco:** em 2.000 clientes, LLMs zero-shot ficaram com AUC de 0,54 a 0,56, contra 0,70 do LightGBM. Nenhum entra no score; os LLMs ficam com o texto e a verificação.

## 5. Validação temporal (3 dobras, sem vazamento)

**Pré-registro** (escrito antes de rodar): cada dobra treina só com cortes cuja janela de rótulo termina antes do corte de teste; o corte 01/07 fica fora porque a janela dele atravessa a campanha. A manchete é o **agregado** (média das dobras ponderada pelo número de saídas, IC95% por bootstrap dentro de cada dobra). Não se escolhe a melhor dobra.

| Dobra | Cortes de treino | Linhas de treino | Teste (n) | Saídas | Taxa-base |
| --- | ---: | ---: | ---: | ---: | ---: |
| **A** · teste 01/05 | 01/02 a 01/03 | 24.064 | 12.081 | 1.901 | 15,7% |
| **B** · teste 01/06 | 01/02 a 01/04 | 36.280 | 11.965 | 1.820 | 15,2% |
| **C** · teste 01/08 (só controle, IPW) | 01/02 a 01/06 | 60.326 | 2.949 | 342 | 11,6% |

AUC [IC95%] por dobra e agregado. O AUC é a chance de o modelo dar nota maior a quem sai do que a quem fica: 0,50 é sorteio, 1,00 é perfeito. Lift é quantas vezes a taxa de saída do decil de maior risco supera a média.

| Modelo | Dobra A | Dobra B | Dobra C | **Agregado** | PR-AUC agr. | Lift topo 10% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **LightGBM (produção)** | 0,649 [0,636; 0,662] | 0,672 [0,659; 0,686] | 0,687 [0,656; 0,718] | **0,663** [0,653; 0,671] | 0,283 | 2,24× |
| Logística | 0,630 [0,617; 0,643] | 0,636 [0,622; 0,650] | 0,632 [0,599; 0,665] | **0,633** [0,624; 0,642] | 0,249 | 1,92× |
| Só calendário | 0,590 [0,577; 0,604] | 0,602 [0,588; 0,616] | 0,625 [0,592; 0,658] | **0,598** [0,588; 0,608] | 0,200 | 1,59× |

**Leitura**
- O comportamento acrescenta **0,064** de AUC sobre o calendário [0,057; 0,072], nas três dobras (0,059, 0,070, 0,063). O LightGBM supera a logística em 0,030 [0,024; 0,036].
- O AUC sobe com o histórico de treino (A com 2 cortes, C com 5), mas a dobra C é outra população (só controle, IPW): a subida não prova aprendizado. O número de árvores saiu de uma validação em 01/06, então a dobra B é levemente otimista.
- O modelo é moderado, e por isso a política não depende dele para evitar prejuízo (seção 7).

## 6. Matriz de confusão nos cortes de operação (contagem e R$)

Cada corte tem um custo de erro diferente, então a matriz vem em pessoas **e** em R$. Convenção única: o contrafactual é "não fazer nada" e a soma das células é o lucro realizado da camada (positivo = lucro, negativo = custo queimado). Pessoas da dobra, reescaladas para a carteira operada, por ciclo de 60 dias.

**Cupom no corte 0,30 (topo 5,3% do mensal; dobra de 31/07)**

| Célula | Pessoas | Lucro por cliente | Lucro no ciclo |
| --- | ---: | ---: | ---: |
| VP (sairia e recebeu cupom) | 144 | R$ 43,92 | R$ 6.324 |
| FP (ficaria e recebeu cupom) | 141 | −R$ 6,42 | −R$ 905 |
| FN (sairia e recebeu só o desafio) | 582 | R$ 30,75 | R$ 17.882 |
| VN (ficaria e recebeu só o desafio) | 4.542 | −R$ 0,51 | −R$ 2.316 |
| **Soma = lucro da camada** |  |  | **R$ 20.985** |

O falso positivo do cupom custa R$ 5,91 de resgate mais R$ 0,51 de e-mail e fadiga (−R$ 6,42 na matriz).

**Cobertura (desafio por e-mail + push a todo ativo com risco acima de 1,7%; dobra C)**

| Célula | Pessoas | Lucro por cliente | Lucro no ciclo |
| --- | ---: | ---: | ---: |
| VP (sairia e foi contatado) | 1.243 | R$ 34,94 | R$ 43.423 |
| FP (ficaria e foi contatado) | 9.356 | −R$ 0,51 | −R$ 4.772 |
| FN (sairia e não foi contatado) | 0 | R$ 0,00 | R$ 0 |
| VN (ficaria e não foi contatado) | 4 | R$ 0,00 | R$ 0 |
| **Soma = lucro da camada** |  |  | **R$ 38.651** |

Precisão e recall por dobra:

| Dobra | Cupom: precisão | Cupom: recall (no P1) | Cupom: lucro | Cobertura: precisão | Cobertura: recall | Cobertura: lucro |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 46,5% | 14,2% | R$ 27.280 | 15,9% | 100,0% | R$ 54.492 |
| B | 50,8% | 15,8% | R$ 27.113 | 15,3% | 100,0% | R$ 52.214 |
| C | 50,5% | 19,8% | R$ 20.985 | 11,7% | 100,0% | R$ 38.651 |

Na cobertura o recall é 100% **por construção** (contata-se quase todo ativo; ficam de fora só os parados e 22 abaixo do break-even). A precisão baixa (11,8%) é aceita porque um alarme falso custa R$ 0,51.

## 7. Trade-off precisão × recall na retenção

> Na cobertura, pesa o recall: deixar passar quem vai sair custa R$ 30,73 no mensal e o alarme falso, R$ 0,51; nas três dobras fora do tempo, a cobertura pegou 100,0% de quem saiu (pior das três). No cupom do mensal, pesa a precisão: cada falso positivo queima R$ 5,91 e o acerto rende R$ 19,40 a mais que o desafio, mas também paga o resgate; no topo de 5,3% do mensal, a precisão foi 46,5% em 01/05, 50,8% em 01/06, 50,5% em 01/08 (controle), contra 30,3% de break-even. Queremos verificar no E1 se o cupom reduz a saída desse grupo além do desafio o bastante para pagar o resgate.

**Regra.** Contato barato e perda alta por erro de omissão: priorizar **recall**. Contato caro ou com erro de comissão caro: priorizar **precisão**. O corte sai da conta e não de um limiar fixo: p\*_cob = custo do contato ÷ (uplift × valor de reter) na cobertura, e t\* = (resgate × R$ 35,91) ÷ (uplift extra do cupom × valor de reter) no cupom.

| Camada | O que pesa | Preço do erro | Corte | Resultado |
|---|---|---|---|---|
| Cobertura (e-mail + push) | **Recall** | falso negativo R$ 30,73; falso positivo R$ 0,51 (razão de 60 para 1) | risco ≥ 1,7% | recall 100%, precisão 11,8% |
| Cupom (topo do mensal) | **Precisão** | falso positivo R$ 5,91; o acerto rende R$ 19,40 a mais que o desafio | score ≥ 0,30 (lucro ≥ 90% do máximo entre 0,26 e 0,38) | precisão 48,8% nas 3 dobras, contra 30,3% de break-even |
| Ligação do CS (300 por mês) | **Precisão** | R$ 18 por ligação | topo 300 | precisão 48,5% [36,7%; 59,0%] contra 55,2% necessários: **não paga hoje**; vira teste (E3) |
| WhatsApp (1.500 por mês) | Precisão | R$ 0,40 por mensagem | 1.500 seguintes | precisão 18,1% contra 2,6% necessários: pagaria **se** o efeito existir; nunca foi medido (E2) |

Cortes avaliados (carteira de 30/09, valores esperados por ciclo):

| Corte | Clientes por ciclo | Precisão | Recall | Perda por FN (líquida) | Lucro esperado |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cobertura (p ≥ p*_cob ≈ 0,017) | 10.603 | 11,8% | 100,0% | R$ 0 | R$ 38.240 |
| Só o topo de 10% da base (contato escasso) | 1.332 | 27,0% | 28,7% | R$ 34.627 | R$ 11.982 |
| Cupom com score ≥ 0,20 | 905 | 30,8% | 37,9% | R$ 10.476 | R$ 8 |
| Cupom com score ≥ 0,30 (t\*) | 283 | 50,5% | 19,8% | R$ 13.522 | R$ 743 |
| Cupom com score ≥ 0,40 | 152 | 47,0% | 9,6% | R$ 15.254 | R$ 633 |
| Cupom para todo o mensal (ingênua) | 5.408 | 13,4% | 100,0% | R$ 0 | −R$ 16.716 |

O cupom para todo o mensal ("ingênua") perde R$ 16.716 por ciclo contra a regra de estrato e reservaria R$ 97.101 por mês contra um orçamento de R$ 40 mil; o corte por precisão evita isso. A precisão do cupom na coorte de 31/07 tem duas leituras, 50,5% no corte de score 0,30 e 50,5% no topo de 5,5% (mesma coorte, regra de corte um pouco diferente, só 70 linhas); as duas ficam acima do break-even.

## 8. Calibração (k → k+1) e gatilho

Calibrar é fazer "20%" significar que 20% saem. O Platt ajustado na dobra k foi testado na dobra k+1 com o mesmo modelo, contra o ajuste in-sample (perfeito por construção).

| Calibra → testa | Taxa-base k | Taxa-base k+1 | Deriva (p.p.) | Viés, Platt de k (p.p.) | Viés, Platt do treino (p.p.) | Viés in-sample (p.p.) | ECE, Platt de k |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A → B | 15,7% | 15,2% | −0,5 | 1,0 | 1,7 | 0,0 | 0,011 |
| B → C | 15,2% | 11,6% | −3,6 | 3,4 | 4,3 | 0,0 | 0,034 |

- A taxa de saída em 60 dias caiu de 16,4% (corte de 01/04) para 11,9% (01/08); um Platt velho superestima o risco.
- **Gatilho pré-registrado:** refazer o Platt no último ciclo rotulado (controle ou holdout) quando o viés passar de 2,0 p.p. ou a taxa-base mudar mais de 3,0 p.p.; subir o percentil do cupom se a precisão do topo ficar abaixo do break-even por 2 ciclos. **Nas dobras ele teria disparado** (sim): recalibrar a cada ciclo é rotina.
- O cupom opera por **percentil** (topo 5,3% do mensal), não por valor de score, justamente porque o percentil resiste à deriva. O viés ainda move o valor esperado e o p\*_cob; por isso o gatilho existe.
- Ressalva: o Platt de produção foi ajustado no mesmo controle de 31/07 que serve de dobra C (viés de 0,0 p.p. e ECE de 0,021 fora da dobra, contra 3,8 p.p. de viés com o Platt do treino).

## 9. Importância das variáveis (SHAP agrupado) e leitura crítica

O SHAP mede quanto cada variável empurra o risco de cada cliente; abaixo, a participação de cada grupo no total.

| Grupo | Dobra C | Carteira 30/09 | Mensal (P1) | Anual (P2) | Fator nº 1 de quantos clientes |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Calendário** | 41% | 41% | 38% | 43% | 66% |
| **Comportamento** | 40% | 39% | 40% | 39% | 23% |
| **Texto** | 9% | 10% | 12% | 8% | 7% |
| **Pagamento** | 11% | 11% | 11% | 11% | 4% |

Maiores variáveis na carteira de 30/09 (|SHAP| médio): tempo de casa 0,292; dias até a cobrança 0,256; posts no feed (3m) 0,172; % treinos ao ar livre 0,138; cobrança pela App Store 0,097; dias ativos, último mês × média 0,072.

**Leitura.** O calendário responde por 41% do |SHAP| na carteira de 30/09 (38% no mensal) e é o fator nº 1 de 66% dos clientes: o score diz sobretudo QUANDO a pessoa pode sair (perto da cobrança, nos primeiros meses). O comportamento soma 39% e é a parte que o CRM move; texto e pagamento são sinais raros e fortes. Por isso o score ordena e escolhe o momento, o estrato da campanha escolhe a oferta, e o comportamento entra no briefing da mensagem; e o baseline só-calendário fica no model card como a régua honesta do que o comportamento acrescenta.

**O que isso muda na prática**
- Na Ficha, o top-3 pode trazer fatores que o CRM não move; o briefing da GenAI só usa fatores de **comportamento** (`FATORES_COMPORTAMENTO` em `mensagens.py`).
- O score escolhe o **momento** (fila e cupom), o estrato da campanha escolhe a **oferta** e o comportamento orienta o **tom**. Nenhum dos três diz a causa individual da saída.
- Importância não é causa: tempo de casa alto no SHAP não quer dizer que "ser novo" faça sair, e sim que o novo ainda não formou hábito.

## 10. Análise de erros

FN = saiu e o corte não pegou; FP = ficou e o corte pegou. Três dobras agrupadas.

**Perfil médio de cada célula (cupom, topo do mensal)**

| Grupo | Tempo de casa (meses) | Dias até a cobrança | Dias ativos no mês | Tendência de treino | Recusas de pagamento (90d) | Posts (3m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| VP | 4,36 | 16,77 | 9,37 | −0,30 | 0,08 | 2,17 |
| FP | 5,05 | 16,95 | 9,77 | −0,28 | 0,08 | 2,25 |
| FN | 8,23 | 15,16 | 9,01 | −0,00 | 0,03 | 1,68 |
| VN | 11,99 | 14,70 | 8,99 | 0,00 | 0,04 | 1,54 |

**Quem escapa** (taxa de escape = saídas fora do corte ÷ saídas do grupo)

| Corte | Grupo | Taxa de escape | FP entre os selecionados | Parte de todos os FN |
| --- | ---: | ---: | ---: | ---: |
| Cupom (topo 5,5% do mensal) | fase: Chegando | 77% | 49% | 54% |
| Cupom (topo 5,5% do mensal) | fase: Firmando | 92% | 56% | 42% |
| Cupom (topo 5,5% do mensal) | fase: Veterano | 100% | 100% | 4% |
| Contato escasso (topo 10%) | fase: Chegando | 68% | 66% | 46% |
| Contato escasso (topo 10%) | fase: Firmando | 88% | 74% | 47% |
| Contato escasso (topo 10%) | fase: Veterano | 97% | 65% | 7% |
| Contato escasso (topo 10%) | público: P1 | 68% | 68% | 49% |
| Contato escasso (topo 10%) | público: P2 | 90% | 70% | 51% |

**Leitura.** No mensal, o topo do cupom acerta quem chegou há pouco (4,4 meses de casa nos acertos contra 8,2 em quem escapa) e quem está perdendo ritmo (tendência -0,30 contra -0,00): quem sai com uso estável e mais tempo de casa passa batido. No contato escasso (topo de 10%), escapam 68% das saídas do mensal e 90% do anual, que decide na renovação, longe do corte. Por fase: Chegando 68%, Firmando 88%, Veterano 97%. Por persona (dobra C): Em pausa 16%, Perdendo o ritmo 25%, Rotina firme 79%, Treina em companhia 88%. O canal de cobrança quase não muda o escape do cupom (84% na App Store, 84% no Web Pix): o erro mora no tempo de casa e na tendência, não no meio de pagamento.

**O que a política faz com cada erro**
- **FN do cupom:** saiu sem cupom, mas recebeu o desafio da cobertura: perde-se só o efeito extra do cupom (Δu × V).
- **FP do cupom:** ficaria e recebeu cupom: custo esperado de R$ 5,91 (resgate); limitado ao topo do mensal e medido no E1.
- **FN da cobertura:** quase não existe: a cobertura pega quase todos os ativos (recall ~100%); fica fora quem está parado, de propósito.
- **FP da cobertura:** ficaria e recebeu e-mail: R$ 0,51 (com fadiga [H]); o guardrail de descadastro vigia.
- **FN do contato escasso:** quem sai longe da cobrança e com uso ainda estável: o score (calendário) não vê; o canal escasso fica no topo, e esses recebem o e-mail da cobertura.
- **Parados:** P2 parado sai mais, mas contato faz sair ainda mais (não perturbe): erro aceito de propósito.

**Lucro realizado da política v2 por dobra** (R$ por ciclo de 60 dias, carteira operada):

| Dobra | Cobertura | Cupom | Política v2 (cobertura + cupom) | Se o canal escasso funcionar [H] |
| --- | ---: | ---: | ---: | ---: |
| A | R$ 54.492 | R$ 900 | R$ 55.392 | R$ 10.353 |
| B | R$ 52.214 | R$ 1.161 | R$ 53.375 | R$ 11.733 |
| C | R$ 38.651 | R$ 1.092 | R$ 39.743 | R$ 9.614 |

## 11. Desafiante: tickets de suporte e ajuste temporal de árvores

Um só desafiante, definido antes: o mesmo LightGBM com 3 variáveis dos tickets de suporte dos 90 dias antes do corte (total, "cancelamento" e "cobrança"; status e resolução ficam de fora por serem posteriores) e número de árvores por parada antecipada. **Regra pré-registrada:** só entra se o ganho de lucro da política v2 tiver IC95% acima de zero **e** o AUC não piorar.

| Dobra | AUC produção | AUC desafiante | Lucro v2 produção | Lucro v2 desafiante |
| --- | ---: | ---: | ---: | ---: |
| A | 0,649 | 0,647 | R$ 55.392 | R$ 55.343 |
| B | 0,672 | 0,675 | R$ 53.375 | R$ 53.325 |
| C | 0,687 | 0,682 | R$ 39.743 | R$ 39.587 |
| **Agregado** | 0,663 | 0,663 | Δ −R$ 58 | IC95% −R$ 147; R$ 79 |
| **Δ AUC agregado** | −0,000 | [−0,001; 0,002] |  |  |

**Veredito:** MANTÉM o modelo de produção: Δ lucro da política v2 −R$ 58 por ciclo [IC95% −R$ 147; R$ 79], Δ AUC agregado -0,000 [-0,001; 0,002]; no contato escasso, Δ R$ 253 [−R$ 9; R$ 565]. O ganho não passa da régua pré-registrada: os tickets cobrem poucos clientes e o ajuste de árvores não muda a ordem do topo o bastante para mudar o lucro. Só 2,1% dos clientes do primeiro corte têm ticket, e os tickets pesam 2,1% do SHAP da dobra C. Limite do critério: baixo: o lucro do score muda só nas ~300 decisões de cupom por ciclo (topo do mensal), então o IC do Δ lucro é largo; a evidência principal contra a troca é o Δ AUC agregado, pequeno e com IC colado em zero.

## 12. GenAI: prompt dinâmico, guardrails, verificação e custo

- **Prompt dinâmico** (`mensagens.montar_prompt`, versão v3): a parte fixa traz a voz da marca e as regras; a parte variável é um JSON por cliente com **persona** (tom), **plano**, **canal**, **oferta única**, **fatos reais do treino** (os únicos números que o LLM pode citar) e `contexto_do_modelo` (**segmento**, gancho do segmento, fase de tempo de casa, faixa de risco e até 3 fatores de comportamento). O contexto do modelo só orienta foco e tom e **nunca pode ser citado**.
- **Gerador:** openai/gpt-6-luna (prompt v3), escolhido em teste prévio por maior aprovação na 1ª tentativa.
- **Guardrails determinísticos** em 100% das saídas (15 regras): tamanho, assunto, emojis, oferta única, canal, jargão de dados, culpa, urgência falsa, promessa de resultado, **saúde e lesão**, dados pessoais, números que conferem com os fatos, CTA e JSON válido. Se reprova, o texto é refeito; se reprova de novo, cai em template seguro.
- **Verificador de culpa e voz:** google/gemini-3.1-flash-lite (Jev indisponível: sem TYPESAFE_API_KEY neste ambiente). O tom é escolhido por rodízio determinístico entre as variantes compatíveis com a persona e a oferta.
- **Lote real de 30/09 (genai_v2):** 2.580 mensagens para 1.818 clientes (e-mail para todos, 654 WhatsApp e 108 roteiros de ligação do CS). Aprovação na 1ª tentativa: 77,0%; depois de nova tentativa: 82,7%; 447 mensagens (17,3%) caíram em template. Guardrails em 100% na saída final.
- **Custo** (tabela do provedor): US$ 0,44 por mil mensagens (R$ 2,42); o lote custou US$ 1,13, dentro do teto de US$ 2,0.
- **Qualidade e invariância** (teste anterior, prompt v3): um juiz cego (outro LLM, 30 mensagens) deu nota 4,86 ao LLM contra 3,90 aos templates (personalização 4,8 contra 1,1). Em 20 contrafactuais (trocar persona, canal ou plano), a oferta **nunca** mudou (100%).
- **Limite do verificador:** a confiança média do verificador é 1,00, quase 1,0 em tudo. Isso mostra que ele quase nunca discorda, **não** que a revisão humana seja desnecessária: um verificador que não discrimina não prova ausência de culpa ou de tom errado. Nenhuma mensagem foi marcada para revisão (0), então a amostragem humana antes do envio continua recomendada.

## 13. Ética e LGPD

- **Saúde fica fora do score e do texto.** A variável de lesão em posts saiu do modelo de produção (decisão 107, LGPD art. 11: dado de saúde sem consentimento específico); o guardrail reprova qualquer menção na mensagem. A pausa de até 60 dias é opção de autoatendimento, com o motivo declarado pelo cliente, precificada no topo do mensal (283 clientes por ciclo): hipótese [H] não testada.
- **Idade e gênero não decidem.** Sexo e data de nascimento ficam fora do modelo. A oferta não varia por canal de cobrança, que pode carregar renda [H]; o erro por canal é monitorado.
- **"Não perturbe" também é ética.** Contatar quem não quer ser lembrado destrói confiança e dinheiro (anual parado: +22,0 p.p. de desligamento). A política deixa esse grupo quieto.
- **Sem efeito adverso.** Nenhum preço, crédito ou elegibilidade usa o score. Cupom só opt-in, no máximo 1 vez a cada 12 meses, em experimento com guardrail de dano.
- **Privacidade.** Fichas enviadas aos LLMs são tipadas e **sem identificadores**; chamadas com retenção zero e sem treino nos dados (`PROVEDOR_ZDR`); dados brutos fora do repositório; app publicado privado.

## 14. Limitações honestas

1. **Poder moderado.** AUC 0,663: o score ordena, não prevê com segurança cada pessoa. A dobra C é pequena (2.949 pessoas, 342 saídas; o cupom nela tem 70 linhas).
2. **Calendário domina** (41% do SHAP): diz quando, não por quê.
3. **Calibração derivou** até 3,4 p.p. entre ciclos, e o Platt de produção é in-sample na dobra C. O primeiro rótulo limpo do holdout (semana 10) é a prova real.
4. **Uplift por pessoa não existe.** "Risco em nível" e a persistência φ = 0,5 são hipóteses [H]; o score ordena risco, não resposta. Só o E1 confirma o cupom.
5. **Cupom, WhatsApp e CS ainda não foram testados** no P1/P2: o uplift desses canais é zero no cenário base e o custo integral é aprendizado.
6. **Janelas diferentes:** rótulo de 60 dias, uplift da campanha de 51; φ cobre a diferença [H].
7. **Uma só coorte de teste** (31/07, só controle); a dobra B é levemente otimista; `relogio_conectado` é do cadastro atual, não do corte.
8. **Extração do onboarding por regex:** acerta 98% da linha inteira [89,5%; 99,7%] em 50 casos, contra uma **referência gerada por IA, com conferência humana pendente**.
9. **GenAI sem juiz independente:** o verificador é um LLM leve (sem a API do Jev neste ambiente) e a confiança dele não discrimina; a qualidade do texto é conferida por guardrails e amostra, não por revisão humana completa.

## 15. Monitoramento: "modelo é foto, não filme"

A taxa de saída foi de 16,4% para 11,9% em quatro meses. O score de 30/09 é uma foto; o holdout permanente de 1.504 clientes, que não recebe contato, dá o rótulo limpo a cada ciclo.

| O quê | Como | Gatilho |
|---|---|---|
| Calibração | p médio previsto × taxa observada no holdout, por público | viés acima de 2,0 p.p. ou deriva da taxa-base acima de 3,0 p.p.: refazer o Platt |
| Precisão do cupom | precisão do topo do mensal, a cada ciclo | abaixo de 30,3% por 2 ciclos: subir o percentil |
| Ordenação | AUC no holdout a cada 2 meses | abaixo de 0,653 (limite inferior do IC agregado) [H]: retreinar |
| Deriva e erro | PSI das 27 variáveis e tabela de erros por canal, persona e fase | PSI > 0,2 em variável do top-10 SHAP, ou excesso > 5 p.p. num grupo [H]: revisar |
| Experimentos | gates de E1 a E4 (valor esperado, IC80% unilateral) e holdout | pausa se o tratado sair mais que o holdout (IC95% unilateral > 0) |
| GenAI e custo | reprovação por lote; log de chamadas | final > 1% pausa o lote; 1ª tentativa > 5% alerta; fallback para mensagens pré-geradas e template |

**Artefato de produção:** `outputs/cache/modelo_final.pkl` (modelo "producao"), 14.753 clientes pontuados em 30/09. Reprodução: notebooks `11_treino_final`, `18_validacao_v2`, `19_desafiante` e `pytest -q tests`.

## Rastreabilidade

Documento gerado em 25/11/2026 por `tools/gerar_model_card.py`, a partir de 213 chaves de `outputs/results.json` (`validacao` 99; `threshold` 35; `genai_v2` 16; `backtest` 14; `desafiante` 12; `politica_v2` 9; `genai` 8; `base` 5; `torneio_risco` 4; `campanha` 3; `extracao_torneio` 3; `treino_final` 3; `qualidade` 1; `texto` 1). A lista completa está em `docs/MODEL_CARD_chaves.json`.
