# Palco · decks da S10 (Board Deck e Tecnologia)

Direção: `Entregaveis Semana 10\DIRECAO_DE_ARTE.md` ("O Pelotão"). Regra do cliente que prevalece (25/11): **todo movimento é a explicação**. Proporção vira ícones contáveis; a nuvem inteira só aparece quando o assunto é a base ou a distribuição. Nenhum número é digitado à mão.

## Como montar (offline, sem Node)
```
cd Suporte\vitaliza\palco
python dados\montar_dados.py      # results.json + carteira_v2 + arena_teste → numeros.json, series.json, carteira.bin, teste.bin
python montar.py --posters        # saida\Board_Deck_Vitaliza.html e saida\Tecnologia_Vitaliza.html (com pôsteres embutidos)
python qa\qa_visual.py            # capturas 1920 e 1366, pranchas, qa_report.json e QA.md
python qa\captura_ensaio.py       # ensaio de vídeo: 10 s da régua → qa\ensaio_s4.mp4 (mede qps)
```
- Se o núcleo regravar `results.json`, basta rodar as três primeiras linhas. Chave ausente vira um marcador âmbar visível (`.falta`) e aparece em `saida\build.json`.
- Derivados (`deriv.*`) são contas simples sobre chaves do `results.json`, com a fórmula gravada em `numeros.json → _formulas` e visível no modo auditoria (tecla ?). Números externos (`ext.*`) vêm de `dados\externos.json` e levam [ext] no slide.
- Gráficos 2D são gerados no build a partir das chaves (`graficos.py`, macro `[[grafico nome passo]]`). Os números do texto usam `{{chave|formato}}`; acrescentar `|conta` faz o número contar na tela e `|svg` imprime texto puro dentro de um SVG.

## Arquitetura
- `nucleo\`: `tl.js` (linha do tempo pura), `mundo.js` (renderizador, paradas no V, chão, rota, câmera com deslocamento de janela), `pelotao.js` (um `Points` por população, com shader de esfera impostora, pessoinha e anel; formação = par de quadros), `solidos.js`, `deck.js` (linha do tempo global: slides + viagens de 1.600 ms; `VTZ.seek(T)`), `hud.js` e `queda.js` (N1/N2 por tempo de quadro; N3 = pôsteres quando não há WebGL ou o contexto cai duas vezes).
- `scenes\`: uma cena por arquivo, cada uma com `passos`, `seek(t)` puro, `entrada()/saida()` (quadros da viagem) e `ancoras()` (rótulos DOM presos ao 3D). `_comum.js` guarda estados (cor + forma), grupos e a régua.
- `conteudo\board\*.html` e `conteudo\tec\*.html` guardam um parcial por slide. `data-passo` marca o plano em que o elemento entra; `data-ate` faz sair; `data-esmaece` apaga para 30% (rótulo de um passo anterior); `data-chip` volta ao plano.
- Navegação: → / espaço / clique avança · ← volta (refaz o caminho) · 0–8 pula · F tela cheia · M mapa · N notas · P automático · ? origem dos números · âncora `#s4.3`.

## Mapeamento por cena: o que o espectador entende
| Slide · cena | O que o espectador entende | Mapeamento visual |
|---|---|---|
| Capa · `largada` | os 14.753 pagantes recebem três respostas | 1 ponto = 1 assinante; verde = desafio; sol maior e elevado = cupom no topo do mensal; anel coral afundado = silêncio; cinza = sem contato. Cada frase do subtítulo acende o seu grupo |
| 1 · `duas_portas` | de cada 100, 6,6 saem por mês; de cada 100 saídas, 67 vão pela loja, onde não há tela | 10×10 pessoinhas = 100 assinantes; coral = sai (contorno = fração); zoom: 1 pessoinha = 1% das 3.389 saídas; porta acesa = site; porta escura = loja (passam apagadas e só ficam coral depois); comprimento do bloco = quantos |
| 2 · `valor_risco` | grupos com riscos diferentes; o mesmo risco pede reações opostas | 1 ponto = 1 assinante; disco = grupo (área = pessoas), x = risco médio, profundidade = R$ em risco. Depois, duas grades de 100 (anual ativo × parado, proporções de ago/26): a lâmina verde = o contato; viram verdes os que ficaram por causa dele; caem os que saíram por causa dele; cerca coral = não acordar |
| 3 · `alcance` | reagir só toca quem sai pelo site; agir antes toca quase todos; B rende cerca de 3× | as mesmas 100 saídas em duas raias; vidro branco = tela do site (raia A); vidro verde = contato antes do aviso (raia B); contorno = holdout; pilares = R$ por ciclo (faixa = incerteza) |
| 4 · `regua` | o mesmo score ordena todos e dá três respostas | 1 ponto = 1 assinante; x = score; altura da pilha = pessoas; raias = mensal / anual ativo / parados; vidro verde = corte do desafio; vidro sol = corte do cupom (varre 0,60 → 0,10 → 0,30 enquanto o lucro conta); anel afundado = silêncio; pinos = clientes reais |
| 5 · `conta` | as saídas evitadas viram retidos, e a receita deles paga o custo | 1 ponto = 1 contatado; à frente = saídas evitadas (valor esperado); 1 tijolo = 1 retido (R$ por retido); pilar coral = custo; pilar azul = líquido; cenários mexem só no número de evitadas |
| 6 · `foto_filme` | a persistência é a premissa que mais pesa; o holdout mostra antes | tornado 2D (barra = variação do lucro; ponta = segue/encolhe/para); 100 pessoinhas = saídas evitadas, acesas = continuam 12 meses (φ desliza 1 → 0,25 → base, o lucro conta) |
| Contracapa · `chegada` | o caminho percorrido; a decisão no fim | pino = cada parada do argumento; rota = ordem; anel = decisão (semana do holdout) |
| Anexo C · `clientes` | o mesmo score leva a três decisões | régua do Slide 4; a câmera visita os três pinos |
| Anexos A, B, D, E e F | tabelas 2D | linhas entram em sequência; sem 3D, porque não há mapeamento |
| T0 · `relevo` | o modelo sabe quando se calar | altura = score; anéis afundados = parados em silêncio |
| T1, T2, T6, T7, T8 | pipeline, dobras, prompt, planta, limites | 2D animado com propósito: cada caixa acende o seu número; o muro do corte; AUC com IC por dobra; slots do prompt; dutos; limites com selo |
| T3 · `confusao` | ao baixar o corte pega-se mais de quem saiu e também mais de quem ficou; no corte do cupom, o erro tem preço | 1 ponto = 1 cliente do teste (rotulado); raia da frente = saiu, de trás = ficou; o vidro varre e a ROC se traça ao vivo com as frações acesas (IPW); 2×2 = os mesmos pontos do mensal no corte; pilares = R$ por célula |
| T4 · `precisao` | um corte por ação; quem arrasta vê precisão, recall e lucro | régua da carteira com três vidros (desafio, CS, cupom); controle desliza o vidro do cupom e as leituras esperadas recalculam |
| T5 · `enxame` | o calendário diz quando, o comportamento diz por quê | fileira = grupo do fator nº 1 de cada cliente; x = o quanto ele empurra o risco; a fileira do calendário apaga ("o CRM não move") |

## Medidas desta versão
- Tamanho: veja `saida\build.json` (alvo ≤ 6 MB). Primeiro quadro, erros, piso de fonte, contraste, sobreposições e determinismo estão em `qa\QA.md` e `qa\qa_report.json`. Pranchas: `qa\prancha_board_1920.png`, `qa\prancha_board_1366.png`, `qa\prancha_tec_1920.png` e `qa\prancha_tec_1366.png`.
- Última rodada (25/11): Board 2,81 MB, Tecnologia 2,31 MB (com os pôsteres). Primeiro quadro: 0,2–0,7 s. Zero erro de console, zero requisição externa com a rede bloqueada. Nenhum texto abaixo de 20 px no palco, nenhum contraste abaixo de 4,5:1, nada fora do palco, nenhuma sobreposição de rótulo. Os 8 marcadores âmbar do Anexo A são esperados.
- Determinismo: `seek(t)` repetido dá o mesmo estado (uniformes e câmera) e a mesma imagem com tolerância de 2/255, que é o arredondamento do driver, em 5 de 5 instantes nos dois decks. A primeira visita a uma cena sobe buffers e programas; por isso o QA faz um aquecimento antes de comparar.
- Ensaio de captura: 300 quadros (10 s) em 25,3 s, ou seja 11,8 quadros capturados por segundo, em 1920×1080 com GPU (meta ≥ 8).

## Pendências
- **Diário (Anexo A):** "quem defendeu" fica em âmbar (`diario.quem.1..8`) até o grupo preencher. Para isso, crie as chaves no `results.json` ou em `dados\externos.json` (`diario`).
- **Mensagem do app (Slide 5, Anexo D, T6):** o exemplo real (`genai.exemplos_reais.E1B_cupom`) é do cliente u_0ef1b183. O cliente-fio novo do cupom é `clientes.lista[0]`. Para o slide mostrar a mensagem dele, regenere a mensagem do cliente-fio e grave-a em `genai.exemplos_reais`.
- **Cronograma:** a semana 10 é só gate de segurança; a decisão do holdout é na semana `experimentos_v2.cronograma.5.semana` (14). O pedido do Slide 4 e a contracapa já dizem isso.
- **Links:** Space e repositório ainda são privados. Os QR codes não entraram, porque não há biblioteca offline instalada.
- **Fora desta entrega:** os planos 6c ("foto, não filme" em 3D) e as cenas `planta`/`neblina` em 3D ficaram em 2D, como prevê a ordem de corte da direção (§7.7).
- **Contas da cena:** os blocos da matriz de confusão (T3) contam pessoas do teste sem reescala; os R$ vêm de `validacao.confusao.cupom.C` (reescalados para a carteira), e o rodapé diz isso.

## Lições (para a próxima vez)
- Chaves de número dentro de JS precisam ser literais (`VTZ.num('a.b.c')`), porque o build só embute as chaves que encontra no texto. Com uma chave montada por template string, o pilar da conta ficou zerado. Melhoria: o QA agora mostra número zerado na cena (pilar vazio) na prancha. O próximo passo é o `montar.py` avisar quando houver `num(\`` com template.
- O núcleo renomeou chaves no meio do trabalho (onda → ciclo). Trocar por localizar/substituir nos parciais levou 2 minutos, porque nenhum número estava digitado. Repita isso: só chaves, nunca texto com número.
- Rótulos DOM presos ao 3D colidem quando duas âncoras caem perto (pinos com scores próximos). Use `data-dx/data-dy` por rótulo e `data-esmaece` para os de passos anteriores; o QA lista as sobreposições.
- `setViewOffset` com sinal errado jogou a cena para cima. A convenção ficou assim: `jx`/`jy` = posição na tela do alvo da câmera (0–1).

## Lote 2 (25/11): mensagens v2 e widget do app
- O Slide 5, o Anexo D e o T6 agora usam a mensagem real do cliente-fio do cupom (`clientes.lista[0]`), lida de `outputs/cache/mensagens_30_09_v2.parquet` pelo `montar_dados.py` (chaves `msg_fio.*`). O prompt dele é montado com a mesma função do app (`app/vitaliza/prompt.montar`). O Anexo B e o T6 leem `genai_v2.*`.
- O widget 3D do app sai em `app_widget/widget3d.js`; `python montar.py --widget` gera `saida/widget_carteira.mjs` e o copia para `app/data/`. Ele traz o three e o núcleo (régua, cinco passos, mesmo contrato do 2D) e o painel 2D embutido como queda automática quando não há WebGL. Conferido com `tools/qa_app.py` (0 erros, capturas em `outputs/qa_app_3d/`) e com o Chromium sem WebGL (`01_fallback_2d_sem_webgl.png`). A cena `confusao` na aba O corte ficou para depois: o slider 2D dessa aba já explica o corte.
- Lição: o QA de decks pegou a mensagem nova estourando o cartão do Slide 5 (o slot extra quebrou a linha). Rodar o QA depois de toda troca de texto vindo do pipeline.

## Lote 3 (25/11): correções das bancas
- Chaves novas em uso: `politica_v2.silencio.canonico` (549; 609 com holdout), `validacao.precisao_cupom.manchete` e o IC dela (48,8%), `roi_v2.payback_projeto.*`, `roi_v2.kpis` com os índices novos (4 e 5 = custo por retido em caixa e com fadiga; 3 = payback do projeto), `experimentos_v2.e5` / `e1.semana_conclusao`, `drivers.*` e `campanha.anual_ligado_cupom` (a oferta anual excluída).
- Slide 2: os quadrantes usam o vocabulário da Aula 7 (Priorizar, Proteger, Monitorar, Manter, Não acordar · A validar) na cena e na tabela. A resposta a "oferta única" ("o incentivo segue público e score; o conteúdo muda por segmento e é testado no E5") aparece no S2, no S4 (chip) e no S5 (rodapé e notas).
- Régua 3D do app: a legenda do passo "Quem fica quieto" separa o controle do E4, os R parados, os P1 parados e os abaixo do break-even, conforme os bits novos `pnc` e `rc` do app.
- QA: elementos com line-clamp (texto recortado de propósito) não contam como "fora do palco".

## Lote 4 (25/11): 2ª rodada das bancas
- Honestidade financeira: o S4 pede o CRM em regime, a implantação e a equipe (revisão humana + MLOps, `deriv.equipe_mes_brl`) com os gates nas semanas 10 e 14, e diz que no pessimista o projeto não se paga em 12 meses. O S5 virou mês em regime, com o líquido depois da equipe na manchete, o payback do projeto como único payback (o do ciclo fica na nota), o KPI de retenção e as metas "para escalar" (`deriv.kpi.*`, lidos por nome).
- S3: comparação honesta (B medido no base e no pessimista × piso de A, que é externo). Recomendação escrita: não A + B em escala; a versão medível de A entra como teste (E4).
- S2: segmentos do Plano (4 com mais R$ em risco + Perdendo o ritmo + Em pausa + demais) e fases Chegando, Firmando e Veterano. x = risco; y = R$ em risco por pessoa com score; quadrante pela média da base (`deriv.s2.*`). Anexo A: "origem da decisão" no lugar dos marcadores. Anexo F: rótulos do Plano.
- Tecnologia: o T3 usa o agregado das dobras e a contagem crua contra a ponderada; GenAI só v2 (T1, T6, T7); o T5 mostra o perfil de quem escapa; a contagem de testes vem do `pytest --collect-only` (`deriv.n_testes`); sem ×7, sem 100 mil, sem dez/2026; "-0,000" vira "0,000".
- Lição: ajustar rótulos presos ao 3D às cegas custou 5 rodadas de QA. Melhor olhar a captura antes de mexer em dx/dy e decidir a posição pela geometria (frente ou trás do bloco), não por tentativa.

## Lote 5 (25/11): revisão final
- Arquivos com os nomes finais: `saida/Vitaliza_Board_Deck.html` e `saida/Vitaliza_Apresentacao_Tecnologia.html`.
- Chaves canônicas: `segmentos.quadrante_canonico` (11 segmentos: lift, R$ em risco, quadrante, "a validar", Spearman) no S2 inteiro; `canonicos.ltv`, `custo_reposicao`, `vies_calibracao`, `travas_genai` e `sensibilidade_phi` no S1, no S6 e no T4. O nº de variáveis vem de `src/vitaliza/modelo.VARS_MODELO_V2` (26) e o de testes do `pytest --collect-only`.
- Contadores: a contagem termina dentro do passo (`ctx.fim`), então o repouso mostra o valor exato (a capa parava em 529 em vez de 549).
- Formatos novos: `pctl` (percentil sem %), `x2`; valor negativo em R$ sai como "−R$ 56,6 mil".
- Lição: importar `src/vitaliza` no build trocou o pacote `vitaliza` do app no meio do script e zerou o prompt do cliente-fio. Isole imports de pacotes homônimos e limpe `sys.modules`.
