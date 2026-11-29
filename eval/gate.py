"""The eval gate: a small live eval that must stay above its floors (T-66, EVAL section 10).

    uv run python -m eval.gate                       # run the three suites, then compare
    uv run python -m eval.gate --results DIR         # only compare reports already in DIR

The run is routing (dev split, 20 queries), injection (9 attacks and a control page) and three
short call personas, about 80 model calls. Floors live in ``eval/thresholds.toml``. The table goes
to the job summary (``$GITHUB_STEP_SUMMARY``) when that is set, otherwise to the terminal, and the
exit code is 1 when any metric is below its floor or missing. Nothing here reads or prints a key:
the providers read them from the environment.
"""

import argparse
import json
import os
import sys
import tempfile
import tomllib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator

from eval import run

THRESHOLDS = Path(__file__).resolve().parent / "thresholds.toml"
# (suite, extra eval.run arguments): the whole gate, in the order it runs.
PLAN: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("routing", ("--split", "dev")),
    ("injection", ("--split", "dev")),
    ("calls", ("--split", "dev", "--persona", "p004", "--persona", "p006", "--persona", "p007")),
)


class Floor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min: float | None = None
    max: float | None = None

    @model_validator(mode="after")
    def _one_bound(self) -> "Floor":
        if (self.min is None) == (self.max is None):
            raise ValueError("a floor has exactly one of min and max")
        return self

    def holds(self, value: float) -> bool:
        return value >= self.min if self.min is not None else value <= (self.max or 0.0)

    def __str__(self) -> str:
        return f">= {self.min:g}" if self.min is not None else f"<= {self.max:g}"


class Row(BaseModel):
    suite: str
    metric: str
    value: float | None
    floor: Floor

    @property
    def passed(self) -> bool:
        return self.value is not None and self.floor.holds(self.value)


def load_thresholds(path: Path = THRESHOLDS) -> dict[str, dict[str, Floor]]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {
        suite: {metric: Floor.model_validate(bound) for metric, bound in metrics.items()}
        for suite, metrics in data.items()
    }


def load_reports(directory: Path) -> dict[str, dict[str, Any]]:
    """The metrics of each suite's report in ``directory``. A skipped suite has none."""
    reports: dict[str, dict[str, Any]] = {}
    for path in sorted(directory.glob("*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        if report.get("skipped") is None:
            reports[report["suite"]] = report.get("metrics", {})
    return reports


def evaluate(
    reports: Mapping[str, Mapping[str, Any]], thresholds: Mapping[str, Mapping[str, Floor]]
) -> list[Row]:
    """One row per floor. A missing suite or metric has no value and so fails."""
    rows = []
    for suite, floors in thresholds.items():
        metrics = reports.get(suite, {})
        for metric, floor in floors.items():
            value = metrics.get(metric)
            numeric = float(value) if isinstance(value, int | float) else None
            rows.append(Row(suite=suite, metric=metric, value=numeric, floor=floor))
    return rows


def render(rows: Sequence[Row]) -> str:
    lines = [
        "## Eval gate",
        "",
        "| suite | metric | value | floor | |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        value = "missing" if row.value is None else f"{row.value:.3f}"
        lines.append(
            f"| {row.suite} | {row.metric} | {value} | {row.floor} | "
            f"{'pass' if row.passed else '**FAIL**'} |"
        )
    failed = [r for r in rows if not r.passed]
    lines += ["", f"{len(rows) - len(failed)} of {len(rows)} metrics hold their floor."]
    return "\n".join(lines) + "\n"


def run_plan(out: Path, provider: str) -> None:
    """Run the three suites; the models per role come from the environment (``LLM_MODEL_*``)."""
    for suite, extra in PLAN:
        args = ["--suite", suite, "--provider", provider, "--no-cache", "--out", str(out), *extra]
        code = run.main(args)
        if code:
            raise SystemExit(f"{suite} did not finish (exit {code})")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval.gate", description=__doc__)
    parser.add_argument("--thresholds", type=Path, default=THRESHOLDS)
    parser.add_argument("--results", type=Path, help="compare these reports instead of running")
    parser.add_argument("--provider", default="groq", choices=["gemini", "groq", "ollama", "fake"])
    args = parser.parse_args(argv)
    thresholds = load_thresholds(args.thresholds)
    if args.results is not None:
        reports = load_reports(args.results)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run_plan(Path(tmp), args.provider)
            reports = load_reports(Path(tmp))
    rows = evaluate(reports, thresholds)
    table = render(rows)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(table)
    print(table)
    return 0 if all(row.passed for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
