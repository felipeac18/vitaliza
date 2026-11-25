"""Cabeçalho (hero) e cartões de KPI do topo do app."""
import marimo as mo

from vitaliza.formatos import brl_mil, num, pct
from vitaliza.tema import C


def hero(R, DATA):
    """Faixa de abertura com logo, título e pílulas da carteira."""
    _logo = (DATA / "vitaliza-lockup-reverse.svg").read_text(encoding="utf-8")
    _auc = R["backtest"]["teste"]["lgbm"]["ipw"]["total"]["auc"]
    _rota = ('<svg class="vz-rota" viewBox="0 0 420 160" preserveAspectRatio="none" aria-hidden="true">'
             f'<path d="M10 120 C 90 120, 110 30, 190 40 S 300 140, 410 30" fill="none" stroke="{C["vital"]}" '
             'stroke-width="12" stroke-linecap="round" opacity=".9"/>'
             f'<circle cx="10" cy="120" r="11" fill="{C["pulso"]}"/><circle cx="410" cy="30" r="12" fill="none" '
             'stroke="#fff" stroke-width="5"/></svg>')
    return mo.Html(f"""
    <style>
      .vz-hero {{ position: relative; overflow: hidden; background: radial-gradient(1200px 300px at 85% -40%, #1C3A52 0%, {C['asfalto']} 60%);
                  color: #fff; border-radius: 24px; padding: 28px 32px 26px; box-shadow: 0 18px 50px rgba(13,27,42,.25); }}
      .vz-hero .vz-rota {{ position: absolute; right: -10px; top: 10px; width: 46%; height: 85%; opacity: .55; }}
      .vz-hero .lock svg {{ height: 38px; width: auto; position: relative; }}
      .vz-hero h1 {{ font: italic 800 clamp(28px, 4vw, 44px)/1.05 Archivo, sans-serif; margin: 18px 0 6px; letter-spacing: -.01em; position: relative; }}
      .vz-hero p {{ color: #C9D3DC; font-size: 16px; margin: 0; max-width: 720px; position: relative; }}
      .vz-pills {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; position: relative; }}
      .vz-pill {{ border: 1px solid rgba(255,255,255,.22); background: rgba(255,255,255,.06); border-radius: 9999px;
                  padding: 6px 12px; font-size: 13px; color: #E7EEF3; }}
      .vz-pill b {{ color: {C['vital']}; }}
    </style>
    <div class="vz-hero">{_rota}
      <div class="lock">{_logo}</div>
      <h1>Motor de retenção</h1>
      <p>A mesma mensagem segura um assinante e acorda outro. Aqui se decide a quem falar, por qual canal, com qual
      oferta e a quem calar, com o texto escrito pela IA e conferido por guardrails.</p>
      <div class="vz-pills">
        <span class="vz-pill">Carteira de <b>30/09/2026</b></span>
        <span class="vz-pill">Risco: <b>LightGBM</b> · AUC {str(round(_auc, 3)).replace('.', ',')}</span>
        <span class="vz-pill">Texto: <b>GPT-6 Luna</b> · tom e verificação: <b>Jev</b></span>
        <span class="vz-pill">Juiz cego: <b>Gemini</b></span>
      </div>
    </div>""")


def kpis(R):
    """Quatro cartões com o valor de uma onda, a chance de lucro, o dano evitado e os contatos."""
    _cart = R["politica"]["carteira_30_09"]
    _onda = _cart["lucro_realizado_cenarios_brl"]
    _pp = R["roi"]["p_lucro_positivo"]
    _dano = R["politica"]["dano_evitado"]["dano_evitado_brl"]
    _res = _cart["resumo"]
    _quietos = _res["por_fila_acao"].get("deixar quieto | deixar quieto", 0)

    def _k(n, t, s, destaque=False):
        _n = f'<span style="background:{C["sol"]};padding:0 6px;border-radius:6px">{n}</span>' if destaque else n
        return (f'<div class="vz-k"><div class="vz-k-t">{t}</div><div class="vz-k-n">{_n}</div>'
                f'<div class="vz-k-s">{s}</div></div>')

    return mo.Html(f"""
    <style>
      .vz-ks {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin: 18px 0 8px; }}
      .vz-k {{ background: #fff; border: 1px solid {C['line']}; border-radius: 20px; padding: 16px 18px;
               box-shadow: 0 1px 2px rgba(13,27,42,.04), 0 8px 24px rgba(13,27,42,.06); }}
      .vz-k-t {{ font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: {C['muted']}; font-weight: 600; }}
      .vz-k-n {{ font: 800 36px/1.1 Archivo, sans-serif; font-stretch: 75%; font-variant-numeric: tabular-nums; margin: 6px 0 4px; }}
      .vz-k-s {{ font-size: 14px; color: {C['muted']}; }}
    </style>
    <div class="vz-ks">
      {_k(brl_mil(_onda["base"]), "Valor de uma onda · base", f"depois do custo dos testes; pessimista {brl_mil(_onda['pessimista'])}", True)}
      {_k(pct(_pp["integrado"]), "Chance de lucro positivo", "integrando os cenários; > 99,9% no base e < 0,1% no pessimista")}
      {_k(brl_mil(_dano), "Dano evitado ao calar", f"{num(_quietos)} anuais parados ficam sem mensagem")}
      {_k(num(_res["contatados"]), "Contatos nesta onda", "cada um com uma oferta, um canal e um plano de contato")}
    </div>""")
