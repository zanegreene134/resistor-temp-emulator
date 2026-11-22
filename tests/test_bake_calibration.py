import subprocess
import sys
from pathlib import Path

import pytest
from resistor_emulator import Calibration

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bake_calibration as bake  # noqa: E402

GOOD = "cal1 24.500 5 916.000 1000.000 5000.000 5040.000 9936.000 10000.000 49944.000 50000.000 101077.000 101135.000"


def test_checked_in_defaults_are_in_sync_with_the_text_file(report):
    result = subprocess.run([sys.executable, str(ROOT / "tools" / "bake_calibration.py"), "--check"],
                            capture_output=True, text=True, cwd=ROOT)
    passed = result.returncode == 0
    report(
        name="calibration_defaults_up_to_date",
        input_value="data/calibration.txt vs src/calibration_defaults.inc",
        expected="the .inc is exactly what the baker makes from the text file",
        found="in sync" if passed else result.stdout + result.stderr,
        source="Run: python3 tools/bake_calibration.py",
        passed=passed,
    )
    assert passed, result.stdout + result.stderr


def test_the_baked_calibration_loads_in_the_firmware(report):
    text = (ROOT / "data" / "calibration.txt").read_text().strip()
    cal = Calibration()
    passed = cal.load(text) and cal.point_count() == len(bake.parse(text)[1])
    report(
        name="baked_calibration_loads",
        input_value="data/calibration.txt",
        expected="the firmware's own loader accepts it and keeps every point",
        found=f"{cal.point_count()} points, floor {cal.floor_ohms():.1f} ohm",
        source="Same parser rules in Python and C++",
        passed=passed,
    )
    assert passed


def test_the_baked_calibration_never_asks_for_less_as_the_target_rises():
    text = (ROOT / "data" / "calibration.txt").read_text().strip()
    cal = Calibration()
    assert cal.load(text)
    desired = [cal.floor_ohms() * (101000.0 / cal.floor_ohms()) ** (i / 800) for i in range(801)]
    req = [cal.request_for(d) for d in desired]
    assert all(b >= a for a, b in zip(req, req[1:]))


def test_parse_reads_the_offset_and_points():
    offset, points = bake.parse(GOOD)
    assert offset == 24.5 and points == [(916.0, 1000.0), (5000.0, 5040.0), (9936.0, 10000.0),
                                         (49944.0, 50000.0), (101077.0, 101135.0)]


@pytest.mark.parametrize("text", [
    "", "garbage", "cal2 1 1 1 1", "cal1 24 0", "cal1 24 2 1 1",
    "cal1 24 2 100 100 50 200", "cal1 24 2 100 100 200 90", "cal1 999 1 100 100", "cal1 24 1 nan 5",
    "cal1 24 49 " + " ".join(f"{100 + i} {100 + i}" for i in range(49)), GOOD + " 7",
])
def test_bad_text_is_refused(text):
    with pytest.raises(ValueError):
        bake.parse(text)


def test_everything_the_baker_accepts_the_firmware_accepts():
    cal = Calibration()
    assert cal.load(GOOD)
    assert cal.floor_ohms() == pytest.approx(135.0 - 24.5)


def test_render_has_the_arrays_the_firmware_includes():
    out = bake.render(GOOD)
    assert "kDefaultOffsetOhms = 24.5" in out and "kDefaultPoints = 5" in out
    assert "kDefaultMeasured[]" in out and "kDefaultNominal[]" in out


def test_a_baked_table_round_trips_through_the_real_firmware(tmp_path):
    """Bake a table, build the library with it, and a new Calibration() must use it."""
    text = "cal1 40.000 3 1500.000 1600.000 8000.000 8100.000 90000.000 90300.000"
    inc = tmp_path / "calibration_defaults.inc"
    inc.write_text(bake.render(text))
    for name in ("calibration.cpp", "calibration.h", "bindings_cal_only.cpp"):
        (tmp_path / name).write_text((ROOT / "src" / name).read_text())  # copies, so the .inc beside them is ours
    lib = tmp_path / "lib.dylib"
    subprocess.run(["g++", "-std=c++17", "-shared", "-fPIC", "-o", str(lib),
                    str(tmp_path / "calibration.cpp"), str(tmp_path / "bindings_cal_only.cpp")],
                   check=True, capture_output=True)
    import ctypes
    handle = ctypes.CDLL(str(lib))
    handle.c_calNew.restype = ctypes.c_void_p
    handle.c_calRequestFor.restype = ctypes.c_double
    handle.c_calRequestFor.argtypes = [ctypes.c_void_p, ctypes.c_double]
    cal = handle.c_calNew()
    assert handle.c_calRequestFor(cal, 8000.0) == pytest.approx(8100.0)
