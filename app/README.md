---
title: Vitaliza Mod 2 MBA
emoji: 🏃
colorFrom: yellow
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---
# App Vitaliza (Marimo)

Aplicativo web preditivo-generativo do case Vitaliza (MBA Inteli, Módulo 2, Grupo 12). Ele faz duas coisas, na mesma tela:
**(1)** roda o modelo de churn de produção em Python e mostra o risco, os fatores e a decisão da regra para cada assinante;
**(2)** monta um prompt dinâmico (segmento + score + variáveis do cliente + oferta + guardrails), mostra-o na tela e chama uma API de GenAI
para escrever a mensagem de retenção no canal escolhido (e-mail, WhatsApp ou push).

Duas abas:
| Aba | O que tem |
|---|---|
| Capa | o que o app faz, como usar em três passos, a carteira inteira num gráfico (um quadradinho por assinante, cor = decisão, linhas tracejadas = cortes) e a cadeia dado → modelo → regra → IA → mensagem |
| Cliente | passo 1: escolher um assinante (três em destaque, busca, filtros, sorteio); passo 2: o resumo (quem é, onde está na carteira, risco, três fatores, decisão); passo 3: canal + **Gerar mensagem ao vivo**, com a mensagem ao lado do prompt montado |

O que saiu do app (validação do modelo, corte do cupom, ROI) está nas apresentações e no model card; a versão anterior, de cinco abas, fica arquivada fora do repositório.

## Como a mensagem é escrita (redação v4, `vitaliza/redacao.py`)
1. **Rascunhos**: o redator (GPT-6 Luna) recebe o guia de redação e o prompt do cliente e devolve duas versões, com ângulos diferentes, em JSON estrito.
2. **Conferência**: regras automáticas de marca, oferta, números, canal, estilo e gancho do segmento (determinísticas, sem IA).
3. **Revisor**: outra família de modelo (Gemini Flash Lite) dá nota de 1 a 5 e veta culpa, pressão ou dado sensível (a oferta definida pela regra, como o cupom de 30%, não conta como dado sensível). Se ele falhar, entram os revisores reserva (GPT-6.1 Terra e Claude Haiku 5.5), também com retenção zero de dados.
4. **Entrega**: vai a melhor nota. Se a conferência reprova os dois rascunhos, ou se o revisor veta ou dá nota abaixo de 3, o redator reescreve com esses motivos (até 4 tentativas); só depois disso entra o texto-padrão seguro.

A regra decide quem recebe, o canal e a oferta. A IA só escreve. `[NOME CLIENTE]` marca o lugar do primeiro nome (o data room não traz nomes).

## Rodar local
```
pip install -r requirements.txt          # marimo 0.25.2 pinado; anywidget para os painéis
python ../tools/export_app_data.py       # gera app/data/ a partir de outputs/ (rode de novo quando o results.json mudar)
marimo run app.py                        # http://localhost:2718   (ou: marimo edit app.py)
python ../tools/qa_app.py                # QA com Playwright: as duas abas, troca de cliente e de canal, modo demo, erros de console
```
Sem `OPENROUTER_API_KEY` o botão roda em **modo demonstração**: não chama nada e não gasta nada. Com chave: 8 gerações por sessão e teto de
US$ 0,50 por dia (log em `app/custos_app.jsonl`); cada geração custa cerca de US$ 0,001. Docker (igual ao Space): `docker build -t vitaliza-app . && docker run -p 7860:7860 vitaliza-app`.

## Dados (`app/data/`, gerados por `tools/export_app_data.py`; nenhum número é digitado no app)
`app/data/` são dados derivados do case e ficam **fora do git**: quem clonar roda `python tools/export_app_data.py` (precisa do `outputs/`), e o Space recebe a pasta por upload.
Sem `app/data/`, os testes do app são pulados. Arquivos: `results_app.json` (recorte do `outputs/results.json`), `carteira_app.parquet` (decisão + variáveis + matriz do modelo),
`lgbm.txt` + `modelo_app.json` (modelo leve), `mensagens.parquet` (pré-geradas em lote), `fontes.css`, logos e `manifesto.json`.
`mensagens.parquet` não é reproduzível só com o repositório (geração paga): fica o arquivo atual, ou `--space` baixa a versão do Space `FelipeCordeiro/vitaliza-mod2-mba`.

## Arquitetura
`app.py` só orquestra células marimo (só a aba aberta é calculada; `mo.stop`). Lógica em `vitaliza/`:
- `dados.py` carga; `formatos.py` pt-BR; `componentes.py` blocos HTML; `custom.css` estilos.
- `widgets.py` + `js/*.js|css`: painéis **anywidget** (seletor de cliente, seletor de canal, gráfico da carteira, botão da capa). O Python manda os dados uma vez e o navegador desenha.
  O gráfico da carteira é canvas plano, sem biblioteca: desenha uma vez, só redesenha quando algo muda e respeita "reduzir movimento".
- `prompt.py` monta o prompt dinâmico e o desenha em blocos; `redacao.py` é o pipeline de escrita; `genai.py` aplica os tetos; `risco.py` faz o score ao vivo (LightGBM + Platt).
- `telas/`: `capa`, `ficha`, `rodape`.
- `llm.py`, `mensagens.py`, `redacao.py`: cópias geradas de `src/vitaliza/` (não editar aqui; um teste confere que `redacao.py` é igual).

## Testes
`PYTHONPATH=src pytest -q tests` (o do app: `tests/test_app_modulos.py`: prompt por segmento, score e canal; geração com API simulada; tetos; telas; gráfico da carteira).

## Mensagens pré-geradas
`python tools/pregerar_mensagens_v2.py` gera (com `OPENROUTER_API_KEY`, teto total de R$ 11,00 (US$ 2,00), log em `outputs/custos_genai_v2.jsonl`) as mensagens da política v2 com o
prompt dinâmico (segmento + score + percentil + variáveis + oferta permitida + guardrails): todo o teste do cupom, os testes de CS e WhatsApp e uma amostra estratificada
(segmento × fase) da cobertura; quem está nos braços de WhatsApp ou ligação ganha também o texto desse canal. Grava `outputs/cache/mensagens_30_09_v2.parquet` e a seção
`genai_v2` do results.json; depois, `python tools/export_app_data.py`. Os demais clientes veem, na ficha, o "modelo de mensagem do segmento" (texto-padrão seguro por oferta × canal).

## Verificação das mensagens
- As mensagens pré-geradas passam por guardrails determinísticos e por um verificador de culpa e voz (LLM de outra família, Gemini Flash Lite); o tom varia entre variantes compatíveis com o segmento.
