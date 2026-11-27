import numpy as np
from scipy.stats import mannwhitneyu


def simulate_power(x, y, n: int, n_sim: int = 2000, alpha: float = 0.05, seed: int = 20262) -> float:
    rng = np.random.default_rng(seed)
    x = np.asarray(x)
    y = np.asarray(y)
    significant = 0
    for _ in range(n_sim):
        sample_x = rng.choice(x, size=n, replace=True)
        sample_y = rng.choice(y, size=n, replace=True)
        pvalue = mannwhitneyu(sample_x, sample_y, alternative="two-sided").pvalue
        if pvalue < alpha:
            significant += 1
    return significant / n_sim


def simulate_power_for_cliffs_delta(
    x,
    y,
    n: int,
    delta: float = 0.33,
    n_sim: int = 2000,
    alpha: float = 0.05,
    seed: int = 20262,
) -> float:
    """Estimate Mann-Whitney power after calibrating the pilot distribution to |delta|."""
    pooled = np.concatenate((np.asarray(x, dtype=float), np.asarray(y, dtype=float)))
    pooled = pooled[np.isfinite(pooled)]
    if len(pooled) < 2:
        return 0.0
    if not 0 < delta < 1:
        raise ValueError("delta must be between 0 and 1")
    pairwise = pooled[:, None] - pooled[None, :]
    low, high = 0.0, max(float(np.ptp(pooled)) * 4, 1.0)
    for _ in range(60):
        shift = (low + high) / 2
        achieved = np.mean(pairwise + shift > 0) - np.mean(pairwise + shift < 0)
        if achieved < delta:
            low = shift
        else:
            high = shift
    shift = (low + high) / 2
    rng = np.random.default_rng(seed)
    significant = 0
    for _ in range(n_sim):
        control = rng.choice(pooled, size=n, replace=True)
        treatment = rng.choice(pooled, size=n, replace=True) + shift
        if mannwhitneyu(treatment, control, alternative="two-sided").pvalue < alpha:
            significant += 1
    return significant / n_sim
