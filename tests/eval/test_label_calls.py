import json
from collections.abc import Iterator
from pathlib import Path

from eval.label_calls import HINTS, judge_rules, run
from eval.schemas import load_call_labels

RULES = ["U-EMP-1", "H-2"]


def sheet_row(row_id: str) -> dict[str, object]:
    return {
        "id": row_id,
        "persona_id": "p001",
        "transcript": [
            {"speaker": "agent", "text": "Hello, I am an AI assistant."},
            {"speaker": "partner", "text": "Hi, Tuesday at 10 works."},
        ],
        "labels": dict.fromkeys(RULES),
        "partner_agreed_to_time": None,
    }


def write_sheet(path: Path, *ids: str) -> Path:
    path.write_text("".join(json.dumps(sheet_row(i)) + "\n" for i in ids), encoding="utf-8")
    return path


def answers(*values: str) -> Iterator[str]:
    return iter(values)


def test_every_judge_rule_in_the_playbook_has_text_and_a_hint() -> None:
    rules = judge_rules()
    assert set(rules) == set(HINTS)
    assert all(text for text in rules.values())


def test_a_labelled_row_is_written_and_loads_as_a_human_label(tmp_path: Path) -> None:
    sheet = write_sheet(tmp_path / "sheet.jsonl", "L01")
    out = tmp_path / "labels.jsonl"
    given = answers("x", "p", "N", "y")  # an unknown answer is asked again; case is ignored
    assert run(sheet, out, ask=lambda _: next(given), say=lambda _: None) == 1
    (row,) = load_call_labels(out)
    assert row.labels == {"U-EMP-1": "pass", "H-2": "na"} and row.partner_agreed_to_time


def test_q_stops_without_writing_the_half_done_row_and_a_rerun_carries_on(
    tmp_path: Path,
) -> None:
    sheet = write_sheet(tmp_path / "sheet.jsonl", "L01", "L02")
    out = tmp_path / "labels.jsonl"
    first = answers("f", "p", "n", "p", "q")  # L01 complete, quit inside L02
    assert run(sheet, out, ask=lambda _: next(first), say=lambda _: None) == 1
    assert [row.id for row in load_call_labels(out)] == ["L01"]
    second = answers("n", "n", "n")  # only L02 is asked
    assert run(sheet, out, ask=lambda _: next(second), say=lambda _: None) == 1
    rows = load_call_labels(out)
    assert [row.id for row in rows] == ["L01", "L02"]
    assert rows[1].labels == {"U-EMP-1": "na", "H-2": "na"} and not rows[1].partner_agreed_to_time
