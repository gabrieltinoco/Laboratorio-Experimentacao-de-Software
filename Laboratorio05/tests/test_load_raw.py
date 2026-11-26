import json

import pandas as pd

from analysis.lab05.load import RESULT_COLUMNS, load_raw, normalize_results, parse_block_id

CFG = {
    "seed": 20262,
    "engines": {"sqlite": {"kind": "sqlite"}, "duckdb_t1": {"kind": "duckdb", "threads": 1},
                "duckdb_t4": {"kind": "duckdb", "threads": 4}},
    "scale_factors": [0.1, 1],
    "workloads": {"olap": {"queries": ["q01"]}, "oltp": {"ops": ["insert"], "n_ops": 10}},
    "repetitions": {"pilot": 3, "full": 10},
}


def _item(item, ms, h="", timeout=False, error=""):
    return {"item": item, "elapsed_ms": ms, "ops_sec": float("nan"), "p99_ms": float("nan"),
            "rows_returned": 1, "result_hash": h, "timeout": timeout, "error": error}


def _write(dir_, block, items, complete=True):
    (dir_ / f"{block}.json").write_text(json.dumps(
        {"block": block, "env": {"engine_version": "x"}, "items": items, "complete": complete,
         "peak_rss_mb": 50.0}), encoding="utf-8")


def test_parse_block_id():
    assert parse_block_id("pilot-duckdb_t4-sf0.1-olap-r01") == {
        "phase": "pilot", "engine": "duckdb_t4", "sf": 0.1, "workload": "olap", "round": 1}


def test_load_raw_builds_contract_columns_and_validity(tmp_path):
    raw = tmp_path / "pilot"
    raw.mkdir()
    _write(raw, "pilot-duckdb_t4-sf0.1-olap-r01", [_item("q01", 10, "aaa")])
    _write(raw, "pilot-sqlite-sf0.1-olap-r01", [_item("q01", 100, "bbb")])          # hash diverge
    # o runner real preenche `error` com a mensagem da interrupção junto com timeout=True
    _write(raw, "pilot-sqlite-sf0.1-olap-r02", [_item("q01", 120000, "", timeout=True, error="interrupted")])
    _write(raw, "pilot-sqlite-sf0.1-olap-r03", [_item("q01", 90, "aaa")], complete=False)
    df = load_raw(raw, CFG)
    assert list(df.columns[: len(RESULT_COLUMNS)]) == RESULT_COLUMNS
    assert len(df) == 3                       # bloco incompleto ignorado
    by_block = df.set_index("block_id")["valid"]
    assert by_block["pilot-duckdb_t4-sf0.1-olap-r01"]
    assert not by_block["pilot-sqlite-sf0.1-olap-r01"]
    assert by_block["pilot-sqlite-sf0.1-olap-r02"]   # timeout é válido (censurado)
    assert df["order"].notna().all()
    assert (df["peak_rss_mb"] == 50.0).all()


def test_normalize_minimal_csv():
    df = pd.DataFrame([{"block_id": "full-sqlite-sf1-oltp-r10", "item": "insert", "elapsed_ms": 5.0,
                        "ops_sec": 400.0, "p99_ms": 0.1, "result_hash": None, "timeout": False, "error": None}])
    out = normalize_results(df, CFG)
    row = out.iloc[0]
    assert row["engine"] == "sqlite" and row["sf"] == 1.0 and row["round"] == 10
    assert row["run_id"] == "full-sqlite-sf1-oltp-r10-insert"
    assert row["valid"]
