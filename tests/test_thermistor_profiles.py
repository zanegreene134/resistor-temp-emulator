import math
from pathlib import Path

import pytest
from resistor_emulator import (
    thermistor_profile_count, thermistor_profile_name, thermistor_resistance,
    thermistor_temp_range,
)

SOURCE = "Vishay NTCLE100E3 datasheet (doc 29049, rev 07-May-2025), R-T tables"

FLOOR_OHMS = 98.0        # bench 2026-10-31, both codes at 0
CEILING_OHMS = 101077.0  # bench 2026-10-31, both codes at max

# name fragment, B25/85 from the datasheet, R25, and values copied by hand
# from the printed table: (temp C, ohms)
PROFILES = [
    ("2.2", 3977.0, 2200.0, [(-40, 73061), (-20, 21199), (0, 7162), (85, 235.5), (100, 149.0), (125, 74.52)]),
    ("4.7", 3977.0, 4700.0, [(-40, 156084), (-20, 45288), (0, 15300), (85, 503.0), (100, 318.3), (125, 159.2)]),
    ("10", 3977.0, 10000.0, [(-40, 332094), (-20, 96358), (0, 32554), (85, 1070), (100, 677.3), (125, 338.7)]),
    ("33", 4090.0, 33000.0, [(-40, 1116000), (-20, 325900), (0, 109400), (100, 2062), (125, 1002)]),
    ("47", 4090.0, 47000.0, [(-40, 1589000), (-20, 464100), (0, 155800), (100, 2936), (125, 1427)]),
]


def test_five_profiles_in_the_order_of_the_team_list(report):
    names = [thermistor_profile_name(i) for i in range(thermistor_profile_count())]
    passed = len(names) == 5 and all(p[0] in n for p, n in zip(PROFILES, names))
    report(
        name="profile_list",
        input_value="profile names",
        expected="2.2k, 4.7k, 10k, 33k, 47k in that order",
        found=str(names),
        source="imports/Possible NTC thermistors to emulate.pdf",
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("index", range(5))
def test_matches_datasheet_table_points(index, report):
    frag, _, _, points = PROFILES[index]
    worst = max(abs(thermistor_resistance(index, t) - r) / r for t, r in points)
    passed = worst <= 0.002
    report(
        name=f"profile_{frag}k_table_points",
        input_value=f"{len(points)} table points",
        expected="within 0.2% of the datasheet resistance",
        found=f"worst error {worst * 100:.3f}%",
        source=SOURCE,
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("index", range(5))
def test_beta_from_the_curve_matches_the_datasheet_b_value(index, report):
    frag, beta, _, _ = PROFILES[index]
    r25 = thermistor_resistance(index, 25.0)
    r85 = thermistor_resistance(index, 85.0)
    found = math.log(r25 / r85) / (1 / 298.15 - 1 / 358.15)
    passed = abs(found - beta) <= beta * 0.005
    report(
        name=f"profile_{frag}k_beta",
        input_value="R(25 C) and R(85 C)",
        expected=f"B25/85 = {beta} K within 0.5%",
        found=f"{found:.0f} K",
        source=SOURCE,
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("index", range(5))
def test_r25_is_the_nominal_value(index):
    assert thermistor_resistance(index, 25.0) == pytest.approx(PROFILES[index][2], rel=1e-4)


@pytest.mark.parametrize("index", range(5))
def test_resistance_strictly_falls_as_temperature_rises(index, report):
    temps = [-40 + 0.5 * i for i in range(0, 331)]
    values = [thermistor_resistance(index, t) for t in temps]
    passed = all(b < a for a, b in zip(values, values[1:]))
    report(
        name=f"profile_{PROFILES[index][0]}k_monotonic",
        input_value="-40 C to 125 C in 0.5 C steps",
        expected="strictly decreasing",
        found="strictly decreasing" if passed else "order reversed somewhere",
        source="NTC definition",
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("index", range(5))
def test_between_table_points_stays_near_the_beta_model(index):
    _, beta, r25, _ = PROFILES[index]
    for t in (7.3, 33.3, 61.7, 77.7):
        model = r25 * math.exp(beta * (1 / (t + 273.15) - 1 / 298.15))
        assert thermistor_resistance(index, t) == pytest.approx(model, rel=0.05)


# Reachable window per profile, from where the datasheet table crosses the bench
# floor and ceiling. The team PDF claims -40..115 (2.2k), -31..120 (4.7k),
# -25..125 (10k), 3..125 (33k), 9..125 (47k). Only the 10k cold end is off:
# the table reaches the 101 kOhm ceiling at about -20.8 C, not -25 C.
@pytest.mark.parametrize("index,lo,hi", [
    (0, -40.0, 115.0),
    (1, -33.5, 125.0),
    (2, -20.5, 125.0),
    (3, 1.0, 125.0),
    (4, 8.0, 125.0),
])
def test_reachable_temperature_range(index, lo, hi, report):
    ok, found_lo, found_hi = thermistor_temp_range(index, FLOOR_OHMS, CEILING_OHMS)
    passed = ok and abs(found_lo - lo) <= 1.0 and abs(found_hi - hi) <= 1.0
    report(
        name=f"profile_{PROFILES[index][0]}k_range",
        input_value=f"reachable {FLOOR_OHMS:.0f} to {CEILING_OHMS:.0f} Ω, operating -40 to 125 C",
        expected=f"{lo} C to {hi} C (±1)",
        found=f"{found_lo:.1f} C to {found_hi:.1f} C",
        source=SOURCE + "; bench floor and ceiling 2026-10-31",
        passed=passed,
    )
    assert passed


def test_range_ends_land_on_the_reachable_limits():
    for i in range(5):
        _, lo, hi = thermistor_temp_range(i, FLOOR_OHMS, CEILING_OHMS)
        assert thermistor_resistance(i, lo) <= CEILING_OHMS + 1
        assert thermistor_resistance(i, hi) >= FLOOR_OHMS - 1
        if lo > -40.0:
            assert thermistor_resistance(i, lo) == pytest.approx(CEILING_OHMS, rel=1e-3)
        if hi < 125.0:
            assert thermistor_resistance(i, hi) == pytest.approx(FLOOR_OHMS, rel=1e-3)


def test_unknown_profile_reports_not_ok():
    assert thermistor_temp_range(9, FLOOR_OHMS, CEILING_OHMS)[0] is False
    assert thermistor_profile_name(9) == ""


@pytest.mark.parametrize("index", range(5))
def test_firmware_matches_the_vishay_equation_between_table_points(index, report):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import gen_thermistors as gen
    _, _, r25, _ = PROFILES[index]
    constants = gen.load_json()["materials"]["A" if index < 3 else "C"]
    lo, hi = thermistor_temp_range(index, 98.0, 101077.0)[1:]
    temps = [lo + (hi - lo) * i / 400 for i in range(401)]
    worst = max(abs(thermistor_resistance(index, t) / gen.vishay_resistance(constants, r25, t) - 1)
                for t in temps)
    passed = worst <= 0.0002
    report(
        name=f"profile_{PROFILES[index][0]}k_vs_equation",
        input_value="401 temperatures across the reachable span",
        expected="within 0.02% of the datasheet equation",
        found=f"worst {worst * 100:.4f}%",
        source=SOURCE,
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("index", range(5))
@pytest.mark.parametrize("temp_c", [-30.0, 0.0, 25.0, 60.0, 110.0])
def test_temperature_from_resistance_round_trips(index, temp_c, report):
    from resistor_emulator import thermistor_temp_at_resistance
    lo, hi = thermistor_temp_range(index, 98.0, 101077.0)[1:]
    if not lo <= temp_c <= hi:
        pytest.skip("outside this part's reachable span")
    found = thermistor_temp_at_resistance(index, thermistor_resistance(index, temp_c))
    passed = abs(found - temp_c) <= 0.001
    report(
        name=f"temp_from_resistance({PROFILES[index][0]}k, {temp_c} C)",
        input_value=f"resistance at {temp_c} C",
        expected=f"{temp_c} C within 0.001 C",
        found=f"{found:.4f} C",
        source="Inverse of the same curve",
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("index", range(5))
def test_temperature_from_resistance_clamps_to_the_span_ends(index):
    import json
    from resistor_emulator import thermistor_temp_at_resistance
    entry = json.loads((Path(__file__).resolve().parent.parent / "data" / "thermistors.json").read_text())["thermistors"][index]
    assert thermistor_temp_at_resistance(index, 1e9) == pytest.approx(entry["min_c"], abs=1e-6)
    assert thermistor_temp_at_resistance(index, 0.001) == pytest.approx(entry["max_c"], abs=1e-6)


def test_temperature_from_resistance_bad_profile_is_zero():
    from resistor_emulator import thermistor_temp_at_resistance
    assert thermistor_temp_at_resistance(9, 1000.0) == 0.0
