# Vitaliza S5 · revisão com o grupo (v4 de 09/11)

**Arquivos da entrega (`Entregaveis Semana 5/`):** `00_LEIA-ME.pdf`; Negócios: report (22 p., com 2 anexos); Tecnologia: deck PDF (13 slides), notebooks em PDF, deck HTML (zip) e código (zip). Repositório privado: https://github.com/felipeac18/vitaliza (CI ativo). Todo número vem de `results.json`. Esta nota é interna e fica no repositório.

## 5 achados
1. **A base fecha com o enunciado:** 14.753 pagantes em 30/09 em três públicos (P1 6.107, P2 6.396, R 2.250). Para 84% dos anuais, "sair em 60 dias" é impossível.
2. **O churn subiu por decisão do assinante** (5,6% → 6,6%; 92% voluntário), quase toda a alta dentro do mensal (+0,85 p.p. de +0,99 p.p.). Principal suspeito [H]: o reajuste de 01/03 (DiD +1,4 p.p. [0,9; 1,8] no painel; IC agregado cruza zero).
3. **Quatro personas de comportamento** saem no mesmo ritmo com a renovação ligada (anual entre 10% e 11%) e reagem à mensagem em direções opostas; dias de treino e tendência reconhecem 97% delas.
4. **A mesma mensagem tem efeitos opostos:** mensal com cupom −5,6 p.p. [−8,0; −3,3]; anual ativo com desafio −3,4 p.p.; anual parado com qualquer mensagem +22,0 p.p. [16,9; 27,0].
5. **Calar vale dinheiro:** dos 609 anuais ligados e parados de hoje (todas as origens), os 549 fora do holdout ficam quietos, e isso evita ~R$ 25,1 mil (faixa 9,7–30,8 mil; mesma chave da S10, decisão 57). Posts de lesão antecedem saída (39% × 18% em 90 dias).

## O que mudou da v3 para a v4 (09/11): segmentação em três níveis
- **Feedback do professor (aula de 09/11):** persona e segmentação de risco deveriam ser parecidas. Resposta (decisões 78 a 82, notebook 16): as 4 personas viram o nível 1; Rotina firme (73% da base) abre por modalidade principal (nível 2) e a corrida por tipo de corredor (nível 3). São 11 segmentos, cada um com faixa de risco.
- **O que os dados mostram:** dentro da Rotina firme, a saída do mensal em 60 dias vai de 16% (Estúdio) a 37% (Corredor de prova). O risco previsto explicado pelo grupo sobe de 9,7% para 17,9% no mensal e de 1,0% para 8,5% no anual; previsto × observado com correlação de postos de 0,84 (mensal) e 0,95 (anual).
- **Com honestidade:** o ganho de AUC da tabela de segmentos sobre as personas é pequeno (+0,016 [0,000; 0,034]) e o nível 3 não acrescenta AUC; o esporte fica fora do score (ganho n.s.). O segmento dá gancho, tom e ordem de prioridade; a oferta segue vindo do plano e do uso.
- **Onde está:** report p. 10 a 13 (árvore, cartões por esporte e por tipo de corredor, persona × risco), p. 14 (tempo de casa, o segundo eixo do risco), p. 17 (priorização por segmento) e p. 19 (limitações da segmentação); deck slides 7 a 10 e 12.
- **Pendente de alinhar com a S10:** a ficha de Perdendo o ritmo diz "no anual: monitorar, sem mensagem", mas a carteira contata o anual ativo dessa persona com o desafio. O report segue a regra do estrato (parado quieto, ativo com desafio).

## Decidido pelo grupo (07/11; pendências 4 a 6)
- **Desafio no mensal:** −3,5 p.p. com p = 0,005 sem ajuste, mas **n.s. após Holm** (30 testes). Decidido: desafio como padrão do mensal (decisão 29), com o cupom só no braço B do E1 (80/20).
- **Personas mudaram na v2:** com a tendência corrigida e a fusão só por comportamento, "Começando agora" (artefato da tendência inflada) saiu e entrou "Treina em companhia". A v1 fica em `vitaliza/reports/s5/arquivo_v1/`. Decidido: personas da v2, com o selo v2 como selo oficial (`clusters.personas[].selo`).

- **Score de produção:** decidido pelo grupo usar o backtest recalibrado (decisão 51); falta o aval do professor (pergunta 2).

## 3 perguntas ao professor e um pedido
1. Aceita "desligou a renovação ou saiu" como desfecho do anual?
2. Aceita o score de produção do backtest recalibrado no controle de 31/07 (60 dias) no lugar do treino na coorte sorteada (decisão 51)?
3. Qual horizonte de LTV usar no ROI (3 meses, 12 meses ou vida útil)?
4. O material do case pode ser público (repositório, deck no GitHub Pages e app)?

## O que mudou da v1 para a v2
- **Leitura corrigida das personas:** com a renovação ligada, as quatro saem no mesmo ritmo; o que as separa é quantas já desligaram e como reagem à mensagem.
- **Personas refeitas sem passo supervisionado:** tendência pelo tempo de assinante; k de 3 a 8 com estabilidade (k = 5, reamostragem 0,997); fusão por proximidade. "Começando agora" saiu (artefato); entrou "Treina em companhia". Árvore acerta 96% em holdout.
- Cartões padronizados (dias/mês, plano, canal, tempo de casa); variações de tom da Rotina firme; gráfico do "não perturbe".
- Um só número de manchete para o anual parado; base de hoje explícita (721 pessoas em 30/09).
- Piloto de extração preparado (regex, prompt, custo, 50 respostas para rotular); glossário; fontes embutidas como TrueType; rótulos do gráfico de churn; CI no GitHub.

## O que fica para depois
- **Rótulos do piloto:** feitos na S10 por um rotulador cego (decisão 33); Felipe confere 10.
- **Professor:** as 3 perguntas e o pedido acima (se for público, o repositório abre e o deck vai para o GitHub Pages).
- **Melhorias sugeridas pelo revisor (não bloqueiam):** gráfico de churn × uso, tendência, tempo de casa e canal na EDA; usar o gráfico de estabilidade por k (`04_estabilidade_k.svg`); testar "o risco é o parceiro sair" com `amizades.csv`; trocar canal e tempo de casa nos cartões por atributos que distinguem (relógio, % ao ar livre); mostrar que a queda de Perdendo o ritmo vem antes do desligamento.
- **S10:** o torneio de extração já rodou e o regex venceu (decisão 38); Treina em companhia e o mensal de 3 personas sem amostra para ler a reação (próximo experimento).
- **Entrega:** subir `Entregaveis Semana 5/` para o Google Drive, deixar pública e enviar o link na Adalove.