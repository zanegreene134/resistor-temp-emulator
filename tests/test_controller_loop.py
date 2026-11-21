import pytest
from resistor_emulator import Rig, thermistor_resistance, thermistor_temp_range

SOURCE = "Controller + calibration against a simulated board (bench 2026-10-31 behavior)"

FINE_STEP = 1000.0 / 255
COARSE_STEP = 100000.0 / 1023


def board_reading(coarse, fine, floor=98.0, coarse_drop=47.0):
    """What the meter shows for a pair of codes. Defaults are the bench numbers."""
    reading = floor + fine * FINE_STEP
    if coarse >= 1:
        reading += coarse * COARSE_STEP - coarse_drop
    return reading


def test_setting_a_target_returns_its_codes_and_nominal_value(report):
    rig = Rig()
    t = rig.set_ohms(9936.0)
    passed = (t.coarse, t.fine) == (100, 23) and t.reachable and t.ohms == 9936.0
    report(
        name="rig_set_ohms",
        input_value="9936 Ω (the meter reading the bench codes gave)",
        expected="coarse 100, fine 23 (the bench codes), reachable",
        found=f"coarse {t.coarse}, fine {t.fine}, reachable {t.reachable}",
        source=SOURCE,
        passed=passed,
    )
    assert passed
    assert t.nominal == pytest.approx(135.0 + 100 * COARSE_STEP + 23 * FINE_STEP)


@pytest.mark.parametrize("ohms,reachable", [(50.0, False), (95.0, False), (98.0, True),
                                             (101077.0, True), (110000.0, False)])
def test_reachable_flag_follows_the_floor_and_ceiling(ohms, reachable):
    assert Rig().set_ohms(ohms).reachable is reachable


@pytest.mark.parametrize("profile", range(5))
def test_thermistor_target_is_the_profile_resistance(profile):
    rig = Rig()
    lo, hi = thermistor_temp_range(profile, 98.0, 101077.0)[1:]
    mid = 0.5 * (lo + hi)
    t = rig.set_thermistor(profile, mid)
    assert t.ohms == pytest.approx(thermistor_resistance(profile, mid))
    assert t.reachable
    assert (t.coarse, t.fine) == (Rig().set_ohms(t.ohms).coarse, Rig().set_ohms(t.ohms).fine)


def test_thermistor_beyond_the_reachable_range_is_flagged(report):
    rig = Rig()
    t = rig.set_thermistor(2, -30.0)  # 10k at -30 C is about 175 k, over the 101 k ceiling
    passed = (not t.reachable) and t.ohms > 101077.0 and (t.coarse, t.fine) == (1023, 255)
    report(
        name="rig_thermistor_over_ceiling",
        input_value="10k profile at -30 C",
        expected="flagged unreachable, digipots held at the top of the range",
        found=f"ohms {t.ohms:.0f}, reachable {t.reachable}, codes {t.coarse}/{t.fine}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_unknown_thermistor_profile_is_refused():
    with pytest.raises(ValueError):
        Rig().set_thermistor(9, 25.0)


def test_recording_with_no_target_set_does_nothing():
    assert Rig().record_measurement(500.0) is False


def test_recording_a_reading_reapplies_the_last_target():
    rig = Rig()
    first = rig.set_ohms(500.0)
    assert rig.record_measurement(board_reading(first.coarse, first.fine, floor=112.0))
    second = rig.last_target()
    assert second.ohms == 500.0
    assert second.fine != first.fine  # the offset moved, so the code did too


@pytest.mark.parametrize("desired", [120.0, 300.0, 700.0, 1050.0,
                                      2500.0, 10000.0, 33000.0, 70000.0, 100000.0])
def test_calibration_loop_converges_on_a_different_board(desired, report):
    # A board whose floor is 15 ohm higher and whose coarse chip reads 60 low,
    # not the numbers the defaults were built from.
    rig = Rig()
    readings = []
    for _ in range(4):
        t = rig.set_ohms(desired)
        reading = board_reading(t.coarse, t.fine, floor=113.0, coarse_drop=60.0)
        readings.append(reading)
        rig.record_measurement(reading)
    t = rig.set_ohms(desired)
    final = board_reading(t.coarse, t.fine, floor=113.0, coarse_drop=60.0)
    tolerance = FINE_STEP / 2 + 0.5
    passed = abs(final - desired) <= tolerance
    report(
        name=f"calibration_loop({desired}Ω)",
        input_value=f"target {desired} Ω; board floor 113 Ω, coarse reads 60 Ω low",
        expected=f"within {tolerance:.1f} Ω after four readings (half a fine step)",
        found=f"readings {[round(r, 1) for r in readings]}, final {final:.1f} Ω",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_reset_calibration_goes_back_to_the_bench_defaults():
    rig = Rig()
    t = rig.set_ohms(500.0)
    rig.record_measurement(board_reading(t.coarse, t.fine, floor=120.0))
    rig.calibration().reset()
    assert rig.set_ohms(500.0).fine == Rig().set_ohms(500.0).fine
