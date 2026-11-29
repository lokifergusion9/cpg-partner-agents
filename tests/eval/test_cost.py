"""The cost range from token counts (T-68). Hand-computed."""

import json
from pathlib import Path

import pytest

from eval import cost


def test_cost_range_is_all_input_to_all_output() -> None:
    # 1M tokens on a model at $0.30 in / $2.50 out
    low, high = cost.cost_range({"extractor": 1_000_000})
    assert (low, high) == pytest.approx((0.30, 2.50))
    low, high = cost.cost_range({"extractor": 500_000, "router": 500_000})
    assert (low, high) == pytest.approx((0.30, 2.50))


def test_a_role_without_a_price_counts_nothing() -> None:
    assert cost.cost_range({"judge": 1_000_000}) == (0.0, 0.0)
    assert cost.cost_range({"extractor": 1_000_000}, {"extractor": "unknown-model"}) == (0.0, 0.0)


def test_per_search_tokens_come_from_an_e2e_report(tmp_path: Path) -> None:
    report = tmp_path / "e2e.json"
    report.write_text(
        json.dumps({"metrics": {"tokens_per_run": {"extractor": 19145.8, "router": 1081.3}}}),
        encoding="utf-8",
    )
    assert cost.per_search_tokens(report) == {"extractor": 19145.8, "router": 1081.3}


def test_per_call_tokens_average_the_agent_roles_and_skip_the_eval_roles(tmp_path: Path) -> None:
    items = [
        {"id": "p1", "tokens": {"caller": 1000, "classifier": 500, "simulator": 9999}},
        {"id": "p2", "tokens": {"caller": 3000, "classifier": 1500}},
        {"id": "p3", "ok": None, "error": "failed"},  # excluded: no tokens
    ]
    report = tmp_path / "calls.json"
    report.write_text(json.dumps({"items": items}), encoding="utf-8")
    assert cost.per_call_tokens(report) == {"caller": 2000.0, "classifier": 1000.0}
    (tmp_path / "old.json").write_text(json.dumps({"items": [{"id": "x"}]}), encoding="utf-8")
    with pytest.raises(ValueError, match="no per-call tokens"):
        cost.per_call_tokens(tmp_path / "old.json")
