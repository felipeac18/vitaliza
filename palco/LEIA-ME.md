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

## Vídeos-aula (fase 4): motor e fatia 3.3
- Dados (§6 da ARQUITETURA): `dados/montar_dados_aulas.py`, chamado no fim do `montar_dados.py`. Ele grava as derivadas (`deriv.u_rel_desafio_mensal`, `n_estados_payoff`, `n_features_producao`, `matriz_t_star_soma_brl`, `dias_campanha`, `c1/c2/c3.*`, `arvore.*`) e os binários `campanha.bin`, `teste_feat.bin` e `clusters.bin`, além de `series.didaticos` (sigmoide, árvore, floresta, boosting: ilustração, nunca "modelo de produção"). Seções novas em `SECOES`: clusters, texto e treino_final. Formatos novos na tela: `intf`, `brla`, `brl2a`, `usd2`.
- Motor: `nucleo/aula.js`. Cada capítulo tem um cartão de 2,5 s; o áudio começa no fim do cartão. Os trechos seguem os tempos reais (`Video_Explicativo/s10/tempos/<cap>.json`; sem eles, o `montar.py` estima pelas palavras). Quando a cena muda, há uma viagem de 1,6 s. O passo da cena roda 1,25× mais lento e segura no fim, com respiro e deriva. O passo `p` na n-ésima vez em que aparece no capítulo usa `p.n`, se a cena o tiver (é assim que a `formula` encadeia "moeda cai", "pilha cai", "balança despenca"). No máximo 3 rótulos na tela; há cartão "e daí?" e cartão do próximo capítulo.
- `python montar.py --aula 3 --cap 3.3` gera `saida/aula3.html`, com o mesmo empacotamento offline dos decks. Espaço toca e setas pulam 5 s, para conferir no navegador.
- Captura: `Video_Explicativo/s10/tools/capturar_aula.py --aula 3 --cap 3.3` (30 qps, JPEG por pipe para H.264 CRF 16, cache por hash do HTML + tempos). `--amostras N` faz a prancha.
- Cena nova `formula` (3.2/3.3): duas balanças (custo × ganho e falso positivo × falso negativo; o cupom com resgate e ganho extra); régua curta com C1 e C2 dos dois lados do vidro Sol; portão com fresta para a perda por FN. Mapeamento no cabeçalho do arquivo.
- Lição: um passo que "segura no fim" cai no início do passo seguinte (t = fim = início do próximo) e troca a fase da cena; agora o tempo para em `fim − 1 ms`. Um DOM criado pela cena precisa de `visibility: inherit`, nunca `visible`, ou vaza para as outras cenas.

### Iteração 2 da fatia 3.3 (diretrizes do coordenador) · valem para TODAS as cenas de vídeo
- **Grade fixa do quadro** (`css/aula.css`, `nucleo/aula.js`): topo-esquerdo = "Aula N · cap" + título (persistente); palco 3D à esquerda
  (centro jx 0,345 / jy 0,53); coluna de texto à direita (600 px) com ≤ 3 rótulos do roteiro em fluxo (nunca se sobrepõem; antigos a 45%)
  e `VTZ.aulaZona` livre para a cena; frase-chave (`entende` do roteiro) no terço inferior só nas falas LENTO.
- **Rótulos presos ao 3D**: no máximo 2 por passo; `semColisao()` empurra o de baixo e impede entrar na coluna/topo.
  Projetar só depois de `cam.updateMatrixWorld()` (senão usa a câmera do quadro anterior: bug visto ao pular no tempo).
- **Auto-fit**: a cena expõe `caixa(t)` (Box3 local do que importa no passo); `enquadrar()` projeta os 8 cantos numa câmera de teste e
  itera distância + alvo até a caixa ocupar ~78% do palco. Transição entre fases da mesma cena = interpolar as caixas; entrando por
  viagem (`VTZ.fala.viagem`) não interpola.
- **Rota** a 6% durante o capítulo; sobe (seno) só nas viagens. **Acabamento**: fundo radial mais claro no centro do palco, 'piso' radial
  que segue o alvo, luz chave + contraluz frio, emissivo baixo (volume), sombras de contato (`S.sombra`) sob balanças, pilares, moedas.
- **Fórmula sincronizada**: `VTZ.fala = {texto, u}` (texto real do tempos\<cap>.json; u = fração da fala); o termo destacado é a última
  menção já dita (posição ≈ u × caracteres). Aproximação boa sem timestamps por palavra.
- **Matriz de confusão (aula)**: `matrizAula()` em confusao.js: grade 2×2 escrita no piso (canvas → textura; eixos "o modelo disse:
  desafio/cupom" × "aconteceu: saiu/ficou"; cada célula com código, contagem reescalada ao P1 e R$); pilares de R$ dentro das células
  (verde ganho, coral perda; 1 u = R$ 320), depois viajam e empilham: verdes somam, corais descontam do topo, sobra a soma (único rótulo 3D).
- Lição: chaves de número SEMPRE literais em `VTZ.num('...')` (montar.py só embute o que acha por regex; chave montada por concatenação = 0).
- Iteração 3: balança corrigida (o lado mais pesado DESCE: `rotation.z > 0` levanta o prato da direita, então `inclina()` é negativo
  quando R > L); coluna não repete o rótulo preso ao 3D (substituições em `dados/rotulos_aula.json`, chave = id do trecho);
  `formula.js` tinha `n('chave')` (apelido de VTZ.num) → montar.py não embutia e a cena usava o valor-padrão. Proibido apelidar VTZ.num.

## Guia de cena para vídeo (para qualquer agente que escreva cena de vídeo-aula)
Leia antes: este LEIA-ME (mapeamento por cena), `Video_Explicativo\s10\ARQUITETURA.md` §3–§5, o roteiro `roteiros\aulaN.json`
(campos `cena.id`, `cena.passo`, `movimento`, `entende`, `rotulos`). Referências prontas: `scenes/formula.js` (balanças, fórmula
sincronizada) e `matrizAula()` em `scenes/confusao.js` (grade no piso, pilares, empilhar).

**1. Template mínimo** (`scenes/<id>.js`, ≤ 200 linhas, sem dependência fora do núcleo):
```js
/* <id>.js · Aula X (caps). O espectador entende: "...". Mapeamento: 1 ponto = ..., altura = ..., cor = ... (literal!) */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.<id> = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR;                // g = grupo da cena (já na parada); coordenadas LOCAIS
    const passos = [{ id: 'passo.1', dur: 2400 }, { id: 'passo.2', dur: 2000 }]; // 'passo.n' = n-ésima vez que o roteiro usa o passo
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; }); const u = VTZ.passos(passos);
    const v = VTZ.num('chave.literal.do.results', 0);             // SEMPRE literal (montar.py embute por regex); nunca apelidar
    // ... sólidos (S.pilar, S.vidro, S.pino, S.sombra) e quadros do pelotão (VTZ.Q + VTZ.noMundo(ctx, q...))
    const cam = { alvo: [0, 0, 0], elev: 40, azim: -4, dist: 300, fov: 30 };
    passos.forEach((p) => (p.cam = cam));
    return {
      id: '<id>', prova: 'frase que a cena prova', passos, cam: () => cam,
      seek(t) { /* FUNÇÃO PURA de t: nada de estado entre chamadas, nada de Date/Math.random; u(t,'passo.1','chegada') ∈ [0,1] */ },
      caixa(t) { return new T.Box3(new T.Vector3(x0, 0, z0), new T.Vector3(x1, y1, z1)); }, // o que importa NESTE passo (local)
      ancoras() { return { nome: new T.Vector3(...).add(ctx.origem) }; },                    // ≤ 2 rótulos presos ao 3D
    };
  };
})();
```
**2. Grade do quadro (fixa, já no núcleo):** topo-esquerdo = capítulo + título; palco 3D à esquerda (centro jx 0,345 / jy 0,53,
x ≤ 1.300 px); coluna direita (600 px) = rótulos do roteiro (≤ 3, em fluxo, antigos a 45%) + `VTZ.aulaZona` (livre p/ a cena);
terço inferior = frase-chave (`entende`) só nas falas LENTO; cartões e-daí/ponte no rodapé. A cena não desenha nada nessas zonas.
**3. Rótulos:** presos ao 3D só o NOME/valor do objeto (≤ 2 por passo; `semColisao` resolve choque e afasta da coluna). A coluna
ACRESCENTA a leitura ("60 para 1 → aqui pesa o recall"); se o roteiro repetir o rótulo preso, substitua em `dados/rotulos_aula.json`.
Mínimo 30 px. Eixos e legendas de grade vão ESCRITOS no piso (canvas → textura, ver `matrizAula`), não como caixas flutuando.
**4. Auto-fit:** `caixa(t)` em coordenadas locais; o núcleo itera distância + alvo até ocupar ~78% do palco. Entre fases da mesma
cena, interpole as caixas no 1º passo da fase nova (não se `VTZ.fala.viagem`). Câmera: azim pequeno (|azim| ≤ 6) para não entortar grades.
**5. Chão/luz/cor:** o núcleo põe fundo radial, piso claro sob o alvo, luz chave + contraluz; a cena põe `S.sombra(r)` sob todo
objeto apoiado ou pendurado, usa emissivo baixo (0,14) para dar volume e cores com função: verde = ganho/age, coral = perda/saiu,
Sol = cupom/corte, azul-dinheiro = R$, cinza = neutro. Física coerente (o mais pesado desce; o maior é mais alto).
**6. Fala:** `VTZ.fala = {texto, u, passo, viagem}` dá o texto real e a fração falada do trecho atual (destaque sincronizado).
Números ditos têm instante exato em `tempos\<cap>_palavras.json` (alinhar_palavras.py), se precisar de precisão maior.
**7. Movimento:** o passo roda 1,25× mais lento e segura no fim; nada parado > 4 s → dê "vida" no hold (oscilação, respiro, deriva).

**Checklist de aceite (por capítulo)**
1. `python montar.py --aula N --cap X` → "faltantes: nenhuma" e nenhum `n(`/apelido de VTZ.num (grep).
2. Prancha: `python s10\tools\capturar_aula.py --aula N --cap X --amostras 24` → `video\prancha_X.png`, "erros: []". Olhar: grade
   respeitada, nada fora do palco, ≤ 2 rótulos 3D sem sobrepor, coluna sem repetir, objetos ocupando 60–75% do palco, física certa.
3. Captura: `capturar_aula.py --aula N --cap X` (cache por hash). `ffmpeg -i video\X.mp4 -vf freezedetect=n=0.001:d=4 -map 0:v -f null -`
   → nenhum `freeze_start`.
4. Final com áudio: `python s10\tools\montar_video.py --aula N --cap X` → `video\X_final.mp4`.
5. Registrar neste LEIA-ME o mapeamento da cena (1 linha) e 1 lição.

## Divisão das 16 cenas novas restantes (3 lotes; nenhum arquivo em dois lotes)
Regra: cada lote só edita os SEUS `scenes/*.js`. Núcleo (`nucleo/*`, `css/*`, `montar.py`, `_comum.js`, `dados/*`) e todas as cenas
já existentes são do lote A; quem precisar de mudança ali pede ao lote A (não edita). Capítulo fecha quando todas as suas cenas estão prontas.
- **Lote A (Opus, este agente) · difícil + núcleo:** `sorteio`, `payoff`, `calibracao`, `app_ao_vivo` (+ capturas do app, §3.5);
  núcleo: slides 2D no modo aula (`esteira`, `dobras`+`cortes`, `prompt`, `planta`, `neblina`), passos novos de `largada`, `duas_portas`,
  `regua` (`publicos`), `formula` (3.2), `confusao` (2.4/2.6), demais cenas reaproveitadas.
  Capítulos: 1.1, 1.4, 1.5, 2.1, 2.4, 2.5, 2.6, 2.7, 3.1, 3.2, 3.4, 3.5, 3.6, 4.2, 4.3, 4.6 (+ montagem das 4 aulas).
- **Lote B (Sonnet) · didáticos do modelo:** `clusters`, `variaveis`, `sigmoide`, `arvore`, `floresta`, `boosting`.
  Capítulos: 1.6, 2.2, 2.3.
- **Lote C (Sonnet) · dados, decisão e defesa:** `faxina`, `texto_imagem`, `entregaveis`, `driver`, `poder`, `defesa`.
  Capítulos: 1.2, 1.3, 1.7, 4.1, 4.4, 4.5.

## Lote C (cenas de vídeo): faxina, texto_imagem, entregaveis, driver, poder, defesa
Mapeamento (1 linha por cena; detalhe no cabeçalho de cada `scenes/*.js`):
- `faxina` (1.3): bloco = arquivo (altura = √linhas, contador = linhas conferidas); nuvem cinza = 14.753 ativos + 60 pessoinhas Sol = contas internas que saem; barras = hora média do treino por fonte (Garmin desliza 14,6 → 12,3 h); 44 pontos pulam o muro do corte e voltam; fichas de grafia se fundem; pares de pontos = treino duplicado e curva de pares × janela; foto × fita de eventos; 4 marcos com o visto.
- `texto_imagem` (1.7): frase com evento e data → linha do tempo coral; 5 raias (comprimento = acerto em 50 textos, etiqueta = custo/mil), selo "empate"; cartão de C1; mapa de calor (ilustração) → pixels em potes → dispersão (ρ) → IC do ganho de AUC inclui zero e a imagem é barrada.
- `entregaveis` (1.2, 4.5): cartão = entrega; faixa = trilha; fio = "só cita" (aponta o dono); bloco results.json com pulsos descendo; 4.5: a Apresentação abre em T1–T8 com o capítulo que explica cada uma.
- `driver` (4.1): cartão com afirmação/métrica/"refuta se" → DiD (cinza demais × Sol Estúdio, tracejado = onde estaria se a hipótese valesse; distância = efeito) → carimbo → fichas de playbook → envelope.
- `poder` (4.4): curvas (erro-padrão = MDE do ciclo ÷ 2,8) que estreitam a cada ciclo; área verde = poder; régua do MDE × seta do efeito esperado; 283 pontos do E1; cartões E1–E5; holdout 3D (1 ponto = 1 assinante); portões adota/abandona/continua; KPIs com meta, gatilho e semáforo.
- `defesa` (4.5): 6 cartões (azul negócio, verde tecnologia) viram, crescem em painel e o número da resposta se desenha; ao fim os seis ficam com o número em marca-texto Sol.
Lições:
- Cena de painel (canvas → textura deitada no piso, `VTZ.cartaz`, chave de redesenho = estado quantizado) deu o melhor custo/benefício; fonte no canvas precisa de ≥ 50 px por unidade de 5 px/u para chegar a ~30 px na tela. Cartões com texto demais ficam ilegíveis quando há 3+ na tela: use modo compacto (nome + 1 linha).
- `passo.n` por trecho (um passo por trecho do roteiro, duração = 0,9 × (trecho ÷ 1,25)) mantém o movimento sincronizado; se a narração for regerada, atualizar os vetores de duração no topo de cada cena.
- Dependências: `esteira` (1.2, trechos 0–6) é do lote A; sem ela o início do 1.2 fica vazio.

## Lote A (vídeo): núcleo + cenas (25/11)
- **Cenas de vídeo** ficam em `VTZ.cenasAula.<id>` (arquivos `scenes/v_<id>.js` ou cena nova só de vídeo); `deck.js` usa a de vídeo quando
  `body.aula`; os decks não mudam. Cenas do deck reaproveitadas viram *wrappers* (`v_regua`, `v_conta`, `v_valor_risco`): os passos do deck
  ficam no começo da linha do tempo e os de vídeo vêm depois (o `seek` delega ao deck com o tempo mapeado).
- **Resolução de passo** (aula.js): `passo@cap.n` → `passo@cap` → `passo.n` → `passo`; passo único usado em m trechos é **fatiado** (cada
  trecho toca a sua fatia, nunca repete do zero). Capítulos que dividem uma cena usam `@cap` para não brigar (ex.: `regua@2.4.1`).
- **Auto-fit automático** para cenas do deck sem `caixa(t)`: mede pontos + sólidos visíveis no FIM de cada passo (cache) e interpola.
- **2D** (`nucleo/aula2d.js`): `VTZ.d2(ctx)` dá o palco 2D (1228×830, só na área do palco) com `el/svg/mostra/pos/txt`; `VTZ.av` dá
  `caixa`, `cam`, `sprite` (texto 3D que é parte do objeto), `placa` (≤ 2 presas ao 3D), `grade` de 100 pessoinhas.
- **Dados novos**: `series.payoff_matriz` (4 × 27), `series.holm` (30 comparações), `campanha.bin` embutido quando há `sorteio`,
  capturas reais do app (`s10/tools/capturar_app.py` → `dados/app_capturas/*.webp` + `regioes.json`, embutidas quando há `app_ao_vivo`).
- **Captura**: um HTML por capítulo (`saida/aulaN_<cap>.html`); trava de GPU em `video/.captura_lock_1|2` (no máximo 2 capturas na
  máquina, todos os lotes); `montar_video.py --aula N --cap X` faz o mix (lead 2,5 s, cartões do e-daí e da ponte) e o `X_final.mp4`.
- Lições: (1) a coluna (`VTZ.aulaZona`) só existe depois das cenas: anexar no 1º `seek`; o núcleo esconde a zona a cada quadro e a cena
  ativa reacende a sua. (2) Rótulo de cena que repete a coluna é ruído: pino numerado no palco, nome na coluna. (3) Nunca inventar
  texto explicativo que não está nos resultados (ex.: "o teste que resolve cada limite"): se a chave não existe, a cena não diz.

## Lote B (didáticos do modelo): clusters (1.6), variaveis (2.2), sigmoide, arvore, floresta, boosting (2.3)
Todas rodam em escala K = 0,5 (um grupo interno `gs` + quadros do pelotão × K): com a câmera mais perto a névoa não escurece; `caixa(t)` devolve a caixa × K e interpola entre fases.
Dados por `dados-clusters` (clusters.bin) e `dados-feat` (teste_feat.bin), embutidos pelo `montar_aula`. HUD: "ilustração com N variáveis" (nunca "modelo de produção").
| Cena | Mapeamento (1 linha) |
|---|---|
| `clusters` | 1 ponto = 1 assinante, posição = PCA 2D das 8 medidas, cor = grupo do k-means; pino = centro (anda a cada iteração); barra = silhueta por k; disco = persona (área = pessoas); mosaico = 11 segmentos (área = pessoas) |
| `variaveis` | cartão com 26 casinhas = a ficha de C1; bandeja = família (azul calendário, verde comportamento, sol texto, roxo pagamento); ficha caída = 1 variável; vidro = regra de entrada; ficha cinza = o que nunca entra |
| `sigmoide` | 1 ponto = 1 cliente do teste; x = dias ativos; alto = saiu; curva S = probabilidade; barra = peso; marcador = a soma |
| `arvore` | plataforma = nó (largura ∝ pessoas), vidro = pergunta, barra = mistura 2p(1−p), cor da folha = taxa de saída; esfera sol = cliente do futuro |
| `floresta` | árvore pequena = 1 de 30; pilha ao pé = saco de pessoas sorteadas; leque = variáveis sorteadas; esfera = nota dada a C1; marcador sol = média |
| `boosting` | ponto sol = alvo ilustrativo por faixa de dias; linha = previsão após k árvores; haste coral = erro que sobrou; vale = perda; botão = hiperparâmetro |
- Lições: (1) a escala importa mais que o enquadramento: cena com 300+ unidades dá câmera longe e névoa; projetar em K = 0,5 resolveu o brilho. (2) Em `seek` "já começou" (`u > 0`) fica verdadeiro para sempre: para exclusividade use janela de tempo (`t >= ini && t < fim`). (3) Passo que anima só no início deixa o quadro parado: espalhe os eventos pela duração do trecho (`dur` ≈ trecho ÷ 1,25 × 0,93). (4) Sprite de texto vazio com borda vira retângulo fantasma. (5) Os dados reais do 1D (dias ativos) são quase planos: o alvo do boosting é ilustrativo e o HUD diz isso. (6) Coluna: `dados/rotulos_aula.json` do 1.6.17/1.6.18 acrescenta % da base e a regra de cada segmento (o nome fica no palco).
- **Aulas completas**: `python s10/tools/montar_video.py --aula N --completa` → abertura 4 s (cartão com "Narração gerada por IA (voz
  sintética)", zoom lento) + capítulos `_final` + fecho 4 s; loudnorm em 2 passadas na aula inteira (−14 LUFS, TP −2 → ≤ −1 após AAC);
  H.264 CRF 20 + AAC 192k + faststart + capítulos embutidos + `_capitulos.txt`; QA (duração, LUFS/TP, freezedetect, blackdetect, A/V nas
  emendas, prancha de 24 quadros). Trilha entre capítulos: cada mix já faz fade-out 3 s / fade-in 1,5 s; não há sobreposição para manter
  o A/V exato. Lição: no CRF 20 a deriva sutil some; gráficos parados precisam de movimento próprio (órbita lenta) para o freezedetect.

## Aula 0 · O case (25/11): vitrine, lacunas, mesa, regras + passos novos
| Cena | Mapeamento (1 linha) |
|---|---|
| `vitrine` (0.1) | celular = produto; 3 cartões = GPS, vídeo, social; 10 relógios = 10 contas (aceso = relógio); nuvem apagada = contas que não pagam (pelotão próprio, `AV.pelotao`) e núcleo = pagantes, mesma densidade (área = quantidade); colunas de pontos = pagantes por data (x = tempo); etiqueta de papel = preço, verso = reajuste; 2 discos = mensal × anual, clarão Sol = cobrança; 4 raias com largura = % do canal; barra Sol = preço, fatia que voa = taxa, fatia cinza = custo de servir |
| `lacunas` (0.3) | cadeado = pergunta sem resposta; 2026 no chão + pinos datados + "?" + pino vazado; loja × vidro fosco × app; envelopes 1 e 2 + faixa verde do intervalo; janela de papel do site; funis com boca ∝ √teto e pilha = contatos do mês (1 ponto = 1 contato) |
| `mesa` (0.4, 2D em papel) | cadeia Grupo 12 → VP → Conselho; pessoinha com pasta Sol; balões-glifo por público; faixa da pergunta que sobe e vira título; 8 degraus em 4 patamares que se fundem nas 5 peças da rota; semanas 5 e 10 × 2 trilhas; barras = peso do critério (chave); selos Sol; fichas de versão com carimbo coral |
| `regras` (0.5) | cofre + pilha Sol = orçamento (chip tinta = IA no mesmo dinheiro); duto com seção ∝ capacidade mensal (todos, teto WA, teto CS); válvula = 1 push/semana; etiquetas de papel = ofertas (chaves); moedas → balde "custo sem retorno" × persuadível que fica verde |
| `faxina:estantes` (0.6) | 12 arquivos em 3 prateleiras (altura = √linhas); fios ligam arquivo → lacuna; rachadura coral = arquivo com problema (os mesmos de 1.3) |
| `alcance:raia_c` (0.7) | faixa verde entre os envelopes 1 e 2 = caminho C; placas de desvio = atalhos (selo coral / tracejado); "teste" tracejado em A e C; porta escura + envelope lacrado de agosto |
Ferramentas novas (aditivas, `nucleo/aula2d.js`): `VTZ.durFala(cena, passo, n, cap, def)` (duração do passo = a da fala real; regravar a voz não exige mexer na cena; a faxina passou a usar isso também em 1.3), `VTZ.apelidos(cena, lista)` (passo `passo@cap.n` que toca um intervalo de passos já prontos, parado no início/fim ou uma fração, com `extra` desenhado por cima; foi assim que `duas_portas`, `sorteio` e `alcance` serviram 0.2/0.3/0.7 e os cortes de 1.1/1.4/4.5 sem reescrever nada), `AV.tela`, `AV.pelotao`, `AV.cadeado`.
Lições: (1) `montar.py --aula 0` caía no modo deck (`if a.aula:` com 0) e sobrescreveu os decks; agora `is not None` e o modo deck escreve `_motor_antigo_*.html`. Lição geral: argumento numérico que pode ser 0 nunca em teste de verdade. (2) Fatia vertical primeiro (vitrine) + prancha por trecho (`olhar.py` no scratchpad, 16 quadros em ~20 s) pegou: pelotão de contas invisível (cor escura demais sobre o fundo), texto no chão cortado na borda do canvas, rótulos de chão que se sobrepõem em perspectiva rasante. Melhoria: texto em tela de canvas sempre com folga de 15% na largura e câmera ≥ 30° de elevação quando o texto está no chão.
