import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

from analysis.lab05.power import simulate_power_for_cliffs_delta
from analysis.lab05.validate import validate
from bench.schedule import build_schedule, items_for


def _power_cells(df: pd.DataFrame, n: int, n_sim: int = 2000) -> list[tuple[float, str, float]]:
    powers = []
    for sf in sorted(df["sf"].dropna().unique()):
        for item in sorted(df.loc[df["workload"] == "olap", "item"].dropna().unique()):
            cell = df[(df["sf"] == sf) & (df["item"] == item) & (df["workload"] == "olap")]
            sqlite = cell.loc[cell["engine"] == "sqlite", "elapsed_ms"].dropna().to_numpy()
            duckdb = cell.loc[cell["engine"] == "duckdb_t4", "elapsed_ms"].dropna().to_numpy()
            if len(sqlite) and len(duckdb):
                power = simulate_power_for_cliffs_delta(
                    duckdb, sqlite, n=n, delta=0.33, n_sim=n_sim, alpha=0.05,
                    seed=20262 + int(sf * 100) + int(item[1:]),
                )
                powers.append((float(sf), str(item), power))
    return powers


def _write_config_decisions(cfg_path: Path, full_repetitions: int, censored: list[str]) -> None:
    text = cfg_path.read_text(encoding="utf-8")
    text, repetitions_replaced = re.subn(
        r"(?m)^repetitions:\s*\{\s*pilot:\s*(\d+),\s*full:\s*\d+\s*\}.*$",
        lambda match: f"repetitions: {{ pilot: {match.group(1)}, full: {full_repetitions} }}   # rodadas (blocos) por (engine, sf, workload)",
        text,
    )
    text, censored_replaced = re.subn(
        r"(?m)^censored_queries:.*$",
        "censored_queries: [" + ", ".join(censored) + "]"
        + ("        # decisão derivada do piloto" if censored else "        # nenhuma consulta censurada no piloto"),
        text,
    )
    if repetitions_replaced != 1 or censored_replaced != 1:
        raise RuntimeError("Não foi possível registrar as decisões no formato atual de config.yaml")
    cfg_path.write_text(text, encoding="utf-8")


def generate_pilot_report(
    csv_path: Path = Path("data/processed/results.csv"),
    raw_dir: Path = Path("data/raw/pilot-docker-v3"),
    cfg_path: Path = Path("bench/config.yaml"),
    out_path: Path = Path("docs/05-piloto.md"),
) -> Path:
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    configured_repetitions = int(cfg["repetitions"]["full"])
    df = pd.read_csv(csv_path)
    df = df[df["phase"] == "pilot"].copy()
    problems = validate(df, cfg, "pilot")
    blockers = [problem for problem in problems if problem.startswith("PROBLEMA")]
    if blockers:
        raise RuntimeError("Piloto inválido; relatório não foi gerado:\n" + "\n".join(blockers))

    pilot_power = _power_cells(df, n=10)
    underpowered = sum(power < 0.8 for _, _, power in pilot_power)
    underpowered_fraction = underpowered / len(pilot_power) if pilot_power else 1.0
    selected_repetitions = int(cfg["repetitions"]["full"])
    candidate_power: dict[int, list[tuple[float, str, float]]] = {10: pilot_power}
    if underpowered_fraction > 0.20:
        for candidate in (15, 20, 30, 40):
            candidate_power[candidate] = _power_cells(df, n=candidate)
            powers = candidate_power[candidate]
            fraction = sum(power < 0.8 for _, _, power in powers) / len(powers) if powers else 1.0
            selected_repetitions = candidate
            if fraction <= 0.20:
                break

    selected_power = candidate_power[selected_repetitions]
    selected_underpowered = sum(power < 0.8 for _, _, power in selected_power)
    selected_underpowered_fraction = (
        selected_underpowered / len(selected_power) if selected_power else 1.0
    )

    censored = []
    olap = df[df["workload"] == "olap"]
    pilot_reps = int(cfg["repetitions"]["pilot"])
    for (engine, sf, item), group in olap.groupby(["engine", "sf", "item"]):
        if int(group["timeout"].fillna(False).astype(bool).sum()) == pilot_reps:
            censored.append(str(item))
    censored = sorted(set(censored))
    _write_config_decisions(cfg_path, selected_repetitions, censored)
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))

    medians = (
        df.groupby(["engine", "sf", "workload", "item"], dropna=False)
        .agg(
            median_elapsed_ms=("elapsed_ms", "median"),
            median_ops_sec=("ops_sec", "median"),
            median_p99_ms=("p99_ms", "median"),
            timeouts=("timeout", lambda values: int(values.fillna(False).astype(bool).sum())),
        )
        .reset_index()
        .sort_values(["engine", "sf", "workload", "item"])
    )
    median_table = [
        "| engine | sf | workload | item | mediana elapsed (ms) | mediana ops/s | mediana p99 (ms) | timeouts |",
        "|---|---:|---|---|---:|---:|---:|---:|",
    ]
    for row in medians.itertuples(index=False):
        def display(value):
            return "—" if pd.isna(value) else f"{value:.3f}"
        median_table.append(
            f"| {row.engine} | {row.sf:g} | {row.workload} | {row.item} | "
            f"{display(row.median_elapsed_ms)} | {display(row.median_ops_sec)} | "
            f"{display(row.median_p99_ms)} | {row.timeouts} |"
        )

    timeout_table = [
        "| engine | sf | item | timeouts / rodadas |",
        "|---|---:|---|---:|",
    ]
    timeout_counts = (
        olap.groupby(["engine", "sf", "item"])["timeout"]
        .agg(lambda values: int(values.fillna(False).astype(bool).sum()))
    )
    any_timeouts = timeout_counts[timeout_counts > 0]
    if any_timeouts.empty:
        timeout_table.append("| — | — | — | 0 |")
    else:
        for (engine, sf, item), count in any_timeouts.items():
            timeout_table.append(f"| {engine} | {sf:g} | {item} | {count}/{pilot_reps} |")

    power_by_selected_cell = {(sf, item): power for sf, item, power in selected_power}
    if selected_repetitions == 10:
        power_table = [
            "| sf | consulta | poder estimado (n=10, δ=0,33) |",
            "|---:|---|---:|",
        ]
        for sf, item, power in pilot_power:
            power_table.append(f"| {sf:g} | {item} | {power:.3f} |")
    else:
        power_by_10_cell = {(sf, item): power for sf, item, power in pilot_power}
        power_table = [
            f"| sf | consulta | poder (n=10, δ=0,33) | poder (n={selected_repetitions}, δ=0,33) |",
            "|---:|---|---:|---:|",
        ]
        for sf, item, _ in pilot_power:
            power_table.append(
                f"| {sf:g} | {item} | {power_by_10_cell[(sf, item)]:.3f} | "
                f"{power_by_selected_cell[(sf, item)]:.3f} |"
            )

    warnings = [message for message in problems if message.startswith("AVISO")]
    warning_section = "\n".join(f"- {warning}" for warning in warnings) if warnings else "- Nenhum aviso de tendência ou outlier foi emitido."

    raw_files = list(Path(raw_dir).glob("*.json"))
    if len(raw_files) != len(build_schedule(cfg, "pilot")):
        raise RuntimeError(f"Esperados 36 arquivos JSON do piloto Docker; encontrados {len(raw_files)}")
    start = min(path.stat().st_mtime for path in raw_files)
    end = max(path.stat().st_mtime for path in raw_files)
    observed_wall_seconds = max(end - start, 1)

    observed_query_seconds = float(df["elapsed_ms"].fillna(0).clip(lower=0).sum() / 1000)
    target_query_seconds = 0.0
    per_item_medians = df.groupby(["engine", "sf", "workload", "item"])["elapsed_ms"].median()
    for block in build_schedule(cfg, "full"):
        for item in items_for(block, cfg):
            key = (block.engine, block.sf, block.workload, item)
            target_query_seconds += float(per_item_medians.get(key, 0) or 0) / 1000
    projected_seconds = observed_wall_seconds * target_query_seconds / max(observed_query_seconds, 1)
    projected_hours = projected_seconds / 3600
    evaluated_sample_sizes = ", ".join(str(size) for size in sorted(candidate_power))
    power_decision = (
        f"{underpowered}/{len(pilot_power)} células ({underpowered_fraction:.1%}) ficaram abaixo de 0,80 "
        "em n=10."
    )
    repetition_decision = (
        f"Repetições full mantidas em {selected_repetitions}."
        if selected_repetitions == configured_repetitions
        else f"Repetições full aumentadas de {configured_repetitions} para {selected_repetitions} "
        "pelo critério de poder."
    )
    if selected_underpowered_fraction > 0.20:
        repetition_decision += (
            f" Mesmo em n={selected_repetitions}, {selected_underpowered}/{len(selected_power)} "
            f"células ({selected_underpowered_fraction:.1%}) seguem abaixo de 0,80; "
            "o alvo de poder não foi atingido no maior n avaliado."
        )
    censored_decision = (
        f"Consultas adicionadas a `censored_queries`: {', '.join(censored)}."
        if censored
        else "Nenhuma consulta atingiu timeout nas três rodadas; `censored_queries` permanece vazio."
    )

    content = f"""# 05 — Piloto

## Ambiente e execução

- Host: `{Path('data/raw/env.json').read_text(encoding='utf-8').strip()}`
- Execução: 36 blocos em containers Docker independentes, com CPU/RAM limitadas conforme `bench/config.yaml`.
- Diretório canônico da coleta: `data/raw/pilot-docker-v3/`. Os JSONs de `data/raw/pilot/` são resultados preliminares executados fora de Docker; `data/raw/pilot-docker/` contém uma tentativa interrompida; e `data/raw/pilot-docker-v2/` contém a coleta completa inicial, excluída porque a coluna `supplier.s_acctbal` foi armazenada como texto no SQLite e invalidou Q02. Esses dados foram preservados como evidência, mas não entram neste relatório.
- Arquivos do piloto Docker completos: {len(raw_files)}/36.
- Janela observada pelos horários dos JSONs: {(observed_wall_seconds / 60):.1f} minutos.
- A janela inclui a repetição corretiva de três blocos e pausas entre execuções; a estimativa abaixo é conservadora, não tempo líquido de CPU.
- Validação: sem problemas bloqueantes.

## Medianas por tratamento, escala e item

{chr(10).join(median_table)}

## Timeouts

{chr(10).join(timeout_table)}

## Avisos de validação

{warning_section}

## Poder estatístico para C1

C1 compara SQLite com DuckDB t4. O poder foi estimado com reamostragem do piloto e teste Mann–Whitney bilateral, α=0,05, efeito alvo |δ|=0,33 e 2.000 simulações por célula. Tamanhos amostrais avaliados: n={evaluated_sample_sizes}; a tabela mostra n=10 e o n selecionado.

{chr(10).join(power_table)}

Decisão: {power_decision} {repetition_decision}

## Censura e parâmetros da coleta completa

{censored_decision}

- `repetitions.full`: {cfg['repetitions']['full']}.
- `reps_censored_full`: {cfg['reps_censored_full']}.
- Estimativa da coleta completa: **{projected_hours:.2f} horas** (projeção pelos tempos medianos do piloto para a agenda full configurada; inclui escala proporcional da janela observada).

"""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    return out_path


def main() -> None:
    report_path = generate_pilot_report()
    print(f"Relatório do piloto criado: {report_path}")


if __name__ == "__main__":
    main()
