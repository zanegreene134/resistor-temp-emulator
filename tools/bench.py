#!/usr/bin/env python3
"""Drives the emulator's web page and logs results, for the lab and the figures.

Join the board's Wi-Fi (ResistorEmulator), then for example:

    python3 tools/bench.py web-check
    python3 tools/bench.py calibrate
    python3 tools/bench.py sweep-resistance
    python3 tools/bench.py sweep-thermistor --profile 2

You read the meter and type the number (1234, 0.1347k and 1.2M all work), or
pass --meter-cmd "<shell command that prints the reading>" to read it
automatically. Empty input stops the run. Every command saves a CSV in
data/runs/. Standard library only.
"""
import argparse
import bisect
import csv
import json
import math
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_thermistors as gen  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = "http://192.168.4.1"
DEFAULT_RESISTANCE_TARGETS = [100, 150, 300, 500, 1000, 1100, 2000, 5000, 10000, 20000, 50000, 100000]
CALIBRATE_TARGETS = [150, 500, 1100, 10000, 50000, 100000]
# About 30 targets: fine-only region, then roughly 25% steps up to 100 kohm, so the
# correction table has no long straight-line gaps.
FULL_CALIBRATE_TARGETS = [120, 150, 200, 300, 500, 800, 1100] + [
    round(1100 * (100000 / 1100) ** (i / 22), -1 if i < 12 else -2) for i in range(1, 23)]


class BoardError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _unreachable(base, err):
    return BoardError(
        f"Cannot reach the board at {base} ({err}). Join the ResistorEmulator Wi-Fi "
        f"(password capstone2026), check the board is powered, and that its address is 192.168.4.1.")


def post(base, path, timeout=5.0, **fields):
    """POST a form. Returns (status, body); a 303 is returned, not followed."""
    data = urllib.parse.urlencode(fields).encode()
    request = urllib.request.Request(base + path, data=data, method="POST")
    try:
        with _opener.open(request, timeout=timeout) as response:
            return response.status, response.read().decode(errors="replace")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode(errors="replace")
    except (urllib.error.URLError, OSError) as err:
        raise _unreachable(base, err)


def get_page(base, timeout=5.0, path="/"):
    try:
        with _opener.open(base + path, timeout=timeout) as response:
            return response.status, response.read().decode(errors="replace")
    except urllib.error.HTTPError as err:
        return err.code, ""
    except (urllib.error.URLError, OSError) as err:
        raise _unreachable(base, err)


def get_state(base, timeout=5.0):
    """What the page says the board is doing: the codes sent and any warnings."""
    _, page = get_page(base, timeout)
    text = re.sub(r"<[^>]*>", " ", page)
    match = re.search(r"coarse code (\d+), fine code (\d+)", text)
    return {
        "coarse": int(match.group(1)) if match else None,
        "fine": int(match.group(2)) if match else None,
        "i2c_warning": "did not answer over I2C" in text,
        "unreachable": "Outside what the digipots can reach" in text,
    }


def get_status(base, timeout=5.0):
    """The sweep status line: idle, running <C> <ohm> <elapsed s> <total s>, or finished <C> <ohm>."""
    status, body = get_page(base, timeout, "/status")
    if status != 200:
        raise BoardError(f"The board answered {status} for /status")
    return body.strip()


def parse_status(text):
    parts = text.split()
    state = parts[0] if parts else ""
    if state == "running" and len(parts) == 5:
        return {"state": state, "temp_c": float(parts[1]), "ohms": float(parts[2]),
                "elapsed": float(parts[3]), "total": float(parts[4])}
    if state == "finished" and len(parts) == 3:
        return {"state": state, "temp_c": float(parts[1]), "ohms": float(parts[2])}
    return {"state": state}


def parse_reading(text):
    """A meter reading in ohms from text like 9870, 0.1347k or 1.2M. None if unusable."""
    cleaned = re.sub(r"(ohms?|Ω)\s*$", "", text.strip(), flags=re.I).replace(",", "").replace(" ", "")
    scale = 1.0
    if cleaned[-1:] in ("k", "K"):
        scale, cleaned = 1e3, cleaned[:-1]
    elif cleaned[-1:] == "M":
        scale, cleaned = 1e6, cleaned[:-1]
    try:
        value = float(cleaned) * scale
    except ValueError:
        return None
    return value if math.isfinite(value) and value > 0 else None


# ---- thermistor expectations (independent of the firmware) ----

def expected_resistance(entry, temp_c, materials):
    """Resistance the part should have at temp_c: the datasheet equation, or a
    Beta fit between table points (same method as the firmware)."""
    if "vishay" in entry:
        v = entry["vishay"]
        return gen.vishay_resistance(materials[v["material"]], float(v["r25"]), temp_c)
    temps = [float(p[0]) for p in entry["table"]]
    ohms = [float(p[1]) for p in entry["table"]]
    i = min(max(bisect.bisect_right(temps, temp_c) - 1, 0), len(temps) - 2)
    t0, t1 = temps[i] + 273.15, temps[i + 1] + 273.15
    beta = math.log(ohms[i] / ohms[i + 1]) / (1 / t0 - 1 / t1)
    return ohms[i] * math.exp(beta * (1 / (temp_c + 273.15) - 1 / t0))


def default_temps(entry, materials, floor=98.0, ceiling=101077.0):
    """About ten temperatures, in 5 C steps, that the digipots can reach, plus 25 C."""
    if "vishay" in entry:
        lo, hi = float(entry.get("min_c", -40)), float(entry.get("max_c", 125))
    else:
        lo, hi = float(entry["table"][0][0]), float(entry["table"][-1][0])
    reachable = [t for t in range(math.ceil(lo / 5) * 5, math.floor(hi / 5) * 5 + 1, 5)
                 if floor <= expected_resistance(entry, t, materials) <= ceiling]
    if len(reachable) > 10:
        picks = {reachable[round(i * (len(reachable) - 1) / 9)] for i in range(10)}
    else:
        picks = set(reachable)
    if 25 in reachable:
        picks.add(25)
    return sorted(picks)


# ---- meter ----

def manual_meter(log=print):
    def read(ctx):
        extra = f", coarse {ctx['coarse']} fine {ctx['fine']}" if ctx.get("coarse") is not None else ""
        while True:
            answer = input(f"  Meter reading for {ctx['label']}{extra} (Enter to stop): ")
            if not answer.strip() or answer.strip().lower() in ("q", "quit"):
                return None
            value = parse_reading(answer)
            if value is not None:
                return value
            log("  That is not a resistance. Try again, for example 9870 or 0.1347k.")
    return read


def command_meter(command):
    def read(ctx):
        out = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30,
                             env={"TARGET": str(ctx["target"]), "LABEL": ctx["label"], "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"})
        value = parse_reading(out.stdout.strip().splitlines()[-1] if out.stdout.strip() else "")
        if value is None:
            raise BoardError(f"meter command printed no usable reading: {out.stdout!r} {out.stderr!r}")
        return value
    return read


# ---- runs ----

def _tolerance(target):
    return max(2.0, 0.001 * target)


def _set_resistance(base, target):
    status, body = post(base, "/resistance", ohms=repr(float(target)))
    if status != 303:
        raise BoardError(f"The board refused {target} ohm ({status}): {body}")


def calibrate(base, targets, meter, max_rounds=6, log=print):
    """For each target: set it, read the meter, record the reading, repeat until
    the meter is within tolerance. The first row per target is the reading before
    calibrating, the last is after."""
    rows = []
    for target in targets:
        log(f"Target {target} ohm")
        _set_resistance(base, target)
        for rnd in range(1, max_rounds + 1):
            state = get_state(base)
            reading = meter({"target": target, "round": rnd, "label": f"{target} ohm", **state})
            if reading is None:
                return rows
            error = reading - target
            within = abs(error) <= _tolerance(target)
            row = {"target": float(target), "round": rnd, "reading": reading, "error": error,
                   "error_pct": 100.0 * error / target, "within": within, "accepted": None,
                   "coarse": state["coarse"], "fine": state["fine"]}
            rows.append(row)
            log(f"  round {rnd}: {reading:.2f} ohm, error {error:+.2f} ({'ok' if within else 'adjusting'})")
            if within or rnd == max_rounds:
                break
            status, body = post(base, "/measurement", measured=repr(reading))
            row["accepted"] = status == 303
            if status != 303:
                log(f"  board did not use that reading: {body}")
    return rows


def sweep_resistance(base, targets, meter, log=print):
    rows = []
    for target in targets:
        _set_resistance(base, target)
        state = get_state(base)
        reading = meter({"target": target, "round": 1, "label": f"{target} ohm", **state})
        if reading is None:
            break
        error = reading - target
        rows.append({"target": float(target), "reading": reading, "error": error,
                     "error_pct": 100.0 * error / target, "coarse": state["coarse"], "fine": state["fine"]})
        log(f"  {target} ohm -> {reading:.2f} ({100.0 * error / target:+.2f}%)")
    return rows


def sweep_thermistor(base, profile, temps, meter, data=None, log=print):
    data = data or gen.load_json()
    entry = data["thermistors"][profile]
    rows = []
    for temp in temps:
        status, body = post(base, "/thermistor", profile=str(profile), ntcC=repr(float(temp)))
        if status != 303:
            raise BoardError(f"The board refused {entry['name']} at {temp} C ({status}): {body}")
        expected = expected_resistance(entry, temp, data["materials"])
        state = get_state(base)
        reading = meter({"target": expected, "round": 1, "label": f"{entry['name']} at {temp} C (expect {expected:.1f} ohm)", **state})
        if reading is None:
            break
        error = reading - expected
        rows.append({"part": entry["name"], "temp_c": float(temp), "expected": expected, "reading": reading,
                     "error": error, "error_pct": 100.0 * error / expected,
                     "unreachable": state["unreachable"], "coarse": state["coarse"], "fine": state["fine"]})
        log(f"  {temp} C: expect {expected:.1f}, read {reading:.1f} ({100.0 * error / expected:+.2f}%)")
    return rows


WEB_CASES = [
    ("page loads", "GET", "/", {}, 200),
    ("resistance, valid", "POST", "/resistance", {"ohms": "5000"}, 303),
    ("resistance, not a number", "POST", "/resistance", {"ohms": "abc"}, 400),
    ("resistance, negative", "POST", "/resistance", {"ohms": "-5"}, 400),
    ("resistance, zero", "POST", "/resistance", {"ohms": "0"}, 400),
    ("resistance, field missing", "POST", "/resistance", {"foo": "1"}, 400),
    ("thermistor, valid", "POST", "/thermistor", {"profile": "2", "ntcC": "25"}, 303),
    ("thermistor, no such part", "POST", "/thermistor", {"profile": "99", "ntcC": "25"}, 400),
    ("thermistor, fractional part number", "POST", "/thermistor", {"profile": "1.5", "ntcC": "25"}, 400),
    ("thermistor, temperature missing", "POST", "/thermistor", {"profile": "2"}, 400),
    ("thermistor, temperature not a number", "POST", "/thermistor", {"profile": "2", "ntcC": "abc"}, 400),
    ("raw codes, valid", "POST", "/codes", {"coarse": "0", "fine": "0"}, 303),
    ("raw codes, coarse too big", "POST", "/codes", {"coarse": "2000", "fine": "0"}, 400),
    ("raw codes, fine too big", "POST", "/codes", {"coarse": "0", "fine": "300"}, 400),
    ("raw codes, negative", "POST", "/codes", {"coarse": "0", "fine": "-1"}, 400),
    ("raw codes, fractional", "POST", "/codes", {"coarse": "1.5", "fine": "0"}, 400),
    ("sweep, valid", "POST", "/sweep",
     {"profile": "2", "fromC": "20", "toC": "100", "seconds": "10", "mode": "temperature"}, 303),
    ("sweep, duration too short", "POST", "/sweep",
     {"profile": "2", "fromC": "20", "toC": "100", "seconds": "0", "mode": "temperature"}, 400),
    ("sweep, no such part", "POST", "/sweep",
     {"profile": "99", "fromC": "20", "toC": "100", "seconds": "10", "mode": "temperature"}, 400),
    ("sweep, bad mode", "POST", "/sweep",
     {"profile": "2", "fromC": "20", "toC": "100", "seconds": "10", "mode": "sideways"}, 400),
    ("sweep, end temperature out of reach", "POST", "/sweep",
     {"profile": "2", "fromC": "-30", "toC": "100", "seconds": "10", "mode": "temperature"}, 400),
    ("sweep, duration missing", "POST", "/sweep",
     {"profile": "2", "fromC": "20", "toC": "100", "mode": "temperature"}, 400),
    ("sweep stop", "POST", "/sweep/stop", {}, 303),
    ("status line", "GET", "/status", {}, 200),
    ("measurement, not a number", "POST", "/measurement", {"measured": "abc"}, 400),
    ("measurement with no target set", "POST", "/measurement", {"measured": "500"}, 400),
]


def web_check(base, log=print):
    """Every route with good and bad input. Never records a usable measurement, so
    the saved calibration is not changed."""
    results = []
    for label, method, path, fields, expected in WEB_CASES:
        if method == "GET":
            status, body = get_page(base, path=path)
            ok = status == expected
            if path == "/":
                ok = ok and all(f in body for f in ("/resistance", "/thermistor", "/codes", "/sweep"))
        else:
            status = post(base, path, **fields)[0]
            ok = status == expected
        results.append({"case": label, "expected": expected, "status": status, "ok": ok})
        log(f"  {'PASS' if ok else 'FAIL'}  {label}: got {status}, expected {expected}")
    return results


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = []
    for row in rows:
        fields += [k for k in row if k not in fields]
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return path


def _output_path(kind, out):
    return Path(out) if out else ROOT / "data" / "runs" / f"{time.strftime('%Y%m%d-%H%M%S')}-{kind}.csv"


def _parse_list(text):
    return [float(x) for x in text.split(",") if x.strip()]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default=DEFAULT_BASE, help="board address (default %(default)s)")
    parser.add_argument("--meter-cmd", help="shell command that prints the meter reading in ohms")
    parser.add_argument("--out", help="CSV path (default data/runs/<time>-<command>.csv)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("web-check", help="every route, good and bad input")
    c = sub.add_parser("calibrate", help="enter-a-reading loop until each target is within tolerance")
    c.add_argument("--targets", type=_parse_list, default=None)
    c.add_argument("--full", action="store_true", help="about 30 targets across the whole range")
    c.add_argument("--max-rounds", type=int, default=6)
    r = sub.add_parser("sweep-resistance", help="set resistances, log the meter reading")
    r.add_argument("--targets", type=_parse_list, default=DEFAULT_RESISTANCE_TARGETS)
    t = sub.add_parser("sweep-thermistor", help="set temperatures on one part, log the meter reading")
    t.add_argument("--profile", type=int, default=2, help="part number in dropdown order (default 2, the 10k)")
    t.add_argument("--temps", type=_parse_list)
    t.add_argument("--floor", type=float, default=98.0)
    t.add_argument("--ceiling", type=float, default=101077.0)
    args = parser.parse_args(argv)

    meter = command_meter(args.meter_cmd) if args.meter_cmd else manual_meter()
    try:
        if args.command == "web-check":
            results = web_check(args.base)
            bad = [x for x in results if not x["ok"]]
            print(f"{len(results) - len(bad)}/{len(results)} routes behaved.")
            return 1 if bad else 0
        if args.command == "calibrate":
            targets = args.targets or (FULL_CALIBRATE_TARGETS if args.full else CALIBRATE_TARGETS)
            rows = calibrate(args.base, targets, meter, args.max_rounds)
        elif args.command == "sweep-resistance":
            rows = sweep_resistance(args.base, args.targets, meter)
        else:
            data = gen.load_json()
            if not 0 <= args.profile < len(data["thermistors"]):
                print(f"No part {args.profile}; there are {len(data['thermistors'])}.")
                return 1
            temps = args.temps or default_temps(data["thermistors"][args.profile], data["materials"],
                                                args.floor, args.ceiling)
            print(f"{data['thermistors'][args.profile]['name']} at {temps} C")
            rows = sweep_thermistor(args.base, args.profile, temps, meter, data)
    except BoardError as err:
        print(err)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.")
        return 1
    if rows:
        print(f"Saved {write_csv(_output_path(args.command, args.out), rows)}")
    else:
        print("No readings were taken.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
