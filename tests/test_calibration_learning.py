import pytest
from resistor_emulator import Calibration

SOURCE = "Calibration model: bench 2026-10-31 defaults, learned from meter readings"


def test_defaults_ask_for_the_bench_numbers(report):
    cal = Calibration()
    found = (cal.request_for(0.0), cal.request_for(500000.0), cal.request_for(500.0))
    passed = found == (135.0, 101135.0, 537.0)
    report(
        name="calibration_defaults",
        input_value="0 Ω, 500000 Ω, 500 Ω",
        expected="135 (model floor), 101135 (top of range), 537 (fine-only offset of 37 Ω)",
        found=str(found),
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_fine_only_reading_shifts_the_offset(report):
    cal = Calibration()
    assert cal.record(537.0, 520.0)  # asked for 537, meter said 520: 17 Ω offset, not 37
    found = cal.request_for(500.0)
    passed = found == pytest.approx(517.0)
    report(
        name="calibration_fine_only_learns",
        input_value="codes worth 537 Ω nominal read 520 Ω",
        expected="a 500 Ω target now requests 517 Ω",
        found=f"{found:.1f} Ω",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_floor_reading_moves_the_floor_and_the_fine_only_line(report):
    cal = Calibration()
    assert cal.record(135.0, 102.0)  # both codes at 0 read 102 Ω
    passed = cal.floor_ohms() == pytest.approx(102.0) and cal.request_for(200.0) == pytest.approx(233.0)
    report(
        name="calibration_floor_learns",
        input_value="both codes at 0 read 102 Ω",
        expected="floor 102 Ω, and a 200 Ω target requests 233 Ω",
        found=f"floor {cal.floor_ohms():.1f}, request {cal.request_for(200.0):.1f}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_coarse_reading_makes_that_target_exact(report):
    cal = Calibration()
    assert cal.record(20000.0, 19930.0)
    found = cal.request_for(19930.0)
    passed = found == pytest.approx(20000.0) and cal.point_count() == 5
    report(
        name="calibration_coarse_learns",
        input_value="nominal 20000 Ω read 19930 Ω",
        expected="asking for 19930 Ω now requests 20000 Ω; table has 5 points",
        found=f"{found:.1f} Ω, {cal.point_count()} points",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_repeat_reading_near_an_existing_point_replaces_it():
    cal = Calibration()
    n = cal.point_count()
    assert cal.record(10000.0, 9930.0)  # default point is (9936 read, 10000 asked)
    assert cal.point_count() == n
    assert cal.request_for(9930.0) == pytest.approx(10000.0)


def test_reading_that_breaks_the_order_is_rejected():
    cal = Calibration()
    before = cal.request_for(30000.0)
    assert not cal.record(70000.0, 20000.0)  # more nominal, far less reading than the 50 k point
    assert cal.request_for(30000.0) == before


def test_nonsense_readings_are_rejected():
    cal = Calibration()
    assert not cal.record(5000.0, -3.0)
    assert not cal.record(5000.0, float("nan"))
    assert not cal.record(float("inf"), 5000.0)
    assert cal.point_count() == 4


def test_table_stops_growing_at_its_cap():
    cal = Calibration()
    for i in range(120):
        cal.record(2000.0 + i * 800.0, 1930.0 + i * 800.0)
    assert cal.point_count() == 48


def test_table_holds_thirty_five_distinct_points(report):
    cal = Calibration()
    targets = [1200.0 * (100000.0 / 1200.0) ** (i / 34) for i in range(35)]
    accepted = sum(cal.record(t + 40.0, t) for t in targets)
    text = cal.serialize()
    other = Calibration()
    passed = accepted == 35 and cal.point_count() >= 35 and other.load(text)
    report(
        name="calibration_dense_table",
        input_value="35 log-spaced readings from 1.2 kΩ to 100 kΩ",
        expected="all accepted and the table saves and loads again",
        found=f"accepted {accepted}, points {cal.point_count()}",
        source="Dense table so straight-line gaps between readings stay small",
        passed=passed,
    )
    assert passed
    assert other.request_for(5000.0) == pytest.approx(cal.request_for(5000.0))


def test_request_never_decreases_after_learning(report):
    cal = Calibration()
    cal.record(135.0, 60.0)       # extreme floor
    cal.record(800.0, 700.0)      # big fine-only offset
    cal.record(20000.0, 19930.0)
    desired = [60.0 * (101077.0 / 60.0) ** (i / 600) for i in range(601)]
    req = [cal.request_for(d) for d in desired]
    passed = all(b >= a for a, b in zip(req, req[1:]))
    report(
        name="calibration_monotonic_after_learning",
        input_value="601 targets after three learned readings",
        expected="request never decreases as the target rises",
        found="monotonic" if passed else "order reversed",
        source="Design requirement: a hotter step must never lower the resistance",
        passed=passed,
    )
    assert passed


def test_reset_restores_the_defaults():
    cal = Calibration()
    cal.record(537.0, 520.0)
    cal.record(20000.0, 19930.0)
    cal.reset()
    assert cal.request_for(500.0) == 537.0
    assert cal.point_count() == 4


def test_save_and_load_round_trip(report):
    cal = Calibration()
    cal.record(537.0, 520.0)
    cal.record(20000.0, 19930.0)
    text = cal.serialize()
    other = Calibration()
    ok = other.load(text)
    probes = [90.0, 300.0, 1000.0, 5000.0, 19930.0, 80000.0]
    passed = ok and all(other.request_for(p) == pytest.approx(cal.request_for(p)) for p in probes)
    report(
        name="calibration_save_load",
        input_value=text,
        expected="a fresh object loaded from the text gives identical requests",
        found="identical" if passed else "differs",
        source="Stored in ESP32 flash between power cycles",
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("text", ["", "garbage", "cal1 40", "cal1 40 2 100 100", "cal9 40 0", "cal1 40 99 1 1"])
def test_bad_saved_text_is_refused_and_changes_nothing(text):
    cal = Calibration()
    cal.record(537.0, 520.0)
    before = cal.request_for(500.0)
    assert not cal.load(text)
    assert cal.request_for(500.0) == before


@pytest.mark.parametrize("floor", [20.0, 150.0, 300.0, 600.0])
def test_a_pcb_floor_well_away_from_the_breadboard_is_accepted(floor, report):
    # Protection parts on the PCB (fuse, PTC, series resistors) can lift the floor.
    cal = Calibration()
    ok = cal.record(135.0, floor)
    passed = ok and cal.floor_ohms() == pytest.approx(floor) and cal.request_for(floor + 300.0) > 0
    report(
        name=f"calibration_floor_{floor:.0f}",
        input_value=f"both codes at 0 read {floor} Ω",
        expected="accepted; the floor follows",
        found=f"accepted={ok}, floor={cal.floor_ohms():.1f} Ω",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_a_high_floor_keeps_the_request_in_order():
    cal = Calibration()
    cal.record(135.0, 600.0)
    desired = [600.0 * (101077.0 / 600.0) ** (i / 400) for i in range(401)]
    req = [cal.request_for(d) for d in desired]
    assert all(b >= a for a, b in zip(req, req[1:]))


def test_an_absurd_floor_is_still_refused():
    cal = Calibration()
    assert not cal.record(135.0, 5000.0)
    assert not cal.record(135.0, 0.5)
