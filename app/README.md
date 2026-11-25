---
title: Vitaliza Mod 2 MBA
emoji: 🏃
colorFrom: yellow
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---
# App Vitaliza v2 (Marimo)

Aplicativo web preditivo-generativo do case Vitaliza (MBA Inteli, Módulo 2): **(1)** roda o modelo de churn de produção em Python e mostra o
risco, os fatores e a decisão de cada cliente; **(2)** monta um prompt dinâmico (segmento + score + variáveis do cliente + oferta + guardrails),
mostra-o na tela e chama uma API de GenAI para o texto de retenção (modo demo sem chave). Visual novo, na direção de arte `DIRECAO_DE_ARTE.md` §5.

Cinco abas, cada uma com uma pergunta:
| Aba | Pergunta | O que mostra |
|---|---|---|
| 1 · Carteira | Quem recebe o quê neste ciclo? | pelotão animado (14.753 pontos, 5 passos), 3 cortes, silêncio, holdout, tetos e orçamento, decisão por público |
| 2 · Ficha do cliente | Por que este cliente e o que dizer? | os 3 clientes-fio + busca; score ao vivo, percentil, top-3 SHAP em linguagem simples, segmento/persona/fase, decisão e limite; **prompt montado em blocos coloridos**; mensagem; "gerar ao vivo" |
| 3 · O corte | Onde cortar o cupom? | slider de corte no navegador (precisão, recall, % dos ativos, matriz em pessoas e R$, lucro, curvas), 3 cortes lado a lado, payoff |
| 4 · O modelo | O modelo é confiável? | AUC por dobra vs baselines, ROC, matriz por dobra, calibração, SHAP agrupado, erros, limites |
| 5 · ROI | Quanto rende? | conta de 5 linhas, regra econômica × score, cenários, incerteza, KPIs com meta e gatilho, custo de IA |

## Rodar local
```
pip install -r requirements.txt          # marimo 0.25.2 pinado (testado local com 0.26); anywidget para os painéis
python ../tools/export_app_data.py       # gera app/data/ a partir de outputs/ (rode de novo quando o results.json mudar)
marimo run app.py                        # http://localhost:2718   (ou: marimo edit app.py)
python ../tools/qa_app.py                # QA com Playwright: 5 abas, slider, troca de cliente, modo demo, tempos, erros de console
```
Sem `OPENROUTER_API_KEY` o botão "Gerar ao vivo" roda em **modo demo**: não chama nada e não gasta nada. Com chave: 5 gerações por sessão e
US$ 0,50 por dia (log em `app/custos_app.jsonl`). Docker (igual ao Space): `docker build -t vitaliza-app . && docker run -p 7860:7860 vitaliza-app`.

## Dados (`app/data/`, gerados por `tools/export_app_data.py`; nenhum número é digitado no app)
**Reprodutibilidade:** `app/data/` soma 5,7 MB (3,8 MB de parquet, 0,7 MB do widget 3D) e fica **versionado** (o `.gitignore` abre exceção para `app/data/`), então quem clonar roda
`marimo run app/app.py` e os testes do app sem o data room (eles rodam no CI; `marimo` e `anywidget` estão no `requirements.txt` da raiz). `VITALIZA_2D=1` força o painel 2D no lugar da régua 3D.

`results_app.json` (recorte do `outputs/results.json`: politica_v2, threshold, validacao, clientes, roi_v2, genai...), `grade_cortes.json` (grade
do slider, calculada da dobra de 31/07 com as funções do notebook 17 e conferida contra `threshold.matriz_confusao_t_star`), `carteira_app.parquet`
(decisão v2 + variáveis + matriz do modelo), `lgbm.txt` + `modelo_app.json` (modelo leve), `mensagens.parquet` (pré-geradas), `fontes.css`
(Archivo e JetBrains Mono embutidas), logos, `manifesto.json`. Se o núcleo regravar o `results.json`, basta rodar o export: as telas leem por chave
(ex.: `roi_v2.regime` aparece sozinho na aba 5 quando existir). `mensagens.parquet` não é reproduzível só com o repo (geração paga): fica o arquivo
atual, ou `--space` baixa a versão do Space `FelipeCordeiro/vitaliza-mod2-mba`.

## Arquitetura
`app.py` só orquestra células marimo (só a aba aberta é calculada; `mo.stop`). Lógica em `vitaliza/`:
- `dados.py` carga e estado do pelotão; `formatos.py` pt-BR; `tema.py` tokens; `componentes.py` blocos HTML; `custom.css` estilos.
- `widgets.py` + `js/*.js|css` painéis **anywidget** (pelotão e slider do corte): o Python manda os dados uma vez, o navegador anima; zero ida ao servidor por quadro.
- `prompt.py` monta o prompt dinâmico (reusa `mensagens.montar_prompt`) e o desenha em blocos; `genai.py` chamada ao vivo com tetos; `risco.py` score ao vivo (LightGBM + Platt).
- `telas/`: `carteira`, `ficha`, `corte`, `modelo`, `roi`, `rodape`. Tela nova = módulo + célula + aba.
- `llm.py`, `mensagens.py`: cópias geradas de `src/vitaliza/` (não editar aqui).

## Slot do widget 3D do palco
`palco.py` procura `app/data/widget_carteira.mjs` (saída de `palco/montar.py`). Se existir, ele substitui o painel 2D das abas 1 (e pode ser reusado na 3).
Contrato: módulo ESM `export default { render({ model, el }) }` que lê os traitlets `dados` (`{n, score[], flags[], publico[]}`, bits em `dados.BIT`),
`textos` (passos e rótulos) e `passo`. Sem o arquivo, o app usa o 2D animado (`js/pelotao.js`), que prova as mesmas frases.
Gerar: `python palco/montar.py --widget` (grava `palco/saida/widget_carteira.mjs` e copia para `app/data/`; 0,74 MB, three r170 embutido, sem CDN). O módulo traz o
2D embutido: sem WebGL (ou contexto perdido) ele cai sozinho no painel 2D. Renderiza sob demanda (laço parado em repouso, DPR ≤ 1,5). Suba o `.mjs` junto com os
dados para o Space (`hf upload`). A legenda da régua 3D (`palco/app_widget/widget3d.js`) ainda usa a classificação anterior dos blocos de "sem contato" e do bloco de testes;
o painel 2D já separa R parado, controle do religamento, mensais parados e abaixo do corte.

## Testes
`PYTHONPATH=src pytest -q tests` (o do app: `tests/test_app_modulos.py`, inclui conferência da grade contra o contrato, prompt dinâmico, geração ao vivo com mock e slot 3D).

## Mensagens pré-geradas
`python tools/pregerar_mensagens_v2.py` gera (com `OPENROUTER_API_KEY`, teto total de US$ 2,00, log em `outputs/custos_genai_v2.jsonl`) as mensagens da política v2 com o
prompt dinâmico (segmento + score + percentil + variáveis + oferta permitida + guardrails): todo o teste do cupom, os testes de CS e WhatsApp e uma amostra estratificada
(segmento × fase) da cobertura; quem está nos braços de WhatsApp ou ligação ganha também o texto desse canal. Grava `outputs/cache/mensagens_30_09_v2.parquet` e a seção
`genai_v2` do results.json; depois, `python tools/export_app_data.py`. Os demais clientes veem, na ficha, o "modelo de mensagem do segmento" (texto-padrão seguro por oferta × canal).

## Pendências conhecidas
- O verificador de culpa e voz da pré-geração é um LLM barato (Gemini Flash Lite), porque o Jev (`TYPESAFE_API_KEY`) não estava disponível; o tom foi por rodízio entre as variantes
  compatíveis. Refazer com o Jev quando a chave existir muda só o verificador (`verificar` e `tom_de` no script).
- Marimo do Docker está pinado em 0.25.2 e o app foi testado em 0.26; validar o build no Space (anywidget).
