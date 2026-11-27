from collections.abc import Mapping
import argparse
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr
import yaml

from bench.schedule import build_schedule, items_for
from analysis.lab05.load import reference_hashes


def run_is_valid(row: Mapping, expected_hash: str | None = None) -> bool:
    if str(row.get("error", "") or "").strip():
        return False
    if bool(row.get("timeout", False)):
        return True
    if row.get("workload") == "olap" and expected_hash is not None:
        return row.get("result_hash") == expected_hash
    return bool(row.get("valid", True))


def _expected_rows(cfg: dict, phase: str) -> dict[str, set[str]]:
    return {
        block.block_id: set(items_for(block, cfg))
        for block in build_schedule(cfg, phase)
    }


def validate(df: pd.DataFrame, cfg: dict, phase: str) -> list[str]:
    if phase not in {"pilot", "full"}:
        raise ValueError("phase must be pilot or full")
    if df is None or df.empty:
        return ["PROBLEMA: resultados vazios"]

    results = df[df["phase"] == phase].copy() if "phase" in df.columns else df.copy()
    if results.empty:
        return [f"PROBLEMA: nenhum resultado da fase {phase}"]

    problems: list[str] = []
    expected = {}
    required_cfg = {"engines", "scale_factors", "workloads", "repetitions", "seed"}
    if required_cfg <= set(cfg) and "block_id" in results and "item" in results:
        expected = _expected_rows(cfg, phase)
        actual_blocks = set(results["block_id"].dropna().astype(str))
        missing_blocks = sorted(set(expected) - actual_blocks)
        unexpected_blocks = sorted(actual_blocks - set(expected))
        if missing_blocks:
            problems.append(f"PROBLEMA: blocos ausentes ({len(missing_blocks)}): {', '.join(missing_blocks[:5])}")
        if unexpected_blocks:
            problems.append(f"PROBLEMA: blocos inesperados ({len(unexpected_blocks)}): {', '.join(unexpected_blocks[:5])}")

    if "run_id" in results and results["run_id"].duplicated().any():
        problems.append("PROBLEMA: run_id duplicado")

    for block_id, expected_items in expected.items():
        block_rows = results[results["block_id"] == block_id]
        actual_items = block_rows["item"].astype(str).tolist()
        if not block_rows.empty and sorted(actual_items) != sorted(expected_items):
            problems.append(f"PROBLEMA: itens/repetições incorretos no bloco {block_id}")

    reference_columns = {"engine", "workload", "sf", "item", "result_hash", "error", "timeout"}
    references = reference_hashes(results, cfg.get("engines")) if reference_columns <= set(results) else {}
    if "valid" in results:
        invalid = results[results["valid"].fillna(False).astype(bool) == False]
    else:
        invalid_rows = []
        for _, row in results.iterrows():
            ref = references.get((row.get("sf"), row.get("item")))
            if not run_is_valid(row, ref):
                invalid_rows.append(row)
        invalid = pd.DataFrame(invalid_rows)
    if not invalid.empty:
        problems.append(f"PROBLEMA: {len(invalid)} resultado(s) inválido(s) ou hash divergente")
    if "error" in results:
        errors = results[results["error"].astype("string").fillna("").str.strip() != ""]
        if not errors.empty:
            problems.append(f"PROBLEMA: {len(errors)} resultado(s) com erro")

    timed_out = results[results["timeout"].fillna(False).astype(bool)] if "timeout" in results else pd.DataFrame()
    if not timed_out.empty:
        timeout_columns = {"engine", "sf", "item"}
        if timeout_columns <= set(timed_out.columns):
            counts = (
                timed_out.groupby(["engine", "sf", "item"], dropna=False)
                .size()
                .sort_index()
            )
            for (engine, sf, item), count in counts.items():
                problems.append(f"INFO timeouts: {engine} sf{sf} {item} = {count}")
        else:
            problems.append(f"INFO timeouts: {len(timed_out)} item(s) marcados")

    trend_columns = {"order", "elapsed_ms", "engine", "sf", "workload", "item"}
    if trend_columns <= set(results.columns):
        for key, group in results.groupby(["engine", "sf", "workload", "item"], dropna=False):
            usable = group[["order", "elapsed_ms"]].dropna()
            if (
                len(usable) >= 3
                and usable["order"].nunique() > 1
                and usable["elapsed_ms"].nunique() > 1
            ):
                correlation = spearmanr(usable["order"], usable["elapsed_ms"])
                if abs(correlation.statistic) > 0.3 and correlation.pvalue < 0.05:
                    engine, sf, workload, item = key
                    problems.append(
                        f"AVISO tendência: {engine} sf{sf} {workload}/{item} "
                        f"rho={correlation.statistic:.3f}, p={correlation.pvalue:.3g}"
                    )

    metric = "elapsed_ms"
    grouping_columns = {"engine", "sf", "workload", "item"}
    if metric in results and grouping_columns <= set(results.columns):
        for key, group in results.groupby(["engine", "sf", "workload", "item"], dropna=False):
            values = group[metric].dropna()
            if len(values) >= 4:
                q1, q3 = values.quantile([0.25, 0.75])
                spread = q3 - q1
                outliers = values[(values < q1 - 1.5 * spread) | (values > q3 + 1.5 * spread)]
                if not outliers.empty:
                    engine, sf, workload, item = key
                    problems.append(
                        f"AVISO outlier IQR: {engine} sf{sf} {workload}/{item} "
                        f"({len(outliers)} sinalizado(s), não removido(s))"
                    )
    return problems


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["pilot", "full"], default="pilot")
    parser.add_argument("--csv", type=Path, default=Path("data/processed/results.csv"))
    args = parser.parse_args()
    cfg = yaml.safe_load(Path("bench/config.yaml").read_text(encoding="utf-8"))
    if not args.csv.exists():
        raise SystemExit(f"Arquivo de resultados ausente: {args.csv}")
    problems = validate(pd.read_csv(args.csv), cfg, args.phase)
    print("\n".join(problems) if problems else f"Validação {args.phase}: sem problemas.")
    if any(item.startswith("PROBLEMA") for item in problems):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
