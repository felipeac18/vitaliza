# Ghost deck S10 · Vitaliza (tarefa 1.3)

> Esqueleto narrativo do Board Deck (Artefato 2), do Plano de Intervenção e da Apresentação executiva da Tecnologia, escrito **antes** dos números finais. Data: 24/11/2026. Fonte da verdade: `Resolução\Entregaveis Semana 10\PLANO_S10.md` (política "um score, três cortes", matriz conceito × entregável, checklist N1–N14 / TC1–TC11).
> Quem constrói (1.6 deck, 1.7 plano, 1.9 tecnologia) segue a ordem, os títulos e os visuais daqui e troca cada `{{chave}}` pelo valor publicado no `results.json`.

## 0. Convenções

- `{{chave}}` = número que o núcleo de decisão (1.1a/b/c) publica. **Os nomes são propostos**; o contrato `docs/contrato_numeros_s10.md` (1.1a) manda. Se o nome mudar, trocar aqui por localizar/substituir.
- `(valor)` logo depois da chave = valor atual no `results.json` (política antiga, corte no pico) ou chave já existente. Serve de referência de ordem de grandeza, **não vai para o slide**.
- `(≈ valor †)` = conta feita por este ghost sobre `outputs/cache/carteira_30_09.parquet` e `results.json` em 24/11 (refazer no `roi.py`). As contas † estão em 6.3.
- `[H]` = hipótese/premissa do grupo; `[ext]` = número externo ao case (marcar no slide como tal).
- Rodapé de todo slide: fonte + chave + notebook (o docx exige "célula ou gráfico do notebook" nos slides 2, 4 e 5: `{{nb.*}}` = nº do notebook e da célula, preencher no build).
- Visual: **SVG 2D animado** (barras crescem, linhas se desenham, 600–900 ms, `prefers-reduced-motion` respeitado); **three.js só na capa**, com fallback estático. Todo visual prova uma frase; se não prova, sai.
- Teste dos 10 segundos: o título sozinho conta a história. Lidos em sequência, os 6 títulos são o resumo executivo.

---

## 1. A tese e a pirâmide

### 1.1 A tese em 1 frase
**Para reter, a Vitaliza precisa agir antes da saída, porque 2 em cada 3 cancelamentos acontecem na loja, onde não há tela para reagir; e o score se paga pelo erro caro que evita: desafio grátis para quase todos, cupom só acima do corte e silêncio para quem o contato acorda.**

Versão de capa (8 palavras): *Agir antes, gastar onde se paga, calar quem acorda.*

### 1.2 Pirâmide (Minto)

**Recomendação (governing thought):** aprovar o **Caminho B dirigido, "um score, três cortes"**, por **10 semanas**, com até **R$ {{pedido.teto_mes_brl}}/mês** do CRM já orçado (R$ 40 mil/mês) e **gate de reavaliação na semana 10**.

| # | Argumento (por quê) | Evidências (número · chave) |
|---|---|---|
| 1 | **Só agir antes alcança o problema.** Reagir no cancelamento chega tarde para 2 em cada 3 saídas. | 67% das saídas de jun–set pela loja (2.271 de 3.389 · `churn.pesquisa.encerradas_jun_set_loja/_total`) · a tela do site vê ~280 saídas/mês † · reagir **depois** do aviso não funcionou em agosto: religamento +0,2 p.p. [−2,4; +2,9] (`campanha.religamento_desligados_desafio`) · agir **antes** funcionou: desafio −3,5 p.p. no mensal e −3,4 p.p. no anual ativo (`campanha.mensal_desafio`, `campanha.anual_ligado_ativo_desafio`) · A rende ~R$ 8–13 mil por janela de 2 meses † contra B {{roi_s10.valor_onda_brl}} (31,3 mil) |
| 2 | **O score decide onde o dinheiro se paga, e evita o prejuízo.** O valor do modelo está no erro caro que ele impede, não em quem ele manda contatar. | desafio por e-mail+push se paga com 1,7% de acerto e o modelo entrega 13% → cobertura (`politica.trade_off_fila.escolhido`) · cupom só acima de t* ≈ 0,30 † (cada falso positivo queima ≈ R$ 5,91 †) · **cupom para todo o mensal ≈ −R$ 17,8 mil por onda †** · com contato escasso, o score rende R$ 7,0 mil a mais que o estrato (`politica.onde_o_modelo_paga.10pct`) · CS exigiria 55–66% de precisão e o topo-300 dá 50% [37; 60] → teste, não camada (`backtest.pontos_operacao`) · anual parado: mesmo risco do anual ativo (9,3% × 9,4%) e reação oposta (+22 × −3,4 p.p.) → silêncio, R$ 25,1 mil de dano evitado (`politica.dano_evitado`) |
| 3 | **O risco é pequeno, medido e reversível.** | custo esperado {{roi_s10.custo_caixa_brl}} (9,7 mil) dentro do CRM · holdout 10% e testes com poder declarado (`exp_s10.*`) · pior cenário de reversão {{roi_s10.cenarios_reversao.pess}} visível no gate da semana 10 antes de escalar · maior incerteza (persistência φ) tem sinal e plano B · IA custa R$ 500/mês de linha (lote real R$ 8,19 · `genai.custo`) |

**Melhor objeção (do lado A) e resposta**, usada no Slide 4:
> *"Se o desafio vai para quase todos, o modelo não está decidindo nada. Por que não ficar com A, que é mais simples?"*
> Resposta: "No desafio, concordamos, e por isso ele vai para quase todos: errar custa R$ 0,51. O score decide onde o erro é caro. **Cupom para todo o mensal perde ≈ R$ 17,8 mil por onda †; só acima do corte ele fica no azul.** Com WhatsApp e CS limitados, o score rende R$ 7,0 mil a mais que o estrato. E A não alcança 2 em cada 3 saídas: quando reagimos depois do aviso, em agosto, o religamento não se mexeu (+0,2 p.p.)."

---

## 2. Board Deck (capa + 6 slides + apêndice A–F)

Palco 16:9 (1920×1080), PDF primário. Por slide: no máximo 1 visual principal + 1 bloco lateral + rodapé. Corpo ≥ 22 px no palco. Jargão proibido no corpo (π, φ, Holm, IPW, Platt, SHAP): vai para nota ou apêndice.

### Capa
- **Título:** Plano de Inteligência de Retenção · Vitaliza
- **Subtítulo:** Agir antes, gastar onde se paga, calar quem acorda. Recomendação ao Conselho · dez/2026 · Grupo 12.
- **Visual:** three.js com 14.753 pontos (um por pagante): a maioria em âmbar suave (desafio), um anel pequeno aceso (acima do corte do cupom, {{cortes.cupom.n}} ≈ 295 †), 609 pontos apagados (silêncio). Fallback: o mesmo em SVG estático.
- **Nota do apresentador:** "Vamos pedir uma decisão: como usar o CRM que já existe. Em seis telas: o problema, quem sai, as duas apostas, o que propomos e o pedido, quanto volta, o que pode dar errado."

---

### Slide 1 · Diagnóstico (o que está acontecendo e por que agir agora)

- **Título:** O churn subiu para 6,6%, e 2 em cada 3 saídas acontecem na loja (14 palavras)
- **E daí?:** Repor quem sai custa R$ 109 mil por mês em CAC, e a tela de cancelar só vê 1 em cada 3 saídas: para reter, é preciso agir antes.
- **Visual:**
  1. Linha mensal do churn jan/25–set/26 (SVG, a linha se desenha), com as médias 2025 (5,6%) e 2026 (6,6%) e o pico de abril (8,1%) anotado. **Prova:** a alta é real e de 2026.
  2. Barra empilhada única "saídas jun–set": site 33% (rótulo "a tela de cancelar vê isto") × loja 67% (rótulo "só avisa depois"). **Prova:** o ponto cego de reagir no cancelamento.
  3. Três KPIs grandes: **6,6%/mês** · **R$ 109 mil/mês para repor** · **LTV/CAC 2,3**.
- **Números com chave:**
  - churn 5,6% → 6,6% (`base.churn_medio_2025`, `base.churn_medio_2026`); pico 8,1% abr/26 (`base.churn_abr26`); mensal 10,8% (`churn.media_por_plano.mensal_2026`)
  - {{diag.perdas_mes_2026}} (≈ 924/mês †, média de `churn.serie_mensal` 2026)
  - {{diag.reposicao_cac_mes_brl}} (≈ R$ 109,1 mil † = 924 × CAC R$ 118; substitui os "R$ 115 mil" do deck antigo, que usavam 974 teóricos)
  - {{diag.mrr_perdido_mes_brl}} (≈ R$ 36,9 mil † = 924 × R$ 39,90; teto, pois 57% são anuais a R$ 24,99/mês)
  - LTV R$ 274 e LTV/CAC 2,33 (`mercado.ltv_mensal_loja`, `mercado.ltv_sobre_cac`); referência 3,0 = [ext]
  - {{diag.pct_saidas_loja}} (≈ 67% † = 2.271 ÷ 3.389); 70% da base paga pela loja (`base.canal_pct`): **usar 67% para saídas e 70% para base; nunca o "um terço" do docx**
  - 92% das saídas são decisão (`churn.composicao_perdas_share.2026`)
  - Por que agora: Strava lançou personalização (Athlete Intelligence, out/2024) e comprou o Runna (abr/2025) (enunciado p.2)
- **Pergunta que fecha o slide:** *Onde gastar os R$ 40 mil/mês do CRM: reagir no cancelamento (A) ou prever e agir antes (B)?*
- **Rodapé (fonte):** Dados da Vitaliza, corte 30/09/2026 · `results.json`: base.*, churn.*, mercado.* · nb 03_churn ({{nb.s1}}).
- **Rodapé de versão (obrigatório):** *Versão dos números: enunciado + dados entregues (14.753 pagantes em 30/09/2026; churn 6,6%; CAC R$ 118; CRM R$ 40 mil/mês). A régua da Aula 7 cita o "case v2" (≈ 28 mil; 10,2%; CAC R$ 142; LTV R$ 287), que não se reproduz com os dados; {{sens_v2.frase}} (Anexo E). results.json de {{versao.data}}.* (A frase "a decisão não muda" só entra depois do cálculo de `sens_v2`; ressalva Fable 1.)
- **Nota do apresentador:** "O churn subiu um ponto em 2026, puxado pelo mensal. Repor cada saída custa R$ 118; reter custa centavos. O problema é onde a saída acontece: 2 em cada 3 pela loja, onde a Vitaliza só recebe o aviso depois. Esta é a pergunta do deck."
- **Checklist:** N10 (slide 1), N12 (nota de versão v2), N13 (KPIs visuais, pouco texto), T4 (número com origem).

---

### Slide 2 · Quem cancela (o que os dados dizem)

- **Título:** Quem perdeu o ritmo tem o dobro do risco; anual parado fica quieto (13 palavras)
- **E daí?:** O valor por assinante quase não muda entre personas (R$ 112–117); o que decide é o risco previsto e a reação ao contato. Por isso o desafio barato vai a quase todos, o cupom só ao topo do risco, e o anual parado recebe silêncio.
- **Critério de valor declarado (no slide, 1 linha):** *Valor = receita líquida de 12 meses que a retenção preserva (R$ 130 no mensal, R$ 103 no anual) × risco previsto = valor em risco. Para quem chegou há até 6 meses, somamos o potencial: repor essa pessoa custa um CAC de R$ 118.*
- **Visual:** matriz **Valor × Risco** (SVG, bolhas entram em sequência).
  - Eixo x = risco previsto pelo modelo (p̂ médio dos ativos, calibrado); linha vertical no p̂ médio da base ({{seg_board.p_base}} ≈ 12% †).
  - Eixo y = valor em risco do grupo (R$); linha horizontal na mediana.
  - Bolha = tamanho (n); **cor = reação ao contato medida em agosto** (verde: o contato reduz a saída; vermelho: o contato acorda). Esta terceira dimensão é a tese própria do grupo.
  - Quadrantes com os nomes da Aula 5: Priorizar · Proteger · Monitorar · Manter; zona externa **Não acordar**.
  - A bolha de Rotina firme se divide em duas: **chegando (≤ 6 meses)** e **veterana**. É o "depois" do Artefato 1.
- **Os 4 cartões (MECE: somam 14.753; números de `plano_s10.segmentos` × `plano_s10.persona_fila`, um só universo, carteira de 30/09):**

| Persona (nome de comportamento) | n · % base | Risco previsto (P1 / P2) | Valor em risco | Quadrante | Decisão | Driver [H] (1 linha; detalhe no Plano) | Limite (o que o dado não diz) |
|---|---|---|---|---|---|---|---|
| **Perdendo o ritmo** | {{seg_board.perdendo.n}} (863 · 5,8%) | {{…p_P1}} (30,7%) / {{…p_P2}} (12,8%): ~2× a média | (R$ 9,8 mil · `segmentos.lista`) | Monitorar → ação barata + cupom no topo | **Intervir agora**: desafio "2 treinos nesta semana"; cupom só se p ≥ t* ({{cortes.cupom.por_persona.perdendo}} ≈ 70 † dos acima do corte) | Quebra de rotina (lesão, viagem, fim de ciclo) | Não sabemos o motivo da quebra; n < 100 por braço na campanha |
| **Rotina firme** · chegando (≤ 6 m) / veterana | {{seg_board.rotina.n}} (10.805 · 73,2%) · {{seg_board.chegando.n}} (≤ 5.138 na base toda) | 14,1% / 9,4%; chegando: 17,7% / 11,2% (`plano_s10.segmentos.fases`) | (R$ 148,7 mil) | Chegando = **Priorizar** (50% do ganho, 77% do top-300); veterana = **Proteger** | **Intervir barato**: desafio por modalidade (8 ganchos); cupom só acima de t* | Chegando: hábito não formado; veterana: platô/novidade [H] | Modalidade principal ≈ 60% dos treinos; drivers por esporte são descritivos |
| **Treina em companhia** | {{seg_board.companhia.n}} (777 · 5,3%) | 11,4% / 7,4% (menor risco) | (R$ 8,6 mil) | Manter | **Monitorar**: desafio em dupla/grupo, sem desconto | Rede: fica enquanto o grupo fica [H] | Sem leitura da campanha (n < 100/braço); seguir ≠ treinar junto |
| **Em pausa** (inclui o anual parado) | {{seg_board.pausa.n}} (2.308 · 15,6%): 1.421 já desligaram a renovação; 584 anuais parados | ativos 12,4% | (R$ 9,7 mil) | **Não acordar** (parados) · R → teste | **Deixar quieto** os parados; quem já desligou entra só nos testes do Slide 3 | Esquecimento: paga sem usar; a mensagem lembra a cobrança [H] | Só sabemos que o contato acorda, não por quê |

- **Caixa "Não acordar" (destaque, vermelho):** *Mesmo risco, reação oposta.* Anual parado: risco previsto 9,3%, igual ao anual ativo (9,4%). Com qualquer contato, a saída sobe de 8% para 30% (+22 p.p. [16,9; 27,0]); no anual ativo, o desafio a reduz em 3,4 p.p. → **609 (4,1%) ficam quietos** (549 fora do holdout). Chaves: `politica.curva_arena.risco_P2_parado_x_ativo`, `campanha.anual_ligado_parado_qualquer`, `politica.dano_evitado.ponte_n`. Os 609 são 584 de Em pausa + 25 de Perdendo o ritmo: dizer isso para não parecer número solto.
- **Faixa "Antes × depois do Artefato 1" (1 linha):** *Antes: 4 personas com churn histórico (37–38% em 60 dias, só mensal). Depois: risco atual previsto pelo modelo, tempo de casa como 2º eixo (o fator nº 1 do modelo) e os 4 grupos somando a base inteira.* Mudança após 24/11: os rótulos do Board passam a ser os do app (persona → segmento), e os quatro cartões somam a base inteira.
- **Rodapé (fonte):** carteira de 30/09 · `plano_s10.segmentos`, `plano_s10.persona_fila`, `segmentos.lista` · nb 16_segmentos_risco ({{nb.s2}}) · *Personas descrevem comportamento; sem foto nem biografia; idade e gênero não são gatilho (LGPD).*
- **Nota do apresentador:** "Quatro grupos que somam a base inteira, com o risco do modelo. O valor por pessoa quase não muda; o que muda a decisão é o risco e como cada grupo reage ao contato. O anual parado tem o mesmo risco do ativo e reage ao contrário: por isso fica quieto, e o Conselho precisa aceitar isso."
- **Checklist:** N1 (segmentos do modelo, oferta por segmento), N2 (driver 1 linha), N9 (não contatar), N10 (régua A7: valor declarado, quadrante, Limite, intervir/monitorar/deixar ir, sleeping dogs), N14, N12 (antes × depois).

---

### Slide 3 · As duas apostas (o que cada caminho entrega)

- **Título:** Reagir no cancelamento só alcança 1 em 3 saídas; agir antes alcança as outras 2 (15 palavras)
- **E daí?:** Com as mesmas premissas, agir antes rende ~{{caminho_b_sobre_a_x}}× mais por janela (≈ 3× †); o preço é um risco maior, que se mede e se corta. A melhor versão de A, agir no intervalo entre os dois avisos da loja, entra no plano como teste.
- **Visual:**
  1. **Barras de intervalo (SVG)** em R$ por janela de 2 meses: A = faixa de recuperação 15–25% [ext]; B = faixa pessimista–otimista só de reversão, com o ponto base marcado. **Prova:** B rende mais mesmo no meio da faixa, e a incerteza de B é maior.
  2. **Tabela A × B em 5 linhas** (curta, sem veredito: "um conselheiro de A e um de B concordam que é justa").

| | **A · Reagir no cancelamento** | **B · Prever e agir antes** |
|---|---|---|
| Alcance | Tela do site: {{caminho_a.saidas_site_mes}} (≈ 280/mês †) = 1 em 3 saídas. Loja (67%): só depois do aviso; hoje são 2.250 com renovação desligada (`base.publico_R`) | Todos os ativos antes do aviso: {{cortes.cobertura.n}} (10.606) com desafio; cupom e canais caros só no topo; 609 calados de propósito |
| Impacto (R$) | {{caminho_a.valor_onda_brl}} (≈ R$ 7,9–13,1 mil por 2 meses † = 280 × 15–25% [ext] × R$ 130 de valor de reter − cupom R$ 35,91 por aceite; teto, pois não é incremental). **Dado do grupo:** contatar quem já desligou não reverteu nada em agosto (+0,2 p.p., n.s.) | {{roi_s10.valor_onda_brl}} (31,3 mil) por onda; faixa {{roi_s10.cenarios_reversao.pess}}–{{…otim}}; P(valor > 0) {{roi_s10.p_lucro_pos}} (97,6%) |
| Prazo | Tela de oferta no site: ~4 semanas [ext, docx]; na loja, depende de Apple/Google | Protótipo pronto (modelo, regra, app, mensagens): onda 1 na semana 1, leitura na semana 10 |
| Risco | Cego para 67% das saídas; ensina a clicar em "cancelar" para ganhar desconto [H] | Acordar quem ia ficar (+22 p.p. nos parados) → silêncio para eles; efeito do desafio não confirmado após correção múltipla → holdout e gate; modelo envelhece |
| Frente ao Strava | Não responde: é reativo | Personalização preditiva vira piso competitivo; B coloca a Vitaliza nesse piso |

- **Números com chave:** `churn.pesquisa.encerradas_jun_set_site` (1.118 em 4 meses) → {{caminho_a.saidas_site_mes}}; {{caminho_a.recuperacao}} (0,15/0,20/0,25 [ext]); `politica.break_even.valor_retencao_P1_brl` (129,65); cupom R$ 35,91 (enunciado); `campanha.religamento_desligados_desafio` (+0,23 p.p.; IC [−2,41; +2,86]; p 0,87); {{roi_s10.*}}.
- **Rodapé (fonte):** A: benchmark de 15–25% do material da disciplina, não medido no case [ext]; B: `roi.py` (cenários só de reversão) · nb 05_campanha, 15_roi ({{nb.s3}}).
- **Nota do apresentador:** "A é rápido e barato, mas só vê quem cancela pelo site. Para os outros dois terços, a Vitaliza só sabe depois do aviso, e em agosto, falar com quem já tinha desligado não mudou nada. B alcança todos antes do aviso, rende umas três vezes mais e tem mais risco. Ainda não escolhemos: o próximo slide escolhe."
- **Checklist:** N10 (A × B com R$: impacto, prazo, risco, concorrência), N4 (R$ com premissas), N8 (só incremental: A marcado como teto).

---

### Slide 4 · A recomendação e o pedido (o que vocês propõem)

- **Título:** Aprovem B dirigido por 10 semanas: R$ {{pedido.teto_mes_mil}} mil/mês do CRM, gate na semana 10 (≤ 15 palavras com o número)
- **E daí?:** Não pedimos dinheiro novo; pedimos para gastar o CRM de outro jeito. Um score decide três coisas: quem recebe o desafio grátis (quase todos), quem merece o cupom (só acima do corte) e quem fica quieto. O que ainda não sabemos, cada onda testa.
- **Layout (pedido no topo; régua e critério no meio; marcos embaixo):**
  1. **Faixa do pedido (topo, caixa de destaque):**
     > **O Conselho aprova:** (1) até **R$ {{pedido.teto_mes_brl}}/mês** do orçamento de CRM de R$ 40 mil (custo esperado **R$ {{pedido.custo_esperado_mes_brl}}**; IA incluída), por **10 semanas**, no máximo R$ {{pedido.teto_10sem_brl}}; (2) o **silêncio deliberado** para {{cortes.fora.n_quietos}} (549) anuais parados e **10% de holdout permanente** (custo de oportunidade {{roi_s10.custo_holdout_brl}} (4,4 mil): o preço de medir); (3) a **regra do gate da semana 10**: *escalar* se o grupo tratado sair menos que o holdout com IC80% unilateral > 0 e custo por retido < CAC; *ajustar* (subir o corte do cupom) se o resgate passar de {{kpis_s10.r_gatilho}}; *parar* o desafio no estrato se o efeito for ≤ 0.
     Referência: hoje a reserva é R$ 39,98 mil (`politica.carteira_30_09.estresse_caixa_brl`), quase toda para cupons com resgate de 100%. Com cupom só acima do corte, a reserva cai para ≈ R$ 9 mil e o custo esperado para ≈ R$ 5 mil por mês †. **O pedido real fica em ~1/4 do CRM.** Se o gate passar, o ano custa no máximo {{pedido.ano_brl}} (≤ 12 × teto; contraponto aos "R$ 600 mil" do case v2).
  2. **Faixa central esquerda · "Um score, três cortes" (visual principal):** régua horizontal do score 0 → 1 (SVG), com 3 marcadores e, abaixo de cada um, clientes/mês, precisão, recall e custo do erro:

| Corte | Regra | Clientes | Precisão / recall | Custo do falso positivo | Qual erro pesa |
|---|---|---|---|---|---|
| **Cobertura** (e-mail + push, desafio) | p ≥ {{cortes.cobertura.p_star}} (≈ 2% †; break-even 1,7% no mensal e 1,3% no anual) | {{cortes.cobertura.n}} (10.606; {{…pct_base}} ≈ 72% da base) | 13% / 97% (`politica.trade_off_fila.escolhido`) | R$ 0,51 | **Recall**: errar custa R$ 0,51, acertar vale ~R$ 30 |
| **Cupom** (só mensal; 50/50 contra desafio no E1) | p ≥ {{cortes.cupom.t_star}} (≈ 0,30 †; faixa {{cortes.cupom.faixa}} ≈ 0,25–0,35, curva chata) | {{cortes.cupom.n}} (≈ 295 † = 5,4% do mensal, 2% da base) | ≈ 46% / 17% † | {{cortes.cupom.custo_fp_brl}} (≈ R$ 5,91 † = resgate 16,4% × R$ 35,91) | **Precisão**: cada falso positivo queima um cupom |
| **WhatsApp / CS** (testes top-N, tetos do enunciado) | top {{cortes.whatsapp.n}} (≤ 1.500) / top {{cortes.cs.n}} (≤ 300) | 873 / 155 hoje | 30% / 33% e 50% [37; 60] / 11% (`backtest.pontos_operacao`) | R$ 0,90 / R$ 18,50 | CS precisaria de 55–66% de precisão: não se paga pelo score → **teste** |

     Abaixo da régua, **os 3 clientes reais como pontos na régua** (detalhe no Anexo C): **{{clientes.c1.id}}** (u_0ef1b183 · Perdendo o ritmo · mensal · score 0,589 → acima do corte → E1, cupom ou desafio por sorteio) · **{{clientes.c2.id}}** (u_003a5b4f · Rotina firme/Estúdio · mensal · 0,245 → abaixo do corte → só desafio; "aqui o corte dói") · **{{clientes.c3.id}}** (u_0055bddd · Em pausa · anual parado · 0,44 → **silêncio**, mesmo com score maior que o de C2: *score sem contexto engana*).
  3. **Faixa central direita · "Por que este corte" (critério + quem fica de fora):**
     - **Critério:** o cupom entra onde o ganho extra paga o resgate: t* = (resgate × R$ 35,91) ÷ (uplift extra do cupom × valor de reter) †. Validado nas dobras: a precisão acima de t* supera o break-even com IC ({{cortes.cupom.validacao_dobras}}).
     - **Perda pelos falsos negativos (fórmula da Aula 7)**, abaixo de t*: N × churn × (1 − recall) × LTV = {{cortes.cupom.perda_fn_bruta_brl}} (≈ R$ 180 mil de LTV bruto †). O cupom salvaria só {{cortes.cupom.perda_fn_uplift_brl}} (≈ R$ 12,7 mil †) e custaria ≈ R$ 30,5 mil † → **abaixo do corte, o cupom destrói ≈ R$ 17,8 mil por onda.**
     - **Mini-matriz de payoff (4 cortes × 3 estados de resgate, persistência e uplift):** Maximin escolhe {{payoff.escolha.maximin}}, Laplace {{payoff.escolha.laplace}}, Maximax {{payoff.escolha.maximax}}, minimax regret {{payoff.escolha.regret}} → **recomendamos {{payoff.recomendado}}** porque {{payoff.porque}}. (Matriz completa no Plano e no Excel.)
     - **Quem fica de fora, e o Conselho aceita:** {{cortes.fora.n_quietos}} (549) parados (silêncio protege R$ 25,1 mil); {{cortes.fora.n_abaixo_pstar}} (75) abaixo da cobertura (o contato custa mais do que salva; ex.: u_0f288fdf, score 0,016); {{cortes.fora.n_sem_cupom}} (≈ 5.171 † mensais abaixo de t*: recebem o desafio, não o cupom); holdout {{exp_s10.holdout.n}} (1.504). *Ficam de fora porque o Conselho aceitou esse risco, não porque o modelo errou.*
     - **Frase de precisão/recall do grupo (24/11):** *"No desafio, pesa o recall, porque errar custa R$ 0,51 e acertar vale ~R$ 30; no cupom, pesa a precisão, porque cada falso positivo queima ≈ R$ 5,91. Na onda 1, queremos verificar se o resgate fica abaixo de {{kpis_s10.r_gatilho}} e se o corte de 0,30 se sustenta."* Antes: um corte só, no pico da curva de lucro (contatar 79%, precisão 13%). Depois da Aula 7 (24/11): um score, três cortes. (Frase e calibração datadas pelo grupo, sem atribuir à aula: ressalva Fable 2.)
  4. **Faixa de baixo · marcos das 10 semanas (linha do tempo SVG):** **S1** sorteio (holdout 10%, E1 acima de t*, testes de canal), SRM, briefing por segmento no app, onda 1 enviada (e-mail no dia 0, push no dia 3) · **S4 (dia 30)** gate de segurança: SRM, descadastro/reclamação, desligamento entre anuais tratados, resgate do cupom × gatilho · **S6** onda 2 com corte ajustado pelo resgate medido; primeiro rótulo real (out–nov) chega → checar calibração · **S10** gate de valor: tratado × holdout, custo por retido × CAC, E1/E2/E3 → **escalar, ajustar ou parar**.
  5. **Callout "A melhor objeção"** (canto, 3 linhas): a objeção da seção 1.2 e a resposta com os 3 números (−R$ 17,8 mil †; R$ 7,0 mil; +0,2 p.p.).
- **Segmento atacado primeiro (docx):** mensal **chegando + perdendo o ritmo** acima de t* (maior p̂ e 50% do ganho).
- **Rodapé (fonte):** `politica.trade_off_fila`, `backtest.pontos_operacao`, {{cortes.*}}, {{payoff.*}} · nb 12_regra_pi + {{nb.s4_novo}} (notebook 17+ do 1.1a) · clientes: carteira de 30/09 ({{nb.s4_clientes}}).
- **Nota do apresentador:** "Pedimos menos do que o orçamento já aprovado. O mesmo score dá três respostas: desafio quase para todos, porque errar é barato; cupom só para o topo, porque errar queima dinheiro; silêncio para quem o contato acorda. Na semana 10 o holdout diz se escalamos, ajustamos ou paramos."
- **Checklist:** N10 (threshold + critério + quem fica de fora, 3 clientes, marcos, **pedido explícito**), N11 (fórmula da perda e payoff Maximin/Laplace/Maximax/regret), N9, N3 (gate), N8 (tetos e orçamento), N13 (tese própria + melhor objeção com número), N12 (frase de precisão/recall; decisão mudada após a A7).

---

### Slide 5 · Plano, ROI e métricas (quanto custa, quanto volta, como acompanhamos)

- **Título:** A onda custa R$ {{roi_s10.custo_caixa_mil}} mil e devolve {{roi_s10.roi_x}} vezes; payback no mês {{roi_s10.payback_meses}} (14 palavras)
- **E daí?:** Mesmo com reversão baixa, a onda {{roi_s10.frase_pess}} (no pessimista); e ela resolve ~1 em cada 5 saídas da janela, sem ser bala de prata. O resto do churn pede produto e preço, fora deste pedido.
- **Visual:**
  1. **"Conta de 5 linhas" (cascata SVG, como o docx pede)**: alcançados {{roi_s10.alcancados}} → saídas evitadas {{roi_s10.saidas_evitadas}} (398 na janela; `plano_s10.kpis_retencao.total`) → retidos em 12 meses {{roi_s10.retidos_12m}} (199, × persistência) → receita preservada {{roi_s10.receita_preservada_brl}} → − custo em caixa {{roi_s10.custo_caixa_brl}} (contatos + cupons resgatados + IA) = **líquido {{roi_s10.valor_onda_brl}}**; ROI = líquido ÷ custo = {{roi_s10.roi_x}}. Fadiga e holdout aparecem à parte como "custo econômico, não caixa" (corrige a mistura de bases do "3,2×" antigo).
  2. **3 cenários mudando só a reversão** (3 barras): pessimista {{roi_s10.cenarios_reversao.pess}} · base {{…base}} · otimista {{…otim}}. Premissa no slide: *reversão = queda relativa da saída medida em agosto (desafio −24% no mensal, −39% no anual ativo); pessimista e otimista nas pontas do IC95%; persistência, churn pós-retenção e resgate fixos no base.* (Referência: só o erro dos uplifts dá P5–P95 de R$ 16,9–44,0 mil; `roi.faixa_simulada_brl.base.onda`.)
  3. **Mini-tabela "1 linha por segmento"** (o playbook mora no Plano): persona → sinal · canal · oferta · prazo de resposta. Ex.: *Perdendo o ritmo → queda de frequência · e-mail dia 0 + push dia 3 · desafio "2 treinos" (cupom se ≥ t*) · 14 dias.*
  4. **KPIs com meta e gatilho** (tabela de 5 linhas, ícone de semáforo):

| KPI | Meta (onda 1) | Gatilho (age se…) | Quando |
|---|---|---|---|
| Saídas evitadas (tratado × holdout) | {{kpis_s10.saidas_evitadas}} (398; −3,8 p.p.) | IC80% unilateral do efeito ≤ 0 → parar o desafio no estrato | S10 |
| Uplift contra holdout, por público | P1 {{…}} (−3,4 p.p.); P2 ativo {{…}} (−3,7 p.p.) | sinal invertido em qualquer público → rever o briefing desse público | S10 |
| Custo por retido incremental | ≤ {{kpis_s10.custo_por_retido_brl}} (≈ R$ 49 † = 9,7 mil ÷ 199) **< CAC R$ 118** | > R$ 118 → reter custa mais que adquirir: parar a linha | S10 / mês 6 |
| Payback | mês {{roi_s10.payback_meses}} (4) | > mês 6 → reduzir a onda ao desafio | mês 6 |
| Resgate do cupom (E1) | ≤ {{kpis_s10.r_meta}} (16,4% premissa) | > {{kpis_s10.r_gatilho}} → subir t* (t* cresce com o resgate) | S4 |
| Guardrail: desligamento entre anuais tratados e reclamações | ≤ holdout | acima do holdout em 2 semanas → ampliar a regra de silêncio | S2–S4 |

  5. **Mensagem do app (captura real)** para C1: prompt montado visível (segmento Perdendo o ritmo · faixa de risco alta · fator "tendência de treino ↓" · oferta cupom 30% × 3 meses · canal e-mail · tom "recomeço leve" · **nunca citar risco, score, saúde, renovação**) e o texto gerado. Hoje: `genai.exemplos_reais.E1B_cupom` (assunto "Bora por um treino ao ar livre?"); **regenerar pela nova política** (1.8) → {{app.captura_c1}}.
- **Custos de IA (linha explícita, N5):** tokens {{roi_s10.custo_ia_tokens_brl}} (US$ 0,25 por mil mensagens; lote real de 6.056 mensagens = US$ 1,49 · `genai.custo`) + infraestrutura {{roi_s10.custo_ia_infra_brl}} (modelo em CPU, R$ 0; Space {{app.hardware}}) + linha conservadora de R$ 500/mês = {{roi_s10.pct_ia_no_custo}} do custo.
- **Ponto de reavaliação:** S10 (gate de valor) e mês 6 (persistência medida no holdout acumulado).
- **Rodapé (fonte):** `roi.py` → `roi_s10.*`; Excel `Vitaliza_ROI_S10.xlsx` (aba Capa: conta de 5 linhas; aba Cenários; células {{excel.celulas}}) · nb 15_roi ({{nb.s5}}) · enunciado s.03 (preços, taxas, custo de servir, tetos).
- **Nota do apresentador:** "Qualquer conselheiro refaz esta conta: alcançados, evitados, receita, custo, líquido. Só a reversão muda entre os cenários. A IA custa menos de 2% da onda. Acompanhamos 5 números, cada um com o gatilho que nos faz parar."
- **Checklist:** N4 (LTV em risco, custo, conversão < 100%), N5 (tokens + infra), N6 (KPIs com meta/gatilho, payback, custo por retido < CAC), N7 (segmento → briefing → mensagem do app), N8 (só incremental; receita líquida de taxa; custo de servir R$ 4,20), N10 (3 cenários só de reversão; mensagem do app).

---

### Slide 6 · Riscos e plano B (o que pode dar errado)

- **Título:** O que mais pesa é a persistência do efeito: medimos no holdout antes de escalar (15 palavras)
- **E daí?:** Escolhemos 4 riscos que mudam a decisão, e cada um tem um sinal que aparece antes do prejuízo. Se a premissa mais frágil falhar, a recomendação encolhe (só o desafio, que custa centavos), mas não se inverte.
- **Visual:** **tornado** (SVG) do valor da onda por premissa (persistência, uplift do mensal, uplift do anual ativo, fadiga, churn pós-retenção, resgate), com a recomendação marcada em cada ponta ("segue" / "encolhe" / "para"). Ao lado, **tabela risco → sinal → plano B** e um selo **"o modelo é foto, não filme"**.

| Risco (por que este) | Impacto em R$ | Sinal precoce | Plano B |
|---|---|---|---|
| **1. O efeito não persiste** (maior alavanca, sem dado direto) | persistência 0,25 → lucro da política {{roi_s10.sens.phi_baixo}} (R$ 18,0 mil, −58%); 1,0 → {{…phi_alto}} (R$ 91,4 mil) (`politica.sensibilidade.tabela`) | saída do tratado volta ao nível do holdout depois da janela (leitura no mês 4 e no mês 6) | manter só o desafio (custo ~0); recalcular t* com a persistência medida (t* sobe quando ela cai); não escalar cupom nem canais caros |
| **2. O efeito do desafio não se repete** (não sobrevive à correção múltipla: p ajustado 0,09) | pessimista {{roi_s10.cenarios_reversao.pess}} | gate S10: efeito tratado × holdout com IC80% ≤ 0 | parar o desafio no estrato sem efeito; manter o silêncio dos parados (que já se paga) |
| **3. Acordar quem ia ficar** além dos parados | dano evitado hoje R$ 25,1 mil (faixa 9,7–30,8 · `politica.dano_evitado`): é o que se perde se a regra de silêncio falhar | desligamento de renovação entre anuais tratados > holdout nas 2 primeiras semanas; descadastros | ampliar a regra de silêncio (ex.: anual com queda forte de atividade); pausar o push |
| **4. O modelo é foto, não filme** (calibração e drift) | Platt de treino errava +3,8 p.p. (`backtest.calibracao_producao`); se o score inflar, o cupom vai para quem não precisa ({{roi_s10.sens.vies_custo_brl}}) | viés de calibração > {{validacao.gatilho_recalibracao}} (2 p.p.) no rótulo de out–nov; % acima de t* muda > 50% entre ondas | operar por percentil (top 5% do mensal) até recalibrar; Platt com o rótulo novo; re-treino trimestral |

- **"Por que esses quatro":** LGPD (mitigado: idade e gênero fora do modelo e do gatilho, ZDR, nada sensível no prompt), tom da IA (15 checagens + revisão humana de 13,6% · `genai.pregeracao`), Strava (estratégico, fora das 10 semanas) e atraso de pipeline (protótipo pronto) ficaram fora, com motivo.
- **"Se a premissa mais frágil falhar":** com persistência 0,25 **e** reversão no pessimista, {{roi_s10.pior_caso_combinado}}: o deck mostra esse número e diz o que a recomendação vira (desafio só onde o holdout confirmar efeito; cupom suspenso).
- **Rodapé (fonte):** `roi_s10.sensibilidade`, `politica.dano_evitado`, `backtest.calibracao_producao`, {{validacao.*}} · nb 15_roi, 08_backtest ({{nb.s6}}).
- **Nota do apresentador:** "O modelo é uma foto de julho; o cliente muda. O maior risco não é o modelo errar, é o efeito não durar; por isso o holdout é permanente e a decisão de escalar só vem com ele. Se tudo der errado, voltamos ao desafio, que custa centavos."
- **Checklist:** N10 (riscos com sinal e plano B; "modelo é foto, não filme"), N13 (incerteza tratada, não só declarada), N3 (ponto de reavaliação).

---

### Apêndice (A–F)

| Anexo | Título-conclusão | Conteúdo | Fonte / dono | Checklist |
|---|---|---|---|---|
| **A · Diário de decisões** | Oito decisões, uma mudada depois da Aula 7 | 5–8 entradas datadas: decisão, alternativas descartadas, **quem defendeu cada uma ({{diario.quem}}: preencher pelo grupo, não inventar)**, evidência. Sugestão: (1) **24/11: corte no pico → "um score, três cortes"** (mudada após a Aula 7); (2) desafio como padrão no mensal mesmo sem significância após correção (decisão 29); (3) silêncio para o anual parado (decisão 30); (4) LightGBM em vez de LLM zero-shot para o score (36); (5) holdout 10% permanente; (6) números do enunciado × case v2 (D-S10-1); (7) gerador de texto com guardrails e verificador (44–46); (8) CS como teste, não camada (D-S10-3) | `decisoes.md`, PLANO_S10 | N12 |
| **B · Registro de uso de IA** | A IA redigiu e comparou; o grupo decidiu segmento, corte e premissas | Por uso: ferramenta, para quê, trecho proposto, mantido/mudado/descartado e motivo (Claude: código, análise, revisão; GPT-6 Luna: mensagens; Jev: verificação; Gemini: juiz cego; LLMs do torneio: perderam para o LightGBM) | `outputs/custos_api.jsonl`, `decisoes.md` | N12 |
| **C · Três clientes reais** | O mesmo score leva a três decisões diferentes | Cartão por cliente: ID, plano, persona/segmento, score e percentil, top-3 fatores (em linguagem de negócio), corte (dentro/fora), ação, canal, mensagem. C1 u_0ef1b183 (0,589; cupom/E1) · C2 u_003a5b4f (0,245; só desafio) · C3 u_0055bddd (0,44; silêncio) · nota: u_0f288fdf (0,016; abaixo da cobertura) | {{clientes.*}} (1.1b) | N10, N12 |
| **D · A mensagem do app** | O prompt carrega segmento, score e variáveis; a mensagem não cita nenhum deles | Captura da Ficha (C1): prompt montado + texto + guardrails aprovados + custo | {{app.captura_c1}} (1.8) | N7, N12 |
| **E · Versão dos números** | Com os números do case v2, {{sens_v2.frase}} | Tabela enunciado × v2 (pagantes, churn, LTV, CAC, LTV/CAC); efeito de cada um sobre t*, valor da onda e custo por retido × CAC; o que não se reproduz (27.901; 10,2%) | {{sens_v2.*}} (1.1a) | N12 |
| **F · Mudanças desde o Artefato 1** | Do retrato ao plano: cinco mudanças | (1) churn histórico do grupo → risco atual do modelo; (2) 4 personas → 4 personas × fase de tempo de casa, somando a base; (3) corte no pico → 3 cortes; (4) CS como camada → teste; (5) rótulos unificados com o app (Rotina firme 10.805; anual parado 609 = universo, 549 = fora do holdout) | `plano_s10.*`, S5 | N12 |

---

## 3. Plano de Intervenção (10–14 páginas): o "como"

**Papel:** o deck decide, o Plano executa. **Não repete:** diagnóstico (Slide 1), comparação A × B (Slide 3), defesa da tese e objeção (Slide 4), matriz de riscos (Slide 6), conta do ROI (Excel), métricas do modelo (Model card / Tecnologia). Cita cada um em 1 linha com o número e aponta o arquivo e a página.

| Pág. | Seção (título-conclusão) | Conteúdo | Não repete (aponta) | Checklist |
|---|---|---|---|---|
| 1 | **Capa + "A decisão em 5 linhas"**: *O Conselho aprovou B dirigido; este plano diz quem recebe o quê, quando e como medimos* | pedido aprovado, 3 cortes com n, orçamento, gate S10, donos | tese e objeção → Deck s.4 | — |
| 2 | **Do score à ação**: *Cada cliente passa por 6 portas, do dado à medição* | fluxograma: dados de 30/09 → score calibrado → 3 cortes → persona/segmento/fase → briefing → mensagem (GenAI + guardrails + revisão humana) → canal e cadência → registro → leitura no holdout. Dono e SLA por porta | métricas do modelo → Tecnologia | N7 |
| 3 | **Perdendo o ritmo**: *Retomada pequena e rápida; cupom só no topo* | bloco de playbook (modelo abaixo) | — | N1, N2, N9 |
| 4–5 | **Rotina firme (8 segmentos) × fase**: *Um gancho por modalidade; quem chega tem prioridade* | tabela por segmento (driver [H], gancho, tom, oferta por corte, KPI); bloco "Chegando (≤ 6 m)" | — | N1, N2 |
| 6 | **Treina em companhia + Em pausa**: *Grupo puxa grupo; parado não se acorda* | 2 blocos; regra de silêncio escrita (critério operacional do "parado": zero atividade em todas as origens nos 2 meses antes do corte) e o holdout de 60 quietos que a testa | sleeping dogs → Deck s.2 | N9 |
| 7 | **Quem já desligou a renovação (R)**: *A janela entre os dois avisos é teste, não política* | E2 (WhatsApp) e E3 (CS): quem entra, roteiro, break-even (0,9 p.p. e 15 p.p.), o que fazer se passar | A × B → Deck s.3 | N3 |
| 8–9 | **Experimentos com poder**: *Em 10 semanas medimos o resgate; o efeito do cupom pede ondas* | tabela E1/E2/E3/holdout (hipótese, unidade, braços, n por onda, MDE, ondas para 80% de poder, desfecho, gate, decisão se passa/falha); calendário de ondas; SRM; pré-registro; regra de parada; leitura por segmento só como sinal | ROI dos testes → Excel | N3 |
| 10 | **Governança de dados e IA**: *Nada sensível entra no prompt; toda decisão tem dono e registro* | RACI (CRM, dados, CS, jurídico); LGPD (base legal, opt-out, revisão humana, idade/gênero fora); minimização no prompt; ZDR; guardrails e revisão humana (13,6%); monitoramento do modelo (calibração, drift, re-treino) e da mensagem (amostra semanal) | ética do modelo → Model card | N7, N14 |
| 11 | **Cronograma de 10 semanas**: *Quatro marcos, dois gates* | Gantt: S0–S1 preparo e sorteio · S1 onda 1 · S4 gate de segurança · S6 onda 2 e 1º rótulo · S10 gate de valor · mês 6 persistência | marcos resumidos → Deck s.4 | N3, N10 |
| 12 | **ROI resumido**: *Conta de 5 linhas, três cenários de reversão, IA abaixo de 2%* | 1 tabela + 1 frase por cenário; custos de IA; KPIs com meta/gatilho; **ponteiro para o Excel** (abas Capa, Premissas, Cenários, Sensibilidade, Checks) | a conta inteira → Excel | N4, N5, N6 |
| 13 | **Limites, premissas [H] e pendências**: *O que este plano não afirma* | persistência, resgate, fadiga, uplift a posteriori, rótulo de extração por IA, GenAI sem teste de efeito; quem decide cada pendência | limitações técnicas → Model card | N13 |

**Modelo de bloco do playbook (um por segmento; páginas 3–7):**

| Campo | Conteúdo |
|---|---|
| Quem (n, %, risco previsto, fase) | números de `plano_s10.segmentos.por_id` |
| **Driver [H]**: afirmação · métrica · critério de refutação | ver tabela abaixo |
| Sinal e gatilho | o que dispara o contato (score ≥ corte + sinal do segmento) |
| Oferta por corte | cobertura: desafio do segmento · ≥ t*: E1 (cupom 30% × 3 meses × desafio) · teste de canal |
| Canal e cadência | e-mail dia 0 + push dia 3 (1/semana); WhatsApp/CS só nos testes |
| Mensagem-tipo | briefing: tom, gancho, o que não dizer (nunca score, risco, saúde, renovação desligada, "você paga e não usa") + exemplo de 2 linhas gerado pelo app |
| Quem fica de fora | holdout, abaixo de p*, parados, sem cupom abaixo de t* |
| KPI e leitura | métrica do segmento + leitura do E1/holdout (sinal ou principal) |

**Drivers [H] com métrica e critério de refutação (N2):**

| Segmento | Afirmação [H] | Métrica | Refuta se… |
|---|---|---|---|
| Perdendo o ritmo | A quebra de rotina (lesão, viagem, fim de ciclo) tira o motivo de pagar; sem retomada em 2–3 semanas, a pessoa sai | queda de dias ativos (`x_tendencia`) e retomada de ≥ 2 treinos em 14 dias após o contato | o tratado não sai menos que o holdout do segmento **e** quem retoma 2 treinos sai tanto quanto quem não retoma |
| Chegando (≤ 6 m) | Sem hábito formado nas primeiras semanas, a assinatura não se paga para a pessoa | dias ativos nas 4 primeiras semanas | novatos com ≥ 8 dias ativos no 1º mês saem tanto quanto os com < 8 (backtest 01/05–01/08) |
| Corredor de prova | Passada a prova, some o motivo para pagar | saída em 60 dias após a data do evento (`x_evento_passou_90d`) × sem evento | saída pós-evento ≤ saída sem evento (IC) |
| Corredor de 10 km / 5 km | Platô ou hábito frágil; sensível a preço no mensal | variação de volume e ritmo em 3 meses; sessões por semana | quem evolui sai tanto quanto quem está em platô |
| Ciclista | Sazonalidade: o uso cai fora da temporada | uso por mês do ano (2025) | churn do ciclista não varia com a estação |
| Caminhante | Valor percebido baixo: um app grátis parece bastar | uso de recursos pagos (vídeo, plano) | quem usa recurso pago sai tanto quanto quem não usa |
| Estúdio / Força | Conteúdo repetido; mudança de catálogo em abr/26 | churn antes × depois de abr/26 contra outros segmentos (diferença em diferenças) | DiD ≈ 0 com IC |
| Treina em companhia | Fica enquanto o grupo fica | saída de um parceiro de treino (`treino_com`) nos 30 dias anteriores | a saída do parceiro não eleva a saída da pessoa |
| Em pausa (parado) | Paga sem usar; qualquer mensagem lembra a cobrança | desligamento após contato (+22 p.p. medido em agosto) | o holdout dos 60 quietos desliga tanto quanto os contatados em agosto (efeito era sazonal) |
| R (renovação desligada) | A decisão já foi tomada; contato barato não reverte | religamento em 60 dias (agosto: +0,2 p.p.) | E2 ≥ break-even 0,9 p.p. ou E3 ≥ 15 p.p. (aí o contato reverte e vira política) |

---

## 4. Apresentação executiva da Tecnologia (~8 slides + capa)

Mesmo palco e formato do deck. Público: avaliador de Tecnologia e Conselho técnico. **Não repete** a decisão de negócio (cita o Board Deck s.4 em 1 linha). Dona da explicação de validação, métricas, threshold técnico, erros, limitações e ética (com o Model card).

**Capa T0** · *Do dado à mensagem: um modelo que sabe quando se calar* · three.js permitido só aqui (opcional; pode reaproveitar a capa do Board).

### T1 · O sistema
- **Título:** Cinco peças levam do dado bruto à mensagem, sem usar nada posterior ao corte (14)
- **E daí?:** Cada peça tem teste e dono; trocar uma não quebra as outras.
- **Visual:** diagrama de fluxo SVG animado: Dados (11 CSV, parquet, heatmaps) → Extração (regex R$ 0, empatou com GenAI) → Previsão (LightGBM + calibração) → Decisão (3 cortes, tetos, orçamento) → Mensagem (GenAI + guardrails + verificador). Em cada caixa: 1 número.
- **Números:** 14.753 ativos (`base.ativos_30_09`); 9.383 duplicatas app × relógio removidas; 27 variáveis (`backtest.features_modelo`); extração regex 98% de linha inteira × GPT 100% (`extracao_torneio.acerto`); {{testes.n_passam}} (145) testes, CI verde.
- **Rodapé:** `src/vitaliza/*`, `tests/*` · README.
- **Nota:** "O mesmo pipeline produz o score, a decisão e a mensagem; nada é feito à mão no meio."
- **Checklist:** TC4, TC5, TC9.

### T2 · Validação temporal
- **Título:** Treinamos no passado e testamos no futuro: AUC estável em {{validacao.n_dobras}} dobras fora do tempo (15)
- **E daí?:** O desempenho não depende de um corte de sorte; e o modelo bate o baseline que só olha o calendário.
- **Visual:** linha do tempo das dobras (treino empilhado → validação → teste, com janela de 60 dias e o "muro" do corte); ao lado, pontos com IC de AUC por dobra + AUC agregado pré-registrado; barra do baseline só-calendário.
- **Números:** {{validacao.dobras.0501.auc}}, {{validacao.dobras.0601.auc}} (0,656), {{validacao.dobras.0801.auc}} (0,688 [0,658; 0,720] · `backtest.teste.lgbm.ipw.total`); {{validacao.auc_agregado}}; {{validacao.baseline_calendario.auc}}; logística 0,634, árvore 0,647, floresta 0,668 (`backtest.teste.*`); LightGBM − logística +0,055 [0,033; 0,077]. A dobra de 01/07 fica fora (contaminada pela campanha).
- **Rodapé:** nb 08_backtest + {{nb.t2}} (1.1b).
- **Nota:** "Vazamento é o erro mais caro em churn: aqui cada variável só vê dados anteriores ao corte, e há teste automático para isso."
- **Checklist:** TC1, TC4.

### T3 · Matriz de confusão e AUC
- **Título:** No topo da fila, o modelo acerta três vezes mais que o acaso (13)
- **E daí?:** AUC responde "o modelo presta?"; o corte responde "onde agir?". Aqui mostramos os dois, com o erro em R$.
- **Visual:** (1) curva ROC + curva de captura (lift); (2) **matriz de confusão no t* do cupom em contagem e em R$** (VP = cupom que salva; FP = cupom queimado; FN = saída sem cupom; VN = economia); (3) placar LightGBM × LLMs zero-shot (AUC 0,700 × 0,53–0,56 na arena).
- **Números:** PR-AUC 0,265 × base 0,116; Brier 0,098; lift top 10% 3,02; captura 30% (`backtest.teste.lgbm.ipw.total`); {{cortes.cupom.confusao_brl}}; `torneio_risco.placar`.
- **Rodapé:** nb 08, 10_torneio_risco, {{nb.t3}}.
- **Nota:** "AUC de 0,69 não é alta, e dizemos isso; o que importa é que, no topo da fila, o acerto triplica, e o topo é onde o dinheiro caro vai."
- **Checklist:** TC1, TC2.

### T4 · Precisão × recall na retenção
- **Título:** No canal barato vale o recall; no cupom, a precisão: o corte segue o custo (15)
- **E daí?:** Não existe um threshold "certo" do modelo; existe um por ação, porque o erro custa diferente em cada uma.
- **Visual:** curva precisão × recall com os **3 cortes** marcados (cobertura, t*, top-N) e, em cada um, a precisão de break-even como linha tracejada; **slider** ilustrativo (o mesmo do app) mostrando % acima, precisão, recall e lucro.
- **Números:** break-even de precisão: e-mail + push 1,5–1,8%, WhatsApp 2,7–3,2%, CS 55–66% (`politica.trade_off_fila.*.por_canal`); {{cortes.*}}; calibração: viés +3,8 → 0,0 p.p., ECE 0,021 (`backtest.calibracao_producao`).
- **Rodapé:** nb 12_regra_pi + {{nb.t4}}.
- **Nota:** "É a mesma frase do Board Deck, vista por dentro: recall no desafio porque errar custa R$ 0,51; precisão no cupom porque cada erro queima ≈ R$ 5,91."
- **Checklist:** TC3.

### T5 · SHAP e análise de erros
- **Título:** O calendário diz quando a pessoa pode sair; o comportamento diz por quê (13)
- **E daí?:** Metade do sinal é ciclo de cobrança, que o CRM não move; por isso a mensagem usa só os fatores de comportamento, e sabemos onde o modelo erra.
- **Visual:** (1) barras SHAP agrupadas **calendário × comportamento × canal × texto**; (2) heatmap de erro (previsto − observado) por estrato × persona × canal; (3) FN/FP por grupo no t*.
- **Números:** calendário 0,55 (tempo de casa 0,283 + dias até a renovação 0,269) × comportamento {{validacao.shap.comportamento}} (≈ 0,59) (`backtest.shap_global`); antes da calibração o modelo superestimava todas as personas (Perdendo o ritmo 21,6% × 15,4% observado · `backtest.erros_persona`) e P1 App Store em +6,3 p.p. (`backtest.erros_plano_canal`); {{validacao.erros.*}} pós-calibração.
- **Rodapé:** nb 08 + {{nb.t5}} (1.1b).
- **Nota:** "Ler o modelo é saber onde ele não serve: ele adianta o quando, não explica o porquê; o porquê vem do segmento e do teste."
- **Checklist:** TC2.

### T6 · Prompt dinâmico
- **Título:** Cada mensagem nasce do segmento, do score e do comportamento, com guardrails antes do envio (15)
- **E daí?:** Personalização em escala com custo de centavos e nenhuma promessa fora do briefing.
- **Visual:** o **prompt montado** com os slots destacados por cor (segmento · faixa de risco · top fatores de comportamento · oferta e canal travados pela regra · tom do segmento · proibições) → texto gerado → 15 checagens → verificador → revisão humana se necessário. Exemplo real: C1 (u_0ef1b183).
- **Números:** aprovação na 1ª tentativa 96,3%; revisão humana 13,6% (`genai.pregeracao`); juiz cego 4,86 × 3,90 do template (`genai.juiz`); 20 contrafactuais: oferta igual em 100%, tom ou canal muda em 70% (`genai.contrafactuais`); US$ 0,25 por mil mensagens (`genai.custo`); {{app.cobertura_genai}} (hoje 26% dos contatados com texto gerado: regenerar para a nova política).
- **Rodapé:** `src/vitaliza/mensagens.py`, `llm.py` · nb 13_avaliacao_genai.
- **Nota:** "O modelo escolhe a oferta e o canal; a IA só escreve. Score e risco entram no prompt como contexto e nunca aparecem no texto."
- **Checklist:** TC5, TC6, TC7.

### T7 · Arquitetura e escala do app
- **Título:** O app roda em CPU, custa centavos por mil clientes e escala por lote (14)
- **E daí?:** Um não técnico navega Carteira → Ficha → Modelo → ROI; a operação escala sem GPU nem time novo.
- **Visual:** arquitetura (Marimo em Docker no Hugging Face Space; módulos; dados reprodutíveis por script; cache de mensagens; chamada ao vivo com teto) + 4 miniaturas das telas, incluindo o slider de corte.
- **Números:** latência do score {{app.lat_score_ms}}; geração p50 4,6 s (`genai.pregeracao.lat_p50_s`); lote noturno de {{app.n_lote}} clientes em {{app.tempo_lote}}; infra do modelo R$ 0; {{app.modulos}} módulos (era 1 arquivo de 77 KB); Space {{app.hardware}} e estado RUNNING.
- **Rodapé:** `app/*`, Dockerfile, README · link do Space e do repositório ({{app.links}}).
- **Nota:** "Em produção, o score roda à noite para a base inteira; a GenAI só escreve para quem entra na fila. Escalar a 100 mil assinantes muda o lote, não a arquitetura."
- **Checklist:** TC8, TC9, TC10.

### T8 · Limitações e próximos passos
- **Título:** Seis limites conhecidos, cada um com o teste que o resolve (10)
- **E daí?:** Nada aqui derruba a decisão; tudo aqui define a próxima onda.
- **Visual:** tabela de 2 colunas "limite → teste/correção", com selo de status.
- **Conteúdo:** (1) poucos positivos fora do tempo → dobras e AUC agregado (1.1b); (2) calendário domina o score → baseline só-calendário e mensagem só com comportamento; (3) uplift por estrato achado a posteriori → E1 confirma; (4) **rótulo da extração gerado por IA, conferência humana pendente** (10 de 50) → TC11, nunca "rotulado à mão"; (5) GenAI sem teste de efeito → A/B texto × template; (6) modelo é foto → recalibração com o rótulo de out–nov e gatilho de drift; ainda: tickets de suporte fora do modelo (o desafiante testa · {{desafiante.resultado}}), `relogio_conectado` com possível vazamento leve.
- **Rodapé:** Model card ({{modelcard.pag}}).
- **Nota:** "Dizemos o que o modelo não faz antes que alguém pergunte."
- **Checklist:** TC2, TC11, TC10.

---

## 5. Mapa anti-repetição

Regra: **repete-se o número, nunca a explicação.** "Explica" = único lugar com o porquê e o gráfico; "Só cita" = 1 linha com número e ponteiro.

| Conceito | Explica (dono) | Só cita (1 linha + ponteiro) |
|---|---|---|
| Churn 5,6% → 6,6%, pico de abril, mensal 10,8% | Deck s.1 | Plano p.1; vídeos aula 1 |
| LTV, CAC, LTV/CAC, custo de repor | Deck s.1 (definição: vídeos aula 1) | Plano p.12; Excel Premissas |
| Ponto cego da loja (67% das saídas; tela vê 1 em 3) | Deck s.1 (número) e s.3 (consequência) | Plano p.7 |
| Personas, valor × risco, critério de valor | Deck s.2 | Plano p.3–6 (só o playbook); app (rótulo) |
| Mesmo risco, reação oposta / sleeping dogs | Deck s.2 | Deck s.4 (quem fica de fora), Plano p.6 (regra operacional), Tecnologia T8 |
| Campanha de 10/08 e uplift por estrato | Model card / vídeos aula 3 | Deck s.2–3 (números); Plano p.8 |
| Caminho A × B | Deck s.3 | Plano p.7 (R como teste de A) |
| Um score, três cortes; t*; quem fica de fora | Deck s.4 (decisão) · Tecnologia T4 (mecânica) | Plano p.1–2; app (slider) |
| Frase de precisão/recall | Deck s.4 | Tecnologia T4 (mesma frase, vista por dentro) |
| Matriz de payoff (Maximin/Laplace/Maximax/regret) | Excel (conta) + Plano p.8 (quadro) | Deck s.4 (mini-matriz) |
| Fórmula da perda N × churn × (1 − recall) × LTV | Deck s.4 | Excel Sensibilidade |
| Pedido ao Conselho e gate | Deck s.4 | Plano p.1 e p.11 |
| 3 clientes reais | Deck Anexo C | Deck s.4 (pontos na régua); app (Ficha); vídeos (fio condutor) |
| AUC, validação temporal, dobras, baseline | Tecnologia T2–T3 + Model card | Deck s.6 (1 frase); Plano p.13 |
| Matriz de confusão (contagem e R$) | Tecnologia T3 | app (aba Modelo) |
| Calibração e "modelo é foto" | Tecnologia T4/T8 + Model card | Deck s.6 (risco 4) |
| SHAP e análise de erros | Tecnologia T5 | app (top-3 fatores na Ficha) |
| Drivers [H] com métrica e refutação | Plano p.3–7 | Deck s.2 (1 linha por persona) |
| Ofertas, canais, cadência, mensagens-tipo | Plano p.3–7 | Deck s.5 (1 linha por segmento) |
| Briefing, prompt dinâmico, guardrails | Tecnologia T6 | Plano p.10 (governança); Deck s.5 (captura) |
| Experimentos (E1/E2/E3/holdout, poder, ondas, MDE) | Plano p.8–9 | Deck s.4 (marcos) e s.5 (KPIs) |
| Conta do ROI, cenários, sensibilidade, payback | Excel | Deck s.5 (resultado), Plano p.12 (resumo) |
| Custos de IA (tokens + infra) | Excel (linha) | Deck s.5; Tecnologia T6–T7 |
| KPIs com meta e gatilho | Deck s.5 | Plano p.12; app (aba ROI) |
| Riscos e plano B | Deck s.6 | Plano p.13 (só limites operacionais) |
| Governança de dados, LGPD, ética | Plano p.10 + Model card | Deck s.6 ("por que esses quatro") |
| Cronograma de 10 semanas | Plano p.11 | Deck s.4 (4 marcos) |
| Arquitetura e escala | Tecnologia T7 | README |
| Versão dos números (enunciado × v2) | Deck Anexo E | Deck s.1 (rodapé); LEIA-ME |
| Mudanças desde o Artefato 1 | Deck Anexo F | Deck s.2 (1 linha) |

---

## 6. O que o núcleo de decisão precisa entregar para o ghost fechar

### 6.1 Números (chave proposta → definição → referência hoje)

**1.1a · Política, threshold, ROI, experimentos**
| Chave | Definição | Ref. |
|---|---|---|
| `diag.perdas_mes_2026`, `diag.reposicao_cac_mes_brl`, `diag.mrr_perdido_mes_brl`, `diag.pct_saidas_loja` | média de perdas/mês 2026; × CAC; × R$ 39,90 (teto); loja ÷ total jun–set | 924 †; 109,1 mil †; 36,9 mil †; 67% † |
| `caminho_a.saidas_site_mes`, `caminho_a.recuperacao`, `caminho_a.valor_mes_brl`, `caminho_a.valor_onda_brl` | conta de A com benchmark [ext], líquida de cupom | 280; 15/20/25%; 3,9/5,2/6,6 mil †; 7,9/10,5/13,1 mil † |
| `caminho_b_sobre_a_x` | valor da onda B ÷ A (base) | ≈ 3,0 † |
| `cortes.cobertura.{p_star,n,pct_base,precisao,recall}` | corte do desafio por break-even | ≈ 0,02 †; 10.606; 72%; 13%; 97% |
| `cortes.cupom.{t_star,faixa,n,pct_p1,precisao,recall,custo_fp_brl,validacao_dobras,por_persona}` | t* por fórmula de break-even, faixa e validação nas dobras | 0,30 †; 0,25–0,35; 295 †; 5,4%; 46% †; 17% †; 5,91 †; —; Rotina 243/Perdendo 70/Companhia 15/Pausa 4 (com holdout) † |
| `cortes.cupom.{ganho_acima_brl,perda_cupom_abaixo_brl,perda_fn_bruta_brl,perda_fn_uplift_brl,confusao_brl}` | o que o corte ganha e evita | +0,9 mil †; −17,8 mil †; 180 mil †; 12,7 mil †; — |
| `cortes.whatsapp.n`, `cortes.cs.n`, público dos testes top-N | testes top-N nos tetos (definir se em R ou P1/P2) | 873; 155 |
| `cortes.fora.{n_quietos,n_abaixo_pstar,n_sem_cupom}` | quem fica de fora | 549; 75; 5.171 † |
| `payoff.{acoes,estados,matriz_brl,escolha.*,recomendado,porque}` | 4 cortes × estados (resgate, persistência, uplift extra) | — |
| `roi_s10.{alcancados,saidas_evitadas,retidos_12m,receita_preservada_brl,custo_caixa_brl,valor_onda_brl,roi_x,payback_meses,p_lucro_pos}` | conta de 5 linhas, numerador e denominador na mesma base | —; 398; 199; —; 9,7 mil; 31,3 mil; —; 4; 97,6% |
| `roi_s10.cenarios_reversao.{pess,base,otim}` + `frase_pess` | 3 cenários só de reversão (pontas do IC95%) | P5–P95 só-uplift: 16,9–44,0 mil |
| `roi_s10.custo_ia_{tokens,infra}_brl`, `pct_ia_no_custo`, `custo_holdout_brl` | IA e custo de medir | 8,19 real / 500 linha; 0; —; 4,4 mil |
| `roi_s10.sens.{phi_baixo,phi_alto,vies_custo_brl}`, `roi_s10.pior_caso_combinado` | tornado e pior caso combinado | 18,0 mil; 91,4 mil; —; — |
| `roi_s10.dimensionamento.pct_saidas_janela` | saídas evitadas ÷ saídas da janela | ≈ 21% † (398 ÷ ~1.850) |
| `pedido.{teto_mes_brl,custo_esperado_mes_brl,teto_10sem_brl,ano_brl}` | o pedido em R$ | reserva ≈ 9 mil †; esperado ≈ 5 mil † (hoje 39,98 mil / 9,7 mil) |
| `kpis_s10.{saidas_evitadas,custo_por_retido_brl,r_meta,r_gatilho}` | metas e gatilhos | 398; 49 †; 16,4%; — |
| `exp_s10.e1.{n_por_braco_onda,mde_pp_onda,ondas_80pct,ic_resgate_pp}`, E2, E3, holdout | poder e ondas | ≈ 148 †; ≈ 15,5 p.p. †; ≈ 9 †; ± 6 p.p. †; E2 3,5; E3 9,9; holdout P1 3,7 p.p. |
| `sens_v2.{t_star,valor_onda_brl,custo_por_retido_vs_cac,decisao_muda,frase}` | sensibilidade com LTV 287 / CAC 142 / churn 10,2% (só onde a fórmula usa) | — |
| `seg_board.{perdendo,rotina,chegando,companhia,pausa}.{n,pct,p_P1,p_P2,valor_em_risco,quadrante}`, `seg_board.p_base` | cartões MECE do Slide 2 (soma 14.753), um só universo | 863 / 10.805 / ≤ 5.138 / 777 / 2.308; p̂ base ≈ 12% † |

**1.1b · Validação e leitura crítica**
| Chave | Definição | Ref. |
|---|---|---|
| `validacao.dobras.{0501,0601,0801}.{auc,ic,n_pos}`, `validacao.auc_agregado`, `validacao.n_dobras` | dobras fora do tempo (sem 01/07) | —; 0,656; 0,688 |
| `validacao.baseline_calendario.auc` | baseline só-calendário | — |
| `validacao.calibracao.{vies_pp_k1,ece}`, `validacao.gatilho_recalibracao` | calibração ajustada em k e testada em k+1 | +3,8 → 0,0 (antigo) |
| `validacao.shap.{calendario,comportamento,canal,texto}` | SHAP agrupado | 0,55; ≈ 0,59 |
| `validacao.erros.{por_estrato,por_persona,por_canal,fn_fp_no_tstar}` | análise de erros pós-calibração | pré: Perdendo 21,6% × 15,4% |
| `clientes.c1..c3.{id,plano,persona,segmento,score,percentil,top3,corte,acao,canal}` | 3 clientes reais | u_0ef1b183 0,589 · u_003a5b4f 0,245 · u_0055bddd 0,44 |

**1.1c · Desafiante:** `desafiante.{modelo,adotado,dif_lucro_ic,resultado}`. Se adotado, **todos** os scores, cortes e clientes acima mudam: refazer as contas † na mesma passada.

**1.8 / 1.9 · App e Tecnologia:** `app.{captura_c1,prompt_c1,cobertura_genai,hardware,lat_score_ms,n_lote,tempo_lote,modulos,links}`; `testes.n_passam`; `modelcard.pag`; `nb.*` (notebook e célula de cada número dos slides 2, 4 e 5).

### 6.2 Visuais (SVG, dados prontos em JSON para o build animar)
1. Série de churn mensal jan/25–set/26 com médias e pico (s.1).
2. Barra loja × site das saídas jun–set (s.1).
3. Matriz Valor × Risco com bolhas (n), cor = reação ao contato, Rotina firme dividida por fase (s.2).
4. Barras de intervalo A × B em R$ por janela (s.3).
5. Régua do score com 3 cortes, contagens e os 3 clientes como pontos (s.4).
6. Curva de lucro do cupom por corte (mostrar que é chata entre 0,25 e 0,35) e mini-heatmap de payoff com a escolha de cada critério (s.4; completo no Plano).
7. Cascata da conta de 5 linhas + 3 barras de cenário de reversão (s.5).
8. Tornado de sensibilidade com marcação "segue / encolhe / para" (s.6).
9. Linha do tempo das 10 semanas com gates (s.4 e Plano p.11).
10. Tecnologia: dobras com IC, ROC + lift, matriz de confusão em R$ no t*, curva P × R com 3 cortes e break-evens, SHAP agrupado, heatmap de erros, prompt montado, arquitetura.
11. Poder × nº de ondas do E1 (Plano p.8).

### 6.3 Contas † deste ghost (para conferir no `roi.py`)
Base: `carteira_30_09.parquet` (P1 fora do holdout = 5.466; p̂ médio 0,1447) e `results.json`.
- t* = (0,1645 × R$ 35,91) ÷ ((0,3867 − 0,2370) × R$ 129,65) = 5,91 ÷ 19,41 = **0,304**.
- Acima de 0,30: **295** (5,4%), p̂ médio 0,457 (precisão esperada), recall 0,171. Faixa: 0,25 → 464; 0,35 → 238.
- Cupom acima de t*: 295 × (0,457 × 19,41 − 5,91) ≈ **+R$ 0,9 mil**; cupom abaixo de t*: 656 saídas esperadas × 19,41 − 5.171 × 5,91 ≈ **−R$ 17,8 mil** (cupom para todo o mensal ≈ −R$ 16,9 mil; bate com a conta Fable de "≈ −R$ 17 mil").
- Perda FN (fórmula A7) abaixo de t*: 5.466 × 0,1447 × (1 − 0,171) × R$ 274,5 ≈ **R$ 180 mil** bruto; × uplift extra × valor de reter ≈ **R$ 12,7 mil**.
- p* do desafio: R$ 0,51 ÷ (0,237 × 129,65) = 1,7% (mensal); R$ 0,51 ÷ (0,393 × 103,37) = 1,3% (anual) → **≈ 2%**.
- A: 1.118 ÷ 4 = 280 saídas/mês pelo site; × 15/20/25% × R$ 129,65 − aceites × R$ 35,91 = R$ 3,9 / 5,2 / 6,6 mil por mês.
- E1 acima de t* (50/50): ≈ 148 por braço; taxa com desafio ≈ 0,35; efeito-alvo 15% relativo ≈ 5,2 p.p.; MDE por onda ≈ 2,8 × √(2 × 0,35 × 0,65 ÷ 148) ≈ 15,5 p.p. → **≈ 9 ondas** para 80% de poder; resgate medido com IC95% de ± 6 p.p. em 1 onda.
- Reserva com cupom só acima de t*: contatos R$ 3,2 mil + 148 × R$ 35,91 (R$ 5,3 mil) + IA R$ 0,5 mil ≈ **R$ 9 mil**; esperado ≈ R$ 3,2 + 0,9 + 0,5 ≈ **R$ 4,6 mil**.

---

## 7. Lição desta tarefa (para a próxima vez)
- Escrever o ghost **com os parquets de cache abertos** (10 linhas de pandas) troca "a definir" por ordem de grandeza e mostrou o achado que organiza o deck: o cupom acima do corte rende pouco (≈ R$ 0,9 mil), e o valor do modelo está no prejuízo que ele evita abaixo do corte (≈ R$ 17,8 mil).
- Melhoria concreta: o contrato de chaves (1.1a) deveria nascer **deste** ghost (seção 6.1), para que deck, plano, Excel e app consumam os mesmos nomes desde o primeiro build.
