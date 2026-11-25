"""Componentes visuais compartilhados: rótulos de canal, ícones, medidores, CSS das telas e selo de faixa."""
import marimo as mo

from vitaliza.formatos import num
from vitaliza.tema import C

CANAL_ROT = {"email": "E-mail", "e-mail": "E-mail", "push": "Push", "whatsapp": "WhatsApp", "ligacao_cs": "Ligação do time",
             "push+e-mail": "E-mail + push", "nenhum": "Sem contato"}
_ic = {"E-mail": '<path d="M3 6h18v12H3z M3 7l9 6 9-6" />', "Push": '<path d="M7 3h10v18H7z M11 18h2" />',
       "WhatsApp": '<path d="M4 20l1.5-4A8 8 0 1 1 8 18.5z" />',
       "Ligação do time": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z" />',
       "Orçamento": '<path d="M3 7h18v10H3z M12 9v6" />', "E-mail + push": '<path d="M3 6h18v12H3z M3 7l9 6 9-6" />',
       "Sem contato": '<path d="M5 5l14 14 M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z" />'}

def icone(nome, cor=None):
    return (f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="{cor or C["vital_strong"]}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ic.get(nome, "")}</svg>')

def medidor(nome, usado, teto, sub, fmt=num):
    _w = 0 if not teto else min(usado / teto, 1) * 100
    _cor = C["pulso"] if _w >= 99.5 else C["vital"]
    _t = f"{fmt(usado)} / {fmt(teto)}" if teto else fmt(usado)
    return (f'<div class="vz-m"><div class="vz-m-h">{icone(nome)}<span>{nome}</span></div><div class="vz-m-n">{_t}</div>'
            f'<div class="vz-bar"><div style="width:{_w if teto else 100:.0f}%;background:{_cor if teto else "#BFE9D8"}"></div></div>'
            f'<div class="vz-m-s">{sub}</div></div>')

ESTILO = mo.Html(f"""<style>
  .vz-ms {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin:8px 0 14px; }}
  .vz-m {{ background:#fff; border:1px solid {C['line']}; border-radius:18px; padding:14px 16px; }}
  .vz-m-h {{ display:flex; align-items:center; gap:8px; font-weight:700; font-size:15px; }}
  .vz-m-n {{ font:800 24px/1.2 Archivo,sans-serif; font-stretch:80%; margin:6px 0 2px; font-variant-numeric:tabular-nums; }}
  .vz-m-s {{ color:{C['muted']}; font-size:13px; margin-top:6px; }}
  .vz-bar {{ height:8px; background:#E8EEEA; border-radius:9999px; overflow:hidden; margin-top:6px; }}
  .vz-bar > div {{ height:100%; border-radius:9999px; }}
  .vz-h2 {{ font:700 22px/1.25 Archivo,sans-serif; margin:10px 0 2px; }}
  .vz-lead {{ color:{C['muted']}; font-size:15px; margin:0 0 10px; max-width:900px; }}
  .vz-src {{ color:{C['muted']}; font-size:12px; margin-top:8px; }}
  .vz-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:14px; }}
  .vz-card {{ background:#fff; border:1px solid {C['line']}; border-radius:20px; padding:18px 20px;
              box-shadow:0 1px 2px rgba(13,27,42,.04),0 8px 24px rgba(13,27,42,.06); }}
  .vz-lbl {{ font-size:12px; text-transform:uppercase; letter-spacing:.08em; color:{C['muted']}; font-weight:600; }}
  .vz-big {{ font:800 24px/1.15 Archivo,sans-serif; }}
  .vz-txt {{ font-size:15px; }}
  .vz-delta {{ font-size:14px; font-weight:600; margin-top:4px; }}
  .vz-tag {{ border:1.5px solid; border-radius:9999px; padding:3px 10px; font-size:13px; font-weight:700; }}
  .vz-f {{ display:grid; grid-template-columns:minmax(120px,1.3fr) 1fr 44px; align-items:center; gap:10px; font-size:14px; margin-top:8px; }}
  .vz-f-b {{ height:8px; background:#EEF2EF; border-radius:9999px; overflow:hidden; }} .vz-f-b > div {{ height:100%; border-radius:9999px; }}
  .vz-f em {{ font-style:normal; color:{C['muted']}; font-size:12px; }}
  .vz-chip {{ display:inline-block; border-radius:9999px; padding:3px 10px; font-size:13px; margin:3px 6px 3px 0; border:1px solid {C['line']}; }}
  .vz-chip.ok {{ border-color:#9FD9C2; color:{C['retencao']}; background:#F1FBF6; }}
  .vz-chip.bad {{ border-color:#F3B4A6; color:{C['risco']}; background:#FFF5F2; }}
  .vz-chip.warn {{ border-color:#F5D27A; color:#7A5600; background:#FFF8E1; }}
  .vz-msgwrap {{ display:flex; justify-content:center; padding:18px; background:linear-gradient(180deg,#EEF3F0,#F7FAF8); border-radius:18px; margin-top:8px; }}
  .vz-phone {{ width:min(340px,100%); border-radius:28px; background:#0D1B2A; padding:10px; box-shadow:0 20px 40px rgba(13,27,42,.25); }}
  .vz-wa-top {{ color:#fff; font-weight:700; padding:6px 12px 10px; font-size:14px; }}
  .vz-wa-bg {{ background:#E5DDD5; border-radius:20px; padding:14px 10px; min-height:180px; }}
  .vz-wa {{ background:#DCF8C6; border-radius:12px 12px 12px 3px; padding:10px 12px 20px; font-size:15px; position:relative; max-width:92%; }}
  .vz-wa-h {{ position:absolute; right:8px; bottom:3px; font-size:11px; color:#4A7A5A; }}
  .vz-push {{ width:min(360px,100%); background:rgba(255,255,255,.96); border-radius:18px; padding:12px 14px; font-size:15px;
              box-shadow:0 10px 30px rgba(13,27,42,.15); border:1px solid {C['line']}; }}
  .vz-push-h {{ font-size:12px; color:{C['muted']}; letter-spacing:.06em; margin-bottom:4px; display:flex; align-items:center; gap:6px; }}
  .vz-dot {{ width:14px; height:14px; border-radius:4px; background:{C['vital']}; display:inline-block; }}
  .vz-mail {{ width:min(560px,100%); background:#fff; border-radius:14px; border:1px solid {C['line']}; box-shadow:0 10px 30px rgba(13,27,42,.10); }}
  .vz-mail-h {{ padding:12px 16px; border-bottom:1px solid {C['line']}; font-size:13px; color:{C['muted']}; }}
  .vz-mail-h span {{ display:block; color:{C['ink']}; font-weight:700; font-size:16px; margin-top:4px; }}
  .vz-mail-b {{ padding:14px 16px; font-size:15px; line-height:1.5; }}
  .vz-cta {{ display:inline-block; margin-top:12px; background:{C['vital']}; color:{C['ink']}; font-weight:700; padding:8px 16px; border-radius:9999px; }}
  .vz-script {{ width:min(560px,100%); background:#fff; border-left:4px solid {C['vital']}; border-radius:10px; padding:14px 16px; font-size:15px; }}
  .vz-det summary {{ cursor:pointer; color:{C['muted']}; font-size:14px; margin-top:10px; }}
  .vz-mono {{ font-family:'JetBrains Mono',monospace; font-size:12.5px; white-space:pre-wrap; background:#F7FAF8; border-radius:10px; padding:10px; }}
</style>""")

FAIXA_COR = {"alto": ("#C43B15", "#FBE7E1"), "médio": ("#7A5600", "#FFF3D6"), "baixo": ("#00876A", "#DDF3EA")}

def selo_faixa(f):
    _c, _b = FAIXA_COR.get(f, ("#4A5A68", "#F3F6F4"))
    return (f'<span style="background:{_b};color:{_c};border-radius:9999px;padding:2px 10px;font-size:13px;'
            f'font-weight:700;white-space:nowrap">risco {f}</span>')
