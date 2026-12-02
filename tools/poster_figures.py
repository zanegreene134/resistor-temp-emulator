#!/usr/bin/env python3
"""Vector poster figures from the bench runs: thermistor error in degrees, and resistance accuracy.

    uv run --with matplotlib --with pillow python3 tools/poster_figures.py

Writes PDF and SVG (vector) plus a PNG at 300 dpi for the 60 x 40 in print (the poster template is
30 x 20 in and prints at 200 percent) to data/figures/poster/. Each figure is 4.1 in wide on the
template, so two fit side by side in the 8.3 in Verification column. Text is 14 pt or larger.
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench  # noqa: E402
import plot_results as pr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FINE_STEP_OHMS = 1000.0 / 255
FIG_W, FIG_H = 4.1, 3.9           # inches on the 30 x 20 in template
PRINT_DPI = 600                   # 300 dpi at the printed size (template x 2)
NAVY, INK, GRID, LIMIT = "#0A304E", "#111111", "#D9DEE3", "#B3261E"
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
SHORT = ["2.2k", "4.7k", "10k", "33k", "47k"]


def _data():
    return json.loads((ROOT / "data" / "thermistors.json").read_text())


def load_parts(paths):
    return pr.latest_per_part(paths)


def temperature_error_c(row, entry, materials):
    """Set temperature the meter reading corresponds to, minus the temperature that was set.
    Positive means the circuit behaves like a hotter part (lower resistance)."""
    reading = row["reading"]
    lo, hi = row["temp_c"] - 30.0, row["temp_c"] + 30.0
    for _ in range(80):  # resistance falls as temperature rises
        mid = 0.5 * (lo + hi)
        if bench.expected_resistance(entry, mid, materials) > reading:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi) - row["temp_c"]


def resolution_c(entry, materials, temp_c, step_ohms=FINE_STEP_OHMS):
    """Temperature change that one fine-chip step (about 3.9 ohm) makes at temp_c."""
    h = 0.01
    slope = (bench.expected_resistance(entry, temp_c + h, materials)
             - bench.expected_resistance(entry, temp_c - h, materials)) / (2 * h)
    return step_ohms / abs(slope)


def _setup(out_base):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams.update({
        "pdf.fonttype": 42, "svg.fonttype": "path",
        "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
    })
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
    ax.set_facecolor("white")
    ax.grid(True, color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#555555")
    ax.tick_params(labelsize=14, colors=INK, length=3)
    return plt, fig, ax


def _save(plt, fig, out_base):
    # Fixed margins in inches, so the axis labels always fit and every figure has the same frame.
    fig.subplots_adjust(left=0.95 / FIG_W, right=1 - 0.12 / FIG_W, bottom=0.78 / FIG_H, top=1 - 0.12 / FIG_H)
    outputs = []
    for suffix in (".pdf", ".svg", ".png"):
        path = Path(f"{out_base}{suffix}")
        fig.savefig(path, dpi=PRINT_DPI if suffix == ".png" else None, facecolor="white")
        outputs.append(path)
    plt.close(fig)
    return outputs


def plot_temperature_error(parts, out_base):
    data = _data()
    entries = {e["name"]: e for e in data["thermistors"]}
    plt, fig, ax = _setup(out_base)
    ax.axhspan(-1.0, 1.0, color="#EEF2F6", zorder=1)
    for y in (-1.0, 1.0):
        ax.axhline(y, color=LIMIT, linewidth=1.4, linestyle="--", zorder=2)
    ax.axhline(0, color="#555555", linewidth=0.8, zorder=2)
    order = [e["name"] for e in data["thermistors"]]
    for name, rows in parts.items():
        i = order.index(name) if name in order else 0
        pts = sorted((r["temp_c"], temperature_error_c(r, entries[name], data["materials"])) for r in rows)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], "o-", color=COLORS[i % 5], markersize=4.5,
                linewidth=1.3, markeredgecolor="white", markeredgewidth=0.6, label=SHORT[i % 5], zorder=3)
    ax.set_xlabel("Set temperature (°C)", fontsize=14, color=INK)
    ax.set_ylabel("Temperature error (°C)", fontsize=14, color=INK)
    ax.set_ylim(-2.0, 2.0)
    ax.text(0.02, 0.97, "±1 °C limit", transform=ax.transAxes, fontsize=13, color=LIMIT,
            va="top", ha="left")
    ax.legend(fontsize=12, frameon=False, ncol=5, loc="lower center", handlelength=1.0,
              columnspacing=0.8, handletextpad=0.3, bbox_to_anchor=(0.5, 0.0))
    return _save(plt, fig, out_base)


def plot_resistance_error(run_paths, out_base):
    rows = []
    for path in run_paths:
        rows += pr.load_rows(path)
    rows.sort(key=lambda r: r["target"])
    plt, fig, ax = _setup(out_base)
    targets = [r["target"] for r in rows]
    band = [pr.tolerance_pct(t) for t in targets]
    ax.fill_between(targets, [-b for b in band], band, color="#EEF2F6", linewidth=0, zorder=1,
                    label="2 Ω or 0.1%")
    ax.axhline(0, color="#555555", linewidth=0.8, zorder=2)
    ax.plot(targets, [r["error_pct"] for r in rows], "o", color=NAVY, markersize=5.5,
            markeredgecolor="white", markeredgewidth=0.6, zorder=3, label="Measured")
    ax.set_xscale("log")
    ax.set_xlabel("Target resistance (Ω)", fontsize=14, color=INK)
    ax.set_ylabel("Error (%)", fontsize=14, color=INK)
    ax.set_ylim(-2.0, 2.0)
    ax.legend(fontsize=12, frameon=False, loc="lower right", handlelength=1.0, handletextpad=0.4)
    return _save(plt, fig, out_base)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "figures" / "poster")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    runs = ROOT / "data" / "runs"
    thermistor = sorted(runs.glob("20261122-1[45]*-sweep-thermistor.csv"))
    resistance = [runs / "20261122-144945-sweep-resistance.csv", runs / "20261122-151217-sweep-resistance.csv"]
    parts = load_parts(thermistor)
    data = _data()
    entries = {e["name"]: e for e in data["thermistors"]}
    for p in plot_temperature_error(parts, args.out / "temperature_error"):
        print(f"Wrote {p}")
    for p in plot_resistance_error(resistance, args.out / "resistance_error"):
        print(f"Wrote {p}")
    print("Worst temperature error per part, over the points shown:")
    for name, rows in parts.items():
        errs = [(abs(temperature_error_c(r, entries[name], data["materials"])), r["temp_c"]) for r in rows]
        worst = max(errs)
        print(f"  {name:<36} {worst[0]:.3f} C at {worst[1]:.0f} C")
    return 0


if __name__ == "__main__":
    sys.exit(main())
