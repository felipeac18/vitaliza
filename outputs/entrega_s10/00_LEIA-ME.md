# Vitaliza · Entrega da Semana 10

**Grupo 12 · MBA em IA e Dados · Inteli · Módulo 2**
Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião

> **A recomendação em uma frase:** agir antes do cancelamento com um score e três cortes. O desafio gratuito vai para quase toda a base, o cupom só para o topo do mensal, onde a precisão paga o desconto, e quem o contato acorda fica em silêncio. Experimentos com holdout medem o efeito antes de qualquer escala.

## Comece pelo vídeo
[Vídeo-resumo (10 min 41 s)](Vitaliza_Video_Resumo.mp4): o case, a solução, o racional e o app em uma passada só. Serve às duas trilhas. A narração usa voz sintética (IA).

Depois, abra o **app**: [https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba](https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba). É o mesmo app para Negócios e Tecnologia: escolha um assinante, veja o risco, o motivo e a decisão, e gere a mensagem ao vivo (e-mail, WhatsApp ou push).

## Como abrir
Todos os arquivos `.html` são **autocontidos**: abrem com duplo clique, sem internet. O Google Drive não mostra HTML na pré-visualização. **Baixe o arquivo** ou use os links hospedados.

| Trilha | Arquivo | O que é |
|---|---|---|
| Negócios | [Board Deck](Trilha%20de%20Negocios/Vitaliza_Board_Deck.html) | **Artefato 2 · Board Deck** (6 slides + anexos A–F): a decisão e o pedido ao Conselho. Use as setas para avançar, M para o mapa, N para as notas e ? para a origem de cada número |
| Negócios | [Plano de Intervenção](Trilha%20de%20Negocios/Vitaliza_Plano_de_Intervencao.html) | **Plano de Intervenção de Risco (Churn)**, resumo executivo de 3 páginas: pessoas e segmentos, playbook com hipótese e refutação, testes, ROI, KPIs e cronograma |
| Negócios | [Modelo de ROI (Excel)](Trilha%20de%20Negocios/Vitaliza_Modelo_de_ROI.xlsx) | **Modelo de ROI** com fórmulas vivas: seletor de cenário, premissas com fonte, KPIs e checks contra o Python |
| Negócios e Tecnologia | [App no Hugging Face](https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba) | **Aplicativo Web Preditivo-Generativo** (Marimo), em duas abas: a capa explica o que ele faz; na aba Cliente você escolhe um assinante, vê risco, motivo e decisão, e gera a mensagem ao vivo com o prompt dinâmico à vista |
| Tecnologia | [Demonstração do app (vídeo)](Trilha%20de%20Tecnologia/Vitaliza_App_Demonstracao.mp4) | Gravação de 2 min 14 s do app em uso: capa, escolha do cliente, resumo, troca de canal e geração ao vivo |
| Tecnologia | [Apresentação da Tecnologia](Trilha%20de%20Tecnologia/Vitaliza_Apresentacao_Tecnologia.html) | **Apresentação executiva da Tecnologia**: pipeline, validação, matriz de confusão, trade-off, SHAP, prompt e arquitetura |
| Tecnologia | [Model card](Trilha%20de%20Tecnologia/Vitaliza_Model_Card.html) | **Model card**: uso, dados, validação temporal, métricas, erros, limitações e LGPD |
| Tecnologia | [Notebooks executados (índice)](Trilha%20de%20Tecnologia/Notebooks/index.html) | Notebooks executados (01–23) em HTML, com índice |
| Tecnologia | [Repositório no GitHub](https://github.com/felipeac18/vitaliza) | Código, testes, decisões e histórico de revisão do grupo. Cópia em zip: [Código-fonte](Trilha%20de%20Tecnologia/Vitaliza_Codigo_Fonte.zip), sem dados brutos |

**Se um link pedir login:** os HTMLs desta pasta funcionam sozinhos, e [Demonstração do app (vídeo)](Trilha%20de%20Tecnologia/Vitaliza_App_Demonstracao.mp4) mostra o app funcionando, com a geração ao vivo.

**Links**

- [App no Hugging Face](https://huggingface.co/spaces/FelipeCordeiro/vitaliza-mod2-mba)
- [Repositório no GitHub](https://github.com/felipeac18/vitaliza)
- [Entregáveis hospedados (HTML)](https://huggingface.co/spaces/FelipeCordeiro/vitaliza-s10-entregaveis)

## Mapa da rubrica
| Critério (peso) | Onde está a evidência |
|---|---|
| **Negócios · Segmentação e Estratégia (40%)** | Plano executivo, p. 1 (pessoas e segmentos primeiro), §1 (playbook por segmento: driver [H] com métrica e critério de refutação, oferta, canal e quem fica de fora) e §2 (experimentos E1–E5 e holdout, com poder estatístico e gates). Board Deck, slides 2 e 4. Notebook 20 (drivers testados) |
| **Negócios · Racional Financeiro (40%)** | Excel (abas Capa, Premissas, Cortes, P&L, Cenários, Payoff, KPIs e gates, Fluxo de caixa, Checks e Base). Plano executivo §3 e §4 (ROI em linhas, cenários, KPIs com meta e gatilho). Board Deck, slide 5 (custo do projeto, payback e cenário pessimista explícitos) |
| **Negócios · Alinhamento Ambidestro (20%)** | Plano executivo §6 (segmento → briefing → prompt → medida). Board Deck, slide 5 (cadeia dado → resultado) e anexo D. App, aba Cliente |
| **Tecnologia · Modelo Preditivo (40%)** | App, aba Cliente. Apresentação da Tecnologia, slides 2–5 (validação temporal em 3 dobras, AUC, matriz de confusão, trade-off precisão × recall, SHAP agrupado, análise de erros). Model card. Notebooks 17–19 |
| **Tecnologia · Integração Preditivo-Generativo (40%)** | App, aba Cliente (prompt montado em blocos com segmento, score e variáveis do cliente; geração ao vivo com guardrails). Apresentação da Tecnologia, slide 6 |
| **Tecnologia · Adequação ao Problema (20%)** | App (duas abas, em linguagem para quem não é técnico). Código modular e testado (README do repositório). Apresentação da Tecnologia, slides 7–8 |

## Como os números se amarram
Todo número do Board Deck, do Plano, do Excel, do app e do model card vem de um único arquivo, `outputs/results.json`, gravado pelos notebooks (o 21 reúne os números canônicos). O Excel confere o próprio resultado contra o Python na aba Checks. A base é o enunciado com os dados entregues (14.753 pagantes em 30/09, CAC de R$ 118).

## Privacidade e uso de IA
- **Dados de saúde:** lesão não entra no score nem no texto das mensagens (LGPD, art. 11).
- **Idade e gênero:** não decidem nenhuma ação.
- **Chamadas de GenAI:** passam pelo OpenRouter com zero retenção de dados.
- **Registro de uso de IA:** está no Anexo B do Board Deck.
- **Narração:** o vídeo-resumo usa voz sintética.
- **Nomes:** o data room não traz nomes; nas mensagens, [NOME CLIENTE] marca o lugar do primeiro nome.
