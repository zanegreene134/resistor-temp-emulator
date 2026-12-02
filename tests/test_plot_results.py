import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import plot_results as pr  # noqa: E402

CALIBRATE_ROWS = [
    {"target": 500.0, "round": 1, "reading": 540.0, "error": 40.0, "error_pct": 8.0, "within": False},
    {"target": 500.0, "round": 2, "reading": 501.0, "error": 1.0, "error_pct": 0.2, "within": True},
    {"target": 10000.0, "round": 1, "reading": 9800.0, "error": -200.0, "error_pct": -2.0, "within": False},
    {"target": 10000.0, "round": 2, "reading": 9990.0, "error": -10.0, "error_pct": -0.1, "within": True},
]
THERM_ROWS = [
    {"part": "10k B3977 (Vishay NTCLE100E3103)", "temp_c": t, "expected": r, "reading": r * 1.004,
     "error": r * 0.004, "error_pct": 0.4}
    for t, r in [(-20.0, 96360.0), (25.0, 10000.0), (85.0, 1070.0)]
] + [
    {"part": "2.2k B3977 (Vishay NTCLE100E3222)", "temp_c": t, "expected": r, "reading": r * 0.997,
     "error": -r * 0.003, "error_pct": -0.3}
    for t, r in [(-20.0, 21199.0), (25.0, 2200.0), (85.0, 235.5)]
]


def write(path, rows):
    with open(path, "w", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


def test_kind_is_detected_from_the_columns():
    assert pr.kind_of(CALIBRATE_ROWS) == "calibrate"
    assert pr.kind_of(THERM_ROWS) == "thermistor"
    assert pr.kind_of([{"target": 1.0, "reading": 1.0}]) == "resistance"


def test_before_and_after_are_first_and_last_reading_per_target():
    before, after = pr.before_after(CALIBRATE_ROWS)
    assert [r["reading"] for r in before] == [540.0, 9800.0]
    assert [r["reading"] for r in after] == [501.0, 9990.0]


def test_load_rows_converts_numbers_and_flags(tmp_path):
    path = write(tmp_path / "c.csv", [{**r, "within": r["within"]} for r in CALIBRATE_ROWS])
    rows = pr.load_rows(path)
    assert rows[0]["target"] == 500.0 and rows[0]["within"] is False and rows[1]["within"] is True


def test_group_by_part_keeps_the_order_parts_first_appear():
    groups = pr.group_by_part(THERM_ROWS)
    assert list(groups) == ["10k B3977 (Vishay NTCLE100E3103)", "2.2k B3977 (Vishay NTCLE100E3222)"]
    assert [r["temp_c"] for r in groups["2.2k B3977 (Vishay NTCLE100E3222)"]] == [-20.0, 25.0, 85.0]


def test_short_part_name_drops_the_vishay_part_number():
    assert pr.short_name("10k B3977 (Vishay NTCLE100E3103)") == "10k B3977"
    assert pr.short_name("my part") == "my part"


def test_tolerance_band_is_two_ohm_or_a_tenth_of_a_percent():
    assert pr.tolerance_pct(100.0) == pytest.approx(2.0)
    assert pr.tolerance_pct(100000.0) == pytest.approx(0.1)


def test_figures_are_written_as_png_files(tmp_path):
    pytest.importorskip("matplotlib")
    cal = write(tmp_path / "cal.csv", CALIBRATE_ROWS)
    therm = write(tmp_path / "therm.csv", THERM_ROWS)
    outputs = pr.make_figures([cal, therm], tmp_path / "figs")
    assert len(outputs) == 3
    for path in outputs:
        assert path.suffix == ".png" and path.stat().st_size > 8000


def test_unknown_or_empty_files_are_reported_not_crashed(tmp_path):
    pytest.importorskip("matplotlib")
    empty = tmp_path / "empty.csv"
    empty.write_text("target,reading\n")
    assert pr.make_figures([empty], tmp_path / "figs") == []


def test_summary_reports_worst_and_mean_error_per_run():
    s = pr.summarize(THERM_ROWS)
    assert s["points"] == 6 and s["worst_pct"] == pytest.approx(0.4) and s["mean_abs_pct"] == pytest.approx(0.35)
    after = pr.summarize(CALIBRATE_ROWS, after_only=True)
    assert after["points"] == 2 and after["worst_pct"] == pytest.approx(0.2)


def test_error_labels_show_the_sign_and_two_decimals():
    assert pr.error_label(0.184) == "+0.18%"
    assert pr.error_label(-1.005) == "-1.00%"
    assert pr.error_label(0.0) == "0.00%"
    assert pr.error_label(-0.004) == "0.00%"


def test_latest_run_per_part_wins_when_a_part_was_swept_twice(tmp_path):
    old = write(tmp_path / "20261122-100000-sweep-thermistor.csv", [dict(r, error_pct=9.0) for r in THERM_ROWS])
    new = write(tmp_path / "20261122-110000-sweep-thermistor.csv", THERM_ROWS[:3])
    parts = pr.latest_per_part([new, old])
    ten_k = parts["10k B3977 (Vishay NTCLE100E3103)"]
    assert len(ten_k) == 3 and all(r["error_pct"] == 0.4 for r in ten_k)
    assert len(parts["2.2k B3977 (Vishay NTCLE100E3222)"]) == 3  # only in the old run, so kept


def test_parts_come_out_in_dropdown_order(tmp_path):
    rows = list(reversed(THERM_ROWS))
    path = write(tmp_path / "20261122-100000-sweep-thermistor.csv", rows)
    assert list(pr.latest_per_part([path])) == [
        "2.2k B3977 (Vishay NTCLE100E3222)", "10k B3977 (Vishay NTCLE100E3103)"]


def test_per_part_figure_is_written(tmp_path):
    pytest.importorskip("matplotlib")
    path = write(tmp_path / "20261122-100000-sweep-thermistor.csv", THERM_ROWS)
    out = pr.plot_parts(pr.latest_per_part([path]), tmp_path / "parts.png")
    assert out.stat().st_size > 20000


def test_the_background_is_pure_white_so_the_figure_has_no_visible_edge_on_a_white_page(tmp_path):
    pytest.importorskip("matplotlib")
    from PIL import Image
    path = write(tmp_path / "20261122-100000-sweep-thermistor.csv", THERM_ROWS)
    out = pr.plot_parts(pr.latest_per_part([path]), tmp_path / "parts.png")
    image = Image.open(out).convert("RGB")
    w, h = image.size
    corners = [image.getpixel(p) for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 2))]
    assert corners == [(255, 255, 255)] * 5
    # and inside the plot area, away from the lines: the axes background too
    inside = image.getpixel((int(w * 0.5), int(h * 0.5)))
    assert inside[0] >= 250 and inside[1] >= 250 and inside[2] >= 250
