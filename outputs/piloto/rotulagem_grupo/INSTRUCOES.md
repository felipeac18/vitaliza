# Rotulagem manual do onboarding (issue #6)

As 50 respostas do piloto de extração estão divididas em quatro partes (`parte_1.csv` a `parte_4.csv`, 12 ou 13
respostas cada). Cada integrante pega uma parte, comenta na issue #6 qual pegou e preenche à mão.

**Regra principal:** não abra os arquivos `onboarding_50_rotulos_ia*.csv` nem `torneio_extracao_respostas.csv` antes de
terminar. O objetivo é ter um rótulo humano independente para medir o acerto da IA e do regex.

## Colunas para preencher

| Coluna | O que escrever |
| --- | --- |
| `manual_objetivo_categoria` | Uma categoria da tabela abaixo |
| `manual_tem_evento_com_prazo` | `true` se o objetivo cita um evento futuro com data que dá para saber; senão `false` |
| `manual_data_evento` | A data do evento no formato `AAAA-MM-DD`, a próxima depois de `respondido_em`; vazio se não houver |
| `manual_tipo_evento` | Um tipo da tabela abaixo; vazio se não houver evento |
| `manual_dias_por_semana_num` | Número de 0 a 7; vazio se não dá para saber |
| `manual_canal_conheceu` | Um canal da tabela abaixo |
| `rotulador` | Seu nome |
| `nota` | Opcional: dúvida ou justificativa curta |

## Categorias do objetivo

| Valor | Quando usar |
| --- | --- |
| `estetica` | Aparência ou peso: emagrecer, definir, ficar em forma |
| `saude` | Saúde clínica: colesterol, pressão, dor, ordem médica, sair do sedentarismo |
| `desempenho` | Desempenho esportivo: pace, tempo nos 10k, evoluir no treino |
| `social` | Treinar com amigos, parceiro(a), grupo ou colegas |
| `bem_estar` | Disposição, sono, ansiedade, saúde mental, desligar a cabeça |
| `evento` | Fala só de um evento futuro, sem outro motivo |
| `vazio` | Resposta ausente ou sem conteúdo (ok, kkkk, nada, emoji) |

## Tipos de evento

| Valor | Quando usar |
| --- | --- |
| `prova_corrida` | Prova de corrida: 5k/10k/21k como prova, meia, maratona |
| `desafio_bike` | Desafio ou pedal longo de bike, granfondo |
| `viagem` | Viagem, férias, praia, mochilão |
| `casamento` | Casamento (próprio ou de outra pessoa) |
| `formatura` | Formatura |
| `verao` | O verão como prazo |
| `outro` | Outro evento datado: festa, aniversário, apresentação, evento da empresa |

Meta de tempo nos 10k **não** é evento.

## Canal (como conheceu)

| Valor | Quando usar |
| --- | --- |
| `amigo` | Indicação de amigo, familiar ou grupo de corrida |
| `influenciador` | Perfil com @, stories ou cupom de influenciador |
| `anuncio` | Anúncio ou propaganda em rede social, sem @ |
| `busca_loja` | Pesquisou no Google ou na loja de apps |
| `empresa` | Convênio, benefício ou desconto da empresa |
| `outro` | Qualquer outra origem |
| `vazio` | Resposta ausente ou sem conteúdo |

## Depois de preencher

1. Faça commit da sua parte numa branch e abra um pull request referenciando a issue #6.
2. Quando as quatro partes estiverem prontas, rode `python tools/juntar_rotulos.py juntar`. O script confere cada valor
   e aponta o que precisa de correção.
3. Rode o notebook 09 de novo: ele passa a usar `onboarding_50_rotulos_grupo.csv` como referência quando o arquivo existe.
