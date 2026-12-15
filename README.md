# Vitaliza · retenção de assinantes com um score, três cortes e uma mensagem certa

**Grupo 12** · MBA em IA e Dados · Inteli · Módulo 2: Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião

## O problema

A Vitaliza é um app de assinatura de treino com 14.753 assinantes pagantes em 30/09/2026. A saída mensal média subiu de 5,6% em 2025 para 6,6% em 2026 (jan a set), cerca de 924 cancelamentos por mês e R$ 29.246 de receita mensal perdida.
Falar com todo mundo não resolve: a campanha de 10/08 mostrou que a mesma mensagem segura um assinante e **acelera a saída** de outro (o anual parado, por exemplo).
O trabalho responde a três perguntas: **quem** está em risco, **o que** dizer (e quando calar) e **quanto** isso rende contra o CAC de R$ 118 (LTV de 12 meses do mensal de R$ 259, LTV/CAC de 2,2).

## A solução

Um modelo de risco ordena a carteira; uma regra econômica decide o que cada cliente recebe; uma GenAI com guardrails escreve a mensagem; experimentos e um holdout medem o resultado.

```mermaid
flowchart LR
  A["Dados do app<br/>14.753 ativos em 30/09"] --> B["Base as-of<br/>P1 mensal · P2 anual · R desligado"]
  B --> C["Previsão: um score<br/>LightGBM · 26 variáveis · saída em 60 dias<br/>AUC 0,663"]
  C --> D{"Decisão por cliente<br/>estrato + score + break-even"}
  D --> E["Cobertura<br/>e-mail + push · 10.603 por ciclo"]
  D --> F["Cupom<br/>topo do mensal · 283 por ciclo"]
  D --> G["Canal escasso<br/>WhatsApp e ligação do CS"]
  D --> H["Silêncio<br/>anual parado · não perturbe"]
  D --> I["Holdout<br/>não recebe contato: mede"]
  E & F & G --> J["Mensagem<br/>GenAI + guardrails + verificador"]
  J --> K["Experimentos E1 a E5<br/>cupom · WhatsApp · CS · religamento · texto"]
  I --> K
  K --> L["Gatilhos e recalibração<br/>modelo é foto, não filme"]
  L --> C
```

- **Um score, três cortes.** O mesmo score serve a camadas com custos de erro diferentes: cobertura (barata, pesa o recall), cupom (cara, pesa a precisão) e canal escasso (capacidade limitada). Cada corte sai de uma conta de break-even, não de um limiar fixo.
- **Silêncio e holdout.** Quem reage mal ao contato fica quieto; 1.504 clientes ficam sem contato para medir o efeito real.
- **Prudência.** Efeito por pessoa não é conhecido: cupom, WhatsApp e ligação entram como experimentos com regra de adoção, não como promessa.

## Entregáveis da S10

Os arquivos `.html` abrem renderizados nos links abaixo (o GitHub mostraria o código-fonte da página). A pasta de entrega com todos os arquivos acompanha o `00_LEIA-ME.html`.

| Entregável | Onde | O que é |
|---|---|---|
| App de retenção (Marimo + GenAI) | [Abrir o app](https://felipecordeiro-vitaliza-mod2-mba.hf.space) (Hugging Face Space `FelipeCordeiro/vitaliza-mod2-mba`; código em [`app/`](app/)) | Carteira, ficha do cliente, decisão da política e geração de mensagem com guardrails |
| Board Deck | [Abrir](https://felipecordeiro-vitaliza-s10-entregaveis.static.hf.space/Trilha%20de%20Negocios/Vitaliza_Board_Deck.html) · fonte `palco/saida/Vitaliza_Board_Deck.html` | Apresentação executiva (trilha de Negócios) |
| Apresentação de Tecnologia | [Abrir](https://felipecordeiro-vitaliza-s10-entregaveis.static.hf.space/Trilha%20de%20Tecnologia/Vitaliza_Apresentacao_Tecnologia.html) · fonte `palco/saida/Vitaliza_Apresentacao_Tecnologia.html` | Modelo, validação e GenAI (trilha de Tecnologia) |
| Plano de Intervenção | [Abrir](https://felipecordeiro-vitaliza-s10-entregaveis.static.hf.space/Trilha%20de%20Negocios/Vitaliza_Plano_de_Intervencao.html) · fonte `reports/s10/plano_v2/Plano_de_Intervencao_Vitaliza.html` | Quem recebe o quê, quando e quanto custa |
| Modelo de ROI (Excel) | [`reports/s10/Vitaliza_S10_Modelo_ROI.xlsx`](reports/s10/Vitaliza_S10_Modelo_ROI.xlsx) | P&L do ciclo, cenários, fluxo de caixa |
| Model card | [Abrir](https://felipecordeiro-vitaliza-s10-entregaveis.static.hf.space/Trilha%20de%20Tecnologia/Vitaliza_Model_Card.html) · texto em [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) | Evidência técnica do modelo (Mitchell et al.) |
| Notebooks executados (01 a 21) | [Índice](https://felipecordeiro-vitaliza-s10-entregaveis.static.hf.space/Trilha%20de%20Tecnologia/Notebooks/index.html) · fonte `reports/s10/notebooks_html/index.html` | HTML offline com código e saídas |
| Contrato de números | [`docs/contrato_numeros_s10.md`](docs/contrato_numeros_s10.md) | Cada número, sua chave e quem o consome |

## Números-chave

Todos de `outputs/results.json`, a fonte única de cada número dos entregáveis.

| Número | Valor | Chave |
|---|---|---|
| Qualidade do score (AUC, 3 dobras fora do tempo) | **0,663** [0,653; 0,671] | `validacao.agregado.lgbm.auc` |
| Precisão do cupom no topo do mensal | **48,8%** [44,6%; 52,4%], break-even 30,3% | `validacao.precisao_cupom.manchete` |
| Quem recebe contato por ciclo de 60 dias | **10.603** em cobertura (71,9% dos ativos); **283** com cupom | `threshold.cobertura`, `threshold.cupom` |
| Lucro esperado | **R$ 13,0 mil por mês em regime, depois da equipe**: R$ 17,0 mil antes da equipe − R$ 4,1 mil por mês de equipe (revisão humana e MLOps) = R$ 13,0 mil. Por ciclo de 60 dias, antes da equipe: R$ 34.076 | `roi_v2.lucro_mes_liquido_revisao_mlops_brl`, `roi_v2.regime`, `roi_v2.ciclo` |
| Payback do projeto | **mês 8**, já com a implantação (R$ 26,4 mil) e a equipe. Pessimista: não se paga em 12 meses (−R$ 56,6 mil) nem em 36 | `roi_v2.payback_projeto` |
| Custo por cliente retido (caixa) | **R$ 25**, contra CAC de R$ 118 | `roi_v2.ciclo` |
| Chance de lucro positivo | **91%** com a incerteza das hipóteses [H] integrada. Só a incerteza do uplift (segunda leitura): 99,99% | `roi_v2.bootstrap` |
| Custo de IA | **R$ 2,42 por mil mensagens** | `genai_v2.custo_por_mil_brl` |

## Como reproduzir

Os dados brutos (data room do case) **não estão no repositório**. Aponte a variável de ambiente para a pasta `Exhibits - Módulo 2`:

```bash
pip install -r requirements.txt            # Python 3.13
export VITALIZA_DATA="/caminho/Exhibits - Módulo 2"
python tools/build_nb.py notebooks/0*.py notebooks/1*.py notebooks/2*.py   # executa os notebooks e grava outputs/results.json
python tools/gerar_premissas.py && python tools/gerar_excel.py             # premissas.json e o Excel de ROI
python tools/export_app_data.py            # app/data com agregados (sem dados brutos)
python tools/gerar_model_card.py           # docs/MODEL_CARD.md
python tools/exportar_notebooks_html.py    # reports/s10/notebooks_html/ (notebooks 01 a 21)
python tools/gerar_readme.py               # este arquivo
marimo run app/app.py                      # app local (sem chave de API, entra em modo demo)
PYTHONPATH=src python -m pytest -q tests   # 349 testes
```

Sem o data room, os testes que leem dados brutos são pulados e o restante roda (a CI do GitHub faz exatamente isso). As chamadas de LLM usam a chave do OpenRouter lida por `src/vitaliza/llm.py`; sem chave, os notebooks leem as respostas em cache e não gastam.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `src/vitaliza/` | Pacote: leitura e limpeza, status as-of, features, modelo, validação, política v2, ROI, mensagens e guardrails |
| `notebooks/` | Notebooks de análise (`.py` com células `# %%` e `.ipynb` executado); 17 a 19 são o núcleo de decisão da entrega final; 20 e 21 trazem os drivers testados e os números canônicos |
| `tests/` | 349 testes: vazamento, política, ROI, validação, guardrails, app e model card |
| `tools/` | Geradores (model card, README, Excel, premissas, export do app) e utilitários |
| `app/` | App Marimo (Docker, Hugging Face Space) com `app/data/` só de agregados |
| `palco/` | Board Deck e apresentação de Tecnologia (HTML autocontido, números lidos do `results.json`) |
| `reports/s10/` | Plano de Intervenção, Excel de ROI e notebooks em HTML |
| `reports/s5/` | Histórico da S5 (EDA e segmentação), mantido por rastreabilidade |
| `docs/` | Model card, contrato de números, arquivo da versão anterior |
| `outputs/` | `results.json` (fonte única de números), figuras e caches |

## Por etapa

O trabalho tem duas entregas. A parcial (semana 5) descreve a base e os segmentos; a final (semana 10) usa essa base para prever, decidir e valorar.

| Etapa | Pergunta | Notebooks | Entregáveis |
|---|---|---|---|
| Parcial · preparação | Os dados são confiáveis? | `01_qualidade`, `02_status_por_data` | Relatório de segmentação e mini deck em `reports/s5/` |
| Parcial · exploração | Quem são os assinantes e por que o churn subiu? | `22_perfil_assinantes`, `03_churn` | idem |
| Parcial · segmentação | Que grupos de comportamento existem? | `04_clusters`, `23_robustez_kmeans` | idem |
| Parcial · leitura dos segmentos | Como cada segmento saiu e reagiu à campanha? | `05_campanha`, `06_sinais_texto` | idem |
| Final · texto e imagem | Texto e imagem melhoram a previsão? | `07` e `09` (extração), `11` (heatmaps) | Model card |
| Final · previsão | Quem vai sair em 60 dias? | `08`, `10`, `11`, `18`, `19` | Model card, app |
| Final · decisão e valor | Quem contatar, com o quê, e quanto rende? | `12` a `17`, `20`, `21` | Board Deck, Plano de Intervenção, Excel de ROI, app |

## Como o grupo trabalha

- O plano da entrega final está na issue [#7](https://github.com/felipeac18/vitaliza/issues/7), com uma issue por frente.
- Cada mudança entra por branch e pull request que referencia a sua issue, com revisão de outro integrante antes do merge.
- As regras para quem usa assistente de código estão em [`AGENTS.md`](AGENTS.md).

## Decisões

Cada escolha de método, premissa ou escopo está registrada com motivo em [`decisoes.md`](decisoes.md) (125 decisões). As mais recentes tratam da cadência de 60 dias, da tese honesta da v2 (o score soma pouco sobre a regra de estrato), da retirada da lesão do score por LGPD e do desafiante que não entrou.

## Privacidade, LGPD e uso de IA

- **Saúde fora do score e do texto.** O dado de lesão foi retirado do modelo (LGPD, art. 11) e os guardrails impedem qualquer menção a saúde, score ou risco na mensagem. Sexo e idade não decidem nada.
- **Sem decisão adversa.** O score nunca define preço, crédito ou elegibilidade; cupom só por opt-in.
- **Dados.** O repositório não tem dados brutos. As fichas enviadas a LLMs são tipadas e sem identificadores; as chamadas exigem retenção zero e nenhum treino com os dados (`PROVEDOR_ZDR` em `src/vitaliza/llm.py`).
- **Uso de IA.** LightGBM prevê o risco; um LLM (openai/gpt-6-luna) escreve as mensagens sob 19 checagens (17 determinísticas e 2 de um segundo LLM verificador) e com revisão humana recomendada (a confiança do verificador não substitui a amostragem). A extração do onboarding por regex é conferida contra uma referência gerada por IA, com conferência humana pendente. Assistentes de código ajudaram a escrever e revisar este repositório; as decisões e a conferência dos números são do grupo.

## Autoria

Grupo 12 · MBA em IA e Dados · Inteli · Módulo 2. Felipe Cordeiro, Luca Gatti, João Henrique Leão e Allan Serapião.
