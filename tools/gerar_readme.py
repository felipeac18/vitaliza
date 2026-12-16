"""Gera o README.md da raiz a partir de outputs/results.json (nenhum número digitado à mão).

Uso: python tools/gerar_readme.py          grava README.md
     python tools/gerar_readme.py --check  falha se o README estiver desatualizado ou tiver link relativo quebrado

Números: results.json. Contagens: pytest --collect-only (testes) e decisoes.md (decisões). Links relativos são
conferidos contra o disco a cada geração.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTADOS = REPO / "outputs" / "results.json"
SAIDA = REPO / "README.md"
D = json.loads(RESULTADOS.read_text(encoding="utf-8"))


def g(caminho: str):
    o = D
    for k in caminho.split("."):
        o = o[int(k)] if isinstance(o, list) else o[k]
    return o


def n(x, d=0):
    return f"{x:,.{d}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def pct(x, d=1):
    return n(x * 100, d) + "%"


def brl(x, d=0):
    return "R$ " + n(x, d)


def mil(x, d=1):
    """R$ 13,0 mil (valor em reais → milhares); sinal de menos tipográfico."""
    return ("−" if x < 0 else "") + "R$ " + n(abs(x) / 1000, d) + " mil"


# Space estático dos entregáveis: serve os .html renderizados (o GitHub mostraria o código-fonte)
SPACE_HTML = "https://felipecordeiro-vitaliza-s10-entregaveis.static.hf.space"
APP_URL = "https://felipecordeiro-vitaliza-mod2-mba.hf.space"


def space(rel: str) -> str:
    return SPACE_HTML + "/" + rel.replace(" ", "%20")


def n_testes() -> int:
    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONIOENCODING": "utf-8"}
    out = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "--collect-only", "-q", "tests"], cwd=REPO, env=env,
                         capture_output=True, text=True, encoding="utf-8").stdout
    m = re.search(r"(\d+) tests? collected", out) or re.search(r"(\d+) tests?", out)
    return int(m.group(1))


def n_decisoes() -> int:
    nums = [int(x) for x in re.findall(r"^\| (\d+) \|", (REPO / "decisoes.md").read_text(encoding="utf-8"), flags=re.M)]
    return max(nums)


def n_variaveis() -> int:
    """Variáveis do score de produção: grupos do SHAP sem a lesão (decisão 107)."""
    return sum(1 for gr in g("validacao.shap_agrupado.grupos").values() for v in gr if v != "lesao_posts_90d")


def excel() -> str:
    xs = sorted((REPO / "reports" / "s10").glob("*.xlsx"), key=lambda p: p.stat().st_mtime, reverse=True)
    return xs[0].relative_to(REPO).as_posix()


def montar() -> str:
    ativos = g("base.ativos_30_09")
    cob, cup = g("threshold.cobertura.clientes_ciclo"), g("threshold.cupom.clientes_ciclo")
    auc = g("validacao.agregado.lgbm.auc")
    auc_ic = g("validacao.agregado.lgbm.auc_ic")
    prec, prec_ic = g("validacao.precisao_cupom.manchete"), g("validacao.precisao_cupom.manchete_ic")
    be = g("validacao.precisao_cupom.break_even")
    mes_antes = g("roi_v2.regime.lucro_mes_brl")
    mes = g("roi_v2.lucro_mes_liquido_revisao_mlops_brl")
    pj = g("roi_v2.payback_projeto")
    equipe = pj["premissas"]["revisao_humana_mes_brl"] + pj["premissas"]["mlops_mes_brl"]
    pess = pj["pessimista_com_custos"]
    pess36 = pess["acumulado_12m_brl"] + 24 * pess["caixa_mensal_regime_brl"]   # 24 meses a mais no caixa mensal em regime
    nb_idx = space("Trilha de Tecnologia/Notebooks/index.html")
    ciclo = g("roi_v2.ciclo.lucro_ciclo_brl")
    cac = g("mercado.cac")
    x = excel()
    v4, v2 = g("genai_v4"), g("genai_v2")
    testes, decs = n_testes(), n_decisoes()
    return f"""# Vitaliza · retenção de assinantes com um score, três cortes e uma mensagem certa

**Grupo 12** · MBA em IA e Dados · Inteli · Módulo 2: Felipe Cordeiro · Luca Gatti · João Henrique Leão · Allan Serapião

## O problema

A Vitaliza é um app de assinatura de treino com {n(ativos)} assinantes pagantes em 30/09/2026. A saída mensal média subiu de {pct(g("base.churn_medio_2025"))} em 2025 para {pct(g("base.churn_medio_2026"))} em 2026 (jan a set), cerca de {n(g("roi_v2.dimensionamento.saidas_mes_2026"))} cancelamentos por mês e {brl(g("roi_v2.dimensionamento.mrr_perdido_mes_brl"))} de receita mensal perdida.
Falar com todo mundo não resolve: a campanha de 10/08 mostrou que a mesma mensagem segura um assinante e **acelera a saída** de outro (o anual parado, por exemplo).
O trabalho responde a três perguntas: **quem** está em risco, **o que** dizer (e quando calar) e **quanto** isso rende contra o CAC de {brl(cac)} (LTV de 12 meses do mensal de {brl(g("canonicos.ltv.manchete_brl"))}, LTV/CAC de {n(g("canonicos.ltv.ltv_cac"), 1)}).

## A solução

Um modelo de risco ordena a carteira; uma regra econômica decide o que cada cliente recebe; uma GenAI com guardrails escreve a mensagem; experimentos e um holdout medem o resultado.

```mermaid
flowchart LR
  A["Dados do app<br/>{n(ativos)} ativos em 30/09"] --> B["Base as-of<br/>P1 mensal · P2 anual · R desligado"]
  B --> C["Previsão: um score<br/>LightGBM · {n_variaveis()} variáveis · saída em 60 dias<br/>AUC {n(auc, 3)}"]
  C --> D{{"Decisão por cliente<br/>estrato + score + break-even"}}
  D --> E["Cobertura<br/>e-mail + push · {n(cob)} por ciclo"]
  D --> F["Cupom<br/>topo do mensal · {n(cup)} por ciclo"]
  D --> G["Canal escasso<br/>WhatsApp e ligação do CS"]
  D --> H["Silêncio<br/>anual parado · não perturbe"]
  D --> I["Holdout<br/>não recebe contato: mede"]
  E & F & G --> J["Mensagem<br/>prompt: segmento + score + variáveis<br/>2 rascunhos · conferência · revisor"]
  J --> K["Experimentos E1 a E5<br/>cupom · WhatsApp · CS · religamento · texto"]
  I --> K
  K --> L["Gatilhos e recalibração<br/>modelo é foto, não filme"]
  L --> C
```

- **Um score, três cortes.** O mesmo score serve a camadas com custos de erro diferentes: cobertura (barata, pesa o recall), cupom (cara, pesa a precisão) e canal escasso (capacidade limitada). Cada corte sai de uma conta de break-even, não de um limiar fixo.
- **Silêncio e holdout.** Quem reage mal ao contato fica quieto; {n(g("politica_v2.quem_fica_de_fora.holdout"))} clientes ficam sem contato para medir o efeito real.
- **Prudência.** Efeito por pessoa não é conhecido: cupom, WhatsApp e ligação entram como experimentos com regra de adoção, não como promessa.

## Entregáveis da S10

Os arquivos `.html` abrem renderizados nos links abaixo (o GitHub mostraria o código-fonte da página). A pasta de entrega com todos os arquivos acompanha o `00_LEIA-ME.html`.

| Entregável | Onde | O que é |
|---|---|---|
| App preditivo-generativo (Marimo + GenAI) | [Abrir o app]({APP_URL}) (Hugging Face Space `FelipeCordeiro/vitaliza-mod2-mba`; código em [`app/`](app/)) | Duas abas. **Capa:** o que o app faz, como usar, a carteira inteira num gráfico e a cadeia dado → modelo → regra → IA → mensagem. **Cliente:** escolher um assinante, ver risco, três fatores e a decisão da regra, escolher o canal e gerar a mensagem ao vivo, ao lado do prompt montado (segmento + score + variáveis) e do rastro das quatro etapas |
| Board Deck | [Abrir]({space("Trilha de Negocios/Vitaliza_Board_Deck.html")}) · fonte `palco/saida/Vitaliza_Board_Deck.html` | Apresentação executiva (trilha de Negócios) |
| Apresentação de Tecnologia | [Abrir]({space("Trilha de Tecnologia/Vitaliza_Apresentacao_Tecnologia.html")}) · fonte `palco/saida/Vitaliza_Apresentacao_Tecnologia.html` | Modelo, validação e GenAI (trilha de Tecnologia) |
| Plano de Intervenção | [Abrir]({space("Trilha de Negocios/Vitaliza_Plano_de_Intervencao.html")}) · fonte `reports/s10/plano_exec/Plano_de_Intervencao_Vitaliza.html` | Executivo de três páginas: quem recebe o quê, quando e quanto custa |
| Modelo de ROI (Excel) | [`{x}`]({x}) | P&L do ciclo, cenários, fluxo de caixa |
| Model card | [Abrir]({space("Trilha de Tecnologia/Vitaliza_Model_Card.html")}) · texto em [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) | Evidência técnica do modelo (Mitchell et al.) |
| Notebooks executados (01 a 23) | [Índice]({nb_idx}) · fonte `reports/s10/notebooks_html/index.html` | HTML offline com código e saídas |
| Contrato de números | [`docs/contrato_numeros_s10.md`](docs/contrato_numeros_s10.md) | Cada número, sua chave e quem o consome |
| Demonstração do app (vídeo) | `Trilha de Tecnologia/Vitaliza_App_Demonstracao.mp4` na pasta de entrega · gravada por `tools/gravar_demo_app.py` | O app em uso: capa, cliente, troca de canal, geração ao vivo e o cliente que fica em silêncio |
| Vídeo-resumo | `Vitaliza_Video_Resumo.mp4` na raiz da pasta de entrega | O trabalho inteiro em um vídeo curto |

## Números-chave

Todos de `outputs/results.json`, a fonte única de cada número dos entregáveis.

| Número | Valor | Chave |
|---|---|---|
| Qualidade do score (AUC, 3 dobras fora do tempo) | **{n(auc, 3)}** [{n(auc_ic[0], 3)}; {n(auc_ic[1], 3)}] | `validacao.agregado.lgbm.auc` |
| Precisão do cupom no topo do mensal | **{pct(prec)}** [{pct(prec_ic[0])}; {pct(prec_ic[1])}], break-even {pct(be)} | `validacao.precisao_cupom.manchete` |
| Quem recebe contato por ciclo de 60 dias | **{n(cob)}** em cobertura ({pct(g("threshold.cobertura.pct_ativos"))} dos ativos); **{n(cup)}** com cupom | `threshold.cobertura`, `threshold.cupom` |
| Lucro esperado | **{mil(mes)} por mês em regime, depois da equipe**: {mil(mes_antes)} antes da equipe − {mil(equipe)} por mês de equipe (revisão humana e MLOps) = {mil(mes)}. Por ciclo de 60 dias, antes da equipe: {brl(ciclo)} | `roi_v2.lucro_mes_liquido_revisao_mlops_brl`, `roi_v2.regime`, `roi_v2.ciclo` |
| Payback do projeto | **mês {pj["com_implantacao_revisao_mlops"]["payback_meses"]}**, já com a implantação ({mil(pj["premissas"]["implantacao_brl"])}) e a equipe. Pessimista: não se paga em 12 meses ({mil(pess["acumulado_12m_brl"])}){" nem em 36" if pess36 < 0 else ""} | `roi_v2.payback_projeto` |
| Custo por cliente retido (caixa) | **{brl(g("roi_v2.ciclo.custo_por_retido_caixa_brl"))}**, contra CAC de {brl(cac)} | `roi_v2.ciclo` |
| Chance de lucro positivo | **{pct(g("roi_v2.bootstrap.integrado.p_lucro_positivo"), 0)}** com a incerteza das hipóteses [H] integrada. Só a incerteza do uplift (segunda leitura): {pct(g("roi_v2.bootstrap.so_uplift.p_lucro_positivo"), 2)} | `roi_v2.bootstrap` |
| Custo de IA | **{brl(v4["custo_por_mil_brl"], 2)} por mil mensagens** ao vivo, na redação v4 do app; {brl(v2["custo_por_mil_brl"], 2)} no lote pré-gerado (v3) | `genai_v4.custo_por_mil_brl`, `genai_v2.custo_por_mil_brl` |
| Redação v4 (app ao vivo) contra o lote v3 | aprovação de 1ª {pct(v4["aprovacao_1a"], 0)} (v3: {pct(v2["aprovacao_1a"], 0)}); final {pct(v4["aprovacao_final_llm"], 0)} (v3: {pct(v2["aprovacao_final_llm"], 0)}); texto-padrão {pct(v4["taxa_template"], 0)} (v3: {pct(v2["taxa_template"], 0)}); nota do revisor {n(v4["nota_revisor_media"], 2)} de 5; em {v4["n_clientes"]} clientes, com revisor que também é IA | `genai_v4`, `genai_v2` |

## Como reproduzir

Os dados brutos (data room do case) **não estão no repositório**. Aponte a variável de ambiente para a pasta `Exhibits - Módulo 2`:

```bash
pip install -r requirements.txt            # Python 3.13
export VITALIZA_DATA="/caminho/Exhibits - Módulo 2"
python tools/build_nb.py notebooks/0*.py notebooks/1*.py notebooks/2*.py   # executa os notebooks e grava outputs/results.json
python tools/gerar_premissas.py && python tools/gerar_excel.py             # premissas.json e o Excel de ROI
python tools/export_app_data.py            # app/data com agregados (sem dados brutos)
python tools/gerar_model_card.py           # docs/MODEL_CARD.md
python tools/exportar_notebooks_html.py    # reports/s10/notebooks_html/ (notebooks 01 a 23)
python tools/gerar_readme.py               # este arquivo
marimo run app/app.py                      # app local (sem chave de API, entra em modo demo)
PYTHONPATH=src python -m pytest -q tests   # {testes} testes
```

Sem o data room, os testes que leem dados brutos são pulados e o restante roda (a CI do GitHub faz exatamente isso). As chamadas de LLM usam a chave do OpenRouter lida por `src/vitaliza/llm.py`; sem chave, os notebooks leem as respostas em cache e não gastam.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `src/vitaliza/` | Pacote: leitura e limpeza, status as-of, features, modelo, validação, política v2, ROI, mensagens e guardrails |
| `notebooks/` | Notebooks de análise (`.py` com células `# %%` e `.ipynb` executado); 17 a 19 são o núcleo de decisão da entrega final; 20 e 21 trazem os drivers testados e os números canônicos; 22 descreve quem são os assinantes |
| `tests/` | {testes} testes: vazamento, política, ROI, validação, guardrails, app e model card |
| `tools/` | Geradores (model card, README, Excel, premissas, export do app) e utilitários |
| `app/` | App Marimo (Docker, Hugging Face Space) com `app/data/` só de agregados |
| `palco/` | Board Deck e apresentação de Tecnologia (HTML autocontido, números lidos do `results.json`) |
| `reports/s10/` | Plano de Intervenção, Excel de ROI e notebooks em HTML |
| `reports/s5/` | Histórico da S5 (EDA e segmentação), mantido por rastreabilidade |
| `docs/` | Model card, contrato de números, arquivo da versão anterior |
| `outputs/` | `results.json` (fonte única de números), figuras e caches |

## Por etapa

O trabalho tem duas entregas. A parcial (semana 5) descreve a base e os segmentos; a final (semana 10) usa essa base para prever, decidir e valorar.

| Etapa | Pergunta | Notebooks | Entregáveis |
|---|---|---|---|
| Parcial · preparação | Os dados são confiáveis? | `01_qualidade`, `02_status_por_data` | Relatório de segmentação e mini deck em `reports/s5/` |
| Parcial · exploração | Quem são os assinantes e por que o churn subiu? | `22_perfil_assinantes`, `03_churn` | idem |
| Parcial · segmentação | Que grupos de comportamento existem? | `04_clusters`, `23_robustez_kmeans` | idem |
| Parcial · leitura dos segmentos | Como cada segmento saiu e reagiu à campanha? | `05_campanha`, `06_sinais_texto` | idem |
| Final · texto e imagem | Texto e imagem melhoram a previsão? | `07` e `09` (extração), `11` (heatmaps) | Model card |
| Final · previsão | Quem vai sair em 60 dias? | `08`, `10`, `11`, `18`, `19` | Model card, app |
| Final · decisão e valor | Quem contatar, com o quê, e quanto rende? | `12` a `17`, `20`, `21` | Board Deck, Plano de Intervenção, Excel de ROI, app |

## Como o grupo trabalha

- O plano da entrega final está na issue [#7](https://github.com/felipeac18/vitaliza/issues/7), com uma issue por frente.
- Cada mudança entra por branch e pull request que referencia a sua issue, com os testes automáticos passando antes do merge.
- As regras para quem usa assistente de código estão em [`AGENTS.md`](AGENTS.md).

## Decisões

Cada escolha de método, premissa ou escopo está registrada com motivo em [`decisoes.md`](decisoes.md) ({decs} decisões). As mais recentes tratam da cadência de 60 dias, da tese honesta da v2 (o score soma pouco sobre a regra de estrato), da retirada da lesão do score por LGPD e do desafiante que não entrou.

## Privacidade, LGPD e uso de IA

- **Saúde fora do score e do texto.** O dado de lesão foi retirado do modelo (LGPD, art. 11) e os guardrails impedem qualquer menção a saúde, score ou risco na mensagem. Sexo e idade não decidem nada.
- **Sem decisão adversa.** O score nunca define preço, crédito ou elegibilidade; cupom só por opt-in.
- **Dados.** O repositório não tem dados brutos. As fichas enviadas a LLMs são tipadas e sem identificadores; as chamadas exigem retenção zero e nenhum treino com os dados (`PROVEDOR_ZDR` em `src/vitaliza/llm.py`).
- **Uso de IA.** LightGBM prevê o risco; um LLM ({v4["redator"]}) escreve as mensagens. No app (redação v4, `src/vitaliza/redacao.py`), ele escreve dois rascunhos, regras automáticas conferem marca, oferta, números, canal, estilo e gancho do segmento, e um revisor de outra família ({v4["revisor"]}) dá nota e veta culpa ou dado sensível; se nada passa, vai o texto-padrão seguro. O lote pré-gerado (v3) passou por {g("canonicos.travas_genai.total_checagens")} checagens ({g("canonicos.travas_genai.deterministicas")} determinísticas e {g("canonicos.travas_genai.verificador_llm")} do verificador). Revisão humana por amostra continua recomendada. O data room não traz nomes: as mensagens mostram [NOME CLIENTE] no lugar do primeiro nome. A extração do onboarding por regex é medida contra um gabarito gerado com apoio de IA, conduzido, revisado e aprovado por Felipe Cordeiro em nome do grupo (decisão 134); o protocolo para uma rotulagem independente por várias pessoas está no repositório e fica como reforço para o piloto. Assistentes de código ajudaram a escrever e revisar este repositório; as decisões e a conferência dos números são do grupo.

## Revisão e aprovação

A entrega final foi revisada e aprovada por Felipe Cordeiro, em nome do Grupo 12, em 15/12/2026: [`APROVACAO.md`](APROVACAO.md). As decisões do grupo fechadas na revisão são as de número 126 a 135 do [`decisoes.md`](decisoes.md).

## Autoria

Grupo 12 · MBA em IA e Dados · Inteli · Módulo 2. Felipe Cordeiro, Luca Gatti, João Henrique Leão e Allan Serapião.
"""


def links_quebrados(texto: str) -> list[str]:
    ruins = []
    for alvo in re.findall(r"\]\(([^)#\s]+)\)", texto):
        if alvo.startswith(("http://", "https://", "mailto:")):
            continue
        if not (REPO / alvo).exists():
            ruins.append(alvo)
    return ruins


def main() -> int:
    texto = montar()
    ruins = links_quebrados(texto)
    if ruins:
        print("links relativos quebrados:", ruins)
        return 1
    if "--check" in sys.argv:
        ok = SAIDA.exists() and SAIDA.read_text(encoding="utf-8") == texto
        print("README em dia" if ok else "README desatualizado: rode python tools/gerar_readme.py")
        return 0 if ok else 1
    SAIDA.write_text(texto, encoding="utf-8")
    print(f"ok: README.md ({len(texto.split())} palavras; links conferidos)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
