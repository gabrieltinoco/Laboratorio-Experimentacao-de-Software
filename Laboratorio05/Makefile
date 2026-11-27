# LAB05 - DuckDB x SQLite
# Alvos marcados com TODO são implementados pelo Integrante B (tarefas B-1.x).
PYTHON ?= python
PHASE  ?= pilot

.PHONY: help test preflight data pilot run validate analyze dashboard

help:
	@echo "Alvos: test | preflight | data | pilot | run | validate PHASE=pilot|full | analyze PHASE=pilot|full | dashboard"

test:
	$(PYTHON) -m pytest

preflight:
	$(PYTHON) -c "import yaml; from bench.run_matrix import preflight; preflight(yaml.safe_load(open('bench/config.yaml', encoding='utf-8'))) "

data:
	$(PYTHON) -c "from pathlib import Path; from bench.datagen import generate; [generate(sf, Path('data/db')) for sf in (0.1, 1)]"

pilot:
	$(MAKE) preflight
	$(MAKE) data
	$(PYTHON) -c "from bench.env_snapshot import snapshot; snapshot()"
	$(PYTHON) -m bench.run_matrix --phase pilot --resume --out-dir data/raw/pilot-docker-v3
	$(MAKE) validate PHASE=pilot
	$(PYTHON) -m analysis.lab05.pilot_report
	$(PYTHON) -c "from pathlib import Path; from analysis.lab05.manifest import write_manifest; files=[p for p in Path('data/db').glob('*') if p.is_file() and p.suffix in {'.duckdb','.sqlite'}]+[Path('bench/config.yaml'),Path('data/raw/env.json'),Path('data/processed/results.csv'),Path('docs/05-piloto.md')]+list(Path('data/raw/pilot-docker-v3').glob('*.json')); write_manifest(files, Path('data/manifest.json'))"

run:
	$(PYTHON) -m bench.run_matrix --phase full --resume --out-dir data/raw/full

validate:
	$(PYTHON) -m analysis.lab05.validate --phase $(PHASE)

analyze:
	$(PYTHON) -m analysis.lab05.report --phase $(PHASE)

dashboard:
	@echo "TODO (B-3.2): streamlit run analysis/dashboard/app.py"
