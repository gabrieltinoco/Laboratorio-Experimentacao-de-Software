import numpy as np
import pandas as pd
import pytest

from analysis.lab05.stats_tests import (
    across_items,
    bootstrap_ci,
    cliffs_delta,
    compare_pair,
    holm,
    magnitude,
)


def _cell(a_values, b_values, a="sqlite", b="duckdb_t4", item="q01", sf=0.1,
          timeout_a=None, metric="elapsed_ms"):
    rows = []
    for i, v in enumerate(a_values):
        rows.append({"engine": a, "sf": sf, "workload": "olap", "item": item, metric: v,
                     "valid": True, "timeout": bool(timeout_a[i]) if timeout_a else False})
    for v in b_values:
        rows.append({"engine": b, "sf": sf, "workload": "olap", "item": item, metric: v,
                     "valid": True, "timeout": False})
    return pd.DataFrame(rows)


def test_cliffs_delta_extremes():
    assert cliffs_delta([10, 11, 12], [1, 2, 3]) == 1.0
    assert cliffs_delta([1, 2, 3], [10, 11, 12]) == -1.0
    assert cliffs_delta([1, 2, 3], [1, 2, 3]) == 0.0


def test_magnitude_thresholds():
    assert magnitude(0.1) == "desprezível"
    assert magnitude(-0.2) == "pequeno"
    assert magnitude(0.4) == "médio"
    assert magnitude(-0.5) == "grande"


def test_holm_known_values():
    np.testing.assert_allclose(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])


def test_holm_keeps_nan():
    out = holm([0.01, np.nan, 0.04])
    assert np.isnan(out[1])
    np.testing.assert_allclose(out[[0, 2]], [0.02, 0.04])


def test_bootstrap_ci_contains_point_estimate():
    rng = np.random.default_rng(1)
    x = rng.lognormal(np.log(100), 0.1, 20)
    y = rng.lognormal(np.log(10), 0.1, 20)
    lo, hi = bootstrap_ci(x, y)
    point = np.median(x) / np.median(y)
    assert lo <= point <= hi
    assert 5 < lo < hi < 20


def test_compare_picks_welch_log_for_lognormal():
    rng = np.random.default_rng(7)
    df = _cell(rng.lognormal(np.log(100), 0.2, 30), rng.lognormal(np.log(50), 0.2, 30))
    out = compare_pair(df, "elapsed_ms", "sqlite", "duckdb_t4")
    assert out.iloc[0]["test"] == "welch-log"
    assert out.iloc[0]["reject_h0"]


def test_compare_picks_mw_for_bimodal():
    rng = np.random.default_rng(3)
    bimodal = np.concatenate([rng.normal(10, 0.3, 15), rng.normal(1000, 5, 15)])
    df = _cell(bimodal, rng.lognormal(np.log(50), 0.2, 30))
    out = compare_pair(df, "elapsed_ms", "sqlite", "duckdb_t4")
    assert out.iloc[0]["test"] == "mann-whitney"


def test_speedup_direction():
    rng = np.random.default_rng(11)
    df = _cell(rng.lognormal(np.log(1000), 0.05, 10), rng.lognormal(np.log(100), 0.05, 10))
    row = compare_pair(df, "elapsed_ms", "sqlite", "duckdb_t4").iloc[0]
    assert row["speedup"] == pytest.approx(10, rel=0.15)
    assert row["cliffs_delta"] == 1.0
    assert row["magnitude"] == "grande"
    assert row["comparison"] == "sqlite_vs_duckdb_t4"
    assert row["ci_low"] <= row["speedup"] <= row["ci_high"]


def test_compare_with_censored():
    a = [120000.0, 120000.0, 120000.0, 110000.0]
    df = _cell(a, [500.0, 520.0, 510.0, 505.0], timeout_a=[1, 1, 1, 0])
    row = compare_pair(df, "elapsed_ms", "sqlite", "duckdb_t4", timeout_ms=120000).iloc[0]
    assert row["n_timeout_a"] == 3
    assert row["n_timeout_b"] == 0
    assert row["test"] in {"welch-log", "mann-whitney"}
    assert row["speedup"] == pytest.approx(120000 / 507.5)


def test_censored_rows_clipped_to_timeout():
    # o runner marca timeout com elapsed >= 0,8·timeout; a análise usa exatamente o limite
    df = _cell([97000.0, 130000.0, 100000.0], [10.0, 11.0, 12.0], timeout_a=[1, 1, 1])
    row = compare_pair(df, "elapsed_ms", "sqlite", "duckdb_t4", timeout_ms=120000).iloc[0]
    assert row["median_a"] == 120000.0


def test_compare_handles_zero_variance():
    df = _cell([5.0, 5.0, 5.0], [1.0, 1.0, 1.0])
    row = compare_pair(df, "elapsed_ms", "sqlite", "duckdb_t4").iloc[0]
    assert row["test"] == "insuficiente"
    assert np.isnan(row["p"])
    assert not row["reject_h0"]
    small = _cell([5.0, 6.0], [1.0, 2.0])
    assert compare_pair(small, "elapsed_ms", "sqlite", "duckdb_t4").iloc[0]["test"] == "insuficiente"


def test_compare_holm_by_sf():
    rng = np.random.default_rng(5)
    frames = []
    for sf in (0.1, 1):
        for item in ("q01", "q02"):
            frames.append(_cell(rng.lognormal(5, 0.2, 10), rng.lognormal(3, 0.2, 10), item=item, sf=sf))
    out = compare_pair(pd.concat(frames), "elapsed_ms", "sqlite", "duckdb_t4")
    assert len(out) == 4
    for _, grp in out.groupby("sf"):
        np.testing.assert_allclose(grp["p_holm"].to_numpy(), holm(grp["p"].to_numpy()))


def test_compare_ignores_invalid_rows():
    df = _cell([100.0, 110.0, 105.0, 1e9], [10.0, 11.0, 12.0, 13.0])
    df.loc[3, "valid"] = False
    row = compare_pair(df, "elapsed_ms", "sqlite", "duckdb_t4").iloc[0]
    assert row["n_a"] == 3


def test_across_items_geomean():
    frames = [
        _cell([20.0, 20.0, 20.0], [10.0, 10.0, 10.0], item="q01"),  # speedup 2
        _cell([80.0, 80.0, 80.0], [10.0, 10.0, 10.0], item="q02"),  # speedup 8
    ]
    res = across_items(pd.concat(frames), "sqlite", "duckdb_t4", sf=0.1)
    assert res["n_items"] == 2
    assert res["geomean_speedup"] == pytest.approx(4.0)
    assert res["wins_b"] == 2
    assert res["ci_low"] <= 4.0 <= res["ci_high"]


def test_across_items_wilcoxon_detects_consistent_speedup():
    rng = np.random.default_rng(2)
    frames = [
        _cell(rng.lognormal(np.log(100 * (i + 1)), 0.1, 3), rng.lognormal(np.log(10 * (i + 1)), 0.1, 3),
              item=f"q{i + 1:02d}")
        for i in range(22)
    ]
    res = across_items(pd.concat(frames), "sqlite", "duckdb_t4", sf=0.1)
    assert res["n_items"] == 22
    assert res["wilcoxon_p"] < 0.001
    assert res["geomean_speedup"] == pytest.approx(10, rel=0.15)


def test_across_items_empty():
    res = across_items(_cell([1.0], [1.0]).iloc[0:0], "sqlite", "duckdb_t4", sf=0.1)
    assert res["n_items"] == 0
    assert np.isnan(res["geomean_speedup"])
