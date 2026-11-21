import pytest
from resistor_emulator import Calibration, target_ohms_controller_run

SOURCE = (
    "Bench measurement 2026-10-31: resistance_direct_test_combined and the web UI, "
    "2-wire meter, breadboard wiring"
)

FINE_STEP_OHMS = 1000.0 / 255
MEASURED_FLOOR_OHMS = 98.0  # both codes at 0

# (meter reading, coarse code, fine code) that produced it on the bench
BENCH_CODES = [
    (98.0, 0, 0),
    (122.0, 0, 6),
    (158.0, 0, 15),
    (9936.0, 100, 23),
    (49944.0, 510, 3),
    (101077.0, 1023, 255),
]


@pytest.mark.parametrize("measured,coarse,fine", BENCH_CODES)
def test_controller_sends_the_codes_that_produced_the_measured_reading(
        measured, coarse, fine, report):
    found = target_ohms_controller_run(measured)
    passed = found == (coarse, fine)
    report(
        name=f"controller_calibrated({measured}Ω)",
        input_value=f"desired {measured} Ω",
        expected=f"codes coarse={coarse}, fine={fine}",
        found=f"coarse={found[0]}, fine={found[1]}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("desired", [100.0, 150.0, 194.1, 300.0, 500.0, 1000.0, 1090.0])
def test_fine_chip_alone_covers_low_targets(desired, report):
    coarse, fine = target_ohms_controller_run(desired)
    reading = MEASURED_FLOOR_OHMS + fine * FINE_STEP_OHMS
    passed = coarse == 0 and abs(reading - desired) <= FINE_STEP_OHMS / 2 + 0.01
    report(
        name=f"fine_only({desired}Ω)",
        input_value=f"desired {desired} Ω",
        expected="coarse=0 and the fine chip lands within half a fine step",
        found=f"coarse={coarse}, fine={fine}, predicted reading {reading:.2f} Ω",
        source=(
            "Bench 2026-10-31: AD5272 codes of 1 or more read about 47 Ω short of "
            "nominal, code 0 does not; the AD5252 tracks its steps"
        ),
        passed=passed,
    )
    assert passed


def test_coarse_chip_takes_over_above_the_fine_only_limit(report):
    coarse, fine = target_ohms_controller_run(1091.0)
    passed = coarse >= 1
    report(
        name="coarse_takes_over(1091Ω)",
        input_value="desired 1091 Ω, just past what the fine chip can reach",
        expected="coarse code of 1 or more",
        found=f"coarse={coarse}, fine={fine}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_calibration_never_reverses_order(report):
    desired = [98.0 * (101077.0 / 98.0) ** (i / 500) for i in range(501)]
    requested = [Calibration().request_for(d) for d in desired]
    passed = all(b >= a for a, b in zip(requested, requested[1:]))
    report(
        name="calibration_monotonic",
        input_value="501 desired values, 98 Ω to 101077 Ω, log spaced",
        expected="requested resistance never decreases as desired resistance rises",
        found="monotonic" if passed else "order reversed somewhere",
        source="Design requirement: a higher temperature step must never produce a lower resistance",
        passed=passed,
    )
    assert passed


def test_calibration_clamps_outside_measured_range(report):
    below = Calibration().request_for(0.0)
    above = Calibration().request_for(500000.0)
    passed = below == 135.0 and above == 101135.0
    report(
        name="calibration_clamps",
        input_value="0 Ω and 500000 Ω",
        expected="135.0 and 101135.0 (the ends of the measured range)",
        found=f"{below} and {above}",
        source=SOURCE,
        passed=passed,
    )
    assert passed
