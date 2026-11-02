# Vitaliza · churn de um app de assinatura de treino

Case do MBA em IA e Dados (Inteli, Módulo 2). Este repositório guarda a EDA da Semana 5 e será a base do app preditivo-generativo da Semana 10.

> **Ideia central:** a mesma mensagem segura um assinante e acorda outro. O lucro da retenção está em saber a quem falar, com o quê, e a quem calar.

## Como rodar

```bash
pip install -r requirements.txt playwright pypdfium2 fonttools
python -m playwright install chromium
```

Os dados brutos **não** estão no repositório. Coloque o data room em `../Case/Exhibits - Módulo 2-.../Exhibits - Módulo 2/` (caminho em `src/vitaliza/io.py`).

```bash
python tools/build_nb.py notebooks/0*.py            # executa os notebooks e grava outputs/
PYTHONPATH=src python -m pytest -q tests            # leakage, fusos e reconciliação
python reports/s5/build.py --pdf                    # report e deck a partir de outputs/results.json
```

## Estrutura

| Caminho | O que tem |
|---|---|
| `src/vitaliza/io.py` | Leitura e limpeza: fusos em BRT (lojas em UTC com "Z", Garmin em UTC sem "Z"), valores "R$ 34,90", tipos em inglês, sexo em 6 grafias, contas internas fora |
| `src/vitaliza/asof.py` | Status de cada assinatura numa data, só com eventos anteriores; três públicos (P1, P2, R) |
| `src/vitaliza/features.py` | Features de comportamento por data de corte |
| `src/vitaliza/campaign.py` | Efeito vs. controle com IC95%, teste z e correção de Holm |
| `src/vitaliza/clusters.py` | k-means (log1p + padronização, sem plano e canal) e árvore rasa que explica os grupos |
| `src/vitaliza/viz.py` | Tema Altair da marca Vitaliza, export SVG em pt-BR e registro em `results.json` |
| `notebooks/01_qualidade` | Inventário, fusos, formatos, contas internas |
| `notebooks/02_status_por_data` | Reconciliação com o enunciado e os três públicos |
| `notebooks/03_churn` | Churn por plano, canal e período; voluntário × falha de pagamento; diferença em diferenças do reajuste |
| `notebooks/04_clusters` | Clusters de comportamento e as 4 personas, validadas por churn e por resposta à campanha |
| `notebooks/05_campanha` | Campanha de 10/08 por estrato, com IC e Holm; "agosto revisto" em R$ |
| `notebooks/06_sinais_texto` | Piloto por regex: posts de lesão, intenção de sair, objetivos com prazo |
| `notebooks/07_piloto_extracao` | Piloto de extração do onboarding: esquema, regex de base, prompt para Claude Haiku 5.5, custo e 50 respostas para rotular (`outputs/piloto/`) |
| `src/vitaliza/extracao.py` | Esquema de extração, regex, prompt e estimativa de custo |
| `tests/test_leakage.py` | Status e variáveis num corte não mudam quando os dados posteriores ao corte são apagados |
| `tests/test_pacote.py` + `.github/workflows/ci.yml` | CI no GitHub: instala, importa e testa regras puras; os testes de dados são pulados sem o data room |
| `outputs/results.json` | **Fonte única** de todo número citado no report e no deck |
| `reports/s5/` | Report A4 e mini deck (reveal.js), HTML → PDF; `arquivo_v1/` guarda a v1 |
| `decisoes.md` | Escolhas de execução e o motivo de cada uma |
| `docs/s10_estrutura.md` | O que a Semana 10 vai construir |

## Regras de honestidade
- Cruzamento aponta suspeito, não causa. Só a campanha (sorteio) permite atribuir efeito.
- Efeito não significativo aparece oco, com "n.s."; Holm sobre todos os testes do notebook.
- Hipóteses marcadas com **[H]**; premissas aparecem como premissas.
- A heterogeneidade da campanha foi achada na análise, não pré-registrada; a S10 confirma com interação contínua.
