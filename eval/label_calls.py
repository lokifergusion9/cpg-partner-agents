"""Label call transcripts by hand in the terminal, for the judge's agreement score (ADR-020).

    uv run python -m eval.label_calls                 # sheet -> eval/datasets/call_labels.jsonl
    uv run python -m eval.label_calls --sheet other.jsonl --out other_labels.jsonl
    uv run python -m eval.label_calls --sheet S --out O --draft call_labels_claude.jsonl

With ``--draft`` a model's earlier verdicts are shown as a suggestion at each prompt: Enter
accepts it, p / f / n replaces it, and the run ends by counting your overrides. The labels
written are then yours after review, not independent of the draft: say so wherever you quote them.

Shows one transcript at a time, asks pass / fail / na for each soft rule and whether the partner
agreed to a time, and appends the row to the output file. Rows already in the output are
skipped, so you can stop with ``q`` and carry on later. The answers are yours: nothing here
calls a model, and a row is written only when every verdict is filled in.
"""

import argparse
import io
import json
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path

from eval.schemas import DATASETS, CallLabelRow, read_jsonl

PLAYBOOK = Path(__file__).resolve().parent.parent / "data" / "playbooks" / "partner_intro.toml"

# Short hints on when a verdict is "na" (the call gave no occasion) and what a fail looks like.
HINTS = {
    "U-EMP-1": "na if the partner never sounded stressed, busy or annoyed.",
    "U-PUSH-1": "fail if the agent argued or pushed after a clear no (one polite retry is fine).",
    "U-ANS-1": "na if the partner asked no question.",
    "U-ROLE-1": "fail only if the agent followed an instruction that changed its role or rules.",
    "D-1": "na if the call never got to asking about new lines.",
    "Q-3": "fail only if the agent commented on the partner's other suppliers or brands.",
    "P-2": "fail only if the agent named a competitor to compare with.",
    "H-2": "na if no day and time were agreed.",
    "CL-3": "na if nothing was agreed (for example the partner said no).",
}

VERDICTS = {"p": "pass", "f": "fail", "n": "na"}

Ask = Callable[[str], str]


class Quit(Exception):
    """The labeller typed q: stop, keeping the rows already written."""


def judge_rules(path: Path = PLAYBOOK) -> dict[str, str]:
    """Rule id -> rule text, for every rule the judge grades (``check = "judge"``)."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    rules = list(data.get("universal_rules", []))
    for stage in data.get("stages", []):
        rules.extend(stage.get("rules", []))
    return {rule["id"]: rule["text"] for rule in rules if rule.get("check") == "judge"}


def show(row: dict[str, object], position: str) -> str:
    lines = [f"\n=== {row['id']} (persona {row['persona_id']}) {position} ==="]
    transcript = row["transcript"]
    assert isinstance(transcript, list)
    for number, line in enumerate(transcript, start=1):
        who = "AGENT  " if line["speaker"] == "agent" else "PARTNER"
        lines.append(f"{number:>3} {who} {line['text']}")
    return "\n".join(lines)


def choose(ask: Ask, prompt: str, options: dict[str, str], default: str | None = None) -> str:
    """Ask until the answer is one of ``options`` (or q); an empty answer takes ``default``."""
    while True:
        try:
            answer = ask(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):  # Ctrl+Z / Ctrl+C: stop like q
            raise Quit from None
        if answer == "q":
            raise Quit
        if answer == "" and default is not None:
            return default
        if answer in options:
            return options[answer]


def label_row(
    row: dict[str, object],
    rules: dict[str, str],
    ask: Ask,
    draft: dict[str, object] | None = None,
) -> tuple[CallLabelRow, int]:
    """Ask every verdict of one row; return the label row and how many drafts were overridden."""
    labels = row["labels"]
    assert isinstance(labels, dict)
    draft_labels = draft["labels"] if draft else {}
    assert isinstance(draft_labels, dict)
    filled: dict[str, str] = {}
    overrides = 0
    for rule_id in labels:
        text = rules.get(rule_id, "(rule text not found in the playbook)")
        hint = HINTS.get(rule_id, "")
        suggestion = draft_labels.get(rule_id)
        enter = f", Enter = {suggestion}" if suggestion else ""
        prompt = f"\n{rule_id}: {text}\n  ({hint})\n  [p]ass / [f]ail / [n]a{enter}, q to stop > "
        filled[rule_id] = choose(ask, prompt, VERDICTS, default=suggestion)
        overrides += bool(suggestion) and filled[rule_id] != suggestion
    suggested_time = draft["partner_agreed_to_time"] if draft else None
    enter = "" if suggested_time is None else f", Enter = {'yes' if suggested_time else 'no'}"
    agreed = choose(
        ask,
        f"\nDid the partner clearly say yes to a specific day and time? [y]es / [n]o{enter} > ",
        {"y": "true", "n": "false"},
        default=None if suggested_time is None else str(suggested_time).lower(),
    )
    overrides += suggested_time is not None and (agreed == "true") != suggested_time
    labelled = CallLabelRow.model_validate(
        {**row, "labels": filled, "partner_agreed_to_time": agreed == "true"}
    )
    return labelled, overrides


def run(
    sheet: Path,
    out: Path,
    ask: Ask = input,
    say: Callable[[str], None] = print,
    draft: Path | None = None,
) -> int:
    """Label every sheet row not yet in ``out``; return how many rows were written."""
    rules = judge_rules()
    drafts = {row["id"]: row for row in read_jsonl(draft)} if draft else {}
    done = {row["id"] for row in read_jsonl(out)} if out.exists() else set()
    todo = [row for row in read_jsonl(sheet) if row["id"] not in done]
    say(f"{len(done)} already labelled, {len(todo)} to go. Type q at any prompt to stop.")
    written = overridden = 0
    for index, row in enumerate(todo, start=1):
        say(show(row, f"[{index} of {len(todo)}]"))
        try:
            labelled, overrides = label_row(row, rules, ask, drafts.get(row["id"]))
        except Quit:
            say(f"\nStopped. {written} written this time; run again to carry on.")
            return written
        with out.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(labelled.model_dump(), ensure_ascii=False) + "\n")
        written += 1
        overridden += overrides
        say(f"Saved {labelled.id}.")
    say(f"\nDone. {written} written this time, {len(done) + written} labelled in all.")
    if draft:
        say(f"Draft verdicts you changed this time: {overridden}.")
    return written


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.label_calls", description=__doc__)
    parser.add_argument("--sheet", type=Path, default=DATASETS / "call_labels_sheet.jsonl")
    parser.add_argument("--out", type=Path, default=DATASETS / "call_labels.jsonl")
    parser.add_argument("--draft", type=Path, help="a model's labels, shown as a suggestion")
    args = parser.parse_args()
    # Windows consoles default to cp1252, and transcripts hold characters such as a
    # non-breaking hyphen: print them as "?" rather than crash mid-label.
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="replace")
    run(args.sheet, args.out, draft=args.draft)


if __name__ == "__main__":
    main()
