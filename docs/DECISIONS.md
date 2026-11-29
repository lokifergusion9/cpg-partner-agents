# DECISIONS: Architecture Decision Records

Short records of *why* the system is built this way. Each ADR doubles as an interview answer ("Why X over Y?").

**Rules**
- Add an ADR **before** adding a dependency or reversing a choice. Never delete an ADR. Supersede it (`Status: Superseded by ADR-0xx`).
- Keep each one short: context, decision, alternatives, consequences.
- If an eval result motivates or revisits a decision, link it.

**Template**

```markdown
## ADR-0xx: <title>
- **Status:** Proposed | Accepted | Superseded by ADR-0yy · <date>
- **Context:** what problem / constraint forces a choice
- **Decision:** what we chose
- **Alternatives:** what else, and why not
- **Consequences:** trade-offs we accept; how we'd know it was wrong
```

---

## ADR-001: LangGraph for orchestration
- **Status:** Accepted · 2026-10-30
- **Context:** Three agents need routing, shared state, per-thread memory and a human-approval pause in the middle of a run. A client-facing product needs predictable control flow.
- **Decision:** LangGraph `StateGraph` with conditional edges from Charlie, a checkpointer for memory, and `interrupt()` for approval.
- **Alternatives:**
  - CrewAI / AutoGen favour autonomous agent-to-agent conversation, which is harder to make deterministic and to test.
  - Plain LangChain agents (a ReAct loop) leave tool selection to the model each step.
  - A hand-rolled state machine would mean rebuilding checkpointing and interrupt/resume.
- **Consequences:** The control flow is explicit and testable node by node, and the graph diagram in HLD §5 is the real system. We accept the framework dependency and its API churn (pin versions).

## ADR-002: Provider-agnostic LLM layer, Gemini by default
- **Status:** Accepted · 2026-10-30
- **Context:** The project must run free. Free tiers change, and local models (Ollama) are useful for development and comparison.
- **Decision:** All calls go through `llm.get_chat_model(role)` using LangChain chat-model integrations. The default provider is Gemini (free tier, good structured output). Groq and Ollama are selectable by env. Model ids are config, not code.
- **Alternatives:**
  - Calling one provider's SDK directly gives lock-in and makes the provider ablation (EVAL A6) impossible.
  - Hugging Face Inference was rejected because its free quota is small for this call volume. HF is used for hosting instead (ADR-010).
- **Consequences:** One place to change providers, plus a quality/latency comparison table. We accept the lowest-common-denominator structured-output behaviour, mitigated by validate + retry (ADR-008).
- **Note:** Free-tier input may be used by providers to improve their products. Only public data is used (PRD non-goals).
- **Packages (added 2026-11-01, T-07):** `langchain-core`, `langchain-google-genai`, `langchain-groq`, `langchain-ollama`. Each provider SDK is imported lazily inside `llm.py` only.

## ADR-003: Local embeddings (`BAAI/bge-small-en-v1.5`)
- **Status:** Accepted · 2026-10-30
- **Context:** Each discovery run embeds 50–200 chunks. API embeddings would consume free-tier quota and add network latency and a failure point.
- **Decision:** Run bge-small (384-d) locally through sentence-transformers, baked into the Docker image. Use the BGE query prefix for queries.
- **Alternatives:**
  - Gemini / OpenAI embeddings: better quality at the margin, but quota, latency and cost.
  - Larger local models (bge-base/large): slower on free CPU hosting.
- **Consequences:** No quota or cost for embeddings, deterministic, and it works offline. If evidence recall (EVAL §4.3) misses its target, try bge-base before switching to an API.

## ADR-004: Qdrant as the vector store
- **Status:** Accepted · 2026-10-30
- **Context:** We need per-run and per-URL filtering of chunks (ADR-007), a free hosted option, and a zero-setup local mode for tests.
- **Decision:** Qdrant. Local / `:memory:` mode in development and tests, Qdrant Cloud free cluster in production. Payload indexes on `run_id` and `url`.
- **Alternatives:**
  - Pinecone is managed-only, so there is no local mode for offline tests.
  - Chroma has weaker filtering and ops story for a hosted deployment.
  - pgvector would need Postgres alongside Mongo.
  - FAISS has no payload filtering or persistence service.
- **Consequences:** The same client code runs locally and in the cloud, and payload filtering is first-class. Choosing Qdrant means operating one more service (the free tier mitigates this).

## ADR-005: MongoDB for application data and checkpoints
- **Status:** Accepted · 2026-10-30
- **Context:** Leads, drafts, runs and conversation checkpoints are document-shaped and evolve quickly. Free hosting is needed.
- **Decision:** MongoDB Atlas M0 behind a `Repository` protocol, with an in-memory implementation for development and tests. The LangGraph MongoDB checkpointer is used for thread memory. TTL indexes handle data retention.
- **Alternatives:**
  - Postgres: a stronger relational model, but more migration overhead for a fast-changing schema.
  - Redis: not durable enough on free tiers.
  - SQLite: not available as a hosted free service for HF Spaces persistence.
- **Consequences:** Schemaless storage with Pydantic as the schema, and native TTL for privacy. If the checkpointer integration proves unstable, fall back to persisting messages through the repository (record it as a new ADR).

## ADR-006: Tavily as primary search, DuckDuckGo as fallback
- **Status:** Accepted · 2026-10-30
- **Context:** Scout needs live web results through an API, at no cost.
- **Decision:** Tavily (free monthly credits, built for agents) as the primary provider. DuckDuckGo (`ddgs`, unofficial) on error or empty results. Results are cached for 24 h.
- **Alternatives:**
  - SerpAPI: the free quota is small.
  - Google Custom Search: setup friction and quota.
  - Perplexity: an answer engine, not raw results; we want URLs to fetch and verify ourselves.
- **Consequences:** Two independent sources reduce outages. The DDG library is unofficial and may rate-limit or break, which is acceptable for a fallback. Check current free limits when setting up.
- **As built (T-10, 2026-11-01):** Tavily is called through its REST API with `httpx` (no SDK), so tests mock it with `respx` (dev dependency). `ddgs` 9.x uses its own `primp` HTTP client, not httpx, so the DDG provider takes an injectable search function and is tested with a fake rather than respx. Packages added: `httpx`, `ddgs`, `tldextract` (ADR-023), `respx` (dev).

## ADR-007: Per-page hybrid evidence selection
- **Status:** Accepted · 2026-10-30
- **Context:** Contact details often sit in footers or on contact pages, which semantic search ranks low. A global top-k across 10 pages lets one long page crowd out the others, and leads must be attributable to one source.
- **Decision:** For each page, select the vector top-k (filtered by `run_id` + `url`) plus up to 3 chunks with contact patterns, cap the total at 6, and order by position (HLD §6.6). Run one extraction call per page.
- **Alternatives:**
  - Global top-k: crowding, and weak attribution.
  - Whole page into the LLM: context and cost blow-up, and more hallucination.
  - Regex-only: misses company name and context.
- **Consequences:** Better recall and clean source attribution, at the cost of more LLM calls (bounded by `max_results`). Validated by ablation A1.

## ADR-008: Pydantic-structured output with validate-and-retry
- **Status:** Accepted · 2026-10-30
- **Context:** Free-text LLM output cannot safely drive automation (persisting leads, drafting outreach).
- **Decision:** `with_structured_output(PydanticModel)`, then validation. On failure, retry once with the validation error appended. A second failure becomes a `StageError` (the page is skipped, the run continues).
- **Alternatives:**
  - Regex parsing of free text: brittle.
  - JSON mode without schema validation: valid JSON with wrong shape.
  - Unlimited retries: they burn quota.
- **Consequences:** Typed objects everywhere downstream. The validation failure rate is visible in traces.

## ADR-009: Deterministic contact verification (no LLM judge)
- **Status:** Accepted · 2026-10-30
- **Context:** The worst failure is an invented email that Chase then contacts. An LLM checking another LLM has correlated errors.
- **Decision:** A contact is `verified` only if it is syntactically valid **and** literally present in the normalised (de-obfuscated) source text. Phones are matched by digit sequence. MX lookup is optional. Only verified emails are eligible for outreach.
- **Alternatives:**
  - An LLM self-check: not deterministic, and its errors correlate with the extractor's.
  - Trusting the extractor's "only from context" instruction: insufficient on its own.
- **Consequences:** Eligible-hallucination is 0 by construction, which the eval checks. Some legitimate contacts are rejected (for example ones rendered by JavaScript or shown only in images), which costs recall. This is a deliberate precision-over-recall trade.

## ADR-010: Single process (FastAPI + Gradio) on Hugging Face Spaces
- **Status:** Accepted · 2026-10-30
- **Context:** We need a free public demo and an API, without running a separate frontend.
- **Decision:** Mount Gradio on FastAPI (`/ui`, `/api`) in one Docker container on an HF Space (Docker SDK, port 7860), with one worker.
- **Alternatives:**
  - A separate frontend on Vercel + an API elsewhere: two deploys and CORS.
  - Render free: workable, but it sleeps and has a tighter build budget.
  - Azure: needs credits or a card.
- **Consequences:** One deploy and one URL. We accept cold starts on the free tier, a single-worker throughput limit (protected by rate limits), and external Qdrant/Mongo for persistence.
- **Addendum (2026-11-29): no hosted demo for v1.** Hugging Face now requires a paid plan for Docker (and Gradio) Spaces on the free `cpu-basic` hardware, and the free container hosts that need no card offer 512 MB, while the app needs about 0.7-0.8 GB with the embedding model loaded (measured locally). Options weighed: HF PRO (paid), Google Cloud Run or Oracle Always Free (a card), a laptop and a tunnel (temporary). **Decision:** v1 ships without a hosted demo: the README carries screenshots from the real app on a fictional web, a demo video, and a two-command local start; the single-container design is unchanged, so a paid or card-backed host can be added later without code changes. MongoDB Atlas M0 and Qdrant Cloud are set up and used by local runs.
- **Addendum 2 (2026-11-29): live demo on Render free.** ADR-030 removes torch, which brings the app under Render's free 512 MB. **Decision:** the same single container runs as one Render free web service (`render.yaml`), with MongoDB Atlas M0 and Qdrant Cloud as the stores, `DEMO_MODE=true`, and a daily model-request budget (`LLM_DAILY_LIMIT`, HLD §14) so that visitors cannot spend the whole free quota. Accepted: it sleeps after 15 idle minutes (about a minute to wake), and the budget is per process (a restart resets the count; the provider's own daily limit still applies).

## ADR-011: Token-based chunking at ~1000 tokens with 150 overlap
- **Status:** Accepted · 2026-10-30
- **Context:** Chunks must keep an entity and its contact details together while staying precise for retrieval.
- **Decision:** A recursive splitter (paragraph → sentence → word) sized with tiktoken `cl100k_base` as a provider-neutral proxy, `CHUNK_TOKENS=1000`, `CHUNK_OVERLAP=150`. It never splits inside a word.
- **Alternatives:**
  - Character-based: sizes drift relative to tokens.
  - The provider's exact tokenizer: no single provider in this stack.
  - Semantic chunking: more compute for unclear benefit on short business pages.
- **Consequences:** Sizes are approximate for Gemini, which is fine for the budget. Ablation A2 picks the final size.

## ADR-012: Human approval through a LangGraph interrupt; outbox by default
- **Status:** Accepted · 2026-10-30
- **Context:** Automated outreach carries legal (anti-spam, telemarketing), reputational and safety risk. Scraped content could try to trigger it.
- **Decision:** `approval_gate` calls `interrupt()`, and the run resumes only through the approve endpoint with explicit per-draft decisions. The default dispatch is `outbox` (nothing leaves). `gmail_draft` uses user OAuth with no stored password. `gmail_send` is limited to an allowlist. Demo mode forces the outbox.
- **Alternatives:**
  - Auto-send with a daily cap: unacceptable risk.
  - SendGrid: a third-party sender lowers trust and deliverability for B2B outreach.
  - SMTP with an app password: a stored credential.
- **Consequences:** It is slower than full automation by design. The approval record satisfies PRD G3.

## ADR-013: Voice calls mocked by default
- **Status:** Superseded by ADR-017 · 2026-10-31 (the mock-by-default and Vapi-allowlist decisions carry over; the "not core" context does not)
- **Context:** Real AI voice calls cost money after trial credits and carry consent and telemarketing obligations. They are not core to the portfolio story.
- **Decision:** A `VoiceCaller` protocol with `MockVoiceCaller` as the default. `VapiVoiceCaller` is a stretch task, limited to allowlisted, consenting numbers.
- **Alternatives:**
  - Real Vapi from the start: risk to the timeline and cost.
  - Twilio + our own speech-to-text/text-to-speech: far more work.
- **Consequences:** The interface is demonstrated without risk, and the real integration can be added later without touching the graph.

## ADR-014: Offline-reproducible evaluation (snapshots + LLM response cache)
- **Status:** Accepted · 2026-10-30
- **Context:** The live web changes and free-tier quotas are limited. Eval numbers must be reproducible and cheap to re-run.
- **Decision:** Snapshot the extraction pages (gitignored, sha256 committed) and serve them through respx. Cache LLM responses by `(provider, model, prompt_version, messages hash)`. Report live-web E2E separately with no accuracy claims.
- **Alternatives:**
  - Live-only eval: not reproducible.
  - Committing third-party HTML: copyright and privacy concerns.
- **Consequences:** Reruns are deterministic except for model nondeterminism at temp 0. Others cannot fully reproduce the eval without re-snapshotting, which is acknowledged in the README.

## ADR-015: Project tooling (uv, uv_build, pytest, ruff, mypy)
- **Status:** Accepted · 2026-10-31
- **Context:** T-01 needs a package manager, a build backend and the quality gates that CLAUDE.md requires before every commit (ruff, mypy, pytest).
- **Decision:** uv manages Python 3.12 and the lockfile (`uv.lock`, committed). `uv_build` is the build backend for the `src/` layout. Dev-only group: pytest, ruff (lint + format), mypy in `strict` mode. pytest deselects `live` tests by default (`-m "not live"`), so `uv run pytest` is always offline; `pytest -m live` overrides it. `ruff format` skips `*.md`, because ruff also formats code blocks inside Markdown and the HLD's schema listings are kept exactly as written. Test-only helpers (respx, pytest-asyncio) are added in the task that first needs them.
- **Alternatives:**
  - Poetry / pip-tools: slower, and uv is already the stated stack.
  - hatchling: works, but `uv_build` needs no extra config for a plain `src/` package.
  - black + isort + flake8: three tools where ruff is one.
  - mypy non-strict: lets untyped code in, against "full type hints" in CLAUDE.md.
- **Consequences:** One tool installs, locks and runs everything. Strict mypy means third-party libraries without stubs need explicit `ignore_missing_imports` overrides, added per library with a comment.

## ADR-016: pydantic-settings for configuration
- **Status:** Accepted · 2026-10-31
- **Context:** T-02 needs one typed place that reads env vars (CLAUDE.md: `config.py` is the only reader), with validation, secret masking and `.env` support.
- **Decision:** `pydantic` v2 and `pydantic-settings` (`BaseSettings`), which brings `python-dotenv` for `.env` files. Secrets are `SecretStr`. Comma-separated lists use `NoDecode` plus a splitting validator, so they are not parsed as JSON. Safety rules live in a model validator (`DEMO_MODE` override, `gmail_send` needs an allowlist). The pydantic mypy plugin is enabled. `get_settings()` caches one instance per process; tests build `Settings(_env_file=None)` and an autouse fixture strips settings variables from the environment.
- **Alternatives:**
  - `os.environ` + hand-written parsing: no validation or typing, easy to read env vars from anywhere.
  - dynaconf / environs: another config model next to the Pydantic models used everywhere else.
- **Consequences:** Invalid config fails at startup with a clear message instead of misbehaving at run time. Every new variable must be added to `Settings`, `.env.example` and HLD §10; `test_env_example_lists_every_setting` catches a missing `.env.example` entry.

## ADR-017: Stage-controlled call agent driven by a playbook file
- **Status:** Accepted · 2026-10-31 · supersedes ADR-013
- **Context:** A text email table is a weak demo, and "an LLM that follows a sales script" is the hard, hireable problem: a free-running prompt drifts, skips steps, invents numbers and ignores opt-outs. We want Chase to run a first partner-discovery call that books a meeting with the brand founder, while staying as controllable and measurable as the rest of the system.
- **Decision:**
  - The call is a **LangGraph sub-graph** (HLD §6.11). Each counterpart turn runs `classify → advance → reply → check`.
  - The **stage machine is code, not prompt.** Six stages (opening → discovery → qualification → pitch → handoff → closing) and every transition, stop rule, retry-once rule and outcome live in a pure function (`calls/stages.py`). The LLM only classifies the counterpart's turn into typed `TurnSignals` and writes the next line for the current stage.
  - Stage goals and **must / never rules live in a playbook file** (`data/playbooks/*.toml`, every rule has a stable id). Prompts are built from the playbook, and the checker reports violations by rule id.
  - Hard rules are checked **deterministically** after every reply (numbers only from approved facts, banned phrases, one question per turn, no echo of non-disclosed data). A violating reply is regenerated once, then replaced by a safe stage fallback line.
  - The playbook uses **TOML**, read with the standard-library `tomllib`. No new dependency.
  - `VOICE_PROVIDER=mock` (default) runs the call against a simulated counterpart or a human typing/speaking in the UI. `vapi` stays a stretch goal, limited to allowlisted, consenting numbers (as in ADR-013).
- **Alternatives:**
  - One big system prompt with the whole script: no guarantee of order or stop rules, and violations are not attributable.
  - An LLM picks the next stage itself: non-deterministic and hard to test.
  - YAML playbook: friendlier syntax, but needs PyYAML. TOML is in the standard library and expressive enough for lists of rules.
  - Real telephony from the start: cost and consent risk (ADR-013).
- **Consequences:** Every call is reproducible stage by stage, the transition logic gets table-driven tests, and "rule-following rate" becomes a measured number (EVAL §4.7). The engine is domain-agnostic: a new playbook file is a new kind of call. We accept a slower, more scripted conversation than a free-form agent.

## ADR-018: Free-tier token strategy (remote Ollama, per-role providers, fallback chain, response cache)
- **Status:** Accepted · 2026-10-31
- **Context:** Free tiers hit their daily limits during development, and the persona simulator plus the call eval multiply the call volume. A friend's GPU machine running Ollama is reachable over Tailscale.
- **Decision:**
  - **Per-role provider override.** `LLM_PROVIDER` stays the default; `LLM_PROVIDER_<ROLE>` overrides it for one role (for example `simulator` and `judge` on Ollama, `extractor` on Gemini).
  - **Fallback chain.** `LLM_FALLBACKS` (for example `groq,gemini`) wraps each role's model with LangChain `with_fallbacks()`, tried on 429 / quota / connection errors after the retry budget.
  - **Dev response cache.** `LLM_CACHE_DIR` (default empty = off) caches responses on disk keyed by `(provider, model, prompt_version, sha256(messages), temperature)`; the eval cache (ADR-014) uses the same code.
  - **Remote Ollama** through `OLLAMA_BASE_URL` on the Tailscale IP. Ollama is never exposed to the public internet (it has no auth). Timeout `OLLAMA_TIMEOUT_S` (60 s).
  - Unit tests stay on fake models; daily development uses the cache and Ollama; Gemini/Groq are used for extraction quality, the final eval run and the public demo.
- **As built (T-53, 2026-11-01):** the per-role override is the single variable `LLM_ROLES` (`role=provider:model`, split on the first `:`), not `LLM_PROVIDER_<ROLE>`. The fallback is a predicate-gated walk of the chain inside `invoke_structured`, not `with_fallbacks()`: that helper filters by exception class only, so it could not tell a 429 from other API errors and would also skip the retry budget. Behaviour is as decided above.
- **Alternatives:**
  - One paid provider: violates PRD G6.
  - A routing proxy such as LiteLLM: another service and dependency for what `with_fallbacks()` already does.
  - Local Ollama on the dev laptop: CPU-only (no discrete GPU), too slow for 7B+ models.
- **Consequences:** Daily limits stop blocking work. Results now depend on which provider answered, so every `RunRecord` and eval report records the provider and model that actually served each role. The friend's machine can be offline, so nothing may require it.

## ADR-019: The call agent always discloses that it is an AI
- **Status:** Accepted · 2026-10-31
- **Context:** Many sales-call scripts tell the caller not to reveal it is an AI unless asked. Several jurisdictions require or are moving toward AI-call disclosure, and hiding it undermines trust in a portfolio project about safe agents.
- **Decision:** The opening line states that the caller is an AI assistant calling on behalf of the brand, and any "are you a bot?" is answered truthfully. Both are playbook rules (`U-AI-1`, `U-AI-2`) checked by the call eval.
- **Alternatives:** Disclose only when asked: legally and ethically weaker, and gains little in a demo.
- **Consequences:** Some simulated counterparts may end the call earlier; that is reported, not tuned away.

## ADR-020: LLM judge for soft call rules, calibrated against human labels
- **Status:** Accepted · 2026-10-31
- **Context:** Some playbook rules can be checked in code (numbers, banned phrases, stage order, outcome); others cannot (empathy before resuming, not being pushy, answering the actual question).
- **Decision:** Deterministic checks are the primary gate. Soft rules are scored by an LLM judge (role `judge`, temp 0, a different model from the caller where possible) that returns per-rule pass/fail with a quoted turn. The judge is calibrated on 15 hand-labelled transcripts from the dev split, and its agreement with the human labels is reported next to every judged metric.
- **Alternatives:**
  - Human review of every transcript: does not scale to ablations.
  - Judge-only scoring: correlated errors with the caller, and no anchor.
- **Consequences:** Soft-rule numbers carry an explicit agreement figure. If agreement on the dev labels is < 0.8, those numbers are reported as indicative only.

## ADR-021: Local speech for the voice demo (faster-whisper + Piper)
- **Status:** Accepted · 2026-11-19 (T-61)
- **Context:** The call demo should work with a microphone in the browser, at zero cost, without a phone line.
- **Decision:** Speech-to-text with `faster-whisper` (MIT, `base` on CPU, `small` on the friend's GPU); text-to-speech with Piper (local, CPU). Gradio audio components handle the browser side. Audio is processed in memory and never stored by our code. Both packages are an **optional extra** (`uv sync --extra speech`), imported only when `SPEECH_ENABLED=true`, so the default install, the tests and the Space without speech do not carry them. Models are not downloaded until speech is switched on: Whisper from the Hugging Face cache on first use, and a Piper voice file named by `PIPER_VOICE`.
- **Alternatives:**
  - OpenAI Whisper API / ElevenLabs / Deepgram: paid after credits, and they add keys to manage.
  - Browser Web Speech API: free, but Chrome-only and not testable server-side.
  - `edge-tts`: free but unofficial and can break without notice.
- **Consequences:** Two new dependencies and a larger image (models baked at build time). Speech is slower on the free CPU Space; the demo says so. Piper's newer releases are GPL-3.0 and each voice has its own licence; the README lists the voice and its licence.
- **Limit:** Gradio's audio component keeps a short-lived playback copy of a reply in its own cache; `gr.Blocks(delete_cache=...)` removes it within minutes. Our code writes no audio file (tested), but this cache is Gradio's.

## ADR-022: email-validator for `EmailStr` and contact verification
- **Status:** Accepted · 2026-11-01
- **Context:** `BrandProfile.sender_email` is an `EmailStr` (HLD §4), and `verify/contacts.py` rejects malformed addresses with `invalid_format` (HLD §6.8). Both need a real RFC-aware syntax check, offline. Pydantic's `EmailStr` imports the `email-validator` package.
- **Decision:** Depend on `pydantic[email]` (which pulls `email-validator`). Syntax checks only (`check_deliverability=False`), so no DNS lookup unless `VERIFY_MX` is on.
- **Alternatives:**
  - A hand-written email regex: misses quoting, IDN and length rules.
  - `str` for `sender_email`: lets a typo through to the Gmail API at dispatch time.
- **Consequences:** One small pure-Python dependency, plus `dnspython` and `idna` as its transitive dependencies.

## ADR-031: The hosted demo embeds on Cloudflare Workers AI (same model)
- **Status:** Accepted · 2026-11-29
- **Context:** ADR-030 fits the image into 512 MB, but not the running app. Measured in the image under `docker run --memory 512m` with Atlas and Qdrant Cloud: 244 MB after start-up, 408 MB once the model has loaded (the ONNX session is ~160 MB inside the app), ~480 MB after one live discovery, and the second discovery is OOM-killed. Serialising the ONNX runs, batch 1, the arena and a compact cache each helped, but the model alone leaves too little room for page text and Python's heap, and the memory a discovery takes is not given back. Hugging Face's serverless inference is no longer free for free accounts (2025: no included credits).
- **Decision:** `EMBEDDING_PROVIDER=cloudflare` sends the texts to **Cloudflare Workers AI**, which serves the same `BAAI/bge-small-en-v1.5` (384-d) with `pooling: cls`, the pooling the model was trained with and the one fastembed uses. `CloudflareModel` sits behind fastembed's `embed` interface, so `BgeEmbedder` keeps its cache, query prefix, normalisation and lock; one request per batch of up to 100 texts, `httpx` with a timeout and `utils/retry`. Only the demo host sets it; `local` stays the default for development, tests and every eval. No new dependency (`httpx` is already one).
- **Free tier:** 10,000 neurons a day with no card; bge-small costs 1,841 neurons per million input tokens, so about 5 million tokens a day, against ~10-20 thousand per discovery. Over the allocation Workers AI answers 429, which the run records as an error.
- **Alternatives:**
  - A host with 1 GB or more (Google Cloud Run, Oracle, Azure): needs a card or a student verification.
  - Hugging Face Inference Providers: paid for free accounts.
  - Another embedding API (Jina, Voyage, Gemini): a different model, so the knowledge base and every retrieval number would need re-running.
  - A smaller or quantised local model: changes the vectors and saves too little.
- **Consequences:** The demo sends page chunks and queries to Cloudflare (public web text; the redaction of contacts in logs is unchanged; the README says so). Retrieval on the demo depends on a second network service. The Cloudflare vectors must agree with the local ones for the knowledge base in Qdrant Cloud (ingested locally) to be searchable: checked when the account exists, recorded below.

## ADR-030: fastembed (ONNX Runtime) instead of sentence-transformers for the embeddings
- **Status:** Accepted · 2026-11-29
- **Context:** The free container hosts that need no card (Render free) give 512 MB. With sentence-transformers the app needs about 0.7-0.8 GB, most of it torch (ADR-010 addendum), so there is no free live demo. The model itself (`BAAI/bge-small-en-v1.5`, ADR-003) is small; the framework around it is not.
- **Decision:** Run the same model through `fastembed`, which uses ONNX Runtime and no torch. `sentence-transformers` (and with it torch) is removed from the dependencies. The embedder keeps its interface, its LRU cache and the BGE query prefix, and still L2-normalises. New settings: `EMBEDDING_BATCH_SIZE` (default 32) and `EMBEDDING_THREADS` (default: ONNX's choice); the hosted demo uses batch 1 and one thread, because ONNX Runtime's memory grows with the batch (measured on Windows: 23 KB notes at batch 32 → 613 MB process, batch 8 → 331 MB, batch 2 → 246 MB; in the Linux image on 512-token texts, batch 4 → 373 MB peak, batch 1 → 283 MB, at the same speed on one thread). `load_fastembed` keeps fastembed's download, tokenizer, pooling and normalisation but opens the ONNX session itself with lean options (no prepacked weight copy, no memory arena or pattern cache, basic graph optimisation): about 50 MB less, same vectors (cosine 0.9999998 against fastembed's default session; a `live` test pins it, since this uses fastembed internals pinned by `uv.lock`). The embedding cache stores packed doubles (`array('d')`), about 12 MB when full instead of ~50 MB of float lists.
- **Evidence that nothing else changes:** on the 23 KB notes and a query, fastembed and sentence-transformers give cosine **0.999999** per vector (minimum and mean), also on texts far over the 512-token limit (both truncate the same way), and the same top note for the query. So the retrieval, extraction and kb results in EVAL §8 stand without a re-run; Qdrant collections built with the old embedder stay valid.
- **Alternatives:**
  - Keep sentence-transformers with CPU torch: about 0.7-0.8 GB, no free host.
  - An embedding API (Gemini): spends the same free quota the agents need, adds a network failure point, and changes the vectors, so every retrieval number would need a re-run (ADR-003).
  - A smaller model (all-MiniLM-L6-v2): saves little, changes the vectors.
- **Consequences:** No torch in the image (smaller, faster builds, faster CI). The model is downloaded once into `FASTEMBED_CACHE_PATH` (baked into the Docker image). The fastembed model id must stay the one sentence-transformers used; a test pins it.

## ADR-029: Langfuse for tracing, as an optional extra
- **Status:** Accepted · 2026-11-19 (T-33)
- **Context:** Runs need a trace with every node, the prompt versions and token counts, and the app must still run without any tracing account (HLD §13, free tier, offline tests).
- **Decision:** Use the Langfuse Python SDK's LangChain / LangGraph `CallbackHandler`, attached to the graph run only when both `LANGFUSE_*` keys are set. The `langfuse` package is an **optional extra** (`uv sync --extra tracing`) imported only then, so the default install and the tests do not carry it (same pattern as ADR-021). `observability`-side code talks to a small `Tracing` protocol (`tracing.py`), so tests use a fake and a tracing failure can never fail a run: every call is wrapped and falls back to "no trace". The trace URL is saved on the `RunRecord`. Nothing that is a contact value or an email body is added to trace metadata by us.
- **Alternatives:**
  - LangSmith: tied to the LangChain account and has a smaller free tier.
  - Our own span table in MongoDB: no UI, more code.
  - OpenTelemetry only: a collector to run, no LLM-specific views.
- **Consequences:** Langfuse sees the prompts and the model replies, which contain scraped page text and, for calls, partner words. The README says so, and the public Space has tracing off unless its owner sets the keys. A trace needs a network call to resolve its URL (done once per run, with a timeout, and skipped on failure).

## ADR-028: PyMongo's async client and the official LangGraph MongoDB saver
- **Status:** Accepted · 2026-11-12
- **Context:** T-27 needs a `MongoRepository` for the `Repository` protocol (HLD §8.1) and a durable checkpointer, so that a conversation that waits for approval survives a restart of the single-worker Space. Atlas M0 is the free tier we already chose (ADR-005).
- **Decision:** Use `pymongo` and its native asyncio client (`AsyncMongoClient`, `tz_aware=True`). For checkpoints use `langgraph-checkpoint-mongodb` (`MongoDBSaver`: a synchronous `MongoClient` with async `aput`/`aget_tuple`/`alist` methods in the installed 0.5.1), built with our allowlisted serializer and `ttl=DATA_TTL_DAYS` (`graph/build.checkpoint_serde()`). With no `MONGODB_URI` nothing changes: the in-memory repository and `InMemorySaver` stay the default, and the whole offline suite runs without either package being used.
- **Alternatives:**
  - `motor`: deprecated by MongoDB in favour of PyMongo's async client.
  - Our own `BaseCheckpointSaver`: about a dozen methods with subtle ordering and write-ahead rules; a bug there loses a paused approval.
  - Keep checkpoints in memory in production: a restart would drop every pending approval.
- **Consequences:** Two new dependencies. The saver package brings `langchain-mongodb`, `langchain`, `langchain-classic`, `sqlalchemy` and a few small packages along, so the image grows (T-42 should check the size). Mongo stores datetimes with millisecond precision; the repository returns timezone-aware values. The shared contract suite runs against `MongoRepository` offline on a small fake collection (logic) and with `-m live` against a real server (behaviour).

## ADR-027: google-auth-oauthlib for the Gmail OAuth flow, httpx for the Gmail API
- **Status:** Accepted · 2026-11-12
- **Context:** `gmail_draft` and `gmail_send` (HLD §6.9, T-25) need a user OAuth token for the `gmail.compose` scope, obtained once through the installed-app (loopback) flow and refreshed afterwards. The token file must live outside the repo. We only call two endpoints: `users.drafts.create` and `users.messages.send`.
- **Decision:** Add `google-auth-oauthlib` (the installed-app flow) and declare `google-auth` as a direct dependency (it is already installed through `langchain-google-genai`; `Credentials` handles the refresh). The two Gmail calls are plain `httpx` requests with a bearer token. Tests use a fake `GmailClient`; nothing in the offline suite touches Google.
- **Alternatives:**
  - `google-api-python-client`: large, synchronous, and loads a discovery document for two REST calls.
  - Our own OAuth loopback and PKCE code: more code to get wrong in the part that handles credentials.
  - Sending by SMTP with an app password: stores a long-lived password and bypasses the allowlist-by-API design.
- **Consequences:** One small new dependency (`requests-oauthlib` comes with it). The authorisation step runs once per machine (`cli gmail-auth`) and needs a browser. Without credentials the system stays in `outbox`, which is the default.

## ADR-026: phonenumbers for phone parsing and E.164
- **Status:** Accepted · 2026-11-04
- **Context:** Scout must tell `(310) 555-0100`, `310.555.0100` and `+1 310 555 0100` apart from "a number that is not on the page", and store phones as E.164 (HLD §6.8). Phone formats differ by country, so regexes do not scale.
- **Decision:** `phonenumbers` (the Python port of Google's libphonenumber) parses and formats. Verification itself stays deterministic and in our code: the national-number digits must appear in a phone-like run of the page text. A number is only checked for being a *possible* length, not a *valid* assigned number, so fictional `555-01xx` fixtures behave like real ones.
- **Alternatives:**
  - Our own regexes: wrong for non-US formats and for E.164 conversion.
  - Treat phones as opaque strings: no normalisation, so duplicates and format variants never match the page.
- **Consequences:** One pure-Python dependency (a large metadata file, no network). Region is guessed from the lead's location, else `DEFAULT_PHONE_REGION`.

## ADR-025 (addendum): packages for ADR-003 / ADR-004
- T-13 (2026-11-04) added `sentence-transformers` (which brings `torch`; the Docker image in T-42 must use the CPU wheel) and `qdrant-client`. The local store is `AsyncQdrantClient(path=...)`, tests use `":memory:"`.

## ADR-025: tiktoken as the chunk-size ruler
- **Status:** Accepted · 2026-11-04
- **Context:** Chunks are sized in tokens (ADR-011), but the embedding model, the extraction model and the provider all tokenise differently. We need one stable, fast ruler that does not depend on the provider in use.
- **Decision:** `tiktoken` with `cl100k_base`, used only to *count* tokens. The chunker takes the counter as a parameter, so unit tests inject a deterministic fake and stay offline: tiktoken downloads its vocabulary on first use (cached afterwards), so the real counter is exercised by a `live` test and baked into the Docker image (T-42).
- **Alternatives:**
  - Character counts: simple, but the same limit means very different token counts for prose and for URLs or numbers.
  - The embedding model's own tokenizer: ties chunking to one model and costs a model load for a pure function.
- **Consequences:** Counts are a proxy (bge and Gemini tokenise differently), so `CHUNK_TOKENS` is a size budget, not an exact model limit. The first real run needs network access or a pre-seeded cache (`TIKTOKEN_CACHE_DIR`).

## ADR-024: trafilatura and lxml for page text
- **Status:** Accepted · 2026-11-01
- **Context:** Scout needs readable text from arbitrary company sites (HLD §6.4). Main-content extraction is a hard problem on its own, but it throws away footers, which is where contact details live, so a second extraction path is needed.
- **Decision:** `trafilatura` for the main content (the CLAUDE.md stack choice) and `lxml` (already a dependency of both trafilatura and ddgs) for the footer / `<address>` / "contact" elements, `mailto:` / `tel:` targets and contact-page links. Robots rules use the standard-library `urllib.robotparser`. `lxml` ships no type stubs, so mypy has one `ignore_missing_imports` override for it (ADR-015).
- **Alternatives:**
  - BeautifulSoup + hand-written boilerplate removal: more code for worse main-content extraction.
  - `readability-lxml` / `newspaper3k`: less actively maintained, no better on footers.
  - `lxml-stubs`: another dependency to track for one module.
- **Consequences:** trafilatura is synchronous and CPU-bound, so it runs in a worker thread. Its heuristics can drop short pages; the fetcher falls back to the body text.

## ADR-023: tldextract for registrable-domain de-duplication
- **Status:** Accepted · 2026-11-01
- **Context:** Scout keeps one hit per company (HLD §6.3): `www.acme.com`, `shop.acme.com` and `shop.acme.co.uk` must collapse to `acme.com` / `acme.co.uk`. That needs the Public Suffix List; "take the last two labels" is wrong for `co.uk`, `com.au`, `co.in`.
- **Decision:** Use `tldextract`, configured with `suffix_list_urls=()` and no cache directory, so it reads the snapshot bundled in the package and never touches the network (tests stay offline, rule 4).
- **Alternatives:**
  - A hand-written list of multi-part suffixes: always incomplete, silently wrong for the ones missing.
  - `tldextract` with live PSL fetching: network access at first use, and a writable cache directory on the read-only Space.
- **Consequences:** The bundled list ages with the package version, so very new suffixes may be missed until the dependency is bumped. `requests-file`, `filelock` and `idna` come with it.
