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
    form_field = re.search(r'<input[^>]*\bname="(\w+)"', sketch_text)
    handler_arg = re.search(r'server\.hasArg\("(\w+)"\)', sketch_text)
    passed = bool(form_field) and bool(handler_arg) and form_field.group(1) == handler_arg.group(1)
    report(
        name="web_ui_field_name_matches_handler",
        input_value=str(SKETCH_PATH.name),
        expected="HTML <input name=...> matches server.hasArg(...) in the handler",
        found=(
            f"form field={form_field.group(1) if form_field else None}, "
            f"handler arg={handler_arg.group(1) if handler_arg else None}"
        ),
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_form_action_and_method_match_registered_route(sketch_text, report):
    form = re.search(r'<form action="([^"]+)" method="(\w+)">', sketch_text)
    route = None
    if form:
        route = re.search(
            r'server\.on\("' + re.escape(form.group(1)) + r'",\s*HTTP_(\w+)', sketch_text)
    passed = bool(form) and bool(route) and form.group(2).upper() == route.group(1).upper()
    report(
        name="web_ui_form_action_matches_route",
        input_value=str(SKETCH_PATH.name),
        expected="<form action/method> matches a server.on(...) route registration",
        found=(
            f"form=({form.group(1) if form else None}, {form.group(2) if form else None}), "
            f"route method={route.group(1) if route else None}"
        ),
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
