# Contrato de números da S10 · núcleo de decisão v2 (tarefa 1.1a)

> Versão 6 · 15/12/2026 (v6: `genai_v4`, a redação ao vivo do app de duas abas; `perfil_segmentos`, notebook 22)
> Versão 5 · 25/11/2026 (v5: números canônicos da revisão final, notebook 21)
> Versão 4 · 25/11/2026 (v1: 1.1a; v2: 1.1b/1.1c; v3: revisão independente — ciclo de 60 dias, regime mensal, tese, bases de %;
> v4: bancas de Negócios e Tecnologia — score sem lesão, E5, oferta anual, KPIs, payback do projeto, drivers, precisão canônica) · dono: cientista de dados (1.1a). Gravado por `notebooks/17_politica_v2.py` em
> `outputs/results.json` (via `outputs/results/<seção>.json` + `viz.merge_results`). Conta em `src/vitaliza/politica_v2.py`
> e `src/vitaliza/roi.py` (bloco "v2"). Teste: `tests/test_politica_v2.py::test_contrato_chaves` confere que toda chave
> do bloco `chaves-obrigatorias` abaixo existe no `results.json`.

## Regras do contrato
1. **Nenhum consumidor digita número.** Board Deck, Plano de Intervenção, Excel (C2), app e model card leem estas chaves.
   Texto pronto com número (ex.: `threshold.frase_precisao_recall`) também é gerado pelo notebook.
2. **Unidades.** R$ sem centavos nos textos; frações em 0–1 (o consumidor formata em %); "p.p." = fração × 100.
   **"Por ciclo" = um ciclo de 60 dias da carteira inteira** (cada cliente elegível recebe o ciclo uma vez a cada 60
   dias; desfecho em 60 dias; valor em 12 meses). A operação roda metade da carteira por mês: **mês em regime = ciclo ÷ 2**
   (`roi_v2.regime`). O termo "onda" da v1 equivale a "ciclo" e não é mais usado nas chaves v2.
   **Bases de %:** todo % que acompanha um número de clientes usa a mesma base do número (clientes do ciclo fora do
   holdout ÷ 14.753 ativos, ou ÷ público operado); a regra de percentil do cupom é outra coisa (`percentil_operacao_P1`).
3. **Origem.** Toda premissa tem `fonte`; hipótese leva `[H]`. Toda estimativa com incerteza traz `*_ic` (IC95% salvo
   indicação: `ic90` quando for faixa de simulação).
4. **Base dos números.** Só o enunciado + dados (14.753 pagantes; CAC R$ 118 em `roi_v2.kpi_cac_brl`); nenhuma
   outra versão de números é citada.
5. **v1 continua gravada** (`politica`, `experimentos`, `roi`) para rastrear "mudanças desde o Artefato 1"; os
   entregáveis da S10 usam as seções v2 abaixo.

## Definições (uma vez)
| Termo | Definição | Chave |
|---|---|---|
| **LTV (12 meses)** | Valor de um assinante em 12 meses, líquido da taxa do canal e do custo de servir (R$ 4,20/mês), sem desconto temporal. Mensal: margem × Σ_{t<12}(1 − k)^t, k = churn mensal do retido. Anual: margem do ciclo × (1 − religamento). | `threshold.ltv` |
| **Valor de reter (V)** | Valor de UMA saída evitada = φ × LTV (φ = fração do efeito de 51 dias que vira retenção real, [H]). | `threshold.valor_reter` |
| **Ganho do contato** | u × p × V − custo (u = uplift relativo do estrato na campanha de 10/08; p = score calibrado; "p em nível" [H]). Só conta quem fica POR CAUSA do contato. | `politica_v2.regra.ganho` |
| **p\*_cob** | Break-even da cobertura: (e-mail + push + fadiga [H]) ÷ (u × V). | `threshold.cobertura.p_star_*` |
| **t\*** | Break-even do cupom: r × R$ 35,91 ÷ (Δu relativo extra do cupom sobre o desafio × V). Fórmula, não argmax. | `threshold.cupom.t_star_formula` |
| **Percentil no público** | Operação do corte: o topo X% do P1 por score (robusto a deriva de calibração). | `threshold.cupom.pct_P1` |
| **Perda por FN bruta (Aula 7)** | N × churn × (1 − recall) × LTV = Σp (carteira) × (1 − recall da dobra) × LTV médio. | `threshold.tabela_cortes[*].perda_fn_bruta_brl` |
| **Perda por FN líquida** | Bruta × uplift × φ: a parte que o contato teria salvo (cobertura: u; cupom: Δu extra). | `threshold.tabela_cortes[*].perda_fn_liquida_brl` |
| **Lucro do ciclo** | Benefício incremental − e-mail − WhatsApp − CS − cupom − IA (2 meses) = lucro de caixa; − fadiga [H] = lucro econômico. | `roi_v2.ciclo.lucro_ciclo_brl`, `.lucro_caixa_ciclo_brl` |
| **Regime mensal** | Ciclo ÷ 2 (ciclos sobrepostos, metade da carteira por mês). | `roi_v2.regime.lucro_mes_brl` |
| **ROI** | Lucro econômico do ciclo ÷ custo total do mesmo ciclo (caixa + IA + fadiga). Uma base só. | `roi_v2.ciclo.roi_lucro_sobre_custo_total` |
| **Custo por retido incremental** | Custo de CAIXA do ciclo ÷ retidos persistentes (saídas evitadas × φ do plano). KPI contra o CAC. | `roi_v2.ciclo.custo_por_retido_caixa_brl` |
| **Payback do ciclo** | Meses até o caixa acumulado de UM ciclo ficar ≥ 0 (sem fadiga, sem implantação/MLOps). | `roi_v2.payback_ciclo_meses` |
| **% do churn devolvido** | Retidos persistentes de um ciclo ÷ saídas da base em 60 dias (mesma janela). | `roi_v2.dimensionamento.pct_churn_devolvido_60d` |
| **Dobra de validação** | Hoje: arena = controle da coorte de 31/07, peso IPW (a mesma onde o Platt foi ajustado; ver ressalva). A 1.1b acrescenta 01/05, 01/06 e 01/08. | `threshold.cupom.validacao_arena` |

## Chaves por seção (o que cada consumidor usa)

### `threshold` · cortes, break-evens e preço do erro
| Chave | Definição | Unidade | Consumidores |
|---|---|---|---|
| `threshold.ltv.mensal_mix_brl`, `.mensal_por_canal_brl.<canal>`, `.anual_mix_brl`, `.formula` | LTV de 12 meses (sem φ) | R$ | Deck s5, Plano, Excel, vídeos |
| `threshold.valor_reter.P1_mix_brl`, `.P2_mix_brl`, `.phi` | V = φ × LTV | R$ | Excel, Plano |
| `threshold.cobertura.p_star_P1`, `.p_star_P2` | break-even de cobertura | fração | Deck s4, Plano, model card |
| `threshold.cobertura.custo_falso_positivo_brl`, `.custo_falso_negativo_P1_brl` | preço do erro na cobertura | R$/cliente | Deck s4 (frase) |
| `threshold.cobertura.clientes_ciclo`, `.pct_ativos`, `.precisao`, `.recall` | clientes por ciclo fora do holdout e % dos ativos na mesma base | n; fração | Deck s4, app |
| `threshold.cupom.t_star_formula`, `.t_star_por_canal.<canal>` | t* pela fórmula (mix e por canal) | score | Deck s4, Plano, Excel, app |
| `threshold.cupom.t_operacional` | corte em uso (t* arredondado) | score | todos |
| `threshold.cupom.faixa.lo`, `.faixa.hi`, `.faixa.criterio` | faixa de cortes com lucro ≥ 90% do máximo | score | Deck s4, model card |
| `threshold.cupom.percentil_operacao_P1` | regra de operação: topo X% do P1 ativo por score | fração | Plano, app |
| `threshold.cupom.clientes_ciclo`, `.pct_P1_operado`, `.pct_ativos` | clientes do cupom por ciclo (fora do holdout) e os % na mesma base | n; fração | Deck s4, app |
| `threshold.cupom.custo_falso_positivo_brl`, `.ganho_extra_acerto_brl`, `.precisao_break_even` | preço do erro no cupom | R$; fração | Deck s4 (frase), model card |
| `threshold.cupom.validacao_arena.precisao`, `.precisao_ic`, `.passa` | precisão observada acima de t* vs break-even | fração | model card, Deck s6 |
| `threshold.cupom.lucro_no_t_star_brl`, `.lucro_maximo_brl`, `.curva` | curva chata do cupom (carteira, esperado) | R$/ciclo | Deck anexo, app (slider) |
| `threshold.canais.whatsapp.*`, `threshold.canais.cs.*` | precisão do top-N com IC; break-even de precisão; uplift mínimo | fração | Plano, Deck s4 |
| `threshold.tabela_cortes` | tabela única por corte (camada, score, clientes/mês, % ativos, precisão, recall, custo, perda FN bruta e líquida, risco) | linhas | Deck s4, Plano, app, model card |
| `threshold.matriz_confusao_t_star` | matriz de confusão em R$ no t* (VP/FP/FN/VN: n, R$/cliente, R$ total) | n; R$ | model card, app, Deck anexo |
| `threshold.frase_precisao_recall` | frase do grupo (texto com números) | texto | Deck s4, model card |

### `politica_v2` · a regra por cliente e o valor do modelo
| Chave | Definição | Unidade | Consumidores |
|---|---|---|---|
| `politica_v2.regra.*` | regra em texto (cobertura, cupom, canais, quem fica de fora, ganho) | texto | Plano, app |
| `politica_v2.carteira.resumo.*` | contagens por ação, cobertura, E1/E2/E3, holdout, cupons, WhatsApp, CS, orçamento | n; R$ | Deck s4–s5, app, Excel |
| `politica_v2.carteira.arquivo` | `outputs/cache/carteira_v2_30_09.parquet` (1 linha por cliente) | caminho | app, 1.1b |
| `politica_v2.quem_fica_de_fora.*` | holdout, não perturbe, P1 parado, R, abaixo de p*_cob | n | Deck s4 ("quem fica de fora") |
| `politica_v2.comparacao.carteira.*` | lucro P1 só-estrato × ingênua (cupom a todo o mensal) × v2, diferenças e IC90 (incerteza dos uplifts) | R$/ciclo | Deck s3–s4, Plano |
| `politica_v2.comparacao.arena.*` | as mesmas três políticas realizadas na dobra, IC95% (linhas + uplifts) | R$/ciclo | model card, Deck anexo |
| `politica_v2.comparacao.orcamento_ingenua.*` | reserva e gasto esperado da ingênua contra R$ 40 mil | R$ | Deck s3 |
| `politica_v2.onde_o_modelo_paga.*` | valor do score na v2: no cupom (v2 − só estrato, IC90) e num canal escasso se E2/E3 provarem efeito (IC95) | R$/ciclo | Deck s4 |
| `politica_v2.tese` | a regra econômica evita o prejuízo; o score soma no cupom e vale mais em canal escasso | texto | Deck s1/s4 |
| `politica_v2.oferta_pausa_lesao` | pausa de até 60 dias como opção [H] para o caso lesão: custo, break-even de retorno, status | R$; fração | Plano (playbook) |

### `payoff` · decisão sob incerteza (Aula 7)
| Chave | Definição | Unidade | Consumidores |
|---|---|---|---|
| `payoff.acoes` | cortes do cupom avaliados (score, clientes) | lista | Deck s4, Plano |
| `payoff.estados` | 27 estados = resgate × φ × Δu extra, cada valor com origem | lista | Deck anexo |
| `payoff.matriz` | payoff (R$/ciclo) de cada corte em cada estado | R$ | Excel, Deck anexo |
| `payoff.criterios.<maximin/laplace/maximax/minimax_regret>.escolha`, `.valor` | corte escolhido por critério | score; R$ | Deck s4 |
| `payoff.com_sem_cupom` | os mesmos critérios incluindo a ação "sem cupom" | dict | Deck s4 (objeção) |
| `payoff.recomendacao` | corte recomendado e porquê | texto | Deck s4 |

### `experimentos_v2` · testes com poder
| Chave | Definição | Unidade | Consumidores |
|---|---|---|---|
| `experimentos_v2.convencoes` | α, poder, gate (valor esperado, IC80% unilateral), janela | dict | Plano |
| `experimentos_v2.e1.*` | cupom × desafio 50/50 acima de t*: n/ciclo, p0, Δ esperado, break-even, MDE/ciclo, P(adotar), P(abandonar), ciclos para concluir, semana de conclusão, estratificação, reentrada, cortes alternativos | n; p.p.; ciclos; semanas | Plano, Deck s5 |
| `experimentos_v2.e2.*`, `.e3.*` | WhatsApp e CS (top-N, 50/50): idem | idem | Plano |
| `experimentos_v2.e4.*` | e-mail de religamento no R ativo (50/50): gate de segurança e medida da fadiga | idem | Plano |
| `experimentos_v2.holdout.*` | holdout 10%: MDE e poder por ciclo | idem | Plano, Deck s5 |
| `experimentos_v2.gates` | tabela de gates (adotar / abandonar / continuar, ponto de reavaliação) | linhas | Plano, Deck s5–s6 |
| `experimentos_v2.antes_depois` | v1 × v2 (o que tinha poder e o que passa a ter) | linhas | Deck anexo E |
| `experimentos_v2.cronograma` | semanas de cada leitura nas 10 primeiras semanas | lista | Deck s4 (marcos) |

### `roi_v2` · conta canônica (o Excel C2 é a camada de apresentação)
| Chave | Definição | Unidade | Consumidores |
|---|---|---|---|
| `roi_v2.premissas` | premissas novas da v2 com fonte | lista | Excel |
| `roi_v2.ia.*` | custo de IA: tokens, inferência, infraestrutura, reserva, total | R$/mês | Excel, Deck s5 |
| `roi_v2.ciclo.*` | P&L de um ciclo de 60 dias (benefício, custos por linha, lucro de caixa e econômico, alvo, aprendizado, saídas evitadas, retidos, custo por retido, ROI, bases) | R$; n | Deck s5, Excel, app |
| `roi_v2.regime.*` | o mês em regime (ciclo ÷ 2): benefício, custos, lucro, contatos, retidos | R$/mês | Deck s5, Excel |
| `roi_v2.linhas` | P&L por linha (para tabela) | linhas | Excel, Deck s5 |
| `roi_v2.cenarios.<pessimista/base/otimista>.*` | 3 cenários mudando SÓ a reversão (uplift no IC95%) | R$; meses | Deck s5, Excel |
| `roi_v2.payback_ciclo_meses` | payback DO CICLO no base (sem implantação) | meses | Deck s5 |
| `roi_v2.janela_51_60`, `roi_v2.phi_anual` | sensibilidades declaradas: janela do uplift e φ próprio do anual | R$ | Excel, Deck anexo |
| `roi_v2.fluxo_caixa.<cenário>` | caixa por mês (1..23) | R$ | Excel |
| `roi_v2.bootstrap.*` | P(lucro > 0) e IC90 (só uplift; e integrado com [H]) | fração; R$ | Deck s5–s6 |
| `roi_v2.sensibilidade` | tornado: φ, resgate, uplifts, fadiga, k, IA | R$ | Excel, Deck anexo |
| `roi_v2.kpi_cac_brl` | CAC do enunciado, régua do KPI "custo por retido < CAC" | R$ | Plano, Excel |
| `roi_v2.kpis` | retenção, uplift, payback, custo por retido < CAC, precisão acima de t*, resgate: valor esperado, meta, gatilho | linhas | Deck s5–s6, Plano, app |
| `roi_v2.dimensionamento.*` | saídas/mês e em 60 dias, MRR perdido, saídas evitadas e retidos por ciclo, % do churn devolvido (mesma janela) | n; R$; fração | Deck s1/s5 |
| `roi_v2.orcamento.*` | uso do R$ 40 mil por mês em regime (reservado, esperado, folga) | R$/mês; fração | Deck s5 |
| `roi_v2.carteira_agregada` | carteira v2 agregada (bloco × canal extra × acima de t* × plano × canal × mês) | linhas | Excel (fórmulas vivas) |
| `perfil_segmentos.coorte.*` | pagantes de 30/09 descritos; contas de teste na coorte (0); idade ausente (vazia + datas-padrão 1900-01-01 e 2031-05-12 tratadas como ausentes) | n | Deck s2, Plano p. 1 |
| `perfil_segmentos.por_segmento.<sid>.*` | perfil por segmento: n, idade mediana, % mulheres, % anual, canal e objetivo mais citados, uso (dias ativos, minutos, treinos), diferenças reais contra o resto (≥ 5 p.p. e p < 0,001; idade ≥ 3 anos; uso ≥ 25%), `quem_curto`, `uso_curto`, `modo` | n; fração; texto | Deck s2, Plano §1 |
| `perfil_segmentos.por_persona.<persona>.*` | o mesmo, agregado nas 4 personas (Rotina firme, Treina em companhia, Perdendo o ritmo, Em pausa) | n; fração; texto | Plano p. 1 |
| `perfil_segmentos.faixa_entre_segmentos.*`, `.leitura`, `.nota_lgpd` | faixa de idade mediana e % de mulheres entre os 11 segmentos (iguais à base) e a frase de leitura; idade e gênero só descrevem, nunca são gatilho | anos; fração; texto | Deck s2, Plano p. 1 |

Gerado por `tools/perfil_por_segmento.py` (reprodutível; grava só a chave `perfil_segmentos` em `outputs/results.json` e a cópia em `outputs/results/perfil_segmentos.json`). Não muda segmentação nem k-means; não decide o tratamento das cobranças duplicadas.

## Convenções fixadas pelas bancas (v4)
- **Precisão do cupom — uma manchete:** `validacao.precisao_cupom.manchete` = média das três dobras fora do tempo,
  ponderada pelas saídas. As demais são nomeadas e não competem com ela: `dobra_01_05`, `dobra_01_06`,
  `dobra_01_08_controle` (= `threshold.cupom.precisoes.teste_01_08_controle`) e `esperada_carteira_30_09` (o score
  calibrado na carteira; é a meta do KPI). Frase oficial: `validacao.precisao_cupom.frase_oficial`.
- **Nome da dobra:** "01/08 (controle)" (corte de 01/08, coorte de 31/07, braço controle da campanha). As outras: "01/05",
  "01/06".
- **% dos clientes do cupom:** clientes do ciclo fora do holdout ÷ 14.753 ativos (`threshold.cupom.pct_ativos`); a regra
  de percentil (`percentil_operacao_P1`) não é % dos ativos.
- **Break-even do cupom:** o acerto rende Δu × V a mais que o desafio, MAS também paga o resgate; a precisão de
  break-even é r × R$ 35,91 ÷ (Δu × V̄) (`threshold.cupom.precisao_break_even`).
- **Silêncio:** "não perturbe" = P2 parado fora do holdout (`politica_v2.silencio.canonico`); `com_holdout` só reconcilia.
- **Score de produção v2:** sem a variável de lesão (decisão 107); o custo em AUC está em `validacao.custo_lgpd_sem_lesao`.

| Chave nova (v4) | Definição | Consumidores |
|---|---|---|
| `threshold.oferta_anual` | 1 mês grátis no anual precificado como o cupom: efeito extra, break-even, decisão (excluída) | Plano, Deck s4 |
| `threshold.cupom.precisoes` | precisão na dobra 01/08 (controle) e esperada na carteira | model card, app |
| `threshold.cupom.grade` | grade do slider do app: por corte (passo 0,01) — clientes do ciclo, % do P1 operado e dos ativos, precisão, recall, VP/FP/FN/VN reescalados para os P1 operados e em R$ contra 'não fazer nada', lucro da decisão; método e base gravados na chave; no corte operacional reproduz a matriz canônica | app (única fonte do slider) |
| `politica_v2.silencio` | contagem canônica do "não perturbe" e reconciliação | Deck s2/s4, Plano, app |
| `experimentos_v2.e5` | teste do conteúdo (IA com gancho × template), MDE, ciclos, gate | Plano, Deck s5 |
| `roi_v2.payback_projeto` | payback do projeto com e sem implantação, revisão humana e MLOps [H] | Deck s5, Excel |
| `validacao.precisao_cupom` | manchete e precisões nomeadas + frase oficial | Deck s4, model card, app |
| `validacao.custo_lgpd_sem_lesao` | ΔAUC de tirar a lesão do score | model card |
| `drivers.*` | drivers testáveis hoje (Estúdio, Ciclista, Corredor de prova): teste, efeito, IC, veredito, natureza | Plano |
| `genai_v2.regeracao_gancho` | regeração dirigida pelo guardrail do gancho do segmento | model card, app |
| `genai_v4.*` | redação v4 do app ao vivo (15/12), medida por `tools/avaliar_redacao_v4.py` numa amostra estratificada de 22 contatados com rodízio de canal: `aprovacao_1a`, `aprovacao_final_llm`, `taxa_template`, `revisar_humano` (frações), `nota_revisor_media`/`_min` (1 a 5), `custo_por_mil_brl`/`_usd`, `custo_total_usd`, `lat_p50_s`/`lat_max_s`, `n_clientes`, `por_canal`, `redator`, `revisor`, `limite`. Compara com `genai_v2` (lote v3 de 30/09, que continua sendo o das 2.580 mensagens pré-geradas); amostra pequena e revisor é IA: compara processos, não substitui leitura humana nem o E5 | Deck tec t1/t6/t7/t8, model card §12 e §14, README |
| `roi_v2.kpis[*].criterio_meta`, `roi_v2.kpis_regra` | meta = alvo para ESCALAR com critério escrito (em geral ROI do ciclo ≥ 2×), distinta do esperado e do gatilho; inclui o KPI de mensagens que caem no template (pausa o lote) | Deck s5–s6, Plano, app |

## Números canônicos (v5 · revisão final): `notebooks/21_canonicos.py`
| Chave | O que é (citar só esta; variantes com o nome) | Consumidores |
|---|---|---|
| `segmentos.quadrante_canonico` | quadrante A7 de cada segmento: risco = lift (alto se ≥ 1), valor = R$ em risco por pessoa (alto se ≥ o da carteira); "Não acordar" substitui o quadrante se ≥ 50% parados; marcador "a validar" se < 400 pagantes; lift, R$ em risco total e por pessoa, contatados e não perturbe da v2; frase "R$ em risco acompanha o risco?" | Deck s2, Plano, app |
| `canonicos.ltv` | LTV de manchete (mensal, mix da base, 12 meses) e LTV/CAC; variantes nomeadas (canal, carteira, anual, churn de 2025) | Deck s1/s5, Plano, Excel |
| `canonicos.vies_calibracao` | viés de manchete (Platt k → k+1, 01/06 → 01/08) e variantes nomeadas (Platt do treino no backtest, mensal) + frase | Deck s6, model card |
| `canonicos.travas_genai` | nº de checagens da mensagem (determinísticas + verificador), lista e frase | Deck, model card, app |
| `canonicos.custo_reposicao` | R$/mês para repor quem sai = saídas/mês (média jan–set/2026) × CAC; variante ativos × churn × CAC | Deck s1, Plano |
| `canonicos.sensibilidade_phi` | lucro do ciclo com φ do mensal = 0,25 (fonte: tornado) e regra de arredondamento | Deck anexo, Excel |

## Chaves obrigatórias (conferidas pelo teste)
```chaves-obrigatorias
threshold.ltv.mensal_mix_brl
threshold.ltv.anual_mix_brl
threshold.ltv.mensal_por_canal_brl
threshold.ltv.formula
threshold.valor_reter.P1_mix_brl
threshold.valor_reter.P2_mix_brl
threshold.valor_reter.phi
threshold.cobertura.p_star_P1
threshold.cobertura.p_star_P2
threshold.cobertura.custo_falso_positivo_brl
threshold.cobertura.custo_falso_negativo_P1_brl
threshold.cobertura.clientes_ciclo
threshold.cobertura.pct_ativos
threshold.cobertura.precisao
threshold.cobertura.recall
threshold.cupom.t_star_formula
threshold.cupom.t_star_por_canal
threshold.cupom.t_operacional
threshold.cupom.faixa.lo
threshold.cupom.faixa.hi
threshold.cupom.faixa.criterio
threshold.cupom.percentil_operacao_P1
threshold.cupom.pct_P1_operado
threshold.cupom.pct_ativos
threshold.cupom.clientes_ciclo
threshold.cupom.custo_falso_positivo_brl
threshold.cupom.ganho_extra_acerto_brl
threshold.cupom.precisao_break_even
threshold.cupom.validacao_arena.precisao
threshold.cupom.validacao_arena.precisao_ic
threshold.cupom.validacao_arena.passa
threshold.cupom.lucro_no_t_star_brl
threshold.cupom.lucro_maximo_brl
threshold.cupom.curva
threshold.canais.whatsapp.precisao
threshold.canais.whatsapp.precisao_ic
threshold.canais.whatsapp.p_star_se_uplift_desafio
threshold.canais.whatsapp.uplift_rel_minimo
threshold.canais.cs.precisao
threshold.canais.cs.precisao_ic
threshold.canais.cs.p_star_se_uplift_desafio
threshold.canais.cs.uplift_rel_minimo
threshold.oferta_anual
threshold.cupom.precisoes
threshold.cupom.grade
threshold.tabela_cortes
threshold.matriz_confusao_t_star
threshold.frase_precisao_recall
politica_v2.regra
politica_v2.carteira.resumo
politica_v2.carteira.arquivo
politica_v2.quem_fica_de_fora
politica_v2.comparacao.carteira
politica_v2.comparacao.arena
politica_v2.comparacao.orcamento_ingenua
politica_v2.onde_o_modelo_paga
politica_v2.tese
politica_v2.oferta_pausa_lesao
politica_v2.silencio
payoff.acoes
payoff.estados
payoff.matriz
payoff.criterios.maximin.escolha
payoff.criterios.laplace.escolha
payoff.criterios.maximax.escolha
payoff.criterios.minimax_regret.escolha
payoff.com_sem_cupom
payoff.recomendacao
experimentos_v2.convencoes
experimentos_v2.e1
experimentos_v2.e2
experimentos_v2.e3
experimentos_v2.e4
experimentos_v2.e5
experimentos_v2.holdout
experimentos_v2.gates
experimentos_v2.antes_depois
experimentos_v2.cronograma
roi_v2.premissas
roi_v2.ia
roi_v2.ciclo
roi_v2.regime
roi_v2.linhas
roi_v2.cenarios.pessimista
roi_v2.cenarios.base
roi_v2.cenarios.otimista
roi_v2.payback_ciclo_meses
roi_v2.janela_51_60
roi_v2.phi_anual
roi_v2.payback_projeto
roi_v2.kpis_regra
roi_v2.fluxo_caixa
roi_v2.bootstrap
roi_v2.sensibilidade
roi_v2.kpi_cac_brl
roi_v2.kpis
roi_v2.dimensionamento
roi_v2.orcamento
roi_v2.carteira_agregada
```

## Formato das linhas de tabela
- `threshold.tabela_cortes[*]`: `camada` (cobertura | cupom | canal), `corte` (nome), `score_min`, `pct_publico`,
  `pct_ativos`, `clientes_mes`, `precisao`, `precisao_ic`, `recall`, `custo_brl`, `perda_fn_bruta_brl`,
  `perda_fn_liquida_brl`, `custo_fp_brl`, `lucro_esperado_brl`, `risco`.
- `payoff.matriz[*]`: `corte`, `estado`, `payoff_brl`.
- `experimentos_v2.gates[*]`: `teste`, `decisao`, `adotar_se`, `abandonar_se`, `reavaliacao`, `ciclos_para_concluir`, `semana_conclusao`.
- `roi_v2.kpis[*]`: `kpi`, `definicao`, `valor_esperado`, `meta` (alvo para escalar), `criterio_meta`, `gatilho`, `gatilho_regra`, `unidade`, `frequencia`, `fonte`.

## Ressalvas que todo consumidor repete (sem reexplicar)
- **Calibração:** o Platt de produção foi ajustado no mesmo controle de 31/07 que serve de dobra; a precisão acima de
  t* é observada, mas o mapa score → p é in-sample. Por isso o corte opera por percentil e tem gatilho de precisão
  (`roi_v2.kpis`). A 1.1b refaz a validação em dobras temporais com calibração k → k+1.
- **Uplift por pessoa não existe:** "p em nível" é [H]; a interação cupom × tercil de risco foi exploratória
  (p = 0,021 sem correção). O E1 é que confirma.
- **WhatsApp e CS** nunca foram testados: uplift zero no base, custo integral como aprendizado.

## 1.1b e 1.1c · validação, clientes e desafiante (versão 2 · 25/11/2026)
Gravado por `notebooks/18_validacao_v2.py` (seções `validacao` e `clientes`) e `notebooks/19_desafiante.py` (seção
`desafiante`). Conta em `src/vitaliza/validacao.py`.

### Pré-registro (escrito antes de rodar as dobras)
- **Dobras:** A = 01/05 (treino 01/02–01/03), B = 01/06 (treino 01/02–01/04), C = 01/08 só controle com IPW (treino
  01/02–01/06 = modelo de produção). 01/07 fica fora (janela atravessa a campanha). Hiperparâmetros congelados do
  backtest (470 árvores; o número de árvores saiu de uma validação em 01/06, então a dobra B é levemente otimista).
- **Manchete:** o AUC (e PR-AUC, Brier, lift) **agregado** = média das três dobras ponderada pelo número de positivos,
  IC95% por bootstrap dentro de cada dobra. Não se escolhe a "melhor dobra".
- **Baselines explícitos:** "só calendário" (tempo de casa, dias até a renovação e plano; LightGBM com os mesmos
  hiperparâmetros) e logística com todas as variáveis. "Quanto o comportamento acrescenta" = AUC do LightGBM − AUC só
  calendário, pareado.
- **Calibração honesta:** Platt ajustado na dobra k (escores do modelo da dobra k) e testado na k+1 com o MESMO modelo
  (A → B e B → C), contra o Platt in-sample. **Gatilho de recalibração:** refazer o Platt no último ciclo rotulado
  (controle/holdout) quando |viés| > 2 p.p. no total ou a taxa-base mudar > 3 p.p. entre ciclos; e subir o percentil do
  cupom quando a precisão observada do topo ficar abaixo do break-even por 2 ciclos.
- **Desafiante (1.1c):** um só (LightGBM + tickets de suporte dos 90 dias antes do corte + ajuste temporal de árvores).
  Adota só se o ganho de **lucro da política v2** agregado nas três dobras tiver IC95% > 0 **e** o AUC agregado não
  piorar; caso contrário o modelo atual se mantém e o resultado fica registrado como evidência.

### Chaves novas
| Chave | Definição | Unidade | Consumidores |
|---|---|---|---|
| `validacao.pre_registro` | regras acima, gravadas junto com o resultado | texto | model card |
| `validacao.dobras.<A/B/C>` | corte, cortes de treino, n, positivos, taxa-base | n; fração | model card, apresentação Tec |
| `validacao.metricas.<lgbm/logistica/calendario>.<A/B/C>` | AUC (IC), PR-AUC, Brier (IC), lift e captura no top 10% | — | model card |
| `validacao.agregado.<modelo>` | manchete pré-registrada por modelo, com IC | — | model card, Deck (1 frase) |
| `validacao.comportamento_acrescenta` | ΔAUC LightGBM − só calendário (por dobra e agregado, IC) | AUC | model card, vídeos |
| `validacao.lgbm_menos_logistica` | ΔAUC LightGBM − logística (agregado, IC) | AUC | model card |
| `validacao.calibracao.transferencias` | viés (p.p.) e ECE do Platt k → k+1 contra o in-sample | p.p. | model card, Deck s6 |
| `validacao.calibracao.gatilho` | regra, limiares e valores observados | p.p. | Plano, Deck s6, app |
| `validacao.cupom_dobras` | precisão do topo do P1 (percentil de t*) por dobra e agregada, IC, contra o break-even | fração | model card, Deck s4 |
| `validacao.confusao.<cupom/cobertura>.<dobra>` | matriz de confusão (pessoas e R$, reescalada para a carteira operada) | n; R$ | model card, app |
| `validacao.roc`, `validacao.trade_off` | curvas ROC e precisão × recall por dobra (pontos) | — | apresentação Tec, app |
| `validacao.frase_precisao_recall` | a frase do rubric com os números das dobras | texto | model card, Deck s4 |
| `validacao.shap_agrupado` | participação calendário × comportamento × texto × pagamento (dobra C e carteira 30/09) + leitura | fração | model card, vídeos |
| `validacao.erros` | perfis de FN e FP (estrato, persona, canal, fase) no cupom e no contato escasso + o que a política faz | — | model card, Plano |
| `validacao.lucro_dobras` | lucro realizado da política v2 por dobra (modelo atual) | R$ | model card, 1.1c |
| `clientes.lista[0..2]` | os 3 clientes reais: papel, público, plano, canal, segmento, persona, fase, score, percentil, top-3 SHAP, decisão, motivo, ganho, limite | — | Deck anexo C, Plano, vídeos, app |
| `desafiante.*` | modelo, features, ajuste, métricas por dobra, Δ lucro da política com IC, veredito | — | model card, Diário |

```chaves-obrigatorias-1-1b
validacao.pre_registro
validacao.dobras.A
validacao.dobras.B
validacao.dobras.C
validacao.metricas.lgbm
validacao.metricas.logistica
validacao.metricas.calendario
validacao.agregado.lgbm
validacao.agregado.logistica
validacao.agregado.calendario
validacao.comportamento_acrescenta
validacao.lgbm_menos_logistica
validacao.calibracao.transferencias
validacao.calibracao.gatilho
validacao.cupom_dobras
validacao.confusao.cupom
validacao.confusao.cobertura
validacao.roc
validacao.trade_off
validacao.frase_precisao_recall
validacao.shap_agrupado
validacao.erros
validacao.lucro_dobras
validacao.tese_score
validacao.precisao_cupom
validacao.custo_lgpd_sem_lesao
drivers.por_segmento
drivers.resumo
genai_v2.regeracao_gancho
genai_v4.aprovacao_1a
genai_v4.aprovacao_final_llm
genai_v4.taxa_template
genai_v4.nota_revisor_media
genai_v4.custo_por_mil_brl
genai_v4.lat_p50_s
genai_v4.n_clientes
segmentos.quadrante_canonico
canonicos.ltv
canonicos.vies_calibracao
canonicos.travas_genai
canonicos.custo_reposicao
canonicos.sensibilidade_phi
clientes.lista
clientes.criterio
desafiante.modelo
desafiante.metricas
desafiante.lucro
desafiante.veredito
```

## Gancho da 1.1a para a 1.1b (atendido em 25/11)
- A validação por dobra do cupom saiu em `validacao.cupom_dobras` (não em `threshold`, para cada notebook gravar só
  a sua seção); a calibração k → k+1 em `validacao.calibracao`. Funções prontas para qualquer dobra
  (y, score, peso): `politica_v2.topo`, `metricas`, `bootstrap_topo`, `ganho_cupom_extra`, `matriz_payoff`.
- `threshold.cupom.gatilho_recalibracao`: precisão do topo do P1 < `precisao_break_even` por 2 ciclos (já em `roi_v2.kpis`).
- Se a 1.1b mudar o score (desafiante da 1.1c), basta regravar `base_v2_30_09.parquet`/`score_30_09.parquet` e rodar o
  notebook 17: todas as chaves acima se refazem; `tests/test_politica_v2.py` confere que continuam batendo.
