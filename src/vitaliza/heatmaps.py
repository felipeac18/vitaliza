"""Mapas de calor das rotas (objetivo 5, "pixels"): features simples por assinante, contando pixels por cor.

Dicionário de dados, seção 14 (heatmaps_90d/): uma imagem PNG 192×192 por assinante e data, nas pastas 2026-07-31/ e
2026-09-30/; cada imagem é o mapa da pessoa **nos 90 dias até a data da pasta**. Só existe imagem para quem era assinante
pagante naquela data e treinou ao ar livre no período. O mapa de fundo é estilizado (não são ruas reais) e tem cores fixas:
verde = parque, azul = água, faixa cor de areia = praia, amarelo = avenida (mais o cinza da quadra e o branco da rua).
A rota é pintada por cima, do amarelo-claro ao laranja/vermelho: quanto mais vezes a pessoa passou, mais forte a cor.

Regra de corte (sem olhar o futuro): a pasta de 31/07 só é usada com o corte de 01/08 (00:00 BRT) e a de 30/09 só com o
corte de 01/10. `features_em(corte)` recusa qualquer outro corte.

Features por pessoa (todas 0 quando não há imagem; `hm_tem` = 0):
- hm_tem: 1 = tem mapa (treinou ao ar livre nos 90 dias e era pagante na data);
- hm_pct_px: % dos pixels da imagem pintados pela rota (área percorrida);
- hm_intensidade_total: soma da intensidade da cor da rota (área × força; proxy de volume ao ar livre);
- hm_intensidade_media: intensidade média dos pixels de rota (proxy de repetição do mesmo trajeto);
- hm_pct_celulas: % das 144 células (grade 12×12 de 16 px) com alguma rota (abrangência);
- hm_concentracao: índice de Herfindahl da intensidade entre células (1 = tudo numa célula; perto de 0 = espalhado);
- hm_dispersao: raio de giração da intensidade, em fração do lado da imagem (quão longe a rota vai do seu centro);
- hm_pct_parque, hm_pct_agua_praia, hm_pct_avenida: parcela dos pixels de rota sobre parque, água/praia e avenida
  (o fundo sob a rota é o fundo mais próximo, por transformada de distância). É o "onde" que o dicionário sugere.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import io

PASTA_ZIP = io.DATA / "heatmaps"
CACHE = io.REPO / "outputs" / "cache"
DIR = CACHE / "heatmaps"
# pasta -> único corte em que pode ser usada (corte = 00:00 BRT do dia seguinte ao retrato)
CORTE_DA_PASTA = {"2026-07-31": pd.Timestamp("2026-08-01"), "2026-09-30": pd.Timestamp("2026-10-01")}
PASTA_DO_CORTE = {v: k for k, v in CORTE_DA_PASTA.items()}
LADO, CEL = 192, 16

FUNDO = {"quadra": (236, 233, 226), "rua": (252, 252, 250), "parque": (197, 226, 175), "agua": (170, 207, 230),
         "avenida": (250, 236, 190), "praia": (240, 228, 196)}
_FUNDO_ARR = np.array(list(FUNDO.values()), dtype=np.int16)
_FUNDO_NOMES = list(FUNDO)

VARS = ["hm_tem", "hm_pct_px", "hm_intensidade_total", "hm_intensidade_media", "hm_pct_celulas", "hm_concentracao",
        "hm_dispersao", "hm_pct_parque", "hm_pct_agua_praia", "hm_pct_avenida"]
DESCRICAO = {
    "hm_tem": ("1 = tem mapa de calor (treinou ao ar livre nos 90 dias até o retrato e era pagante)", "0/1"),
    "hm_pct_px": ("% dos pixels do mapa pintados pela rota", "proporção 0–1"),
    "hm_intensidade_total": ("Soma da intensidade da cor da rota (área × força)", "pixels-equivalentes"),
    "hm_intensidade_media": ("Intensidade média da cor nos pixels de rota (repetição do trajeto)", "0–1"),
    "hm_pct_celulas": ("% das células 16×16 px com alguma rota (abrangência)", "proporção 0–1"),
    "hm_concentracao": ("Herfindahl da intensidade entre células (1 = tudo num ponto)", "0–1"),
    "hm_dispersao": ("Raio de giração da rota, em fração do lado da imagem", "0–1"),
    "hm_pct_parque": ("Parcela da rota sobre parque", "proporção 0–1"),
    "hm_pct_agua_praia": ("Parcela da rota sobre água ou praia", "proporção 0–1"),
    "hm_pct_avenida": ("Parcela da rota sobre avenida", "proporção 0–1"),
}


# ----------------------------------------------------------------------------------------------- extração
def extrair(data: str) -> Path:
    """Extrai heatmaps_<data>.zip em outputs/cache/heatmaps/<data>/ (diretório novo e vazio; ignora __MACOSX;
    só aceita <data>/u_<hex>.png, sem caminhos fora da pasta)."""
    out = DIR / data
    if out.exists() and any(out.iterdir()):
        return out
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(PASTA_ZIP / f"heatmaps_{data}.zip") as z:
        for i in z.infolist():
            if i.is_dir() or i.filename.startswith("__MACOSX/"):
                continue
            m = re.fullmatch(rf"{re.escape(data)}/(u_[0-9a-f]+)\.png", i.filename)
            if not m:
                raise ValueError(f"arquivo inesperado no zip: {i.filename}")
            (out / f"{m.group(1)}.png").write_bytes(z.read(i))
    return out


# ----------------------------------------------------------------------------------------------- uma imagem
def features_imagem(rgb: np.ndarray) -> dict:
    """Features de uma imagem RGB (H×W×3, uint8)."""
    from scipy import ndimage
    a = rgb.astype(np.int16)
    igual = (a[:, :, None, :] == _FUNDO_ARR[None, None]).all(-1)  # H×W×6
    fundo = igual.any(-1)
    rota = ~fundo
    n = int(rota.sum())
    out = {v: 0.0 for v in VARS}
    out["hm_tem"] = 1.0
    if n == 0:
        return out
    # fundo sob cada pixel de rota = fundo mais próximo (transformada de distância)
    _, (iy, ix) = ndimage.distance_transform_edt(rota, return_indices=True)
    cls = igual.argmax(-1)[iy, ix]
    cor_fundo = _FUNDO_ARR[cls]
    inten = np.sqrt(((a - cor_fundo).astype(float) ** 2).sum(-1)) / (255 * np.sqrt(3))
    inten = np.where(rota, inten, 0.0)
    tot = float(inten.sum())
    out["hm_pct_px"] = n / rota.size
    out["hm_intensidade_total"] = tot
    out["hm_intensidade_media"] = tot / n
    k = LADO // CEL
    cel = inten.reshape(k, CEL, k, CEL).sum(axis=(1, 3))
    out["hm_pct_celulas"] = float((rota.reshape(k, CEL, k, CEL).any(axis=(1, 3))).mean())
    s = cel / tot
    out["hm_concentracao"] = float((s ** 2).sum())
    yy, xx = np.nonzero(rota)
    w = inten[yy, xx]
    cy, cx = np.average(yy, weights=w), np.average(xx, weights=w)
    out["hm_dispersao"] = float(np.sqrt(np.average((yy - cy) ** 2 + (xx - cx) ** 2, weights=w)) / LADO)
    c = cls[yy, xx]
    nomes = np.array(_FUNDO_NOMES)[c]
    out["hm_pct_parque"] = float((nomes == "parque").mean())
    out["hm_pct_agua_praia"] = float(np.isin(nomes, ["agua", "praia"]).mean())
    out["hm_pct_avenida"] = float((nomes == "avenida").mean())
    return out


# ----------------------------------------------------------------------------------------------- uma pasta
def features_pasta(data: str, usar_cache: bool = True) -> pd.DataFrame:
    """Uma linha por imagem da pasta (user_id + VARS). Cache em outputs/cache/heatmaps_<data>.parquet."""
    from PIL import Image
    cache = CACHE / f"heatmaps_{data}.parquet"
    if usar_cache and cache.exists():
        return pd.read_parquet(cache)
    pasta = extrair(data)
    linhas = []
    for p in sorted(pasta.glob("u_*.png")):
        with Image.open(p) as im:
            rgb = np.asarray(im.convert("RGB"))
        if rgb.shape[:2] != (LADO, LADO):
            raise ValueError(f"tamanho inesperado {rgb.shape} em {p.name}")
        linhas.append({"user_id": p.stem, **features_imagem(rgb)})
    df = pd.DataFrame(linhas, columns=["user_id"] + VARS)
    df.to_parquet(cache, index=False)
    return df


def features_0731(usar_cache: bool = True) -> pd.DataFrame:
    """Retrato de 31/07 (90 dias até 31/07): só para o corte de 01/08."""
    return features_pasta("2026-07-31", usar_cache)


def features_0930(usar_cache: bool = True) -> pd.DataFrame:
    """Retrato de 30/09 (90 dias até 30/09): só para o corte de 01/10."""
    return features_pasta("2026-09-30", usar_cache)


def features_em(corte, ids=None) -> pd.DataFrame:
    """Features de heatmap no corte (só 01/08 e 01/10). Com `ids`, uma linha por id (sem imagem = zeros, hm_tem = 0)."""
    corte = pd.Timestamp(corte)
    if corte not in PASTA_DO_CORTE:
        raise ValueError(f"não há retrato de heatmap para o corte {corte.date()}: só {sorted(str(c.date()) for c in PASTA_DO_CORTE)}")
    f = features_0731() if corte == pd.Timestamp("2026-08-01") else features_0930()
    if ids is None:
        return f
    idx = pd.Index(pd.unique(pd.Series(list(ids))), name="user_id")
    return f.set_index("user_id").reindex(idx).fillna(0.0).reset_index()
