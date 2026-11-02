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
| 9 | 02/11 | Desafio no mensal reportado como "significativo sem ajuste (p = 0,005; IC [−5,9; −1,0]), n.s. após Holm (30 testes)"; o plano (desafio padrão no mensal) **não muda** na S5 | Achado do notebook 05. Holm sobre 30 testes é conservador; a S10 confirma com interação contínua e o experimento cupom opt-in × desafio. Ponto levado ao grupo em `Revisao_Grupo.md` |
| 10 | 02/11 | Mensal analisado com todos os mensais (com renovação ligada ou não); anual só com renovação ligada | É o recorte que reproduz os fatos verificados; restrito a ligados, o mensal dá −6,0/−4,0/−2,7 p.p. |
| 11 | 02/11 | Janela da campanha inclusiva de 10/08 (anual cupom +4,55 p.p.; excluindo o dia, +4,42) | Diferença só de início de janela, registrada como sensibilidade |
| 12 | 02/11 | Dano "não perturbe" citado = qualquer mensagem ao anual ligado parado (≈ R$ 43–45 mil por disparo ao estrato, prelim.); cupom a todo o anual ligado custa mais (R$ 61–216 mil conforme o resgate) | A referência de ≈ R$ 43 mil do plano coincide com o estrato parado; o report usa os dois números com a conta explícita |
| 13 | 02/11 | Frequência de treino das personas vem de `atividades.parquet` (todas as origens); `uso_mensal` só conta treinos gravados no app | Achado do notebook 04: com relógio, a pessoa aparece com ~6 treinos em 3 meses no `uso_mensal` contra ~25 sem relógio |
| 14 | 02/11 | Estrato "anual parado" da campanha mantido pela definição do plano (`uso_mensal`), com sensibilidade por todas as origens: +24,6 p.p. [19,1; 30,1] entre os de fato parados; os 170 "parados" que treinaram com relógio dão +10,4 p.p. n.s. | O achado se fortalece; a S10 usa a definição por todas as origens |
| 15 | 02/11 | Personas: k-means k=6 (maior silhueta) agrupado em 4 personas; os 3 grupos de uso regular viram "Rotina firme" | Saem no mesmo ritmo e respondem à campanha na mesma direção; o "sotaque" (vídeo, ar livre, companhia) fica para o tom da mensagem |
| 16 | 02/11 | DiD do reajuste reportado como "consistente com choque em mar–mai/26", com a especificação "desligou a renovação" (tendências paralelas) como principal e a faixa das outras specs | Magnitude varia por desenho; "saiu no mês" falha em tendências paralelas porque o anual segue o calendário de renovação |
| 17 | 02/11 | Revisão 1 aplicada: churn por persona só do grupo controle; linha "por que sai [H]"; selo revisto (persuadível se algum braço tem IC < 0; "sem leitura" se n < 100); Holm nas 32 comparações por persona; DiD com os dois ICs e título [H]; "recém-chegados" com nota sobre a tendência inflada; sensibilidade de religamento no anual | Itens "corrigir agora" do revisor 1 |
| 18 | 02/11 | PDF do deck gerado em layout estático (sem o CSS do reveal.js); o HTML segue em reveal.js | O modo print-pdf do reveal perdia padding e fundo da capa |
