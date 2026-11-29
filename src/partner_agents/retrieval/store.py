"""Qdrant vector store for fetched page chunks (HLD §6.5, §8.2).

Collection ``web_chunks``: 384-d cosine vectors with the payload ``run_id``, ``url``,
``title``, ``chunk_index``, ``text``, ``has_contact_pattern``, ``fetched_at``. Searches are
always filtered by ``run_id`` *and* ``url`` so one page can never crowd out another
(ADR-007). A point id is derived from ``(run_id, url, chunk_index)``, so indexing the same
page twice replaces its points.
"""

import asyncio
import logging
import uuid
import warnings
from collections.abc import Collection, Sequence
from datetime import UTC, datetime, timedelta

from pydantic import HttpUrl, TypeAdapter
from qdrant_client import AsyncQdrantClient, models

from partner_agents.config import Settings
from partner_agents.retrieval.chunking import Chunk
from partner_agents.retrieval.embeddings import Embedder
from partner_agents.schemas import KBPassage, RetrievedChunk

logger = logging.getLogger(__name__)

WEB_CHUNKS = "web_chunks"
_URL = TypeAdapter(HttpUrl)


def make_client(settings: Settings) -> AsyncQdrantClient:
    """Qdrant Cloud when ``QDRANT_URL`` is set, otherwise an on-disk local store."""
    if settings.qdrant_is_local:
        return AsyncQdrantClient(path=settings.qdrant_local_path)
    key = settings.qdrant_api_key.get_secret_value() if settings.qdrant_api_key else None
    return AsyncQdrantClient(url=settings.qdrant_url, api_key=key)


def point_id(run_id: str, url: str, chunk_index: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{run_id}|{url}|{chunk_index}"))


def page_filter(run_id: str, url: str) -> models.Filter:
    return models.Filter(
        must=[
            models.FieldCondition(key="run_id", match=models.MatchValue(value=run_id)),
            models.FieldCondition(key="url", match=models.MatchValue(value=url)),
        ]
    )


class _QdrantCollection:
    """What both stores share: the client, the embedder and creating the collection once.

    ``ensure_collection`` runs on every use and is cheap after the first call. Concurrent first
    callers (several pages searched at once, two requests on a cold start) must not all create
    the collection, so the check is repeated under a lock. A subclass lists the payload indexes
    it filters on in ``_INDEXES``.
    """

    _INDEXES: tuple[tuple[str, models.PayloadSchemaType], ...] = ()

    async def ping(self) -> None:
        """Raise when Qdrant cannot be reached (``/api/health?deep=1``)."""
        await self._client.get_collections()

    def __init__(self, client: AsyncQdrantClient, embedder: Embedder, collection: str) -> None:
        self._client = client
        self._embedder = embedder
        self._collection = collection
        self._ready = False
        self._ready_lock = asyncio.Lock()

    def _is_ready(self) -> bool:
        """A call, not the attribute, so mypy does not narrow it across the ``await`` points."""
        return self._ready

    async def close(self) -> None:
        await self._client.close()

    async def ensure_collection(self) -> None:
        """Create the collection and its payload indexes if they do not exist."""
        if self._is_ready():
            return
        async with self._ready_lock:
            if self._is_ready():  # another caller created it while this one waited
                return
            if not await self._client.collection_exists(self._collection):
                await self._client.create_collection(
                    self._collection,
                    vectors_config=models.VectorParams(
                        size=self._embedder.dimension, distance=models.Distance.COSINE
                    ),
                )
            # Always, not only for a new collection: Qdrant Cloud refuses a filter on a field
            # without a payload index, and a collection made by an earlier version lacks the
            # newer ones. Creating an index that exists is a no-op.
            with warnings.catch_warnings():
                # The local store accepts but ignores payload indexes, and says so.
                warnings.simplefilter("ignore", UserWarning)
                for field, schema in self._INDEXES:
                    await self._client.create_payload_index(self._collection, field, schema)
            self._ready = True


class VectorStore(_QdrantCollection):
    _INDEXES = (
        ("run_id", models.PayloadSchemaType.KEYWORD),
        ("url", models.PayloadSchemaType.KEYWORD),
        ("fetched_at", models.PayloadSchemaType.DATETIME),
        ("has_contact_pattern", models.PayloadSchemaType.BOOL),  # the contact-only search
        ("chunk_index", models.PayloadSchemaType.INTEGER),  # excluding chunks already chosen
    )

    def __init__(
        self, client: AsyncQdrantClient, embedder: Embedder, *, collection: str = WEB_CHUNKS
    ) -> None:
        super().__init__(client, embedder, collection)

    async def upsert_chunks(
        self,
        run_id: str,
        url: str,
        title: str | None,
        chunks: Sequence[Chunk],
        fetched_at: datetime,
    ) -> int:
        """Embed and store ``chunks`` of one page. Returns the number of points written."""
        if not chunks:
            return 0
        await self.ensure_collection()
        vectors = await self._embedder.embed_documents([chunk.text for chunk in chunks])
        points = [
            models.PointStruct(
                id=point_id(run_id, url, chunk.index),
                vector=vector,
                payload={
                    "run_id": run_id,
                    "url": url,
                    "title": title,
                    "chunk_index": chunk.index,
                    "text": chunk.text,
                    "has_contact_pattern": chunk.has_contact_pattern,
                    "fetched_at": fetched_at.astimezone(UTC).isoformat(),
                },
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        await self._client.upsert(self._collection, points=points)
        return len(points)

    async def search(
        self,
        query: str,
        run_id: str,
        url: str,
        k: int,
        *,
        contact_only: bool = False,
        exclude: Collection[int] = (),
    ) -> list[RetrievedChunk]:
        """The ``k`` chunks of one page (this run, this url) most similar to ``query``.

        ``contact_only`` keeps chunks flagged ``has_contact_pattern`` (they come back marked
        ``selected_by="contact_pattern"``); ``exclude`` skips chunk indexes already chosen.
        """
        await self.ensure_collection()
        vector = await self._embedder.embed_query(query)
        query_filter = page_filter(run_id, url)
        if contact_only:
            query_filter.must.append(  # type: ignore[union-attr]
                models.FieldCondition(
                    key="has_contact_pattern", match=models.MatchValue(value=True)
                )
            )
        if exclude:
            query_filter.must_not = [
                models.FieldCondition(key="chunk_index", match=models.MatchAny(any=sorted(exclude)))
            ]
        response = await self._client.query_points(
            self._collection,
            query=vector,
            query_filter=query_filter,
            limit=k,
            with_payload=True,
        )
        selected_by = "contact_pattern" if contact_only else "vector"
        return [
            _to_chunk(point.id, point.payload or {}, point.score, selected_by)
            for point in response.points
        ]

    async def cleanup(self, older_than: datetime) -> int:
        """Delete points fetched before ``older_than``. Returns how many were removed."""
        await self.ensure_collection()
        stale = models.Filter(
            must=[
                models.FieldCondition(
                    key="fetched_at", range=models.DatetimeRange(lt=older_than.astimezone(UTC))
                )
            ]
        )
        count = (await self._client.count(self._collection, count_filter=stale, exact=True)).count
        if count:
            await self._client.delete(
                self._collection, points_selector=models.FilterSelector(filter=stale)
            )
            logger.info("expired chunks removed", extra={"count": count})
        return count


async def expire_old_chunks(store: VectorStore, now: datetime, ttl_days: int) -> int:
    """The startup job (T-35): delete ``web_chunks`` points older than ``ttl_days``.

    Pages expire through the MongoDB TTL index; Qdrant has no TTL, so this does it for the
    chunks. Returns how many were removed. A failure is logged and counts as 0: a slow or
    unreachable vector store must not stop the app from starting.
    """
    try:
        return await store.cleanup(now - timedelta(days=ttl_days))
    except Exception as exc:
        logger.warning("chunk cleanup failed", extra={"error_type": type(exc).__name__})
        return 0


CPG_KB = "cpg_kb"


def kb_point_id(doc_id: str, chunk_index: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"kb|{doc_id}|{chunk_index}"))


class KnowledgeStore(_QdrantCollection):
    """Qdrant collection ``cpg_kb`` for the CPG knowledge-base notes (HLD §8.2).

    Payload: ``doc_id``, ``title``, ``source_url``, ``topic``, ``chunk_index``, ``text``. A
    point id comes from ``(doc_id, chunk_index)``, so ingesting a note again replaces it.
    """

    _INDEXES = (
        ("topic", models.PayloadSchemaType.KEYWORD),
        ("doc_id", models.PayloadSchemaType.KEYWORD),
        ("chunk_index", models.PayloadSchemaType.INTEGER),  # dropping a note's stale chunks
    )

    def __init__(
        self, client: AsyncQdrantClient, embedder: Embedder, *, collection: str = CPG_KB
    ) -> None:
        super().__init__(client, embedder, collection)

    async def upsert_doc(
        self, doc_id: str, title: str, source_url: str, topic: str, chunks: Sequence[Chunk]
    ) -> int:
        """Store the chunks of one note and drop any older chunks it no longer has."""
        await self.ensure_collection()
        vectors = await self._embedder.embed_documents([chunk.text for chunk in chunks])
        points = [
            models.PointStruct(
                id=kb_point_id(doc_id, chunk.index),
                vector=vector,
                payload={
                    "doc_id": doc_id,
                    "title": title,
                    "source_url": source_url,
                    "topic": topic,
                    "chunk_index": chunk.index,
                    "text": chunk.text,
                },
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        if points:
            await self._client.upsert(self._collection, points=points)
        await self._delete(
            models.Filter(
                must=[
                    models.FieldCondition(key="doc_id", match=models.MatchValue(value=doc_id)),
                    models.FieldCondition(key="chunk_index", range=models.Range(gte=len(chunks))),
                ]
            )
        )
        return len(points)

    async def prune(self, keep_doc_ids: Collection[str]) -> int:
        """Remove the notes that are no longer on disk. Returns how many notes were removed."""
        stale = await self.doc_ids() - set(keep_doc_ids)
        for doc_id in stale:
            await self._delete(
                models.Filter(
                    must=[
                        models.FieldCondition(key="doc_id", match=models.MatchValue(value=doc_id))
                    ]
                )
            )
        return len(stale)

    async def _delete(self, selector: models.Filter) -> None:
        await self._client.delete(
            self._collection, points_selector=models.FilterSelector(filter=selector)
        )

    async def search(self, query: str, k: int = 5) -> list[KBPassage]:
        """The ``k`` knowledge-base chunks most similar to ``query``, best first."""
        await self.ensure_collection()
        vector = await self._embedder.embed_query(query)
        response = await self._client.query_points(
            self._collection, query=vector, limit=k, with_payload=True
        )
        return [
            KBPassage(
                doc_id=str(payload["doc_id"]),
                title=str(payload["title"]),
                source_url=str(payload["source_url"]),
                chunk_index=int(payload["chunk_index"]),
                text=str(payload["text"]),
                score=point.score,
            )
            for point in response.points
            if (payload := point.payload)
        ]

    async def count(self) -> int:
        await self.ensure_collection()
        return (await self._client.count(self._collection, exact=True)).count

    async def doc_ids(self) -> set[str]:
        await self.ensure_collection()
        found: set[str] = set()
        offset: models.ExtendedPointId | None = None
        while True:
            points, offset = await self._client.scroll(
                self._collection, limit=256, offset=offset, with_payload=["doc_id"]
            )
            found.update(str(p.payload["doc_id"]) for p in points if p.payload)
            if offset is None:
                return found


def _to_chunk(
    point: object, payload: dict[str, object], score: float, selected_by: str = "vector"
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=str(point),
        url=_URL.validate_python(payload["url"]),
        chunk_index=int(payload["chunk_index"]),  # type: ignore[call-overload]
        text=str(payload["text"]),
        score=score,
        selected_by=selected_by,  # type: ignore[arg-type]
    )
