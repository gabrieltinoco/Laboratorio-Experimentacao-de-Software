"""Estatística descritiva por célula (A-2.1).

Todas as métricas medidas (elapsed_ms, ops_sec, p99_ms, peak_rss_mb) estão em
escala de razão, então média, desvio, CV e média geométrica são permitidos.
Mediana e IQR são as medidas principais porque os tempos são assimétricos.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

STAT_COLUMNS = ["n", "n_timeout", "mean", "sd", "median", "q1", "q3", "iqr",
                "min", "max", "cv", "geomean"]


def valid_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Linhas com `valid == True` (sem a coluna, assume todas válidas)."""
    if "valid" not in df.columns:
        return df
    return df[df["valid"].astype(bool)]


def _stats(values: np.ndarray, timeouts: np.ndarray) -> dict:
    n = len(values)
    if n == 0:
        return {c: (0 if c in ("n", "n_timeout") else np.nan) for c in STAT_COLUMNS}
    mean = float(np.mean(values))
    sd = float(np.std(values, ddof=1)) if n > 1 else np.nan
    q1, median, q3 = (float(v) for v in np.percentile(values, [25, 50, 75]))
    positive = values[values > 0]
    geomean = float(np.exp(np.mean(np.log(positive)))) if len(positive) == n else np.nan
    return {
        "n": n,
        "n_timeout": int(timeouts.sum()),
        "mean": mean,
        "sd": sd,
        "median": median,
        "q1": q1,
        "q3": q3,
        "iqr": q3 - q1,
        "min": float(np.min(values)),
        "max": float(np.max(values)),
        "cv": sd / mean if mean else np.nan,
        "geomean": geomean,
    }


def describe_by_cell(df: pd.DataFrame, metric: str,
                     by: tuple[str, ...] = ("engine", "sf", "workload", "item")) -> pd.DataFrame:
    """Uma linha por célula `by` com n, n_timeout, média, sd, mediana, quartis, IQR,
    mín, máx, CV e média geométrica de `metric`. Usa só as linhas válidas e
    ignora valores ausentes da métrica (ex.: ops_sec em OLAP)."""
    by = list(by)
    data = valid_rows(df)
    data = data[data[metric].notna()] if metric in data.columns else data.iloc[0:0]
    if data.empty:
        return pd.DataFrame(columns=by + STAT_COLUMNS)
    timeout = data["timeout"].astype(bool) if "timeout" in data.columns else pd.Series(False, index=data.index)
    rows = []
    for key, grp in data.groupby(by, sort=True):
        key = key if isinstance(key, tuple) else (key,)
        stats = _stats(grp[metric].to_numpy(dtype=float), timeout.loc[grp.index].to_numpy())
        rows.append({**dict(zip(by, key)), **stats})
    return pd.DataFrame(rows, columns=by + STAT_COLUMNS)
