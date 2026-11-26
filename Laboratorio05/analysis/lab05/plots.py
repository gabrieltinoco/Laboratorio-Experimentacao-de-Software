"""Gráficos do relatório (A-2.3). Todos em PNG, escala log onde a métrica é razão
de tempos, cor fixa por engine (nunca por posição) e legenda sempre presente
para >= 2 séries. Paleta validada (CVD/visão normal) com o validador do dataviz."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from analysis.lab05.descriptive import valid_rows  # noqa: E402

ENGINE_ORDER = ["sqlite", "duckdb_t1", "duckdb_t4"]
ENGINE_COLORS = {"sqlite": "#2a78d6", "duckdb_t1": "#eb6834", "duckdb_t4": "#1baf7a"}
ENGINE_LABELS = {"sqlite": "SQLite", "duckdb_t1": "DuckDB 1 thread", "duckdb_t4": "DuckDB 4 threads"}
COMPARISON_LABELS = {
    "sqlite_vs_duckdb_t4": "C1 total (SQLite / DuckDB 4t)",
    "sqlite_vs_duckdb_t1": "C2 colunar (SQLite / DuckDB 1t)",
    "duckdb_t1_vs_duckdb_t4": "C3 paralelismo (DuckDB 1t / 4t)",
}
SIG_COLOR = "#2a78d6"
NONSIG_COLOR = "#b8b7ae"
SURFACE = "#fcfcfb"
TEXT = "#1f1f1e"
MUTED = "#6b6a63"
GRID = "#e4e3dc"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT, "text.color": TEXT,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "font.size": 9, "axes.titlesize": 10, "legend.frameon": False,
})


def _empty(ax, msg="sem dados suficientes nesta fase"):
    ax.text(0.5, 0.5, msg, ha="center", va="center", color=MUTED, transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)


def _save(fig, out: Path, top: float = 1.0) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, 0, 1, top))
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def _fmt_x(v, _pos=None):
    return f"{v:g}×"


def speedup_bars(cmp_df: pd.DataFrame, out: Path, title: str | None = None) -> Path:
    """Speedup por consulta (escala log) com IC 95%, um painel por sf, linha em 1×.
    Barra colorida = H0 rejeitada após Holm; cinza = não rejeitada/insuficiente."""
    sfs = sorted(cmp_df["sf"].unique()) if not cmp_df.empty else [None]
    fig, axes = plt.subplots(len(sfs), 1, figsize=(10, 3.2 * len(sfs)), squeeze=False)
    comp = cmp_df["comparison"].iloc[0] if not cmp_df.empty else ""
    fig.suptitle(title or f"Speedup por consulta: {COMPARISON_LABELS.get(comp, comp)}", x=0.01, ha="left")
    for ax, sf in zip(axes[:, 0], sfs):
        d = cmp_df[cmp_df["sf"] == sf].sort_values("item") if sf is not None else cmp_df
        d = d[d["speedup"].notna()]
        if d.empty:
            _empty(ax)
            continue
        x = np.arange(len(d))
        s = d["speedup"].to_numpy()
        colors = [SIG_COLOR if r else NONSIG_COLOR for r in d["reject_h0"]]
        ax.bar(x, s - 1, bottom=1, width=0.7, color=colors, edgecolor=SURFACE, linewidth=1)
        lo, hi = d["ci_low"].to_numpy(), d["ci_high"].to_numpy()
        has_ci = ~np.isnan(lo)
        ax.errorbar(x[has_ci], s[has_ci], yerr=[s[has_ci] - lo[has_ci], hi[has_ci] - s[has_ci]],
                    fmt="none", ecolor=TEXT, elinewidth=1, capsize=2)
        ax.axhline(1, color=TEXT, linewidth=1)
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_fmt_x))
        ax.set_xticks(x, d["item"], rotation=0)
        ax.set_xlim(-0.6, len(d) - 0.4)
        ax.set_title(f"sf = {sf:g}", loc="left", color=MUTED)
        ax.set_ylabel("speedup (mediana a / mediana b)")
        ax.grid(axis="x", visible=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=SIG_COLOR), plt.Rectangle((0, 0), 1, 1, color=NONSIG_COLOR)]
    fig.legend(handles, ["H0 rejeitada (Holm, α = 0,05)", "não rejeitada / n insuficiente"],
               loc="upper right", ncol=2)
    return _save(fig, out, top=0.95 if len(sfs) > 1 else 0.9)


def boxplot_items(df: pd.DataFrame, items: list[str], out: Path, metric: str = "elapsed_ms") -> Path:
    """Distribuição de `metric` (log) por engine e sf, um painel por item."""
    data = valid_rows(df)
    data = data[data["item"].isin(items) & data[metric].notna()]
    items = [i for i in items if i in set(data["item"])] or items[:1]
    fig, axes = plt.subplots(1, len(items), figsize=(3.4 * len(items), 3.4), squeeze=False)
    for ax, item in zip(axes[0], items):
        d = data[data["item"] == item]
        if d.empty:
            _empty(ax)
            ax.set_title(item, loc="left")
            continue
        sfs = sorted(d["sf"].unique())
        width = 0.8 / len(ENGINE_ORDER)
        for k, eng in enumerate(ENGINE_ORDER):
            for j, sf in enumerate(sfs):
                v = d[(d["engine"] == eng) & (d["sf"] == sf)][metric].to_numpy()
                if len(v) == 0:
                    continue
                pos = j + (k - 1) * width
                bp = ax.boxplot(v, positions=[pos], widths=width * 0.85, patch_artist=True,
                                showfliers=True, medianprops={"color": TEXT, "linewidth": 1.5},
                                whiskerprops={"color": MUTED}, capprops={"color": MUTED},
                                flierprops={"marker": "o", "markersize": 3, "markerfacecolor": MUTED,
                                            "markeredgecolor": "none"})
                for patch in bp["boxes"]:
                    patch.set(facecolor=ENGINE_COLORS[eng], edgecolor=SURFACE, alpha=0.9)
                jitter = np.linspace(-width * 0.25, width * 0.25, len(v)) if len(v) > 1 else np.zeros(1)
                ax.scatter(pos + jitter, v, s=10, color=ENGINE_COLORS[eng], zorder=3,
                           edgecolors=TEXT, linewidths=0.4)
        ax.set_xticks(range(len(sfs)), [f"sf {s:g}" for s in sfs])
        ax.set_yscale("log")
        ax.set_title(item, loc="left")
        ax.set_ylabel(f"{metric} (log)")
        ax.grid(axis="x", visible=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=ENGINE_COLORS[e]) for e in ENGINE_ORDER]
    fig.legend(handles, [ENGINE_LABELS[e] for e in ENGINE_ORDER], loc="upper center", ncol=3)
    return _save(fig, out, top=0.9)


def decomposition_plot(across: dict, out: Path) -> Path:
    """Média geométrica do speedup em C2 (colunar), C3 (paralelismo) e C1 (total),
    por sf, com IC 95% bootstrap. `across` = {sf: {"C1": res, "C2": res, "C3": res}}."""
    keys = [("C2", "colunar\n(SQLite / DuckDB 1t)", ENGINE_COLORS["duckdb_t1"]),
            ("C3", "paralelismo\n(DuckDB 1t / 4t)", "#e87ba4"),
            ("C1", "total\n(SQLite / DuckDB 4t)", ENGINE_COLORS["duckdb_t4"])]
    sfs = sorted(across)
    fig, ax = plt.subplots(figsize=(7, 3.8))
    plotted = False
    width = 0.8 / len(keys)
    for j, sf in enumerate(sfs):
        for k, (key, _label, color) in enumerate(keys):
            r = across[sf].get(key, {})
            g = r.get("geomean_speedup", np.nan)
            if g is None or np.isnan(g):
                continue
            pos = j + (k - 1) * width
            ax.bar(pos, g - 1, bottom=1, width=width * 0.9, color=color, edgecolor=SURFACE)
            lo, hi = r.get("ci_low", np.nan), r.get("ci_high", np.nan)
            if not np.isnan(lo):
                ax.errorbar(pos, g, yerr=[[g - lo], [hi - g]], fmt="none", ecolor=TEXT, capsize=3, elinewidth=1)
            label_y = max(g, 1) if np.isnan(hi) else max(hi, 1)
            ax.annotate(f"{g:.1f}×\n({r.get('n_items', 0)} itens)", (pos, label_y), textcoords="offset points",
                        xytext=(0, 4), ha="center", fontsize=7, color=MUTED)
            plotted = True
    if not plotted:
        _empty(ax)
    else:
        ax.axhline(1, color=TEXT, linewidth=1)
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_fmt_x))
        ax.set_xticks(range(len(sfs)), [f"sf {s:g}" for s in sfs])
        lo_lim, hi_lim = ax.get_ylim()
        ax.set_ylim(min(lo_lim, 0.8), hi_lim * 2)  # folga para os rótulos
        ax.set_ylabel("média geométrica do speedup")
        ax.grid(axis="x", visible=False)
    ax.set_title("De onde vem o ganho do DuckDB (OLAP)", loc="left")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in keys]
    ax.legend(handles, [lbl for _, lbl, _ in keys], loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=8)
    return _save(fig, out)


def oltp_plot(df: pd.DataFrame, out: Path) -> Path:
    """Mediana (barra) e IQR (traço) de ops_sec e p99_ms por engine e operação.
    Uma linha de painéis por métrica (nunca dois eixos y), uma coluna por sf."""
    data = valid_rows(df)
    data = data[data["workload"] == "oltp"]
    sfs = sorted(data["sf"].unique()) or [None]
    metrics = [("ops_sec", "vazão (ops/s, log) ↑ melhor"), ("p99_ms", "latência p99 (ms, log) ↓ melhor")]
    fig, axes = plt.subplots(len(metrics), len(sfs), figsize=(4.6 * len(sfs), 6), squeeze=False)
    ops = ["point_select", "insert", "update"]
    width = 0.8 / len(ENGINE_ORDER)
    for i, (metric, label) in enumerate(metrics):
        for j, sf in enumerate(sfs):
            ax = axes[i, j]
            d = data[data["sf"] == sf] if sf is not None else data
            if d.empty or d[metric].notna().sum() == 0:
                _empty(ax)
                continue
            for k, eng in enumerate(ENGINE_ORDER):
                for o, op in enumerate(ops):
                    v = d[(d["engine"] == eng) & (d["item"] == op)][metric].dropna().to_numpy()
                    if len(v) == 0:
                        continue
                    pos = o + (k - 1) * width
                    med = np.median(v)
                    ax.bar(pos, med, width=width * 0.9, color=ENGINE_COLORS[eng], edgecolor=SURFACE)
                    q1, q3 = np.percentile(v, [25, 75])
                    ax.errorbar(pos, med, yerr=[[med - q1], [q3 - med]], fmt="none", ecolor=TEXT,
                                capsize=2, elinewidth=1)
            ax.set_yscale("log")
            ax.set_xticks(range(len(ops)), ops)
            ax.grid(axis="x", visible=False)
            if j == 0:
                ax.set_ylabel(label)
            if i == 0 and sf is not None:
                ax.set_title(f"sf = {sf:g}", loc="left", color=MUTED)
    handles = [plt.Rectangle((0, 0), 1, 1, color=ENGINE_COLORS[e]) for e in ENGINE_ORDER]
    fig.legend(handles, [ENGINE_LABELS[e] for e in ENGINE_ORDER], loc="upper center", ncol=3)
    fig.text(0.99, 0.005, "barra = mediana; traço = IQR; n por barra nas tabelas do 07", ha="right",
             fontsize=7, color=MUTED)
    return _save(fig, out, top=0.94)
