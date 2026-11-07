# Vitaliza: plano elevado (S5 → S10)

*Painel de 02/11/2026: 6 especialistas em 2 rodadas (banca, CFO, cientista de dados, engenharia GenAI, direção criativa, design) + red team feito pelo orquestrador. Todos os números abaixo foram rodados nos arquivos do data room; os marcados "prelim." são estimativas a fechar no Excel.*

---

## 1. Ideia central

**"A mesma mensagem segura um assinante e acorda outro: o lucro da retenção está em saber a quem falar, com o quê, e a quem calar."**

A S5 descobre (diagnóstico + campanha lida por estrato), a S10 decide (modelo + regra de lucro + mensagem) e o app executa a decisão.

**O achado que sustenta a frase** (campanha de 10/08, IC95%):
- **Mensal:** o cupom reduziu a saída em 5,6 p.p. [−7,9; −3,3] e o desafio, que é grátis, em 3,5 p.p. [−5,9; −1,1].
- **Anual parado** (zero treino em jun–jul, n ≈ 220 por braço): **qualquer** mensagem elevou o desligamento da renovação de 8% para cerca de 30% (+21 p.p., z ≈ 6). É o "não perturbe" de Siegel.
- O efeito médio do cupom (−1,9 p.p.) esconde os dois sinais.

**O que muda no doc 00, e por quê:**
1. **"Efeito médio robusto" passa a ser estrato plano × uso.** Usar a média levaria a mandar cupom para todos.
2. **Dois públicos viram três:** P1 mensal com renovação ligada (6.107), P2 anual ligado (6.396) e R desligado (2.250). Para 84% dos anuais, o rótulo de 60 dias é vazio por construção.
3. **A restrição que manda não é o orçamento de cupons.** Com cupom opt-in, o uso é ≈ R$ 13 mil de R$ 40 mil (prelim.). Mandam o pico da curva de lucro, os tetos de WhatsApp e CS e o limite de 1 push por semana.
4. **O desfecho do anual passa a ser "desligou ou saiu"**, porque o anual só expira na renovação.
5. **"GenAI prova o próprio valor" fica restrito ao que dá para provar:** valor da extração, qualidade e custo. O uplift da redação não foi testado (o sorteio usou textos fixos) e vira braço do próximo teste.
6. **O Space Docker exige plano PRO.** Você já tem, então não há custo marginal.

---

## 2. Entregáveis

| Semana / trilha | Entregável e formato | Conteúdo | Classe | Critério |
|---|---|---|---|---|
| **S5 · Negócios** | Customer Segmentation Report: PDF A4 de 12–15 p. | • Base auditada: 14.813 → 14.753, churn de 5,6% e 6,6% batendo com o enunciado, 3 públicos<br>• Diagnóstico de 2026: voluntário × falha de pagamento e diferença em diferenças do reajuste (mensal × anual, antes e depois de 01/03)<br>• 4 personas de comportamento, cada cartão com 3 linhas: quem é, quanto sai e como responde por plano<br>• Campanha por estrato, com Holm: a virada da história<br>• Imediato × monitorar; limitações; plano da S10 em 1 p.; 3 perguntas ao professor | ESS | Feedback para N1/N2; objetivos 1–3 e 6 |
| **S5 · Tecnologia** | EDA: notebooks 01–05, README e `results.json` | • Qualidade dos dados: fusos (44 eventos de 30/09 caem em 01/10 se lidos crus), Garmin em UTC sem "Z", valores "R$ 34,90"<br>• Status reconstruído por data a partir dos eventos<br>• Churn por plano, canal e período<br>• Clusters (k-means, log1p + padronização, sem plano e canal) validados por churn e por resposta à campanha<br>• Forest plot da campanha por estrato | ESS | Objetivos 1–3; T1 |
| | Mini deck de 8–10 slides: PDF + HTML (reveal.js, gráficos SVG estáticos) | Títulos em forma de conclusão; o sistema visual já reaproveitável na S10. **Gate:** só sai em HTML se o núcleo analítico estiver pronto em 11/11; senão vai em PDF. | ESS (o HTML é DIF) | Narrativa; T3 |
| | Piloto de extração com 50 rótulos de onboarding | Acerto e custo antes de fechar o escopo do objetivo 5 | DIF | Objetivo 5 |
| **S10 · Negócios** | Plano de Intervenção: PDF de 15–20 p. + HTML | • **Página 1 de decisão:** o pedido, 3 recomendações, P&L pessimista/base/otimista, as 4 premissas que mudam a decisão, gates<br>• **Matriz em 3 camadas:** o estrato decide **se** contatar e **qual** oferta; o risco **ordena** a fila; a persona decide **como falar**. Inclui a aba "deixar quieto"<br>• **Curva de lucro de 3 políticas** (por risco, por uplift, todos), com a faixa dos destinos de Siegel<br>• **ROI:** horizonte de 12 meses, receita líquida por canal, custo de quem ficaria de qualquer jeito, dano do "não perturbe" (≈ R$ 43 mil por disparo de cupom ao anual ligado, prelim.), tokens e infraestrutura; bootstrap com P(lucro > 0) por cenário (r, φ, k)<br>• **2 experimentos:** cupom opt-in × desafio no mensal; WhatsApp para anual desligado. Controle permanente de 10% e MDE calculado | ESS | N1 40%, N2 40%, N3 20% |
| | Modelo de ROI: Excel de 6 abas | Premissas (azul, com fonte), economia unitária, break-even de uplift, P&L e payback por cenário, sensibilidade, checks | ESS | N2 |
| | JSON único de premissas, compartilhado entre o Excel e o app | — | DIF | N3 |
| **S10 · Tecnologia** | App Marimo no HF Space (PRO) | • **Carteira:** abas P1, P2, R e "deixar quieto"; ordenada por **lucro**, com toggle para "por risco" mostrar a perda; barra "R$ usados / R$ 40 mil"; medidores WhatsApp x/1.500 e CS x/300<br>• **Ficha:** re-score ao vivo, 3 fatores SHAP, estrato e persona, briefing recolhível, mensagem em JSON com chips de guardrail, custo em R$<br>• **ROI:** curva com 3 cenários pré-calculados | ESS | T2 40%, T3 20% |
| | Simulador de ROI interativo | — | DIF | — |
| | Repositório + documentação | • GitHub com CI de 4 testes: leakage, regra de decisão, guardrails e ROI do Python igual ao do Excel<br>• `experiments.csv`, log de custo em JSONL, cron de `/health`<br>• README e model card: backtest, calibração, precisão × recall em R$, erros por plano e canal, veredito do objetivo 5 | ESS | T1 40%, T3 |
| | Vídeo de demo (3 min) + cache de uma chamada real | Garantia caso o Space esteja dormindo ou a API caia | ESS | T3 |
| | Extras | Visão por LLM em 300 heatmaps; juiz LLM com kappa; T/X-learner com Qini | DIF | Objetivo 5; T1 |

**Pacote no Drive:** o Drive não renderiza HTML, então o PDF é a peça oficial.
- `00_LEIA-ME.pdf` com os links.
- PDFs, `.xlsx` e `.mp4`.
- Pasta `html/`.
- Decks também no GitHub Pages, com versões congeladas em `/s5/` e `/s10/`.

---

## 3. Sequência de trabalho

**Premissa de capacidade:** ~25h até 15/11 e ~75h até 20/12, com a IA escrevendo a maior parte do código.

| Até | Marco | Onde |
|---|---|---|
| **05/11** | Base e churn batendo com o enunciado, 3 públicos, features por data de corte, teste de leakage | Cowork |
| **08/11** | Campanha por estrato com IC e Holm; diferença em diferenças do reajuste; "agosto revisto" em R$ | Cowork |
| **11/11** | Clusters e personas validados. **Gate do HTML da S5** | Cowork |
| **14/11** | Report + mini deck + limitações + 3 perguntas; QA; pasta no Drive (1 dia de folga) | Cowork |
| **22/11** | Repo, CI e "hello world" publicado no Space (tira o risco do deploy cedo); backtest logística → árvore → RF → LightGBM; calibração | Claude Code |
| **29/11** | Objetivo 5: onboarding (LLM × regex), posts (regex), pixels, 100 rótulos por fonte; regra π; curva de lucro. Incorporar o feedback da S5, que chega até ~29/11. **Congelar o escopo do DIF** | Claude Code |
| **06/12** | App: carteira, ficha, GenAI, guardrails, cache e fallback; mensagens pré-geradas; avaliação (100% determinística, 20 pares contrafactuais, 30 avaliações cegas). Em paralelo: Excel e bootstrap | Code + Cowork |
| **13/12** | Plano de Intervenção, README, model card, desenho dos experimentos | Cowork |
| **18/12** | Vídeo, QA final ("todo número bate com `results.json`"), Pages congelado, Drive pronto. 20/12 é folga | Ambos |
| **03/01** | App no ar durante a correção, com cron de health | — |

**Ordem de corte se atrasar:**
1. Visão por LLM.
2. Juiz LLM.
3. T/X-learner.
4. Simulador interativo.
5. HTML da S5.
6. Extração de tickets.
7. Segundo fold do backtest.

---

## 4. Arquitetura do app

```mermaid
flowchart LR
  A[Data room<br/>CSVs · parquet · heatmaps] --> B[Base as-of<br/>fusos em BRT · 3 públicos]
  B --> C[Extração<br/>regex + Haiku Batch · pixels]
  B --> D[Features por corte<br/>31/01–31/05 · 31/07 · 30/09]
  C --> D
  D --> E[Modelos por público<br/>logística → árvore → RF → LightGBM<br/>calibração · SHAP]
  F[Campanha 10/08<br/>uplift por estrato + IC] --> G
  E --> G[Regra π<br/>estrato escolhe oferta · risco ordena<br/>tetos WA/CS · R$ 40 mil]
  G --> H[GenAI · Claude Haiku 5.5<br/>briefing da persona · JSON · guardrails]
  G --> I[App Marimo · HF Space PRO<br/>Carteira · Ficha · ROI]
  H --> I
  J[GitHub Actions<br/>CI 4 testes · cron /health] -.-> I
  H -.-> K[(Log de custo JSONL)]
  E -.-> L[(experiments.csv · model card)]
```

**Modo padrão:** as mensagens são pré-geradas em lote, então visitar o app não custa nada.
- **Geração ao vivo:** até 5 por sessão e teto de US$ 0,50 por dia.
- **Gasto:** créditos pré-pagos, sem recarga automática.
- **Falhas:** sem chave, o app entra em modo demo; se a API falhar, usa o cache e depois um template.

| Custo mensal | R$ |
|---|---|
| ~3.000 mensagens (Haiku 5.5: US$ 0,10/0,50 por MTok; Batch pela metade; preço oficial conferido em 02/11) | ~4 |
| Extração incremental em lote | ~4 |
| HF Space (seu PRO) | 0 marginal |
| Em produção, sem sono (CPU upgrade, a confirmar) | ~130 |
| **Linha conservadora no ROI** | **500 (1,25% de R$ 40 mil)** |

A GenAI é irrelevante no P&L. A conta precisa mostrar isso, não esconder.

---

## 5. Os 5 maiores riscos

| # | Risco | Mitigação |
|---|---|---|
| 1 | **Escopo × prazo.** O ESSENCIAL soma ~98h, com folga zero | Gates datados (11/11, 29/11, 06/12); ordem de corte definida; DIF só depois de 29/11 |
| 2 | **Leakage e contaminação pela campanha** | **Backtest:** treino empilhado de 31/01 a 31/05, teste fora do tempo em 31/07 só com os não tratados (IPW), reportado também sem peso.<br>**Treino final:** coorte de 31/07, só os sorteados, rótulo de 10/08 a 29/09 (50 dias, declarado), braço como covariável e pontuação como controle; robustez só com o controle. Os 254 que saíram entre 01 e 09/08 **nunca** entram como controle.<br>CI com teste de leakage; fusos em BRT |
| 3 | **Heterogeneidade "achada", não pré-registrada** | Estratos de baixa dimensão com razão de desenho: a oferta difere por plano e o uso é o mecanismo de Siegel. Holm sobre todos os testes (o z ≈ 6 sobrevive). Confirmação na S10 com interação contínua. A ordem da descoberta fica documentada com transparência |
| 4 | **Uplift frágil.** Janela de 51 dias, churn adiado, resgate do cupom (r) não observado (nenhuma cobrança com desconto em `pagamentos`); WhatsApp, CS e pausa não testados | Cenários nomeados de r, φ (persistência) e k (churn depois de retido), com P(lucro > 0). Efeito zero no base para o que não foi testado. Mostrar o r de break-even contra o clique observado (16,4%). Perguntar ao professor na S5 se aceita "desligou" como desfecho |
| 5 | **App público.** Space dormindo, custo, falha da API, LGPD | PRO + cron + vídeo + cache. Saúde entra como feature, nunca no texto. O texto nunca menciona score, "vimos que você desligou" ou "você paga e não usa" |

---

## 6. Onde o painel discordou e como resolvi

- **Desenho de treino.** A banca queria braço como variável em 31/07; o cientista de dados queria pré-campanha. Ficou o **híbrido** do item 5.2. A própria banca retirou a proposta: "fora da campanha" vaza o rótulo.
- **Restrição que manda.** O doc 00 e a engenharia de GenAI diziam cupons; CFO e banca, que não. **Vale o CFO.** O orçamento só estoura com resgate (r) ≈ 94%. O medidor "cupons x/1.100" sai do app.
- **Regra do cupom.** A do CFO (p̂ > 0,33) contra a do cientista de dados (limite inferior do IC > 0). **Vai a do cientista de dados:** hoje dá cupom zero em prevenção, já que cupom − desafio tem IC [−4,4; 0,0]. A regra do CFO vira hipótese do braço de teste, com interação braço × tercil de p̂.
- **Persona × decisão.** **Três camadas** (item 2). "Mensalista de olho no preço" vira rótulo de público, não persona. "Assinante fantasma" persuadível no mensal fica como hipótese: só há ~45 por braço.
- **Frase central.** "Prever é fácil" foi trocada pela v2, porque o rótulo de 60 dias do anual é vazio.
- **Integrações.** A banca chamava de enfeite. Ficou o **mínimo que sustenta T1 e N2:** CI de leakage e log de custo. Langfuse, MLflow e registro no HF Hub saem.
- **HTML na S5.** A banca chamava de desperdício; você quer. Fica com **gate em 11/11** e gráficos estáticos.
- **Hospedagem.** HF PRO, que você já tem, contra Cloud Run. **Vai o HF**; os decks ficam no GitHub Pages.

---

## 7. Decisões tomadas (02/11/2026)

1. **Capacidade:** ~12–15h por semana, conforme o plano. Se faltar tempo, a S5 vai em PDF e os itens DIF caem.
2. **Identidade visual:** **marca própria da Vitaliza**, viva, de startup jovem de saúde e esporte. Fica na pasta `Marca Vitaliza/` (logo, cores, Archivo, voz, tema Altair, CSS) e no design system "Vitaliza". As regras de conteúdo do Dennis continuam valendo: título em forma de conclusão, sub-heading com o "so what" e fonte em todo slide. A marca do Dennis não entra.
3. **GenAI:** Claude Haiku 5.5. As chaves de API entram só na montagem do app (S10).
4. **Publicação:** o app vai para o Hugging Face (PRO) na S10. O repositório é público **sem os dados brutos**; confirmar com o professor se o material do case pode ser publicado.
5. **Formato da S5:** gate em 11/11. HTML só se o núcleo analítico estiver pronto; senão, PDF.

---

## 8. Ideias descartadas e por quê

- **Braço da campanha no modelo de risco:** vaza o rótulo (quem saiu antes de 10/08 não foi sorteado).
- **Rótulo único de 60 dias para todos:** é vazio para 84% dos anuais e infla a AUC.
- **Uplift por persona como base da decisão:** MDE de ~4 p.p., sem poder estatístico.
- **Cupom aplicado automaticamente:** o break-even é 12,8 p.p. contra 5,6 observados. Não paga.
- **Solver de alocação:** o orçamento não aperta; a regra π basta.
- **HDBSCAN e modelo de sobrevivência:** instáveis ou sem critério da rubrica que justifique.
- **Posts de "intenção de sair" na prevenção:** 94% deles vêm depois do desligamento. São eco, não sinal.
- **Integrações sem nota:** MLflow, DVC, Langfuse, registro no HF Hub, RAG, LangChain, fine-tuning e bake-off de provedores. Nenhuma pontua.
- **Free tier do Gemini:** os dados são usados para treino, o que é ruim para LGPD.
- **Alternativas ao HF Space:** Cloud Run e Render, por setup extra ou sono curto.
- **Gráficos e visual que não pontuam:** Plotly ou ECharts junto com Vega-Lite; radar, sankey e velocímetro de risco; dark mode, scrollytelling e animações.
- **Logo ou marca do Dennis Group:** sugeriria endosso.
- **Excesso de escopo:** LLM nos 25 mil heatmaps; Excel de 10 abas (6 bastam); 4 experimentos (ficam 2); matriz de transição dos clusters como entregável.
