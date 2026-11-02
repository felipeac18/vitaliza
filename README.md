# Vitaliza · churn de um app de assinatura de treino

Case do MBA em IA e Dados (Inteli, Módulo 2). Este repositório guarda:
- a EDA da Semana 5;
- o motor de retenção da Semana 10: um modelo preditivo de churn, uma regra de decisão π com lucro, uma GenAI com guardrails e um app Marimo.

> **Ideia central:** a mesma mensagem segura um assinante e acorda outro. O lucro da retenção está em saber a quem falar, com o quê, e a quem calar.

## Visão geral

| Camada | O que decide | Onde |
|---|---|---|
| **Estrato** (campanha de 10/08) | **Se** contatar e **qual** oferta. O desafio é o padrão no mensal (P1) e no anual ativo (P2 ativo); o anual parado fica quieto ("não perturbe") | `notebooks/05`, decisões 28–30 |
| **Risco** (LightGBM calibrado) | **A ordem** da fila e o ganho esperado (p em nível, [H]) | `notebooks/08`, `docs/model_card.md` |
| **Persona** (k-means + Ward) | **Como falar**: o tom do briefing da GenAI | `notebooks/04` |
| **GenAI** (Claude Haiku 5.5 + Jev) | Texto em JSON com guardrails; o Jev faz triagem, tom e revisão humana | `notebooks/13` ⏳ |

**Os três públicos em 30/09** (`results.json: base.publico_*`)
- **P1:** mensal com renovação ligada, 6.107.
- **P2:** anual com renovação ligada, 6.396.
- **R:** renovação desligada, 2.250. Fica fora do modelo de risco e é o alvo do experimento E2.

## Arquitetura

```mermaid
flowchart LR
  A[Data room<br/>CSVs · parquet · heatmaps] --> B[Base as-of<br/>fusos em BRT · P1 · P2 · R]
  B --> C[Extração do onboarding<br/>torneio: regex vence · posts por regex]
  B --> D[Features por corte<br/>31/01–31/05 · 31/07 · 30/09]
  C --> D
  D --> E[Modelo de risco<br/>logística → árvore → RF → LightGBM<br/>Platt de produção · SHAP]
  D --> T{{Torneio de motores<br/>LightGBM × Jev × GPT × Gemini × Haiku}}
  T -->|LightGBM vence o risco| E
  T -->|Jev fica com as decisões de texto| J
  F[Campanha 10/08<br/>uplift por estrato + IC] --> G
  E --> G[Regra π<br/>estrato escolhe oferta · risco ordena<br/>tetos WhatsApp/CS · R$ 40 mil]
  G --> H[GenAI · Claude Haiku 5.5<br/>briefing da persona · JSON]
  H --> J[Jev · Decisions API<br/>guardrails · tom · revisão humana]
  J --> I[App Marimo · HF Space privado<br/>Carteira · Ficha · ROI]
  G --> I
  G --> X[Experimentos<br/>E1 cupom × desafio · E2 WhatsApp R<br/>holdout permanente 10%]
  K[GitHub Actions<br/>CI · cron /health] -.-> I
  H -.-> L[(custos_api.jsonl)]
  T -.-> L
  E -.-> M[(model card · results.json)]
```

**Padrões de uso da API**
- **Mensagens pré-geradas em lote:** visitar o app não custa nada.
- **Geração ao vivo:** até 5 por sessão e US$ 0,50 por dia.
- **Falhas:** sem chave, o app entra em modo demo; se a API cair, usa o cache e depois um template (plano, seção 4).

## Como rodar

```bash
pip install -r requirements.txt lightgbm shap playwright pypdfium2 fonttools
python -m playwright install chromium
```

- **Dados.** Os dados brutos **não** estão no repositório. Coloque o data room em `../Case/Exhibits - Módulo 2-.../Exhibits - Módulo 2/` (o caminho fica em `src/vitaliza/io.py`).
- **Chaves.** As chamadas de LLM (notebooks 09, 10 e 13) usam a chave do OpenRouter, lida por `src/vitaliza/llm.py`. Sem chave, os notebooks 09 e 10 leem as respostas em cache e não gastam.

```bash
python tools/build_nb.py notebooks/0*.py notebooks/1*.py   # executa os notebooks e grava outputs/
python tools/gerar_premissas.py                            # premissas.json (Excel + app)
python tools/export_app_data.py                            # app/data/ só com agregados e a amostra da arena
PYTHONPATH=src python -m pytest -q tests                   # leakage, fusos, regras puras
python reports/s5/build.py --pdf                           # report e deck da S5 a partir de results.json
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
| 11 | `11_treino_final` ⏳ | Treino final na coorte de 31/07 (sorteados, braço como covariável, 50 dias); pontuação de 30/09 | a completar quando o notebook 11 fechar |
| 12 | `12_regra_pi` | Regra π: curva de lucro de 3 políticas, lucro de cada motor, carteira de 30/09, sensibilidade | `politica` |
| 13 | `13_genai` ⏳ | Mensagens pré-geradas, guardrails, contrafactuais, avaliação cega, custo | a completar quando o notebook 13 fechar |
| 14 | `14_experimentos` | E1 (cupom × desafio no P1), E2 (WhatsApp no R) e holdout de 10%: MDE, poder, guardrails, critério | `experimentos` |

## Código

| Caminho | O que tem |
|---|---|
| `src/vitaliza/io.py` | Leitura e limpeza: fusos em BRT (lojas em UTC com "Z", Garmin em UTC sem "Z"), valores "R$ 34,90", tipos em inglês, sexo em 6 grafias, contas internas fora |
| `src/vitaliza/asof.py` | Status de cada assinatura numa data, só com eventos anteriores; três públicos (P1, P2, R) |
| `src/vitaliza/features.py` | Features de comportamento por data de corte |
| `src/vitaliza/modelo.py` | Rótulo por público, features extras e de texto, a sequência de modelos, calibração, IPW, SHAP, pontos de operação, uplift por tercil |
| `src/vitaliza/campaign.py` | Efeito contra o controle com IC95%, teste z e correção de Holm |
| `src/vitaliza/clusters.py` | k-means (log1p + padronização, sem plano e canal), estabilidade, Ward e árvore rasa que explica os grupos |
| `src/vitaliza/extracao.py` | Esquema de extração, regex, prompt, resolvedor de datas, avaliação e custo |
| `src/vitaliza/llm.py` | Cliente único do OpenRouter (Jev pela Decisions API; GPT, Gemini e Haiku), com teto de gasto e log em JSONL |
| `src/vitaliza/torneio.py` | Ficha tipada sem ids e rodada dos motores com cache |
| `src/vitaliza/viz.py` | Tema Altair da marca Vitaliza, export SVG em pt-BR e registro em `results.json` |
| `app/` | App Marimo (Docker, HF Space); `app/data/` só com agregados exportados |
| `premissas.json` | JSON único de premissas, compartilhado entre o Excel e o app (`tools/gerar_premissas.py`) |
| `outputs/results.json` | **Fonte única** de todo número citado no report, no deck, no model card e no Plano |

## Testes e CI

- **`tests/test_leakage.py`** tem 13 testes. Garantem que status, variáveis, texto e rótulo num corte não mudam quando os dados posteriores ao corte são apagados. Também cobrem:
  - os fusos;
  - a reconciliação com o enunciado;
  - o braço da campanha fora das variáveis;
  - os 254 nunca no controle;
  - os campos estáticos declarados;
  - pontos de operação em pessoas.
- **`tests/test_pacote.py`:** importação, fuso e valor, Holm monotônico.
- **`.github/workflows/ci.yml`:** a CI instala e roda os testes a cada push e PR. Os testes de dados são pulados sem o data room.
- ⏳ **A completar quando os notebooks 12 e 13 fecharem:** testes da regra de decisão, dos guardrails e da igualdade entre o ROI em Python e o do Excel (plano, seção 2), mais o cron de `/health`.

## Custos de API

Cada chamada grava uma linha em `outputs/custos_api.jsonl`: tarefa, modelo, tokens, custo em US$, latência e JSON válido. O teto por rodada está em `src/vitaliza/llm.py`.

Retrato em 02/11/2026, 17:59, com 16.367 chamadas:

| Tarefa | Chamadas | US$ |
|---|---|---|
| Torneio de risco (v1 + v2) | 16.002 | 2,26 |
| Torneio de extração | 348 | 0,10 |
| Teste de conexão, GenAI e debug | 17 | 0,004 |
| **Total** | **16.367** | **2,36** |

Para recalcular:

```bash
python -c "import pandas as pd; d=pd.read_json('outputs/custos_api.jsonl', lines=True); print(d.groupby('tarefa').custo_usd.agg(['size','sum']), d.custo_usd.sum())"
```

**Custo em produção**
- Re-score diário da base pelo melhor LLM: R$ 1,2 mil a 6,2 mil por ano (`torneio_risco.placar.*.brl_por_ano_base_diario`).
- Pelo LightGBM, que venceu: zero.
- A linha conservadora de GenAI no ROI é de R$ 500 por mês (`premissas.json: genai_mes`).

## Documentação e links

- **Model card:** [`docs/model_card.md`](docs/model_card.md). Uso, dados, rótulo, backtest, métricas com IC, calibração, erros, torneio, limitações, LGPD e monitoramento.
- **Decisões de execução:** [`decisoes.md`](decisoes.md). Cada escolha com o motivo, da 1 à 43.
- **Experimentos:** `notebooks/14_experimentos.py` → `results.json: experimentos`.
- **Plano elevado:** `../02_Plano_Elevado.md`, fora do repo.
- **App:** Hugging Face Space **privado** "Vitaliza Mod 2 MBA" (`FelipeCordeiro/vitaliza-mod2-mba`), até o professor autorizar a publicação (decisão 32).
- **Código:** `github.com/felipeac18/vitaliza` (privado).
- **Entregáveis da S5:** `reports/s5/` (report A4 e mini deck; `arquivo_v1/` guarda a v1). ⏳ S10 em `reports/s10/`.

## Regras de honestidade

- Cruzamento aponta suspeito, não causa. Só a campanha (sorteio) e os experimentos permitem atribuir efeito.
- Efeito não significativo aparece oco, com "n.s."; Holm sobre todos os testes do notebook.
- Hipóteses levam a marca **[H]**; premissas aparecem como premissas.
- A heterogeneidade da campanha foi achada na análise, não pré-registrada. A S10 confirma com os experimentos E1 e E2 e com o holdout permanente.
- Todo número citado vem de `outputs/results.json` ou de `premissas.json`. Nada é digitado sem fonte.
