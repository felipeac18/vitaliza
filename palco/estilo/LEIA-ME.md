# Frames de estilo · duas direções de arte (S10)

Mesmo conteúdo e mesmos números aprovados (lidos de `dados/numeros.json`, `series.json` e `carteira.bin`); muda só a execução visual.
Cada direção tem 3 slides animados (Capa, Slide 2, Slide 4) e 3 frames estáticos (página do Plano, Ficha do cliente do app, capa do Excel).

| | Arquivos |
|---|---|
| Decks (setas avançam, `F` tela cheia) | `direcao_A.html`, `direcao_B.html` |
| Estado final de cada slide (1920 × 1080) | `A_capa.png`, `A_s2.png`, `A_s4.png`, `B_capa.png`, `B_s2.png`, `B_s4.png` |
| Vídeo (≈ 40 s, H.264, 30 qps) | `A.mp4`, `B.mp4` |
| Plano, app e Excel | `A_plano.png`, `A_app.png`, `A_excel.png`, `B_plano.png`, `B_app.png`, `B_excel.png` (fontes em `frames/*.html`) |
| Fonte e build | `src/` (`montar.py` gera tudo; `capturar.py` tira PNGs e vídeos) |

## Direção A · Papel e Rota (editorial claro)

**Ideia:** uma revista de dados. Papel Névoa, tinta Asfalto, tipografia grande, fios finos, anotações com fio até o dado. O 3D é uma maquete fosca pousada no próprio papel; o resto é vetor preciso.

- **Capa:** os 14.753 assinantes viram uma fila em forma de rota, do horizonte até a frente (frente = maior risco). O subtítulo é a animação: o verde varre a fila (agir antes), a ponta sobe em Sol (gastar onde se paga), os 549 parados saem da fila e sentam dentro de um anel coral (calar quem acorda).
- **Slide 2:** quadrante Valor × Risco em vetor (11 segmentos reais, área = pagantes, eixos em log para abrir o miolo) e, ao lado, o experimento contado em gente: 100 anuais ativos e 100 parados recebem a mesma onda de mensagem; num grupo 4 voltam, no outro 22 saem a mais.
- **Slide 4:** cada ponto é um assinante com score, empilhado no próprio risco, em três raias. O corte 2 desliza pelo mensal enquanto a curva de lucro do cupom se desenha **no mesmo eixo**; a linha do tempo dos gates é a rota da marca (pino na S0, anel na S14).

**Técnicas:** three.js r170 com `InstancedMesh` (uma figura = tronco + cabeça, 14.753 instâncias, matriz e cor por quadro), `RoomEnvironment` + luz direcional com sombra suave (`PCFSoft`, 4096), chão `ShadowMaterial` sobre o fundo da cor exata do papel (o 3D não tem moldura), tone mapping Neutral (preserva as cores da marca), tilt-shift com `backdrop-filter` em faixas, composição desenhada em coordenadas de tela e desprojetada no chão. Slides 2 e 4 em SVG e Canvas 2D a 2×.

## Direção B · Palco (cinemático escuro)

**Ideia:** um palco. Fundo quase preto, chão que reflete, a luz explica. Um espaço 3D contínuo por slide, câmera que viaja de um argumento ao outro, texto como letreiro.

- **Capa:** o pelotão em V (a marca) à noite. A onda verde acende quem recebe o desafio, a ponta acende em Sol, os parados apagam e ganham um anel coral sobre a cabeça.
- **Slide 2:** o quadrante vira palco: cada segmento é um cilindro (base = pagantes, altura = R$ em risco total). A câmera começa de cima (lê-se o quadrante), desce (as alturas mostram que o total segue o tamanho) e viaja até o experimento: 100 ativos de pé, 100 parados deitados; uma lâmina de luz (a mensagem) passa pelos dois e 30 parados acordam e saem.
- **Slide 4:** a régua em volume: 12.503 cubos empilhados pelo score, vidro verde no corte 1, vidro Sol que desliza no mensal com a curva de lucro desenhada no ar, raia dos parados em coral. O pedido fica num cartão de vidro com a rota dos gates.

**Técnicas:** um renderer para os três slides, `EffectComposer` com MSAA 4× + `UnrealBloomPass` + `OutputPass` (ACES); material padrão que também emite a cor da instância (cor > 1 alimenta o bloom); reflexo de palco barato (mesma malha espelhada sob um chão translúcido); névoa exponencial; poça de luz calculada por instância; rótulos DOM presos a pontos 3D; corte entre slides por preto; grão e vinheta em CSS. `direcao_B.html#leve` reduz a resolução interna para máquinas sem GPU dedicada.

## O que vale para as duas

- **Motor (`src/comum.js`):** uma linha do tempo única; cada quadro é função pura do tempo (`DECK.seek(T)`), então a seta, o vídeo e a captura mostram exatamente o mesmo movimento.
- **Regra de movimento:** nada se move sem dizer algo. Entrada de título por máscara (1,0–1,2 s, expo), marca-texto que corre junto com o evento 3D, contadores que chegam ao número real, escalonamento de 120–200 ms entre itens, `ease-out` quíntico para entrar e `in-out` cúbico para mover.
- **Escalas honestas:** 1 figura/ponto/cubo = 1 assinante; raiz no eixo do score (para os dois cortes caberem); log no quadrante; holdout aparece salpicado porque é sorteio.

## Mini design system

### Tokens de cor

| Papel | A (claro) | B (escuro) | Uso |
|---|---|---|---|
| fundo | `#F5F8F6` | `#04080D` (palco) · `#070D15` (página) | página, slide |
| superfície elevada | `#FFFFFF` | `#13212F` (vidro: 72% + blur 18 px) | cartão, e-mail, célula de KPI |
| tinta | `#0D1B2A` | `#EEF3F1` | texto, fio forte |
| texto secundário | `#4A5A68` | `#A9B8C4` | "e daí?", notas, rótulos |
| fio | `#DCE3DF` / `#C5CEC9` | `#24364A` / branco a 12% | divisórias |
| verde (retém, desafio) | `#00C389` · texto `#007653` · suave `#D6F6E9` | `#1FD69B` · texto `#3BE0A8` · suave `#0F3A2E` | quem recebe o desafio, "Priorizar" |
| Sol (dinheiro, número-chave) | `#FFC83D` · suave `#FFF1C9` | `#FFD25E` · suave `#3B3212` | marca-texto atrás do número, cupom |
| coral (sai, silêncio) | `#FF5A47` · texto `#C43B15` | `#FF7563` | quem sai; anel vazado = não acordar |
| neutro | `#8A939C` | `#6F8191` | sem contato, holdout, "Manter" |

Cor tem função fixa nos quatro produtos: verde = desafio/retém, Sol = cupom/dinheiro, coral = saída/silêncio (sempre anel vazado), cinza = sem contato.

### Tipografia (HTML: Archivo + JetBrains Mono embutidas em base64)

| Estilo | Especificação | A | B |
|---|---|---|---|
| Display (capas) | Archivo 800 itálico, entrelinha 0,9, tracking −0,045em | 158 px | 122 px |
| Título-conclusão | Archivo 800, tracking −0,028em, até 2 linhas | 62 px (slide) · 50 px (doc) · 46 px (app) | 60 px |
| "E daí?" | Archivo 400, secundário, negrito só no dado | 25–27 px (slide) · 23 px (doc) | 24–26 px |
| Número-chave | Archivo ExtraBold Condensed, tabular | 54–150 px | 60–150 px |
| Corpo | Archivo 400, entrelinha 1,5–1,58 | 17,5 px (doc) · 16 px (app) | igual |
| Rótulo/olho/fonte | JetBrains Mono 400, caixa alta, tracking 0,14em | 12,5–16 px | igual, em verde |

Pisos: 14 px em rótulo de slide, 12 px em rótulo de app/documento. Se não couber, corta-se texto.

### Espaço, raio, sombra

- **Grade:** slide 1920 × 1080, margem 96, 12 colunas com calha 24; documento e app com 1600 de largura útil e margens 96/64. Base de 4 px (8, 12, 16, 24, 32, 40, 64).
- **A:** sem caixas. Um bloco começa com fio de 2 px em tinta e separa itens com fio de 1 px; raio 0 (6 px só em marca-texto e pílulas 999). Sombra só no cartão do e-mail (`0 1px 2px #0D1B2A14, 0 4px 12px #0D1B2A0F`) e na sombra real do 3D.
- **B:** cartões de vidro, raio 20, borda branca a 10–12%, luz interna (`inset 0 1px 0` a 6%), sombra `0 24px 60px` preto a 45%; brilho (glow) só em elemento ativo ou número-chave.

### Componentes (iguais nos quatro produtos)

1. **Cabeçalho-fólio:** marca à esquerda, seção ao centro, contexto à direita, em mono; fio abaixo.
2. **Título-conclusão + "e daí?"** com um único marca-texto Sol no número que importa.
3. **Número anotado:** olho em mono, número condensado, uma linha de leitura, fio até o dado (A) ou cor igual à da luz (B).
4. **Selo de decisão:** pílula (Priorizar, Manter, a validar tracejado); "não acordar" é sempre o anel coral.
5. **Régua do score:** mesma régua em raiz no deck, na tabela-mestra (lift) e no app, com os cortes marcados.
6. **Rota:** traço verde grosso de ponta redonda, pino coral no início e anel no fim, para progresso do deck e marcos do plano.
7. **Tabela:** cabeçalho em mono, linhas com fio de 1 px, números condensados à direita, barra embutida; a decisão vai na linha do grupo.
8. **Prompt em blocos:** uma cor por bloco e a mesma cor sublinha, na mensagem, o trecho que veio dele.

### Onde aplicar

- **Decks:** como nos HTML desta pasta.
- **Plano (HTML longo):** abertura de seção com número gigante, bloco "a regra", cartões de segmento e tabela-mestra (`frames/*_plano.html`). Em B, prever `@media print` com os tokens de A.
- **App (Marimo):** só HTML e CSS (`mo.Html` ou `anywidget`), sem JS nesta aba; as fontes entram num único `<style>` em base64; os tokens viram variáveis CSS no topo. 3D fica restrito à aba Carteira.
- **Excel:** ver abaixo.

### Excel · aba Capa (o que o Excel consegue fazer)

O Excel do professor não tem Archivo: usar **Bahnschrift** (títulos e números; "Bahnschrift SemiBold Condensed" nos KPIs) e **Segoe UI** (texto), com reserva Calibri/Arial. Linhas de grade desligadas; zoom 100%.

- **Colunas:** A = 3; B a M = 17,5 cada (12 colunas iguais; os blocos são mesclagens de 2, 3, 4 ou 5 colunas).
- **Alturas (pt):** respiro 9 · título 39 · subtítulo 18 · régua 6 (borda inferior grossa) · seletor 25,5 · rótulo de seção 21 · cabeçalho de tabela 19,5 · linha de tabela 22,5 a 25,5 · KPI 19,5 + 42 + 21.
- **Estilos de célula:**
  - Título: Bahnschrift SemiBold 26, tinta. Subtítulo: Segoe UI 10, secundário.
  - Rótulo de seção: Segoe UI 9 negrito, caixa alta, verde-texto.
  - KPI (3 linhas mescladas em 3 colunas): borda superior de 2,25 pt na cor do tema do KPI; rótulo Segoe UI 9 caixa alta; número Bahnschrift SemiBold Condensed 34; nota Segoe UI 9; barra de dados (formatação condicional, sólida, verde, mín. 0 e máx. 1) na célula de percentual.
  - Cabeçalho de tabela: preenchimento `#0D1B2A` (A) ou `#1B2E44` (B), texto branco, Segoe UI 9 negrito caixa alta.
  - Linha: borda inferior fina `#DCE3DF` (A) ou `#24364A` (B); número Bahnschrift SemiBold 13 à direita; formato `"R$" #.##0;[Vermelho]-"R$" #.##0`, `0,0"×"`, `0,0%`.
  - Linha de resultado: bordas superior e inferior médias; valor em preenchimento Sol.
  - Seletor de cenário: validação de lista, preenchimento Sol, borda fina tinta.
  - "E daí?": mesclado, quebra de texto, borda esquerda grossa Sol, Segoe UI 11.
  - Check: célula verde com texto escuro em negrito ("TUDO OK").
- **Gráfico nativo:** colunas agrupadas, uma série, cor por ponto (cinza, verde, tinta), sem linhas de grade, sem eixo de valores, rótulos de dados Bahnschrift 14, sem título (o título é a célula acima), área de plotagem sem borda.
- **Direção A:** folha `#F5F8F6`, blocos brancos. **Direção B:** folha inteira `#0B1622`, blocos `#13212F`, texto `#EEF3F1` (selecionar tudo e preencher; funciona em qualquer Excel).
- **Guias:** Capa verde, Premissas azul, cálculos verde-escuro, Checks coral, Base cinza (já estão assim).

## Refazer

```
python src/montar.py                 # direcao_A.html, direcao_B.html, frames/*.html
python src/capturar.py pngs A        # A_capa.png, A_s2.png, A_s4.png
python src/capturar.py frames A      # A_plano.png, A_app.png, A_excel.png
python src/capturar.py video A       # A.mp4 (quadros PNG sem perda; 5 a 8 min)
python src/capturar.py olhar A 8599  # quadro solto em _qa/ para revisar
```

## Lições para aplicar ao resto

1. Compor na tela e desprojetar no chão (capa A) acerta o enquadramento de primeira; afinar câmera por tentativa custou quatro voltas no slide 4 de B.
2. Rótulo preso ao 3D só depois de a câmera parar; durante o movimento, mostrar só a cena.
3. Um quadro final por slide (`capturar.py olhar`) antes do vídeo: o vídeo só serve para conferir ritmo e transições.
4. Emissão alta + ACES lava a cor da marca: manter a luminância das instâncias perto de 1 e deixar o bloom só para o Sol.
5. Em gráfico com miolo apertado (quadrante), trocar a escala (log) e posicionar rótulos à mão vale mais que qualquer algoritmo.
