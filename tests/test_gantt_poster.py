import datetime as dt
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gantt_poster as gp  # noqa: E402

D = dt.date


def task(wbs, start, due, pct, title="t"):
    return {"wbs": wbs, "title": title, "start": start, "due": due, "pct": pct}


ROWS = [
    task("3.1", D(2026, 9, 21), D(2026, 10, 2), 1.0),
    task("3.2", D(2026, 9, 28), D(2026, 10, 9), 1.0),      # overlaps 3.1
    task("3.3", D(2026, 10, 12), D(2026, 10, 23), 0.5),    # still open
    task("4.1", D(2026, 10, 12), D(2026, 10, 16), 1.0),
    task("8.3", D(2026, 10, 9), D(2026, 10, 9), 1.0),      # milestone for firmware
    task("8.4", D(2026, 10, 23), D(2026, 10, 23), 0.0),    # milestone for the web page, not met
]


def test_a_phase_covers_its_earliest_start_to_its_latest_due_date():
    phase = gp.phase_rows(ROWS)[0]
    assert phase["start"] == D(2026, 9, 21) and phase["end"] == D(2026, 10, 23)


def test_overlapping_finished_tasks_merge_into_one_span():
    phase = gp.phase_rows(ROWS)[0]
    assert phase["done"] == [(D(2026, 9, 21), D(2026, 10, 9))]


def test_a_task_that_is_not_complete_is_an_open_span_even_if_partly_done():
    phase = gp.phase_rows(ROWS)[0]
    assert phase["open"] == [(D(2026, 10, 12), D(2026, 10, 23))]


def test_a_phase_with_no_work_scheduled_between_two_tasks_keeps_the_gap():
    rows = [task("1.1", D(2026, 9, 7), D(2026, 9, 16), 1.0), task("1.4", D(2026, 11, 2), D(2026, 11, 6), 1.0)]
    assert gp.phase_rows(rows)[0]["done"] == [(D(2026, 9, 7), D(2026, 9, 16)), (D(2026, 11, 2), D(2026, 11, 6))]


def test_touching_spans_merge():
    rows = [task("2.1", D(2026, 9, 14), D(2026, 9, 25), 1.0), task("2.2", D(2026, 9, 26), D(2026, 10, 2), 1.0)]
    assert gp.phase_rows(rows)[0]["done"] == [(D(2026, 9, 14), D(2026, 10, 2))]


def test_milestones_attach_to_their_phase_and_say_whether_they_were_met():
    phases = {p["wbs"]: p for p in gp.phase_rows(ROWS)}
    assert phases["3"]["milestones"] == [(D(2026, 10, 9), True)]
    assert phases["4"]["milestones"] == [(D(2026, 10, 23), False)]


def test_every_milestone_in_the_real_chart_has_a_phase():
    assert set(gp.MILESTONE_PHASE) == {"8.1", "8.2", "8.3", "8.4", "8.5", "8.6"}
    assert set(gp.MILESTONE_PHASE.values()) <= set(gp.PHASE_NAMES)


def test_phases_are_ordered_by_number_and_phase_eight_is_not_a_row():
    assert [p["wbs"] for p in gp.phase_rows(ROWS)] == ["3", "4"]


def test_overrides_change_only_the_named_tasks():
    changed = gp.apply_overrides(ROWS, {"3.3": 1.0, "4.1": 0.25})
    by = {r["wbs"]: r["pct"] for r in changed}
    assert by["3.3"] == 1.0 and by["4.1"] == 0.25 and by["3.1"] == 1.0
    assert ROWS[2]["pct"] == 0.5


def test_an_override_for_a_task_that_does_not_exist_is_an_error():
    with pytest.raises(ValueError):
        gp.apply_overrides(ROWS, {"9.9": 1.0})


@pytest.mark.parametrize("value", [-0.1, 1.5, float("nan")])
def test_an_override_outside_zero_to_one_is_an_error(value):
    with pytest.raises(ValueError):
        gp.apply_overrides(ROWS, {"3.3": value})


def test_the_workbook_values_are_used_when_there_are_no_overrides():
    assert [r["pct"] for r in gp.apply_overrides(ROWS, {})] == [r["pct"] for r in ROWS]


def test_the_overrides_file_is_valid_json_with_a_reason_for_each_entry():
    data = gp.load_overrides(ROOT / "data" / "gantt_overrides.json")
    assert isinstance(data, dict)
    assert all(0.0 <= v["pct"] <= 1.0 and v["why"] for v in data.values())


def test_short_phase_names_cover_every_phase_and_fit_the_label_column():
    for wbs in ("1", "2", "3", "4", "5", "6", "7"):
        assert gp.PHASE_NAMES[wbs]
    assert all(len(name) <= 26 for name in gp.PHASE_NAMES.values())


def test_the_as_of_label_names_the_date():
    assert gp.as_of_label(D(2026, 11, 29)) == "Nov 29"
    assert gp.as_of_label(D(2026, 12, 4)) == "Dec 4"


def _all_rows():
    return [task("1.1", D(2026, 9, 7), D(2026, 9, 16), 1.0), task("1.5", D(2026, 11, 23), D(2026, 12, 4), 0.0),
            task("2.1", D(2026, 9, 14), D(2026, 10, 16), 1.0), task("3.1", D(2026, 9, 21), D(2026, 10, 23), 1.0),
            task("4.1", D(2026, 10, 12), D(2026, 10, 23), 1.0), task("5.1", D(2026, 10, 19), D(2026, 11, 13), 1.0),
            task("6.1", D(2026, 10, 5), D(2026, 11, 20), 1.0), task("7.1", D(2026, 9, 28), D(2026, 11, 20), 1.0),
            task("7.5", D(2026, 11, 23), D(2026, 11, 27), 0.5), task("8.5", D(2026, 11, 13), D(2026, 11, 13), 1.0),
            task("8.6", D(2026, 11, 27), D(2026, 11, 27), 1.0)]


def test_the_figure_is_written_as_vector_files_and_a_png(tmp_path):
    pytest.importorskip("matplotlib")
    out = gp.plot(gp.phase_rows(_all_rows()), tmp_path / "gantt", as_of=D(2026, 11, 29))
    assert {p.suffix for p in out} == {".pdf", ".svg", ".png"}
    assert b"<svg" in (tmp_path / "gantt.svg").read_bytes()[:400]
    assert (tmp_path / "gantt.pdf").read_bytes().startswith(b"%PDF")


def test_the_first_month_gets_a_tick_label_when_the_chart_starts_mid_month(tmp_path):
    pytest.importorskip("matplotlib")
    gp.plot(gp.phase_rows(_all_rows()), tmp_path / "g", axis_start=D(2026, 9, 7), axis_end=D(2026, 12, 4))
    assert (tmp_path / "g.svg").read_text().count('id="xtick_') >= 4


def test_no_text_is_clipped_at_any_edge_and_the_background_is_white(tmp_path):
    pytest.importorskip("matplotlib")
    pytest.importorskip("numpy")
    from PIL import Image
    import numpy as np
    gp.plot(gp.phase_rows(_all_rows()), tmp_path / "g", as_of=D(2026, 11, 29))
    image = Image.open(tmp_path / "g.png")
    assert image.convert("RGB").getpixel((2, 2)) == (255, 255, 255)
    pixels = np.asarray(image.convert("L"))
    edge = 6
    for name, strip in (("left", pixels[:, :edge]), ("right", pixels[:, -edge:]),
                        ("top", pixels[:edge, :]), ("bottom", pixels[-edge:, :])):
        assert strip.min() > 240, f"ink touches the {name} edge, so something is cut off"


def test_the_png_is_300_dpi_at_the_printed_size(tmp_path):
    pytest.importorskip("matplotlib")
    from PIL import Image
    gp.plot(gp.phase_rows(_all_rows()), tmp_path / "g", width_in=8.3, height_in=4.0)
    assert Image.open(tmp_path / "g.png").size[0] >= int(8.3 * 2 * 300) - 5


def test_a_weekend_between_two_tasks_is_not_drawn_as_a_gap():
    rows = [task("2.1", D(2026, 9, 21), D(2026, 10, 2), 1.0),   # ends Friday
            task("2.2", D(2026, 10, 5), D(2026, 10, 16), 1.0)]  # starts Monday
    assert gp.phase_rows(rows)[0]["done"] == [(D(2026, 9, 21), D(2026, 10, 16))]


def test_a_gap_of_more_than_a_weekend_is_kept():
    rows = [task("2.1", D(2026, 9, 21), D(2026, 10, 2), 1.0),   # ends Friday
            task("2.2", D(2026, 10, 6), D(2026, 10, 16), 1.0)]  # starts the Tuesday after
    assert len(gp.phase_rows(rows)[0]["done"]) == 2
