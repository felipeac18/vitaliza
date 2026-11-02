# Storyline S5 (para o ponto de aprovação 1)

Todos os números abaixo vêm de `outputs/results/*.json` (arredondados aqui só para leitura). No documento final, cada número é puxado por chave.

## Frase central
**"A mesma mensagem segura um assinante e acorda outro: o lucro da retenção está em saber a quem falar, com o quê, e a quem calar."**

## As 4 personas (comportamento; ajuste em 31/07, tamanho em 30/09)
k-means em 8 variáveis de comportamento (log1p + padronização, sem plano e canal), k=6 pela maior silhueta (0,236), agrupado em 4 personas. Árvore de profundidade 3 reproduz 87% dos grupos com 2 variáveis: dias ativos/mês e tendência do último mês.

| Persona | n (%) em 30/09 | Quem é | Quanto sai (01/08–30/09) | Como responde à campanha, por plano | Selo [H] |
|---|---|---|---|---|---|
| Rotina firme | 9.243 (62,7%) | ~9 dias ativos/mês, estável; 3 sotaques: vídeo, ar livre, companhia | mensal 12,9% · anual 9,0% | mensal: cupom −4,9 p.p. [−7,5; −2,3]; desafio −2,7 (limite). anual ligado: desafio −3,2 [−5,3; −1,1], cupom n.s. | mensal persuadível · anual garantido |
| Começando agora | 2.634 (17,9%) | ~6 meses de casa (mediana 1,5), uso subindo, quase sem rede no app | mensal 14,8% · anual 13,2% | mensal: cupom −7,7 [−13,4; −2,0]; anual ligado: desafio −9,0 [−14,3; −3,7], cupom n.s. | persuadível |
| Perdendo o ritmo | 913 (6,2%) | treinava ~4 dias/mês e caiu no último mês; 3/4 anual | mensal 44,4% (n=286) · anual 17,4% | anual ligado: qualquer mensagem +9,7 [+2,2; +17,2] (n≈100/braço) | anual não perturbe · mensal perdido (n pequeno) |
| Em pausa | 1.963 (13,3%) | quase zero treino; 98% anual | anual 33,1% | anual ligado: qualquer mensagem +24,0 [+18,4; +29,7], de 9,6% para ~34% | não perturbe |

O que mostra que não são genéricas: churn de 9% a 33% no anual e respostas de sinal oposto à mesma mensagem (−9 p.p. a +24 p.p.).

## Report (A4, 11–12 páginas)
1. **Capa** (asfalto): "A mesma mensagem segura um assinante e acorda outro".
2. **Resumo de 1 página** — título: "Falar com todos custa: a mesma mensagem que segura o mensal acorda o anual parado". 3 KPIs (base, churn 5,6%→6,6%, +22 p.p. no anual parado) + 5 achados + o que fazer já.
3. **Base auditada** — "A base fecha com o enunciado: 14.753 pagantes em 30/09, em três públicos". Correções de qualidade + 3 públicos (P1 6.107, P2 6.396, R 2.250; para 84% dos anuais, "sair em 60 dias" é impossível).
4. **Diagnóstico 2026 (1/2)** — "O churn subiu 1 p.p. por decisão do assinante, não por falha de cobrança". Série mensal com marcos; voluntário 92%; falha de pagamento estável ~0,5%; decomposição: +0,85 p.p. dentro do mensal.
5. **Diagnóstico 2026 (2/2)** — "O reajuste do mensal é o principal suspeito: o desligamento saltou em mar–abr e voltou em jun". DiD (spec "desligou a renovação", tendências paralelas): +1,4 p.p. [0,9; 1,8]; estudo de evento +4,4/+6,4 p.p. em mar/abr. Anual sobe por calendário (não renovação estável 43,5%→44,3%). Outros suspeitos descartados ou secundários: tempo de casa (padronizado não muda), cupom de influenciador (179 de 8.320 perdas), uso (−0,14 p.p.). Pesquisa de saída: preço 44% com viés de seleção. Cruzamento ≠ causa.
6. **Personas (1/2)** — "Quatro jeitos de usar o app explicam churn de 9% a 33%". Perfil (gráfico) + regra da árvore.
7. **Personas (2/2)** — cartões de persona (quem é, quanto sai, como responde por plano, selo [H]).
8. **A virada** — "A mesma mensagem segura o mensal e acorda o anual parado". Forest plot resumo (9 estratos) + barras anual parado × ativo. Mensal: cupom −5,6 [−8,0; −3,3]; desafio −3,5 (sem ajuste [−5,9; −1,0]; n.s. após Holm 30 testes). Anual ativo: desafio −3,4 (Holm). Anual parado: qualquer mensagem +22 p.p. (z 6,6); robusto contando relógio (+24,6). Média do cupom −1,9 esconde os dois sinais.
9. **Agosto revisto em R$** — "Disparar para todos teria custado mais do que salvou no anual". Tabela por braço × plano (prelim., premissas explícitas).
10. **Imediato × monitorar** — matriz por público/persona: imediato = parar mensagens ao anual parado; desafio no mensal e no anual ativo; monitorar = Perdendo o ritmo (sinal de queda), posts de lesão (39% × 18% saem em 90 dias), Começando agora.
11. **Limitações** — janela de 51 dias; resgate do cupom não observado; heterogeneidade achada, não pré-registrada; Holm derruba o desafio do mensal; `uso_mensal` não conta relógio; pesquisa de saída com viés; DiD com controle imperfeito; personas validadas na mesma campanha que motivou os estratos.
12. **Plano da S10 em 1 página + 3 perguntas ao professor**.

## Mini deck (16:9, 9 slides)
1. Capa (asfalto).
2. Gráfico+conclusão: "A base fecha: 14.753 pagantes em três públicos que decidem de jeitos diferentes" (públicos + correções).
3. Gráfico+conclusão: "O churn subiu 1 p.p. em 2026, quase todo por decisão do assinante" (série com marcos).
4. Gráfico+conclusão: "O reajuste do mensal é o principal suspeito: desligamento saltou em mar–abr" (estudo de evento).
5. Duas colunas: "Quatro jeitos de usar o app separam churn de 9% a 33%" (perfil + regra da árvore).
6. Tabela: "Cada persona responde de um jeito à mesma mensagem" (tabela persona × plano × resposta).
7. Gráfico+conclusão: "A mesma mensagem segura o mensal e acorda o anual parado" (forest resumo).
8. Duas colunas: "Primeiro calar, depois desafiar: o que fazer já e o que monitorar".
9. Tabela: "O que a S10 constrói sobre esta base" (plano S10 + limitações-chave).
