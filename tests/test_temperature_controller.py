import pytest
from resistor_emulator import temperature_controller_run

SOURCE = (
    "Integration check: same curve + mapping verified independently in "
    "test_rtd_curve.py and test_digipot_map.py, run here through TemperatureController"
)


@pytest.mark.parametrize("temp_c,expected_code", [(0.0, 0), (100.0, 10)])
def test_controller_sets_expected_wiper_code(temp_c, expected_code, report):
    channel, code = temperature_controller_run(temp_c)
    passed = (channel == 0) and (code == expected_code)
    report(
        name=f"controller({temp_c}°C)",
        input_value=f"{temp_c}°C",
        expected=f"channel=0, code={expected_code}",
        found=f"channel={channel}, code={code}",
        source=SOURCE,
        passed=passed,
    )
    assert passed
