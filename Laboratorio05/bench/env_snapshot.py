import json
import platform
import shutil
import subprocess
from pathlib import Path

import psutil
import duckdb
import apsw


def snapshot(out: Path = Path("data/raw/env.json")) -> dict:
    disk = shutil.disk_usage(Path.cwd())
    docker = subprocess.run(
        ["docker", "info", "--format", "{{.ServerVersion}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if docker.returncode:
        raise RuntimeError(f"Docker não está disponível: {docker.stderr.strip()}")
    value = {
        "host_id": platform.node(),
        "platform": platform.platform(),
        "cpu_count": psutil.cpu_count(logical=True),
        "mem_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
        "free_disk_gb": round(disk.free / (1024 ** 3), 2),
        "duckdb": duckdb.__version__,
        "sqlite": apsw.sqlitelibversion(),
        "docker": docker.stdout.strip(),
    }
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    return value
