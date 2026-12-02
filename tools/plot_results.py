#!/usr/bin/env python3
"""Turns bench.py CSVs into figures for the poster.

    uv run --with matplotlib python3 tools/plot_results.py data/runs/*.csv

Writes PNGs to data/figures/ (change with --out). Resistance runs (calibrate or
sweep-resistance) give an accuracy figure. Thermistor runs give one figure with
the datasheet curve, the measured points and the error. Pass several thermistor
CSVs to put several parts on one figure.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# Reference palette, light mode, categorical slots 1 to 5 (adjacent pairs validated).
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
SURFACE, INK, INK_2, GRID = "#ffffff", "#0b0b0b", "#52514e", "#e4e3df"


def load_rows(path):
    rows = []
    with open(path, newline="") as handle:
        for raw in csv.DictReader(handle):
            row = {}
            for key, value in raw.items():
                if value in ("True", "False"):
                    row[key] = value == "True"
                elif value == "" or value is None:
                    row[key] = None
                else:
                    try:
                        row[key] = float(value)
                    except ValueError:
                        row[key] = value
            rows.append(row)
    return rows


def kind_of(rows):
    if rows and "part" in rows[0]:
        return "thermistor"
    if rows and "round" in rows[0]:
        return "calibrate"
    return "resistance"


def before_after(rows):
    """First and last reading per target, in the order targets first appear."""
    first, last = {}, {}
    for row in rows:
        first.setdefault(row["target"], row)
        last[row["target"]] = row
    return list(first.values()), list(last.values())


def group_by_part(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["part"], []).append(row)
    return groups


def summarize(rows, after_only=False):
    """Worst and mean absolute error (%) for a run; a calibrate run counts only the final reading per target."""
    if after_only:
        rows = before_after(rows)[1]
    errors = [abs(r["error_pct"]) for r in rows if r.get("error_pct") is not None]
    worst = max(rows, key=lambda r: abs(r["error_pct"]))["error_pct"] if errors else 0.0
    return {"points": len(errors), "worst_pct": worst,
            "mean_abs_pct": sum(errors) / len(errors) if errors else 0.0}


def error_label(error_pct):
    """Signed error as printed next to a point. A value that rounds to zero has no sign."""
    text = f"{error_pct:+.2f}%"
    return "0.00%" if text in ("+0.00%", "-0.00%") else text


def latest_per_part(paths):
    """{part: rows}. A part swept more than once keeps its newest run (file names start
    with a timestamp). Parts come out in the order of data/thermistors.json."""
    newest = {}
    for path in sorted(paths, key=lambda p: Path(p).name):
        for part, rows in group_by_part(load_rows(path)).items():
            newest[part] = rows
    order = [e["name"] for e in json.loads((ROOT / "data" / "thermistors.json").read_text())["thermistors"]]
    rank = {name: i for i, name in enumerate(order)}
    return dict(sorted(newest.items(), key=lambda item: rank.get(item[0], len(rank))))


def short_name(name):
    return name.split(" (")[0]


def tolerance_pct(target):
    """The calibration goal as a percentage of the target."""
    return 100.0 * max(2.0, 0.001 * target) / target


def _style(ax, xlabel, ylabel, title):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    ax.set_xlabel(xlabel, color=INK_2, fontsize=9)
    ax.set_ylabel(ylabel, color=INK_2, fontsize=9)
    ax.tick_params(colors=INK_2, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)


def _figure(plt, title):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), facecolor=SURFACE)
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, color=INK)
    return fig, axes


def plot_resistance(rows, out, title="Resistance accuracy"):
    import matplotlib.pyplot as plt
    kind = kind_of(rows)
    fig, (left, right) = _figure(plt, title)
    targets = sorted({r["target"] for r in rows})
    lo, hi = min(targets) * 0.8, max(targets) * 1.25

    left.plot([lo, hi], [lo, hi], color=INK_2, linewidth=1, linestyle="--", label="Ideal")
    if kind == "calibrate":
        before, after = before_after(rows)
        series = [("Before calibration", before, SERIES[1]), ("After calibration", after, SERIES[0])]
    else:
        series = [("Measured", rows, SERIES[0])]
    for label, data, color in series:
        left.plot([r["target"] for r in data], [r["reading"] for r in data], "o", color=color,
                  markersize=6, markeredgecolor=SURFACE, markeredgewidth=1.2, label=label)
        right.plot([r["target"] for r in data], [r["error_pct"] for r in data], "o-", color=color,
                   markersize=6, linewidth=1.5, markeredgecolor=SURFACE, markeredgewidth=1.2, label=label)
    _style(left, "Target resistance (ohm)", "Meter reading (ohm)", "Reading against target")
    left.set_xscale("log")
    left.set_yscale("log")
    left.legend(frameon=False, fontsize=8, loc="upper left")

    band = [tolerance_pct(t) for t in targets]
    right.fill_between(targets, [-b for b in band], band, color=GRID, alpha=0.7, linewidth=0,
                       label="Goal: 2 ohm or 0.1%")
    right.axhline(0, color=INK_2, linewidth=0.8)
    _style(right, "Target resistance (ohm)", "Error (%)", "Error against target")
    right.set_xscale("log")
    right.legend(frameon=False, fontsize=8, loc="best")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return Path(out)


def plot_thermistors(rows, out, title="Thermistor emulation"):
    import matplotlib.pyplot as plt
    data = json.loads((ROOT / "data" / "thermistors.json").read_text())
    entries = {e["name"]: e for e in data["thermistors"]}
    fig, (left, right) = _figure(plt, title)

    for index, (name, part_rows) in enumerate(group_by_part(rows).items()):
        color = SERIES[index % len(SERIES)]
        temps = [r["temp_c"] for r in part_rows]
        lo, hi = min(temps), max(temps)
        pad = 0.05 * (hi - lo or 1)
        if name in entries:
            entry = entries[name]
            part_lo = float(entry.get("min_c", lo - pad)) if "vishay" in entry else lo - pad
            part_hi = float(entry.get("max_c", hi + pad)) if "vishay" in entry else hi + pad
            start, stop = max(lo - pad, part_lo), min(hi + pad, part_hi)
            span = [start + (stop - start) * i / 200 for i in range(201)]
            left.plot(span, [bench.expected_resistance(entries[name], t, data["materials"]) for t in span],
                      color=color, linewidth=1.4, alpha=0.9)
        left.plot(temps, [r["reading"] for r in part_rows], "o", color=color, markersize=6,
                  markeredgecolor=SURFACE, markeredgewidth=1.2, label=short_name(name))
        right.plot(temps, [r["error_pct"] for r in part_rows], "o-", color=color, markersize=6,
                   linewidth=1.5, markeredgecolor=SURFACE, markeredgewidth=1.2, label=short_name(name))
    _style(left, "Temperature (C)", "Resistance (ohm)", "Datasheet curve (line) and measured (points)")
    left.set_yscale("log")
    left.legend(frameon=False, fontsize=8)
    right.axhline(0, color=INK_2, linewidth=0.8)
    _style(right, "Temperature (C)", "Error against datasheet (%)", "Error against datasheet")
    right.legend(frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return Path(out)


# Where an error label may go, in the order tried: (dx, dy in points, horizontal, vertical alignment).
# These curves fall to the right, so the areas above-right and below-left of a point are clear;
# above-left and below-right are where the line runs.
_LABEL_SLOTS = [(6, 7, "left", "bottom"), (-6, -7, "right", "top"),
                (6, 21, "left", "bottom"), (-6, -21, "right", "top"),
                (6, 35, "left", "bottom"), (-6, -35, "right", "top"),
                (6, 49, "left", "bottom"), (-6, -49, "right", "top")]


def _place_labels(fig, ax, rows):
    """Error label beside each point, in the first slot whose measured on-screen box misses every label
    already placed and stays inside the axes. Slots beyond the first two get a thin leader line."""
    renderer = fig.canvas.get_renderer()
    inside = ax.get_window_extent(renderer)
    placed = []
    for r in rows:
        for index, (dx, dy, ha, va) in enumerate(_LABEL_SLOTS):
            note = ax.annotate(
                error_label(r["error_pct"]), (r["temp_c"], r["reading"]), textcoords="offset points",
                xytext=(dx, dy), ha=ha, va=va, fontsize=8, color=INK,
                fontweight="bold" if abs(r["error_pct"]) >= 1.0 else "normal",
                arrowprops=dict(arrowstyle="-", color=INK_2, linewidth=0.5, shrinkA=0, shrinkB=3)
                if index > 1 else None)
            box = note.get_window_extent(renderer).expanded(1.1, 1.3)
            fits = inside.x0 <= box.x0 and box.x1 <= inside.x1 + 40 and inside.y0 <= box.y0 and box.y1 <= inside.y1
            if index == len(_LABEL_SLOTS) - 1 or (fits and not any(box.overlaps(o) for o in placed)):
                placed.append(box)
                break
            note.remove()


def plot_parts(parts, out, title="Thermistor emulation: datasheet curve, measured points, error"):
    """One panel per part: the datasheet curve, the measured points, and the error at each point."""
    import matplotlib.pyplot as plt
    data = json.loads((ROOT / "data" / "thermistors.json").read_text())
    entries = {e["name"]: e for e in data["thermistors"]}
    columns = 3 if len(parts) > 2 else len(parts)
    rows_n = -(-len(parts) // columns)
    fig, axes = plt.subplots(rows_n, columns, figsize=(5.6 * columns, 4.6 * rows_n), facecolor=SURFACE,
                             squeeze=False)
    fig.suptitle(title, x=0.01, ha="left", fontsize=14, color=INK)
    flat = list(axes.flat)
    for ax, (name, rows) in zip(flat, parts.items()):
        temps = [r["temp_c"] for r in rows]
        lo, hi = min(temps), max(temps)
        pad = 0.06 * (hi - lo or 1)
        if name in entries:
            entry = entries[name]
            start, stop = lo - pad, hi + pad
            if "vishay" in entry:
                start, stop = max(start, float(entry.get("min_c", start))), min(stop, float(entry.get("max_c", stop)))
            span = [start + (stop - start) * i / 240 for i in range(241)]
            ax.plot(span, [bench.expected_resistance(entry, t, data["materials"]) for t in span],
                    color=INK_2, linewidth=1.3, label="Datasheet curve", zorder=2)
        ax.plot(temps, [r["reading"] for r in rows], "o", color=SERIES[0], markersize=6.5,
                markeredgecolor=SURFACE, markeredgewidth=1.2, label="Measured", zorder=3)
        stats = summarize(rows)
        _style(ax, "Temperature (C)", "Resistance (ohm)", short_name(name))
        ax.set_yscale("log")
        ax.margins(x=0.08, y=0.12)
        ax.text(0.97, 0.96, f"mean {stats['mean_abs_pct']:.2f}%   worst {stats['worst_pct']:+.2f}%",
                transform=ax.transAxes, ha="right", va="top", fontsize=8.5, color=INK_2)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    for ax, rows in zip(flat, parts.values()):
        _place_labels(fig, ax, rows)
    for ax in flat[len(parts):]:
        ax.axis("off")
    if len(flat) > len(parts):
        note = flat[len(parts)]
        h, l = flat[0].get_legend_handles_labels()
        note.legend(h, l, loc="upper left", frameon=False, fontsize=10)
        note.text(0.0, 0.55, "Number beside each point: measured minus\ndatasheet, as a percent of the datasheet.\n"
                  "Bold: 1% or more.", transform=note.transAxes, fontsize=9, color=INK_2, va="top")
    fig.savefig(out, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return Path(out)


def make_figures(paths, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs, thermistor_rows = [], []
    for path in paths:
        rows = load_rows(path)
        if not rows:
            print(f"{path}: no rows, skipped")
            continue
        kind = kind_of(rows)
        stats = summarize(rows, after_only=kind == "calibrate")
        print(f"{Path(path).name}: {stats['points']} points, worst {stats['worst_pct']:+.2f}%, "
              f"mean {stats['mean_abs_pct']:.2f}%" + (" (after calibration)" if kind == "calibrate" else ""))
        if kind == "thermistor":
            thermistor_rows += rows
        else:
            outputs.append(plot_resistance(rows, out_dir / f"{Path(path).stem}.png",
                                           "Resistance accuracy after calibration" if kind == "calibrate"
                                           else "Resistance accuracy"))
    if thermistor_rows:
        outputs.append(plot_thermistors(thermistor_rows, out_dir / "thermistors.png"))
        thermistor_paths = [p for p in paths if "part" in (load_rows(p) or [{}])[0]]
        outputs.append(plot_parts(latest_per_part(thermistor_paths), out_dir / "thermistors_per_part.png"))
    return outputs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "figures")
    args = parser.parse_args(argv)
    try:
        outputs = make_figures(args.csv, args.out)
    except ImportError:
        print("matplotlib is missing. Run: uv run --with matplotlib python3 tools/plot_results.py ...")
        return 1
    for path in outputs:
        print(f"Wrote {path}")
    return 0 if outputs else 1


if __name__ == "__main__":
    sys.exit(main())
