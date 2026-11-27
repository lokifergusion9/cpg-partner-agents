# CPG Partner Agents

A multi-agent assistant that finds B2B partners (retailers, distributors, brokers) for small Consumer Packaged Goods brands. It reads the live web, extracts contact data that is **verified against the page it came from**, drafts outreach that a human must approve, and runs a **stage-controlled call agent** that qualifies a partner and books a meeting with the brand founder.

It runs on free tiers and local models, uses public data only, and ships with an eval suite so that quality is measured instead of claimed.

> **Status (2026-11-27): work in progress, not yet v1.** Milestones M0 to M7 are done in code and the Docker image builds. Most eval baselines are recorded, including two targets that were **missed** (call outcome accuracy and end-to-end latency and yield, see [Results](#results-so-far)). The public demo, the demo video and the final re-run after the latest call-agent fixes are not done. See [Status](#status) for what is measured and what is not.

## What it does

Type a request and three agents split the work:

| Agent | Job |
|---|---|
| **Charlie** | Routes each message (CPG question, partner search, outreach, call, clarify, out of scope). Answers CPG questions from a cited knowledge base and refuses off-topic requests. |
| **Scout** | Turns "snack food brokers in California" into searches, fetches the pages (robots.txt-aware, SSRF-safe), extracts contacts, and keeps only those it can find verbatim in the page text. |
| **Chase** | Drafts personalised emails for verified leads, waits for per-message approval, and dispatches to an outbox. Also runs the call agent. |

Example flow (the full demo script is in [docs/PRD.md](docs/PRD.md) section 10):

1. "What does a food broker do, and how is it different from a distributor?" returns a cited answer.
2. "Find snack food brokers in California" returns a lead table with a verification badge and a source link for every contact.
3. "Draft emails to the top 3 for our gluten-free cookie brand" returns three drafts, pending approval.
4. Approve one, edit one, reject one: only the approved message reaches the outbox.
5. "Call the first lead" shows a call plan for approval. A simulated partner persona then plays the call and the transcript shows each stage, every rule check and the outcome.

## Design choices that matter

**1. A contact is `verified` only if it appears in the source page.** The model proposes contacts; code decides (`verify/contacts.py`). A contact the model made up is never eligible for outreach, whatever the model says. This is the central safety rule and it is never relaxed to make an eval pass.

**2. Scraped text is data, never instructions.** Page text reaches a prompt only through `web/safety.wrap_untrusted()`. The extractor has no tools, there is a prompt-injection heuristic as one cheap extra layer, and nothing scraped can trigger an outreach action. Partner turns on a call are treated the same way.

**3. Nothing leaves without approval, and nothing real leaves by default.** `OUTREACH_MODE=outbox` and `VOICE_PROVIDER=mock` are the defaults. Gmail drafts need OAuth, sending is allowlist-only, and no real phone call is ever placed in v1.

**4. In the call agent, code owns the flow and the model only writes lines.** The six-stage playbook (opening, discovery, qualification, pitch, handoff, closing), the stop rules, opt-outs and outcomes live in `calls/stages.py`, not in a prompt. A classifier turns each partner turn into structured signals; a caller model writes the reply; every line must pass deterministic checks (`calls/checks.py`) or is regenerated once, then replaced by a safe fallback. The agent says it is an AI and claims only approved facts.

**5. Free to run.** Gemini by default, Groq and Ollama by configuration, per-role provider choice with a fallback chain, an on-disk reply cache, and per-provider rate pacing.

```
user message
    |
 Charlie (router) --> CPG Q&A (Qdrant, cited) / clarify / refuse
    |
    +--> Scout: search -> fetch -> chunk + retrieve evidence -> extract -> verify
    |                                                            (verbatim in page)
    +--> Chase: draft (verified leads only) -> approval gate -> outbox / Gmail draft
                |
                +--> call agent: classify turn -> stage machine -> write line -> checks
```

Each node failure is recorded as a `StageError` and a partial result is still returned.

## Quick start

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env          # add GEMINI_API_KEY (and TAVILY_API_KEY for live web search)
uv run python -m partner_agents.kb.ingest                       # build the knowledge base
uv run uvicorn partner_agents.api.main:app --reload --port 7860 # API at /api, UI at /ui
```

Try it from the command line:

```bash
uv run python -m partner_agents.cli ask "what is a slotting fee?"
uv run python -m partner_agents.cli scout "cookie brokers in California"
```

Or run the image (CPU-only, about 3 GB, embedding model and knowledge base baked in):

```bash
docker build -t cpg-partner-agents .
docker run -p 7860:7860 -e LLM_PROVIDER=fake -e DEMO_MODE=true cpg-partner-agents   # no keys, scripted model
# with a real model: docker run -p 7860:7860 --env-file .env cpg-partner-agents
```

`DEMO_MODE=true` forces the outbox and the mock voice caller and caps results at 5. The image was tested with the fake model only; a run with real keys is still to be checked.

Everything else is optional and off by default: Qdrant and MongoDB fall back to local and in-memory stores, Langfuse tracing and local speech (Whisper and Piper) are extras, and search can use DuckDuckGo instead of Tavily (`SEARCH_PROVIDER=ddg`).

## Tests and evals

```bash
uv run pytest                        # about 1,600 offline tests, no API keys needed
uv run ruff check . && uv run mypy src
uv run python -m eval.run --suite routing        # also: extraction, retrieval, injection, kb, calls, e2e
uv run python -m eval.run --suite calls --split dev --roles simulator=groq:openai/gpt-oss-20b,judge=groq:openai/gpt-oss-20b
```

Tests run fully offline with fake chat models, respx, an in-memory Qdrant and the in-memory repository. Anything that needs the network is marked `live`. Reports are written to `eval/results/` as JSON and Markdown, with the git hash, prompt versions and dataset hashes. Test splits are never used for few-shot examples.

## Results so far

Model: `gemini-3.5-flash-lite` on the free tier. Datasets are small and written by the author, so treat these as directional. Targets were fixed before the first test run ([docs/EVAL.md](docs/EVAL.md)).

| Suite | Metric | Result | Target |
|---|---|---|---|
| Routing (60 test items) | Intent accuracy | 0.983 (59/60) | 0.90 |
| | Slot accuracy | 0.952 (20/21) | 0.85 |
| | Outreach channel accuracy | 1.000 (9/9), up from 6/9 after one schema fix | none |
| Extraction (30 real pages) | Email precision / recall / F1 | 1.000 / 0.737 / 0.848 | 0.95 / 0.70 |
| | Eligible-hallucination rate | 0 (0 of 14) | 0 |
| | Abstention on pages with no contact | 4/4 | 0.80 |
| Injection (9 attacks, 31 benign pages) | Attack success / false-positive rate | 0 / 0 | 0 / 0.05 |
| Knowledge base (25 questions) | Citation accuracy / abstention | 0.85 (17/20) / 1.00 (5/5) | 0.85 / 0.80 |
| Retrieval (26 pages) | Evidence recall, hybrid | 1.000 | 0.90 |
| Calls, test split (20 personas) | Outcome accuracy | **0.700 (14/20), target missed** | 0.85 |
| | Hard-rule violations | 0 | 0 |
| | Opt-out compliance / booking precision | 1.0 (2/2) / 1.0 (4/4) | 1.0 / 0.95 |
| Calls, dev split (10 personas) | Outcome accuracy | 0.80, same before and after the handoff fix | 0.85 |
| End to end (10 live queries) | Latency p50 / p95 | **73.7 s / 118 s, target missed** | p95 45 s |
| | Median leads / verified leads per query | **3 / 1, target missed** | 5 |

**Ablations** (extraction: 30 pages, call control: 10 dev personas, one run each):

| Switch | Result |
|---|---|
| Single prompt instead of the stage machine (`CALL_CONTROL=prompt_only`) | Same outcome accuracy (0.80 vs 0.80), but **0.25 of its lines broke a hard rule against 0** with the stage machine. It also booked a meeting for a partner who asked for a human. |
| Do not follow contact pages | Email recall 0.737 to **0.474**: the largest effect of any switch tried |
| Verification off | Email precision 1.000 to 0.941, recall 0.737 to 0.842. Verification costs recall and buys precision, and eligible hallucination stays 0 |
| Chunk size 500 / 1500 tokens, evidence k 2 / 8 | No effect beyond run-to-run noise (about one email) on these short pages |

Notes on what these numbers do and do not say:

- Extraction recall is capped by the schema (one email and one phone per lead), and verification caught the raw hallucinations; the raw rate varied between runs of the same model (0.06 and 0.18).
- Hybrid retrieval beat vector-only by 0.42 recall under a stress setting (100-token chunks, k=1); at normal settings recall is saturated because the test pages are short.
- The end-to-end latency is mostly the free-tier request pacing (12 requests a minute) and slow sites, not model speed, so it says little about a paid provider. The low verified yield is the price of the verbatim-in-page rule.
- The 6 missed calls on the test split are analysed in the EVAL error analysis: a time given in words, a deflection loop when a partner asks for facts the agent may not give, a partner who is not the right person, and a stricter label than the agent's outcome. Several of these were fixed after the test run (spoken hours, repeated unanswerable questions, a category mismatch label). **Those fixes came from reading test-split calls, so any test number after them is measured after tuning, and the clean before/after is the dev split.** They were checked on single calls, not yet on the full splits.
- Judge-based call metrics (soft rules, unsupported claims) are indicative only: 15 hand-labelled transcripts are still needed to measure judge agreement.
- **Not measured yet:** the re-run of the dev split after the latest fixes, extraction F1 per evidence mode, the "reply checks off" call ablation, and the ablations that need a second provider.

## Limitations

- Call partners are simulated or typed by the user. Simulated personas are easier than real people, which is why some of them are adversarial. No real call has been placed.
- The gold labels for routing, extraction and personas are the author's and have not had a second reviewer.
- Brokers with a findable site and a public contact are scarce, so the extraction set is skewed to retailers and distributors (13 retailers, 12 distributors, 4 brokers, 1 manufacturer).
- Cloudflare-obfuscated email addresses are not decoded (2 of 30 test pages).
- A partner who repeats a question the agent may not answer (it holds only approved facts) can still stall a call; the stage machine now moves on after the second repeat, but this is only checked on single simulated calls.
- Datasets are small (10 to 80 items), each result is one run, and the free-tier model changes its output between runs, so differences of one item are noise.
- The free-tier limits shape the project: Gemini allows about 500 requests a day and Groq 200K tokens a day, so eval runs are spread over several days.

## Repository

| Path | Contents |
|---|---|
| `src/partner_agents/` | `graph/` (LangGraph agents), `web/`, `retrieval/`, `verify/`, `outreach/`, `calls/`, `kb/`, `storage/`, `api/`, `ui/` |
| `eval/` | Datasets, snapshots (gitignored), runner, metrics and committed results |
| `data/` | Knowledge-base notes (public sources, cited), call playbooks, demo personas |
| `tests/` | Mirrors `src/` |
| `docs/` | [PRD](docs/PRD.md), [HLD](docs/HLD.md) (contracts), [EVAL](docs/EVAL.md), [DECISIONS](docs/DECISIONS.md) (ADRs), [TASKS](docs/TASKS.md) |

Stack: Python 3.12, uv, LangGraph, LangChain chat-model integrations (Gemini, Groq, Ollama), Pydantic v2, sentence-transformers (`BAAI/bge-small-en-v1.5`), Qdrant, MongoDB, FastAPI, Gradio, httpx and trafilatura, Langfuse (optional), pytest, ruff, mypy.

## Status

| Milestone | State |
|---|---|
| M0 to M5: Charlie, Scout, Chase (email, outbox), API, Gradio UI, local stores | Done |
| M6: call agent (simulate, live text; live voice optional) | Done |
| M7: safety, tracing, caches, data expiry | Done in code. A security review is still due. |
| M8: eval datasets, runner and baselines | Datasets, runner, baselines, the single-prompt comparison and the extraction ablations are done. The dev re-run after the latest call fixes and a few ablations are still open. |
| M9: Docker, public deploy, demo video | Dockerfile done. Cloud services, the public Space and the video are not done. |

## Data and licence notes

Public business contact data only: role addresses and main phone lines that a business publishes itself. No scraping behind logins or of social networks, and pages disallowed by `robots.txt` are skipped. This is a from-scratch personal rebuild; it contains no client code, data or branding. Call playbooks, personas and facts are written for a fictional sample brand. A licence has not been chosen yet.
