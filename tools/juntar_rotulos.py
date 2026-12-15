"""Rotulagem manual do onboarding pelo grupo (issue #6).

Dois usos:
  python tools/juntar_rotulos.py dividir   -> cria outputs/piloto/rotulagem_grupo/parte_1..4.csv (só o texto, sem rótulos)
  python tools/juntar_rotulos.py juntar    -> confere as 4 partes preenchidas e grava
                                              outputs/piloto/onboarding_50_rotulos_grupo.csv, no mesmo formato
                                              de onboarding_50_rotulos_ia.csv, para o notebook 09 usar.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from vitaliza import extracao as ex  # noqa: E402

PILOTO = REPO / "outputs" / "piloto"
PASTA = PILOTO / "rotulagem_grupo"
SAIDA = PILOTO / "onboarding_50_rotulos_grupo.csv"
TEXTO = ["onboarding_id", "respondido_em", "objetivo_texto", "como_conheceu", "dias_por_semana"]
ROTULOS = ["manual_objetivo_categoria", "manual_tem_evento_com_prazo", "manual_data_evento",
           "manual_tipo_evento", "manual_dias_por_semana_num", "manual_canal_conheceu"]
N_PARTES = 4


def dividir():
    base = pd.read_csv(PILOTO / "onboarding_50_visto_pelo_rotulador.csv", dtype=str)[TEXTO]
    ordem = np.random.RandomState(42).permutation(len(base))
    PASTA.mkdir(exist_ok=True)
    for i, idx in enumerate(np.array_split(ordem, N_PARTES), start=1):
        parte = base.iloc[idx].copy()
        for c in ROTULOS + ["rotulador", "nota"]:
            parte[c] = ""
        parte.to_csv(PASTA / f"parte_{i}.csv", index=False, encoding="utf-8")
        print(f"parte_{i}.csv: {len(parte)} respostas")


def _erros(df):
    """Confere cada valor contra o esquema de extracao.py. Devolve lista de (onboarding_id, coluna, valor)."""
    validos = {
        "manual_objetivo_categoria": set(ex.CATEGORIAS),
        "manual_tipo_evento": set(ex.TIPOS_EVENTO) | {""},
        "manual_canal_conheceu": set(ex.CANAIS),
        "manual_tem_evento_com_prazo": {"true", "false"},
        "manual_dias_por_semana_num": {str(i) for i in range(8)} | {""},
    }
    erros = []
    for _, r in df.iterrows():
        for c, ok in validos.items():
            v = (r[c] or "").strip().lower()
            if v not in ok:
                erros.append((r["onboarding_id"], c, r[c]))
        d = (r["manual_data_evento"] or "").strip()
        if d and pd.isna(pd.to_datetime(d, format="%Y-%m-%d", errors="coerce")):
            erros.append((r["onboarding_id"], "manual_data_evento", d))
        if not (r["rotulador"] or "").strip():
            erros.append((r["onboarding_id"], "rotulador", ""))
    return erros


def juntar():
    partes = sorted(PASTA.glob("parte_*.csv"))
    df = pd.concat([pd.read_csv(p, dtype=str, keep_default_na=False) for p in partes], ignore_index=True)
    erros = _erros(df)
    if erros:
        print(f"{len(erros)} valores para corrigir antes de juntar:")
        for e in erros:
            print("  ", e)
        sys.exit(1)
    out = df[["onboarding_id"] + ROTULOS].copy()
    out["manual_tem_evento_com_prazo"] = out["manual_tem_evento_com_prazo"].str.lower()
    out["nota_anotador"] = df["rotulador"].str.strip() + ": " + df["nota"].str.strip()
    out.to_csv(SAIDA, index=False, encoding="utf-8")
    print(f"ok: {len(out)} respostas em {SAIDA.name}")
    print(df["rotulador"].str.strip().value_counts().to_string())


if __name__ == "__main__":
    {"dividir": dividir, "juntar": juntar}[sys.argv[1]]()
