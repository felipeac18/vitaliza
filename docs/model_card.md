# Model card · risco de churn da Vitaliza (S10)

**Versão:** S10, 02/11/2026.
**Responsável:** trilha de tecnologia do grupo (Felipe Cordeiro).
**Fonte única dos números:** `outputs/results.json`. Todo número traz a chave entre parênteses. Os prefixos de seção (`backtest.`, `treino_final.`, `politica.`, `genai.`, `campanha.`, `torneio_risco.`, `extracao_torneio.`, `experimentos.`, `roi.`, `base.`) são os blocos desse arquivo.

> **Status:** notebooks 01–15 fechados. A única pendência é do Felipe: conferir 10 rótulos (seção 10, item 1, em `NOTAS_REVISAO_FELIPE.md`).

> **Score de produção (decisão 51).** É o LightGBM do backtest (cortes jan–mai/26, com texto e canal) mais o Platt de produção refeito no controle de 31/07, com horizonte de 60 dias (`treino_final.producao`). O "treino final" do plano (coorte de 31/07, sorteados, braço como covariável, 50 dias) virou exibição de robustez, porque ordena pior no mesmo controle e rótulo:
> - AUC de 0,627 contra 0,689;
> - diferença de −0,062 [−0,086; −0,039] (`treino_final.robustez.modelo_backtest.dif_auc_final_menos_backtest`, `treino_final.robustez.modelo_backtest.dif_auc_ic`).

---

## 1. Uso pretendido

- **O que faz.** Estima, para cada assinante com renovação ligada numa data de corte, a probabilidade de churn nos 2 meses-calendário seguintes. O churn é definido por público (seção 3).
- **Para que serve.** A probabilidade **ordena a fila** e entra **em nível** no ganho esperado da regra π, como hipótese [H] (decisão 42). As outras duas camadas da π:
  - o estrato da campanha decide **se** contatar e **com qual** oferta;
  - a persona decide **como falar**.
- **Quem usa.** O time de CRM, pela Carteira e pela Ficha do app Marimo (Space privado, decisão 32).
- **Fora do escopo**
  - Público R (renovação já desligada): é composição, não risco, e fica fora do modelo (`backtest.rotulo.R`).
  - Efeito causal: o modelo não diz quem **responde** à mensagem. Isso vem da campanha de 10/08 e dos experimentos (`experimentos`).
  - Preço, crédito ou qualquer decisão adversa ao cliente.
  - Gerar texto que cite o score.

## 2. Dados e cortes

| Item | Valor | Chave |
|---|---|---|
| Cortes de treino (convenção: "31/01" = 2026-02-01 00:00 BRT) | 31/01 a 31/05/2026 | `backtest.cortes_treino`, `backtest.convencao_corte` |
| Linhas de treino (cliente × corte, P1 + P2) | 60.326 | `backtest.n_treino` |
| Usuários distintos no treino | 16.298 | `backtest.n_usuarios_treino` |
| Validação (escolha de modelo, canal, texto e calibração) | treino jan–mar, validação no corte de 31/05 | `backtest.validacao.desenho` |
| Corte de teste fora do tempo | 31/07/2026 (janela 01/08–30/09) | `backtest.corte_teste`, `backtest.rotulo.janela` |
| Coorte de teste P1 + P2 | 11.688 | `backtest.n_coorte_teste_P1_P2` |
| Teste efetivo (só o braço controle da campanha) | 2.949 | `backtest.n_controle_teste` |
| Variáveis do modelo | 27 | `backtest.features_modelo` |
| Carteira pontuada em 30/09: P1 · P2 · R | 6.107 · 6.396 · 2.250 | `base.publico_P1`, `base.publico_P2`, `base.publico_R` |

- **Regra das variáveis.** Toda variável usa só dado anterior ao corte. Fusos em BRT (decisões 1 e 2).
- **Teste de leakage na CI.** Status, variáveis, texto e rótulo não mudam quando o dado posterior ao corte é apagado (`tests/test_leakage.py`).
- **Fora do modelo.**
  - O braço da campanha nunca é variável (`test_braco_da_campanha_nao_e_feature`).
  - Sexo, data de nascimento e data de cadastro não entram (`backtest.campos_estaticos`).

## 3. Rótulo por público

| Público | Rótulo na janela [corte, corte + 2 meses) | Chave | Taxa no teste (controle, IPW) |
|---|---|---|---|
| **P1** · mensal com renovação ligada | saiu (data_fim da assinatura vigente) | `backtest.rotulo.P1` | 13,5% (`backtest.taxa_base.P1.taxa_controle_ipw`) |
| **P2** · anual com renovação ligada | desligou a renovação **ou** saiu | `backtest.rotulo.P2` | 10,0% (`backtest.taxa_base.P2.taxa_controle_ipw`) |
| **R** · renovação desligada | fora do modelo | `backtest.rotulo.R` | — |

**Por que o rótulo do anual é "desligou ou saiu"**
- O anual só expira na renovação.
- Com o rótulo "saiu em 60 dias", 84% dos anuais teriam rótulo vazio por construção (`base.anual_rotulo_60d_vazio_pct`). A AUC sairia inflada.

**Modelo único com indicador de público.** A escolha veio da validação: um modelo com `publico_P2` deu AUC de 0,675, contra 0,672 com um modelo por público (`backtest.validacao.um_ou_por_publico`).

## 4. Desenho do backtest: IPW e os 254

**Problema.** A campanha de 10/08 sorteou quase toda a coorte de 31/07. Os tratados têm o desfecho alterado pela mensagem.

**Como o teste foi montado**
- **Só o controle.** O teste usa só o braço controle (2.949, `backtest.n_controle_teste`).
- **IPW.** Cada controle pesa 1 / P(controle | variáveis, público, canal), estimado entre os sorteados (`backtest.ipw.modelo_propensao`).
  - Peso médio: 3,95 (`backtest.ipw.peso_controle.mean`).
  - Diferença padronizada máxima entre controle e tratados: 0,040 sem peso e 0,010 com IPW (`backtest.ipw.smd_max_sem_peso`, `backtest.ipw.smd_max_ipw`).
- **Os 254.** São os que saíram entre 01 e 09/08, antes do sorteio (`backtest.os_254.n`: 200 R, 48 P1, 6 P2, em `backtest.os_254.por_publico`).
  - **Nunca** entram como controle (`test_os_254_nunca_sao_controle`).
  - Os 54 de P1/P2 têm todos rótulo 1 (`backtest.os_254.rotulo_1_P1_P2`).
  - Sem eles, a taxa da coorte cai 0,41 p.p. (`backtest.taxa_base.total.efeito_254_pp`).
- **Sensibilidade.**
  - Com os 254 somados ao controle, a AUC do LightGBM vai a 0,691 (`backtest.sensibilidade_254.lgbm.auc_controle_mais_254`).
  - A p̂ média deles é de 0,296 (`backtest.sensibilidade_254.lgbm.p_media_nos_254`): o modelo os teria posto no topo da fila.
- **Sem peso.** Tudo é reportado também sem peso (`backtest.teste.*.sem_peso`); as conclusões não mudam.

## 5. Métricas com IC (teste fora do tempo, IPW)

### 5.1 Sequência de modelos (total P1 + P2)

| Modelo | AUC [IC95%] | Brier [IC95%] | Lift no decil do topo | Chave |
|---|---|---|---|---|
| Logística | 0,634 [0,601; 0,668] | 0,101 [0,093; 0,108] | 2,33 | `backtest.teste.logistica.ipw.total` |
| Árvore | 0,648 [0,620; 0,677] | 0,100 [0,092; 0,107] | 1,99 | `backtest.teste.arvore.ipw.total` |
| Random Forest | 0,667 [0,636; 0,697] | 0,099 [0,092; 0,106] | 2,72 | `backtest.teste.rf.ipw.total` |
| **LightGBM (escolhido)** | **0,687 [0,656; 0,718]** | **0,098 [0,091; 0,105]** | **2,96** | `backtest.teste.lgbm.ipw.total`, `backtest.modelo_escolhido` |

- **LightGBM × logística:** +0,053 de AUC [0,032; 0,076] (`backtest.dif_auc_lgbm_menos_logistica_ipw`).
- **Resumo do LightGBM:**
  - PR-AUC de 0,265 (`backtest.teste.lgbm.ipw.total.pr_auc`);
  - o decil do topo captura 29,6% dos que saem (`backtest.teste.lgbm.ipw.total.captura_top10`);
  - sem peso, a AUC é de 0,688 (`backtest.teste.lgbm.sem_peso.total.auc`).

### 5.2 Por público (LightGBM, IPW)

| Público | n | AUC [IC95%] | PR-AUC | Lift no topo 10% | Chave |
|---|---|---|---|---|---|
| P1 | 1.371 | 0,693 [0,649; 0,737] | 0,298 | 3,11 | `backtest.teste.lgbm.ipw.P1` |
| P2 | 1.578 | 0,680 [0,641; 0,724] | 0,241 | 2,48 | `backtest.teste.lgbm.ipw.P2` |

### 5.3 Pontos de operação

Os pontos de operação seguem os tetos do enunciado. As contagens são de pessoas da população representada pelo IPW (`backtest.pontos_operacao.total.populacao`).

| Ponto | Limiar de p̂ | Precisão [IC95%] | Recall [IC95%] | VP · FP · FN | Chave |
|---|---|---|---|---|---|
| Top 300 (teto de CS) | 0,41 | 49% [38%; 61%] | 10,9% [8,3%; 13,3%] | 147 · 151 · 1.208 | `backtest.pontos_operacao.total.top_300_cs` |
| Top 1.500 (teto de WhatsApp) | 0,24 | 30% [26%; 36%] | 33,6% [28,9%; 38,5%] | 456 · 1.043 · 899 | `backtest.pontos_operacao.total.top_1500_whatsapp` |
| Top 10% | 0,27 | 34% [29%; 41%] | 29,6% [26,0%; 34,4%] | 401 · 761 · 954 | `backtest.pontos_operacao.total.decis.top_10pct` |
| Top 30% | 0,18 | 20% [18%; 23%] | 52,6% [47,4%; 57,4%] | 712 · 2.775 · 643 | `backtest.pontos_operacao.total.decis.top_30pct` |

- **Por público, no top 300**
  - P1: precisão de 44% [33%; 57%] e recall de 17,8% (`backtest.pontos_operacao.P1.top_300_cs`).
  - P2: precisão de 37% [27%; 49%] e recall de 17,8% (`backtest.pontos_operacao.P2.top_300_cs`).
- **Trade-off precisão × recall.**
  - Em canal escasso e caro, como CS e WhatsApp, vale a precisão: cada contato errado gasta capacidade.
  - Em canal de custo zero (push do desafio), vale o recall, limitado só pelo "não perturbe" do anual parado, que o estrato decide.
- **Precisão × recall em R$: onde o modelo paga** (`politica.onde_o_modelo_paga`, arena de 2.000 com IPW)

  | Contato | Lucro da π | Só estrato, sem modelo | Ganho do modelo sobre o estrato |
  |---|---|---|---|
  | 10% da base | R$ 11,1 mil | R$ 4,4 mil | R$ 6,6 mil |
  | 20% da base | R$ 17,5 mil | R$ 8,1 mil | R$ 9,5 mil |
  | Contato escasso (10,2%, teto de WhatsApp) | R$ 12,3 mil | R$ 3,9 mil | R$ 8,4 mil |
  | Pico da curva | R$ 40,0 mil | R$ 40,0 mil | R$ 19 |

  Chaves das linhas: `.10pct`, `.20pct`, `.escasso` e `.pico`.

  **Leitura**
  - No pico, quase todo elegível é contatado e o ganho vem do estrato.
  - O modelo paga quando o contato é escasso ou quando a fadiga encurta a fila (decisão 56). Com fadiga pessimista de R$ 2,00, o pico cai para 84% da base e R$ 24,4 mil (`politica.onde_o_modelo_paga.fadiga`).
  - **Ponto escolhido:** pico do lucro esperado (ganho marginal > 0, `politica.regra.corte`). Na carteira de 30/09, isso dá 11.633 contatados (`politica.carteira_30_09.resumo.contatados`).

## 6. Calibração

- **Na validação.** Ficou o Platt (`backtest.validacao.calibracao_escolhida`). A regra: isotônica só se reduzir o Brier em mais de 0,0005 (`backtest.validacao.regra_calibracao`).
- **No teste, com o Platt do treino, o modelo superestima o risco**
  - O viés de nível é de +3,8 p.p. no total (`backtest.calibracao_producao.antes.total.vies_pp`).
  - Por público: +5,2 p.p. no P1 e +2,5 p.p. no P2 (`backtest.calibracao_producao.antes.P1.vies_pp`, `backtest.calibracao_producao.antes.P2.vies_pp`).
  - ECE: 0,052 no P1 e 0,034 no P2 (`backtest.ece_teste_ipw.lgbm`).
- **Causa testada e descartada: sazonalidade do treino**
  - Os cortes de 2025 não reduzem o viés (`backtest.sensibilidade_sazonal.reduz_vies`): com o ano de 2025 no treino, o viés fica em +4,1 p.p. (`backtest.sensibilidade_sazonal.vies_total_pp.B_ano_2025`).
  - A leitura [H] é de deslocamento depois do reajuste de mar–mai (`backtest.sensibilidade_sazonal.recomendacao`).
- **Calibração de produção (decisão 41)**
  - Platt global refeito no controle da coorte de 31/07 com pesos IPW, avaliado fora da dobra (`backtest.calibracao_producao.nota`, `backtest.calibracao_producao.escolha`).
  - Viés total: 0,0 p.p. (`backtest.calibracao_producao.oof_global.total.vies_pp`).
  - Por público: +0,7 p.p. no P1 e −0,6 p.p. no P2 (`backtest.calibracao_producao.oof_global.P1.vies_pp`, `backtest.calibracao_producao.oof_global.P2.vies_pp`).
  - ECE: 0,019 (`backtest.calibracao_producao.oof_global.total.ece`).
  - A ordenação não muda: AUC de 0,686 (`backtest.calibracao_producao.oof_global.total.auc`).
- **Curva de calibração por decil:** `backtest.curva_calibracao`, com o gráfico no notebook 08.
- **Pontuação de 30/09.** Usa o Platt de produção com a = −1,021 e b = 0,321 (`treino_final.producao.coeficientes_platt`).
  - p̂ média: 14,4% no P1 e 9,3% no P2 (`treino_final.producao.p_medio_por_publico.producao_60d`).
- **Robustez: modelo do plano (50 dias)**
  - Platt no controle fora da dobra: viés de 0,0 p.p. no total, −1,6 p.p. no P1 e +1,4 p.p. no P2 (`treino_final.calibracao.controle_oof`).
  - Correlação de ordem com o score de produção em 30/09: 0,58 (`treino_final.producao.spearman_p_producao_vs_plano.total`).

## 7. Erros por plano e canal

Os números abaixo usam o LightGBM no teste com o Platt do treino, ou seja, **antes** da calibração de produção. "Calib." = p̂ média − taxa observada (`backtest.erros_plano_canal`).

| Público | Canal | n | Taxa obs. | p̂ média | Calib. (p.p.) | AUC |
|---|---|---|---|---|---|---|
| P1 | App Store | 520 | 10,4% | 16,8% | +6,4 | 0,666 |
| P1 | Google Play | 435 | 14,0% | 18,9% | +5,0 | 0,706 |
| P1 | Web cartão | 254 | 17,0% | 21,4% | +4,3 | 0,637 |
| P1 | Web Pix | 162 | 16,1% | 19,9% | +3,9 | 0,762 |
| P2 | App Store | 590 | 8,7% | 10,9% | +2,2 | 0,681 |
| P2 | Google Play | 544 | 9,7% | 13,4% | +3,7 | 0,691 |
| P2 | Web cartão | 309 | 12,9% | 14,1% | +1,2 | 0,648 |
| P2 | Web Pix | 135 | 10,5% | 12,7% | +2,2 | 0,658 |

**Leitura**
- O excesso de risco é maior nas lojas (App Store e Google Play) do mensal.
- A ordenação é pior no web cartão, nos dois públicos.
- Os grupos de Web Pix são pequenos (n de 135 a 162): os ICs são largos.

**Por persona** (`backtest.erros_persona`). O modelo superestima todas as personas. O maior excesso é em "Perdendo o ritmo": p̂ média de 21,7% contra 15,4% observados.

**Depois da calibração de produção.**
- O nível é corrigido por público: +0,7 p.p. no P1 e −0,6 p.p. no P2 (`backtest.calibracao_producao.oof_global`).
- O Platt é global e não muda a ordem dentro de cada canal: as AUCs da tabela continuam valendo.
- `results.json` não guarda a tabela por canal recalculada. Ela é refeita a cada coorte rotulada (seção 12).

## 8. Torneio de motores (decisões 31, 34 e 36)

**Arena.** 2.000 clientes do teste (`torneio_risco.arena_n`), com a mesma ficha tipada e ponderação IPW × amostra (`torneio_risco.ponderacao`). Os LLMs são **zero-shot**.

| Motor | AUC crua | Δ AUC vs LightGBM [IC95%] | Ganho empilhado [IC95%] | US$ por mil | Latência p50 (s) | R$ por ano (re-score diário) |
|---|---|---|---|---|---|---|
| **LightGBM** | **0,699** | — | — | 0 | local | 0 |
| Jev 1.14 (Decisions API) | 0,535 | −0,164 [−0,208; −0,122] | −0,010 [−0,021; −0,000] | 0,040 | 1,8 | 1.174 |
| GPT-6 Luna | 0,548 | −0,151 [−0,192; −0,113] | −0,003 [−0,010; 0,004] | 0,173 | 3,7 | 5.110 |
| Gemini 3.1 Flash Lite | 0,526 | −0,173 [−0,217; −0,130] | −0,001 [−0,008; 0,005] | 0,210 | 1,4 | 6.211 |
| Claude Haiku 5.5 | 0,562 | −0,137 [−0,175; −0,101] | −0,007 [−0,014; −0,001] | 0,187 | 2,1 | 5.532 |

Fonte: `torneio_risco.placar.<motor>`, com os campos `auc_cru`, `dif_auc_vs_lgbm`, `ic_dif_auc_vs_lgbm`, `ganho_empilhado`, `ic_ganho_empilhado`, `usd_por_mil`, `lat_p50_s` e `brl_por_ano_base_diario`.

**Veredito: nenhum LLM entra no score**
- Todos ficam bem abaixo do LightGBM.
- Empilhar não ganha nada.
- A probabilidade do Jev sai descalibrada: média de 0,41 contra 0,117 observados (`torneio_risco.placar.jev.p_media_cru`, `torneio_risco.taxa_observada_ipw`).
- O Jev fica com as decisões de texto (decisão 36): triagem, guardrails, tom e roteamento para revisão humana.

**Extração do onboarding** (50 rótulos, `extracao_torneio.n`)
- Linha inteira certa:
  - regex: 98% [90%; 99,7%];
  - GPT: 100% [93%; 100%];
  - Gemini: 90%;
  - Jev: 86%;
  - Haiku: 82%.
  - Fontes: `extracao_torneio.acerto.<motor>.linha_inteira`, `extracao_torneio.linha_inteira_ic_wilson`.
- McNemar pareado contra o melhor (`extracao_torneio.p_mcnemar_vs_melhor`):
  - regex, GPT e Gemini empatam;
  - Jev (p = 0,016) e Haiku (p = 0,004) perdem;
  - o Haiku tem 8% de falha de formato (`extracao_torneio.falha_formato.haiku`).
- **Vence o regex** (`extracao_torneio.vencedor`), que custa R$ 0 contra R$ 41 do GPT na base inteira de 63.929 respostas (`extracao_torneio.custo.gpt.brl_base_inteira`, `extracao_torneio.n_onboarding_base`).

**Lucro líquido da π por motor** (critério final da decisão 31, `politica.torneio_lucro.placar`, bootstrap B = 1.000). O custo de inferência já está descontado.
- **Com contato escasso** (10,2% da base, `politica.torneio_lucro.fracao_contato_escasso`):
  - LightGBM: R$ 12,3 mil [9,9; 15,5].
  - Jev: R$ 5,8 mil. GPT: R$ 5,0 mil. Gemini: R$ 4,6 mil. Haiku: R$ 5,2 mil.
  - As diferenças contra o LightGBM vão de −R$ 6,5 mil a −R$ 7,7 mil, com IC todo abaixo de zero (`.ic_dif_vs_lgbm_escasso`).
- **Sem teto:** todos empatam perto de R$ 40 mil. Só o custo de inferência separa os motores (−R$ 116 a −R$ 530 por mês, `.dif_vs_lgbm_sem_teto_brl`).
- **Decisão 36 confirmada em R$** (decisão 48).

## 9. Variáveis de texto (objetivo 5)

**Regra pré-registrada.** Entra se o IC do ganho de AUC na validação excluir zero.

| Variável | Fonte | Taxa de churn com · sem o sinal (treino + validação) | Prevalência no teste |
|---|---|---|---|
| Evento futuro com prazo + dias até o evento | onboarding, regex | 26,6% · 14,8% | 4,4% |
| Evento passado há até 90 dias | onboarding, regex | 28,8% · 15,0% | 2,2% |
| Lesão em posts nos 90 dias antes do corte | posts, regex do notebook 06 | 37,0% · 15,0% | 2,2% |

Fontes: `backtest.vars_texto.taxa_rotulo_treino_val`, `backtest.vars_texto.prevalencia_teste`, `backtest.vars_texto.fonte`.

- **Ganho de AUC na validação:** +0,016 [0,011; 0,022] (`backtest.vars_texto.dif_auc`, `backtest.vars_texto.dif_auc_ic`). Na logística, +0,012 (`backtest.vars_texto.dif_auc_logistica`). **Entram** (decisão 40).
- **SHAP médio:**
  - dias até o evento: 0,058;
  - evento futuro: 0,055;
  - lesão: 0,033;
  - evento passado: 0,027.
  - Fonte: `backtest.shap_global`. As 4 estão entre as 18 de maior peso, de 27.
- **Canal de cobrança:** mesma regra; ganho de +0,003 [0,0004; 0,005] (`backtest.canal.dif_auc`, `backtest.canal.dif_auc_ic`). Entra (decisão 39).
- **Posts de "intenção de sair":** **não** entram. Vêm depois do desligamento: 93% em `texto.posts_intencao_depois_desligar_pct`. São eco, não sinal.

## 10. Limitações

1. **Rótulo de IA nos 50 do onboarding (decisão 33)**
   - Os 50 rótulos de referência foram feitos por um subagente Opus, às cegas: sem regex, LLM ou estrato (`extracao_torneio.rotulo`, `extracao_torneio.rotulador_viu`).
   - A concordância de 100% entre as versões v2 e v3 (`extracao_torneio.concordancia_rotulo_v2_v3`) mostra estabilidade do rotulador, não acerto.
   - n = 50: o IC do regex vai de 90% a 99,7%.
   - **Pendência do Felipe:** conferir 10 dos 50 rótulos (item 1 de `NOTAS_REVISAO_FELIPE.md`).
2. **Campos estáticos (decisão 43)**
   - `relogio_conectado` é o cadastro atual: entra em todos os cortes, embora o relógio possa ter sido conectado depois.
   - `plano_atual` é o fallback do plano.
   - Fonte: `backtest.campos_estaticos`.
   - O risco de vazamento é baixo: o SHAP do relógio é 0,0015, o penúltimo da lista (`backtest.shap_global.x_relogio`).
3. **LLM zero-shot**
   - O torneio compara LLM **sem exemplos** contra ML treinado. Não vale como "LLM × ML" em geral.
   - Um braço few-shot fica para depois (decisão 36).
4. **O calendário domina o SHAP**
   - As duas variáveis de maior peso são de calendário: tempo de casa (0,288) e dias até a renovação (0,275) (`backtest.shap_global.x_tempo_casa_meses`, `backtest.shap_global.x_dias_ate_renovacao`).
   - Somadas, dão 0,56: quase o mesmo que as 13 variáveis de uso e engajamento juntas (treinos, minutos, sessões, posts, conexões e proporções), que somam 0,60 (soma dos valores de `backtest.shap_global`).
   - Consequência: parte do score diz **quando** a pessoa pode sair, não **por quê**.
   - Na Ficha, o top-3 SHAP pode trazer fatores que o CRM não move. O briefing da GenAI deve priorizar os fatores de comportamento.
5. **Janela de 60 dias (decisão 51)**
   - O score de produção usa o rótulo do backtest, 2 meses-calendário: para 30/09, a janela é 01/10 a 30/11 (`treino_final.producao.janela_rotulo`).
   - Os uplifts da campanha têm 51 dias (`campanha.janela_inicio`, `campanha.janela_fim`). A π combina um p de 60 dias com um efeito de 51 dias; a premissa φ cobre o quanto o efeito persiste.
   - O modelo de 50 dias do plano fica só como robustez.
   - **Heatmaps fora do modelo (decisão 52).** O ganho de AUC foi de +0,004 [−0,005; 0,013] (`treino_final.regra_heatmaps`), e a correlação com o volume de treino ao ar livre é 0,73 (`treino_final.heatmaps.spearman_intensidade.ar_livre_3m`). As variáveis ficam para o texto da mensagem.
6. **Teste pequeno e de uma coorte só**
   - Só o controle (2.949) sustenta o teste: os ICs de AUC por público têm ~0,09 de largura (`backtest.teste.lgbm.ipw.P1.auc_ic`).
   - Há um só corte fora do tempo; o segundo fold está na ordem de corte do plano.
7. **Deslocamento depois do reajuste [H]**
   - O viés de nível (seção 6) não vem da sazonalidade.
   - Se a relação entre variáveis e saída mudou depois de mar–mai, ela pode mudar de novo. Por isso o Platt é refeito a cada coorte.
8. **Heterogeneidade achada, não pré-registrada**
   - Estratos e tercis vieram da análise (`campanha.heterogeneidade_pre_registrada`).
   - As 9 interações por tercil têm menor p = 0,053 (`backtest.uplift_por_tercil.leitura.menor_p_Q`).
   - Os experimentos confirmam (`experimentos`, decisões 53, 60 e 61):
     - **E1 · cupom × desafio no P1.** Desenho 80/20: 1.009 × 4.373, MDE de 2,9 p.p. (`experimentos.e1.desenhos`). Objetivo primário: medir o resgate r com precisão de ±2,3 p.p. (`experimentos.gates.e1_resgate.meia_largura_ic95_no_clique_pp`). Break-even: 4,56 p.p. (`experimentos.e1.break_even.reducao_extra_necessaria`).
     - **E2 · WhatsApp no R.** 873 × 846, MDE de 3,5 p.p. (`experimentos.e2.desenhos`).
     - **E3 · ligação do CS** nos 300 R de maior valor. 155 × 145, MDE de 9,9 p.p. contra break-even de 15,0 p.p. (`experimentos.e3`). É teste de aprendizado.
     - **Holdout de 10%.** Com P1 e P2 somados, MDE de 2,5 p.p. e 96% de poder no efeito de agosto (`experimentos.holdout.desenhos`).
     - **Gate de valor esperado [H].** Estimativa ≥ break-even e IC80% unilateral > 0 (`experimentos.gates.regra`). No E1, o gate antigo exigia um efeito real de 7,4 p.p. para 80% de poder (`experimentos.gates.tabela`).

## 11. Riscos éticos e LGPD

- **Saúde só como variável.**
  - A lesão em posts entra no score, mas **nunca** aparece no texto ao cliente.
  - O texto também nunca menciona o score, "vimos que você desligou" ou "você paga e não usa" (plano, risco 5).
  - Os guardrails da GenAI reprovam a mensagem que fizer isso.
  - **Gerador: GPT-6 Luna (decisão 44).** Aprovação na 1ª tentativa de 95%, contra 65% do Haiku, em 20 clientes, com custo e latência menores (`genai.modelo.placar`).
  - **Guardrails determinísticos** em 100% das saídas (`genai.guardrails`):
    - 85,7% aprovadas com JSON válido na 1ª passada (`genai.guardrails.aprovacao_deterministica_json_valido`);
    - 100% depois de nova tentativa e fallback (`genai.guardrails.aprovacao_final_pos_fallback`);
    - a regra de saúde e lesão passou em 97,1%; as reprovadas foram refeitas ou trocadas por template antes de sair (`genai.guardrails.taxa_por_regra.proibido_saude_lesao`).
  - **Jev como verificador (decisão 45).** Limiar de 0,65; 22% ficaram abaixo e foram para revisão humana nesta amostra (`genai.guardrails.jev.abaixo_limiar`).
  - **Na carteira de 30/09 (decisões 64 e 66).**
    - Lote de 3.028 clientes e 6.056 mensagens, principal + alternativa (`genai.pregeracao.n_clientes`, `genai.pregeracao.n_mensagens`).
    - Mais 2.000 prévias em WhatsApp para P1/P2, só ilustrativas (decisão 66).
    - 19 em template (0,3%) (`genai.pregeracao.n_template`, `genai.pregeracao.taxa_template`).
    - 13,6% para revisão humana (`genai.pregeracao.revisar_humano`).
  - **20 contrafactuais.** A oferta nunca muda quando se troca persona, canal ou plano (`genai.contrafactuais.oferta_igual`).
  - **Juiz cego (Gemini, decisão 46).** Nota de 4,86 para as mensagens do LLM contra 3,90 dos templates; personalização de 4,80 contra 1,10 (`genai.juiz.notas`).
- **"Não perturbe" é também ética.**
  - Qualquer mensagem ao anual ligado parado elevou o desligamento em +22,0 p.p. [16,9; 27,0] (`campanha.anual_ligado_parado_qualquer`).
  - Contatar quem não quer ser lembrado destrói valor e confiança. A π deixa esse grupo quieto (decisão 28).
- **Dados pessoais**
  - Sexo e idade ficam fora do modelo (`backtest.campos_estaticos`).
  - As fichas enviadas aos LLMs do torneio são tipadas e **sem ids** (`src/vitaliza/torneio.py`, `ficha`).
  - Os dados brutos não estão no repositório. O Space fica privado até o professor autorizar (decisão 32).
  - O free tier do Gemini foi descartado porque usa os dados para treino (plano, seção 8).
- **Proxy de renda [H].**
  - O canal de cobrança (Pix × cartão × loja) pode carregar renda.
  - Ele entra porque explica falha de pagamento (`backtest.canal.decisao`), mas o erro por canal é monitorado (seção 7) e a oferta não varia por canal.
- **Cupom só opt-in.** Ninguém recebe desconto automático. O teste do cupom é aleatório e com guardrail de dano (`experimentos.e1.guardrails`).

## 12. Monitoramento

| O quê | Como | Gatilho | Fonte |
|---|---|---|---|
| Calibração por público | p̂ média × taxa observada no **holdout permanente**, que não recebe contato e dá rótulo limpo | \|viés\| > 2 p.p. em 2 leituras seguidas [H] → refazer o Platt | `experimentos.holdout`, decisão 41 |
| Ordenação | AUC no holdout a cada 2 meses | AUC abaixo do limite inferior do IC do teste (0,656) [H] → retreinar | `backtest.teste.lgbm.ipw.total.auc_ic` |
| Deriva das variáveis | PSI das 27 variáveis no corte de pontuação × treino | PSI > 0,2 [H] em variável do top-10 SHAP → revisão | `backtest.features_modelo`, `backtest.shap_global` |
| Erro por canal e persona | Tabela da seção 7 refeita a cada coorte | Excesso > 5 p.p. num grupo [H] | `backtest.erros_plano_canal` |
| Custo de API | `outputs/custos_api.jsonl`, uma linha por chamada | Teto por tarefa em `src/vitaliza/llm.py`; até 5 gerações ao vivo por sessão e US$ 0,50 por dia (plano, seção 4) | log JSONL |
| GenAI | Reprovação final e na 1ª tentativa por lote | Final > 1% pausa o lote; 1ª tentativa > 5% gera alerta (decisão 62) | `genai.guardrails` |
| Experimentos e holdout | Gate de valor esperado em E1–E3; holdout pausa se o churn do tratado superar o do holdout (IC95% unilateral > 0) em 2 ondas | Decisões 61 e 62 | `experimentos.gates`, `experimentos.holdout.guardrails` |
| Disponibilidade | O app tem fallback próprio: sem chave, entra em modo demo; se a API cai, usa as mensagens pré-geradas e depois o template. Vídeo de demo como garantia. O cron de `/health` do plano não está no repositório: a CI só tem `ci.yml` | Space dormindo → vídeo | `app/app.py`, `.github/workflows/` |

**Artefato de produção** (`treino_final.score_30_09`)
- Modelo: `outputs/cache/modelo_final.pkl` (`modelo_score` = "producao"), gerado em 02/11/2026. SHA-256: `034f6caa…0eec877`.
- Treino: 60.326 linhas (`treino_final.producao.n_treino`). Platt: 2.949 controles (`treino_final.producao.n_controle_platt`).
- Pontuação de 30/09: 14.753 clientes (`treino_final.score_30_09.n`).
- **Fator SHAP nº 1 mais frequente na carteira** (`treino_final.score_30_09.fator1_mais_frequente`):
  - tempo de casa: 4.864;
  - dias até a próxima cobrança: 3.453;
  - posts no feed: 1.482.
  - É a limitação 4 vista por cliente.

**ROI da política** (`roi`; inclui o E3 de ligação do CS)
- Valor de uma onda: R$ 31,3 mil no base, de −R$ 32,2 mil a R$ 152,4 mil entre os cenários (`roi.lucro_cenarios_brl`); custo do aprendizado (E1, E2, E3 e holdout) de R$ 11,1 mil no base.
- P(lucro > 0): > 99,9% no base (99,95%) e 97,6% no integrado (`roi.p_lucro_positivo`); payback de caixa em 4 meses no base (`roi.payback_meses`).
