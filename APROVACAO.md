# Revisão e aprovação da entrega final (Semana 10)

**Grupo 12 · MBA Inteli · Case Vitaliza · 15/12/2026**

A entrega final do case foi revisada e está **aprovada pelo Grupo 12**: Felipe Cordeiro, Luca Gatti, João Henrique Leão e Allan Serapião. Cada integrante confirmou a aprovação no grupo de mensagens do time em 18/12/2026. A revisão inicial foi feita por Felipe Cordeiro em 15/12; as revisões de Luca Gatti (18/12), João Henrique Leão (19/12) e Felipe Cordeiro (19/12, fechamento) estão na seção "Revisão de cada integrante".

## O que foi revisado

| Entregável | Onde está |
|---|---|
| Board Deck (Negócios) | `reports/s10/` · pasta "Trilha de Negocios" |
| Plano de Intervenção, 3 páginas (Negócios) | `reports/s10/plano_exec/` |
| Modelo de ROI em Excel (Negócios) | `tools/excel_roi_s10.py` |
| Apresentação de Tecnologia | `reports/s10/` · pasta "Trilha de Tecnologia" |
| Model card | `docs/MODEL_CARD.md` |
| 23 notebooks com índice | `notebooks/` |
| App (Capa e Cliente, mensagem ao vivo) | `app/` · Hugging Face `FelipeCordeiro/vitaliza-mod2-mba` |
| Vídeo-resumo e LEIA-ME | pasta de entrega no Drive |

## Como foi conferido

- Testes automáticos do repositório passando (CI verde no PR 12).
- Todo número dos entregáveis sai por chave de `outputs/results.json`; nada digitado à mão.
- Decks, Plano, model card e app conferidos por captura de tela; app testado no ar.
- Só o case original: 14.753 pagantes do enunciado.

## Decisões do grupo fechadas nesta revisão

Registradas em `decisoes.md`, números 126 a 137: leitura das personas, datas de nascimento-padrão, cobranças duplicadas, relatório da parcial, troca de "Ana" por "[NOME CLIENTE]", contas de teste, ratificação do registro de decisões, redação ao vivo do app (135 e 136) e rótulos humanos como referência da extração do onboarding (137).

## Revisão de cada integrante

### Luca Gatti · 18/12/2026

Revisei, com apoio do assistente de código (ver `AGENTS.md`), os PRs 12 a 19, com um comentário em cada um dizendo o que conferi:

- CI verde em todos; testes rodados localmente na `main` (347 passaram, 6 pulados por cache ausente).
- Board Deck: segmentos abrem pelos assinantes (slide 2) e a cadeia dado → previsão → ação → mensagem → resultado está no slide 5.
- App: toda chamada de LLM, inclusive as dos revisores reserva, usa retenção zero (`PROVEDOR_ZDR`); nenhuma chave de API no repositório.
- Não assisti ao vídeo-resumo nem abri o app publicado.

Também sou autor das frentes 1, 2, 5 e 6 do plano da entrega final (PRs 8 a 11) e dos rótulos manuais da parte 1 do onboarding (PR 20).

**Aprovo a entrega com três ressalvas:**
1. A decisão 126 diz "ar livre e indoor separados" e a seção 6 do notebook 23 diz que "continuam fundidos na Rotina firme": um dos dois precisa ser corrigido.
2. O `outputs/results.json` não tinha as seções `perfil_assinantes` e `robustez_kmeans`: resolvido no PR 20.
3. Rótulos de referência da extração: as 50 respostas foram rotuladas por mim, à mão, e a entrega passa a citar essa referência (PR 20, decisão 137; regex 0,88 [0,76; 0,94], empatado com o GPT). Falta só regerar os HTML dos decks, que dependem da pasta de logos fora do repositório.

### João Henrique Leão · 19/12/2026

Revisão da trilha de Negócios, feita com apoio do Claude a meu pedido. Li as conclusões e as endosso.

O que foi conferido:
- Plano de Intervenção, Board Deck e Modelo de ROI.
- Pedido ao Conselho, payback (mês 8) e gates (S10 segurança, S14 valor) coerentes entre Plano e Deck.
- Excel recalculado: sem erro de fórmula, 375 de 375 checks OK, números da capa iguais aos do Plano.
- Não revisei notebooks, app nem vídeo.

Aprovo com três ressalvas, todas de redação do Plano:
1. O efeito de 3,5 p.p. do desafio sustenta o cenário base, mas não é significativo após a correção para múltiplos testes (decisão 29). O Plano deveria dizer isso ao lado do número.
2. A precisão do cupom aparece como 48,8% e 43,7% sem explicação. O model card explica (histórico x carteira de 30/09); falta uma linha no Plano.
3. O viés de calibração (3,4 p.p.) já está acima do gatilho de 2 p.p. O model card trata como rotina; o Plano deveria avisar a diretoria.

*(Texto do comentário do João no PR 21, incluído aqui a pedido dele.)*

### Felipe Cordeiro · 19/12/2026 · fechamento

Revisei e aprovo a entrega final, inclusive os PRs 20 e 21 e as revisões do Luca e do João. No fechamento (PR 22):
- **Ressalva 1 do Luca (decisão 126):** corrigida. O certo é o que diz o notebook 23: ar livre e indoor continuam fundidos na Rotina firme (no notebook 04, o k = 5 tem os dois grupos e a Ward os junta).
- **Ressalva 3 do Luca:** decks regerados; o slide 1 e o de limites da apresentação de Tecnologia e o apêndice B do Board Deck passam a citar 88% contra rótulo humano.
- **Ressalvas do João:** aplicadas no Plano, que continua com 3 páginas: o efeito de 3,5 p.p. aparece como não significativo após Holm (p = 0,09), com o holdout medindo de novo; a precisão do cupom diz 48,8% no histórico e 43,7% esperada na carteira de 30/09; e o Plano avisa que o viés de 3,4 p.p. passa do gatilho de 2 p.p. e manda recalibrar antes do primeiro envio.
- App de mensagens ao vivo testado no Hugging Face em 15/12 (decisão 136): 36 de 36 escritas pela IA, sem texto-padrão nem revisão humana.

## O que fica declarado como limite

Os limites conhecidos estão no model card (seção de limites) e no slide "Nove limites" da apresentação de Tecnologia. Sobre a extração do onboarding: a referência são rótulos feitos à mão por um integrante (Luca Gatti) nas 50 respostas, sem ver os rótulos da IA (decisão 137). Falta uma segunda pessoa para medir a concordância entre rotuladores.
