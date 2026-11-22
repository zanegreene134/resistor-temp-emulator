"""tools/bench.py drives the board over HTTP and logs results. These tests run it
against a fake board: a local HTTP server whose handlers mirror the sketch's, on
top of the real C++ controller, with a simulated meter."""
import csv
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

import pytest
from resistor_emulator import Rig, thermistor_profile_count

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bench  # noqa: E402

FINE_STEP = 1000.0 / 255
COARSE_STEP = 100000.0 / 1023


def board_reading(coarse, fine, floor=113.0, coarse_drop=60.0):
    reading = floor + fine * FINE_STEP
    if coarse >= 1:
        reading += coarse * COARSE_STEP - coarse_drop
    return reading


class FakeBoard:
    """Same routes, validation and statuses as resistor_emulator_main.ino."""

    def __init__(self):
        self.rig = Rig()
        self.summary = "Nothing set yet."
        self.server = None

    def page(self):
        t = self.rig.last_target()
        text = f"<p><b>{self.summary}</b></p>"
        if self.rig.has_target():
            text += (f"<p>Target {t.ohms:.1f} ohm: coarse code {t.coarse}, fine code {t.fine} "
                     f"(model {t.nominal:.1f} ohm).</p>")
        return text + ('<form action="/resistance"></form><form action="/thermistor"></form>'
                       '<form action="/codes"></form>')

    def handle(self, path, form):
        def num(name):
            try:
                value = float(form[name][0])
            except (KeyError, ValueError):
                return None
            return value if value == value and abs(value) != float("inf") else None

        if path == "/resistance":
            ohms = num("ohms")
            if ohms is None or ohms <= 0:
                return 400, "ohms must be a positive number"
            self.rig.set_ohms(ohms)
            return 303, ""
        if path == "/measurement":
            measured = num("measured")
            if measured is None:
                return 400, "measured must be a number"
            if not self.rig.record_measurement(measured):
                return 400, "Reading not used"
            return 303, ""
        if path == "/thermistor":
            profile, temp = num("profile"), num("ntcC")
            if (profile is None or temp is None or not 0 <= profile < thermistor_profile_count()
                    or profile != int(profile)):
                return 400, "Pick a listed part and enter a temperature"
            self.rig.set_thermistor(int(profile), temp)
            return 303, ""
        if path == "/codes":
            coarse, fine = num("coarse"), num("fine")
            if (coarse is None or fine is None or coarse != int(coarse) or fine != int(fine)
                    or not 0 <= coarse <= 1023 or not 0 <= fine <= 255):
                return 400, "coarse must be a whole number 0 to 1023 and fine 0 to 255"
            self.rig.set_codes(int(coarse), int(fine))
            return 303, ""
        return 404, "not found"

    def start(self):
        board = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                body = board.page().encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                form = parse_qs(self.rfile.read(length).decode())
                status, text = board.handle(self.path, form)
                body = text.encode()
                self.send_response(status)
                if status == 303:
                    self.send_header("Location", "/")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{self.server.server_port}"

    def meter(self, **kwargs):
        t = self.rig.last_target()
        return board_reading(t.coarse, t.fine, **kwargs)


@pytest.fixture
def board():
    b = FakeBoard()
    b.base = b.start()
    yield b
    b.server.shutdown()


SOURCE = "tools/bench.py against a fake board (real C++ controller, simulated meter)"


def test_post_returns_status_and_body_without_following_the_redirect(board):
    assert bench.post(board.base, "/resistance", ohms=500)[0] == 303
    status, body = bench.post(board.base, "/resistance", ohms="abc")
    assert status == 400 and "positive number" in body


def test_state_reads_codes_from_the_page(board):
    bench.post(board.base, "/resistance", ohms=10000)
    state = bench.get_state(board.base)
    t = board.rig.last_target()
    assert (state["coarse"], state["fine"]) == (t.coarse, t.fine)


@pytest.mark.parametrize("text,value", [("9870", 9870.0), ("0.1347k", 134.7), ("101.077k", 101077.0),
                                         ("1.2M", 1200000.0), (" 98.5 ", 98.5), ("1,234.5", 1234.5)])
def test_parse_meter_reading_accepts_meter_formats(text, value):
    assert bench.parse_reading(text) == pytest.approx(value)


@pytest.mark.parametrize("text", ["", "abc", "k", "-5", "nan", "inf"])
def test_parse_meter_reading_rejects_junk(text):
    assert bench.parse_reading(text) is None


def test_calibrate_converges_on_a_board_unlike_the_defaults(board, tmp_path, report):
    rows = bench.calibrate(board.base, [150.0, 500.0, 1100.0, 10000.0, 50000.0, 100000.0],
                           lambda ctx: board.meter(), log=lambda s: None)
    finals = {}
    for r in rows:
        finals[r["target"]] = r
    worst = max(abs(r["error"]) for r in finals.values())
    tol = max(2.0, 0.001 * 100000)
    passed = all(r["within"] for r in finals.values()) and worst <= tol
    report(
        name="bench_calibrate_converges",
        input_value="6 targets from 150 Ω to 100 kΩ; board floor 113 Ω, coarse 60 Ω low",
        expected="every target within 2 Ω (0.1% for large ones)",
        found=f"worst final error {worst:.2f} Ω; readings per target "
              f"{[sum(1 for x in rows if x['target'] == t) for t in finals]}",
        source=SOURCE,
        passed=passed,
    )
    assert passed
    assert all(sum(1 for x in rows if x["target"] == t) <= 6 for t in finals)


def test_calibrate_does_not_record_a_reading_that_is_already_good(board):
    bench.post(board.base, "/resistance", ohms=135.0)
    perfect = lambda ctx: 135.0  # noqa: E731
    rows = bench.calibrate(board.base, [135.0], perfect, log=lambda s: None)
    assert len(rows) == 1 and rows[0]["within"] and rows[0]["accepted"] is None


def test_calibrate_stops_when_the_user_gives_no_reading(board):
    rows = bench.calibrate(board.base, [500.0, 1000.0], lambda ctx: None, log=lambda s: None)
    assert rows == []


def test_calibrate_gives_up_after_max_rounds_and_says_so(board):
    stuck = lambda ctx: 50.0  # noqa: E731  the meter never moves
    rows = bench.calibrate(board.base, [5000.0], stuck, max_rounds=3, log=lambda s: None)
    assert len(rows) == 3 and not rows[-1]["within"]


def test_sweep_resistance_logs_target_reading_codes(board):
    rows = bench.sweep_resistance(board.base, [200.0, 2000.0], lambda ctx: board.meter(),
                                  log=lambda s: None)
    assert [r["target"] for r in rows] == [200.0, 2000.0]
    t = board.rig.last_target()
    assert (rows[-1]["coarse"], rows[-1]["fine"]) == (t.coarse, t.fine)
    assert rows[-1]["reading"] == pytest.approx(board.meter())


def test_expected_resistance_for_a_vishay_part_and_a_table_part():
    data = json.loads((ROOT / "data" / "thermistors.json").read_text())
    ten_k = data["thermistors"][2]
    assert bench.expected_resistance(ten_k, 25.0, data["materials"]) == pytest.approx(10000, rel=1e-3)
    table = {"name": "t", "table": [[0, 30000], [25, 10000], [60, 2500]]}
    assert bench.expected_resistance(table, 25.0, {}) == pytest.approx(10000)
    assert bench.expected_resistance(table, 0.0, {}) == pytest.approx(30000)
    mid = bench.expected_resistance(table, 40.0, {})
    assert 2500 < mid < 10000


def test_expected_resistance_matches_the_firmware_curve():
    from resistor_emulator import thermistor_resistance
    data = json.loads((ROOT / "data" / "thermistors.json").read_text())
    for i, entry in enumerate(data["thermistors"]):
        for t in (-30.0, 0.0, 25.0, 63.7, 110.0):
            assert bench.expected_resistance(entry, t, data["materials"]) == pytest.approx(
                thermistor_resistance(i, t), rel=2e-4)


def test_default_temps_stay_inside_the_reachable_span():
    data = json.loads((ROOT / "data" / "thermistors.json").read_text())
    for i, entry in enumerate(data["thermistors"]):
        temps = bench.default_temps(entry, data["materials"], floor=98.0, ceiling=101077.0)
        assert 5 <= len(temps) <= 12 and temps == sorted(temps)
        for t in temps:
            r = bench.expected_resistance(entry, t, data["materials"])
            assert 98.0 <= r <= 101077.0


def test_sweep_thermistor_logs_expected_and_measured(board, report):
    data = json.loads((ROOT / "data" / "thermistors.json").read_text())
    bench.calibrate(board.base, [1000.0, 10000.0, 50000.0], lambda ctx: board.meter(),
                    log=lambda s: None)
    rows = bench.sweep_thermistor(board.base, 2, [-10.0, 25.0, 60.0, 100.0], lambda ctx: board.meter(),
                                  data=data, log=lambda s: None)
    worst = max(abs(r["error_pct"]) for r in rows)
    passed = len(rows) == 4 and worst < 2.5
    report(
        name="bench_sweep_thermistor",
        input_value="10k part at -10, 25, 60, 100 C after a 3-point calibration",
        expected="expected resistance from the datasheet equation; measured within 2.5%",
        found=f"worst error {worst:.2f}%",
        source=SOURCE,
        passed=passed,
    )
    assert passed
    assert rows[1]["expected"] == pytest.approx(10000, rel=1e-3)


def test_csv_round_trip(tmp_path):
    rows = [{"target": 100.0, "reading": 101.5, "error": 1.5}, {"target": 200.0, "reading": 199.0, "error": -1.0}]
    path = bench.write_csv(tmp_path / "x.csv", rows)
    back = list(csv.DictReader(open(path)))
    assert [float(r["target"]) for r in back] == [100.0, 200.0]


def test_web_check_passes_on_a_board_that_behaves(board):
    results = bench.web_check(board.base, log=lambda s: None)
    assert results and all(r["ok"] for r in results)


def test_web_check_does_not_change_the_calibration(board):
    bench.calibrate(board.base, [500.0], lambda ctx: board.meter(), log=lambda s: None)
    before = board.rig.calibration().serialize()
    bench.web_check(board.base, log=lambda s: None)
    assert board.rig.calibration().serialize() == before


def test_web_check_flags_a_board_that_accepts_bad_input(board):
    original = board.handle
    board.handle = lambda path, form: (303, "") if path == "/resistance" else original(path, form)
    results = bench.web_check(board.base, log=lambda s: None)
    assert any(not r["ok"] for r in results)


def test_unreachable_board_gives_a_clear_error():
    with pytest.raises(bench.BoardError) as err:
        bench.get_state("http://127.0.0.1:9", timeout=0.5)
    assert "192.168.4.1" in str(err.value) or "reach" in str(err.value)


def test_sketch_page_format_matches_what_the_tool_parses():
    text = (ROOT / "firmware/esp32/resistor_emulator_main/resistor_emulator_main.ino").read_text()
    assert '" ohm: coarse code "' in text and '", fine code "' in text


def test_full_calibration_list_is_dense_and_stays_in_range():
    targets = bench.FULL_CALIBRATE_TARGETS
    assert 25 <= len(targets) <= 40 and targets == sorted(set(targets))
    assert targets[0] >= 110 and targets[-1] <= 100000
    # no gap bigger than 40% between neighbours above the fine-only range
    big = [(a, b) for a, b in zip(targets, targets[1:]) if a > 1100 and b / a > 1.4]
    assert not big


def test_full_calibration_fits_in_the_firmware_table(board):
    rows = bench.calibrate(board.base, bench.FULL_CALIBRATE_TARGETS, lambda ctx: board.meter(),
                           log=lambda s: None)
    assert board.rig.calibration().point_count() <= 48
    last = {}
    for r in rows:
        last[r["target"]] = r
    assert all(r["within"] for r in last.values())
