# SISTEMA · Papel e Palco (híbrido A+B escolhido pelo cliente)

Design system único para o Board Deck, o deck da Tecnologia, o Plano, o app, o Excel e as páginas.
**Regra-mãe:** a base é papel (editorial claro) em tudo; o palco (3D escuro, cinematográfico) só entra onde o 3D prova algo. O movimento é a explicação.

Referências prontas nesta pasta: `direcao_A.html` (base), `direcao_B.html` (palco), `frames/A_plano.html`, `frames/A_app.html`, `frames/A_excel.html`, `src/` (motor e cenas) e `deck/` (Board Deck final).

## 1. Onde o palco entra

| Produto | Papel (claro) | Palco (escuro, 3D) |
|---|---|---|
| Board Deck | todos os slides e anexos | capa (abertura: o pelotão em V) e a **janela de palco** da régua no slide 4 |
| Deck da Tecnologia | todos os slides | capa e, no máximo, uma janela de palco (a cena-herói) |
| Plano (HTML) | página inteira | nenhum 3D; figuras em vetor |
| App | todas as abas | só a aba Carteira, numa janela de palco |
| Excel, páginas, README | tudo | nenhum |

**Janela de palco:** retângulo escuro de raio 28 px dentro da página clara, com a cena 3D, rótulos claros e vinheta. Nunca ocupa a página inteira fora da capa. Sem WebGL, a mesma janela desenha a mesma cena em Canvas 2D (mesmas posições, mesmos rótulos DOM), sem pôster com texto.

## 2. Tokens

### Cor

| Token | Papel | Palco | Uso |
|---|---|---|---|
| `fundo` | `#F5F8F6` | `#04080D` | página, slide / cena |
| `elevado` | `#FFFFFF` | `#13212F` | cartão do e-mail, célula de KPI / cartão de vidro |
| `tinta` | `#0D1B2A` | `#EEF3F1` | texto, fio forte |
| `secundario` | `#4A5A68` | `#A9B8C4` | "e daí?", notas, rótulos |
| `fio` | `#DCE3DF` · forte `#C5CEC9` | `#24364A` | divisórias, trilhos |
| `verde` | `#00C389` · texto `#007653` · suave `#D6F6E9` | `#1FD69B` | recebe o desafio, retém, Priorizar |
| `sol` | `#FFC83D` · suave `#FFF1C9` | `#FFD25E` | número-chave (marca-texto), cupom, dinheiro |
| `coral` | `#FF5A47` · texto `#C43B15` · suave `#FFE3DE` | `#FF7563` | sai, risco; anel vazado = silêncio |
| `neutro` | `#8A939C` · claro `#B5BFBA` | `#6F8191` | sem contato, holdout, Manter |
| `azul` (só dados auxiliares) | `#3A5BD9` · suave `#E3E9FB` | `#7B97FF` | variáveis do cliente no prompt; LightGBM nos gráficos de modelo |

Função fixa da cor em todos os produtos: **verde = desafio/retém · Sol = cupom/dinheiro · coral = saída/silêncio (sempre anel vazado para "não acordar") · cinza = sem contato**. LightGBM é sempre azul; IA generativa é sempre tinta. Texto verde ou coral sobre papel usa a variante "texto" (contraste ≥ 4,5).

### Tipografia

HTML: Archivo (400, 600, 700, 800, 800 itálico, 800 condensada) e JetBrains Mono, embutidas em base64 (subconjunto latino). Excel: Bahnschrift + Segoe UI.

| Estilo | Especificação | Palco 1920 × 1080 | Documento / app |
|---|---|---|---|
| Display (capa) | 800 itálico, entrelinha 0,9, tracking −0,045em | 122–158 px | 64 px |
| Título-conclusão | 800, tracking −0,028em, até 2 linhas | 60 px | 50 px (doc), 46 px (app) |
| "E daí?" | 400, `secundario`, negrito só no dado | 25–27 px | 23 px |
| Número-chave | 800 condensada, algarismos tabulares | 54–150 px | 40–150 px |
| Corpo | 400, entrelinha 1,4–1,58 | 20–24 px | 16–17,5 px |
| Rótulo, olho, eixo, fonte | JetBrains Mono 400, caixa alta, tracking 0,08–0,14em | 18 px | 12,5–13 px |

- **Piso no palco: 18 px** (medido no palco de 1920; em 1366 vira 12,8 px e em 1280, 12 px). Se não couber, corta-se texto ou divide-se o passo; nunca se encolhe.
- `R$` e o número ficam juntos (espaço inseparável); menos tipográfico (−); sem espaço antes de vírgula; nenhum "·" no fim de linha (usar `white-space: nowrap` nos pares).
- Custo de IA sempre em R$ (converter US$ uma vez, na chave). "Risco alto", "faixa de risco alta".

### Espaço, raio, sombra

- Palco 1920 × 1080: margem 96, 12 colunas, calha 24. Base de 4 px (8, 12, 16, 24, 32, 40, 64, 96).
- **Papel:** sem caixas. Bloco = fio de 2 px em tinta no topo; itens separados por fio de 1 px. Raio 0; 6 px em marca-texto; 999 em pílula. Sombra só no cartão de e-mail: `0 1px 2px #0D1B2A14, 0 4px 12px #0D1B2A0F`.
- **Palco:** janela de raio 28; cartão de vidro de raio 20 (fundo `#13212F` a 72% + desfoque 18 px, borda branca a 12%, `inset 0 1px 0` branco a 6%, sombra `0 24px 60px` preto a 45%).

## 3. Componentes

1. **Fólio:** marca à esquerda, seção ao centro, contexto à direita, em mono; fio de 1 px abaixo.
2. **Título-conclusão + "e daí?":** um único marca-texto Sol, no número que o slide prova.
3. **Número anotado:** olho em mono, número condensado, uma linha de leitura; no papel, fio fino até o dado; no palco, a cor do número é a cor da luz.
4. **Selo de decisão:** pílula com borda (Priorizar, Manter); "a validar" tracejado; "não acordar" é sempre o anel coral.
5. **Régua do score:** mesma régua em raiz (0 a 72%) no deck, no app e no Plano, com os dois cortes marcados.
6. **Gente contável:** 1 figura = 1 pessoa (ou 1%); quem sai fica junto, na borda, para a fatia ser lida como área.
7. **Rota:** traço verde grosso de ponta redonda, pino coral no início, anel no fim; progresso do deck e marcos do plano.
8. **Tabela:** cabeçalho em mono, fio de 1 px por linha, números condensados à direita, barra embutida; a decisão vai na linha do grupo, não repetida por linha.
9. **Cascata de dinheiro:** barras em escala comum; a última, em Sol, é o número do título.
10. **Prompt em blocos:** uma cor por bloco; a mesma cor sublinha, na mensagem, o trecho que veio dele.
11. **HUD:** mini-rota + contagem + botões (← → M N ?), dentro do palco (escala junto), no rodapé à direita; nunca sobre a marca. Mapa (M) com véu opaco; notas (N) numa gaveta de até 22% da altura, sem caixa vazia.

## 4. Movimento

- Uma linha do tempo por deck; cada quadro é função pura do tempo (`DECK.seek(T)`): a seta, o vídeo e o QA veem o mesmo.
- **Nada se move sem dizer algo.** Ordem de entrada: título (máscara, 1,0–1,2 s, expo), "e daí?", prova visual, rótulos, número. Rótulo preso ao 3D só aparece com a câmera parada.
- Curvas: entrar `ease-out` quíntico; mover `in-out` cúbico; pousar com leve excesso (`back`) só em objeto, nunca em texto. Escalonamento de 80–200 ms.
- Marca-texto corre junto com o evento que ele nomeia; contador chega ao valor da chave.
- Papel → papel: a página nova entra da direita (0,9 s). Capa (palco) → papel: o papel cobre o palco. Dentro da janela de palco, a câmera viaja; não há corte.
- Rótulos somem de vez quando o passo deles termina (não ficam esmaecidos por cima do passo seguinte).

## 5. Dados e honestidade

- Todo número vem de chave (`{{chave|formato}}` resolvido pelo `montar.py` do palco; séries de `series.json`; pontos de `carteira.bin`). Nada digitado.
- Escalas declaradas no rodapé (raiz no score, log no quadrante). 1 ponto = 1 assinante onde couber; holdout aparece salpicado porque é sorteio.
- Título, cena e tabela do mesmo slide mostram o mesmo número pela mesma chave (ex.: slide 5: `roi_v2.lucro_mes_liquido_revisao_mlops_brl` e `roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses`).

## 6. Aplicação por produto

- **Decks:** fólio, título, "e daí?", prova, rodapé com fonte (18 px) e HUD. Um argumento por passo.
- **Plano:** `frames/A_plano.html` é o molde (abertura com número gigante, bloco "a regra", cartões de segmento, tabela-mestra com barra de lift). Largura útil 1408 px; corpo 17,5 px.
- **App (Marimo):** `frames/A_app.html` é o molde; só HTML e CSS em `mo.Html`, tokens como variáveis CSS, fontes num `<style>` em base64. Cartões sem caixa, com fio de 2 px no topo.
- **Excel:** `frames/A_excel.html` e a seção "Excel" do `LEIA-ME.md` (colunas, alturas em pt, estilos de célula, gráfico nativo). Folha `#F5F8F6`, blocos brancos, cabeçalho de tabela `#0D1B2A`.
- **Páginas e README:** tokens do papel; título 800, olho em mono, um marca-texto Sol por tela.

## 7. Aceite (QA automático em 1920, 1366 e 1280, todos os passos)

Sem sobreposição de caixas de texto · nada cortado nem fora do palco · contraste ≥ 4,5 · fonte efetiva ≥ 18 px no palco · zero erro de console · modo sem WebGL navegável, sem texto duplicado. Script: `deck/qa.py`.

## 8. Board Deck (primeira aplicação completa)

- Fonte: `deck/` (`slides/*.html` com `{{chave|formato}}`, uma cena por slide em `*.js`, `motor.js`, `palco3d.js`, `deck.css`). Saída: `palco/saida/Vitaliza_Board_Deck.html` (1,1 MB; o anterior ficou em `saida/_v1_Vitaliza_Board_Deck.html`).
- Montar: `python estilo/deck/montar_deck.py`. QA: `python estilo/deck/qa.py` (gera `deck/QA.md`, `deck/prancha_board.png`, `prancha_board_1366.png`, `prancha_board_sem_webgl.png`). Conferência do HUD: `python estilo/deck/ver.py`. Quadro solto: `python estilo/deck/olhar.py s4:fim --w 1366`.
- Marcação de um slide: `<section class="slide papel" data-passos="4800,4400" data-rotulo="…" data-tecla="1">`; elementos com `data-p` (passo) e `data-t` (atraso em ms); `data-ate-p` faz sumir de vez; classes `sobe`, `linha`, `marca`, `traco`; contadores com `|conta`.
- Palco: capa (pelotão em V) e janelas de palco no slide 4 e no anexo C (`reguaPalco`). `#semwebgl` na URL força o modo Canvas 2D; `#leve` reduz a resolução interna.
- Pós-processo do `montar_deck.py` que vale copiar: `R$` + espaço inseparável; `·` preso à palavra seguinte (nunca sobra no fim da linha); custo de IA convertido para R$ pela chave de câmbio; chave faltante interrompe a montagem.

### Como o checklist `QA_design_pre_redesign.md` foi zerado (Board Deck e regras transversais)

| Achado | Solução no sistema |
|---|---|
| Rótulos sobre títulos, tabelas, rodapé | rótulos fixos na grade ou presos dentro da janela de palco; o QA mede sobreposição de caixas de texto em todo passo |
| Rota 3D tracejada sobre slides 2D | não existe mais; a rota é só a mini-rota do HUD e a contracapa |
| Placas cobrindo a prova | sem placas: número anotado ao lado da prova |
| HUD e mapa em 1366/1280 | HUD dentro do palco (escala junto), mapa opaco em grade 5 × 3; notas em gaveta de até 22% |
| Modo sem WebGL | mesma cena em Canvas 2D, mesmos rótulos DOM, zero erro, todos os passos |
| Tipografia | piso 18 px medido; `R$` inseparável; sem espaço antes de vírgula; sem `·` no fim da linha |
| Unificar | custo de IA em R$; menos tipográfico; "faixa de risco alta" |
| s1 | portas em vetor com os grupos dentro; gráfico de linha com rótulos de 18 px e médias nomeadas |
| s2 | rótulos diretos sem corte; quadrantes como marca-d'água dentro do gráfico; marca-texto Sol em "Perdendo o ritmo" |
| s3 | A e B em gente, na mesma régua; barras de valor lado a lado, em escala; "faixa de A" em vez de "piso/teto" |
| s4 | cortes e clientes rotulados dentro da janela; curva de lucro com a linha "lucro = 0" |
| s5 | título, cascata e KPI pela mesma chave (R$ 13,0 mil e mês 8); a curva do caixa cruza o zero no mês 8; mensagem inteira, sem reticências |
| s6 | sem `·` solto; legenda só com os vereditos que aparecem |
| Contracapa, anexos, capa | rota com paradas rotuladas ao lado; tabelas em 25 px; C1 a C3 dentro da janela; vírgulas coladas |

Pendência de conteúdo para o orquestrador: no slide 2 a tabela de 11 linhas virou rótulo direto (pagantes e lift de cada segmento); o R$ em risco total aparece só no Estúdio (o detalhe completo está na tabela-mestra do Plano).

### QA independente do Board, rodada 1 (25/11): o que mudou no motor e nas regras
- **Montagem:** `python estilo/deck/montar_deck.py [board|tec|todos]`; cada build grava sha1 em `deck/build_decks.json`. O `palco/montar.py` antigo não monta mais decks (os `conteudo/*.json` viraram `_aposentado_*`); o `qa.py` falha se o HTML não tiver `window.DECK`.
- **Tabelas:** `border-collapse:separate` (fio no `td`, some junto com a linha). **Fólio** que sai apaga e o que entra só aparece com `--ent` > 0,6.
- **Rótulo × traço:** no s2, linhas de referência, tendência e guias são recortadas (knockout) atrás de qualquer rótulo, medido com `getBBox` depois das fontes; o marca-texto mede o texto. Regra geral: nenhum traço cruza texto (o QA independente mede isso).
- **Painel "?":** três colunas, sem as chaves das notas, rolável. **Teclas:** a–f vão aos anexos; tela cheia é Shift+F.
- **Conteúdo:** pedido igual no s4 e na contracapa (implantação, equipe e CRM por chave); conta do s4 fecha a base (contato + E4 + fora = pagantes, com `assert` no build); booleanos viram frase (`deriv.board.*`).
- **Lição:** editar JS por `python - <<EOF` com acentos e `R$` + nbsp falha em silêncio; usar script em arquivo (UTF-8) e `deck/sintaxe.py` antes de montar. Comentário `//` colado numa linha com mais código apaga o resto da linha.

## 9. Apresentação da Tecnologia (segunda aplicação, mesmo motor)
- Fonte: `deck/tec/` (`slides/*.html`, uma cena por slide em `tec/*.js`, `tec/base.js`, `tec/tec.css`). Montar: `python estilo/deck/montar_deck.py tec`. QA: `python estilo/deck/qa.py tec` (gera `QA_tec.md`, `prancha_tec*.png`); `olhar.py … --tec`; `foco.py` testa o slider; `sintaxe.py` confere os .js.
- Roteiro (9 telas): capa (relevo do risco em 3D: altura = score em raiz, anéis coral = anuais parados) · 1 sistema (rota com um cliente real atravessando as cinco peças) · 2 validação temporal (muro que anda; AUC por dobra nas mesmas linhas) · 3 matriz de confusão montada por gente na janela de palco + ROC em SVG (funciona sem WebGL; FN em coral) · 4 precisão × recall na régua em raiz, desafio/cupom/CS em score decimal, slider com blur · 5 SHAP: o enxame se separa por família, peso e "fator nº 1" nas mesmas linhas; erros VP × FN · 6 prompt em blocos com sublinhado na cor do bloco, `white-space:pre-line`, 19 checagens · 7 planta como duto com o lote; custo de IA em `genai_v2.custo_por_mil_brl` (R$ por mil mensagens, a mesma chave do Board) · 8 limites com selo de status.
- Checklist T1–T7 zerado: sem rota 3D sobre texto; T2 com as duas colunas na mesma altura e "01/07 fora" sob a própria linha; T3 com valores e legenda nas células, FN coral, AUC agregado e ROC em SVG; T4 sem placas (rótulos em faixas próprias), eixo "score →", mesma unidade; T5 com rodapé solto; T6 pre-line; T7 com KPIs em 3 × 4 colunas da grade e o título na mesma unidade do slide.
- Saída anterior guardada em `saida/_v1_Vitaliza_Apresentacao_Tecnologia.html` (é a v1 remontada pelo motor antigo às 09:52, sem pôsteres; a de 03:26 foi sobrescrita antes da cópia).
- **Regras entre os decks (QA Tec r1):** score sempre em DECIMAL (t* = 0,30, desafio ≥ 0,017, C1 · 0,44), como no Plano, app, Excel e model card; % só para taxas (precisão, churn), para não colidir com o "cupom de 30%"; precisão do cupom pela manchete `validacao.precisao_cupom.manchete` (48,8%) e a da dobra 01/08 só com o nome da dobra; AUC de produção = `validacao.agregado.lgbm.auc` (0,663, sem lesão; 0,664 é o v1 com lesão); AUC do torneio sempre rotulada "no torneio"; preço do erro do cupom contra o desafio (R$ 5,91 / R$ 19,40) nos dois decks; E1 explicado (S49 = 5 ciclos; 1 ciclo só enxerga o MDE). Telas do app no t7 vêm de `deck/tec/app/aba*.jpg` (recortes do Space).
