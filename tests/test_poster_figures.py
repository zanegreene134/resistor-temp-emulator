import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bench  # noqa: E402
import poster_figures as pf  # noqa: E402

DATA = json.loads((ROOT / "data" / "thermistors.json").read_text())
TEN_K = DATA["thermistors"][2]


def row(temp_c, reading, part=TEN_K["name"]):
    expected = bench.expected_resistance(TEN_K, temp_c, DATA["materials"])
    return {"part": part, "temp_c": temp_c, "expected": expected, "reading": reading}


def test_a_reading_equal_to_the_datasheet_has_zero_temperature_error():
    r = row(25.0, bench.expected_resistance(TEN_K, 25.0, DATA["materials"]))
    assert pf.temperature_error_c(r, TEN_K, DATA["materials"]) == pytest.approx(0.0, abs=1e-6)


@pytest.mark.parametrize("offset", [0.5, -0.5, 1.0])
def test_the_error_is_the_temperature_whose_resistance_the_meter_read(offset, report):
    # A reading equal to the resistance at T + offset means the circuit behaves like a part at T + offset.
    set_c = 40.0
    reading = bench.expected_resistance(TEN_K, set_c + offset, DATA["materials"])
    found = pf.temperature_error_c(row(set_c, reading), TEN_K, DATA["materials"])
    passed = found == pytest.approx(offset, abs=1e-3)
    report(
        name=f"poster_temperature_error({offset:+.1f} C)",
        input_value="meter reading equal to the curve at 40 C plus the offset",
        expected=f"{offset:+.1f} C, hotter means lower resistance",
        found=f"{found:+.4f} C",
        source="Inverse of the datasheet equation",
        passed=passed,
    )
    assert passed


def test_a_lower_reading_than_expected_reads_as_hotter():
    r = row(40.0, bench.expected_resistance(TEN_K, 40.0, DATA["materials"]) * 0.99)
    assert pf.temperature_error_c(r, TEN_K, DATA["materials"]) > 0


def test_load_parts_keeps_only_the_named_runs_and_orders_parts_like_the_dropdown():
    runs = sorted((ROOT / "data" / "runs").glob("20261122-1[45]*-sweep-thermistor.csv"))
    parts = pf.load_parts(runs)
    assert list(parts) == [e["name"] for e in DATA["thermistors"]]
    assert all(len(rows) >= 8 for rows in parts.values())


def test_the_real_ten_k_run_stays_inside_one_degree_over_minus_20_to_100_c(report):
    runs = sorted((ROOT / "data" / "runs").glob("20261122-1[45]*-sweep-thermistor.csv"))
    ten_k = pf.load_parts(runs)[TEN_K["name"]]
    errs = [abs(pf.temperature_error_c(r, TEN_K, DATA["materials"])) for r in ten_k if -20 <= r["temp_c"] <= 100]
    passed = len(errs) >= 8 and max(errs) < 1.0
    report(
        name="poster_constraint_1_ten_k",
        input_value=f"{len(errs)} measured points, -20 to 100 C",
        expected="within the poster's +/-1 C constraint",
        found=f"worst {max(errs):.3f} C",
        source="data/runs final-calibration thermistor sweep",
        passed=passed,
    )
    assert passed


def test_resolution_is_one_fine_step_converted_to_temperature():
    assert pf.resolution_c(TEN_K, DATA["materials"], 100.0) == pytest.approx(0.197, abs=0.002)
    assert pf.resolution_c(TEN_K, DATA["materials"], 25.0) < 0.02


def test_figures_are_written_as_vector_files_and_a_print_resolution_png(tmp_path):
    pytest.importorskip("matplotlib")
    runs = sorted((ROOT / "data" / "runs").glob("20261122-1[45]*-sweep-thermistor.csv"))
    out = pf.plot_temperature_error(pf.load_parts(runs), tmp_path / "terr")
    assert {p.suffix for p in out} == {".pdf", ".svg", ".png"}
    from PIL import Image
    width, _ = Image.open(tmp_path / "terr.png").size
    assert width >= int(4.1 * 2 * 300) - 5  # 300 dpi when the 30 in template prints at 60 in


def test_the_resistance_accuracy_figure_uses_only_held_out_sweeps(tmp_path):
    pytest.importorskip("matplotlib")
    runs = [ROOT / "data" / "runs" / "20261122-144945-sweep-resistance.csv",
            ROOT / "data" / "runs" / "20261122-151217-sweep-resistance.csv"]
    out = pf.plot_resistance_error(runs, tmp_path / "rerr")
    assert {p.suffix for p in out} == {".pdf", ".svg", ".png"}


@pytest.mark.parametrize("which", ["temperature", "resistance"])
def test_no_text_is_clipped_at_any_edge_of_the_figure(which, tmp_path):
    pytest.importorskip("matplotlib")
    from PIL import Image
    import numpy as np
    runs = sorted((ROOT / "data" / "runs").glob("20261122-1[45]*-sweep-thermistor.csv"))
    if which == "temperature":
        pf.plot_temperature_error(pf.load_parts(runs), tmp_path / "f")
    else:
        pf.plot_resistance_error([ROOT / "data" / "runs" / "20261122-144945-sweep-resistance.csv"], tmp_path / "f")
    pixels = np.asarray(Image.open(tmp_path / "f.png").convert("L"))
    edge = 6  # pixels at 600 dpi
    for name, strip in (("left", pixels[:, :edge]), ("right", pixels[:, -edge:]),
                        ("top", pixels[:edge, :]), ("bottom", pixels[-edge:, :])):
        assert strip.min() > 240, f"ink touches the {name} edge, so something is cut off"
