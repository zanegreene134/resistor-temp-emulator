"""The thermistor list lives in data/thermistors.json; tools/gen_thermistors.py
turns it into src/thermistor_data.inc. These tests cover the generator and
check its output against the datasheet table values copied by hand."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gen_thermistors as gen  # noqa: E402
from test_thermistor_profiles import PROFILES, SOURCE  # noqa: E402

MATERIAL_A_R25 = 10000


def test_generated_file_matches_the_json(report):
    result = subprocess.run([sys.executable, str(ROOT / "tools" / "gen_thermistors.py"), "--check"],
                            capture_output=True, text=True, cwd=ROOT)
    passed = result.returncode == 0
    report(
        name="thermistor_data_up_to_date",
        input_value="data/thermistors.json vs src/thermistor_data.inc",
        expected="the .inc is exactly what the generator makes from the JSON",
        found="in sync" if passed else result.stdout.strip() + result.stderr.strip(),
        source="Run: python3 tools/gen_thermistors.py",
        passed=passed,
    )
    assert passed, result.stdout + result.stderr


@pytest.mark.parametrize("index", range(5))
def test_equation_agrees_with_the_printed_datasheet_table(index, report):
    _, _, r25, points = PROFILES[index]
    material = "A" if index < 3 else "C"
    constants = gen.load_json()["materials"][material]
    worst = max(abs(gen.vishay_resistance(constants, r25, t) / r - 1) for t, r in points)
    # 33k and 47k are printed to 4 digits of kOhm, so their tables carry that rounding.
    limit = 0.0015 if index >= 3 else 0.0005
    passed = worst <= limit
    report(
        name=f"vishay_equation_{PROFILES[index][0]}k",
        input_value=f"{len(points)} datasheet table points",
        expected=f"within {limit * 100:.2f}% of the printed table",
        found=f"worst {worst * 100:.3f}%",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_equation_is_continuous_at_25_c():
    constants = gen.load_json()["materials"]["A"]
    below = gen.vishay_resistance(constants, 10000, 24.999)
    above = gen.vishay_resistance(constants, 10000, 25.001)
    assert below == pytest.approx(10000, rel=1e-3) and above == pytest.approx(10000, rel=1e-3)


def test_expand_uses_one_degree_steps_for_equation_parts():
    temps, ohms = gen.expand({"name": "x", "vishay": {"r25": 10000, "material": "A"},
                              "min_c": -40, "max_c": 125})
    assert temps[0] == -40 and temps[-1] == 125 and len(temps) == 166
    assert all(b < a for a, b in zip(ohms, ohms[1:]))


def test_expand_passes_table_points_through():
    pts = [[0, 30000], [25, 10000], [60, 2500], [100, 700]]
    temps, ohms = gen.expand({"name": "x", "table": pts})
    assert list(zip(temps, ohms)) == [tuple(p) for p in pts]


@pytest.mark.parametrize("entry", [
    {"name": "no data"},
    {"name": "both", "table": [[0, 3], [1, 2]], "vishay": {"r25": 1, "material": "A"}},
    {"name": "bad material", "vishay": {"r25": 10000, "material": "Z"}},
    {"name": "one point", "table": [[0, 3]]},
    {"name": "temps out of order", "table": [[10, 3], [0, 2]]},
    {"name": "resistance rises", "table": [[0, 3], [10, 5]]},
    {"name": "negative ohms", "table": [[0, 3], [10, -5]]},
    {"table": [[0, 3], [10, 2]]},
])
def test_bad_entries_are_refused_with_a_clear_error(entry):
    with pytest.raises(ValueError):
        gen.expand(entry)


def test_duplicate_names_are_refused():
    good = {"name": "same", "table": [[0, 3], [10, 2]]}
    with pytest.raises(ValueError):
        gen.render({"materials": {}, "thermistors": [good, dict(good)]})


def test_removing_an_entry_removes_it_from_the_output():
    data = gen.load_json()
    full = gen.render(data)
    data["thermistors"] = data["thermistors"][:-1]
    shorter = gen.render(data)
    assert "NTCLE100E3473" in full and "NTCLE100E3473" not in shorter
    assert "kProfileCount = 5" in full and "kProfileCount = 4" in shorter
