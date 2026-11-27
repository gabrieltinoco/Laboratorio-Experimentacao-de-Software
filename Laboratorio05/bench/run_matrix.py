import argparse
import json
import shutil
import subprocess
from pathlib import Path

import yaml

from bench.schedule import build_schedule, Block

IMAGE_NAME = "lab05-benchmark:pilot-v2"


def pending(schedule: list[Block], out_dir: Path) -> list[Block]:
    remaining = []
    for block in schedule:
        path = Path(out_dir) / f"{block.block_id}.json"
        if not path.exists():
            remaining.append(block)
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not data.get("complete"):
                remaining.append(block)
        except (json.JSONDecodeError, OSError):
            remaining.append(block)
    return remaining


def preflight(cfg: dict, cpu_count=None, mem_gb=None, free_disk_gb=None) -> None:
    import psutil
    import shutil

    cpu_count = psutil.cpu_count(logical=True) if cpu_count is None else cpu_count
    mem_gb = psutil.virtual_memory().total / (1024 ** 3) if mem_gb is None else mem_gb
    free_disk_gb = shutil.disk_usage(Path.cwd()).free / (1024 ** 3) if free_disk_gb is None else free_disk_gb
    limits = cfg["limits"]
    if cpu_count < limits["cpus"]:
        raise SystemExit(f"Preflight falhou: CPUs={cpu_count}, necessário >= {limits['cpus']}")
    if mem_gb < limits["mem_gb"] + 2:
        raise SystemExit(f"Preflight falhou: RAM={mem_gb:.1f} GB, necessário >= {limits['mem_gb'] + 2} GB")
    if free_disk_gb < 10:
        raise SystemExit(f"Preflight falhou: disco livre={free_disk_gb:.1f} GB, necessário >= 10 GB")
    docker = subprocess.run(["docker", "info"], capture_output=True, text=True, check=False)
    if docker.returncode:
        raise SystemExit(f"Preflight falhou: Docker daemon indisponível: {docker.stderr.strip()}")


def execute_block(block: Block, cfg: dict, out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{block.block_id}.json"
    copied_db = None
    if block.workload == "oltp":
        engine_kind = cfg["engines"][block.engine]["kind"]
        source = Path("data/db") / f"tpch_sf{block.sf}.{ 'duckdb' if engine_kind == 'duckdb' else 'sqlite' }"
        copied_db = Path("data/db") / f"{block.block_id}{source.suffix}"
        shutil.copy2(source, copied_db)

    payload = json.dumps({"block": block.__dict__, "config": cfg}, separators=(",", ":"))
    mount_mode = "rw" if block.workload == "oltp" else "ro"
    command = [
        "docker", "run", "--rm",
        f"--cpus={cfg['limits']['cpus']}",
        f"--memory={cfg['limits']['mem_gb']}g",
        "--network", "none",
        "-v", f"{(Path.cwd() / 'data' / 'db').resolve()}:/app/data/db:{mount_mode}",
        IMAGE_NAME,
        "--block-json", payload,
    ]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        if completed.returncode:
            raise RuntimeError(
                f"Docker block {block.block_id} falhou (exit {completed.returncode}):\n"
                f"{completed.stderr.strip() or completed.stdout.strip()}"
            )
        result = json.loads(completed.stdout)
        if result.get("block") != block.block_id or result.get("complete") is not True:
            raise RuntimeError(f"Runner Docker devolveu resultado incompleto para {block.block_id}")
        temporary_path = path.with_suffix(".json.tmp")
        temporary_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        temporary_path.replace(path)
    finally:
        if copied_db is not None:
            copied_db.unlink(missing_ok=True)
            for suffix in ("-wal", "-shm"):
                Path(f"{copied_db}{suffix}").unlink(missing_ok=True)
    return path


def append_results(raw_json: Path, csv_path: Path, reference_hashes: dict) -> None:
    import pandas as pd

    raw = json.loads(Path(raw_json).read_text(encoding="utf-8"))
    rows = []
    for item in raw["items"]:
        rows.append({
            "block_id": raw["block"],
            "item": item["item"],
            "elapsed_ms": item["elapsed_ms"],
            "ops_sec": item["ops_sec"],
            "p99_ms": item["p99_ms"],
            "rows_returned": item["rows_returned"],
            "result_hash": item["result_hash"],
            "timeout": item["timeout"],
            "error": item["error"],
        })
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(csv_path, mode="a", header=not csv_path.exists(), index=False)


def build_image() -> None:
    command = [
        "docker", "build", "--tag", IMAGE_NAME,
        "--file", "infra/Dockerfile", ".",
    ]
    completed = subprocess.run(command, text=True, check=False)
    if completed.returncode:
        raise RuntimeError(f"Falha ao criar imagem Docker (exit {completed.returncode})")


def consolidate_results(raw_dirs: list[Path], cfg: dict, csv_path: Path) -> Path:
    import pandas as pd
    from analysis.lab05.load import load_raw, normalize_results

    frames = [
        load_raw(raw_dir, cfg, Path("data/raw/env.json"))
        for raw_dir in raw_dirs
        if Path(raw_dir).exists()
    ]
    if not frames:
        raise RuntimeError("Nenhum JSON bruto completo foi encontrado para consolidar")
    frame = normalize_results(pd.concat(frames, ignore_index=True), cfg)
    if frame["run_id"].duplicated().any():
        raise RuntimeError("JSONs brutos duplicados: run_id repetido ao consolidar")
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(csv_path, index=False)
    return csv_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["pilot", "full"], required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    cfg = yaml.safe_load(Path("bench/config.yaml").read_text(encoding="utf-8"))
    schedule = build_schedule(cfg, args.phase)
    out_dir = args.out_dir or Path("data/raw") / args.phase
    blocks = pending(schedule, out_dir) if args.resume else schedule
    if args.dry_run:
        for block in blocks:
            print(f"DRY-RUN {block.block_id}")
        return
    preflight(cfg)
    build_image()
    for block in blocks:
        execute_block(block, cfg, out_dir)
    raw_dirs = [out_dir]
    if args.phase == "full":
        raw_dirs.insert(0, Path("data/raw/pilot-docker-v3"))
    consolidate_results(raw_dirs, cfg, Path("data/processed/results.csv"))


if __name__ == "__main__":
    main()
