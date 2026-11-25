# Model card · risco de churn da Vitaliza (S10, versão final)

**Grupo 12** (Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião) · MBA em IA e Dados · Inteli · Módulo 2 · trilha de Tecnologia.
**Versão:** S10 final, 25/11/2026 (substitui a v1, arquivada em `docs/arquivo/model_card_v1.md`). Estrutura de Mitchell et al. (2019): detalhes do modelo (resumo, 4), uso pretendido (1), fatores e métricas (5 a 10), dados (2 e 3), análises quantitativas (5 a 11), ética (13) e ressalvas (14 e 15).
**Como ler:** cada seção abre com a resposta em linguagem simples; as tabelas vêm depois. Todo número vem de `outputs/results.json` (notebooks 08 a 19). Este arquivo é gerado por `tools/gerar_model_card.py` a partir de `docs/model_card_template.md`; nada foi digitado à mão e as chaves usadas estão no fim.

## Resumo em 5 linhas

1. **O que é.** Um LightGBM dá a cada assinante com renovação ligada a chance de sair nos próximos 60 dias. A chance ordena a fila de contato e escolhe quem recebe o cupom. Ela não decide preço, crédito nem o texto da mensagem.
2. **Quanto vale.** Em 3 dobras fora do tempo, o AUC agregado é {{validacao.agregado.lgbm.auc|n3}} {{validacao.agregado.lgbm.auc_ic|ic3}}, contra {{validacao.agregado.calendario.auc|n3}} de um modelo só com calendário e {{validacao.agregado.logistica.auc|n3}} da logística. No decil de maior risco, a taxa de saída é {{validacao.agregado.lgbm.lift_top10|n1}} vezes a média. Ordena o bastante para agir, mas não é um oráculo.
3. **Onde paga.** No cupom, a precisão do topo é {{validacao.cupom_dobras.agregado.precisao|p1}}, contra {{validacao.cupom_dobras.agregado.break_even|p1}} de break-even. Na cobertura, o que importa é o recall ({{threshold.cobertura.recall|p0}}). O ganho do score sobre a regra de estrato sozinha é pequeno: {{politica_v2.onde_o_modelo_paga.cupom.delta_brl|brl}} por ciclo [IC90 {{politica_v2.onde_o_modelo_paga.cupom.ic90|icbrl}}].
4. **Leitura crítica.** {{validacao.shap_agrupado.participacao.carteira_30_09.calendário|p0}} do peso das variáveis é de calendário (tempo de casa e dias até a cobrança). O score diz **quando** a pessoa pode sair, não **por quê**.
5. **Limites.** A calibração se desloca até {{validacao.calibracao.gatilho.vies_k_k1_max_observado_pp|n1}} p.p. entre ciclos, o efeito da mensagem por pessoa nunca foi medido e o desafiante com tickets de suporte não entrou. "Modelo é foto, não filme": o monitoramento (seção 15) é parte do modelo.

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
| Rótulo | saiu em 60 dias (2 meses-calendário, janela de {{treino_final.producao.janela_rotulo|janela}} para o corte de 30/09) |
| Carteira pontuada | {{base.ativos_30_09|n0}} clientes: P1 (mensal, renovação ligada) {{base.publico_P1|n0}} · P2 (anual, renovação ligada) {{base.publico_P2|n0}} · R (renovação desligada) {{base.publico_R|n0}} |
| Rótulo do anual | **desligou a renovação ou saiu**. Com "saiu em 60 dias", {{base.anual_rotulo_60d_vazio_pct|p0}} dos anuais teriam rótulo vazio por construção e o AUC sairia inflado |
| Treino | {{backtest.n_treino|n0}} linhas (cliente × corte) de {{backtest.n_usuarios_treino|n0}} pessoas, cortes de 01/02 a 01/06 |
| Fica fora do modelo ou do contato | R (modelo); holdout permanente de {{politica_v2.quem_fica_de_fora.holdout|n0}} (mede o efeito); {{politica_v2.quem_fica_de_fora.nao_perturbe_P2_parado|n0}} anuais parados ("não perturbe": qualquer mensagem elevou o desligamento em {{campanha.anual_ligado_parado_qualquer.efeito|pp1}} [{{campanha.anual_ligado_parado_qualquer.ic_lo|ppn1}}; {{campanha.anual_ligado_parado_qualquer.ic_hi|ppn1}}] p.p.); R parado ({{politica_v2.quem_fica_de_fora.R_parado_deixar_ir|n0}}); {{politica_v2.quem_fica_de_fora.abaixo_p_star_cobertura|n0}} abaixo do break-even de cobertura |
| Nunca entram no modelo | sexo, data de nascimento, data de cadastro e o braço da campanha (testado em `test_braco_da_campanha_nao_e_feature`) |

**Sem vazamento.** Toda variável usa só dado anterior ao corte; a CI apaga o dado posterior e confere que nada muda (`tests/test_leakage.py`). Treinos duplicados entre app e relógio foram removidos antes ({{qualidade.dedup_atividades.pares|n0}} pares).

**Os {{backtest.os_254.n|n0}} que saíram antes do sorteio.** A campanha de 10/08 sorteou quase toda a coorte de 31/07, e a mensagem altera o desfecho de quem a recebeu. Por isso a dobra C usa só o braço controle, com peso IPW (inverso da chance de ser controle); quem saiu entre 01 e 09/08 nunca entra como controle.

## 3. Variáveis por grupo ({{backtest.features_modelo|len}} no total)

{{@grupos}}

O texto entra como **variável** (regex sobre onboarding e posts), com regra pré-registrada: só entra se o IC do ganho de AUC na validação excluir zero (ganho de {{backtest.vars_texto.dif_auc|n3}} {{backtest.vars_texto.dif_auc_ic|ic3}}). Posts de "intenção de sair" ficam fora: {{texto.posts_intencao_depois_desligar_pct|p0}} vêm depois do desligamento, são eco e não sinal. Variáveis de esporte e de heatmap foram testadas e ficaram fora do score (o IC inclui zero).

## 4. Modelo e baselines

- **Produção:** LightGBM com {{backtest.lgbm_n_arvores|n0}} árvores (hiperparâmetros congelados do backtest) e calibração de Platt refeita no controle da coorte de 31/07, com horizonte de 60 dias.
- **Baseline 1, só calendário:** o mesmo LightGBM com 3 variáveis (tempo de casa, dias até a renovação, plano). É a régua honesta de "o que o comportamento acrescenta".
- **Baseline 2, logística** com todas as variáveis.
- **Escada de complexidade** (dobra C): logística {{backtest.teste.logistica.ipw.total.auc|n3}}, árvore {{backtest.teste.arvore.ipw.total.auc|n3}}, random forest {{backtest.teste.rf.ipw.total.auc|n3}}, LightGBM {{backtest.teste.lgbm.ipw.total.auc|n3}}.
- **LLM como motor de risco:** em {{torneio_risco.arena_n|n0}} clientes, LLMs zero-shot ficaram com AUC de {{torneio_risco.placar.jev.auc_cru|n2}} a {{torneio_risco.placar.haiku.auc_cru|n2}}, contra {{torneio_risco.placar.lgbm.auc_cru|n2}} do LightGBM. Nenhum entra no score; os LLMs ficam com o texto e a verificação.

## 5. Validação temporal (3 dobras, sem vazamento)

**Pré-registro** (escrito antes de rodar): cada dobra treina só com cortes cuja janela de rótulo termina antes do corte de teste; o corte 01/07 fica fora porque a janela dele atravessa a campanha. A manchete é o **agregado** (média das dobras ponderada pelo número de saídas, IC95% por bootstrap dentro de cada dobra). Não se escolhe a melhor dobra.

{{@dobras}}

AUC [IC95%] por dobra e agregado. O AUC é a chance de o modelo dar nota maior a quem sai do que a quem fica: 0,50 é sorteio, 1,00 é perfeito. Lift é quantas vezes a taxa de saída do decil de maior risco supera a média.

{{@auc}}

**Leitura**
- O comportamento acrescenta **{{validacao.comportamento_acrescenta.dauc_agregado|n3}}** de AUC sobre o calendário {{validacao.comportamento_acrescenta.dauc_ic|ic3}}, nas três dobras ({{validacao.comportamento_acrescenta.por_dobra.A|n3}}, {{validacao.comportamento_acrescenta.por_dobra.B|n3}}, {{validacao.comportamento_acrescenta.por_dobra.C|n3}}). O LightGBM supera a logística em {{validacao.lgbm_menos_logistica.dauc_agregado|n3}} {{validacao.lgbm_menos_logistica.dauc_ic|ic3}}.
- O AUC sobe com o histórico de treino (A com 2 cortes, C com 5), mas a dobra C é outra população (só controle, IPW): a subida não prova aprendizado. O número de árvores saiu de uma validação em 01/06, então a dobra B é levemente otimista.
- O modelo é moderado, e por isso a política não depende dele para evitar prejuízo (seção 7).

## 6. Matriz de confusão nos cortes de operação (contagem e R$)

Cada corte tem um custo de erro diferente, então a matriz vem em pessoas **e** em R$. Convenção única: o contrafactual é "não fazer nada" e a soma das células é o lucro realizado da camada (positivo = lucro, negativo = custo queimado). Pessoas da dobra, reescaladas para a carteira operada, por ciclo de 60 dias.

**Cupom no corte {{threshold.cupom.t_operacional|n2}} (topo {{threshold.cupom.percentil_operacao_P1|p1}} do mensal; dobra de 31/07)**

{{@conf_cupom}}

O falso positivo do cupom custa {{threshold.cupom.custo_falso_positivo_brl|brl2}} de resgate mais {{threshold.cobertura.custo_falso_positivo_brl|brl2}} de e-mail e fadiga ({{threshold.matriz_confusao_t_star.fp.brl_por_cliente|brl2}} na matriz).

**Cobertura (desafio por e-mail + push a todo ativo com risco acima de {{threshold.cobertura.p_star_P1|p1}}; dobra C)**

{{@conf_cobertura}}

Precisão e recall por dobra:

{{@conf_dobras}}

Na cobertura o recall é {{threshold.cobertura.recall|p0}} **por construção** (contata-se quase todo ativo; ficam de fora só os parados e {{politica_v2.quem_fica_de_fora.abaixo_p_star_cobertura|n0}} abaixo do break-even). A precisão baixa ({{threshold.cobertura.precisao|p1}}) é aceita porque um alarme falso custa {{threshold.cobertura.custo_falso_positivo_brl|brl2}}.

## 7. Trade-off precisão × recall na retenção

> {{validacao.frase_precisao_recall|txt}}

**Regra.** Contato barato e perda alta por erro de omissão: priorizar **recall**. Contato caro ou com erro de comissão caro: priorizar **precisão**. O corte sai da conta e não de um limiar fixo: p\*_cob = custo do contato ÷ (uplift × valor de reter) na cobertura, e t\* = (resgate × R$ 35,91) ÷ (uplift extra do cupom × valor de reter) no cupom.

| Camada | O que pesa | Preço do erro | Corte | Resultado |
|---|---|---|---|---|
| Cobertura (e-mail + push) | **Recall** | falso negativo {{threshold.cobertura.custo_falso_negativo_P1_brl|brl2}}; falso positivo {{threshold.cobertura.custo_falso_positivo_brl|brl2}} (razão de {{threshold.cobertura.razao_fn_fp_P1|n0}} para 1) | risco ≥ {{threshold.cobertura.p_star_P1|p1}} | recall {{threshold.cobertura.recall|p0}}, precisão {{threshold.cobertura.precisao|p1}} |
| Cupom (topo do mensal) | **Precisão** | falso positivo {{threshold.cupom.custo_falso_positivo_brl|brl2}}; o acerto rende {{threshold.cupom.ganho_extra_acerto_brl|brl2}} a mais que o desafio | score ≥ {{threshold.cupom.t_operacional|n2}} (lucro ≥ 90% do máximo entre {{threshold.cupom.faixa.lo|n2}} e {{threshold.cupom.faixa.hi|n2}}) | precisão {{validacao.cupom_dobras.agregado.precisao|p1}} nas 3 dobras, contra {{validacao.cupom_dobras.agregado.break_even|p1}} de break-even |
| Ligação do CS (300 por mês) | **Precisão** | R$ {{threshold.canais.cs.custo_brl|n0}} por ligação | topo 300 | precisão {{threshold.canais.cs.precisao|p1}} {{threshold.canais.cs.precisao_ic|icp1}} contra {{threshold.canais.cs.p_star_se_uplift_desafio|p1}} necessários: **não paga hoje**; vira teste (E3) |
| WhatsApp (1.500 por mês) | Precisão | R$ {{threshold.canais.whatsapp.custo_brl|n2}} por mensagem | 1.500 seguintes | precisão {{threshold.canais.whatsapp.precisao|p1}} contra {{threshold.canais.whatsapp.p_star_se_uplift_desafio|p1}} necessários: pagaria **se** o efeito existir; nunca foi medido (E2) |

Cortes avaliados (carteira de 30/09, valores esperados por ciclo):

{{@cortes}}

O cupom para todo o mensal ("ingênua") perde {{politica_v2.comparacao.carteira.ingenua_menos_so_estrato_brl|brlabs}} por ciclo contra a regra de estrato e reservaria {{politica_v2.comparacao.orcamento_ingenua.reserva_100pct_mes_brl|brl}} por mês contra um orçamento de R$ 40 mil; o corte por precisão evita isso. A precisão do cupom na coorte de 31/07 tem duas leituras, {{threshold.cupom.validacao_arena.precisao|p1}} no corte de score 0,30 e {{validacao.cupom_dobras.por_dobra.2.precisao|p1}} no topo de 5,5% (mesma coorte, regra de corte um pouco diferente, só {{validacao.cupom_dobras.por_dobra.2.n_linhas|n0}} linhas); as duas ficam acima do break-even.

## 8. Calibração (k → k+1) e gatilho

Calibrar é fazer "20%" significar que 20% saem. O Platt ajustado na dobra k foi testado na dobra k+1 com o mesmo modelo, contra o ajuste in-sample (perfeito por construção).

{{@calibracao}}

- A taxa de saída em 60 dias caiu de {{validacao.calibracao.gatilho.taxa_rotulo_por_corte_treino.2026-04-01|p1}} (corte de 01/04) para {{validacao.calibracao.gatilho.taxa_rotulo_por_corte_treino.2026-08-01|p1}} (01/08); um Platt velho superestima o risco.
- **Gatilho pré-registrado:** refazer o Platt no último ciclo rotulado (controle ou holdout) quando o viés passar de {{validacao.calibracao.gatilho.limiar_vies_pp|n1}} p.p. ou a taxa-base mudar mais de {{validacao.calibracao.gatilho.limiar_drift_pp|n1}} p.p.; subir o percentil do cupom se a precisão do topo ficar abaixo do break-even por 2 ciclos. **Nas dobras ele teria disparado** ({{validacao.calibracao.gatilho.dispararia_nas_dobras|simnao}}): recalibrar a cada ciclo é rotina.
- O cupom opera por **percentil** (topo {{threshold.cupom.percentil_operacao_P1|p1}} do mensal), não por valor de score, justamente porque o percentil resiste à deriva. O viés ainda move o valor esperado e o p\*_cob; por isso o gatilho existe.
- Ressalva: o Platt de produção foi ajustado no mesmo controle de 31/07 que serve de dobra C (viés de {{backtest.calibracao_producao.oof_global.total.vies_pp|n1}} p.p. e ECE de {{backtest.calibracao_producao.oof_global.total.ece|n3}} fora da dobra, contra {{backtest.calibracao_producao.antes.total.vies_pp|n1}} p.p. de viés com o Platt do treino).

## 9. Importância das variáveis (SHAP agrupado) e leitura crítica

O SHAP mede quanto cada variável empurra o risco de cada cliente; abaixo, a participação de cada grupo no total.

{{@shap}}

Maiores variáveis na carteira de 30/09 (|SHAP| médio): {{@shap_top}}.

**Leitura.** {{validacao.shap_agrupado.leitura|txt}}

**O que isso muda na prática**
- Na Ficha, o top-3 pode trazer fatores que o CRM não move; o briefing da GenAI só usa fatores de **comportamento** (`FATORES_COMPORTAMENTO` em `mensagens.py`).
- O score escolhe o **momento** (fila e cupom), o estrato da campanha escolhe a **oferta** e o comportamento orienta o **tom**. Nenhum dos três diz a causa individual da saída.
- Importância não é causa: tempo de casa alto no SHAP não quer dizer que "ser novo" faça sair, e sim que o novo ainda não formou hábito.

## 10. Análise de erros

FN = saiu e o corte não pegou; FP = ficou e o corte pegou. Três dobras agrupadas.

**Perfil médio de cada célula (cupom, topo do mensal)**

{{@erros_perfil}}

**Quem escapa** (taxa de escape = saídas fora do corte ÷ saídas do grupo)

{{@erros_escape}}

**Leitura.** {{validacao.erros.leitura|txt}} O canal de cobrança quase não muda o escape do cupom ({{validacao.erros.cupom.por_canal.app_store.taxa_escape|p0}} na App Store, {{validacao.erros.cupom.por_canal.web_pix.taxa_escape|p0}} no Web Pix): o erro mora no tempo de casa e na tendência, não no meio de pagamento.

**O que a política faz com cada erro**
- **FN do cupom:** {{validacao.erros.o_que_a_politica_faz.FN_do_cupom|txt}}.
- **FP do cupom:** {{validacao.erros.o_que_a_politica_faz.FP_do_cupom|txt}}.
- **FN da cobertura:** {{validacao.erros.o_que_a_politica_faz.FN_da_cobertura|txt}}.
- **FP da cobertura:** {{validacao.erros.o_que_a_politica_faz.FP_da_cobertura|txt}}.
- **FN do contato escasso:** {{validacao.erros.o_que_a_politica_faz.FN_do_contato_escasso|txt}}.
- **Parados:** {{validacao.erros.o_que_a_politica_faz.parados|txt}}.

**Lucro realizado da política v2 por dobra** (R$ por ciclo de 60 dias, carteira operada):

{{@lucro_dobras}}

## 11. Desafiante: tickets de suporte e ajuste temporal de árvores

Um só desafiante, definido antes: o mesmo LightGBM com 3 variáveis dos tickets de suporte dos 90 dias antes do corte (total, "cancelamento" e "cobrança"; status e resolução ficam de fora por serem posteriores) e número de árvores por parada antecipada. **Regra pré-registrada:** só entra se o ganho de lucro da política v2 tiver IC95% acima de zero **e** o AUC não piorar.

{{@desafiante}}

**Veredito:** {{desafiante.veredito|txt}} Só {{desafiante.cobertura_tickets.0.com_ticket|p1}} dos clientes do primeiro corte têm ticket, e os tickets pesam {{desafiante.ajuste.participacao_tickets_shap_C|p1}} do SHAP da dobra C. Limite do critério: {{desafiante.poder_do_criterio|txt}}.

## 12. GenAI: prompt dinâmico, guardrails, verificação e custo

- **Prompt dinâmico** (`mensagens.montar_prompt`, versão {{genai.versao_prompt|txt}}): a parte fixa traz a voz da marca e as regras; a parte variável é um JSON por cliente com **persona** (tom), **plano**, **canal**, **oferta única**, **fatos reais do treino** (os únicos números que o LLM pode citar) e `contexto_do_modelo` (**segmento**, gancho do segmento, fase de tempo de casa, faixa de risco e até 3 fatores de comportamento). O contexto do modelo só orienta foco e tom e **nunca pode ser citado**.
- **Gerador:** {{genai_v2.modelo_texto|txt}} (prompt {{genai.versao_prompt|txt}}), escolhido em teste prévio por maior aprovação na 1ª tentativa.
- **Guardrails determinísticos** em 100% das saídas (15 regras): tamanho, assunto, emojis, oferta única, canal, jargão de dados, culpa, urgência falsa, promessa de resultado, **saúde e lesão**, dados pessoais, números que conferem com os fatos, CTA e JSON válido. Se reprova, o texto é refeito; se reprova de novo, cai em template seguro.
- **Verificador de culpa e voz:** {{genai_v2.verificador|txt}}. O tom é escolhido por rodízio determinístico entre as variantes compatíveis com a persona e a oferta.
- **Lote real de 30/09 (genai_v2):** {{genai_v2.n_mensagens|n0}} mensagens para {{genai_v2.n_clientes|n0}} clientes (e-mail para todos, {{genai_v2.por_canal.whatsapp|n0}} WhatsApp e {{genai_v2.por_canal.ligacao_cs|n0}} roteiros de ligação do CS). Aprovação na 1ª tentativa: {{genai_v2.aprovacao_1a|p1}}; depois de nova tentativa: {{genai_v2.aprovacao_final_llm|p1}}; {{genai_v2.n_template|n0}} mensagens ({{genai_v2.taxa_template|p1}}) caíram em template. Guardrails em 100% na saída final.
- **Custo** (tabela do provedor): US$ {{genai_v2.custo_por_mil_usd|n2}} por mil mensagens (R$ {{genai_v2.custo_por_mil_brl|n2}}); o lote custou US$ {{genai_v2.custo_total_usd|n2}}, dentro do teto de US$ {{genai_v2.teto_total_usd|n1}}.
- **Qualidade e invariância** (teste anterior, prompt v3): um juiz cego (outro LLM, {{genai.juiz.n|n0}} mensagens) deu nota {{genai.juiz.notas.llm.media|n2}} ao LLM contra {{genai.juiz.notas.template.media|n2}} aos templates (personalização {{genai.juiz.notas.llm.personalizacao|n1}} contra {{genai.juiz.notas.template.personalizacao|n1}}). Em {{genai.contrafactuais.n|n0}} contrafactuais (trocar persona, canal ou plano), a oferta **nunca** mudou ({{genai.contrafactuais.oferta_igual|p0}}).
- **Limite do verificador:** a confiança média do verificador é {{genai_v2.verificador_confianca_media|n2}}, quase 1,0 em tudo. Isso mostra que ele quase nunca discorda, **não** que a revisão humana seja desnecessária: um verificador que não discrimina não prova ausência de culpa ou de tom errado. Nenhuma mensagem foi marcada para revisão ({{genai_v2.n_revisar_humano|n0}}), então a amostragem humana antes do envio continua recomendada.

## 13. Ética e LGPD

- **Saúde fica fora do score e do texto.** A variável de lesão em posts saiu do modelo de produção (decisão 107, LGPD art. 11: dado de saúde sem consentimento específico); o guardrail reprova qualquer menção na mensagem. A pausa de até 60 dias é opção de autoatendimento, com o motivo declarado pelo cliente, precificada no topo do mensal ({{politica_v2.oferta_pausa_lesao.n_ciclo_referencia|n0}} clientes por ciclo): hipótese [H] não testada.
- **Idade e gênero não decidem.** Sexo e data de nascimento ficam fora do modelo. A oferta não varia por canal de cobrança, que pode carregar renda [H]; o erro por canal é monitorado.
- **"Não perturbe" também é ética.** Contatar quem não quer ser lembrado destrói confiança e dinheiro (anual parado: +{{campanha.anual_ligado_parado_qualquer.efeito|pp1}} de desligamento). A política deixa esse grupo quieto.
- **Sem efeito adverso.** Nenhum preço, crédito ou elegibilidade usa o score. Cupom só opt-in, no máximo 1 vez a cada 12 meses, em experimento com guardrail de dano.
- **Privacidade.** Fichas enviadas aos LLMs são tipadas e **sem identificadores**; chamadas com retenção zero e sem treino nos dados (`PROVEDOR_ZDR`); dados brutos fora do repositório; app publicado privado.

## 14. Limitações honestas

1. **Poder moderado.** AUC {{validacao.agregado.lgbm.auc|n3}}: o score ordena, não prevê com segurança cada pessoa. A dobra C é pequena ({{validacao.dobras.C.n|n0}} pessoas, {{validacao.dobras.C.n_pos|n0}} saídas; o cupom nela tem {{validacao.cupom_dobras.por_dobra.2.n_linhas|n0}} linhas).
2. **Calendário domina** ({{validacao.shap_agrupado.participacao.carteira_30_09.calendário|p0}} do SHAP): diz quando, não por quê.
3. **Calibração derivou** até {{validacao.calibracao.gatilho.vies_k_k1_max_observado_pp|n1}} p.p. entre ciclos, e o Platt de produção é in-sample na dobra C. O primeiro rótulo limpo do holdout (semana 10) é a prova real.
4. **Uplift por pessoa não existe.** "Risco em nível" e a persistência φ = {{threshold.valor_reter.phi|n1}} são hipóteses [H]; o score ordena risco, não resposta. Só o E1 confirma o cupom.
5. **Cupom, WhatsApp e CS ainda não foram testados** no P1/P2: o uplift desses canais é zero no cenário base e o custo integral é aprendizado.
6. **Janelas diferentes:** rótulo de 60 dias, uplift da campanha de 51; φ cobre a diferença [H].
7. **Uma só coorte de teste** (31/07, só controle); a dobra B é levemente otimista; `relogio_conectado` é do cadastro atual, não do corte.
8. **Extração do onboarding por regex:** acerta {{extracao_torneio.acerto.regex.linha_inteira|p0}} da linha inteira {{extracao_torneio.linha_inteira_ic_wilson.regex|icp1}} em {{extracao_torneio.n|n0}} casos, contra uma **referência gerada por IA, com conferência humana pendente**.
9. **GenAI sem juiz independente:** o verificador é um LLM leve (sem a API do Jev neste ambiente) e a confiança dele não discrimina; a qualidade do texto é conferida por guardrails e amostra, não por revisão humana completa.

## 15. Monitoramento: "modelo é foto, não filme"

A taxa de saída foi de {{validacao.calibracao.gatilho.taxa_rotulo_por_corte_treino.2026-04-01|p1}} para {{validacao.calibracao.gatilho.taxa_rotulo_por_corte_treino.2026-08-01|p1}} em quatro meses. O score de 30/09 é uma foto; o holdout permanente de {{politica_v2.quem_fica_de_fora.holdout|n0}} clientes, que não recebe contato, dá o rótulo limpo a cada ciclo.

| O quê | Como | Gatilho |
|---|---|---|
| Calibração | p médio previsto × taxa observada no holdout, por público | viés acima de {{validacao.calibracao.gatilho.limiar_vies_pp|n1}} p.p. ou deriva da taxa-base acima de {{validacao.calibracao.gatilho.limiar_drift_pp|n1}} p.p.: refazer o Platt |
| Precisão do cupom | precisão do topo do mensal, a cada ciclo | abaixo de {{threshold.cupom.precisao_break_even|p1}} por 2 ciclos: subir o percentil |
| Ordenação | AUC no holdout a cada 2 meses | abaixo de {{validacao.agregado.lgbm.auc_ic.0|n3}} (limite inferior do IC agregado) [H]: retreinar |
| Deriva e erro | PSI das {{backtest.features_modelo|len}} variáveis e tabela de erros por canal, persona e fase | PSI > 0,2 em variável do top-10 SHAP, ou excesso > 5 p.p. num grupo [H]: revisar |
| Experimentos | gates de E1 a E4 (valor esperado, IC80% unilateral) e holdout | pausa se o tratado sair mais que o holdout (IC95% unilateral > 0) |
| GenAI e custo | reprovação por lote; log de chamadas | final > 1% pausa o lote; 1ª tentativa > 5% alerta; fallback para mensagens pré-geradas e template |

**Artefato de produção:** `outputs/cache/modelo_final.pkl` (modelo "{{treino_final.score_30_09.modelo_score|txt}}"), {{treino_final.score_30_09.n|n0}} clientes pontuados em 30/09. Reprodução: notebooks `11_treino_final`, `18_validacao_v2`, `19_desafiante` e `pytest -q tests`.

## Rastreabilidade

Documento gerado em @@data@@ por `tools/gerar_model_card.py`, a partir de @@n_chaves@@ chaves de `outputs/results.json` ({{@chaves}}). A lista completa está em `docs/MODEL_CARD_chaves.json`.
