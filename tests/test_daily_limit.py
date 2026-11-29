"""The public demo's daily model budget (``LLM_DAILY_LIMIT``, HLD §14)."""

import asyncio
from collections.abc import Iterator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage
from qdrant_client import AsyncQdrantClient

from partner_agents import llm
from partner_agents.api.main import create_app
from partner_agents.config import Settings, get_settings
from partner_agents.fakes import ScriptedChatModel
from partner_agents.graph.build import Context
from partner_agents.schemas import RouteDecision
from partner_agents.ui.app import send_message
from partner_agents.ui.calls import play_turn
from tests.api.test_api import deps_for, error_of
from tests.graph.test_build import (  # noqa: F401  (fixtures are used by name)
    DISCOVERY,
    client,
    instant_retries,
    seeded_approval,
)
from tests.ui.test_calls import make_ctx

ROUTE = RouteDecision(intent="cpg_qa", confidence=0.9, reason="q")


@pytest.fixture(autouse=True)
def fresh_counter(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Every test starts the day at zero calls (the counter is per process)."""
    monkeypatch.setattr(llm, "_daily", llm._DailyCounter())
    yield


def settings(limit: int) -> Settings:
    return Settings(_env_file=None, llm_daily_limit=limit)  # type: ignore[call-arg]


# --- the counter --------------------------------------------------------------------


def test_the_budget_allows_exactly_the_limit_then_refuses() -> None:
    for _ in range(3):
        llm._daily.spend(3)
    assert llm.daily_limit_reached(settings(3))
    with pytest.raises(llm.DailyLimitReached, match="resets at midnight UTC"):
        llm._daily.spend(3)
    assert llm._daily.count == 3  # a refused call is not counted


def test_no_limit_never_refuses() -> None:
    for _ in range(50):
        llm._daily.spend(0)
    assert not llm.daily_limit_reached(settings(0))


def test_a_new_utc_day_starts_from_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(llm, "_utc_today", lambda: date(2026, 11, 29))
    llm._daily.spend(1)
    assert llm.daily_limit_reached(settings(1))
    monkeypatch.setattr(llm, "_utc_today", lambda: date(2026, 11, 30))
    assert not llm.daily_limit_reached(settings(1))
    llm._daily.spend(1)  # allowed again


def test_the_message_is_not_mistaken_for_a_provider_quota_error() -> None:
    """It covers every provider, so falling back to another model would be wrong."""
    assert not llm.is_fallback_worthy(llm.DailyLimitReached())


# --- the hard stop in llm_slot --------------------------------------------------------


def test_a_model_call_over_the_budget_is_never_made(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_DAILY_LIMIT", "1")
    get_settings.cache_clear()
    model = ScriptedChatModel.repeating(ROUTE)
    ask = [HumanMessage(content="what is a broker?")]

    async def twice() -> None:
        await llm.invoke_structured(model, RouteDecision, ask, role="router")
        await llm.invoke_structured(model, RouteDecision, ask, role="router")

    with pytest.raises(llm.DailyLimitReached):
        asyncio.run(twice())
    assert len(model.received) == 1


# --- the entry points answer with the message instead of running a turn ---------------


def test_the_api_answers_429_daily_limit(client: AsyncQdrantClient) -> None:  # noqa: F811
    app = create_app(deps_for(client, DISCOVERY, llm_daily_limit=1), with_ui=False)
    llm._daily.spend(1)
    with TestClient(app) as web:
        response = web.post("/api/chat", json={"user_id": "u_1", "message": "find brokers"})
    assert response.status_code == 429
    assert error_of(response) == {"code": "daily_limit", "message": llm.DAILY_LIMIT_MESSAGE}


def test_the_chat_tab_shows_the_message_and_runs_nothing(
    client: AsyncQdrantClient,  # noqa: F811
) -> None:
    deps, graph, _ = seeded_approval(client)
    deps.settings = settings(1)
    llm._daily.spend(1)
    seen: list[str] = []
    outcome = asyncio.run(
        send_message(
            Context(deps=deps, graph=graph), user_id="u_1", thread_id="t_9", text="hello",
            client_ip="1.2.3.4", on_node=seen.append,
        )
    )  # fmt: skip
    assert outcome.reply == llm.DAILY_LIMIT_MESSAGE
    assert seen == []  # no node ran


def test_the_call_tab_shows_the_message_and_the_call_does_not_move(
    client: AsyncQdrantClient,  # noqa: F811
) -> None:
    ctx, call_id = make_ctx(client, [])  # no model reply is scripted: none may be asked for
    ctx.deps.settings = settings(1)
    llm._daily.spend(1)
    view = asyncio.run(play_turn(ctx, "u_1", call_id, None))
    assert view.notice == llm.DAILY_LIMIT_MESSAGE
    record = asyncio.run(ctx.deps.repo.get_call("u_1", call_id))
    assert record is not None and record.turns == []
