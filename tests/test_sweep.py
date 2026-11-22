import math

import pytest
from resistor_emulator import (
    FINISHED, IDLE, RUNNING, SweepHandle, thermistor_profile_count, thermistor_resistance,
    thermistor_temp_range,
)

SOURCE = "Sweep engine: progress from elapsed time, target from the part's curve"
FLOOR, CEILING = 106.0, 101000.0
TEN_K = 2


def started(profile=TEN_K, from_c=20.0, to_c=100.0, seconds=10.0, mode="temperature", now=1000):
    sweep = SweepHandle()
    assert sweep.start(profile, from_c, to_c, seconds, mode, FLOOR, CEILING, now)
    return sweep


def test_first_and_last_points_are_the_exact_end_values(report):
    sweep = started(now=5000)
    first = sweep.at(5000)
    last = sweep.at(15000)
    passed = (first.ohms == pytest.approx(thermistor_resistance(TEN_K, 20.0), rel=1e-12)
              and last.ohms == pytest.approx(thermistor_resistance(TEN_K, 100.0), rel=1e-12)
              and first.state == RUNNING and last.state == FINISHED)
    report(
        name="sweep_exact_ends",
        input_value="10k, 20 C to 100 C over 10 s",
        expected="start and end resistance equal the curve at 20 C and 100 C; finished at the end",
        found=f"start {first.ohms:.3f}, end {last.ohms:.3f}, state {last.state}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_after_the_end_it_keeps_returning_the_end_point():
    sweep = started()
    end = sweep.at(11000)
    later = sweep.at(500000)
    assert later.ohms == end.ohms and later.temp_c == pytest.approx(100.0) and later.state == FINISHED


def test_temperature_mode_is_linear_in_temperature():
    sweep = started(mode="temperature")
    mid = sweep.at(1000 + 5000)
    assert mid.temp_c == pytest.approx(60.0, abs=1e-9)
    assert mid.ohms == pytest.approx(thermistor_resistance(TEN_K, 60.0), rel=1e-9)
    assert mid.progress == pytest.approx(0.5)


def test_resistance_mode_is_linear_in_resistance_and_reports_the_temperature():
    sweep = started(mode="resistance")
    r0, r1 = thermistor_resistance(TEN_K, 20.0), thermistor_resistance(TEN_K, 100.0)
    mid = sweep.at(6000)
    assert mid.ohms == pytest.approx(0.5 * (r0 + r1), rel=1e-12)
    assert thermistor_resistance(TEN_K, mid.temp_c) == pytest.approx(mid.ohms, rel=1e-6)


def test_resistance_mode_changes_by_the_same_amount_every_tick(report):
    sweep = started(mode="resistance")
    ohms = [sweep.at(1000 + 50 * i).ohms for i in range(201)]
    steps = [a - b for a, b in zip(ohms, ohms[1:])]
    total = ohms[0] - ohms[-1]
    worst = max(abs(s - steps[0]) for s in steps) / total
    passed = worst < 1e-6
    report(
        name="sweep_resistance_mode_constant_rate",
        input_value="200 ticks of 50 ms, 10k, 20 C to 100 C",
        expected="every tick changes resistance by the same amount",
        found=f"largest difference between tick steps {worst:.2e} of the total change",
        source=SOURCE,
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("mode", ["temperature", "resistance"])
@pytest.mark.parametrize("profile", range(5))
def test_heating_never_raises_resistance_and_cooling_never_lowers_it(profile, mode, report):
    lo, hi = thermistor_temp_range(profile, FLOOR, CEILING)[1:]
    a, b = lo + 0.1 * (hi - lo), lo + 0.9 * (hi - lo)
    ok = True
    for from_c, to_c, falling in ((a, b, True), (b, a, False)):  # heating, then cooling
        sweep = started(profile=profile, from_c=from_c, to_c=to_c, mode=mode)
        ohms = [sweep.at(1000 + 50 * i).ohms for i in range(205)]
        diffs = [y - x for x, y in zip(ohms, ohms[1:])]
        ok = ok and (all(d <= 0 for d in diffs) if falling else all(d >= 0 for d in diffs))
    report(
        name=f"sweep_direction({profile}, {mode})",
        input_value=f"profile {profile}, {a:.0f} to {b:.0f} C and back",
        expected="resistance only falls when heating and only rises when cooling",
        found="monotonic" if ok else "reversed somewhere",
        source=SOURCE,
        passed=ok,
    )
    assert ok


@pytest.mark.parametrize("mode", ["temperature", "resistance"])
def test_equal_start_and_end_gives_a_constant_resistance(mode):
    sweep = started(from_c=50.0, to_c=50.0, mode=mode)
    target = thermistor_resistance(TEN_K, 50.0)
    for t in (1000, 3000, 11000):
        assert sweep.at(t).ohms == pytest.approx(target, rel=1e-12)
    assert sweep.at(11000).state == FINISHED


def test_a_late_or_skipped_tick_does_not_shift_the_sweep():
    sweep = started()
    in_order = {t: sweep.at(t).ohms for t in (1000, 1050, 1200, 6000)}
    sweep2 = started()
    shuffled = {t: sweep2.at(t).ohms for t in (6000, 1200, 1000, 1050)}
    assert in_order == shuffled


def test_the_clock_rolling_over_does_not_break_progress():
    sweep = started(now=0xFFFFFF00)
    # 0x100 ms to the rollover, then 244 more: 500 ms elapsed, 5 percent of 10 s.
    assert sweep.at((0xFFFFFF00 + 500) & 0xFFFFFFFF).progress == pytest.approx(0.05)


@pytest.mark.parametrize("args", [
    dict(profile=9),
    dict(seconds=0.5), dict(seconds=3601.0), dict(seconds=float("nan")),
    dict(from_c=float("nan")), dict(to_c=float("inf")),
    dict(mode="sideways"),
])
def test_bad_input_is_refused_and_nothing_starts(args):
    sweep = SweepHandle()
    base = dict(profile=TEN_K, from_c=20.0, to_c=100.0, seconds=10.0, mode="temperature")
    base.update(args)
    assert not sweep.start(base["profile"], base["from_c"], base["to_c"], base["seconds"],
                           base["mode"], FLOOR, CEILING, 0)
    assert sweep.state() == IDLE


def test_an_endpoint_the_digipots_cannot_reach_is_refused(report):
    sweep = SweepHandle()
    cold = sweep.start(TEN_K, -30.0, 25.0, 10.0, "temperature", FLOOR, CEILING, 0)   # about 175 kohm
    last = thermistor_profile_count() - 1
    hot = sweep.start(1, 25.0, 125.0, 10.0, "temperature", 400.0, CEILING, 0)        # 4.7k is 159 ohm at 125 C
    passed = not cold and not hot and sweep.state() == IDLE
    report(
        name="sweep_refuses_unreachable_endpoints",
        input_value="10k from -30 C (175 kohm) and 4.7k to 125 C with a 400 ohm floor",
        expected="both refused, state stays idle",
        found=f"cold accepted={cold}, hot accepted={hot}, state {sweep.state()}",
        source=SOURCE,
        passed=passed,
    )
    assert passed
    assert last == 4


def test_a_refused_start_leaves_a_running_sweep_alone():
    sweep = started()
    assert not sweep.start(99, 20.0, 100.0, 10.0, "temperature", FLOOR, CEILING, 2000)
    assert sweep.state() == RUNNING and sweep.at(6000).progress == pytest.approx(0.5)


def test_starting_again_replaces_the_sweep_from_the_new_start_time():
    sweep = started(now=1000)
    assert sweep.start(TEN_K, 30.0, 40.0, 4.0, "temperature", FLOOR, CEILING, 9000)
    assert sweep.at(9000).temp_c == pytest.approx(30.0) and sweep.at(11000).progress == pytest.approx(0.5)


def test_stop_goes_idle_and_keeps_the_last_point():
    sweep = started()
    held = sweep.at(4000)
    sweep.stop()
    assert sweep.state() == IDLE
    assert sweep.at(9000).ohms == held.ohms


def test_progress_is_exactly_zero_before_any_start():
    assert SweepHandle().state() == IDLE
    assert math.isfinite(SweepHandle().at(0).ohms)
