# Vitaliza · churn de um app de assinatura de treino

**Grupo 12 · MBA em IA e Dados · Inteli · Módulo 2**

Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião

Case do MBA em IA e Dados (Inteli, Módulo 2). Este repositório guarda:
- a EDA da Semana 5;
- o motor de retenção da Semana 10: um modelo preditivo de churn, uma regra de decisão π com lucro e canal por cliente, uma GenAI com guardrails, três experimentos com holdout e um app Marimo.

> **Ideia central:** a mesma mensagem segura um assinante e acorda outro. O lucro da retenção está em saber a quem falar, com o quê, e a quem calar.

## Visão geral

| Camada | O que decide | Onde |
|---|---|---|
| **Estrato** (campanha de 10/08) | **Se** contatar e **qual** oferta. O desafio é o padrão no mensal (P1) e no anual ativo (P2 ativo); o anual parado fica quieto ("não perturbe") | `notebooks/05`, decisões 28–30 |
| **Risco** (LightGBM do backtest + Platt de produção) | **A ordem** da fila e o ganho esperado (p em nível, [H]); horizonte de 60 dias | `notebooks/08` e `11`, decisão 51, `docs/MODEL_CARD.md` |
| **Canal** (regra π) | P1 e P2: e-mail no dia 0 e push no dia 3. R: WhatsApp (E2) ou ligação do CS (E3), dentro dos tetos | `notebooks/12`, decisão 59 |
| **Segmento** (4 personas → modalidade → tipo de corredor; 11 segmentos, v3) | **Onde o risco mora e como falar**: faixa de risco do segmento, gancho do desafio, tom do briefing da GenAI e hipótese de driver [H]. Não muda a oferta nem entra no score | `notebooks/04` e `16`, `src/vitaliza/segmentos.py`, decisões 78–82 |
| **Fase de tempo de casa** (Chegando até 6 meses, Firmando 6 a 24, Veterano 2 anos ou mais) | **Segundo eixo do risco**: há quanto tempo a pessoa é assinante. Muda a leitura, a prioridade dentro do segmento e o tom [H]; não muda a π, porque o tempo de casa já é o fator de maior peso do score | `notebooks/16` (seção 8), `mensagens.BRIEFING_FASE`, decisão 84 |
| **GenAI** (GPT-6 Luna + Jev) | Texto em JSON com guardrails, com versão principal e alternativa; o Jev verifica culpa e voz e manda para revisão humana abaixo de 0,65 | `notebooks/13`, decisões 44–46 e 64–66 |

**Uma só segmentação, da persona ao risco (decisão 78).** Resposta ao feedback do professor na aula de 09/11: persona e segmentação de risco deveriam ser parecidas. As 4 personas viram o nível 1; "Rotina firme" se abre por modalidade principal (corrida, pedal, caminhada, força, estúdio) e a corrida por tipo de corredor (de prova, longa distância, 10 km, 5 km). Os mesmos 11 segmentos aparecem no Report da S5, no Plano da S10, no model card, no Excel e no app (`results.json: segmentos`, `plano_s10.segmentos`).

**Os três públicos em 30/09** (`results.json: base.publico_*`)
- **P1:** mensal com renovação ligada, 6.107.
- **P2:** anual com renovação ligada, 6.396.
- **R:** renovação desligada, 2.250. Fica fora do modelo de risco e é o alvo dos experimentos E2 e E3.

## Arquitetura

```mermaid
flowchart LR
  A[Data room<br/>CSVs · parquet · heatmaps] --> B[Base as-of<br/>fusos em BRT · P1 · P2 · R]
  B --> C[Extração do onboarding<br/>torneio: regex vence · posts por regex]
  B --> D[Features por corte<br/>31/01–31/05 · 31/07 · 30/09<br/>heatmaps só para o texto]
  C --> D
  D --> E[Modelo de risco<br/>LightGBM do backtest<br/>+ Platt de produção · SHAP · 60 dias]
  D --> T{{Torneio de motores<br/>LightGBM × Jev × GPT × Gemini × Haiku<br/>AUC e lucro π}}
  T -->|LightGBM vence o risco| E
  T -->|Jev fica com a verificação do texto| J
  F[Campanha 10/08<br/>uplift por estrato + IC] --> G
  D --> SG[Segmentos v3<br/>persona → modalidade → corredor<br/>11 segmentos · faixa de risco]
  SG -->|gancho e tom| H
  SG -->|onde o risco mora| I
  E --> G[Regra π<br/>estrato escolhe oferta · risco ordena<br/>R$ 40 mil · fadiga]
  G --> CH{Canal por cliente}
  CH -->|P1 · P2| EM[E-mail dia 0 + push dia 3<br/>1 push/semana]
  CH -->|R · E2| WA[WhatsApp<br/>873 de 1.500/mês]
  CH -->|R · E3| CS[Ligação do CS<br/>155 de 300/mês]
  G --> X[Experimentos<br/>E1 cupom × desafio 80/20 · E2 WhatsApp R<br/>E3 ligação CS · holdout 10%]
  EM --> H[GenAI · GPT-6 Luna<br/>briefing da persona · JSON<br/>principal + alternativa]
  WA --> H
  CS --> H
  H --> J[Jev · Decisions API<br/>culpa · voz · revisão humana]
  J --> I[App Marimo · HF Space privado<br/>Carteira · Ficha com re-score ao vivo · ROI]
  G --> I
  K[GitHub Actions<br/>CI: 149 testes] -.-> I
  H -.-> L[(custos_api.jsonl)]
  T -.-> L
  E -.-> M[(model card · results.json)]
```

**O app** (`app/app.py`)
- **Carteira:** filas P1, P2, R e "deixar quieto", com canal e braço de cada cliente; coluna e filtro de segmento.
- **Ficha:**
  - re-score ao vivo (dias de uso, posts e conexões mexem no p̂ e na posição da fila);
  - 3 fatores SHAP;
  - mensagem pré-gerada no canal da regra e uma **versão alternativa** em outro canal;
  - roteiro de ligação para o E3;
  - segmento do cliente, com a faixa de risco do segmento, o gancho do desafio, o tom e a hipótese de driver [H].
- **Segmentos de risco:** a matriz dos 11 segmentos (clientes, faixa, risco médio no mensal e no anual, valor em risco, contatados, ganho esperado, gancho, tom, driver e teste) e o previsto × observado por segmento.
- **ROI:** KPIs de retenção (saídas evitadas, uplift, LTV de 12 meses, payback) com meta e gate, cenários e curva.
- **Modelo de risco:** matriz de confusão com seletor do tamanho da fila (300, 1.500 ou 3.000) e do canal, com precisão, recall e R$ esperado.

**Uso da API**
- As mensagens são pré-geradas para 3.028 clientes, em 6.056 mensagens (principal + alternativa), com seleção neutra entre braços (decisão 64): visitar o app não custa nada.
- Geração ao vivo: até 5 por sessão e US$ 0,50 por dia.
- Sem chave, o app entra em modo demo. Se a API cair, usa as mensagens pré-geradas e depois um template.

## Como rodar

```bash
pip install -r requirements.txt lightgbm shap playwright pypdfium2 fonttools
python -m playwright install chromium
```

- **Dados.** Os dados brutos **não** estão no repositório. Coloque o data room em `../Case/Exhibits - Módulo 2-.../Exhibits - Módulo 2/` (o caminho fica em `src/vitaliza/io.py`).
- **Chaves.** As chamadas de LLM (notebooks 09, 10 e 13) usam a chave do OpenRouter, lida por `src/vitaliza/llm.py`. Sem chave, os notebooks leem as respostas em cache e não gastam.
- **Privacidade (decisão 73).** Toda chamada ao OpenRouter exige zero retenção e nenhum treino com os dados: `provider: {"zdr": true, "data_collection": "deny", "allow_fallbacks": false}` em `src/vitaliza/llm.py` (`PROVEDOR_ZDR`). Sem provedor ZDR para um modelo, a chamada falha em vez de cair para outro. A máquina de desenvolvimento não faz chamadas de API: a geração ao vivo fica só no app publicado (Space).

```bash
python tools/build_nb.py notebooks/0*.py notebooks/1*.py   # executa os notebooks e grava outputs/
python tools/gerar_premissas.py                            # premissas.json (Excel + app)
python tools/gerar_excel.py                                # reports/s10/Vitaliza_ROI_S10.xlsx
python tools/export_app_data.py                            # app/data/ só com agregados e a amostra da arena
PYTHONPATH=src python -m pytest -q tests                   # 149 testes
python reports/s5/build.py --pdf                           # report e deck da S5
python tools/resultados_s10.py                             # seção plano_s10 (inclui plano_s10.segmentos)
python reports/s10/graficos.py                             # gráficos do Plano (--so-segmentos: só os da v3)
python reports/s10/build.py --pdf                          # Plano de Intervenção da S10 (20 páginas + capa)
marimo run app/app.py                                      # app local
```

## Notebooks

| # | Notebook | O que faz | Seção em `results.json` |
|---|---|---|---|
| 01 | `01_qualidade` | Inventário, fusos, formatos, contas internas | `qualidade` |
| 02 | `02_status_por_data` | Reconciliação com o enunciado e os três públicos | `base` |
| 03 | `03_churn` | Churn por plano, canal e período; voluntário × falha de pagamento; diferença em diferenças do reajuste | `churn` |
| 04 | `04_clusters` | Clusters de comportamento e as 4 personas, validadas por churn e por resposta à campanha | `clusters` |
| 05 | `05_campanha` | Campanha de 10/08 por estrato, com IC e Holm; "agosto revisto" em R$ | `campanha` |
| 06 | `06_sinais_texto` | Piloto por regex: posts de lesão, intenção de sair, objetivos com prazo | `texto` |
| 07 | `07_piloto_extracao` | Piloto de extração do onboarding: esquema, regex, prompt, custo, 50 respostas para rotular | `extracao` |
| 08 | `08_backtest` | Backtest do risco: teste fora do tempo com IPW, os 254, calibração de produção, SHAP, pontos de operação, uplift por tercil | `backtest` |
| 09 | `09_torneio_extracao` | Torneio de extração (regex × Jev × GPT × Gemini × Haiku) nos 50 rótulos; McNemar | `extracao_torneio` |
| 10 | `10_torneio_risco` | Torneio de motores de risco na arena de 2.000; AUC, empilhamento, custo e latência | `torneio_risco` |
| 11 | `11_treino_final` | Modelo do plano (sorteados, braço, 50 dias) × modelo do backtest; heatmaps (pixels) testados e deixados fora; score de 30/09 | `treino_final` |
| 12 | `12_regra_pi` | Regra π: curva de lucro de 3 políticas, lucro de cada motor, onde o modelo paga, carteira de 30/09 com canal, dano evitado, sensibilidade | `politica` |
| 13 | `13_avaliacao_genai` | Gerador (GPT-6 Luna × Haiku), guardrails em 100%, 20 contrafactuais, juiz cego, pré-geração e custo | `genai` |
| 14 | `14_experimentos` | E1 (cupom × desafio no P1), E2 (WhatsApp no R), E3 (ligação do CS) e holdout de 10%: MDE, poder, gates, critério | `experimentos` |
| 15 | `15_roi_bootstrap` | ROI: valor de uma onda, fluxo de caixa, payback e bootstrap de P(lucro > 0) por cenário | `roi` |
| 16 | `16_segmentos_risco` | Segmentação v3: persona → modalidade → tipo de corredor; faixa de risco, churn observado com IC, previsto × observado, segmentos como modelo ingênuo × LightGBM, teste das variáveis de esporte, ficha de intervenção por segmento | `segmentos` |
| 17 | `17_politica_v2` | **S10, após a Aula 7:** "um score, três cortes" (cobertura por break-even, cupom pela fórmula t\*, WhatsApp e CS como testes top-N), validação na dobra, política ingênua × v2, matriz de payoff (Maximin, Laplace, Maximax, regret), experimentos com poder e ondas, ROI canônico (IA, cenários de reversão, sensibilidade, case v2, KPIs). Contrato das chaves: `docs/contrato_numeros_s10.md` | `threshold`, `politica_v2`, `payoff`, `experimentos_v2`, `roi_v2` |
| 18 | `18_validacao_v2` | **S10 (1.1b):** três dobras fora do tempo (01/05, 01/06, 01/08 controle) com agregado pré-registrado; baselines só calendário e logística; calibração Platt k → k+1 e gatilho de recalibração; cupom e cobertura por dobra (matriz em R$, ROC, precisão × recall); SHAP agrupado; perfis de erro; os 3 clientes reais | `validacao`, `clientes` |
| 19 | `19_desafiante` | **S10 (1.1c):** desafiante com tickets de suporte e ajuste temporal, julgado pelo lucro da política v2 nas dobras (regra pré-registrada) | `desafiante` |

`tools/resultados_s10.py` não é notebook, mas grava a seção `plano_s10` (filas, KPIs e `plano_s10.segmentos`: oferta, E1 e holdout por segmento, ponta da fila).

## Código

| Caminho | O que tem |
|---|---|
| `src/vitaliza/io.py` | Leitura e limpeza: fusos em BRT (lojas em UTC com "Z", Garmin em UTC sem "Z"), valores "R$ 34,90", tipos em inglês, sexo em 6 grafias, contas internas fora |
| `src/vitaliza/asof.py` | Status de cada assinatura numa data, só com eventos anteriores; três públicos (P1, P2, R) |
| `src/vitaliza/features.py` | Features de comportamento por data de corte |
| `src/vitaliza/modelo.py` | Rótulo por público, features extras e de texto, a sequência de modelos, calibração, IPW, SHAP, pontos de operação, uplift por tercil |
| `src/vitaliza/treino_final.py`, `heatmaps.py` | Modelo do plano para robustez; features de pixels dos mapas de calor |
| `src/vitaliza/politica.py` | Regra π: ganho, corte no pico, canal, braços dos experimentos por hash, orçamento |
| `src/vitaliza/roi.py` | P&L em dois blocos (política − aprendizado), fluxo de caixa e bootstrap |
| `src/vitaliza/politica_v2.py` | Política v2 da S10: LTV e valor de reter, break-evens (p\*_cob, t\*, canais), cortes por percentil e métricas por dobra, matriz de payoff e critérios, poder/MDE/gate e ondas, regra por cliente (`decidir_v2`); o bloco "v2" de `roi.py` é a conta canônica do ROI |
| `src/vitaliza/validacao.py` | Dobras fora do tempo (`DOBRAS`, `cortes_de_treino`, `dados_dobra`), agregado pré-registrado, viés de calibração, SHAP agrupado, fases do tempo de casa, lucro da política por linha e as features de tickets do desafiante |
| `tools/regerar_score_30_09.py` | Regera `score_30_09.parquet` e `features_30_09.parquet` com o modelo de produção gravado, sem retreinar (p idêntico ao da carteira) |
| `src/vitaliza/mensagens.py` | Prompt (com o segmento e o gancho como contexto que nunca se cita), guardrails determinísticos (inclusive nomes de segmento), Jev verificador, fallback de template, pré-geração |
| `src/vitaliza/campaign.py` | Efeito contra o controle com IC95%, teste z e correção de Holm |
| `src/vitaliza/segmentos.py` | Segmentação v3: modalidade principal e perfil de corrida por corte (`esporte_em`), regra de atribuição (`atribuir`), ficha de intervenção por segmento (`FICHA`) |
| `src/vitaliza/clusters.py` | k-means (log1p + padronização, sem plano e canal), estabilidade, Ward e árvore rasa |
| `src/vitaliza/extracao.py` | Esquema de extração, regex, prompt, resolvedor de datas, avaliação e custo |
| `src/vitaliza/llm.py` | Cliente único do OpenRouter (Jev pela Decisions API; GPT, Gemini e Haiku), com teto de gasto e log em JSONL |
| `src/vitaliza/torneio.py` | Ficha tipada sem ids e rodada dos motores com cache |
| `src/vitaliza/viz.py` | Tema Altair da marca Vitaliza, export SVG em pt-BR e registro em `results.json` |
| `app/` | App Marimo (Docker, HF Space); `app/data/` só com agregados, a carteira e as mensagens |
| `premissas.json` | JSON único de premissas, compartilhado entre o Excel e o app (`tools/gerar_premissas.py`) |
| `outputs/results.json` | **Fonte única** de todo número citado no report, no deck, no model card, no Plano e no Excel |

## Testes e CI

A rodada local de 09/11/2026 coletou e passou **149 testes**:

| Arquivo | Testes | O que garante |
|---|---|---|
| `tests/test_leakage.py` | 30 | Status, variáveis, texto e rótulo num corte não mudam quando o dado posterior é apagado. Também cobre fusos, reconciliação, braço fora das variáveis, os 254 nunca no controle, campos estáticos e pontos de operação |
| `tests/test_politica.py` | 12 | Regra de decisão: estrato, "não perturbe", canal, tetos, braços por hash, orçamento |
| `tests/test_guardrails.py` | 36 | Guardrails determinísticos das mensagens: saúde, culpa, urgência, PII, números, tamanho, emojis |
| `tests/test_roi.py` | 9 | ROI do Python = Excel = `results.json` |
| `tests/test_pacote.py` | 3 | Importação, fuso e valor, Holm monotônico |
| `tests/test_qualidade.py` | 5 | Qualidade dos dados de entrada |
| `tests/test_segmentos.py` | 54 | Segmentação v3: regra de `segmentos.atribuir`, segmento e gancho no prompt, guardrail que bloqueia nome de segmento sem barrar fala comum, chave do cache das mensagens intacta, `esporte_em` sem dado posterior ao corte, cache de segmentos = regra; fase de tempo de casa: cortes iguais aos do notebook 16, fase no prompt como contexto, guardrail da fase como rótulo |

- A CI (`.github/workflows/ci.yml`) instala e roda os testes a cada push e PR.
- Os testes que dependem do data room são pulados quando ele não está presente.

## Custos de API

Cada chamada grava uma linha em `outputs/custos_api.jsonl`: tarefa, modelo, tokens, custo em US$, latência e JSON válido. O teto por rodada está em `src/vitaliza/llm.py`.

Soma do log em 02/11/2026, 21:23, com 51.605 chamadas:

| Tarefa | Chamadas | US$ |
|---|---|---|
| Pré-geração de mensagens (v1 + v2 + prévias de WhatsApp) | 34.468 | 2,53 |
| Torneio de risco (v1 + v2) | 16.002 | 2,26 |
| Narração do vídeo | 12 | 0,25 |
| Avaliação e testes da GenAI | 763 | 0,10 |
| Torneio de extração | 348 | 0,10 |
| Conexão, app ao vivo e debug | 12 | 0,004 |
| **Total** | **51.605** | **5,24** |

Para recalcular:

```bash
python -c "import pandas as pd; d=pd.read_json('outputs/custos_api.jsonl', lines=True); print(d.groupby('tarefa').custo_usd.agg(['size','sum']), len(d), d.custo_usd.sum())"
```

**Custo em produção**
- Mensagens: US$ 0,74 por mês para 3.000, 0,8% da linha de R$ 500 por mês do ROI (`genai.custo.mes_3000_usd`, `genai.custo.fracao_da_linha_roi`).
- Risco pelo LightGBM: R$ 0. Um LLM custaria de R$ 96 a R$ 511 por mês (`politica.torneio_lucro.placar.*.custo_inferencia_mes_brl`).

## Documentação e links

- **Model card:** [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md), gerado por `tools/gerar_model_card.py` a partir de `outputs/results.json` (padrão Mitchell et al.). Uso e fora de escopo, dados e janela, validação temporal em 3 dobras, matriz de confusão em pessoas e R$, trade-off precisão × recall, calibração k → k+1, SHAP agrupado, análise de erros, desafiante, GenAI, LGPD, limitações e monitoramento. A versão anterior está em `docs/arquivo/model_card_v1.md`.
- **Decisões de execução:** [`decisoes.md`](decisoes.md). Da 1 à 84, cada escolha com o motivo. As mais recentes: 78 (segmentação v3, persona e risco na mesma árvore), 79 (modalidade principal; Estúdio), 80 (tipo de corredor), 81 (variáveis de esporte fora do score), 82 (mensagens pré-geradas mantidas; segmento no prompt ao vivo e na ficha do app) 83 (Plano da S10 reorganizado em 20 páginas com os 11 segmentos) e 84 (tempo de casa como segundo eixo dos segmentos de risco).
- **Pendências do Felipe:** [`NOTAS_REVISAO_FELIPE.md`](NOTAS_REVISAO_FELIPE.md).
- **Plano de Intervenção e Excel de ROI:** `reports/s10/` (`Plano_Intervencao_S10.pdf`/`.html`, 20 páginas + capa; `Vitaliza_ROI_S10.xlsx`, com a aba "Segmentos").
- **Plano elevado:** `docs/plano_elevado.md` (cópia versionada do plano).
- **App:** Hugging Face Space **privado** "Vitaliza Mod 2 MBA" (`FelipeCordeiro/vitaliza-mod2-mba`, decisão 32). O acesso do professor está pendente com o Felipe.
- **Código:** `github.com/felipeac18/vitaliza` (privado).
- **Entregáveis da S5:** `reports/s5/` (report A4 e mini deck; `arquivo_v1/` guarda a v1).

## Videoaulas do trabalho (para o grupo)

Três vídeos animados, com narração em português gerada por IA (Kokoro local, voz sintética), em `../Video_Explicativo/`:

| Vídeo | Duração | Cobre |
|---|---|---|
| `Vitaliza_Aula_1_Do_dado_a_segmentacao.mp4` | 29 min 30 s | Data room, limpeza da base problema a problema, base por data, churn, campanha, personas, segmentação v3 e tempo de casa |
| `Vitaliza_Aula_2_Do_risco_ao_dinheiro.mp4` | 27 min 54 s | Sistema, torneio de motores, regra π, segmentos de risco, GenAI, experimentos, ROI, app |
| `Vitaliza_Aula_3_Machine_learning_por_dentro.mp4` | 34 min 19 s | Aula do modelo de risco: rótulo, vazamento, variáveis, modelos, teste fora do tempo, métricas, calibração, SHAP, torneio contra LLMs, k-means |

Roteiros, motor e instruções em `../Video_Explicativo/aulas/` (`GUIA_ROTEIRO.md`). Todo número falado ou mostrado vem de `outputs/results.json`.

## Regras de honestidade

- Cruzamento aponta suspeito, não causa. Só a campanha (sorteio) e os experimentos permitem atribuir efeito.
- Efeito não significativo aparece oco, com "n.s."; Holm sobre todos os testes do notebook.
- Hipóteses levam a marca **[H]**; premissas aparecem como premissas.
- A heterogeneidade da campanha foi achada na análise, não pré-registrada. A S10 confirma com os experimentos E1–E3 e com o holdout permanente.
- Todo número citado vem de `outputs/results.json` ou de `premissas.json`. Nada é digitado sem fonte.
