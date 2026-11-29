"""What a search or a call costs at paid prices, from measured token counts (T-68).

    uv run python -m eval.cost

Token counts in the reports are totals per role, with no split between input and output, so a
cost is a range: every token at the model's input price (the lowest it can be) to every token at
its output price (the highest). Agent prompts are mostly input, so the true cost sits near the
low end. Prices are ``config.PRICE_TABLE``. Free tiers cost nothing; this is for sizing a paid
deployment.
"""

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from partner_agents.config import PRICE_TABLE

RESULTS = Path(__file__).resolve().parent / "results"
# The models the committed runs used, per role (EVAL section 8).
ROLE_MODELS = {
    "router": "gemini-3.5-flash-lite",
    "extractor": "gemini-3.5-flash-lite",
    "writer": "gemini-3.5-flash-lite",
    "classifier": "gemini-3.5-flash-lite",
    "caller": "gemini-3.5-flash-lite",
}


def cost_range(
    tokens: Mapping[str, float], models: Mapping[str, str] = ROLE_MODELS
) -> tuple[float, float]:
    """(lowest, highest) dollars for ``tokens`` per role. A role with no price counts nothing."""
    low = high = 0.0
    for role, count in tokens.items():
        price = PRICE_TABLE.get(models.get(role, ""))
        if price is None:
            continue
        low += count * price[0] / 1_000_000
        high += count * price[1] / 1_000_000
    return low, high


def per_search_tokens(report: Path) -> dict[str, float]:
    """Mean tokens per role for one discovery, from an e2e report."""
    data = json.loads(report.read_text(encoding="utf-8"))
    return dict(data["metrics"]["tokens_per_run"])


def per_call_tokens(report: Path) -> dict[str, float]:
    """Mean agent tokens per role for one call (caller, classifier), from a calls report's
    ``tokens_per_call``. The simulator and judge are the eval's cost, not the product's, and are
    left out."""
    per_call = json.loads(report.read_text(encoding="utf-8"))["metrics"].get("tokens_per_call")
    if not per_call:
        raise ValueError(f"{report.name} has no per-call tokens")
    return {role: float(per_call[role]) for role in ("caller", "classifier") if role in per_call}


def main(argv: Sequence[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    search = Path(args[0]) if args else RESULTS / "2026-11-26_e2e_none.json"
    default_call = next(RESULTS.glob("2026-11-26_calls_gemini_judge-*.json"))  # n=20, test split
    search_tokens = per_search_tokens(search)
    low, high = cost_range(search_tokens)
    total = sum(search_tokens.values())
    print(
        f"search: {total:,.0f} tokens ({search.name}); ${low:.4f} to ${high:.4f} each; "
        f"100 searches ${100 * low:.2f} to ${100 * high:.2f}"
    )
    if True:
        call = Path(args[1]) if len(args) > 1 else default_call
        call_tokens = per_call_tokens(call)
        low, high = cost_range(call_tokens)
        print(
            f"call: {sum(call_tokens.values()):,.0f} tokens ({call.name}); ${low:.4f} to "
            f"${high:.4f} each; 100 calls ${100 * low:.2f} to ${100 * high:.2f}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
