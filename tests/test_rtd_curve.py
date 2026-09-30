import math

import pytest
from resistor_emulator import pt100_resistance

SOURCE = (
    "IEC 60751 Pt100 reference table (Callendar-Van Dusen equation), "
    "cross-checked against TI and Analog Devices application notes"
)

REFERENCE_POINTS = [
    (-100.0, 60.26),
    (0.0, 100.00),
    (100.0, 138.51),
    (200.0, 175.86),
    (850.0, 390.48),
]


@pytest.mark.parametrize("temp_c,expected_ohms", REFERENCE_POINTS)
def test_pt100_resistance_matches_iec60751(temp_c, expected_ohms, report):
    found = pt100_resistance(temp_c)
    passed = math.isclose(found, expected_ohms, abs_tol=0.01)
    report(
        name=f"pt100Resistance({temp_c}°C)",
        input_value=f"{temp_c}°C",
        expected=f"{expected_ohms:.2f} Ω",
        found=f"{found:.4f} Ω",
        source=SOURCE,
        passed=passed,
    )
    assert passed, f"pt100Resistance({temp_c}) = {found}, expected {expected_ohms} (+/-0.01)"
