# Decisões de execução (S5)

Registro das escolhas feitas durante a construção, com o motivo. Fonte de verdade do plano: `../02_Plano_Elevado.md`.

| # | Data | Decisão | Motivo |
|---|---|---|---|
| 1 | 02/11 | Datas convertidas para BRT: "Z" = UTC (−3h); sem "Z" = BRT; Garmin sem "Z" tratado como UTC | Dicionário de dados (seção 06) e hora média dos treinos Garmin (14,1h × 11,7h no app) |
| 2 | 02/11 | Status "em 30/09" = eventos com data_hora < 01/10 00:00 BRT | Corte do data room; com leitura crua, 44 eventos de 30/09 caem em 01/10 |
| 3 | 02/11 | Renovação ligada em D = último evento entre desligada / religada / renovação / assinatura_iniciada | Só com toggles, 5 assinaturas ficavam "desligadas" apesar de renovarem depois (eventos de loja fora de ordem); com a regra, 2.250 desligadas batem com o retrato de 01/10 e com o fato verificado |
| 4 | 02/11 | Canal de aquisição "interno" (60 contas) fora de toda a base | Contas de teste; 14.813 − 60 = 14.753 do enunciado |
| 5 | 02/11 | Fontes Archivo e JetBrains Mono baixadas do repositório Google Fonts para `assets/fonts` | vl-convert precisa da fonte para medir texto no SVG; PDF precisa da fonte embutida |
| 6 | 02/11 | Hora média dos treinos medida com minutos (hora + min/60): Garmin cru 14,6h × app 12,2h; após conversão, 12,3h | O fato verificado (14,1h × 11,7h) usa só a hora cheia; a diferença de ~2,4h é a mesma |
| 7 | 02/11 | Posts de lesão/pausa comparados com "demais autores" (1 autor por grupo, 1º post, assinatura vigente, posts até 02/07): 39% × 18% saem em 90 dias | Definição comparável e auditável; o fato verificado (24%) usava outra base de comparação. A conclusão (lesão precede saída) não muda |
| 8 | 02/11 | Notebook 06 (sinais de texto por regex) incluído na S5 como piloto leve; o piloto de extração com LLM fica para a v2 | Corte de hoje; regex já sustenta a hipótese de driver e a regra "intenção de sair não entra na prevenção" |
