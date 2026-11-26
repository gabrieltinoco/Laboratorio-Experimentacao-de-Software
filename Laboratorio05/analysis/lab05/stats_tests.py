"""Testes de hipótese, tamanho de efeito e speedup (A-2.2).

Plano estatístico fixo (docs/04-plano-coleta-analise.md, § 6):
- por célula (sf × item): Shapiro-Wilk em log; Welch em log se ambos normais,
  senão Mann-Whitney bilateral; Holm por família e sf; Cliff's δ; speedup =
  mediana(a)/mediana(b) com IC 95% por bootstrap;
- entre consultas: média geométrica do speedup (bootstrap sobre os itens) e
  Wilcoxon signed-rank pareado em log(speedup_i).

Convenção de sinal: δ > 0 significa a > b. Para tempo (elapsed_ms, p99_ms),
speedup > 1 significa que b é mais rápido. Para vazão (ops_sec), speedup > 1
significa que a tem mais vazão.
"""
from __future__ import annotations

from typing import Callable, Literal, Sequence

import numpy as np
import pandas as pd
from scipy import stats

from analysis.lab05.descriptive import valid_rows

ALPHA = 0.05
SEED = 20262
N_BOOT = 5000

COMPARE_COLUMNS = [
    "comparison", "n_a", "n_b", "n_timeout_a", "n_timeout_b", "shapiro_p_a", "shapiro_p_b",
    "test", "stat", "p", "p_holm", "reject_h0", "cliffs_delta", "magnitude",
    "median_a", "median_b", "speedup", "ci_low", "ci_high",
]


# --------------------------------------------------------------------------- efeito
def cliffs_delta(x, y) -> float:
    """δ de Cliff em [-1, 1]: P(x > y) − P(x < y)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) == 0 or len(y) == 0:
        return np.nan
    diff = x[:, None] - y[None, :]
    return float((np.sign(diff)).sum() / diff.size)


def magnitude(d: float) -> Literal["desprezível", "pequeno", "médio", "grande"]:
    """Limiares de Romano et al. (2006): 0,147 / 0,33 / 0,474."""
    a = abs(d)
    if a < 0.147:
        return "desprezível"
    if a < 0.33:
        return "pequeno"
    if a < 0.474:
        return "médio"
    return "grande"


def _median_ratio(a, b):
    return np.median(a) / np.median(b)


def bootstrap_ci(x, y, stat: Callable = _median_ratio, n_boot: int = N_BOOT,
                 seed: int = SEED) -> tuple[float, float]:
    """IC 95% percentil, reamostrando x e y de forma independente."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) == 0 or len(y) == 0:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    bx = rng.choice(x, size=(n_boot, len(x)), replace=True)
    by = rng.choice(y, size=(n_boot, len(y)), replace=True)
    if stat is _median_ratio:  # caminho vetorizado (o caso comum)
        values = np.median(bx, axis=1) / np.median(by, axis=1)
    else:
        values = np.array([stat(bx[i], by[i]) for i in range(n_boot)])
    lo, hi = np.nanpercentile(values, [2.5, 97.5])
    return (float(lo), float(hi))


# ------------------------------------------------------------------- múltiplas
def holm(pvals: Sequence[float]) -> np.ndarray:
    """Correção de Holm-Bonferroni (step-down). NaN é ignorado e preservado."""
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    mask = ~np.isnan(p)
    m = int(mask.sum())
    if m == 0:
        return out
    idx = np.where(mask)[0]
    order = idx[np.argsort(p[idx], kind="stable")]
    adjusted = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adjusted[rank] = min(1.0, running)
    out[order] = adjusted
    return out


# ------------------------------------------------------------------- por célula
def _shapiro_log(values: np.ndarray) -> float:
    if len(values) < 3 or np.any(values <= 0):
        return np.nan
    logv = np.log(values)
    if np.ptp(logv) == 0:
        return np.nan
    return float(stats.shapiro(logv).pvalue)


def _test(x: np.ndarray, y: np.ndarray) -> tuple[str, float, float, float, float]:
    """Devolve (teste, estatística, p, shapiro_p_x, shapiro_p_y)."""
    sx, sy = _shapiro_log(x), _shapiro_log(y)
    if len(x) < 3 or len(y) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return ("insuficiente", np.nan, np.nan, sx, sy)
    if sx >= ALPHA and sy >= ALPHA:
        res = stats.ttest_ind(np.log(x), np.log(y), equal_var=False)
        return ("welch-log", float(res.statistic), float(res.pvalue), sx, sy)
    res = stats.mannwhitneyu(x, y, alternative="two-sided")
    return ("mann-whitney", float(res.statistic), float(res.pvalue), sx, sy)


def _values(df: pd.DataFrame, metric: str, timeout_ms: float | None) -> tuple[np.ndarray, int]:
    timeout = df["timeout"].astype(bool) if "timeout" in df.columns else pd.Series(False, index=df.index)
    values = df[metric].astype(float).copy()
    if timeout_ms is not None and metric == "elapsed_ms":
        # dado censurado: o tempo real é >= limite; usa o limite (conservador)
        values[timeout] = float(timeout_ms)
    keep = values.notna()
    return values[keep].to_numpy(), int(timeout[keep].sum())


def compare_pair(df: pd.DataFrame, metric: str, a: str, b: str,
                 cell_cols: tuple[str, ...] = ("sf", "item"),
                 timeout_ms: float | None = None) -> pd.DataFrame:
    """Compara os tratamentos `a` e `b` em cada célula. Holm é aplicado por `sf`."""
    cell_cols = list(cell_cols)
    data = valid_rows(df)
    data = data[data["engine"].isin([a, b])]
    rows = []
    for key, grp in data.groupby(cell_cols, sort=True):
        key = key if isinstance(key, tuple) else (key,)
        x, tx = _values(grp[grp["engine"] == a], metric, timeout_ms)
        y, ty = _values(grp[grp["engine"] == b], metric, timeout_ms)
        if len(x) == 0 or len(y) == 0:
            continue
        test, stat, p, sx, sy = _test(x, y)
        med_a, med_b = float(np.median(x)), float(np.median(y))
        d = cliffs_delta(x, y)
        ci = bootstrap_ci(x, y) if len(x) >= 2 and len(y) >= 2 else (np.nan, np.nan)
        rows.append({
            **dict(zip(cell_cols, key)),
            "comparison": f"{a}_vs_{b}",
            "n_a": len(x), "n_b": len(y), "n_timeout_a": tx, "n_timeout_b": ty,
            "shapiro_p_a": sx, "shapiro_p_b": sy,
            "test": test, "stat": stat, "p": p, "p_holm": np.nan, "reject_h0": False,
            "cliffs_delta": d, "magnitude": magnitude(d),
            "median_a": med_a, "median_b": med_b,
            "speedup": med_a / med_b if med_b else np.nan,
            "ci_low": ci[0], "ci_high": ci[1],
        })
    out = pd.DataFrame(rows, columns=cell_cols + COMPARE_COLUMNS)
    if out.empty:
        return out
    family = "sf" if "sf" in out.columns else None
    groups = out.groupby(family).groups.values() if family else [out.index]
    for idx in groups:
        out.loc[idx, "p_holm"] = holm(out.loc[idx, "p"].to_numpy(dtype=float))
    out["reject_h0"] = (out["p_holm"] < ALPHA).fillna(False).astype(bool)
    return out


# --------------------------------------------------------------- entre consultas
def item_speedups(df: pd.DataFrame, a: str, b: str, sf: float, workload: str = "olap",
                  metric: str = "elapsed_ms", timeout_ms: float | None = None) -> pd.Series:
    """speedup_i = mediana_a(item) / mediana_b(item), só itens presentes nos dois."""
    data = valid_rows(df)
    data = data[(data["sf"] == sf) & (data["workload"] == workload) & data["engine"].isin([a, b])]
    if data.empty:
        return pd.Series(dtype=float)
    data = data.copy()
    if timeout_ms is not None and metric == "elapsed_ms" and "timeout" in data.columns:
        data.loc[data["timeout"].astype(bool), metric] = float(timeout_ms)
    med = data.groupby(["item", "engine"])[metric].median().unstack("engine")
    if a not in med.columns or b not in med.columns:
        return pd.Series(dtype=float)
    med = med[[a, b]].dropna()
    return (med[a] / med[b]).sort_index()


def across_items(df: pd.DataFrame, a: str, b: str, sf: float, workload: str = "olap",
                 metric: str = "elapsed_ms", timeout_ms: float | None = None,
                 n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Média geométrica do speedup entre itens, IC por bootstrap sobre os itens e
    Wilcoxon signed-rank em log(speedup_i) (H0: mediana de log speedup = 0)."""
    sp = item_speedups(df, a, b, sf, workload, metric, timeout_ms)
    sp = sp[sp > 0]
    res = {"comparison": f"{a}_vs_{b}", "sf": sf, "workload": workload, "n_items": int(len(sp)),
           "geomean_speedup": np.nan, "ci_low": np.nan, "ci_high": np.nan,
           "wilcoxon_stat": np.nan, "wilcoxon_p": np.nan, "wins_b": int((sp > 1).sum()),
           "speedups": sp.to_dict()}
    if len(sp) == 0:
        return res
    logs = np.log(sp.to_numpy())
    res["geomean_speedup"] = float(np.exp(logs.mean()))
    if len(logs) >= 2:
        rng = np.random.default_rng(seed)
        boots = rng.choice(logs, size=(n_boot, len(logs)), replace=True).mean(axis=1)
        lo, hi = np.percentile(boots, [2.5, 97.5])
        res["ci_low"], res["ci_high"] = float(np.exp(lo)), float(np.exp(hi))
    if len(logs) >= 2 and np.any(logs != 0):
        w = stats.wilcoxon(logs)
        res["wilcoxon_stat"], res["wilcoxon_p"] = float(w.statistic), float(w.pvalue)
    return res
