"""Gerador do relatório de resultados (A-2.3).

    python -m analysis.lab05.report --phase pilot|full

Pipeline: dados → validate → describe_by_cell → compare_pair (C1, C2, C3) →
across_items → figuras em analysis/figures/<phase>/ → docs/07-resultados.md.

Só o trecho entre os marcadores GERADO é reescrito. Qualquer texto fora dele
(ex.: a seção "Interpretação" de B-2.2) é preservado entre execuções.
"""
from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from analysis.lab05 import plots
from analysis.lab05.descriptive import describe_by_cell, valid_rows
from analysis.lab05.load import load_raw, load_results, normalize_results
from analysis.lab05.stats_tests import ALPHA, across_items, compare_pair
from analysis.lab05.validate import validate

BEGIN = "<!-- BEGIN GERADO: analysis.lab05.report (não edite à mão; rode `make analyze`) -->"
END = "<!-- END GERADO -->"

COMPARISONS = {
    "C1": ("sqlite", "duckdb_t4", "sqlite × duckdb_t4 (principal: efeito total)"),
    "C2": ("sqlite", "duckdb_t1", "sqlite × duckdb_t1 (efeito do motor colunar)"),
    "C3": ("duckdb_t1", "duckdb_t4", "duckdb_t1 × duckdb_t4 (efeito do paralelismo)"),
}


# ----------------------------------------------------------------- formatação
def num(x, nd: int = 2) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if isinstance(x, (bool, np.bool_)):
        return "sim" if x else "não"
    if isinstance(x, (int, np.integer)):
        return f"{x:d}"
    ax = abs(x)
    if ax != 0 and (ax < 10 ** -nd or ax >= 1e6):
        s = f"{x:.2e}"
    else:
        s = f"{x:,.{nd}f}".replace(",", " ")
    return s.replace(".", ",")


def pval(p) -> str:
    if p is None or np.isnan(p):
        return "–"
    return "< 0,001" if p < 0.001 else num(p, 3)


def p_eq(p) -> str:
    """'p = 0,034' ou 'p < 0,001' para usar em frases."""
    s = pval(p)
    return f"p {s}" if s.startswith("<") else f"p = {s}"


def md_table(df: pd.DataFrame, cols: list[str], headers: list[str] | None = None, fmt: dict | None = None) -> str:
    if df is None or df.empty:
        return "_sem dados nesta fase._\n"
    fmt = fmt or {}
    headers = headers or cols
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            f = fmt.get(c)
            cells.append(f(v) if f else (num(v) if isinstance(v, (float, np.floating, int, np.integer, bool, np.bool_)) else str(v)))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def sf_fmt(v) -> str:
    return f"{float(v):g}".replace(".", ",")


def x_fmt(v) -> str:
    return "–" if v is None or np.isnan(v) else f"{num(v)}×"


# ----------------------------------------------------------------- dados
def load_phase(phase: str, cfg: dict, csv_path: Path, raw_root: Path) -> tuple[pd.DataFrame, str]:
    if csv_path.exists():
        df = load_results(csv_path)
        if "phase" not in df.columns and "block_id" in df.columns:
            df = normalize_results(df, cfg)
        if "phase" in df.columns and (df["phase"] == phase).any():
            return normalize_results(df[df["phase"] == phase], cfg), str(csv_path)
    return load_raw(raw_root / phase, cfg, raw_root / "env.json"), str(raw_root / phase)


def coverage(df: pd.DataFrame, cfg: dict, phase: str) -> pd.DataFrame:
    reps = cfg["repetitions"][phase]
    got = df.groupby(["engine", "sf", "workload"])["block_id"].nunique() if not df.empty else pd.Series(dtype=int)
    rows = []
    for eng in cfg["engines"]:
        for sf in cfg["scale_factors"]:
            for wl in cfg["workloads"]:
                n = int(got.get((eng, float(sf), wl), 0))
                rows.append({"engine": eng, "sf": float(sf), "workload": wl, "blocos": n, "esperado": reps,
                             "status": "ok" if n >= reps else ("faltando" if n == 0 else "parcial")})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------- texto das hipóteses
def _across_sentence(r: dict, what: str, h: str) -> str:
    sf = sf_fmt(r["sf"])
    if r["n_items"] < 2:
        return (f"- **sf {sf}:** dados insuficientes ({r['n_items']} consulta(s) com os dois tratamentos). "
                f"Não é possível testar {h} nesta fase.")
    decision = "**rejeita** " if (not np.isnan(r["wilcoxon_p"]) and r["wilcoxon_p"] < ALPHA) else "**não rejeita** "
    crosses = (not np.isnan(r["ci_low"])) and r["ci_low"] <= 1 <= r["ci_high"]
    return (f"- **sf {sf}:** {decision}{h}. Média geométrica do speedup {what} = **{x_fmt(r['geomean_speedup'])}** "
            f"(IC 95% bootstrap {x_fmt(r['ci_low'])} – {x_fmt(r['ci_high'])}{', cruza 1×' if crosses else ''}), "
            f"Wilcoxon signed-rank em log(speedup) W = {num(r['wilcoxon_stat'])}, {p_eq(r['wilcoxon_p'])}, "
            f"n = {r['n_items']} consultas; o tratamento do denominador foi mais rápido em "
            f"{r['wins_b']}/{r['n_items']}.")


def _cell_effects(cmp: pd.DataFrame) -> str:
    if cmp.empty:
        return "sem células comparáveis"
    n_rej = int(cmp["reject_h0"].sum())
    n_test = int((cmp["test"] != "insuficiente").sum())
    mags = cmp["magnitude"].value_counts().to_dict()
    mag_s = ", ".join(f"{k}: {v}" for k, v in mags.items())
    return f"{n_rej} de {n_test} células testáveis rejeitam H0 após Holm ({len(cmp)} células no total; δ de Cliff — {mag_s})"


def _oltp_sentence(cmp: pd.DataFrame, metric: str) -> list[str]:
    out = []
    for _, r in cmp.sort_values(["sf", "item"]).iterrows():
        if r["test"] == "insuficiente":
            dec = f"teste **insuficiente** (n = {r['n_a']} × {r['n_b']})"
        else:
            dec = ("**rejeita** H0₄" if r["reject_h0"] else "**não rejeita** H0₄") + \
                  f" ({r['test']}, {p_eq(r['p_holm'])} (Holm))"
        out.append(f"  - sf {sf_fmt(r['sf'])}, `{r['item']}`: {dec}; mediana SQLite = {num(r['median_a'])}, "
                   f"DuckDB 4t = {num(r['median_b'])}, razão SQLite/DuckDB = {x_fmt(r['speedup'])}, "
                   f"δ = {num(r['cliffs_delta'])} ({r['magnitude']}).")
    return out or ["  - sem dados dos dois tratamentos nesta fase."]


# ----------------------------------------------------------------- principal
def build(phase: str, cfg: dict, csv_path: Path, raw_root: Path, fig_dir: Path, doc_path: Path) -> str:
    df, source = load_phase(phase, cfg, csv_path, raw_root)
    timeout_ms = float(cfg["timeout_ms"])
    messages = validate(df, cfg, phase)
    cov = coverage(df, cfg, phase)

    olap = df[df["workload"] == "olap"] if not df.empty else df
    oltp = df[df["workload"] == "oltp"] if not df.empty else df

    desc_olap = describe_by_cell(olap, "elapsed_ms")
    desc_oltp_ops = describe_by_cell(oltp, "ops_sec")
    desc_oltp_p99 = describe_by_cell(oltp, "p99_ms")
    blocks = valid_rows(df).drop_duplicates("block_id") if not df.empty else df
    desc_mem = describe_by_cell(blocks, "peak_rss_mb", by=("engine", "sf", "workload"))

    cmp = {k: compare_pair(olap, "elapsed_ms", a, b, timeout_ms=timeout_ms) for k, (a, b, _) in COMPARISONS.items()}
    across = {float(sf): {k: across_items(df, a, b, float(sf), "olap", timeout_ms=timeout_ms)
                          for k, (a, b, _) in COMPARISONS.items()} for sf in cfg["scale_factors"]}
    cmp_ops = compare_pair(oltp, "ops_sec", "sqlite", "duckdb_t4")
    cmp_p99 = compare_pair(oltp, "p99_ms", "sqlite", "duckdb_t4")

    # ---- figuras
    fig_dir.mkdir(parents=True, exist_ok=True)
    figs = {}
    for k in COMPARISONS:
        figs[f"speedup_{k}"] = plots.speedup_bars(cmp[k], fig_dir / f"speedup_{k}.png")
    c1 = cmp["C1"].dropna(subset=["speedup"]) if not cmp["C1"].empty else cmp["C1"]
    if not c1.empty:
        chosen = list(dict.fromkeys([c1.loc[c1["speedup"].idxmax(), "item"], c1.loc[c1["speedup"].idxmin(), "item"], "q01"]))
    else:
        present = sorted(olap["item"].unique()) if not olap.empty else ["q01"]
        chosen = [i for i in ("q01", "q06", "q17") if i in present] or present[:3]
    figs["boxplot"] = plots.boxplot_items(olap, chosen, fig_dir / "boxplot_items.png")
    figs["decomposition"] = plots.decomposition_plot(across, fig_dir / "decomposition.png")
    figs["oltp"] = plots.oltp_plot(df, fig_dir / "oltp.png")

    def rel(p: Path) -> str:
        return Path(os.path.relpath(p, doc_path.parent)).as_posix()

    # ---- markdown
    L: list[str] = []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    n_timeouts = int(df["timeout"].sum()) if not df.empty else 0
    L += [f"## Resultados gerados — fase `{phase}`", "",
          f"Gerado em {now} a partir de `{Path(source).as_posix()}` ({len(df)} linhas, "
          f"{df['block_id'].nunique() if not df.empty else 0} blocos, {n_timeouts} timeout(s)). "
          f"Plano estatístico: [04 § 6](04-plano-coleta-analise.md). α = 0,05, Holm por família × sf, "
          f"bootstrap 5000 reamostragens (seed {cfg['seed']}).", ""]

    incomplete = cov[cov["status"] != "ok"]
    if not incomplete.empty:
        L += [f"> ⚠️ **Coleta incompleta:** {len(incomplete)} de {len(cov)} combinações engine × sf × workload "
              f"têm menos blocos que o esperado ({cfg['repetitions'][phase]}). Comparações sem os dois tratamentos "
              f"aparecem como \"insuficiente\" ou ficam de fora; os números abaixo **não** sustentam conclusões.", ""]

    L += ["### 1. Cobertura e validação", "",
          md_table(cov, ["engine", "sf", "workload", "blocos", "esperado", "status"],
                   ["engine", "sf", "workload", "blocos", "esperado", "status"], {"sf": sf_fmt}),
          "Saída de `validate`:", ""]
    L += [f"- `{m}`" for m in messages] or ["- nenhum problema ou aviso."]
    L += [""]

    # H1–H3
    L += ["### 2. OLAP — entre consultas (H₁, H₂, H₃)", "",
          "Speedup = mediana(a) / mediana(b) por consulta; > 1× significa que **b** é mais rápido. "
          "Timeouts entram como `elapsed_ms = timeout_ms` (censura conservadora: o speedup real é ≥ o relatado).", ""]
    rows = []
    for sf, res in across.items():
        for k, r in res.items():
            rows.append({"sf": sf, "comp": k, "desc": COMPARISONS[k][2], **{c: r[c] for c in
                         ("n_items", "geomean_speedup", "ci_low", "ci_high", "wilcoxon_stat", "wilcoxon_p", "wins_b")}})
    L += [md_table(pd.DataFrame(rows), ["sf", "comp", "desc", "n_items", "geomean_speedup", "ci_low", "ci_high",
                                        "wilcoxon_p", "wins_b"],
                   ["sf", "comp.", "o que mede", "consultas", "speedup geomean", "IC 2,5%", "IC 97,5%",
                    "Wilcoxon p", "b mais rápido em"],
                   {"sf": sf_fmt, "geomean_speedup": x_fmt, "ci_low": x_fmt, "ci_high": x_fmt, "wilcoxon_p": pval}),
          f"![Decomposição do ganho]({rel(figs['decomposition'])})", ""]
    hyp = {"C1": ("SQLite/DuckDB 4t", "H0₁ (speedup = 1)"),
           "C2": ("SQLite/DuckDB 1t", "H0₂ (colunar sem paralelismo: speedup = 1)"),
           "C3": ("DuckDB 1t/4t", "H0₃ (paralelismo: speedup = 1)")}
    for k, (what, h) in hyp.items():
        L += [f"**{h.split(' ')[0]} — {COMPARISONS[k][2]}**", ""]
        L += [_across_sentence(across[float(sf)][k], what, h) for sf in cfg["scale_factors"]]
        L += [f"- Por célula: {_cell_effects(cmp[k])}.", ""]

    # H5
    L += ["**H0₅ — o speedup muda com o volume (comparação descritiva dos IC de C1)**", ""]
    a01, a1 = across.get(0.1, {}).get("C1"), across.get(1.0, {}).get("C1")
    if a01 and a1 and a01["n_items"] >= 2 and a1["n_items"] >= 2:
        overlap = not (a01["ci_high"] < a1["ci_low"] or a1["ci_high"] < a01["ci_low"])
        L += [f"- sf 0,1: {x_fmt(a01['geomean_speedup'])} [{x_fmt(a01['ci_low'])}, {x_fmt(a01['ci_high'])}]; "
              f"sf 1: {x_fmt(a1['geomean_speedup'])} [{x_fmt(a1['ci_low'])}, {x_fmt(a1['ci_high'])}]. "
              + ("Os IC se sobrepõem: **sem evidência** de que o speedup muda com o volume."
                 if overlap else "Os IC **não** se sobrepõem: o speedup muda com o volume."), ""]
    else:
        L += ["- dados insuficientes para comparar os IC entre sf nesta fase.", ""]

    # por célula
    L += ["### 3. OLAP — por consulta", ""]
    for k, (a, b, desc) in COMPARISONS.items():
        L += [f"#### {k}: {desc}", "", f"![Speedup {k}]({rel(figs[f'speedup_{k}'])})", "",
              md_table(cmp[k], ["sf", "item", "n_a", "n_b", "n_timeout_a", "n_timeout_b", "test", "p_holm",
                                "reject_h0", "cliffs_delta", "magnitude", "median_a", "median_b", "speedup",
                                "ci_low", "ci_high"],
                       ["sf", "item", "n a", "n b", "TO a", "TO b", "teste", "p Holm", "rejeita H0", "δ",
                        "magnitude", f"mediana {a} (ms)", f"mediana {b} (ms)", "speedup", "IC 2,5%", "IC 97,5%"],
                       {"sf": sf_fmt, "p_holm": pval, "speedup": x_fmt, "ci_low": x_fmt, "ci_high": x_fmt})]
    L += [f"Distribuição das consultas {', '.join(chosen)}:", "", f"![Boxplots]({rel(figs['boxplot'])})", ""]

    # OLTP
    L += ["### 4. OLTP (H₄)", "",
          "Comparação SQLite × DuckDB 4t por operação. Aqui a razão é mediana(SQLite) / mediana(DuckDB): "
          "em `ops_sec` (vazão), > 1× significa que o **SQLite** é melhor; em `p99_ms` (latência), > 1× significa "
          "que o **DuckDB** é melhor.", "", f"![OLTP]({rel(figs['oltp'])})", "", "**`ops_sec`:**"]
    L += _oltp_sentence(cmp_ops, "ops_sec") + ["", "**`p99_ms`:**"] + _oltp_sentence(cmp_p99, "p99_ms") + [""]
    L += [md_table(desc_oltp_ops, ["engine", "sf", "item", "n", "median", "q1", "q3", "cv"],
                   ["engine", "sf", "operação", "n", "mediana ops/s", "Q1", "Q3", "CV"], {"sf": sf_fmt}),
          md_table(desc_oltp_p99, ["engine", "sf", "item", "n", "median", "q1", "q3"],
                   ["engine", "sf", "operação", "n", "mediana p99 (ms)", "Q1", "Q3"], {"sf": sf_fmt})]

    # Memória e descritiva
    L += ["### 5. Memória (Q5)", "",
          md_table(desc_mem, ["engine", "sf", "workload", "n", "median", "q1", "q3", "max"],
                   ["engine", "sf", "workload", "blocos", "mediana RSS (MB)", "Q1", "Q3", "máx"], {"sf": sf_fmt}),
          "### 6. Descritiva OLAP por célula (`elapsed_ms`)", "",
          "<details><summary>Tabela completa</summary>", "",
          md_table(desc_olap, ["engine", "sf", "item", "n", "n_timeout", "median", "q1", "q3", "iqr", "geomean", "cv"],
                   ["engine", "sf", "item", "n", "TO", "mediana", "Q1", "Q3", "IQR", "geomean", "CV"], {"sf": sf_fmt}),
          "</details>", ""]
    return "\n".join(L)


def write_doc(generated: str, doc_path: Path) -> None:
    block = f"{BEGIN}\n\n{generated}\n{END}"
    if doc_path.exists():
        text = doc_path.read_text(encoding="utf-8")
        if BEGIN in text and END in text:
            head, rest = text.split(BEGIN, 1)
            _, tail = rest.split(END, 1)
            doc_path.write_text(head + block + tail, encoding="utf-8")
            return
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        "# 07 — Resultados\n\n"
        "A parte gerada abaixo é reescrita por `make analyze PHASE=<fase>`. "
        "O texto fora dos marcadores é preservado.\n\n"
        f"{block}\n\n"
        "## Interpretação\n\n"
        "_A preencher em B-2.2 (responder Q1–Q5 do GQM com base na coleta completa)._\n",
        encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Gera docs/07-resultados.md e as figuras.")
    ap.add_argument("--phase", choices=["pilot", "full"], default="pilot")
    ap.add_argument("--config", default="bench/config.yaml")
    ap.add_argument("--csv", default="data/processed/results.csv")
    ap.add_argument("--raw-root", default="data/raw")
    ap.add_argument("--figures", default="analysis/figures")
    ap.add_argument("--out", default="docs/07-resultados.md")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    doc = Path(args.out)
    generated = build(args.phase, cfg, Path(args.csv), Path(args.raw_root),
                      Path(args.figures) / args.phase, doc)
    write_doc(generated, doc)
    print(f"ok: {doc} e figuras em {Path(args.figures) / args.phase}")


if __name__ == "__main__":
    main()
