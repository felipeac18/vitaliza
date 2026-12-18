# Revisão e aprovação da entrega final (Semana 10)

**Grupo 12 · MBA Inteli · Case Vitaliza · 15/12/2026**

A entrega final do case foi revisada e está **aprovada pelo Grupo 12**: Felipe Cordeiro, Luca Gatti, João Henrique Leão e Allan Serapião. Cada integrante confirmou a aprovação no grupo de mensagens do time em 18/12/2026. A revisão inicial foi feita por Felipe Cordeiro em 15/12; a revisão detalhada de Luca Gatti está na seção "Revisão de cada integrante".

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

Registradas em `decisoes.md`, números 126 a 135: leitura das personas, datas de nascimento-padrão, cobranças duplicadas, relatório da parcial, troca de "Ana" por "[NOME CLIENTE]", contas de teste e ratificação do registro de decisões.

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

## O que fica declarado como limite

Os limites conhecidos estão no model card (seção de limites) e no slide "Nove limites" da apresentação de Tecnologia. Sobre a extração do onboarding: o gabarito foi gerado com apoio de IA em trabalho conduzido por Felipe Cordeiro junto com o assistente; Felipe acompanhou, revisou e aprovou o conjunto em nome do grupo (decisão 134). Uma rotulagem independente por várias pessoas, com o protocolo que está no repositório, fica como reforço para o piloto.
