import pytest
from resistor_emulator import (
    dual_rheostat_resistance,
    dual_rheostat_wiper_codes,
    series_rheostat_resistance,
    series_rheostat_wiper_code,
)

POT_FULL_SCALE_OHMS = 1000.0  # AD5252, one channel
POT_STEPS = 256
BASE_OHMS = 0.0  # no fixed series resistor; the wiper resistance alone sets the floor
WIPER_RESISTANCE_OHMS = 75.0  # AD5252 datasheet typical; ~70 ohm measured on real hardware
HALF_STEP_OHMS = (POT_FULL_SCALE_OHMS / (POT_STEPS - 1)) / 2.0

ROUND_TRIP_SOURCE = (
    "Derived: target resistances from 200 to 1000 ohm, "
    "tolerance is half the AD5252's native step size (1 kΩ / 255 positions)"
)
CLAMP_SOURCE = "Design requirement: wiper code must never leave the digipot's valid range"


@pytest.mark.parametrize("target", [200.0, 250.0, 333.3, 500.0, 750.0, 1000.0])
def test_wiper_code_round_trip_within_half_step(target, report):
    code = series_rheostat_wiper_code(
        target, BASE_OHMS, WIPER_RESISTANCE_OHMS, POT_FULL_SCALE_OHMS, POT_STEPS)
    achieved = series_rheostat_resistance(
        code, BASE_OHMS, WIPER_RESISTANCE_OHMS, POT_FULL_SCALE_OHMS, POT_STEPS)
    error = abs(achieved - target)
    passed = error <= HALF_STEP_OHMS + 1e-9
    report(
        name=f"wiper_code_round_trip({target} Ω)",
        input_value=f"target {target:.4f} Ω",
        expected=f"within ±{HALF_STEP_OHMS:.4f} Ω of target",
        found=f"code={code}, achieved={achieved:.4f} Ω, error={error:.4f} Ω",
        source=ROUND_TRIP_SOURCE,
        passed=passed,
    )
    assert passed


def test_wiper_code_clamps_to_valid_range(report):
    below = series_rheostat_wiper_code(
        0.0, BASE_OHMS, WIPER_RESISTANCE_OHMS, POT_FULL_SCALE_OHMS, POT_STEPS)
    above = series_rheostat_wiper_code(
        10000.0, BASE_OHMS, WIPER_RESISTANCE_OHMS, POT_FULL_SCALE_OHMS, POT_STEPS)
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


# Coarse (AD5272, 100 kΩ/1024 steps) + fine (AD5252, 1 kΩ/256 steps) in
# series, same split as firmware/esp32/resistance_direct_test_combined.ino.
COARSE_FULL_SCALE_OHMS = 100000.0
COARSE_STEPS = 1024
FINE_FULL_SCALE_OHMS = 1000.0
FINE_STEPS = 256
# Sum of both digipots' own wiper resistance plus the junction between them;
# always present regardless of wiper code.
DUAL_FLOOR_OHMS = 135.0
HALF_FINE_STEP_OHMS = (FINE_FULL_SCALE_OHMS / (FINE_STEPS - 1)) / 2.0

DUAL_ROUND_TRIP_SOURCE = (
    "Derived: coarse digipot narrows in, fine digipot covers the remaining gap; "
    "tolerance is half the fine digipot's native step size"
)
DUAL_CLAMP_SOURCE = "Design requirement: both wiper codes must stay within their valid ranges"


def test_dual_wiper_codes_leave_coarse_at_zero_when_fine_alone_covers_it(report):
    below = dual_rheostat_wiper_codes(
        DUAL_FLOOR_OHMS + 800.0, DUAL_FLOOR_OHMS, COARSE_FULL_SCALE_OHMS, COARSE_STEPS,
        FINE_FULL_SCALE_OHMS, FINE_STEPS)
    above = dual_rheostat_wiper_codes(
        DUAL_FLOOR_OHMS + 1001.0, DUAL_FLOOR_OHMS, COARSE_FULL_SCALE_OHMS, COARSE_STEPS,
        FINE_FULL_SCALE_OHMS, FINE_STEPS)
    passed = below[0] == 0 and below[1] == 204 and above[0] >= 1
    report(
        name="dual_wiper_codes_fine_only",
        input_value="floor + 800 Ω and floor + 1001 Ω",
        expected="coarse=0 (fine=204) at 800 Ω; coarse >= 1 at 1001 Ω",
        found=f"800 Ω: {below}, 1001 Ω: {above}",
        source=(
            "Bench 2026-10-31: AD5272 codes of 1 or more read about 47 Ω short of "
            "nominal, so the coarse chip is only used when the fine chip cannot cover it"
        ),
        passed=passed,
    )
    assert passed


@pytest.mark.parametrize("target_ohms", [500.0, 1000.0, 4000.0, 10000.0, 50000.0, 90000.0])
def test_dual_wiper_codes_round_trip_within_half_fine_step(target_ohms, report):
    coarse_code, fine_code = dual_rheostat_wiper_codes(
        target_ohms, DUAL_FLOOR_OHMS, COARSE_FULL_SCALE_OHMS, COARSE_STEPS,
        FINE_FULL_SCALE_OHMS, FINE_STEPS)
    achieved = dual_rheostat_resistance(
        coarse_code, fine_code, DUAL_FLOOR_OHMS, COARSE_FULL_SCALE_OHMS, COARSE_STEPS,
        FINE_FULL_SCALE_OHMS, FINE_STEPS)
    error = abs(achieved - target_ohms)
    passed = error <= HALF_FINE_STEP_OHMS + 1e-9
    report(
        name=f"dual_wiper_code_round_trip({target_ohms}Ω)",
        input_value=f"{target_ohms} Ω",
        expected=f"within ±{HALF_FINE_STEP_OHMS:.4f} Ω of target",
        found=f"coarse={coarse_code}, fine={fine_code}, achieved={achieved:.4f} Ω, error={error:.4f} Ω",
        source=DUAL_ROUND_TRIP_SOURCE,
        passed=passed,
    )
    assert passed


def test_dual_wiper_codes_clamp_to_valid_range(report):
    below_coarse, below_fine = dual_rheostat_wiper_codes(
        0.0, DUAL_FLOOR_OHMS, COARSE_FULL_SCALE_OHMS, COARSE_STEPS,
        FINE_FULL_SCALE_OHMS, FINE_STEPS)
    above_coarse, above_fine = dual_rheostat_wiper_codes(
        300000.0, DUAL_FLOOR_OHMS, COARSE_FULL_SCALE_OHMS, COARSE_STEPS,
        FINE_FULL_SCALE_OHMS, FINE_STEPS)
    passed = (
        (below_coarse, below_fine) == (0, 0)
        and (above_coarse, above_fine) == (COARSE_STEPS - 1, FINE_STEPS - 1)
    )
    report(
        name="dual_wiper_code_clamping",
        input_value="0.0 Ω and 300000.0 Ω (out of achievable range)",
        expected=f"clamped to coarse=[0, {COARSE_STEPS - 1}], fine=[0, {FINE_STEPS - 1}]",
        found=f"below=({below_coarse}, {below_fine}), above=({above_coarse}, {above_fine})",
        source=DUAL_CLAMP_SOURCE,
        passed=passed,
    )
    assert passed
