import pytest
from resistor_emulator import Rig

SOURCE = "Controller driven through two mock digipots (bench 2026-10-31 behavior)"


def test_park_sends_both_wipers_to_code_zero_and_sets_no_target(report):
    rig = Rig()
    rig.set_ohms(5000.0)
    rig.park()
    codes = rig.mock_codes()
    passed = codes == (0, 0) and not rig.has_target()
    report(
        name="controller_park",
        input_value="park after a 5000 Ω target",
        expected="both wipers at code 0 and no target remembered",
        found=f"codes={codes}, has_target={rig.has_target()}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_the_mock_receives_exactly_the_codes_the_controller_reports():
    rig = Rig()
    t = rig.set_ohms(7777.0)
    assert rig.mock_codes() == (t.coarse, t.fine)


def test_a_failed_i2c_write_is_reported_not_hidden(report):
    rig = Rig()
    rig.fail_i2c(True)
    t = rig.set_ohms(500.0)
    rig.fail_i2c(False)
    ok = rig.set_ohms(500.0)
    passed = (not t.i2c_ok) and ok.i2c_ok
    report(
        name="controller_i2c_failure_reported",
        input_value="a 500 Ω target while the digipots do not answer",
        expected="i2c_ok False while failing, True once they answer again",
        found=f"failing={t.i2c_ok}, recovered={ok.i2c_ok}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_a_failed_write_does_not_teach_the_calibration():
    rig = Rig()
    rig.fail_i2c(True)
    rig.set_ohms(500.0)
    before = rig.calibration().request_for(500.0)
    assert rig.record_measurement(480.0) is False
    assert rig.calibration().request_for(500.0) == before


@pytest.mark.parametrize("coarse,fine", [(0, 0), (1, 0), (512, 128), (1023, 255)])
def test_raw_codes_go_straight_to_the_digipots(coarse, fine, report):
    rig = Rig()
    t = rig.set_codes(coarse, fine)
    passed = rig.mock_codes() == (coarse, fine) and t.i2c_ok and t.nominal > 0
    report(
        name=f"controller_raw_codes({coarse},{fine})",
        input_value=f"coarse {coarse}, fine {fine}",
        expected="exactly those codes reach the digipots, no calibration applied",
        found=f"mock got {rig.mock_codes()}, nominal {t.nominal:.1f} Ω",
        source=SOURCE,
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("coarse,fine", [(-1, 0), (1024, 0), (0, -1), (0, 256)])
def test_raw_codes_out_of_range_are_refused_and_nothing_is_sent(coarse, fine):
    rig = Rig()
    rig.set_ohms(500.0)
    before = rig.mock_codes()
    with pytest.raises(ValueError):
        rig.set_codes(coarse, fine)
    assert rig.mock_codes() == before


def test_the_same_target_twice_writes_each_chip_once(report):
    rig = Rig()
    rig.set_ohms(5000.0)
    rig.set_ohms(5000.0)
    counts = rig.mock_call_counts()
    passed = counts == (1, 1)
    report(
        name="controller_skips_unchanged_codes",
        input_value="5000 Ω set twice",
        expected="one write per chip",
        found=f"writes (coarse, fine) = {counts}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_only_the_chip_whose_code_changed_is_written():
    rig = Rig()
    first = rig.set_ohms(5000.0)
    second = rig.set_ohms(5000.0 + 3.9)  # one fine step, same coarse code
    assert second.coarse == first.coarse and second.fine != first.fine
    assert rig.mock_call_counts() == (1, 2)


def test_after_park_both_chips_are_written_by_a_target_that_needs_both():
    rig = Rig()
    rig.set_ohms(10000.0)
    rig.park()
    before = rig.mock_call_counts()
    t = rig.set_ohms(10000.0)
    after = rig.mock_call_counts()
    assert t.coarse >= 1 and t.fine >= 1
    assert (after[0] - before[0], after[1] - before[1]) == (1, 1)


def test_a_failed_write_is_not_remembered_as_sent(report):
    rig = Rig()
    rig.fail_i2c(True)
    failed = rig.set_ohms(500.0)
    rig.fail_i2c(False)
    again = rig.set_ohms(500.0)
    passed = (not failed.i2c_ok) and again.i2c_ok and rig.mock_call_counts()[1] == 1
    report(
        name="controller_retries_after_a_failed_write",
        input_value="500 Ω while the chips do not answer, then again after they do",
        expected="the second call really writes, and reports ok",
        found=f"first ok={failed.i2c_ok}, second ok={again.i2c_ok}, fine writes {rig.mock_call_counts()[1]}",
        source=SOURCE,
        passed=passed,
    )
    assert passed
