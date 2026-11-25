---
title: Vitaliza Mod 2 MBA
emoji: 🏃
colorFrom: yellow
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---
# App Vitaliza (Marimo)

App de retenção da Vitaliza (case do MBA Inteli, Módulo 2). Código em github.com/felipeac18/vitaliza (privado).

## Rodar local
```
pip install -r requirements.txt          # marimo 0.25.2 pinado (local testado também com 0.26)
python ../tools/export_app_data.py       # só se app/data/ estiver incompleto
marimo run app.py                        # http://localhost:2718   (ou: marimo edit app.py)
```
Sem `OPENROUTER_API_KEY` e `TYPESAFE_API_KEY` o botão "Gerar ao vivo" mostra "Modo demo" e não gasta nada.
Docker (igual ao Space): `docker build -t vitaliza-app . && docker run -p 7860:7860 vitaliza-app`.

## De onde vêm os dados (`app/data/`, fora do git por `.gitignore`)
`python tools/export_app_data.py` gera tudo a partir de `outputs/results`, `outputs/cache` e `Marca Vitaliza/logos`:
`results_app.json`, `premissas.json`, `arena_app.parquet`, `lgbm.txt` + `modelo_app.json` (de `modelo_final.pkl`), logos.
Dois arquivos **não são reproduzíveis só com o repo** e são baixados do Space `FelipeCordeiro/vitaliza-mod2-mba` (pasta `data/`):
- `carteira_app.parquet`: exige `score_30_09` e `features_30_09` (notebook 11), ausentes do cache local;
- `mensagens.parquet`: exige `mensagens_30_09_v2` (geradas por LLM, pagas, não determinísticas).
Se o cache estiver completo o script gera a carteira localmente; `--space` força o download. Também copia `llm.py` e
`mensagens.py` de `src/vitaliza/` para `app/vitaliza/` (a geração ao vivo usa o núcleo do repo).

## Arquitetura
`app.py` só orquestra células marimo (estado reativo, `mo.stop` por aba, `mo.state` das gerações). Lógica em `vitaliza/`:
- `dados.py` carga de `data/` e segmentos; `formatos.py` R$/%/milhar pt-BR; `tema.py` paleta `C` e tema Altair;
  `componentes.py` canais, ícones, medidor, CSS (`ESTILO`), selo de faixa; `risco.py` re-score ao vivo (LightGBM + Platt).
- `telas/`: `cabecalho` (hero, KPIs), `carteira`, `ficha`, `segmentos`, `roi`, `torneio`, `modelo_risco`, `rodape`.
  Cada tela expõe funções que recebem dados/controles e devolvem conteúdo marimo; tela nova = novo módulo + uma célula + uma aba.
- `llm.py`, `mensagens.py`: cópias geradas de `src/vitaliza/` (não editar aqui).

## Testes
`PYTHONPATH=src pytest tests/test_app_modulos.py`.
