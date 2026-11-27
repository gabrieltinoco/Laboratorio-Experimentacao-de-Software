import warnings

import pandas as pd

from analysis.lab05.validate import validate
from analysis.lab05.power import simulate_power


def test_validate_flags_error():
    df = pd.DataFrame([{"error": "failed"}])
    assert any("erro" in item.lower() for item in validate(df, {}, "pilot"))


def test_validate_flags_hash_mismatch():
    df = pd.DataFrame([{"valid": False, "error": ""}])
    assert any("inválido" in item.lower() for item in validate(df, {}, "pilot"))


def test_validate_counts_timeouts():
    df = pd.DataFrame([{"timeout": True, "error": ""}])
    assert any("timeout" in item.lower() for item in validate(df, {}, "pilot"))


def test_validate_skips_trend_test_for_constant_elapsed_times():
    df = pd.DataFrame({
        "phase": ["pilot"] * 3,
        "engine": ["sqlite"] * 3,
        "sf": [1.0] * 3,
        "workload": ["olap"] * 3,
        "item": ["q01"] * 3,
        "order": [1, 2, 3],
        "elapsed_ms": [10.0] * 3,
        "timeout": [False] * 3,
        "error": [None] * 3,
    })
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        validate(df, {}, "pilot")
    assert not caught


def test_power_identical_near_alpha():
    import numpy as np
    power = simulate_power(np.ones(10), np.ones(10), 10, n_sim=1000)
    assert 0.0 <= power <= 0.09


def test_power_shifted_high():
    import numpy as np
    power = simulate_power(np.zeros(20), np.arange(20) + 10, 10, n_sim=1000)
    assert power > 0.95
