# Vitaliza S5 · revisão com o grupo (v1 de 02/11)

**Arquivos:** `Entregaveis Semana 5/Trilha de Negocios/Vitaliza_S5_Customer_Segmentation_Report.pdf` (12 p.) · `Entregaveis Semana 5/Trilha de Tecnologia/Vitaliza_S5_EDA_Mini_Deck.pdf` (9 slides) + `deck_html/index.html` + `notebooks/` + `vitaliza_repo.zip`. Todo número vem de `results.json`.

## 5 achados
1. **A base fecha com o enunciado:** 14.753 pagantes em 30/09 em três públicos (P1 6.107, P2 6.396, R 2.250). Para 84% dos anuais, "sair em 60 dias" é impossível.
2. **O churn subiu por decisão do assinante** (5,6% → 6,6%; 92% voluntário), quase toda a alta dentro do mensal (+0,85 p.p. de +0,99 p.p.). Principal suspeito [H]: o reajuste de 01/03 (DiD +1,4 p.p. [0,9; 1,8] no painel; IC agregado cruza zero).
3. **Quatro personas de comportamento** separam o desligamento do anual sem mensagem de 10% (Rotina firme) a 20% (Em pausa); dias de treino e tendência reconhecem 97% delas.
4. **A mesma mensagem tem efeitos opostos:** mensal com cupom −5,6 p.p. [−8,0; −3,3]; anual ativo com desafio −3,4 p.p.; anual parado com qualquer mensagem +22,0 p.p. [16,9; 27,0].
5. **Calar vale dinheiro:** qualquer mensagem ao anual parado custa ~R$ 43 mil por disparo (prelim.). Posts de lesão antecedem saída (39% × 18% em 90 dias).

## Para o grupo decidir
- **Desafio no mensal:** −3,5 p.p. com p = 0,005 sem ajuste, mas **n.s. após Holm** (30 testes). O plano mantém o desafio como padrão do mensal; o report o trata como "Imediato · teste" [H]. Manter assim?
- **Personas mudaram na v2:** com a tendência corrigida e a fusão só por comportamento, "Começando agora" (artefato da tendência inflada) saiu e entrou "Treina em companhia". A v1 fica em `vitaliza/reports/s5/arquivo_v1/`. Conferir se o grupo concorda com os nomes.

## 3 perguntas ao professor
1. Aceita "desligou a renovação ou saiu" como desfecho do anual?
2. Aceita o desenho de treino (coorte de 31/07, só sorteados, braço como covariável, janela de 50 dias)?
3. Qual horizonte de LTV usar no ROI (3 meses, 12 meses ou vida útil)?

## O que fica para a v2 (até 15/11)
**Do revisor (não bloqueantes):**
- Personas: k de 3 a 8 com estabilidade (bootstrap/ARI); fusão por distância; tendência normalizada pelos meses de casa; acurácia da árvore em holdout; subgrupos da Rotina firme (73% da base) como variações de tom; cartões com o mesmo padrão (plano, canal, tempo de casa, dias/mês).
- Um só número de manchete para o "anual parado" (hoje: estrato, persona e versão com relógio) e n do controle explícito.
- Glossário de uma linha (φ, k, r, MDE, SRM, MQO, log1p) e menos jargão nos rodapés.
- Rótulos do gráfico de churn mensal (médias cortadas pela série; eventos do lado errado das linhas).
- Base da conta "por disparo" explícita (coorte de 10/08 × base de 30/09).
- Sinal de lesão cruzado por persona com ressalva de viés de quem posta.

**Cortes do dia (previstos no kickoff):** piloto de extração com LLM (50 rótulos), interatividade no deck, bootstrap dos clusters, GitHub Pages e CI.

**Técnicos:** fontes saem como Type3 no PDF (Archivo variável); avaliar instâncias estáticas. Gráficos exportados na largura de destino (hoje o build amplia o texto para manter 12px). Publicar o repositório (sem dados brutos) e confirmar com o professor se o material do case pode ser público.