import asyncio
import json
import math
import threading
import time
from typing import Any

import httpx
import pytest
import respx

from partner_agents.config import Settings
from partner_agents.fakes import HashingEmbedder
from partner_agents.retrieval import embeddings
from partner_agents.retrieval.embeddings import (
    BGE_QUERY_PREFIX,
    BgeEmbedder,
)
from partner_agents.utils.retry import RetryPolicy

DIM = 4


class FakeModel:
    """Stands in for fastembed's TextEmbedding: records every ``embed`` call."""

    def __init__(self, dimension: int = DIM) -> None:
        self.dimension = dimension
        self.batches: list[list[str]] = []
        self.kwargs: list[dict[str, Any]] = []

    def embed(self, texts: list[str], **kwargs: Any) -> list[list[float]]:
        self.batches.append(list(texts))
        self.kwargs.append(kwargs)
        return [[float(len(text)), 0.0, 0.0, float(i)] for i, text in enumerate(texts)]


def embedder(model: FakeModel | None = None, **kwargs: Any) -> tuple[BgeEmbedder, FakeModel]:
    fake = model or FakeModel()
    options: dict[str, Any] = {"dimension": DIM, "model_factory": lambda name: fake}
    return BgeEmbedder("fake-model", **{**options, **kwargs}), fake


def run[T](coro: Any) -> T:
    return asyncio.run(coro)  # type: ignore[no-any-return]


def test_documents_are_embedded_in_batches_of_32() -> None:
    emb, model = embedder()
    texts = [f"document number {n}" for n in range(70)]
    vectors = run(emb.embed_documents(texts))
    assert [len(batch) for batch in model.batches] == [32, 32, 6]
    assert len(vectors) == 70
    assert all(len(v) == DIM for v in vectors)


def test_the_model_gets_the_batch_size() -> None:
    emb, model = embedder(batch_size=4)
    run(emb.embed_documents([f"t{n}" for n in range(10)]))
    assert [len(batch) for batch in model.batches] == [4, 4, 2]
    assert model.kwargs[0] == {"batch_size": 4}


def test_vectors_are_l2_normalised() -> None:
    emb, _ = embedder()
    [vector] = run(emb.embed_documents(["abc"]))  # the fake gives [3, 0, 0, 0]
    assert vector == [1.0, 0.0, 0.0, 0.0]
    zero_model = BgeEmbedder("z", dimension=2, model_factory=lambda _: ZeroModel())
    zero = run(zero_model.embed_query("q"))
    assert zero == [0.0, 0.0]  # a zero vector is left alone, not divided by zero


class ZeroModel:
    def embed(self, texts: list[str], **_: Any) -> list[list[float]]:
        return [[0.0, 0.0] for _ in texts]


def test_embedder_from_settings_passes_the_model_batch_size_and_threads(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loads: list[tuple[str, int | None]] = []

    class Model384(FakeModel):
        def embed(self, texts: list[str], **kwargs: Any) -> list[list[float]]:
            self.batches.append(list(texts))
            return [[1.0] * 384 for _ in texts]

    def fake_load(name: str, threads: int | None = None) -> FakeModel:
        loads.append((name, threads))
        return Model384()

    monkeypatch.setattr(embeddings, "load_fastembed", fake_load)
    settings = Settings(_env_file=None, embedding_batch_size=2, embedding_threads=1)  # type: ignore[call-arg]
    emb = embeddings.embedder_from(settings)
    run(emb.embed_documents(["a", "b", "c"]))
    assert loads == [("BAAI/bge-small-en-v1.5", 1)]
    assert [len(batch) for batch in emb._model.batches] == [2, 1]  # type: ignore[attr-defined]


# --- Cloudflare Workers AI (ADR-031) -----------------------------------------------------

CF_URL = "https://api.cloudflare.com/client/v4/accounts/acct/ai/run/@cf/baai/bge-small-en-v1.5"
NO_WAIT = RetryPolicy(attempts=3, base_delay_s=0, max_delay_s=0)


def cf_reply(request: httpx.Request) -> httpx.Response:
    texts = json.loads(request.content)["text"]
    data = [[float(len(t)), 1.0] + [0.0] * 382 for t in texts]
    return httpx.Response(200, json={"result": {"shape": [len(texts), 384], "data": data}})


def cf_model(**kwargs: Any) -> embeddings.CloudflareModel:
    return embeddings.CloudflareModel(
        "BAAI/bge-small-en-v1.5", account_id="acct", api_token="tok-123", policy=NO_WAIT, **kwargs
    )


@respx.mock
def test_cloudflare_sends_cls_pooling_and_the_token_in_batches_of_at_most_100() -> None:
    route = respx.post(CF_URL).mock(side_effect=cf_reply)
    vectors = cf_model().embed([f"t{n}" for n in range(150)], batch_size=500)
    assert len(vectors) == 150
    sent = [json.loads(call.request.content) for call in route.calls]
    assert [len(body["text"]) for body in sent] == [100, 50]
    assert all(body["pooling"] == "cls" for body in sent)
    assert route.calls[0].request.headers["Authorization"] == "Bearer tok-123"


@respx.mock
def test_cloudflare_is_retried_on_429_then_succeeds() -> None:
    route = respx.post(CF_URL).mock(
        side_effect=[httpx.Response(429, json={"errors": []}), httpx.Response(200, json={
            "result": {"data": [[1.0] + [0.0] * 383]}})]
    )  # fmt: skip
    assert len(cf_model().embed(["x"])) == 1
    assert route.call_count == 2


@respx.mock
def test_cloudflare_without_a_vector_for_every_text_is_an_error() -> None:
    respx.post(CF_URL).mock(return_value=httpx.Response(200, json={"result": {"data": []}}))
    with pytest.raises(ValueError, match="every text"):
        cf_model().embed(["x", "y"])


@respx.mock
def test_the_embedder_normalises_and_caches_cloudflare_vectors_like_local_ones() -> None:
    route = respx.post(CF_URL).mock(side_effect=cf_reply)
    settings = Settings(  # type: ignore[call-arg]
        _env_file=None,
        embedding_provider="cloudflare",
        cloudflare_account_id="acct",
        cloudflare_api_token="tok-123",
    )
    emb = embeddings.embedder_from(settings)
    [vector] = run(emb.embed_documents(["abc"]))  # Workers AI gives [3, 1, 0, ...]
    assert math.isclose(sum(x * x for x in vector), 1.0)
    run(emb.embed_documents(["abc"]))
    assert route.call_count == 1  # the second time came from the cache


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"cloudflare_account_id": "acct"}, "CLOUDFLARE_API_TOKEN"),
        ({"cloudflare_api_token": "tok"}, "CLOUDFLARE_ACCOUNT_ID"),
        (
            {"cloudflare_account_id": "a", "cloudflare_api_token": "t", "embedding_model": "x/y"},
            "does not serve x/y",
        ),
    ],
)
def test_cloudflare_settings_that_cannot_work_fail_at_start_up(
    overrides: dict[str, Any], message: str
) -> None:
    settings = Settings(_env_file=None, embedding_provider="cloudflare", **overrides)  # type: ignore[call-arg]
    with pytest.raises(embeddings.EmbeddingConfigError, match=message):
        embeddings.embedder_from(settings)


def test_the_model_id_is_the_one_the_eval_results_were_measured_with() -> None:
    """ADR-030: fastembed must load the same model sentence-transformers did (same vectors)."""
    assert Settings(_env_file=None).embedding_model == "BAAI/bge-small-en-v1.5"  # type: ignore[call-arg]


def test_the_model_loads_lazily_and_once() -> None:
    loads: list[str] = []
    fake = FakeModel()

    def factory(name: str) -> FakeModel:
        loads.append(name)
        return fake

    emb = BgeEmbedder("bge", dimension=DIM, model_factory=factory)
    assert loads == []
    run(emb.embed_documents(["a"]))
    run(emb.embed_documents(["b"]))
    assert loads == ["bge"]


def test_order_is_preserved_when_some_texts_are_cached() -> None:
    emb, model = embedder()
    first = run(emb.embed_documents(["alpha", "gamma"]))
    mixed = run(emb.embed_documents(["gamma", "beta", "alpha"]))
    assert mixed[0] == first[1]
    assert mixed[2] == first[0]
    assert model.batches[-1] == ["beta"]  # only the unseen text reached the model


def test_identical_text_is_cached() -> None:
    emb, model = embedder()
    run(emb.embed_documents(["same text"]))
    run(emb.embed_documents(["same text"]))
    assert len(model.batches) == 1
    assert (emb.cache_hits, emb.cache_misses) == (1, 1)


def test_duplicates_inside_one_request_are_encoded_once() -> None:
    emb, model = embedder()
    vectors = run(emb.embed_documents(["dup", "dup", "other", "dup"]))
    assert model.batches == [["dup", "other"]]
    assert vectors[0] == vectors[1] == vectors[3]


def test_least_recently_used_text_is_evicted() -> None:
    emb, model = embedder(cache_size=2)
    run(emb.embed_documents(["a"]))
    run(emb.embed_documents(["b"]))
    run(emb.embed_documents(["a"]))  # a is now the most recent
    run(emb.embed_documents(["c"]))  # evicts b
    calls_before = len(model.batches)
    run(emb.embed_documents(["a"]))
    assert len(model.batches) == calls_before  # still cached
    run(emb.embed_documents(["b"]))
    assert len(model.batches) == calls_before + 1  # was evicted


def test_a_cache_hit_survives_another_call_evicting_it_while_this_one_encodes() -> None:
    """Call A finds ``x`` cached, waits for the encoder, and meanwhile call B fills the small
    cache and evicts ``x``. A used to read ``x`` back from the cache and fail with KeyError."""

    class SlowForY(FakeModel):
        def embed(self, texts: list[str], **kwargs: Any) -> list[list[float]]:
            if "y" in texts:
                time.sleep(0.2)  # A's batch finishes after B has stored its own
            return super().embed(texts, **kwargs)

    emb, _ = embedder(SlowForY(), cache_size=2)
    run(emb.embed_documents(["x"]))  # the cache now holds x

    async def both() -> tuple[list[list[float]], list[list[float]]]:
        first = asyncio.create_task(emb.embed_documents(["x", "y"]))
        await asyncio.sleep(0.05)  # A has read its hit and is inside the encoder
        second = await emb.embed_documents(["p", "q"])  # B stores p and q and evicts x
        return await first, second

    first, second = run(both())
    assert len(first) == 2 and len(second) == 2
    assert first[0][0] == float(len("x"))  # x came back with its own vector


def test_a_request_bigger_than_the_cache_still_returns_every_vector() -> None:
    emb, _ = embedder(cache_size=2)
    texts = [f"t{n}" for n in range(10)]
    assert len(run(emb.embed_documents(texts))) == 10


def test_the_model_runs_one_call_at_a_time() -> None:
    """Parallel ONNX runs each hold their own working memory (ADR-030), so calls queue."""
    running = peak = 0
    guard = threading.Lock()

    class Counting(FakeModel):
        def embed(self, texts: list[str], **kwargs: Any) -> list[list[float]]:
            nonlocal running, peak
            with guard:
                running += 1
                peak = max(peak, running)
            time.sleep(0.05)
            with guard:
                running -= 1
            return super().embed(texts, **kwargs)

    emb, _ = embedder(Counting())

    async def many() -> None:
        await asyncio.gather(*(emb.embed_documents([f"page {n}"]) for n in range(6)))

    run(many())
    assert peak == 1


def test_the_cache_stores_packed_doubles_and_gives_back_the_same_values() -> None:
    emb, _ = embedder()
    [fresh] = run(emb.embed_documents(["abcde"]))
    [cached] = run(emb.embed_documents(["abcde"]))
    assert cached == fresh and type(cached) is list
    assert all(type(v).__name__ == "array" for v in emb._cache.values())


def test_returned_vectors_are_copies() -> None:
    emb, _ = embedder()
    [vector] = run(emb.embed_documents(["x"]))
    vector[0] = 999.0
    [again] = run(emb.embed_documents(["x"]))
    assert again[0] != 999.0


def test_queries_get_the_bge_instruction_prefix() -> None:
    emb, model = embedder()
    run(emb.embed_query("cookie brokers contact"))
    assert model.batches == [[BGE_QUERY_PREFIX + "cookie brokers contact"]]


def test_a_query_and_a_document_with_the_same_words_are_cached_separately() -> None:
    emb, model = embedder()
    run(emb.embed_documents(["cookie brokers"]))
    run(emb.embed_query("cookie brokers"))
    assert len(model.batches) == 2


def test_a_model_with_the_wrong_dimension_is_rejected() -> None:
    emb, _ = embedder(FakeModel(dimension=3), dimension=5)
    with pytest.raises(ValueError, match="expected 5"):
        run(emb.embed_documents(["x"]))


def test_empty_input_embeds_nothing() -> None:
    emb, model = embedder()
    assert run(emb.embed_documents([])) == []
    assert model.batches == []


# --- the hashing fake used by the store tests ----------------------------------------


def test_hashing_embedder_is_normalised_deterministic_and_topical() -> None:
    fake = HashingEmbedder()
    [a, b, c] = run(
        fake.embed_documents(["cookie broker california", "california cookie", "tires"])
    )
    assert fake.dimension == 384 and len(a) == 384
    assert math.isclose(sum(x * x for x in a), 1.0)
    assert a == run(fake.embed_query("cookie broker california"))
    dot = lambda u, v: sum(x * y for x, y in zip(u, v, strict=True))  # noqa: E731
    assert dot(a, b) > dot(a, c)


def test_hashing_embedder_handles_empty_text() -> None:
    [vector] = run(HashingEmbedder().embed_documents([""]))
    assert math.isclose(sum(x * x for x in vector), 1.0)


# --- the real model (downloads BAAI/bge-small-en-v1.5 on first use) -------------------


@pytest.mark.live
def test_real_bge_small_returns_384_dimensional_normalised_vectors() -> None:
    emb = BgeEmbedder("BAAI/bge-small-en-v1.5")
    docs = run(
        emb.embed_documents(
            ["Contact our sales team at sales@acme-foods.com", "Tires and wheel alignment"]
        )
    )
    query = run(emb.embed_query("how do I email the company"))
    assert len(docs[0]) == emb.dimension == 384
    assert math.isclose(sum(x * x for x in docs[0]), 1.0, rel_tol=1e-3)
    similarity = [sum(q * d for q, d in zip(query, doc, strict=True)) for doc in docs]
    assert similarity[0] > similarity[1]


@pytest.mark.live
def test_the_lean_onnx_session_gives_fastembeds_own_vectors() -> None:
    """``load_fastembed`` opens the session itself (ADR-030); a fastembed upgrade that changes
    its internals must fail here, not shift the vectors behind the eval results."""
    from fastembed import TextEmbedding

    texts = ["Contact our broker team in California. " * 80, BGE_QUERY_PREFIX + "slotting fee"]
    default = list(TextEmbedding("BAAI/bge-small-en-v1.5").embed(texts))
    lean = list(embeddings.load_fastembed("BAAI/bge-small-en-v1.5", threads=1).embed(texts))
    for a, b in zip(default, lean, strict=True):
        cosine = float(sum(a * b) / math.sqrt(float(sum(a * a)) * float(sum(b * b))))
        assert cosine > 0.99999
