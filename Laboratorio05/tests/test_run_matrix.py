import json
from pathlib import Path
import subprocess

import pandas as pd
import pytest

from analysis.lab05.validate import validate
from bench.datagen import generate
from bench.run_matrix import execute_block, pending, preflight
from bench.runner import run_block
from bench.schedule import Block


def _small_config():
    return {
        "seed": 20262,
        "engines": {"sqlite": {"kind": "sqlite"}},
        "limits": {"cpus": 4, "mem_gb": 8},
        "scale_factors": [0.1],
        "workloads": {"olap": {"queries": ["q01"]}, "oltp": {"ops": ["insert"], "n_ops": 2}},
        "repetitions": {"pilot": 3, "full": 3},
    }


def test_preflight_rejects_small_host():
    with pytest.raises(SystemExit, match="CPUs"):
        preflight({"limits": {"cpus": 4, "mem_gb": 8}}, cpu_count=2, mem_gb=32, free_disk_gb=20)


def test_execute_block_invokes_docker(monkeypatch, tmp_path):
    block = Block("pilot-sqlite-sf0.1-olap-r01", "pilot", 0, "sqlite", 0.1, "olap", 1)
    expected = {"block": block.block_id, "complete": True, "items": []}
    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(expected), stderr="")

    monkeypatch.setattr("bench.run_matrix.subprocess.run", fake_run)
    output = execute_block(block, _small_config(), tmp_path)
    assert json.loads(output.read_text(encoding="utf-8")) == expected
    assert commands[0][0:2] == ["docker", "run"]
    assert "--network" in commands[0]
    assert "lab05-benchmark:pilot-v2" in commands[0]
    assert any(argument.endswith(":/app/data/db:ro") for argument in commands[0])


def test_validate_flags_missing_repetitions():
    cfg = _small_config()
    rows = []
    for round_number in (1, 2):
        block = f"pilot-sqlite-sf0.1-oltp-r{round_number:02d}"
        rows.append({
            "run_id": f"{block}-insert",
            "block_id": block,
            "phase": "pilot",
            "engine": "sqlite",
            "sf": 0.1,
            "workload": "oltp",
            "item": "insert",
            "round": round_number,
            "timeout": False,
            "error": "",
            "valid": True,
            "result_hash": "",
        })
    messages = validate(pd.DataFrame(rows), cfg, "pilot")
    assert any("blocos ausentes" in message for message in messages)


def test_pending_only_returns_missing_or_incomplete_blocks(tmp_path):
    blocks = [
        Block("pilot-sqlite-sf0.1-olap-r01", "pilot", 0, "sqlite", 0.1, "olap", 1),
        Block("pilot-sqlite-sf0.1-olap-r02", "pilot", 1, "sqlite", 0.1, "olap", 2),
    ]
    (tmp_path / f"{blocks[0].block_id}.json").write_text('{"complete": true}', encoding="utf-8")
    (tmp_path / f"{blocks[1].block_id}.json").write_text('{"complete": false}', encoding="utf-8")
    assert pending(blocks, tmp_path) == [blocks[1]]


def test_timeout_marks_item(monkeypatch, tmp_path):
    database_dir = tmp_path / "data" / "db"
    generate(0.01, database_dir)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "bench.runner.load_query",
        lambda *_: (
            "WITH RECURSIVE n(x) AS (SELECT 0 UNION ALL "
            "SELECT x + 1 FROM n WHERE x < 1000000000) SELECT sum(x) FROM n"
        ),
    )
    cfg = {
        "engines": {"sqlite": {"kind": "sqlite"}},
        "duckdb_settings": {"memory_limit": "4GB"},
        "workloads": {"olap": {"queries": ["q01"]}, "oltp": {"ops": ["insert"], "n_ops": 2}},
        "timeout_ms": 50,
        "seed": 20262,
    }
    block = Block("pilot-sqlite-sf0.01-olap-r01", "pilot", 0, "sqlite", 0.01, "olap", 1)
    result = run_block(block, cfg)
    assert result["items"][0]["timeout"]
    assert result["items"][0]["elapsed_ms"] == 50
    assert result["items"][0]["error"] == ""
