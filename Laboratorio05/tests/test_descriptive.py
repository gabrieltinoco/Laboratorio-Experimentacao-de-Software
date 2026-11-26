import numpy as np
import pandas as pd
import pytest

from analysis.lab05.descriptive import describe_by_cell

COLUMNS = ["n", "n_timeout", "mean", "sd", "median", "q1", "q3", "iqr",
           "min", "max", "cv", "geomean"]


def _df(values, engine="sqlite", valid=None, timeout=None):
    n = len(values)
    return pd.DataFrame({
        "engine": [engine] * n,
        "sf": [0.1] * n,
        "workload": ["olap"] * n,
        "item": ["q01"] * n,
        "elapsed_ms": values,
        "valid": valid if valid is not None else [True] * n,
        "timeout": timeout if timeout is not None else [False] * n,
    })


def test_describe_columns():
    out = describe_by_cell(_df([1.0, 2.0, 4.0]), "elapsed_ms")
    for col in ["engine", "sf", "workload", "item", *COLUMNS]:
        assert col in out.columns
    assert len(out) == 1


def test_describe_ignores_invalid():
    out = describe_by_cell(_df([1.0, 2.0, 1000.0], valid=[True, True, False]), "elapsed_ms")
    row = out.iloc[0]
    assert row["n"] == 2
    assert row["max"] == 2.0


def test_describe_values():
    out = describe_by_cell(_df([1.0, 2.0, 4.0, 8.0, 16.0]), "elapsed_ms")
    row = out.iloc[0]
    assert row["median"] == pytest.approx(4.0)
    assert row["q1"] == pytest.approx(2.0)
    assert row["q3"] == pytest.approx(8.0)
    assert row["iqr"] == pytest.approx(6.0)
    assert row["geomean"] == pytest.approx(4.0)
    assert row["mean"] == pytest.approx(6.2)
    assert row["cv"] == pytest.approx(np.std([1, 2, 4, 8, 16], ddof=1) / 6.2)


def test_describe_counts_timeouts():
    out = describe_by_cell(_df([5.0, 120000.0, 120000.0], timeout=[False, True, True]), "elapsed_ms")
    row = out.iloc[0]
    assert row["n"] == 3          # timeout é válido (censurado), entra na conta
    assert row["n_timeout"] == 2
