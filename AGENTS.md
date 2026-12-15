# Vitaliza · grupo 12 · contexto para assistentes de código

Este arquivo diz o que o grupo definiu para qualquer assistente de código (Claude Code, Codex e outros) seguir neste
repositório. O `CLAUDE.md` aponta para cá. Mudanças nestas regras entram por pull request, revisado pelo grupo.

## O case

A Vitaliza é um app de assinatura de treino. O grupo estuda a saída de assinantes: quem são, quem sai, em quem vale
agir, com qual mensagem e quanto isso rende. Enunciado, dicionário de dados e guia de entregas são do MBA Inteli,
Módulo 2. Usamos **só o case original** (enunciado e dados de 01/10/2026).

## Os dados

- O data room fica fora do repositório. O código lê a pasta de `VITALIZA_DATA` (ver `src/vitaliza/io.py`).
- Nunca versionar dados brutos, chaves de API, senhas ou tokens.
- Data de corte: 30/09/2026. Nenhuma variável usa informação posterior ao corte (os testes de vazamento conferem).
- `assinaturas.csv` é um retrato de 01/10, não um histórico. A situação numa data vem de `eventos_assinatura.csv`.
- Lojas gravam em UTC ("Z"), o site em horário de Brasília e o Garmin em UTC sem "Z"; tudo é convertido para BRT.

## Como trabalhar

- Cada tarefa parte de uma issue. Trabalhe numa branch e abra um pull request com `Closes #n` ou `Refs #n`.
- O assistente **propõe e executa; o grupo decide.** Escolhas de método, de limpeza ou de segmentação são
  apresentadas como opções com evidência. A decisão é registrada pelo grupo no `decisoes.md`, dizendo quem decidiu e
  por quê.
- Não delegar a outra IA o que serve de referência para medir a IA (ex.: rótulos manuais).
- Mostrar os números intermediários: linhas antes e depois de cada filtro e junção.
- Todo número citado em entregável vem de `outputs/results.json` (ou de `premissas.json`), com a chave indicada.
- Hipóteses levam a marca [H]. Cruzamento aponta suspeito, não causa; só sorteio permite atribuir efeito.
- Texto em português, frases curtas, sem jargão no corpo dos documentos para a diretoria.

## Comandos

```bash
pip install -r requirements.txt
export VITALIZA_DATA="/caminho/Exhibits - Módulo 2"        # no Windows: $env:VITALIZA_DATA = "..."
python tools/build_nb.py notebooks/04_clusters.py          # executa um notebook e grava o .ipynb
PYTHONPATH=src python -m pytest -q tests                   # testes (os que leem dados são pulados sem o data room)
python tools/gerar_readme.py                               # regera o README a partir do results.json
```
