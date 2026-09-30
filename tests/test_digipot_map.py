import pytest
from resistor_emulator import (
    pt100_resistance,
    series_rheostat_resistance,
    series_rheostat_wiper_code,
)

POT_FULL_SCALE_OHMS = 1000.0  # AD5252, one channel
POT_STEPS = 256
BASE_OHMS = 100.0  # fixed series resistor setting the 0 deg C baseline
HALF_STEP_OHMS = (POT_FULL_SCALE_OHMS / (POT_STEPS - 1)) / 2.0

ROUND_TRIP_SOURCE = (
    "Derived: target resistance from pt100Resistance() (IEC 60751), "
    "tolerance is half the AD5252's native step size (1 kΩ / 255 positions)"
)
CLAMP_SOURCE = "Design requirement: wiper code must never leave the digipot's valid range"


@pytest.mark.parametrize("temp_c", list(range(0, 101, 10)))
def test_wiper_code_round_trip_within_half_step(temp_c, report):
    target = pt100_resistance(float(temp_c))
    code = series_rheostat_wiper_code(target, BASE_OHMS, POT_FULL_SCALE_OHMS, POT_STEPS)
    achieved = series_rheostat_resistance(code, BASE_OHMS, POT_FULL_SCALE_OHMS, POT_STEPS)
    error = abs(achieved - target)
    passed = error <= HALF_STEP_OHMS + 1e-9
    report(
        name=f"wiper_code_round_trip({temp_c}°C)",
        input_value=f"{temp_c}°C (target {target:.4f} Ω)",
        expected=f"within ±{HALF_STEP_OHMS:.4f} Ω of target",
        found=f"code={code}, achieved={achieved:.4f} Ω, error={error:.4f} Ω",
        source=ROUND_TRIP_SOURCE,
        passed=passed,
    )
    assert passed


def test_wiper_code_clamps_to_valid_range(report):
    below = series_rheostat_wiper_code(0.0, BASE_OHMS, POT_FULL_SCALE_OHMS, POT_STEPS)
    above = series_rheostat_wiper_code(10000.0, BASE_OHMS, POT_FULL_SCALE_OHMS, POT_STEPS)
    passed = (below == 0) and (above == POT_STEPS - 1)
    report(
        name="wiper_code_clamping",
        input_value="0.0 Ω and 10000.0 Ω (out of achievable range)",
        expected=f"clamped to [0, {POT_STEPS - 1}]",
        found=f"below={below}, above={above}",
        source=CLAMP_SOURCE,
        passed=passed,
    )
    assert passed
