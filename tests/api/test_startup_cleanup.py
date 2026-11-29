"""The startup job that removes expired web chunks (T-35, HLD section 8.2)."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from qdrant_client import AsyncQdrantClient

from partner_agents.api.main import create_app
from partner_agents.retrieval.chunking import Chunk
from tests.graph.test_build import (  # noqa: F401  (fixtures are used by name)
    client,
    instant_retries,
    make_deps,
)

NOW = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)
OLD, NEW = "https://old.example/", "https://new.example/"


def one_chunk(text: str) -> list[Chunk]:
    return [Chunk(index=0, text=text, start=0, end=len(text), tokens=3, has_contact_pattern=False)]


def test_starting_the_app_removes_expired_chunks_and_keeps_fresh_ones(
    client: AsyncQdrantClient,  # noqa: F811
) -> None:
    deps = make_deps(client)
    deps.clock = lambda: NOW
    ttl = deps.settings.data_ttl_days
    store = deps.scout.store

    async def seed() -> None:
        await store.upsert_chunks(
            "r_old", OLD, "Old", one_chunk("old cookies page"), NOW - timedelta(days=ttl, hours=1)
        )
        await store.upsert_chunks(
            "r_new", NEW, "New", one_chunk("new cookies page"), NOW - timedelta(days=1)
        )

    asyncio.run(seed())
    with TestClient(create_app(deps, with_ui=False)):
        old = asyncio.run(store.search("cookies", "r_old", OLD, k=5))
        new = asyncio.run(store.search("cookies", "r_new", NEW, k=5))
    assert old == [] and len(new) == 1


def test_a_startup_failure_still_closes_the_dependencies(
    client: AsyncQdrantClient,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    deps = make_deps(client)
    closed: list[bool] = []

    async def aclose() -> None:
        closed.append(True)

    def no_graph(_deps: object) -> None:
        raise RuntimeError("the graph could not be built")

    deps.aclose = aclose  # type: ignore[method-assign]
    monkeypatch.setattr("partner_agents.api.main.build_graph", no_graph)
    with pytest.raises(RuntimeError), TestClient(create_app(deps, with_ui=False)):
        pass
    assert closed == [True]  # the clients were closed although the app never started


def test_an_unreachable_mongodb_does_not_stop_the_app_and_requests_get_a_503(
    client: AsyncQdrantClient,  # noqa: F811
) -> None:
    """T-69 runbook, "Atlas unreachable": the app starts, says so in the deep check and answers
    503 `store_unavailable` (HLD section 11) without the host or the driver's text."""
    from pymongo.errors import ServerSelectionTimeoutError

    deps = make_deps(client)

    async def no_indexes() -> None:
        raise ServerSelectionTimeoutError("cluster0.secret-host.mongodb.net:27017 timed out")

    async def no_leads(user_id: str, run_id: str | None = None) -> None:
        raise ServerSelectionTimeoutError("cluster0.secret-host.mongodb.net:27017 timed out")

    deps.repo.ensure_indexes = no_indexes  # type: ignore[attr-defined]
    deps.repo.list_leads = no_leads  # type: ignore[method-assign,assignment]
    with TestClient(create_app(deps, with_ui=False), raise_server_exceptions=False) as http:
        assert http.get("/api/health").status_code == 200
        down = http.get("/api/leads", params={"user_id": "u_1"})
    assert down.status_code == 503
    body = down.json()["error"]
    assert body["code"] == "store_unavailable" and body["retry_after_s"] == 30
    assert "secret-host" not in down.text and "27017" not in down.text


def test_a_vector_store_that_fails_does_not_stop_the_app(
    client: AsyncQdrantClient,  # noqa: F811
) -> None:
    deps = make_deps(client)

    async def broken(older_than: datetime) -> int:
        raise ConnectionError("qdrant is down")

    deps.scout.store.cleanup = broken  # type: ignore[method-assign]
    with TestClient(create_app(deps, with_ui=False)) as http:
        assert http.get("/api/health").status_code == 200


def test_an_unreachable_qdrant_gives_a_503_without_the_host(
    client: AsyncQdrantClient,  # noqa: F811
) -> None:
    from qdrant_client.http.exceptions import ResponseHandlingException

    deps = make_deps(client)

    async def down(*args: object, **kwargs: object) -> None:
        raise ResponseHandlingException("connect to qdrant-cloud.secret-host:6333 refused")

    deps.repo.list_leads = down  # type: ignore[method-assign,assignment]
    with TestClient(create_app(deps, with_ui=False), raise_server_exceptions=False) as http:
        response = http.get("/api/leads", params={"user_id": "u_1"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "store_unavailable"
    assert "secret-host" not in response.text
