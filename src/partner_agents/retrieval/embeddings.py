"""Text embeddings (HLD §6.5, ADR-003, ADR-030, ADR-031).

``BgeEmbedder`` runs ``BAAI/bge-small-en-v1.5`` locally through fastembed (ONNX Runtime, no
torch; 384-d, L2-normalised here, so cosine = dot product), or on Cloudflare Workers AI
(``CloudflareModel``, ``EMBEDDING_PROVIDER=cloudflare``) on a host too small to hold it.
The local vectors match the sentence-transformers ones it replaced (cosine 0.999999,
ADR-030). Documents are embedded in batches (``EMBEDDING_BATCH_SIZE``, 32 by default; ONNX
memory grows with the batch). Queries get the BGE instruction prefix. An in-process LRU cache
keyed by ``sha256(text)`` skips re-embedding the same text. The model loads on first use and
encodes in a worker thread, one call at a time.
"""

import asyncio
import functools
import hashlib
import math
import threading
from array import array
from collections import OrderedDict
from collections.abc import Callable, Sequence
from typing import Any, Protocol

import httpx

from partner_agents.config import Settings
from partner_agents.utils.cache_stats import record_cache
from partner_agents.utils.retry import DEFAULT_POLICY, RetryPolicy, retry_async

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
EMBEDDING_DIMENSION = 384
BATCH_SIZE = 32
CACHE_SIZE = 4096


class Embedder(Protocol):
    @property
    def dimension(self) -> int: ...

    async def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    async def embed_query(self, text: str) -> list[float]: ...


def load_fastembed(model_name: str, threads: int | None = None) -> Any:
    """The fastembed model (downloaded once into ``FASTEMBED_CACHE_PATH`` or its default cache).

    fastembed keeps the download, the tokenizer, the CLS pooling and the normalisation, so the
    vectors are its own; only the ONNX session is opened here, with options for the 512 MB demo
    host (ADR-030): no prepacked second copy of the weights, no per-shape memory pattern cache,
    basic graph optimisation, CPU only. The memory arena stays on: with one run at a time
    (``BgeEmbedder``'s lock) it reuses one buffer instead of fragmenting the heap.
    """
    import onnxruntime as ort
    from fastembed import TextEmbedding

    embedding = TextEmbedding(model_name, threads=threads, lazy_load=True)
    # fastembed's OnnxTextEmbedding (internal API, pinned by uv.lock and checked by a live test)
    inner: Any = embedding.model  # ``lazy_load`` downloaded the files and opened no session
    options = ort.SessionOptions()
    options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
    options.enable_mem_pattern = False
    options.add_session_config_entry("session.disable_prepacking", "1")
    if threads is not None:
        options.intra_op_num_threads = options.inter_op_num_threads = threads
    path = inner._model_dir / inner.model_description.model_file
    inner.model = ort.InferenceSession(
        str(path), sess_options=options, providers=["CPUExecutionProvider"]
    )
    inner._ensure_tokenizer()
    return embedding


# Workers AI ids of the models it serves that we can use (ADR-031). Same weights, CLS pooling.
CLOUDFLARE_MODELS = {"BAAI/bge-small-en-v1.5": "@cf/baai/bge-small-en-v1.5"}
CLOUDFLARE_URL = "https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"
CLOUDFLARE_MAX_BATCH = 100  # texts per request


class EmbeddingConfigError(ValueError):
    """The embedding settings cannot work (an unknown model, a missing Cloudflare key)."""


class CloudflareModel:
    """The bge model on Cloudflare Workers AI, behind fastembed's ``embed`` interface (ADR-031).

    The demo host has no memory for the model, so the vectors come over HTTPS: one request per
    batch of up to 100 texts, ``pooling: cls`` (the pooling bge was trained with, and the one
    fastembed uses), retried on 429 / 5xx / timeouts by ``utils/retry``. Text is sent to
    Cloudflare: page chunks and knowledge-base queries, never a contact the app has stored.
    """

    def __init__(
        self,
        model_name: str,
        *,
        account_id: str,
        api_token: str,
        timeout_s: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
        policy: RetryPolicy = DEFAULT_POLICY,
    ) -> None:
        if model_name not in CLOUDFLARE_MODELS:
            raise EmbeddingConfigError(f"Workers AI does not serve {model_name} for this app")
        self._url = CLOUDFLARE_URL.format(account=account_id, model=CLOUDFLARE_MODELS[model_name])
        self._headers = {"Authorization": f"Bearer {api_token}"}
        self._timeout_s = timeout_s
        self._transport = transport
        self._policy = policy

    def embed(self, texts: Sequence[str], batch_size: int = CLOUDFLARE_MAX_BATCH) -> list[Any]:
        """Called from ``BgeEmbedder``'s worker thread, which has no event loop of its own."""
        return asyncio.run(self._embed_all(list(texts), min(batch_size, CLOUDFLARE_MAX_BATCH)))

    async def _embed_all(self, texts: list[str], batch_size: int) -> list[Any]:
        vectors: list[Any] = []
        async with httpx.AsyncClient(timeout=self._timeout_s, transport=self._transport) as client:
            for offset in range(0, len(texts), batch_size):
                batch = texts[offset : offset + batch_size]

                async def once(batch: list[str] = batch) -> Any:
                    response = await client.post(
                        self._url, headers=self._headers, json={"text": batch, "pooling": "cls"}
                    )
                    response.raise_for_status()
                    return response.json()

                body = await retry_async(once, policy=self._policy)
                data = (body.get("result") or {}).get("data") if isinstance(body, dict) else None
                if not isinstance(data, list) or len(data) != len(batch):
                    raise ValueError("Workers AI returned no embedding for every text")
                vectors.extend(data)
        return vectors


def embedder_from(settings: Settings) -> "BgeEmbedder":
    """The app's embedder: model, batch size and threads from the settings, run locally or, with
    ``EMBEDDING_PROVIDER=cloudflare``, on Workers AI."""
    factory: Callable[[str], Any] | None = None
    if settings.embedding_provider == "cloudflare":
        account, token = settings.cloudflare_account_id, settings.cloudflare_api_token
        if not account or token is None:
            raise EmbeddingConfigError(
                "EMBEDDING_PROVIDER=cloudflare needs CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN"
            )
        factory = functools.partial(
            CloudflareModel,
            account_id=account,
            api_token=token.get_secret_value(),
            timeout_s=settings.embedding_timeout_s,
        )
        if settings.embedding_model not in CLOUDFLARE_MODELS:  # fail at start-up, not mid-run
            raise EmbeddingConfigError(
                f"Workers AI does not serve {settings.embedding_model} for this app"
            )
    return BgeEmbedder(
        settings.embedding_model,
        batch_size=settings.embedding_batch_size,
        threads=settings.embedding_threads,
        model_factory=factory,
    )


def _normalised(row: Sequence[float]) -> list[float]:
    vector = [float(x) for x in row]
    norm = math.sqrt(sum(x * x for x in vector))
    return [x / norm for x in vector] if norm > 0 else vector


class BgeEmbedder:
    def __init__(
        self,
        model_name: str,
        *,
        dimension: int = EMBEDDING_DIMENSION,
        batch_size: int = BATCH_SIZE,
        cache_size: int = CACHE_SIZE,
        threads: int | None = None,
        model_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self._model_name = model_name
        self._dimension = dimension
        self._batch_size = batch_size
        self._cache_size = cache_size
        self._model_factory = model_factory or functools.partial(load_fastembed, threads=threads)
        self._model: Any = None
        # Loads the model once and runs it one call at a time: parallel ONNX runs each hold their
        # own working memory (measured: +175 MB in one discovery), and on a small CPU they are not
        # faster than one after the other.
        self._model_lock = threading.Lock()
        # Packed doubles: the same values as the lists, at about a quarter of the memory (a full
        # cache of 4096 vectors is ~12 MB instead of ~50 MB on the 512 MB demo host).
        self._cache: OrderedDict[str, array[float]] = OrderedDict()
        self.cache_hits = 0
        self.cache_misses = 0

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return await self._embed(list(texts))

    async def embed_query(self, text: str) -> list[float]:
        [vector] = await self._embed([BGE_QUERY_PREFIX + text])
        return vector

    async def _embed(self, texts: list[str]) -> list[list[float]]:
        keys = [hashlib.sha256(text.encode("utf-8")).hexdigest() for text in texts]
        missing: dict[str, str] = {}  # key -> text, each distinct text once
        # This call's own vectors. The result is built from here, not from the shared cache: while
        # this call waits for the encoder, another call may evict a hit it found a moment ago.
        found: dict[str, Sequence[float]] = {}
        hits = misses = 0
        for key, text in zip(keys, texts, strict=True):
            if key in self._cache:
                self._cache.move_to_end(key)
                found[key] = self._cache[key]
                hits += 1
            elif key not in missing:
                missing[key] = text
                misses += 1
            else:
                hits += 1
        self.cache_hits += hits
        self.cache_misses += misses
        record_cache("embed", hits=hits, misses=misses)  # this run's counters (RunRecord.cache)
        pending = list(missing.items())
        for offset in range(0, len(pending), self._batch_size):
            batch = pending[offset : offset + self._batch_size]
            vectors = await asyncio.to_thread(self._encode, [text for _, text in batch])
            for (key, _), vector in zip(batch, vectors, strict=True):
                found[key] = vector
                self._cache[key] = array("d", vector)
        # Evict only after the whole request is stored, so a big request cannot evict itself.
        while len(self._cache) > max(self._cache_size, len(set(keys))):
            self._cache.popitem(last=False)
        return [list(found[key]) for key in keys]

    def _encode(self, texts: list[str]) -> list[list[float]]:
        with self._model_lock:
            if self._model is None:
                self._model = self._model_factory(self._model_name)
            encoded = list(self._model.embed(texts, batch_size=self._batch_size))
        vectors = [_normalised(row) for row in encoded]
        if vectors and len(vectors[0]) != self._dimension:
            raise ValueError(
                f"{self._model_name} gave {len(vectors[0])}-d vectors, expected {self._dimension}"
            )
        return vectors
