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
    handler_args.add("mode")  # a text choice, read with server.arg("mode") in handleSweep
    passed = bool(form_fields) and form_fields == handler_args
    report(
        name="web_ui_field_name_matches_handler",
        input_value=str(SKETCH_PATH.name),
        expected="every HTML <input>/<select> name matches a parseNumber(...) in a handler (plus the sweep's mode choice), and vice versa",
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
    handlers = re.findall(r'void (handleSet\w+|handleRecord\w+|handleSweep)\(\) \{(.*?)\n\}', sketch_text, re.S)
    missing = [name for name, body in handlers if "parseNumber(" not in body or "400" not in body]
    passed = len(handlers) >= 5 and not missing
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


def test_sweep_routes_are_registered(sketch_text, report):
    routes = {
        ("/sweep", "POST"): bool(re.search(r'server\.on\("/sweep",\s*HTTP_POST', sketch_text)),
        ("/sweep/stop", "POST"): bool(re.search(r'server\.on\("/sweep/stop",\s*HTTP_POST', sketch_text)),
        ("/status", "GET"): bool(re.search(r'server\.on\("/status",\s*HTTP_GET', sketch_text)),
    }
    passed = all(routes.values())
    report(
        name="web_ui_sweep_routes",
        input_value=str(SKETCH_PATH.name),
        expected="POST /sweep, POST /sweep/stop and GET /status are registered",
        found=str(routes),
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_sweep_form_and_stop_form_are_present(sketch_text):
    actions = set(re.findall(r'<form action="([^"]+)"', sketch_text))
    assert {"/sweep", "/sweep/stop"} <= actions
    assert '<select name="mode"' in sketch_text
    assert 'value="temperature"' in sketch_text and 'value="resistance"' in sketch_text
    assert 'id="sweepLine"' in sketch_text


def test_the_page_script_polls_a_route_that_exists(sketch_text, report):
    fetched = re.findall(r"fetch\('(/[\w/]+)'", sketch_text)
    routed = [p for p in fetched if re.search(r'server\.on\("' + re.escape(p) + r'",\s*HTTP_GET', sketch_text)]
    passed = bool(fetched) and fetched == routed
    report(
        name="web_ui_script_polls_a_real_route",
        input_value=str(SKETCH_PATH.name),
        expected="every fetch('/path') in the page's script is a registered GET route",
        found=f"fetched {fetched}, registered {routed}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_every_circuit_changing_handler_cancels_a_running_sweep(sketch_text, report):
    names = ["handleSetResistance", "handleSetThermistor", "handleSetCodes",
             "handleRecordMeasurement", "handleResetCalibration"]
    missing = []
    for name in names:
        body = re.search(r'void ' + name + r'\(\) \{(.*?)\n\}', sketch_text, re.S)
        if not body or "sweep.stop()" not in body.group(1):
            missing.append(name)
    passed = not missing
    report(
        name="web_ui_manual_changes_cancel_the_sweep",
        input_value=str(SKETCH_PATH.name),
        expected="each of the five circuit-changing handlers calls sweep.stop()",
        found=f"missing in: {missing}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_the_loop_ticks_the_sweep_every_50_ms(sketch_text):
    loop = re.search(r"void loop\(\) \{(.*?)\n\}", sketch_text, re.S).group(1)
    assert "tickSweep()" in loop
    assert re.search(r"TICK_MS\s*=\s*50\b", sketch_text)


def test_the_board_announces_a_valid_local_name(sketch_text, report):
    name = re.search(r'const char\* MDNS_HOSTNAME = "([^"]*)";', sketch_text)
    valid = bool(name) and re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", name.group(1)) is not None
    setup = re.search(r"void setup\(\) \{(.*?)\n\}", sketch_text, re.S).group(1)
    wired = ("#include <ESPmDNS.h>" in sketch_text
             and "MDNS.begin(MDNS_HOSTNAME)" in setup
             and 'MDNS.addService("http", "tcp", 80)' in setup
             and setup.index("WiFi.softAP") < setup.index("MDNS.begin"))
    passed = valid and wired
    report(
        name="web_ui_local_name",
        input_value=str(SKETCH_PATH.name),
        expected="a legal hostname, ESPmDNS included, and setup() starts it after the access point with an http service on port 80",
        found=f"hostname {name.group(1) if name else None}, valid={valid}, wired={wired}",
        source=SOURCE,
        passed=passed,
    )
    assert passed


def test_a_failed_name_start_is_logged_and_does_not_stop_the_board(sketch_text):
    setup = re.search(r"void setup\(\) \{(.*?)\n\}", sketch_text, re.S).group(1)
    assert re.search(r"if \(!MDNS\.begin\(MDNS_HOSTNAME\)\)", setup)
    assert "server.begin()" in setup and "return" not in setup.split("MDNS.begin")[1].split("server.begin()")[0]


def test_the_ip_address_still_works_and_is_printed(sketch_text):
    assert "WiFi.softAPIP()" in sketch_text


# --- Fahrenheit switch: the board and every route stay in Celsius; the page converts. ---

def _page_js(sketch_text):
    """The conversion functions the page runs, pulled out of the sketch so node can run them."""
    funcs = re.findall(r"function (?:cToF|fToC)\([^)]*\) \{[^}]*\}", sketch_text)
    assert len(funcs) == 2, "page must define cToF and fToC"
    return "\n".join(funcs)


def _node(js):
    import shutil
    import subprocess
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not installed")
    return subprocess.run([node, "-e", js], capture_output=True, text=True, check=True).stdout.strip()


def test_page_converts_fahrenheit_to_celsius_and_back(sketch_text, report):
    js = _page_js(sketch_text) + """
    var pts = [[32, 0], [212, 100], [-40, -40], [77, 25]];
    var bad = pts.filter(function (p) { return Math.abs(fToC(p[0]) - p[1]) > 1e-9 || Math.abs(cToF(p[1]) - p[0]) > 1e-9; });
    console.log(bad.length);
    """
    bad = _node(js)
    passed = bad == "0"
    report(
        name="web_ui_fahrenheit_conversion",
        input_value="32F, 212F, -40F, 77F",
        expected="0 C, 100 C, -40 C, 25 C, and back",
        found=f"{bad} wrong",
        source="The page's own JavaScript, run with node",
        passed=passed,
    )
    assert passed


def test_unit_switch_changes_labels_and_converts_before_submit(sketch_text):
    assert re.search(r'<select id="unit"(?![^>]*\bname=)', sketch_text), "switch must not be a form field"
    for field in ("ntcC", "fromC", "toC"):
        assert re.search(rf'<label for="{field}">[^<]*<span class="unit">', sketch_text)
    # on submit, in Fahrenheit mode, each temperature box is converted to Celsius for the routes
    assert "addEventListener('submit'" in sketch_text
    assert re.search(r"\['ntcC', 'fromC', 'toC'\]", sketch_text)
    assert "fToC(" in sketch_text.split("addEventListener('submit'")[1]


def test_unit_choice_survives_the_page_reload_after_set(sketch_text):
    assert "localStorage.getItem('unit')" in sketch_text
    assert "localStorage.setItem('unit'" in sketch_text


def test_summaries_show_both_units(sketch_text):
    assert re.search(r"String bothUnits\(double c\)", sketch_text)
    for handler in ("handleSetThermistor", "handleSweep"):
        body = re.search(rf"void {handler}\(\) \{{(.*?)\n\}}", sketch_text, re.S).group(1)
        assert "bothUnits(" in body, handler
    assert "bothUnits(" in re.search(r"String thermistorOptions\(\) \{(.*?)\n\}", sketch_text, re.S).group(1)
