"""Teste de fumaça do relatório: dados sintéticos completos e dados parciais (piloto)."""
import json

import numpy as np

from analysis.lab05.report import BEGIN, END, main

CFG = """
seed: 20262
engines:
  sqlite:    { kind: sqlite }
  duckdb_t1: { kind: duckdb, threads: 1 }
  duckdb_t4: { kind: duckdb, threads: 4 }
scale_factors: [0.1, 1]
workloads:
  olap: { queries: [q01, q02, q03, q04, q05, q06, q07, q08] }  # Wilcoxon exato precisa de n >= 6
  oltp: { ops: [point_select, insert, update], n_ops: 10 }
timeout_ms: 1000
censored_queries: []
repetitions: { pilot: 3, full: 4 }
reps_censored_full: 3
"""
FACTOR = {"sqlite": 20.0, "duckdb_t1": 2.0, "duckdb_t4": 1.0}


def _write_raw(root, phase, skip=lambda b: False):
    import yaml
    from bench.schedule import build_schedule, items_for
    cfg = yaml.safe_load(CFG)
    rng = np.random.default_rng(0)
    out = root / phase
    out.mkdir(parents=True)
    for b in build_schedule(cfg, phase):
        if skip(b):
            continue
        items = []
        for it in items_for(b, cfg):
            if b.workload == "olap":
                ms = float(rng.lognormal(np.log(10 * FACTOR[b.engine]), 0.1))
                to = b.engine == "sqlite" and it == "q03" and b.sf == 1
                items.append({"item": it, "elapsed_ms": 1000.0 if to else ms, "ops_sec": None, "p99_ms": None,
                              "rows_returned": 1, "result_hash": "h" + it, "timeout": to, "error": ""})
            else:
                ops = float(rng.lognormal(np.log(1000 / FACTOR[b.engine]), 0.1))
                items.append({"item": it, "elapsed_ms": 10 / ops * 1000, "ops_sec": ops, "p99_ms": 1000 / ops,
                              "rows_returned": 0, "result_hash": "", "timeout": False, "error": ""})
        (out / f"{b.block_id}.json").write_text(json.dumps(
            {"block": b.block_id, "env": {"engine_version": "x"}, "items": items, "complete": True,
             "peak_rss_mb": 100.0}), encoding="utf-8")
    (root / "env.json").write_text('{"host_id": "teste"}', encoding="utf-8")
    cfg_path = root / "config.yaml"
    cfg_path.write_text(CFG, encoding="utf-8")
    return cfg_path


def _run(tmp_path, phase, cfg_path):
    doc = tmp_path / "docs" / "07.md"
    main(["--phase", phase, "--config", str(cfg_path), "--csv", str(tmp_path / "nao_existe.csv"),
          "--raw-root", str(tmp_path / "raw"), "--figures", str(tmp_path / "fig"), "--out", str(doc)])
    return doc


def test_report_full_generates_doc_and_figures(tmp_path):
    cfg_path = _write_raw(tmp_path / "raw", "full")
    doc = _run(tmp_path, "full", cfg_path)
    text = doc.read_text(encoding="utf-8")
    assert BEGIN in text and END in text
    assert "**rejeita** H0₁" in text
    assert "## Interpretação" in text
    for name in ("speedup_C1", "speedup_C2", "speedup_C3", "boxplot_items", "decomposition", "oltp"):
        assert (tmp_path / "fig" / "full" / f"{name}.png").stat().st_size > 1000


def test_report_preserves_text_outside_markers(tmp_path):
    cfg_path = _write_raw(tmp_path / "raw", "full")
    doc = _run(tmp_path, "full", cfg_path)
    doc.write_text(doc.read_text(encoding="utf-8").replace("_A preencher", "MINHA INTERPRETAÇÃO _A preencher"),
                   encoding="utf-8")
    _run(tmp_path, "full", cfg_path)
    assert "MINHA INTERPRETAÇÃO" in doc.read_text(encoding="utf-8")


def test_report_handles_partial_pilot(tmp_path):
    # piloto sem nenhum bloco OLAP do SQLite: não pode quebrar, deve avisar
    cfg_path = _write_raw(tmp_path / "raw", "pilot", skip=lambda b: b.engine == "sqlite" and b.workload == "olap")
    text = _run(tmp_path, "pilot", cfg_path).read_text(encoding="utf-8")
    assert "Coleta incompleta" in text
    assert "dados insuficientes" in text
