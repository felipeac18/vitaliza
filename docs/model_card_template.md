# Model card · risco de churn da Vitaliza (S10, versão final)

**Grupo 12** (Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião) · MBA em IA e Dados · Inteli · Módulo 2.
**Versão:** S10 final, 25/11/2026, revista em 15/12/2026 (redação v4 do app e limitações apontadas na revisão) (substitui a v1, arquivada em `docs/arquivo/model_card_v1.md`). Estrutura de Mitchell et al. (2019): resumo e modelo (4), uso (1), dados (2 e 3), métricas e análises quantitativas (5 a 11), ética (13), ressalvas (14 e 15).
**Escopo:** este documento é a evidência técnica do modelo. A política de contato, o ROI e o plano de experimentos estão no Plano de Intervenção e no Excel; aqui só entra o que sustenta o score. Todo número vem de `outputs/results.json` e o arquivo é gerado por `tools/gerar_model_card.py` (nada digitado à mão; chaves no fim).

## Resumo em 5 linhas

1. **O que é.** Um LightGBM dá a cada assinante com renovação ligada a chance de sair nos próximos 60 dias. A chance ordena a fila de contato e escolhe quem recebe o cupom. Não decide preço, crédito nem o texto da mensagem.
2. **Quanto vale.** Em 3 dobras fora do tempo, o AUC agregado é {{validacao.agregado.lgbm.auc|n3}} {{validacao.agregado.lgbm.auc_ic|ic3}}, contra {{validacao.agregado.calendario.auc|n3}} só com calendário e {{validacao.agregado.logistica.auc|n3}} da logística. No decil de maior risco a saída é {{validacao.agregado.lgbm.lift_top10|n1}} vezes a média. Ordena o bastante para agir; não é um oráculo.
3. **Onde paga.** A precisão do cupom é {{validacao.precisao_cupom.manchete|p1}} {{validacao.precisao_cupom.manchete_ic|icp1}}, contra {{validacao.precisao_cupom.break_even|p1}} de break-even. Na cobertura, pesa o recall ({{threshold.cobertura.recall|p0}}). O ganho do score sobre a regra de estrato é pequeno: {{politica_v2.onde_o_modelo_paga.cupom.delta_brl|brl}} por ciclo [IC90 {{politica_v2.onde_o_modelo_paga.cupom.ic90|icbrl}}].
4. **Leitura crítica.** {{validacao.shap_agrupado.participacao.carteira_30_09.calendário|p0}} do peso das variáveis é calendário. O score diz **quando** a pessoa pode sair, não **por quê**.
5. **Limites.** O dado de saúde (lesão) saiu do score por LGPD; a calibração desloca +{{canonicos.vies_calibracao.manchete_pp|n1}} p.p. entre ciclos; o efeito por pessoa nunca foi medido. "Modelo é foto, não filme": o monitoramento (seção 15) faz parte do modelo.

## 1. Uso pretendido e fora de escopo

**Uso.** Estimar, em cada corte, a chance de um assinante P1 (mensal) ou P2 (anual) com renovação ligada sair em 60 dias. O CRM usa o score no app para decidir quem entra na cobertura (e-mail + push), quem recebe cupom (topo do mensal) e quem ocupa o canal escasso (WhatsApp, ligação do CS). A oferta vem do estrato da campanha de 10/08 e o tom, da persona; o score não escolhe nenhum dos dois.

**Fora de escopo:** público R (renovação desligada: composição, não risco); efeito causal (quem **responde** à mensagem vem da campanha e dos experimentos); preço, crédito, elegibilidade ou qualquer decisão adversa ao cliente; texto que cite score, risco ou saúde.

## 2. Dados e janela

| Item | Valor |
|---|---|
| Corte de pontuação | 30/09/2026 (só dado anterior ao corte; fuso BRT) |
| Rótulo | saiu em 60 dias (janela de {{treino_final.producao.janela_rotulo|janela}} para o corte de 30/09) |
| Carteira pontuada | {{base.ativos_30_09|n0}} clientes: P1 (mensal, renovação ligada) {{base.publico_P1|n0}} · P2 (anual, renovação ligada) {{base.publico_P2|n0}} · R (renovação desligada) {{base.publico_R|n0}} |
| Rótulo do anual | **desligou a renovação ou saiu**: com "saiu em 60 dias", {{base.anual_rotulo_60d_vazio_pct|p0}} dos anuais teriam rótulo vazio por construção e o AUC sairia inflado |
| Treino | {{backtest.n_treino|n0}} linhas (cliente × corte) de {{backtest.n_usuarios_treino|n0}} pessoas, cortes de 01/02 a 01/06 |
| Fica fora | R (modelo); holdout permanente de {{politica_v2.quem_fica_de_fora.holdout|n0}} (mede o efeito); {{politica_v2.quem_fica_de_fora.nao_perturbe_P2_parado|n0}} anuais parados ("não perturbe": qualquer mensagem elevou o desligamento em {{campanha.anual_ligado_parado_qualquer.efeito|pp1}} [{{campanha.anual_ligado_parado_qualquer.ic_lo|ppn1}}; {{campanha.anual_ligado_parado_qualquer.ic_hi|ppn1}}] p.p.); R parado ({{politica_v2.quem_fica_de_fora.R_parado_deixar_ir|n0}}) |
| Nunca entram | sexo, nascimento, cadastro, o braço da campanha e, desde a decisão 107, **lesão em posts** |

**Sem vazamento.** Toda variável usa só dado anterior ao corte; a CI apaga o dado posterior e confere que nada muda (`tests/test_leakage.py`). 

**Os {{backtest.os_254.n|n0}} que saíram antes do sorteio** (entre 01 e 09/08) nunca entram como controle: a mensagem altera o desfecho de quem a recebeu, então a dobra C usa só o braço controle, com peso IPW.


## 3. Variáveis por grupo ({{@n_vars}} no score de produção)

{{@grupos}}

O texto entra como **variável** (regex sobre o onboarding), com regra pré-registrada: só entra se o IC do ganho de AUC na validação excluir zero (ganho de {{backtest.vars_texto.dif_auc|n3}} {{backtest.vars_texto.dif_auc_ic|ic3}} para o conjunto de texto da época). Posts de "intenção de sair" ficam fora: {{texto.posts_intencao_depois_desligar_pct|p0}} vêm depois do desligamento, são eco. 

**Lesão fora do score (decisão 107).** Post de lesão é dado de saúde (LGPD, art. 11); para decisão automatizada de marketing só caberia consentimento específico, que o data room não registra. O modelo de produção foi retreinado sem essa variável. Custo medido: ΔAUC agregado de **{{validacao.custo_lgpd_sem_lesao.dauc_v2_menos_v1_agregado|n4}}** {{validacao.custo_lgpd_sem_lesao.dauc_ic|ic4}}, desprezível. Os números deste card já são os do modelo sem lesão.

## 4. Modelo e baselines

- **Produção:** LightGBM, {{backtest.lgbm_n_arvores|n0}} árvores (hiperparâmetros congelados do backtest), com Platt refeito no controle de 31/07 para o horizonte de 60 dias.
- **Baseline 1, só calendário:** o mesmo LightGBM com tempo de casa, dias até a renovação e plano; é a régua do que o comportamento acrescenta. **Baseline 2:** logística com todas as variáveis.
- **LLM como motor de risco:** em {{torneio_risco.arena_n|n0}} clientes, LLMs zero-shot tiveram AUC de {{torneio_risco.placar.jev.auc_cru|n2}} a {{torneio_risco.placar.haiku.auc_cru|n2}}, contra {{torneio_risco.placar.lgbm.auc_cru|n2}} do LightGBM. Nenhum entra no score. **Três AUCs, três amostras:** {{validacao.agregado.lgbm.auc|n3}} é o agregado das 3 dobras fora do tempo (a manchete); {{validacao.metricas.lgbm.C.auc|n3}} é só a dobra 01/08 (controle inteiro, com IPW); {{torneio_risco.placar.lgbm.auc_cru|n2}} é o AUC cru numa amostra de {{torneio_risco.arena_n|n0}} clientes do torneio, sem o peso das dobras. São medidas do mesmo modelo em populações diferentes, não resultados concorrentes.

## 5. Validação temporal (3 dobras)

**Pré-registro** (escrito antes de rodar): cada dobra treina só com cortes cuja janela de rótulo termina antes do corte de teste; 01/07 fica fora porque a janela atravessa a campanha. A manchete é o **agregado** (média das dobras ponderada pelas saídas, IC95% por bootstrap); não se escolhe a melhor dobra.

{{@dobras}}

AUC [IC95%]. O AUC é a chance de o modelo dar nota maior a quem sai do que a quem fica: 0,50 é sorteio, 1,00 é perfeito. Lift é quantas vezes a saída do decil de maior risco supera a média.

{{@auc}}

- O comportamento acrescenta **{{validacao.comportamento_acrescenta.dauc_agregado|n3}}** de AUC sobre o calendário {{validacao.comportamento_acrescenta.dauc_ic|ic3}}, nas três dobras. O LightGBM supera a logística em {{validacao.lgbm_menos_logistica.dauc_agregado|n3}} {{validacao.lgbm_menos_logistica.dauc_ic|ic3}}.
- A dobra C é outra população (só controle, IPW): o AUC maior nela não prova aprendizado.

## 6. Matriz de confusão nos cortes de operação (pessoas e R$)

O contrafactual é "não fazer nada"; a soma das células é o lucro realizado da camada (positivo = lucro, negativo = custo queimado). Pessoas da dobra, reescaladas para a carteira operada, por ciclo de 60 dias.

**Cupom, score ≥ {{threshold.cupom.t_operacional|n2}} (topo {{threshold.cupom.percentil_operacao_P1|p1}} do mensal; {{threshold.cupom.clientes_ciclo|n0}} clientes por ciclo)**

{{@conf_cupom}}

O falso positivo do cupom custa {{threshold.cupom.custo_falso_positivo_brl|brl2}} de resgate mais {{threshold.cobertura.custo_falso_positivo_brl|brl2}} de e-mail e fadiga ({{threshold.matriz_confusao_t_star.fp.brl_por_cliente|brl2}} na matriz).

**Cobertura (e-mail + push a todo ativo com score a partir de {{threshold.cobertura.p_star_P1|n3}}; dobra C)**

{{@conf_cobertura}}

Na cobertura o recall é {{threshold.cobertura.recall|p0}} **por construção** (quase todo ativo é contatado); a precisão baixa ({{threshold.cobertura.precisao|p1}}) é aceita porque um alarme falso custa {{threshold.cobertura.custo_falso_positivo_brl|brl2}}.

## 7. Trade-off precisão × recall na retenção

> {{validacao.frase_precisao_recall|txt}}

**Regra.** Contato barato e omissão cara: priorizar **recall**. Contato caro ou comissão cara: priorizar **precisão**. O valor de reter parte do LTV: {{canonicos.ltv.frase|txt}} O corte sai da conta: p\*_cob = custo do contato ÷ (uplift × valor de reter) na cobertura; t\* = (resgate × R$ 35,91) ÷ (uplift extra do cupom × valor de reter) no cupom.

| Camada | Pesa | Preço do erro | Corte | Resultado |
|---|---|---|---|---|
| Cobertura (e-mail + push) | **Recall** | FN {{threshold.cobertura.custo_falso_negativo_P1_brl|brl2}}; FP {{threshold.cobertura.custo_falso_positivo_brl|brl2}} (razão {{threshold.cobertura.razao_fn_fp_P1|n0}}:1) | score ≥ {{threshold.cobertura.p_star_P1|n3}} | recall {{threshold.cobertura.recall|p0}}, precisão {{threshold.cobertura.precisao|p1}} |
| Cupom (topo do mensal) | **Precisão** | FP {{threshold.cupom.custo_falso_positivo_brl|brl2}}; acerto rende {{threshold.cupom.ganho_extra_acerto_brl|brl2}} a mais que o desafio | score ≥ {{threshold.cupom.t_operacional|n2}} (lucro ≥ 90% do máximo entre {{threshold.cupom.faixa.lo|n2}} e {{threshold.cupom.faixa.hi|n2}}) | precisão {{validacao.precisao_cupom.manchete|p1}} nas 3 dobras, break-even {{validacao.precisao_cupom.break_even|p1}} |
| Ligação do CS (300/mês) | **Precisão** | R$ {{threshold.canais.cs.custo_brl|n0}} por ligação | topo 300 | {{threshold.canais.cs.precisao|p1}} {{threshold.canais.cs.precisao_ic|icp1}} contra {{threshold.canais.cs.p_star_se_uplift_desafio|p1}} necessários: **não paga hoje**, vira teste |
| WhatsApp (1.500/mês) | Precisão | R$ {{threshold.canais.whatsapp.custo_brl|n2}} por mensagem | 1.500 seguintes | {{threshold.canais.whatsapp.precisao|p1}} contra {{threshold.canais.whatsapp.p_star_se_uplift_desafio|p1}}: pagaria **se** o efeito existir; nunca medido |

**Precisão canônica do cupom.** A precisão é {{validacao.precisao_cupom.manchete|p1}} {{validacao.precisao_cupom.manchete_ic|icp1}}, média das três dobras fora do tempo ponderada pelas saídas: {{validacao.precisao_cupom.dobra_01_05|p1}} em 01/05, {{validacao.precisao_cupom.dobra_01_06|p1}} em 01/06 e {{validacao.precisao_cupom.dobra_01_08_controle|p1}} em 01/08 (controle), todas acima do break-even de {{validacao.precisao_cupom.break_even|p1}}. Na carteira de 30/09, o score calibrado **prevê** {{validacao.precisao_cupom.esperada_carteira_30_09|p1}} para o mesmo topo (valor esperado); a **meta** do KPI para escalar o cupom é {{roi_v2.kpis.6.meta|p1}}. A "{{validacao.cupom_dobras.por_dobra.2.nome|txt}}" é a dobra C, com só {{validacao.cupom_dobras.por_dobra.2.n_linhas|n0}} linhas no topo; por isso a manchete é a média das três dobras e não a melhor delas. O cupom para todo o mensal perde {{politica_v2.comparacao.carteira.ingenua_menos_so_estrato_brl|brlabs}} por ciclo contra a regra de estrato.

## 8. Calibração (k → k+1) e gatilho

O Platt ajustado na dobra k foi testado na k+1 com o mesmo modelo, contra o ajuste in-sample (perfeito por construção).

{{@calibracao}}

- A taxa de saída em 60 dias caiu de {{validacao.calibracao.gatilho.taxa_rotulo_por_corte_treino.2026-04-01|p1}} (corte de 01/04) para {{validacao.calibracao.gatilho.taxa_rotulo_por_corte_treino.2026-08-01|p1}} (01/08); um Platt velho superestima o risco.
- {{canonicos.vies_calibracao.frase|txt}} Os {{canonicos.vies_calibracao.variantes_pp.platt_do_treino_01_08_v1_backtest|n1}} p.p. são do backtest (notebook 08, modelo v1); na tabela acima, o Platt do treino do score de produção aplicado na dobra C dá {{canonicos.vies_calibracao.variantes_pp.platt_do_treino_01_06_para_01_08_v2|n1}} p.p.
- **Gatilho pré-registrado:** refazer o Platt no último ciclo rotulado quando o viés passar de {{validacao.calibracao.gatilho.limiar_vies_pp|n1}} p.p. ou a taxa-base mudar mais de {{validacao.calibracao.gatilho.limiar_drift_pp|n1}} p.p. Nas dobras **teria disparado** ({{validacao.calibracao.gatilho.dispararia_nas_dobras|simnao}}): recalibrar a cada ciclo é rotina.

## 9. Importância das variáveis (SHAP agrupado) e leitura crítica

{{@shap}}

Maiores variáveis na carteira de 30/09 (|SHAP| médio): {{@shap_top}}.

**Leitura.** {{validacao.shap_agrupado.leitura|txt}}

- Importância não é causa. Na Ficha, o top-3 pode trazer fatores que o CRM não move; o briefing da GenAI só usa os de **comportamento**.

**Drivers por segmento testados (nenhum causal).** As hipóteses de "por quê" foram testadas com diferença em diferenças. Natureza: {{drivers.natureza|txt}}.

{{@drivers}}

Os demais seguem [H], lidos no E1 e no E5.

## 10. Análise de erros

FN = saiu e o corte não pegou; FP = ficou e o corte pegou. Três dobras agrupadas.

**Leitura.** {{validacao.erros.leitura|txt}} O canal de cobrança quase não muda o escape ({{validacao.erros.cupom.por_canal.app_store.taxa_escape|p0}} na App Store, {{validacao.erros.cupom.por_canal.web_pix.taxa_escape|p0}} no Web Pix): o erro mora no tempo de casa e na tendência.

**O que a política faz com os erros**
- **FN do cupom:** {{validacao.erros.o_que_a_politica_faz.FN_do_cupom|txt}}.
- **FN do contato escasso:** {{validacao.erros.o_que_a_politica_faz.FN_do_contato_escasso|txt}}.


## 11. Desafiante: tickets de suporte

Um só desafiante, definido antes: o mesmo LightGBM com 3 variáveis dos tickets dos 90 dias antes do corte e árvores por parada antecipada. **Regra pré-registrada:** só entra se o ganho de lucro da política tiver IC95% acima de zero **e** o AUC não piorar.

{{@desafiante}}

**Veredito:** {{desafiante.veredito|txt}} Só {{desafiante.cobertura_tickets.0.com_ticket|p1}} dos clientes do primeiro corte têm ticket. Poder do critério {{desafiante.poder_do_criterio|txt2}}.

## 12. GenAI: prompt dinâmico, guardrails, verificação e custo

A integração preditivo-generativa acontece no prompt: o **segmento** do cliente, o **score** do LightGBM (com percentil e faixa) e as **variáveis** reais do treino entram em blocos, junto com a oferta e o canal que a regra escolheu. O app ([Hugging Face Space](https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba), duas abas: Capa e Cliente) mostra esse prompt ao lado da mensagem gerada ao vivo.

- **Prompt dinâmico** (`mensagens.montar_prompt`, versão {{genai.versao_prompt|txt}}): parte fixa com voz da marca e regras; parte variável em JSON por cliente com **persona** (tom), **plano**, **canal**, **oferta única**, **fatos reais do treino** (os únicos números citáveis) e `contexto_do_modelo` (**segmento**, gancho do segmento, fase de tempo de casa, faixa de risco, até 3 fatores de comportamento). O contexto só orienta foco e tom e **nunca pode ser citado**.
- **Gerador:** {{genai_v2.modelo_texto|txt}}. **Travas:** {{canonicos.travas_genai.total_checagens|n0}} checagens por mensagem ({{canonicos.travas_genai.deterministicas|n0}} determinísticas e {{canonicos.travas_genai.verificador_llm|n0}} do verificador), todas em 100% na saída final. As determinísticas cobrem: tamanho, assunto, emojis, oferta única, canal, jargão de dados, culpa, urgência falsa, promessa de resultado, **saúde e lesão**, dados pessoais, números que conferem, CTA, JSON válido.
- **Verificador de culpa e voz:** {{genai_v2.verificador|modelo}} (o Jev não entrou nesta rodada). O tom vem de rodízio determinístico entre variantes compatíveis.
- **Lote de 30/09 (`genai_v2`):** {{genai_v2.n_mensagens|n0}} mensagens para {{genai_v2.n_clientes|n0}} clientes. Aprovação na 1ª tentativa {{genai_v2.aprovacao_1a|p1}}; após nova tentativa {{genai_v2.aprovacao_final_llm|p1}}; {{genai_v2.n_template|n0}} ({{genai_v2.taxa_template|p1}}) caíram em template; guardrails em 100% na saída final.
- **Regeração do gancho (decisão {{genai_v2.regeracao_gancho.decisao|txt}}):** {{genai_v2.regeracao_gancho.n_refeitas|n0}} mensagens refeitas por falha no gancho do segmento ou oferta alterada; {{genai_v2.regeracao_gancho.n_removidas|n0}} removidas (fora de escopo ou canal mudou); gancho correto em {{genai_v2.gancho_segmento_ok_llm|p0}} das saídas do LLM no lote final.
- {{@custo_ia}}
- **Redação v4, a do app ao vivo (`genai_v4`, `src/vitaliza/redacao.py`):** o redator ({{genai_v4.redator|modelo}}) escreve dois rascunhos por chamada, em JSON estrito, seguindo um guia de redação; uma conferência determinística (marca, oferta, números, canal, estilo e gancho do segmento) reprova o que foge da regra; um revisor de outra família ({{genai_v4.revisor|modelo}}) dá nota de 1 a 5 e veta culpa ou dado sensível; vai o rascunho com a melhor nota. Se a conferência reprova os dois, ou se o revisor veta ou dá nota abaixo de 3, o redator reescreve com esses motivos (até 4 tentativas); só então entra o texto-padrão seguro. Se o revisor principal não responde, entram os reservas (GPT-6.1 Terra e Claude Haiku 5.5), também com retenção zero de dados. Medida em {{genai_v4.n_clientes|n0}} clientes contatados (amostra estratificada por segmento, rodízio de e-mail, WhatsApp e push): aprovação na 1ª tentativa {{genai_v4.aprovacao_1a|p1}} (lote v3: {{genai_v2.aprovacao_1a|p1}}); final {{genai_v4.aprovacao_final_llm|p1}} (v3: {{genai_v2.aprovacao_final_llm|p1}}); texto-padrão {{genai_v4.taxa_template|p1}} (v3: {{genai_v2.taxa_template|p1}}); nota média do revisor {{genai_v4.nota_revisor_media|n2}} (mínima {{genai_v4.nota_revisor_min|n2}}); {{genai_v4.custo_por_mil_brl|brl2}} por mil mensagens (v3: {{genai_v2.custo_por_mil_brl|brl2}}); latência mediana de {{genai_v4.lat_p50_s|n1}} s (v3: {{genai_v2.lat_p50_s|n1}} s). **Os dois lados:** a v4 confere mais (estilo, gancho do segmento e uma segunda leitura independente) e custa cerca do dobro por mensagem; em troca, mais textos passam de primeira e nenhum cai no texto-padrão. Limite registrado na própria medição: {{genai_v4.limite|txt}}. As {{genai_v2.n_mensagens|n0}} mensagens pré-geradas em lote continuam sendo da v3.
- **Nome do cliente:** o data room não traz nomes; o texto usa um marcador que o app e os entregáveis mostram como **[NOME CLIENTE]**.
- **Limite do verificador:** a confiança média é {{genai_v2.verificador_confianca_media|n2}}, quase 1,0 em tudo. Isso mostra que ele quase nunca discorda, **não** que a revisão humana seja desnecessária: um verificador que não discrimina não prova ausência de culpa ou de tom errado. Amostragem humana antes do envio continua recomendada.
- **E5, o teste da personalização:** {{experimentos_v2.e5.hipotese|txt}}. Sorteio {{experimentos_v2.e5.alocacao|txt}}; desfecho primário: {{experimentos_v2.e5.desfecho_primario|txt}}; guarda: {{experimentos_v2.e5.desfecho_guarda|txt}}. Com {{experimentos_v2.e5.n_t_por_ciclo|n0}} contra {{experimentos_v2.e5.n_c_por_ciclo|n0}} por ciclo, o efeito mínimo detectável é de {{experimentos_v2.e5.mde_pp_1_ciclo|n1}} p.p. de adesão. A referência de {{experimentos_v2.e5.efeito_referencia|txt}} é hipótese.

## 13. Ética e LGPD

- **Saúde fora do score e fora do texto.** A lesão em posts saiu do modelo (decisão 107) e o guardrail impede qualquer menção a saúde na mensagem. A pausa de até 60 dias é opção de **autoatendimento**: quem a pede declara o motivo (base: consentimento); o post de lesão não escolhe quem a recebe. Status: {{politica_v2.oferta_pausa_lesao.status|txt}}.
- **Idade e gênero não decidem.** Sexo e nascimento ficam fora do modelo; a oferta não varia por canal de cobrança (pode carregar renda [H]).
- **"Não perturbe" também é ética:** o anual parado reage mal a qualquer mensagem (+{{campanha.anual_ligado_parado_qualquer.efeito|pp1}} de desligamento); a política o deixa quieto.
- **Sem efeito adverso.** Nenhum preço, crédito ou elegibilidade usa o score. Cupom só opt-in, no máximo 1 vez a cada 12 meses, em experimento com guardrail de dano.
- **Privacidade.** Fichas enviadas aos LLMs são tipadas e **sem identificadores**; chamadas com retenção zero e sem treino nos dados; dados brutos fora do repositório.

## 14. Limitações honestas

1. **Poder moderado.** O score ordena, não prevê com segurança cada pessoa. A dobra C é pequena ({{validacao.dobras.C.n|n0}} pessoas, {{validacao.dobras.C.n_pos|n0}} saídas; o cupom nela tem {{validacao.cupom_dobras.por_dobra.2.n_linhas|n0}} linhas).
2. **Precisão na carteira de 30/09.** O score calibrado prevê {{validacao.precisao_cupom.esperada_carteira_30_09|p1}} para o topo do cupom, abaixo da manchete histórica; a meta para escalar o cupom é {{roi_v2.kpis.6.meta|p1}} (1,5 × break-even) e só o E1 diz se ela é atingida.
3. **Uplift por pessoa não existe.** "Risco em nível" e a persistência φ = {{threshold.valor_reter.phi|n1}} são [H]; cupom, WhatsApp e CS não foram testados no P1/P2, e o custo desses canais é aprendizado.
4. **Janelas e dobras.** Rótulo de 60 dias contra uplift de 51 (φ cobre a diferença [H]); a dobra B é levemente otimista.
5. **Extração do onboarding por regex:** {{extracao_torneio.acerto.regex.linha_inteira|p0}} da linha inteira {{extracao_torneio.linha_inteira_ic_wilson.regex|icp1}} em {{extracao_torneio.n|n0}} casos, medida contra **rótulos feitos à mão por um integrante**: Luca Gatti rotulou as {{extracao_torneio.n|n0}} respostas só pelo texto, sem ver os rótulos da IA nem o regex (decisão 137; protocolo em `outputs/piloto/rotulagem_grupo/` e `tools/juntar_rotulos.py`). Com essa referência, o regex empata com o GPT pelo McNemar e vence pelo custo. É a referência de uma pessoa: uma segunda pessoa rotulando parte das respostas mediria a concordância entre rotuladores.
6. **GenAI sem juiz independente:** no lote v3, o verificador é um LLM leve e não discrimina; na v4, o revisor dá notas que variam, mas também é uma IA e foi medido em só {{genai_v4.n_clientes|n0}} clientes. A qualidade vem de regras automáticas, leitura humana por amostra e, para o efeito, do E5.
7. **Segmento "Treina em companhia" depende essencialmente de uma variável.** O uso que o separa do resto é o treino em grupo (mediana de {{perfil_segmentos.por_segmento.companhia.uso.treinos_companhia_3m|n0}} treinos em companhia em 3 meses, contra {{perfil_segmentos.base.uso.treinos_companhia_3m|n0}} na base); se essa variável mudar de definição, o segmento muda junto. Por isso o grupo decidiu descrevê-lo como regra declarada (quem treina acompanhado), não como descoberta estatística; a composição do segmento não mudou (decisão 126).
8. **Robustez do k-means: duas personas são firmes, duas são leitura.** Na análise de robustez (sementes, k e variáveis; notebook 23), "Em pausa" aparece em todas as versões; "Perdendo o ritmo" só se separa com k a partir de 5. O grupo manteve as 4 personas e passou a descrever "Perdendo o ritmo" como alerta e "Treina em companhia" como regra declarada (decisão 126). O score não usa a persona; ela orienta o tom da mensagem e a leitura dos segmentos.

O domínio do calendário (seção 9) e a deriva de calibração (seção 8) são limitações do modelo e já estão tratadas nessas seções.

## 15. Monitoramento: "modelo é foto, não filme"

A taxa de saída foi de {{validacao.calibracao.gatilho.taxa_rotulo_por_corte_treino.2026-04-01|p1}} para {{validacao.calibracao.gatilho.taxa_rotulo_por_corte_treino.2026-08-01|p1}} em quatro meses. O score de 30/09 é uma foto; o holdout permanente de {{politica_v2.quem_fica_de_fora.holdout|n0}} clientes dá o rótulo limpo a cada ciclo. Para cada KPI: o **esperado** é o valor do cenário base; a **meta para escalar** é o valor com que o ciclo ainda rende ROI ≥ {{roi_v2.kpis_regra.roi_escala|n0}}×; o **gatilho** é o pior aceitável, que dispara a ação da última coluna:

{{@kpis}}

Também: AUC no holdout a cada 2 meses (abaixo de {{validacao.agregado.lgbm.auc_ic.0|n3}}, retreinar [H]); calibração (viés acima de {{validacao.calibracao.gatilho.limiar_vies_pp|n1}} p.p. ou deriva acima de {{validacao.calibracao.gatilho.limiar_drift_pp|n1}} p.p., refazer o Platt); PSI > 0,2 no top-10 SHAP [H].

**Artefato:** `outputs/cache/modelo_final.pkl` (modelo "{{treino_final.score_30_09.modelo_score|txt}}"), {{treino_final.score_30_09.n|n0}} clientes pontuados em 30/09. Reprodução: `tools/treinar_producao_v2.py`, notebooks `18_validacao_v2` e `19_desafiante`, `pytest -q tests`.

## Rastreabilidade

Gerado em @@data@@ por `tools/gerar_model_card.py` a partir de @@n_chaves@@ chaves de `outputs/results.json` ({{@chaves}}). Lista completa em `docs/MODEL_CARD_chaves.json`.
