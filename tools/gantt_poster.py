#!/usr/bin/env python3
"""A simplified Gantt chart for the poster, from the team's Gantt workbook.

    uv run --with matplotlib --with openpyxl python3 tools/gantt_poster.py "../../imports/Gantt Chart.xlsx" --as-of 2026-11-29

One row per phase. Each bar is the real task dates in that phase: dark where the work is finished,
light with an outline where a task is still open, and a gap where nothing was scheduled. A diamond marks
each milestone the team set (filled when met), and a dashed line marks the as-of date. There are no
percentages, so there is nothing to explain. data/gantt_overrides.json can correct tasks finished since the
workbook was saved (each with a reason); it is empty when the workbook is current. Writes vector PDF and
SVG plus a 300 dpi (at print size) PNG to data/figures/poster/.
"""
import argparse
import datetime as dt
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAVY, TINT, INK, GRID = "#0A304E", "#C9D6E3", "#111111", "#D9DEE3"

PHASE_NAMES = {
    "1": "Project management",
    "2": "Breadboard hardware",
    "3": "Firmware",
    "4": "Web interface",
    "5": "PCB design and build",
    "6": "System integration",
    "7": "Testing and verification",
}


# The team's milestone rows (8.x) mapped to the phase they belong to.
MILESTONE_PHASE = {"8.1": "2", "8.2": "2", "8.3": "3", "8.4": "4", "8.5": "5", "8.6": "7"}


def _date(value):
    return value.date() if isinstance(value, dt.datetime) else value


def read_workbook(path):
    """Task rows from the team workbook: wbs, title, start, due, pct. Needs openpyxl."""
    import openpyxl
    sheet = openpyxl.load_workbook(path, data_only=True).worksheets[0]
    rows = []
    for row in sheet.iter_rows(min_row=1):
        wbs, title, _owner, start, due, pct = [c.value for c in row[1:7]]
        if isinstance(wbs, (int, float)):
            wbs = f"{wbs:.1f}"
        if not (isinstance(wbs, str) and "." in wbs and isinstance(start, (dt.datetime, dt.date))):
            continue
        rows.append({"wbs": wbs, "title": str(title), "start": _date(start), "due": _date(due),
                     "pct": float(pct or 0.0)})
    return rows


def load_overrides(path):
    return json.loads(Path(path).read_text())


def apply_overrides(rows, overrides):
    """A copy of rows with completion corrected for the named tasks. Unknown tasks and values
    outside 0..1 are errors, so a typo cannot quietly change the chart."""
    known = {r["wbs"] for r in rows}
    values = {k: (v["pct"] if isinstance(v, dict) else v) for k, v in overrides.items()}
    for wbs, pct in values.items():
        if wbs not in known:
            raise ValueError(f"override for {wbs}, which is not a task in the chart")
        if not (isinstance(pct, (int, float)) and math.isfinite(pct) and 0.0 <= pct <= 1.0):
            raise ValueError(f"override for {wbs} must be between 0 and 1, got {pct!r}")
    return [dict(r, pct=values.get(r["wbs"], r["pct"])) for r in rows]


def _merge(spans):
    """Overlapping spans, and spans separated only by a weekend, combined in order. A task that ends on
    Friday and the next that starts on Monday are continuous work, not a pause."""
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1] + dt.timedelta(days=3):
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def phase_rows(rows):
    """One row per phase, ordered by number: its full extent, the merged spans of finished tasks, the merged
    spans of tasks that are not complete, and its milestones as (date, met). Milestones are not rows."""
    groups, milestones = {}, {}
    for r in rows:
        if r["wbs"] in MILESTONE_PHASE:
            milestones.setdefault(MILESTONE_PHASE[r["wbs"]], []).append((r["due"], r["pct"] >= 1.0))
            continue
        phase = r["wbs"].split(".")[0]
        if phase in PHASE_NAMES:
            groups.setdefault(phase, []).append(r)
    out = []
    for phase in sorted(groups, key=int):
        tasks = groups[phase]
        out.append({
            "wbs": phase,
            "name": PHASE_NAMES[phase],
            "start": min(t["start"] for t in tasks),
            "end": max(t["due"] for t in tasks),
            "done": _merge([(t["start"], t["due"]) for t in tasks if t["pct"] >= 1.0]),
            "open": _merge([(t["start"], t["due"]) for t in tasks if t["pct"] < 1.0]),
            "milestones": sorted(milestones.get(phase, [])),
        })
    return out


def as_of_label(day):
    """Short date for the as-of marker, e.g. "Nov 29"."""
    return f"{day:%b} {day.day}"


def plot(phases, out_base, width_in=8.3, height_in=4.0, axis_start=None, axis_end=None, as_of=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    matplotlib.rcParams.update({
        "pdf.fonttype": 42, "svg.fonttype": "path",
        "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
    })
    axis_start = (axis_start or min(p["start"] for p in phases)).replace(day=1)  # so the first month gets its tick
    axis_end = axis_end or max(p["end"] for p in phases)
    fig, ax = plt.subplots(figsize=(width_in, height_in))
    n = len(phases)
    bar = 0.6

    def span(a, b):
        left = mdates.date2num(a)
        return left, mdates.date2num(b + dt.timedelta(days=1)) - left

    for i, p in enumerate(phases):
        y = n - 1 - i
        for a, b in p["done"]:
            left, width = span(a, b)
            ax.barh(y, width, left=left, height=bar, color=NAVY, edgecolor=NAVY, linewidth=1.0, zorder=2)
        for a, b in p["open"]:
            left, width = span(a, b)
            ax.barh(y, width, left=left, height=bar, color=TINT, edgecolor=NAVY, linewidth=1.4, zorder=3)
        for day, met in p["milestones"]:
            ax.plot(mdates.date2num(day) + 0.5, y, marker="D", markersize=11, zorder=5,
                    markerfacecolor="white" if met else TINT, markeredgecolor="white" if met else NAVY,
                    markeredgewidth=1.8 if met else 1.6)
            if met:
                ax.plot(mdates.date2num(day) + 0.5, y, marker="D", markersize=6, zorder=6, color=NAVY)
    ax.set_yticks(range(n))
    ax.set_yticklabels([p["name"] for p in reversed(phases)], fontsize=16, color=INK)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(mdates.date2num(axis_start), mdates.date2num(axis_end + dt.timedelta(days=9)))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.tick_params(axis="x", labelsize=16, colors=INK, length=0, pad=4)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    if as_of:
        x = mdates.date2num(as_of) + 0.5
        ax.axvline(x, color=INK, linewidth=1.4, linestyle="--", zorder=7)
        ax.text(x, n - 0.38, as_of_label(as_of), ha="center", va="bottom", fontsize=14, color=INK)
    handles = [Patch(facecolor=NAVY, edgecolor=NAVY, label="Done"),
               Patch(facecolor=TINT, edgecolor=NAVY, linewidth=1.4, label="Still open"),
               Line2D([], [], marker="D", linestyle="", markersize=9, markerfacecolor=NAVY,
                      markeredgecolor=NAVY, label="Milestone met")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=14,
               handlelength=1.1, columnspacing=1.6, handletextpad=0.5, bbox_to_anchor=(0.5, 0.0))
    # Fixed margins in inches: room on the left for the longest phase name, below for the month ticks
    # and the legend, and above for the as-of label.
    fig.subplots_adjust(left=2.85 / width_in, right=1 - 0.2 / width_in, bottom=0.88 / height_in,
                        top=1 - 0.5 / height_in)
    outputs = []
    for suffix in (".pdf", ".svg", ".png"):
        path = Path(f"{out_base}{suffix}")
        fig.savefig(path, dpi=600 if suffix == ".png" else None, facecolor="white")
        outputs.append(path)
    plt.close(fig)
    return outputs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "figures" / "poster" / "gantt")
    parser.add_argument("--overrides", type=Path, default=ROOT / "data" / "gantt_overrides.json")
    parser.add_argument("--no-overrides", action="store_true", help="draw the workbook exactly as it is")
    parser.add_argument("--as-of", help="date the percentages are for, e.g. 2026-11-29; printed on the chart")
    parser.add_argument("--width", type=float, default=8.3)
    parser.add_argument("--height", type=float, default=4.0)
    args = parser.parse_args(argv)
    try:
        rows = read_workbook(args.workbook)
        if not args.no_overrides:
            rows = apply_overrides(rows, load_overrides(args.overrides))
        phases = phase_rows(rows)
    except (OSError, ValueError, ImportError) as err:
        print(f"Could not build the Gantt: {err}")
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    as_of = dt.date.fromisoformat(args.as_of) if args.as_of else None
    for p in plot(phases, args.out, args.width, args.height, axis_start=dt.date(2026, 9, 7),
                  axis_end=dt.date(2026, 12, 4), as_of=as_of):
        print(f"Wrote {p}")
    for p in phases:
        still = ", ".join(f"{a:%b %d}-{b:%b %d}" for a, b in p["open"]) or "none"
        print(f"  {p['name']:<26} {p['start']:%b %d} to {p['end']:%b %d}   still open: {still}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
