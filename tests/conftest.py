import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build"
LIB_PATH = BUILD_DIR / "libresistoremulator.dylib"

_SOURCES = [
    "src/bindings.cpp",
    "src/rtd_curve.cpp",
    "src/digipot_map.cpp",
    "src/temperature_controller.cpp",
]


@pytest.fixture(scope="session", autouse=True)
def _build_shared_library():
    BUILD_DIR.mkdir(exist_ok=True)
    cmd = [
        "g++", "-std=c++17", "-Wall", "-Wextra", "-shared", "-fPIC",
        "-o", str(LIB_PATH),
        *[str(ROOT / s) for s in _SOURCES],
    ]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.exit(f"Failed to build C++ shared library:\n{result.stderr}", returncode=1)


_REPORT_ROWS: list[dict] = []


@pytest.fixture
def report():
    """Call this inside a test to log one row: report(name=..., input_value=...,
    expected=..., found=..., source=..., passed=...). Written to
    test_report.md once the whole session finishes."""
    def _record(name, input_value, expected, found, source, passed):
        _REPORT_ROWS.append({
            "name": name,
            "input": input_value,
            "expected": expected,
            "found": found,
            "source": source,
            "passed": passed,
        })
    return _record


def pytest_sessionfinish(session, exitstatus):
    report_path = ROOT / "test_report.md"
    passed_count = sum(1 for r in _REPORT_ROWS if r["passed"])
    lines = [
        "# Test Report",
        "",
        f"{passed_count}/{len(_REPORT_ROWS)} checks passed.",
        "",
        "| Test | Input | Expected | Found | Source | Result |",
        "|---|---|---|---|---|---|",
    ]
    for row in _REPORT_ROWS:
        status = "PASS" if row["passed"] else "**FAIL**"
        lines.append(
            f"| {row['name']} | {row['input']} | {row['expected']} | "
            f"{row['found']} | {row['source']} | {status} |"
        )
    report_path.write_text("\n".join(lines) + "\n")
