"""Static checks that the web UI's HTML form and server-side handler agree
with each other -- field name, route, and method. The ESP32 WiFi/WebServer
code itself can't run off the board, so this can't test real HTTP
behavior; it only catches the two sides of the contract drifting apart
(e.g. the form field gets renamed but the handler still checks the old
name), which would otherwise only surface by hand-testing on hardware.
"""
import re
from pathlib import Path

import pytest

SKETCH_PATH = (
    Path(__file__).resolve().parent.parent
    / "firmware" / "esp32" / "resistor_emulator_main" / "resistor_emulator_main.ino"
)

SOURCE = "Static contract check: no ESP32 hardware involved"


@pytest.fixture
def sketch_text():
    return SKETCH_PATH.read_text()


def test_form_field_name_matches_handler_arg_name(sketch_text, report):
    form_fields = set(re.findall(r'<(?:input|select)[^>]*\bname="(\w+)"', sketch_text))
    handler_args = set(re.findall(r'parseNumber\("(\w+)"', sketch_text))
    passed = bool(form_fields) and form_fields == handler_args
    report(
        name="web_ui_field_name_matches_handler",
        input_value=str(SKETCH_PATH.name),
        expected="every HTML <input>/<select> name matches a parseNumber(...) in a handler, and vice versa",
        found=f"form fields={sorted(form_fields)}, handler args={sorted(handler_args)}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_form_action_and_method_match_registered_route(sketch_text, report):
    forms = re.findall(r'<form action="([^"]+)" method="(\w+)">', sketch_text)
    results = []
    for action, method in forms:
        route = re.search(
            r'server\.on\("' + re.escape(action) + r'",\s*HTTP_(\w+)', sketch_text)
        results.append((action, method, route.group(1) if route else None))
    passed = bool(forms) and all(r[2] and r[1].upper() == r[2].upper() for r in results)
    report(
        name="web_ui_form_action_matches_route",
        input_value=str(SKETCH_PATH.name),
        expected="every <form action/method> matches a server.on(...) route registration",
        found=f"(action, form method, route method)={results}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_resistance_thermistor_and_codes_forms_are_present_and_no_pt100(sketch_text, report):
    actions = set(re.findall(r'<form action="([^"]+)"', sketch_text))
    passed = {"/resistance", "/thermistor", "/codes"} <= actions and "/temperature" not in actions
    report(
        name="web_ui_has_resistance_thermistor_and_codes_forms",
        input_value=str(SKETCH_PATH.name),
        expected="forms posting to /resistance, /thermistor, and /codes; no Pt100 form",
        found=f"form actions={sorted(actions)}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_root_route_is_registered(sketch_text, report):
    passed = bool(re.search(r'server\.on\("/",\s*HTTP_GET', sketch_text))
    report(
        name="web_ui_root_route_registered",
        input_value=str(SKETCH_PATH.name),
        expected='server.on("/", HTTP_GET, ...) registered so the page loads at all',
        found="found" if passed else "not found",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_calibration_forms_are_present_and_routed(sketch_text, report):
    wanted = {"/resistance", "/measurement", "/calibration/reset", "/codes"}
    actions = set(re.findall(r'<form action="([^"]+)"', sketch_text))
    routed = {a for a in wanted if re.search(r'server\.on\("' + re.escape(a) + r'",\s*HTTP_POST', sketch_text)}
    passed = wanted <= actions and routed == wanted
    report(
        name="web_ui_calibration_forms_routed",
        input_value=str(SKETCH_PATH.name),
        expected="forms and POST routes for /resistance, /measurement, /calibration/reset, /codes",
        found=f"forms={sorted(actions & wanted)}, routes={sorted(routed)}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_thermistor_dropdown_lists_every_profile(sketch_text, report):
    passed = ('<select name="profile"' in sketch_text
              and "thermistorProfileCount()" in sketch_text
              and "thermistorProfileName(" in sketch_text)
    report(
        name="web_ui_thermistor_dropdown",
        input_value=str(SKETCH_PATH.name),
        expected="a <select name=profile> filled from thermistorProfileCount()/thermistorProfileName()",
        found="found" if passed else "missing",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_every_numeric_handler_rejects_bad_input(sketch_text, report):
    handlers = re.findall(r'void (handleSet\w+|handleRecord\w+)\(\) \{(.*?)\n\}', sketch_text, re.S)
    missing = [name for name, body in handlers if "parseNumber(" not in body or "400" not in body]
    passed = len(handlers) >= 4 and not missing
    report(
        name="web_ui_handlers_validate",
        input_value=str(SKETCH_PATH.name),
        expected="every Set/Record handler parses with parseNumber and answers 400 on bad input",
        found=f"{len(handlers)} handlers, without validation: {missing}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_calibration_is_saved_to_flash_and_loaded_at_boot(sketch_text, report):
    passed = ("Preferences" in sketch_text
              and "calibration().serialize()" in sketch_text
              and "calibration().load(" in sketch_text)
    report(
        name="web_ui_calibration_persists",
        input_value=str(SKETCH_PATH.name),
        expected="Preferences used; calibration serialized after a change and loaded in setup()",
        found="found" if passed else "missing",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_wipers_are_parked_at_boot_and_i2c_failures_are_shown(sketch_text, report):
    setup = re.search(r"void setup\(\) \{(.*?)\n\}", sketch_text, re.S).group(1)
    passed = "controller.park()" in setup and "i2cOk" in sketch_text
    report(
        name="web_ui_boot_state_and_i2c_error",
        input_value=str(SKETCH_PATH.name),
        expected="setup() parks the wipers (chips power up at mid-scale); the page shows i2cOk failures",
        found="found" if passed else "missing",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_thermistor_list_has_no_hand_written_part_names(sketch_text):
    assert "NTCLE100E3" not in sketch_text and "B3977" not in sketch_text


def test_calibration_can_be_read_back_from_the_board(sketch_text, report):
    route = re.search(r'server\.on\("/calibration",\s*HTTP_GET,\s*(\w+)', sketch_text)
    body = re.search(r'void ' + (route.group(1) if route else "x") + r'\(\) \{(.*?)\n\}', sketch_text, re.S)
    passed = bool(route and body and "calibration().serialize()" in body.group(1)
                  and "text/plain" in body.group(1))
    report(
        name="web_ui_calibration_readback",
        input_value=str(SKETCH_PATH.name),
        expected="GET /calibration answers with the serialized table as plain text",
        found="found" if passed else "missing",
        source=SOURCE,
        passed=passed,
    )
    assert passed
