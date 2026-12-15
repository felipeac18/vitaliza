# Revisão e aprovação da entrega final (Semana 10)

**Grupo 12 · MBA Inteli · Case Vitaliza · 15/12/2026**

A entrega final do case foi revisada e está **aprovada** por Felipe Cordeiro, em nome do Grupo 12.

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

Registradas em `decisoes.md`, números 126 a 133: leitura das personas, datas de nascimento-padrão, cobranças duplicadas, relatório da parcial, troca de "Ana" por "[NOME CLIENTE]", contas de teste e ratificação do registro de decisões.

## O que fica declarado como limite

Os limites conhecidos estão no model card (seção de limites) e no slide "Nove limites" da apresentação de Tecnologia. O principal: o acerto da extração do onboarding é medido contra rótulos feitos por IA; o protocolo de rotulagem por pessoas está pronto no repositório e roda antes do piloto; os rótulos humanos não entram nos números desta entrega.
