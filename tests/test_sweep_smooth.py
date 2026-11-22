import pytest
from resistor_emulator import Rig, thermistor_resistance, thermistor_temp_range

SOURCE = "Sweep engine through the real controller, fixture calibration (bench 2026-10-31)"
FINE_STEP = 1000.0 / 255
COARSE_STEP = 100000.0 / 1023


def meter(row, floor=98.0, coarse_drop=47.0):
    """What a meter reads for the codes sent, on a board that behaves like the 2026-10-31 bench:
    98 ohm with both codes at 0, and the coarse chip about 47 ohm low at any code of 1 or more.
    (The model's own value for the codes jumps by that 47 ohm at the fine/coarse boundary on
    purpose, which is what makes the meter reading continuous there.)"""
    reading = floor + row.fine * FINE_STEP
    if row.coarse >= 1:
        reading += row.coarse * COARSE_STEP - coarse_drop
    return reading

CASES = [
    (2, 20.0, 100.0, 10.0),    # 10k, the main part
    (0, 25.0, 100.0, 10.0),    # 2.2k, ends near the floor
    (4, 10.0, 120.0, 12.0),    # 47k
    (1, -20.0, 90.0, 20.0),    # 4.7k, cold start
    (3, 10.0, 110.0, 8.0),     # 33k
]


@pytest.mark.parametrize("mode", ["temperature", "resistance"])
@pytest.mark.parametrize("profile,from_c,to_c,seconds", CASES)
def test_the_resistance_never_moves_against_the_sweep(profile, from_c, to_c, seconds, mode, report):
    rows = Rig().run_sweep(profile, from_c, to_c, seconds, mode)
    readings = [meter(r) for r in rows]
    diffs = [b - a for a, b in zip(readings, readings[1:])]
    ok = all(d <= 1e-9 for d in diffs) if from_c < to_c else all(d >= -1e-9 for d in diffs)
    report(
        name=f"sweep_smooth_direction(part {profile}, {mode})",
        input_value=f"part {profile}, {from_c} to {to_c} C over {seconds} s, 50 ms ticks",
        expected="the meter reading only moves one way",
        found="monotonic" if ok else "reversed somewhere",
        source=SOURCE,
        passed=ok,
    )
    assert ok


@pytest.mark.parametrize("mode", ["temperature", "resistance"])
@pytest.mark.parametrize("profile,from_c,to_c,seconds", CASES)
def test_no_tick_jumps_further_than_the_target_moved_plus_one_fine_step(profile, from_c, to_c, seconds, mode, report):
    rows = Rig().run_sweep(profile, from_c, to_c, seconds, mode)
    worst = 0.0
    for a, b in zip(rows, rows[1:]):
        excess = abs(meter(b) - meter(a)) - 1.1 * abs(b.ohms - a.ohms)
        worst = max(worst, excess)
    passed = worst <= FINE_STEP + 0.01
    report(
        name=f"sweep_smooth_step(part {profile}, {mode})",
        input_value=f"part {profile}, {from_c} to {to_c} C over {seconds} s",
        expected=f"no tick moves the meter reading more than the target moved plus {FINE_STEP:.2f} ohm",
        found=f"worst excess {worst:.2f} ohm",
        source=SOURCE,
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("mode", ["temperature", "resistance"])
def test_the_first_and_last_targets_are_the_exact_ends(mode):
    rows = Rig().run_sweep(2, 20.0, 100.0, 10.0, mode)
    assert rows[0].ohms == pytest.approx(thermistor_resistance(2, 20.0), rel=1e-12)
    assert rows[-1].ohms == pytest.approx(thermistor_resistance(2, 100.0), rel=1e-12)
    assert rows[-1].t_ms >= 10000


def test_the_sweep_holds_one_final_value_and_stops_ticking():
    rows = Rig().run_sweep(2, 20.0, 100.0, 10.0, "temperature")
    assert [r.t_ms for r in rows][:3] == [0, 50, 100]
    assert sum(1 for r in rows if r.t_ms >= 10000) == 1


def test_temperature_mode_works_hardest_where_the_thermistor_is_steepest(report):
    # A heating 10k part falls faster when cold. Constant temperature rate therefore changes
    # the coarse code on more ticks in the first half than in the second. Constant resistance
    # rate changes it about equally in both halves.
    def halves(mode):
        rows = Rig().run_sweep(2, 20.0, 100.0, 10.0, mode)
        changes = [a.t_ms for a, b in zip(rows, rows[1:]) if b.coarse != a.coarse]
        first = sum(1 for t in changes if t < 5000)
        return first, len(changes) - first
    temp_first, temp_second = halves("temperature")
    res_first, res_second = halves("resistance")
    passed = temp_first > 2 * temp_second and abs(res_first - res_second) <= 0.35 * (res_first + res_second)
    report(
        name="sweep_modes_differ_as_designed",
        input_value="10k, 20 to 100 C over 10 s, coarse-code changes per half",
        expected="temperature mode: many more in the first half; resistance mode: about equal",
        found=f"temperature {temp_first}/{temp_second}, resistance {res_first}/{res_second}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_a_sweep_that_the_calibration_makes_unreachable_is_refused():
    rig = Rig()
    assert rig.run_sweep(2, -30.0, 25.0, 10.0, "temperature") == []


def test_the_reachable_span_is_the_only_limit():
    lo, hi = thermistor_temp_range(2, 98.0, 101077.0)[1:]
    assert Rig().run_sweep(2, lo + 0.5, hi - 0.5, 5.0, "temperature") != []
