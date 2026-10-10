import pytest
from resistor_emulator import pt100_resistance, temperature_controller_run

SOURCE = (
    "Integration check: same curve + dual-digipot split verified independently in "
    "test_rtd_curve.py and test_digipot_map.py, run here through TemperatureController"
)

# Matches TemperatureController's kFloorOhms (35 + 70 + 30).
FLOOR_OHMS = 135.0


@pytest.mark.parametrize("temp_c", [95.0, 100.0])
def test_controller_drives_both_digipots_to_achievable_temperatures(temp_c, report):
    target_ohms = pt100_resistance(temp_c)
    coarse_code, fine_code = temperature_controller_run(temp_c)
    passed = coarse_code >= 0 and fine_code >= 0 and target_ohms > FLOOR_OHMS
    report(
        name=f"controller({temp_c}°C)",
        input_value=f"{temp_c}°C (target {target_ohms:.4f} Ω)",
        expected="both wiper codes set (target is above the floor resistance)",
        found=f"coarse={coarse_code}, fine={fine_code}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_controller_cannot_reach_low_temperatures_below_floor_resistance(report):
    # Known limitation, tracked on the Remaining Tasks slide: with both
    # digipots' own wiper resistance always in the series path, the
    # lowest resistance this circuit can ever produce is kFloorOhms. At
    # 0°C the Pt100 target (100Ω) is below that floor, so the controller
    # clamps to the floor instead of reaching the real target -- this is
    # a hardware/circuit limitation, not something fixable in software
    # alone (see Senior Capstone.md's open items).
    temp_c = 0.0
    target_ohms = pt100_resistance(temp_c)
    coarse_code, fine_code = temperature_controller_run(temp_c)
    passed = (target_ohms < FLOOR_OHMS) and (coarse_code == 0) and (fine_code == 0)
    report(
        name=f"controller_floor_limitation({temp_c}°C)",
        input_value=f"{temp_c}°C (target {target_ohms:.4f} Ω, floor {FLOOR_OHMS} Ω)",
        expected="clamps to (coarse=0, fine=0) because target is below the floor",
        found=f"coarse={coarse_code}, fine={fine_code}",
        source=(
            "Documents a known hardware-dependent range limitation rather "
            "than asserting success where the current circuit can't deliver it"
        ),
        passed=passed,
    )
    assert passed
