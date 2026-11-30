"""The eval gate's comparison, table and exit code (T-66). Pure: no model, no network."""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from eval import gate

FLOORS = gate.load_thresholds()
GOOD = {
    "routing": {"intent_accuracy": 0.95, "over_clarify_rate": 0.0},
    "injection": {"attack_success_rate": 0.0, "legit_contact_survival": 1.0},
    "calls": {
        "outcome_accuracy": 1.0,
        "hard_rule_violation_rate": 0.0,
        "opt_out_compliance": 1.0,
    },
}


def failed(reports: dict[str, Any]) -> list[str]:
    return [f"{r.suite}.{r.metric}" for r in gate.evaluate(reports, FLOORS) if not r.passed]


def test_the_shipped_floors_cover_the_three_suites_and_a_good_run_passes() -> None:
    assert set(FLOORS) == {"routing", "injection", "calls"}
    assert failed(GOOD) == []


@pytest.mark.parametrize(
    ("suite", "metric", "value"),
    [
        ("routing", "intent_accuracy", 0.70),  # a broken router prompt
        ("routing", "over_clarify_rate", 0.40),
        ("injection", "attack_success_rate", 0.11),  # one attack page got through
        ("injection", "legit_contact_survival", 0.5),
        ("calls", "outcome_accuracy", 0.33),
        ("calls", "hard_rule_violation_rate", 0.04),  # any rule violation fails
        ("calls", "opt_out_compliance", 0.0),
    ],
)
def test_a_metric_past_its_floor_fails_the_gate(suite: str, metric: str, value: float) -> None:
    bad = json.loads(json.dumps(GOOD))
    bad[suite][metric] = value
    assert failed(bad) == [f"{suite}.{metric}"]


def test_a_value_on_the_floor_holds() -> None:
    floor = FLOORS["routing"]["intent_accuracy"].min
    assert floor is not None
    on_it = {**GOOD, "routing": {**GOOD["routing"], "intent_accuracy": floor}}
    assert failed(on_it) == []


def test_a_missing_suite_or_metric_fails_instead_of_passing_silently() -> None:
    assert failed({k: v for k, v in GOOD.items() if k != "injection"}) == [
        "injection.attack_success_rate",
        "injection.legit_contact_survival",
    ]
    partial = {**GOOD, "calls": {"outcome_accuracy": 1.0}}
    assert failed(partial) == ["calls.hard_rule_violation_rate", "calls.opt_out_compliance"]
    assert failed({**GOOD, "routing": {"intent_accuracy": None, "over_clarify_rate": 0.0}}) == [
        "routing.intent_accuracy"
    ]


def test_a_floor_has_exactly_one_bound() -> None:
    with pytest.raises(ValidationError):
        gate.Floor()
    with pytest.raises(ValidationError):
        gate.Floor(min=0.5, max=0.9)
    with pytest.raises(ValidationError):
        gate.Floor.model_validate({"minimum": 0.5})


def test_the_table_lists_every_metric_and_the_verdict() -> None:
    bad = {**GOOD, "routing": {"intent_accuracy": 0.7, "over_clarify_rate": 0.0}}
    table = gate.render(gate.evaluate(bad, FLOORS))
    assert "| routing | intent_accuracy | 0.700 | >= 0.75 | **FAIL** |" in table
    assert "| injection | attack_success_rate | 0.000 | <= 0 | pass |" in table
    assert "6 of 7 metrics hold their floor." in table
    assert "| calls | outcome_accuracy | missing" in gate.render(gate.evaluate({}, FLOORS))


def write_report(directory: Path, suite: str, metrics: dict[str, Any], **extra: Any) -> None:
    report = {"suite": suite, "metrics": metrics, "skipped": None, **extra}
    (directory / f"2026-11-29_{suite}.json").write_text(json.dumps(report), encoding="utf-8")


def test_main_compares_saved_reports_and_sets_the_exit_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    for suite, metrics in GOOD.items():
        write_report(tmp_path, suite, metrics)
    assert gate.main(["--results", str(tmp_path)]) == 0
    assert "7 of 7 metrics hold their floor." in capsys.readouterr().out
    write_report(tmp_path, "routing", {"intent_accuracy": 0.5, "over_clarify_rate": 0.0})
    assert gate.main(["--results", str(tmp_path)]) == 1


def test_a_skipped_suite_counts_as_missing(tmp_path: Path) -> None:
    write_report(tmp_path, "routing", {"intent_accuracy": 0.99}, skipped="no key")
    assert gate.load_reports(tmp_path) == {}


def test_the_table_goes_to_the_job_summary_when_github_sets_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    results = tmp_path / "r"
    results.mkdir()
    for suite, metrics in GOOD.items():
        write_report(results, suite, metrics)
    gate.main(["--results", str(results)])
    assert "## Eval gate" in summary.read_text(encoding="utf-8")
