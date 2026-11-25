"""Acesso a números por chave: R("secao.chave") -> texto formatado ou placeholder visível.

Ordem de busca: outputs/results.json (+ outputs/results/*.json, lido em memória, sem gravar),
depois premissas.json ("prem.*") e externos.json ("ext.*", com fonte).
Chave inexistente NÃO falha: vira <span class="ph">{{chave}}</span> (fundo âmbar) e entra em MISSING.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]  # .../vitaliza
NB = " "  # espaço sem quebra


def _load() -> dict:
    data = {}
    rj = REPO / "outputs" / "results.json"
    if rj.exists():
        data = json.loads(rj.read_text(encoding="utf-8"))
    rd = REPO / "outputs" / "results"
    if rd.exists():  # seções novas ainda não fundidas no results.json
        for p in sorted(rd.glob("*.json")):
            try:
                data[p.stem] = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                pass
    pj = REPO / "premissas.json"
    if pj.exists():
        pr = json.loads(pj.read_text(encoding="utf-8")).get("premissas", {})
        data["prem"] = {k: (v.get("valor") if isinstance(v, dict) and "valor" in v else v) for k, v in pr.items()}
    ej = HERE.parent / "externos.json"
    if ej.exists():
        data["ext"] = json.loads(ej.read_text(encoding="utf-8"))
    return data


DATA = _load()
USED: set[str] = set()
MISSING: dict[str, int] = {}
DERIVED: set[str] = set()
_MISS = object()


def get(path: str, default=None):
    """Valor cru (None/default se não existir). Não registra uso."""
    cur = DATA
    for part in path.split("."):
        if isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                return default
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default
    return cur


def has(path: str) -> bool:
    return get(path, _MISS) is not _MISS


def val(path: str, default=None):
    """Valor cru registrando uso; se faltar, registra em MISSING e devolve default."""
    v = get(path, _MISS)
    if v is _MISS:
        MISSING[path] = MISSING.get(path, 0) + 1
        return default
    USED.add(path)
    return v


def ph(key: str) -> str:
    MISSING[key] = MISSING.get(key, 0) + 1
    return f'<span class="ph" data-key="{html.escape(key)}">{{{{{html.escape(key)}}}}}</span>'


# ---------- formatadores pt-BR ----------
def _br(s: str) -> str:
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def f_n(x, d=0):
    return _br(f"{x:,.{d}f}")


def f_pct(x, d=1):
    return _br(f"{x * 100:.{d}f}") + "%"


def f_pct0(x):
    return f_pct(x, 0)


def f_pp(x, d=1):
    s = _br(f"{abs(x) * 100:.{d}f}")
    return ("−" if x < 0 else "+") + s + NB + "p.p."


def f_brl(x, d=0):
    return ("−" if x < 0 else "") + "R$" + NB + f_n(abs(x), d)


def f_mil(x, d=1):
    return ("−" if x < 0 else "") + "R$" + NB + f_n(abs(x) / 1000, d) + NB + "mil"


def f_milnum(x, d=1):
    return ("−" if x < 0 else "") + f_n(abs(x) / 1000, d)


def f_x(x, d=1):
    return f_n(x, d) + "×"


def f_raw(x):
    return str(x)


FMT = {"n": f_n, "n1": lambda x: f_n(x, 1), "n2": lambda x: f_n(x, 2), "pct": f_pct, "pct0": f_pct0,
       "pp": f_pp, "brl": f_brl, "brl2": lambda x: f_brl(x, 2), "mil": f_mil, "mil0": lambda x: f_mil(x, 0),
       "milnum": f_milnum, "x": f_x, "raw": f_raw, "score": lambda x: f_n(x, 3)}


def R(key: str, f: str | None = "n", fb=None, **kw) -> str:
    """Texto do número. f = nome do formatador; fb = (chaves, função) para derivar de chaves existentes."""
    v = get(key, _MISS)
    if v is not _MISS and v is not None and not isinstance(v, (dict, list)):
        USED.add(key)
        if isinstance(v, str):
            return html.escape(v)
        return FMT[f](v, **kw) if f else str(v)
    if fb:
        keys, fn = fb
        vs = [get(k, _MISS) for k in keys]
        if all(x is not _MISS and x is not None for x in vs):
            for k in keys:
                USED.add(k)
            DERIVED.add(f"{key} <- {' , '.join(keys)}")
            return FMT[f](fn(*vs), **kw) if f else str(fn(*vs))
    return ph(key)


def RN(key: str, fb=None):
    """Valor numérico cru (ou None) com a mesma lógica de fallback; registra falta."""
    v = get(key, _MISS)
    if v is not _MISS and isinstance(v, (int, float)):
        USED.add(key)
        return v
    if fb:
        keys, fn = fb
        vs = [get(k, _MISS) for k in keys]
        if all(isinstance(x, (int, float)) for x in vs):
            for k in keys:
                USED.add(k)
            DERIVED.add(f"{key} <- {' , '.join(keys)}")
            return fn(*vs)
    MISSING[key] = MISSING.get(key, 0) + 1
    return None


def RT(key: str, default=None):
    """Texto cru (string) de uma chave; placeholder se faltar."""
    v = get(key, _MISS)
    if v is _MISS or v is None:
        return ph(key)
    USED.add(key)
    return html.escape(str(v))


def reset():
    USED.clear()
    MISSING.clear()
    DERIVED.clear()


def apply_demo(path: Path) -> int:
    """Modo --demo: preenche (só onde falta) chaves com valores de exemplo, apenas para testar layout."""
    flat = json.loads(path.read_text(encoding="utf-8"))
    n = 0
    for k, v in flat.items():
        if k.startswith("_") or has(k):
            continue
        cur = DATA
        parts = k.split(".")
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        cur[parts[-1]] = v
        n += 1
    return n
