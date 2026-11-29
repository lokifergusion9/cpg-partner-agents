<div align="center">

# CPG Partner Agents

**Find B2B partners for a small food brand, verify every contact against its source page,<br>draft outreach a human approves, and qualify the partner on a stage-controlled call.**

[![CI](https://github.com/lokifergusion9/cpg-partner-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/lokifergusion9/cpg-partner-agents/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-multi--agent-1C3C3C)
![Tests](https://img.shields.io/badge/offline%20tests-1%2C600%2B-2ea44f)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**[▶ Watch the 3-minute demo](https://youtu.be/04sACBm7dv0)** (captions, no voice-over)

<img src="docs/img/03-leads.png" alt="Lead table: every email carries a verification badge, and the company whose page shows no email has none" width="900">

</div>

---

Small Consumer Packaged Goods (CPG) brands grow through retailers, distributors and food brokers, and finding the right ones is slow, manual work. This project does it with three LangGraph agents, and it is built around one idea: **the model proposes, code decides.** A contact counts as verified only if it appears verbatim on the page it was scraped from. Nothing is sent without a human's approval. On a call, the stage order, stop rules and opt-outs are code; the model only reads the partner's turn and writes the next line, and every line passes deterministic checks before it is used.

It runs on free tiers and local models, uses public data only, and comes with an eval suite, so its quality is **measured, including the targets it missed**.

> **No hosted demo.** Hugging Face now requires a paid plan for Docker Spaces, so the app runs locally ([two commands](#quick-start)) or from the Docker image. The screenshots below are from the real app with a real model, run against a set of fictional websites. So is the [demo video](https://youtu.be/04sACBm7dv0): the PRD §10 script in 3 minutes, with the model's wait times sped up and marked.

## Contents

[What it does](#what-it-does) · [Demo](#demo) · [How it works](#how-it-works) · [Design rules](#design-rules) · [Results](#results) · [Quick start](#quick-start) · [Tests and evals](#tests-and-evals) · [Limitations](#limitations) · [Repository](#repository)

## What it does

| Agent | Job |
|---|---|
| **Charlie** | Routes every message (CPG question, partner search, outreach, call, clarify, out of scope), answers CPG questions from a cited knowledge base, and refuses off-topic requests. |
| **Scout** | Turns *"snack food brokers in California"* into a search, fetches the pages (robots.txt-aware, SSRF-safe), picks the evidence with hybrid retrieval, extracts contacts and **keeps only those found verbatim in the page**. |
| **Chase** | Drafts a personal email for each verified lead, waits for approval of each one, and delivers the approved ones to an outbox. It also runs the **call agent**: a six-stage playbook that qualifies the partner and books a meeting with the brand's founder. |

## Demo

The full walkthrough is the demo script in [docs/PRD.md §10](docs/PRD.md). Brand, partners, websites and email addresses in these screenshots are fictional (`.example` domains).

**1. Ask a CPG question: the answer cites its sources**

<img src="docs/img/01-cited-answer.png" alt="A cited answer from the knowledge base" width="900">

**2. Find partners: every contact is checked against the page it came from**

*"Find food brokers for wheat-free cookies in California"* gives the lead table at the top of this page: five companies, four verified emails, and an empty email for the one whose page shows only a phone number. Nothing was guessed.

**3. Draft outreach: nothing is sent until you approve, edit or reject each email**

<img src="docs/img/04-approvals.png" alt="Drafts waiting for approval" width="900">

<details>
<summary>After the decision: only the approved emails reach the outbox</summary>

<img src="docs/img/05-outbox.png" alt="Outbox and history" width="900">

</details>

**4. Call the lead: a simulated partner plays the call; every line shows its stage and its checks**

<img src="docs/img/06-call.png" alt="A simulated call: transcript with stage chips and check badges, the booked slot and the confirmation email" width="900">

## How it works

```mermaid
flowchart LR
    U([user message]) --> R{Charlie<br/>router}
    R -- CPG question --> KB[kb_answer<br/>cited, Qdrant]
    R -- unclear --> CL[ask_clarification]
    R -- off topic --> RF[refuse]
    R -- find partners --> G[rate_gate]
    G --> S1[search] --> S2[fetch] --> S3[index] --> S4[evidence] --> S5[extract] --> S6[verify] --> S7[report]
    R -- outreach --> SEL[chase_select]
    SEL -- email --> D[chase_draft<br/>policy first]
    SEL -- call --> CP[call_plan]
    D --> A{{approval_gate<br/>human}}
    CP --> A
    A --> X[chase_dispatch<br/>outbox / mock call]
```

Scout's chain runs per page with bounded concurrency; a failing page or node is recorded as a `StageError` and the run still returns what it has. The approval gate is a LangGraph `interrupt`: the run pauses, the UI or API shows the drafts, and the thread resumes with the human's decision.

**The call agent** is its own small graph. The flow is code; the models only classify and write:

```mermaid
flowchart LR
    P([partner turn]) --> C[call_classify<br/>model → TurnSignals]
    C --> M[call_advance<br/>stage machine, pure code]
    M --> W[call_reply<br/>model writes the line]
    W --> K{checks<br/>pure code}
    K -- pass --> O([agent line])
    K -- fail --> W2[regenerate once] --> K2{checks}
    K2 -- fail --> F[playbook fallback line] --> O
    K2 -- pass --> O
```

Stages: opening → discovery → qualification → pitch → handoff → closing. Opt-outs, wrong person, a request for a human, a territory or category mismatch and repeated unanswerable questions are all handled by the stage machine (`calls/stages.py`), not by the prompt. The checks (`calls/checks.py`) refuse numbers the brand never gave, banned phrases, overlong lines, two questions in one line, a missing AI disclosure or sign-off, personal data, and a line that does not fit the current stage.

## Design rules

1. **A contact is verified only if it is in the source page.** The model proposes; `verify/contacts.py` decides, after undoing `[at]`/`(dot)` obfuscation and parsing phone numbers to E.164. An invented contact is never eligible for outreach, and this rule is never relaxed to make an eval pass.
2. **Scraped text is data, never instructions.** Page text and a partner's words on a call reach a prompt only through `web/safety.wrap_untrusted()`. The extractor has no tools, a prompt-injection heuristic adds one cheap layer, and nothing scraped can trigger an action.
3. **Nothing leaves without approval, and nothing real leaves by default.** `OUTREACH_MODE=outbox` and `VOICE_PROVIDER=mock` are the defaults, Gmail sending is allowlist-only, a per-user daily cap and a recipient dedupe run before any model call, and no real phone call is placed.
4. **The call agent says it is an AI and claims only approved facts.** If no approved fact answers a question, it says the founder will answer it in the meeting.
5. **Free to run.** Gemini by default, Groq and Ollama by configuration, a provider per role with a fallback chain, an on-disk reply cache and per-provider rate pacing.

The reasoning behind each choice is in 29 short ADRs in [docs/DECISIONS.md](docs/DECISIONS.md).

## Results

Model `gemini-3.5-flash-lite` (free tier). For the call suite the simulated partner and the judge run on Groq `openai/gpt-oss-20b`. The datasets are small and written by the author, each number is one run, and targets were fixed before the first test run. Treat them as directional. Every number links back to a committed report in [`eval/results/`](eval/results/) and to [docs/EVAL.md](docs/EVAL.md).

| Suite | Metric | Result | Target |
|---|---|---|---|
| Routing · 60 test queries | Intent accuracy | **0.983** (59/60) | ≥ 0.90 |
| | Slot accuracy | **0.952** (20/21) | ≥ 0.85 |
| Extraction · 30 real pages | Email precision / recall / F1 | **1.000 / 0.737 / 0.848** | ≥ 0.95 / ≥ 0.70 |
| | Hallucinated emails that became eligible | **0** (of 14 eligible) | 0 |
| Prompt injection · 9 attacks, 31 clean pages | Attack success / false positives | **0 / 0** | 0 / ≤ 0.05 |
| Knowledge base · 25 questions | Citation accuracy / abstention | **0.85 / 1.00** | ≥ 0.85 / ≥ 0.80 |
| Retrieval · 26 pages | Evidence recall (hybrid) | **1.000** | ≥ 0.90 |
| Calls · 10 dev personas | Outcome accuracy | **0.90** (9/10) | ≥ 0.85 |
| | Hard-rule violations in sent lines | **0** | 0 |
| Calls · 20 test personas | Outcome accuracy | 0.70 (14/20) ❌ | ≥ 0.85 |
| End to end · 10 live queries | Latency p50 / p95 | 73.7 s / 118 s ❌ | p95 ≤ 45 s |
| | Median leads / verified leads per query | 3 / 1 ❌ | ≥ 5 |

**What the switches show** (ablations, one run each):

| Switch | Effect |
|---|---|
| **One free-form prompt instead of the stage machine** (`CALL_CONTROL=prompt_only`, 10 dev personas) | Same outcome accuracy (0.80 vs 0.80 on the same day), but **1 line in 4 broke a hard rule** (invented numbers, missing sign-off, two questions) against **0** with the stage machine, and it booked a meeting for a partner who asked for a human. Code-owned flow wins on rule compliance, not on outcomes. |
| Do not follow contact pages | Email recall 0.737 → **0.474**: the largest effect of any switch |
| Verification off | Email precision 1.000 → 0.941 (recall 0.737 → 0.842): verification trades recall for precision |
| Hybrid vs vector-only evidence, under pressure (100-token chunks, k = 1) | Recall 0.962 vs **0.538** |
| Chunk size 500 / 1500, evidence k 2 / 8 | No effect beyond run-to-run noise on these short pages |

<details>
<summary><b>How to read these numbers</b> (what they do and do not say)</summary>

- **Missed targets are kept as missed.** The end-to-end latency is mostly free-tier pacing (12 requests a minute) and slow sites; the low verified yield is the price of the verbatim-in-page rule.
- **Calls, dev vs test.** The test split (0.70) was measured on 26 Nov, before the latest call-agent fixes. Several of those fixes came from reading test-split calls, so a later test number would be "after tuning on seen calls"; the clean before/after is the dev split (0.80 → 0.90, one call out of ten, with the fixes bundled).
- **Judge-based numbers are not reported.** Soft call rules (empathy, summaries) are graded by an LLM judge, and the judge is not validated yet: only 10 of the planned 15 transcripts are hand-labelled. Its prompt was fixed for a found failure mode (failing rules a call never reached), but the soft-rule rates stay out of this README until the judge agrees with independent labels.
- **Extraction recall is capped by the schema** (one email and one phone per lead), and pages behind Cloudflare email obfuscation are not decoded.

</details>

## Quick start

Needs Python 3.12, [uv](https://docs.astral.sh/uv/) and a free [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/lokifergusion9/cpg-partner-agents.git && cd cpg-partner-agents
uv sync
cp .env.example .env        # set GEMINI_API_KEY; TAVILY_API_KEY for live web search (or SEARCH_PROVIDER=ddg)
uv run python -m partner_agents.kb.ingest                         # load the CPG knowledge base
DEMO_MODE=true uv run uvicorn partner_agents.api.main:app --port 7860
```

Open <http://localhost:7860/ui>. `DEMO_MODE=true` keeps everything safe: emails go to the outbox, calls are simulated and searches return at most five results. The REST API is at `/api` (docs at `/api/docs`).

<details>
<summary>Docker, command line and optional services</summary>

```bash
docker build -t cpg-partner-agents .                       # CPU only, about 3 GB, model and KB baked in
docker run -p 7860:7860 -e LLM_PROVIDER=fake -e DEMO_MODE=true cpg-partner-agents   # no keys needed
docker run -p 7860:7860 --env-file .env cpg-partner-agents                          # with your keys
```

```bash
uv run python -m partner_agents.cli ask "what is a slotting fee?"
uv run python -m partner_agents.cli scout "cookie brokers in California"
```

Everything else is optional and off by default. MongoDB (`MONGODB_URI`) and Qdrant Cloud (`QDRANT_URL`) replace the in-memory and local stores; with Qdrant Cloud, run the ingest command once against it. Groq or Ollama can serve any role (`LLM_ROLES`), Langfuse adds tracing (`uv sync --extra tracing`), and faster-whisper and Piper add a local voice mode. See [`.env.example`](.env.example).

</details>

## Tests and evals

```bash
uv run pytest                                   # 1,600+ tests, fully offline, no keys
uv run ruff check . && uv run mypy src          # lint and strict types, also run in CI
uv run python -m eval.run --suite routing       # also: extraction, retrieval, injection, kb, calls, e2e
```

Tests use fake chat models, `respx`, an in-memory Qdrant and an in-memory repository; anything that needs the network is marked `live`. Every eval report records the git hash, prompt versions and dataset hashes, and test splits are never used as few-shot examples.

## Limitations

- **The call partners are simulated** (or typed by you). Simulated personas are easier than real people, which is why some of them are adversarial. No real call has been placed.
- **Small, single-author datasets** (10 to 80 items per suite), no second reviewer, one run per number. With a free-tier model that changes between runs, a difference of one item is noise.
- **The extraction set is skewed** toward retailers and distributors (brokers with a public contact are scarce): 13 retailers, 12 distributors, 4 brokers, 1 manufacturer.
- **Free tiers shape the project**: about 500 Gemini requests and 200K Groq tokens a day, so a full eval pass spans several days.

## Repository

| Path | Contents |
|---|---|
| [`src/partner_agents/`](src/partner_agents/) | `graph/` (the agents), `calls/` (stage machine, checks, scheduler), `web/`, `retrieval/`, `verify/`, `outreach/`, `kb/`, `storage/`, `api/`, `ui/` |
| [`eval/`](eval/) | datasets, runner, metrics and every committed result |
| [`data/`](data/) | knowledge-base notes (cited public sources), the call playbook, demo personas |
| [`docs/`](docs/) | [PRD](docs/PRD.md) · [HLD](docs/HLD.md) (contracts) · [EVAL](docs/EVAL.md) · [DECISIONS](docs/DECISIONS.md) (ADRs) · [TASKS](docs/TASKS.md) |

**Stack:** Python 3.12 · uv · LangGraph · LangChain (Gemini, Groq, Ollama) · Pydantic v2 · sentence-transformers (`bge-small-en-v1.5`) · Qdrant · MongoDB · FastAPI · Gradio · httpx + trafilatura · Langfuse (optional) · pytest · ruff · mypy

## Data and licence

Public business contact data only: role addresses and main phone lines that a business publishes itself. No pages behind a login, no social networks, and pages disallowed by `robots.txt` are skipped. This is a from-scratch personal project with no client code or data; the playbook, personas and facts belong to a fictional sample brand.

[MIT](LICENSE) © 2026 Lokesh Kumar
