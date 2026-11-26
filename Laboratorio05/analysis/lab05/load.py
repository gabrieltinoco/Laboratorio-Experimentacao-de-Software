import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

# Ordem das colunas de data/processed/results.csv (contrato em docs/planejamento.md)
RESULT_COLUMNS = [
    "run_id", "block_id", "phase", "order", "timestamp_utc", "engine", "engine_version", "sf",
    "workload", "item", "round", "elapsed_ms", "ops_sec", "p99_ms", "rows_returned",
    "result_hash", "peak_rss_mb", "timeout", "error", "valid", "host_id",
]

_BLOCK_RE = re.compile(r"^(?P<phase>pilot|full)-(?P<engine>.+)-sf(?P<sf>[0-9.]+)-(?P<workload>olap|oltp)-r(?P<round>\d+)$")


def load_results(path: str | Path = "data/processed/results.csv") -> pd.DataFrame:
    return pd.read_csv(Path(path))


def parse_block_id(block_id: str) -> dict:
    m = _BLOCK_RE.match(block_id)
    if not m:
        raise ValueError(f"block_id fora do formato: {block_id}")
    d = m.groupdict()
    return {"phase": d["phase"], "engine": d["engine"], "sf": float(d["sf"]),
            "workload": d["workload"], "round": int(d["round"])}


def reference_hashes(df: pd.DataFrame, engines: dict | None = None) -> dict[tuple[float, str], str]:
    """Hash de referência por (sf, item) = hash mais frequente entre os tratamentos DuckDB."""
    duck = df["engine"].str.startswith("duckdb") if engines is None else \
        df["engine"].map(lambda e: engines.get(e, {}).get("kind") == "duckdb")
    ref = df[duck & (df["workload"] == "olap") & df["result_hash"].fillna("").ne("")
             & df["error"].fillna("").eq("") & ~df["timeout"].astype(bool)]
    return {k: g["result_hash"].mode().iloc[0] for k, g in ref.groupby(["sf", "item"])}


def _is_valid(row, refs: dict) -> bool:
    # O runner grava a mensagem da interrupção em `error` quando o watchdog dispara.
    # Timeout é dado censurado e válido (docs/04 § 5), então vem antes do teste de erro.
    if bool(row.get("timeout", False)):
        return True
    if str(row.get("error", "") or "").strip():
        return False
    if row.get("workload") != "olap":
        return True
    ref = refs.get((row["sf"], row["item"]))
    return ref is None or row.get("result_hash") == ref  # sem referência: não dá para checar


def normalize_results(df: pd.DataFrame, cfg: dict | None = None, host_id: str | None = None) -> pd.DataFrame:
    """Completa um DataFrame de resultados com as colunas do contrato.

    Aceita tanto o CSV completo quanto o CSV mínimo de `append_results`
    (só block_id + métricas): engine/sf/workload/round/phase saem do block_id,
    `order` da agenda sorteada, e `valid` é recalculado se faltar."""
    df = df.copy()
    if df.empty:
        return pd.DataFrame(columns=RESULT_COLUMNS)
    parsed = pd.DataFrame([parse_block_id(b) for b in df["block_id"]], index=df.index)
    for col in parsed.columns:
        if col not in df.columns or df[col].isna().all():
            df[col] = parsed[col]
    if "run_id" not in df.columns:
        df["run_id"] = df["block_id"] + "-" + df["item"].astype(str)
    if ("order" not in df.columns or df["order"].isna().all()) and cfg is not None:
        from bench.schedule import build_schedule
        orders = {}
        for phase in df["phase"].unique():
            orders.update({b.block_id: b.order for b in build_schedule(cfg, phase)})
        df["order"] = df["block_id"].map(orders)
    for col, default in [("error", ""), ("result_hash", ""), ("timeout", False)]:
        if col not in df.columns:
            df[col] = default
        df[col] = df[col].fillna(default)
    df["timeout"] = df["timeout"].astype(bool)
    if host_id is not None and "host_id" not in df.columns:
        df["host_id"] = host_id
    if "valid" not in df.columns or df["valid"].isna().any():
        refs = reference_hashes(df, (cfg or {}).get("engines"))
        df["valid"] = df.apply(lambda r: _is_valid(r, refs), axis=1)
    df["valid"] = df["valid"].astype(bool)
    for col in RESULT_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    extra = [c for c in df.columns if c not in RESULT_COLUMNS]
    return df[RESULT_COLUMNS + extra]


def load_raw(raw_dir: str | Path, cfg: dict | None = None, env_path: str | Path | None = None) -> pd.DataFrame:
    """Monta o DataFrame de resultados direto dos JSONs brutos de uma fase
    (data/raw/<phase>/*.json). Blocos sem `"complete": true` são ignorados."""
    raw_dir = Path(raw_dir)
    env = {}
    env_path = Path(env_path) if env_path else raw_dir.parent / "env.json"
    if env_path.exists():
        env = json.loads(env_path.read_text(encoding="utf-8"))
    rows = []
    for path in sorted(raw_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not raw.get("complete"):
            continue
        ts = pd.Timestamp(path.stat().st_mtime, unit="s", tz="UTC").isoformat()
        for item in raw["items"]:
            rows.append({
                "block_id": raw["block"],
                "timestamp_utc": raw.get("timestamp_utc", ts),
                "engine_version": raw.get("env", {}).get("engine_version"),
                "peak_rss_mb": item.get("peak_rss_mb", raw.get("peak_rss_mb")),
                "host_id": raw.get("env", {}).get("host_id", env.get("host_id")),
                **{k: item.get(k) for k in ("item", "elapsed_ms", "ops_sec", "p99_ms", "rows_returned",
                                            "result_hash", "timeout", "error")},
            })
    return normalize_results(pd.DataFrame(rows), cfg)
