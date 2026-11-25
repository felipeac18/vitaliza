# Model card · risco de churn da Vitaliza (S10)

**Autoria:** Grupo 12 (Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião) · MBA em IA e Dados · Inteli · Módulo 2.
**Versão:** S10, 09/11/2026 (com a deduplicação app × relógio, decisão 69, a revisão do Grupo 12 e a seção 9b de segmentos e risco, decisões 78 a 82).
**Responsável:** trilha de tecnologia do Grupo 12 (Felipe Cordeiro).
**Fonte única dos números:** `outputs/results.json`. Todo número traz a chave entre parênteses. Os prefixos de seção (`backtest.`, `treino_final.`, `politica.`, `genai.`, `campanha.`, `torneio_risco.`, `extracao_torneio.`, `experimentos.`, `roi.`, `base.`, `segmentos.`, `plano_s10.`) são os blocos desse arquivo.

> **Status:** notebooks 01–15 fechados e re-rodados com a dedup (09 e 13 não: decisão 71). A única pendência é do Felipe: conferir 10 rótulos (seção 10, item 1, em `NOTAS_REVISAO_FELIPE.md`).

> **Score de produção (decisão 51).** É o LightGBM do backtest (cortes jan–mai/26, com texto e canal) mais o Platt de produção refeito no controle de 31/07, com horizonte de 60 dias (`treino_final.producao`). O "treino final" do plano (coorte de 31/07, sorteados, braço como covariável, 50 dias) virou exibição de robustez, porque ordena pior no mesmo controle e rótulo:
> - AUC de 0,625 contra 0,690;
> - diferença de −0,066 [−0,089; −0,042] (`treino_final.robustez.modelo_backtest.dif_auc_final_menos_backtest`, `treino_final.robustez.modelo_backtest.dif_auc_ic`).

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
- **Qualidade: deduplicação app × relógio (decisão 69).** O mesmo treino aparecia duas vezes, gravado no app e importado do relógio: mesmo usuário, tipo e duração, início a até 5 minutos, com o Garmin já em BRT. Fica o registro do relógio e sai a cópia do app: 9.383 linhas de 1.254.475 (5.199 Garmin, 4.184 Apple Health; 4.942 contas). A contagem é a mesma com janela de 2 ou 5 minutos (`qualidade.dedup_atividades`).
  - Os pares caem no mesmo dia: dias ativos não mudam; treinos e minutos caem ~3,7% em ~13% dos assinantes.
  - Efeito no modelo: AUC de 0,689 no teste e onda de R$ 31,3 mil no base, quase iguais aos de antes (`backtest.teste.lgbm.ipw.total.auc`, `roi.lucro_cenarios_brl.base`). Todo número deste card é do `results.json` depois da dedup.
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

**Modelo único com indicador de público.** A escolha veio da validação: um modelo com `publico_P2` deu AUC de 0,674, contra 0,672 com um modelo por público (`backtest.validacao.um_ou_por_publico`).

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
  - Com os 254 somados ao controle, a AUC do LightGBM vai a 0,692 (`backtest.sensibilidade_254.lgbm.auc_controle_mais_254`).
  - A p̂ média deles é de 0,296 (`backtest.sensibilidade_254.lgbm.p_media_nos_254`): o modelo os teria posto no topo da fila.
- **Sem peso.** Tudo é reportado também sem peso (`backtest.teste.*.sem_peso`); as conclusões não mudam.

## 5. Métricas com IC (teste fora do tempo, IPW)

### 5.1 Sequência de modelos (total P1 + P2)

| Modelo | AUC [IC95%] | Brier [IC95%] | Lift no decil do topo | Chave |
|---|---|---|---|---|
| Logística | 0,634 [0,601; 0,667] | 0,101 [0,093; 0,108] | 2,33 | `backtest.teste.logistica.ipw.total` |
| Árvore | 0,647 [0,618; 0,677] | 0,100 [0,092; 0,107] | 1,99 | `backtest.teste.arvore.ipw.total` |
| Random Forest | 0,668 [0,638; 0,697] | 0,099 [0,092; 0,106] | 2,71 | `backtest.teste.rf.ipw.total` |
| **LightGBM (escolhido)** | **0,688 [0,658; 0,720]** | **0,098 [0,090; 0,104]** | **3,02** | `backtest.teste.lgbm.ipw.total`, `backtest.modelo_escolhido` |

- **LightGBM × logística:** +0,055 de AUC [0,033; 0,077] (`backtest.dif_auc_lgbm_menos_logistica_ipw`).
- **Resumo do LightGBM:**
  - PR-AUC de 0,265 (`backtest.teste.lgbm.ipw.total.pr_auc`);
  - o decil do topo captura 30,1% dos que saem (`backtest.teste.lgbm.ipw.total.captura_top10`);
  - sem peso, a AUC é de 0,689 (`backtest.teste.lgbm.sem_peso.total.auc`).

### 5.2 Por público (LightGBM, IPW)

| Público | n | AUC [IC95%] | PR-AUC | Lift no topo 10% | Chave |
|---|---|---|---|---|---|
| P1 | 1.371 | 0,695 [0,652; 0,739] | 0,296 | 3,05 | `backtest.teste.lgbm.ipw.P1` |
| P2 | 1.578 | 0,681 [0,641; 0,725] | 0,239 | 2,53 | `backtest.teste.lgbm.ipw.P2` |

### 5.3 Pontos de operação

Os pontos de operação seguem os tetos do enunciado. As contagens são de pessoas da população representada pelo IPW (`backtest.pontos_operacao.total.populacao`).

| Ponto | Limiar de p̂ | Precisão [IC95%] | Recall [IC95%] | VP · FP · FN | Chave |
|---|---|---|---|---|---|
| Top 300 (teto de CS) | 0,41 | 50% [37%; 60%] | 10,9% [8,2%; 13,3%] | 147 · 150 · 1.207 | `backtest.pontos_operacao.total.top_300_cs` |
| Top 1.500 (teto de WhatsApp) | 0,24 | 30% [26%; 35%] | 33,3% [29,0%; 38,2%] | 452 · 1.044 · 903 | `backtest.pontos_operacao.total.top_1500_whatsapp` |
| Top 10% | 0,26 | 35% [29%; 41%] | 30,1% [26,0%; 34,4%] | 408 · 753 · 947 | `backtest.pontos_operacao.total.decis.top_10pct` |
| Top 30% | 0,18 | 20% [17%; 23%] | 51,7% [46,8%; 57,0%] | 701 · 2.785 · 654 | `backtest.pontos_operacao.total.decis.top_30pct` |

- **Por público, no top 300**
  - P1: precisão de 46% [33%; 57%] e recall de 18,4% (`backtest.pontos_operacao.P1.top_300_cs`).
  - P2: precisão de 38% [27%; 49%] e recall de 18,3% (`backtest.pontos_operacao.P2.top_300_cs`).
- **Trade-off precisão × recall.**
  - Em canal escasso e caro, como CS e WhatsApp, vale a precisão: cada contato errado gasta capacidade.
  - Em canal de custo zero (push do desafio), vale o recall, limitado só pelo "não perturbe" do anual parado, que o estrato decide.
- **Precisão × recall em R$: onde o modelo paga** (`politica.onde_o_modelo_paga`, arena de 2.000 com IPW)

  | Contato | Lucro da π | Só estrato, sem modelo | Ganho do modelo sobre o estrato |
  |---|---|---|---|
  | 10% da base | R$ 11,5 mil | R$ 4,4 mil | R$ 7,0 mil |
  | 20% da base | R$ 17,7 mil | R$ 8,1 mil | R$ 9,6 mil |
  | Contato escasso (10,2%, teto de WhatsApp) | R$ 12,7 mil | R$ 3,9 mil | R$ 8,8 mil |
  | Pico da curva | R$ 40,0 mil | R$ 40,0 mil | R$ 21 |

  Chaves das linhas: `.10pct`, `.20pct`, `.escasso` e `.pico`.

  **Leitura**
  - No pico, quase todo elegível é contatado e o ganho vem do estrato.
  - O modelo paga quando o contato é escasso ou quando a fadiga encurta a fila (decisão 56). Com fadiga pessimista de R$ 2,00, o pico cai para 85% da base e R$ 24,4 mil (`politica.onde_o_modelo_paga.fadiga`).
  - **Ponto escolhido:** pico do lucro esperado (ganho marginal > 0, `politica.regra.corte`). Na carteira de 30/09, isso dá 11.634 contatados (`politica.carteira_30_09.resumo.contatados`).

### 5.4 Matriz de confusão e trade-off precisão × recall em R$

Fonte: `politica.trade_off_fila` (notebook 12, seção (e)), na mesma arena e com o mesmo score dos pontos de operação (as contagens batem com `backtest.pontos_operacao`, conferido em `.conferencia_08`). Fila única P1 + P2 pelo p̂; pessoas da população representada pelo IPW. Figura: `outputs/figures/12_precisao_recall.svg`.

- **Falso positivo** (contatado que ficaria): custa o canal mais a fadiga [H].
- **Falso negativo** (sai sem contato): perde o LTV de 12 meses (valor de reter); a parte que a política poderia capturar é uplift × LTV.
- **Verdadeiro positivo:** vale, em média, uplift relativo do estrato × LTV, R$ 28,59 na fila de 1.500 (`.pontos.1500.valor_medio_vp_brl`) [H].
- **Precisão mínima** para o canal pagar = custo por contato ÷ valor médio de um VP.

| Fila · canal | VP · FP · FN · VN | Precisão · recall | Custo por contato | Precisão mínima | Custo dos FP | LTV dos FN | Lucro esperado |
|---|---|---|---|---|---|---|---|
| Top 300 · ligação do CS | 147 · 150 · 1.207 · 10.129 | 50% · 11% | R$ 18,50 | 65,7% | R$ 2.779 | R$ 143.308 | −R$ 1.574 |
| Top 1.500 · WhatsApp | 452 · 1.044 · 903 · 9.235 | 30% · 33% | R$ 0,90 | 3,1% | R$ 940 | R$ 105.861 | R$ 7.288 |
| Top 3.000 · e-mail + push | 635 · 2.363 · 720 · 7.916 | 21% · 47% | R$ 0,51 | 1,7% | R$ 1.205 | R$ 82.844 | R$ 10.504 |
| **Escolhido:** e-mail + push até o pico (88% da coorte) | 1.317 · 8.920 · 38 · 1.359 | 13% · 97% | R$ 0,51 | 1,5% | R$ 4.549 | R$ 3.841 | R$ 28.902 |

Chaves: `politica.trade_off_fila.pontos.<300|1500|3000>` (`vp`, `fp`, `fn`, `vn`, `precisao`, `recall`, `ltv_fn_brl`, `por_canal.<canal>.custo_fp_brl`, `.precisao_break_even`, `.lucro_brl`) e `politica.trade_off_fila.escolhido`.

**Por que este ponto de operação**
- No e-mail com push, um erro custa R$ 0,51 e um acerto vale ~R$ 29: a precisão mínima é 1,8%. Vale ir fundo na fila e privilegiar o **recall**: no pico, 97% de quem sai é contatado, com precisão de 13%.
- Na ligação do CS, cada erro custa R$ 18,50: a precisão mínima é 66%, e os 300 primeiros acertam 50%. A fila de 300 perde R$ 1.574; por isso o CS sai do P1 e do P2 e vira teste no R (E3).
- O WhatsApp pagaria na fila de 1.500 (precisão mínima de 3,1%), mas o e-mail com push rende mais nas mesmas pessoas (R$ 7.872 contra R$ 7.288) e o efeito do WhatsApp no P1/P2 nunca foi medido. Ele fica com o R, como teste E2.
- Os 903 que saem fora da fila de 1.500 levam R$ 105.861 de LTV: é o custo do falso negativo que empurra a política para a fila longa e barata.
- A conta usa a mesma premissa de valor da π (p em nível, φ, k, fadiga): é hipótese [H], e os experimentos e o holdout a confirmam ou não.

## 6. Calibração

- **Na validação.** Ficou o Platt (`backtest.validacao.calibracao_escolhida`). A regra: isotônica só se reduzir o Brier em mais de 0,0005 (`backtest.validacao.regra_calibracao`).
- **No teste, com o Platt do treino, o modelo superestima o risco**
  - O viés de nível é de +3,8 p.p. no total (`backtest.calibracao_producao.antes.total.vies_pp`).
  - Por público: +5,2 p.p. no P1 e +2,5 p.p. no P2 (`backtest.calibracao_producao.antes.P1.vies_pp`, `backtest.calibracao_producao.antes.P2.vies_pp`).
  - ECE: 0,052 no P1 e 0,026 no P2 (`backtest.ece_teste_ipw.lgbm`).
- **Causa testada e descartada: sazonalidade do treino**
  - Os cortes de 2025 não reduzem o viés (`backtest.sensibilidade_sazonal.reduz_vies`): com o ano de 2025 no treino, o viés fica em +4,1 p.p. (`backtest.sensibilidade_sazonal.vies_total_pp.B_ano_2025`).
  - A leitura [H] é de deslocamento depois do reajuste de mar–mai (`backtest.sensibilidade_sazonal.recomendacao`).
- **Calibração de produção (decisão 41)**
  - Platt global refeito no controle da coorte de 31/07 com pesos IPW, avaliado fora da dobra (`backtest.calibracao_producao.nota`, `backtest.calibracao_producao.escolha`).
  - Viés total: 0,0 p.p. (`backtest.calibracao_producao.oof_global.total.vies_pp`).
  - Por público: +0,7 p.p. no P1 e −0,6 p.p. no P2 (`backtest.calibracao_producao.oof_global.P1.vies_pp`, `backtest.calibracao_producao.oof_global.P2.vies_pp`).
  - ECE: 0,021 (`backtest.calibracao_producao.oof_global.total.ece`).
  - A ordenação não muda: AUC de 0,688 (`backtest.calibracao_producao.oof_global.total.auc`).
- **Curva de calibração por decil:** `backtest.curva_calibracao`, com o gráfico no notebook 08.
- **Pontuação de 30/09.** Usa o Platt de produção com a = −1,051 e b = 0,273 (`treino_final.producao.coeficientes_platt`).
  - p̂ média: 14,4% no P1 e 9,3% no P2 (`treino_final.producao.p_medio_por_publico.producao_60d`).
- **Robustez: modelo do plano (50 dias)**
  - Platt no controle fora da dobra: viés de 0,0 p.p. no total, −1,7 p.p. no P1 e +1,5 p.p. no P2 (`treino_final.calibracao.controle_oof`).
  - Correlação de ordem com o score de produção em 30/09: 0,60 (`treino_final.producao.spearman_p_producao_vs_plano.total`).

## 7. Erros por plano e canal

Os números abaixo usam o LightGBM no teste com o Platt do treino, ou seja, **antes** da calibração de produção. "Calib." = p̂ média − taxa observada (`backtest.erros_plano_canal`).

| Público | Canal | n | Taxa obs. | p̂ média | Calib. (p.p.) | AUC |
|---|---|---|---|---|---|---|
| P1 | App Store | 520 | 10,4% | 16,8% | +6,3 | 0,670 |
| P1 | Google Play | 435 | 14,0% | 18,9% | +5,0 | 0,704 |
| P1 | Web cartão | 254 | 17,0% | 21,4% | +4,3 | 0,645 |
| P1 | Web Pix | 162 | 16,1% | 19,9% | +3,8 | 0,755 |
| P2 | App Store | 590 | 8,7% | 11,0% | +2,3 | 0,681 |
| P2 | Google Play | 544 | 9,7% | 13,3% | +3,6 | 0,695 |
| P2 | Web cartão | 309 | 12,9% | 14,1% | +1,2 | 0,648 |
| P2 | Web Pix | 135 | 10,5% | 12,7% | +2,1 | 0,666 |

**Leitura**
- O excesso de risco é maior nas lojas (App Store e Google Play) do mensal.
- A ordenação é pior no web cartão, nos dois públicos.
- Os grupos de Web Pix são pequenos (n de 135 a 162): os ICs são largos.

**Por persona** (`backtest.erros_persona`). O modelo superestima todas as personas. O maior excesso é em "Perdendo o ritmo": p̂ média de 21,6% contra 15,4% observados.

**Depois da calibração de produção.**
- O nível é corrigido por público: +0,7 p.p. no P1 e −0,6 p.p. no P2 (`backtest.calibracao_producao.oof_global`).
- O Platt é global e não muda a ordem dentro de cada canal: as AUCs da tabela continuam valendo.
- `results.json` não guarda a tabela por canal recalculada. Ela é refeita a cada coorte rotulada (seção 12).

## 8. Torneio de motores (decisões 31, 34 e 36)

**Arena.** 2.000 clientes do teste (`torneio_risco.arena_n`), com a mesma ficha tipada e ponderação IPW × amostra (`torneio_risco.ponderacao`). Os LLMs são **zero-shot**.

| Motor | AUC crua | Δ AUC vs LightGBM [IC95%] | Ganho empilhado [IC95%] | US$ por mil | Latência p50 (s) | R$ por ano (re-score diário) |
|---|---|---|---|---|---|---|
| **LightGBM** | **0,700** | — | — | 0 | local | 0 |
| Jev 1.14 (Decisions API) | 0,535 | −0,165 [−0,209; −0,123] | −0,010 [−0,021; −0,000] | 0,040 | 1,8 | 1.174 |
| GPT-6 Luna | 0,548 | −0,152 [−0,194; −0,115] | −0,003 [−0,010; 0,004] | 0,173 | 3,7 | 5.110 |
| Gemini 3.1 Flash Lite | 0,526 | −0,174 [−0,219; −0,131] | −0,001 [−0,008; 0,005] | 0,210 | 1,4 | 6.211 |
| Claude Haiku 5.5 | 0,562 | −0,138 [−0,175; −0,102] | −0,007 [−0,014; −0,001] | 0,187 | 2,1 | 5.532 |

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
  - LightGBM: R$ 12,7 mil [9,9; 15,4].
  - Jev: R$ 5,8 mil. GPT: R$ 5,0 mil. Gemini: R$ 4,6 mil. Haiku: R$ 5,2 mil.
  - As diferenças contra o LightGBM vão de −R$ 6,9 mil a −R$ 8,1 mil, com IC todo abaixo de zero (`.ic_dif_vs_lgbm_escasso`).
- **Sem teto:** todos empatam perto de R$ 40 mil. Só o custo de inferência separa os motores (−R$ 114 a −R$ 528 por mês, `.dif_vs_lgbm_sem_teto_brl`).
- **Decisão 36 confirmada em R$** (decisão 48).

## 9. Variáveis de texto (objetivo 5)

**Regra pré-registrada.** Entra se o IC do ganho de AUC na validação excluir zero.

| Variável | Fonte | Taxa de churn com · sem o sinal (treino + validação) | Prevalência no teste |
|---|---|---|---|
| Evento futuro com prazo + dias até o evento | onboarding, regex | 26,6% · 14,8% | 4,4% |
| Evento passado há até 90 dias | onboarding, regex | 28,8% · 15,0% | 2,2% |
| Lesão em posts nos 90 dias antes do corte | posts, regex do notebook 06 | 37,0% · 15,0% | 2,2% |

Fontes: `backtest.vars_texto.taxa_rotulo_treino_val`, `backtest.vars_texto.prevalencia_teste`, `backtest.vars_texto.fonte`.

- **Ganho de AUC na validação:** +0,014 [0,009; 0,020] (`backtest.vars_texto.dif_auc`, `backtest.vars_texto.dif_auc_ic`). Na logística, +0,012 (`backtest.vars_texto.dif_auc_logistica`). **Entram** (decisão 40).
- **SHAP médio:**
  - dias até o evento: 0,056;
  - evento futuro: 0,054;
  - lesão: 0,033;
  - evento passado: 0,027.
  - Fonte: `backtest.shap_global`. As 4 estão entre as 16 de maior peso, de 27.
- **Canal de cobrança:** mesma regra; ganho de +0,004 [0,002; 0,006] (`backtest.canal.dif_auc`, `backtest.canal.dif_auc_ic`). Entra (decisão 39).
- **Posts de "intenção de sair":** **não** entram. Vêm depois do desligamento: 93% em `texto.posts_intencao_depois_desligar_pct`. São eco, não sinal.

## 9b. Segmentos e risco (segmentação v3 e tempo de casa, decisões 78 a 84)

**Por que existe.** No feedback da aula de 09/11, o professor apontou que persona e segmentação de risco deveriam ser parecidas. A v3 mantém as 4 personas como nível 1 e abre "Rotina firme" por modalidade principal e a corrida por tipo de corredor: 11 segmentos, os mesmos no Report da S5, no Plano, no app e aqui. O segmento **não entra no score**: é camada de leitura (onde o risco mora) e de mensagem (gancho e tom).

**Como o score se distribui por segmento** (carteira de 30/09; churn observado em 60 dias nos cortes de jan a mai/26)

| Segmento | n | Faixa | p̂ médio P1 | p̂ médio P2 | p̂ ÷ público | No terço de maior p̂ | Churn observado P1 | Churn observado P2 |
|---|---|---|---|---|---|---|---|---|
| Corredor de prova | 354 | alto | 26,5% | 17,1% | 1,84 | 59% | 37,2% | 23,9% |
| Corredor de longa distância | 532 | alto | 15,2% | 11,8% | 1,17 | 50% | 24,7% | 15,3% |
| Corredor de 10 km | 2.106 | médio | 15,0% | 10,4% | 1,08 | 44% | 20,5% | 14,3% |
| Corredor de 5 km | 911 | médio | 14,5% | 9,5% | 1,01 | 40% | 17,9% | 12,9% |
| Ciclista | 1.048 | alto | 15,8% | 11,3% | 1,15 | 49% | 18,6% | 15,5% |
| Caminhante | 1.252 | médio | 15,3% | 9,9% | 1,06 | 41% | 16,2% | 11,3% |
| Força | 458 | baixo | 12,3% | 7,6% | 0,84 | 18% | 16,2% | 10,5% |
| Estúdio | 4.144 | baixo | 11,7% | 7,3% | 0,80 | 16% | 16,0% | 9,9% |
| Treina em companhia | 777 | baixo | 11,4% | 7,4% | 0,79 | 22% | 14,7% | 8,5% |
| Perdendo o ritmo | 863 | alto | 30,7% | 12,1% | 1,67 | 61% | 38,4% | 14,6% |
| Em pausa | 2.308 | médio | 18,4% | 8,9% | 0,99 | 38% | 19,9% | 10,9% |

Fontes: `segmentos.lista[]` (`n`, `faixa`, `p_P1`, `p_P2`, `lift`, `mapa_faixa.alto`, `churn_hist_P1.taxa`, `churn_hist_P2.taxa`). Faixa: alto se p̂ do segmento ÷ p̂ do público ≥ 1,15, baixo se ≤ 0,90 (`segmentos.regras`).

- **Variação do score explicada pelos grupos (η²):** no mensal, 9,7% com as 4 personas e 17,9% com os 11 segmentos; no anual, 1,0% e 8,5% (`segmentos.alinhamento.eta2_score`).
- **Previsto × observado por segmento:** correlação de postos de 0,95 nos 22 pares segmento × público (0,84 no P1 e 0,95 no P2; `segmentos.previsto_x_observado_spearman`). O segmento não é independente do churn: χ² com p < 0,001 e V de Cramér de 0,12 no P1 e 0,09 no P2 (`segmentos.independencia`), associação fraca.
- **Concentração:** os 4 segmentos de faixa alta são 18,1% de P1 + P2, 28,6% do terço de maior risco e 24,6% do valor em risco (`segmentos.alinhamento.concentracao`); na fila única por p̂, são 58% dos 300 primeiros e 37% dos 1.500 (`plano_s10.segmentos.topo_fila`).
- **O score ordena dentro do segmento:** o terço de maior p̂ rende 4,8 vezes o ganho por contato do terço de menor p̂ (mediana entre segmentos e públicos; `plano_s10.segmentos.razao_terco_mediana`).

**Segundo eixo: a fase de tempo de casa (decisão 84).** O segmento diz o que a pessoa faz; a fase diz há quanto tempo ela é assinante (tempo da assinatura vigente no corte: até 6 meses, de 6 a 24 meses, 24 meses ou mais). O tempo de casa **já é variável do score**, a de maior peso (SHAP médio de 0,283, `backtest.shap_global.x_tempo_casa_meses`); por isso a regra π não muda. A fase é camada de leitura, de prioridade dentro do segmento e de tom.

| Fase | n em 30/09 | % da base | % do valor em risco | p̂ médio P1 | p̂ médio P2 | Churn observado P1 | Churn observado P2 | Dos 300 primeiros da fila |
|---|---|---|---|---|---|---|---|---|
| Chegando (até 6 meses) | 5.138 | 35% | 49% | 17,7% | 11,0% | 22,1% | 14,8% | 77% |
| Firmando (6 a 24 meses) | 7.681 | 52% | 45% | 12,7% | 9,9% | 16,2% | 12,5% | 23% |
| Veterano (2 anos ou mais) | 1.934 | 13% | 6% | 6,8% | 4,6% | 9,4% | 6,4% | 1% |

Fontes: `segmentos.tempo_de_casa.hoje_0930`, `segmentos.tempo_de_casa.fase_publico` (cortes de jan a mai/26), `plano_s10.segmentos.fases.por_fase.*.pct_top_300`.

- **Quem chega sai mais:** 2,4 vezes a taxa do veterano no mensal e 2,3 no anual (`segmentos.tempo_de_casa.razao_chegando_veterano`).
- **Os dois eixos somam:** a variação do score explicada vai de 17,9% (segmento) para 31,3% (segmento × fase) no mensal, e de 8,5% para 20,1% no anual; a fase sozinha explica 13,7% e 10,4% (`segmentos.tempo_de_casa.eta2_score`).
- **Como modelo ingênuo:** AUC de 0,582 [0,553; 0,615] só com a fase, 0,566 só com o segmento e 0,600 [0,569; 0,634] com a tabela segmento × fase, contra 0,688 do LightGBM (`segmentos.tempo_de_casa.auc_oot`). Os ICs dos ingênuos se sobrepõem.
- **O segmento continua separando o risco dentro da fase** entre quem está chegando (correlação de postos de 0,99 com o ranking geral no P1, 11 segmentos com leitura), menos entre veteranos (0,33, 8 segmentos; `segmentos.tempo_de_casa.ranking_dentro_da_fase`).
- **Cuidado com o Corredor de prova:** 95% dele está na fase Chegando. Comparado na mesma fase, ainda sai mais: 38,1% contra 23,8% dos demais corredores chegando no mensal (`segmentos.tempo_de_casa.corredor_de_prova`).
- **Intervenção por fase [H]:** gancho de formação de hábito e primeira meta para quem chega; reconhecimento e novidade, com menos contatos, para o veterano (`mensagens.BRIEFING_FASE`). É hipótese: o E1 é lido por fase, com MDE de 4,7, 4,0 e 5,3 p.p. (`plano_s10.segmentos.fases.por_fase.*.e1_mde_pp`).
- **No prompt:** `contexto_modelo` leva `fase_tempo_de_casa` e `orientacao_da_fase` na geração ao vivo, como contexto; o guardrail barra a fase usada como rótulo, e citar o tempo de casa ("14 meses de Vitaliza") segue permitido.
- **Limitações da fase:** Tempo de casa é o da assinatura vigente: quem saiu e voltou recomeça a contagem. O corredor de prova é quase todo de assinantes chegando (o objetivo com data vem do cadastro): parte do seu risco é risco de recém-chegado. Células segmento × fase com menos de 100 pessoas ficam sem leitura.

**A tabela de segmentos como modelo ingênuo** (mesmo teste fora do tempo: controle de 31/07, IPW)

| Modelo | AUC [IC95%] | Parte do ganho do LightGBM sobre 0,5 |
|---|---|---|
| Só o público (plano) | 0,541 [0,513; 0,571] | 22% |
| 4 personas (v2) | 0,549 [0,518; 0,581] | 26% |
| 11 segmentos (v3) | 0,566 [0,535; 0,601] | 35% |
| LightGBM calibrado | 0,688 [0,657; 0,720] | 100% |

Fonte: `segmentos.alinhamento.auc_oot`. Leitura: a taxa histórica do segmento ordena melhor que a persona, mas fica longe do modelo; os ICs dos três modelos ingênuos se sobrepõem, então a diferença entre eles é sinal, não prova. O segmento explica e orienta a conversa; a fila continua sendo ordenada pelo score.

**Variáveis de esporte testadas e deixadas fora do score (decisão 81).** Mesma regra pré-registrada da seção 9. Com modalidade principal, longão e km por semana (`segmentos.esporte_no_modelo.variaveis`), a AUC na validação vai de 0,674 para 0,673: diferença de −0,001 [−0,004; 0,002], n = 11.965 (`segmentos.esporte_no_modelo`). O IC inclui zero: **não entram**. O modelo já captura o esporte por "% de treinos ao ar livre" e pelo objetivo com data.

**Uso na GenAI (decisão 82).** `mensagens.contexto_modelo` leva `segmento_v3` e `gancho_do_segmento` ao prompt da geração ao vivo, como contexto que nunca pode ser citado; o guardrail `jargao_dados` barra os nomes de segmento. As 6.056 mensagens pré-geradas não foram refeitas (zero chamadas de API nesta máquina): usam o tom da persona do nível 1, que não mudou, e a chave do cache é a mesma (`tests/test_segmentos.py`).

**Limitações dos segmentos**

- Modalidade principal não é modalidade única: ela concentra cerca de 60% dos treinos da pessoa.
- O objetivo com data vem de regex sobre o onboarding; não distingue prova de corrida de outro compromisso.
- Cortes de 8 e 16 km são escolha de leitura (5 km, 10 km, longa); a árvore de decisão sugere corte próximo de 11 km.
- Churn por segmento é descritivo: aponta onde o risco mora, não a causa. Os drivers levam a marca [H].
- A resposta à campanha por modalidade é exploratória e fica para o experimento E1 confirmar.
- O ranking de churn por segmento varia entre cortes: correlação de postos de 0,65 no P1 (`segmentos.estabilidade_ranking_P1_spearman`).
- A leitura do E1 por segmento não tem poder numa onda só: o menor efeito detectável vai de 4,3 a 19,4 p.p. (`plano_s10.segmentos.por_id.*.P1.e1_mde_pp`, taxa-base × lift [H]). A decisão sai do E1 inteiro.
- "Perdendo o ritmo" no anual ativo teve sinal contrário ao desafio em agosto, com n < 100 por braço (`segmentos.campanha_modalidade`, sem leitura). A regra π segue o estrato e contata esse grupo; o holdout o lê primeiro.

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
   - O risco de vazamento é baixo: o SHAP do relógio é 0,0012, o 25º de 27 (`backtest.shap_global.x_relogio`).
3. **LLM zero-shot**
   - O torneio compara LLM **sem exemplos** contra ML treinado. Não vale como "LLM × ML" em geral.
   - Um braço few-shot fica para depois (decisão 36).
4. **O calendário domina o SHAP**
   - As duas variáveis de maior peso são de calendário: tempo de casa (0,283) e dias até a renovação (0,269) (`backtest.shap_global.x_tempo_casa_meses`, `backtest.shap_global.x_dias_ate_renovacao`).
   - Somadas, dão 0,55: quase o mesmo que as 13 variáveis de uso e engajamento juntas (treinos, minutos, sessões, posts, conexões e proporções), que somam 0,59 (soma dos valores de `backtest.shap_global`).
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
8. **Mensagens pré-geradas antes da dedup (decisões 71 e 74)**
   - As 6.056 mensagens do lote de 30/09 foram geradas antes da deduplicação, e não foram regeradas porque esta máquina não faz chamadas de API (decisão 73).
   - 809 mensagens, de 409 clientes, citam um número de treinos que mudou com a dedup (`plano_s10.mensagens_dedup`). No app, todas vão para **revisão humana**, com o motivo; não saem como estão.
   - As respostas dos LLMs no torneio de risco também são da versão sem dedup (notebook 10 re-rodado só do cache).
9. **Heterogeneidade achada, não pré-registrada**
   - Estratos e tercis vieram da análise (`campanha.heterogeneidade_pre_registrada`).
   - Das 9 interações por tercil, 1 tem p < 0,05 sem correção (menor p = 0,021, `backtest.uplift_por_tercil.leitura.menor_p_Q`); com 9 testes, não sobrevive a uma correção para múltiplos testes.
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
  - **Zero retenção (decisão 73).** Toda chamada ao OpenRouter leva `provider: {"zdr": true, "data_collection": "deny", "allow_fallbacks": false}` (`src/vitaliza/llm.py`, `PROVEDOR_ZDR`): só provedores sem retenção e sem treino nos dados, sem cair para outro provedor.
  - Nenhuma chamada de API é feita na máquina de desenvolvimento. A geração ao vivo fica só no app publicado (Space privado), com teto de 5 por sessão e US$ 0,50 por dia.
- **Proxy de renda [H].**
  - O canal de cobrança (Pix × cartão × loja) pode carregar renda.
  - Ele entra porque explica falha de pagamento (`backtest.canal.decisao`), mas o erro por canal é monitorado (seção 7) e a oferta não varia por canal.
- **Cupom só opt-in.** Ninguém recebe desconto automático. O teste do cupom é aleatório e com guardrail de dano (`experimentos.e1.guardrails`).

## 12. Monitoramento

| O quê | Como | Gatilho | Fonte |
|---|---|---|---|
| Calibração por público | p̂ média × taxa observada no **holdout permanente**, que não recebe contato e dá rótulo limpo | \|viés\| > 2 p.p. em 2 leituras seguidas [H] → refazer o Platt | `experimentos.holdout`, decisão 41 |
| Ordenação | AUC no holdout a cada 2 meses | AUC abaixo do limite inferior do IC do teste (0,658) [H] → retreinar | `backtest.teste.lgbm.ipw.total.auc_ic` |
| Deriva das variáveis | PSI das 27 variáveis no corte de pontuação × treino | PSI > 0,2 [H] em variável do top-10 SHAP → revisão | `backtest.features_modelo`, `backtest.shap_global` |
| Erro por canal e persona | Tabela da seção 7 refeita a cada coorte | Excesso > 5 p.p. num grupo [H] | `backtest.erros_plano_canal` |
| Custo de API | `outputs/custos_api.jsonl`, uma linha por chamada | Teto por tarefa em `src/vitaliza/llm.py`; até 5 gerações ao vivo por sessão e US$ 0,50 por dia (plano, seção 4) | log JSONL |
| GenAI | Reprovação final e na 1ª tentativa por lote | Final > 1% pausa o lote; 1ª tentativa > 5% gera alerta (decisão 62) | `genai.guardrails` |
| Experimentos e holdout | Gate de valor esperado em E1–E3; holdout pausa se o churn do tratado superar o do holdout (IC95% unilateral > 0) em 2 ondas | Decisões 61 e 62 | `experimentos.gates`, `experimentos.holdout.guardrails` |
| Disponibilidade | O app tem fallback próprio: sem chave, entra em modo demo; se a API cai, usa as mensagens pré-geradas e depois o template. Vídeo de demo como garantia. O cron de `/health` do plano não está no repositório: a CI só tem `ci.yml` | Space dormindo → vídeo | `app/app.py`, `.github/workflows/` |

**Artefato de produção** (`treino_final.score_30_09`)
- Modelo: `outputs/cache/modelo_final.pkl` (`modelo_score` = "producao"), gerado em 07/11/2026, depois da dedup. SHA-256: `58249d76…633b9d6`.
- Treino: 60.326 linhas (`treino_final.producao.n_treino`). Platt: 2.949 controles (`treino_final.producao.n_controle_platt`).
- Pontuação de 30/09: 14.753 clientes (`treino_final.score_30_09.n`).
- **Fator SHAP nº 1 mais frequente na carteira** (`treino_final.score_30_09.fator1_mais_frequente`):
  - tempo de casa: 4.911;
  - dias até a próxima cobrança: 3.480;
  - posts no feed: 1.512.
  - É a limitação 4 vista por cliente.

**ROI da política** (`roi`; inclui o E3 de ligação do CS)
- Valor de uma onda: R$ 31,3 mil no base, de −R$ 32,2 mil a R$ 152,4 mil entre os cenários (`roi.lucro_cenarios_brl`); custo do aprendizado (E1, E2, E3 e holdout) de R$ 11,1 mil no base.
- P(lucro > 0): > 99,9% no base (99,95%) e 97,6% no integrado (`roi.p_lucro_positivo`); payback de caixa em 4 meses no base (`roi.payback_meses`).
