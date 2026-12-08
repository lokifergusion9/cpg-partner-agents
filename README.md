<div align="center">

# 🍪 CPG Partner Agents

### AI agents that find a food brand its first retail partners, without making anything up.

**Search the web for partners → verify every contact against its source page → draft outreach a human approves → qualify the partner on a call.**

[![CI](https://github.com/lokifergusion9/cpg-partner-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/lokifergusion9/cpg-partner-agents/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-multi--agent-1C3C3C)
![Tests](https://img.shields.io/badge/offline%20tests-1%2C600%2B-2ea44f)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

<a href="https://youtu.be/04sACBm7dv0">
  <img src="https://img.youtube.com/vi/04sACBm7dv0/maxresdefault.jpg" alt="Watch the 3-minute demo on YouTube" width="760">
</a>

**[🌐 Try it live](https://cpg-partner-agents.onrender.com)** · **[▶ Watch the 3-minute demo](https://youtu.be/04sACBm7dv0)** (captions only, no voice-over)

<sub>The live demo runs on a free server that sleeps when idle: the first visit can take about a minute to wake it.</sub>

</div>

---

## 🤔 The problem

Imagine you just started a small cookie brand. To get onto store shelves you need **partners**: a **retailer** sells to shoppers, a **distributor** stores and delivers your boxes, and a **food broker** pitches your brand to buyers for a commission.

Finding them today means hours of Googling, copying emails from websites, hoping they are still right, writing cold emails one by one, and making nervous phone calls.

**This project hands that work to three AI agents, and keeps you in charge of every message that leaves.**

## 👋 Meet the agents

| | Agent | What it does for you |
|:-:|---|---|
| 🧭 | **Charlie**, the router | Understands what you ask. Answers trade questions (*"what is a slotting fee?"*) with sources, asks back when you are vague, and politely refuses anything off-topic. |
| 🔎 | **Scout**, the researcher | Turns *"snack food brokers in California"* into a web search, reads each company's site and pulls out the contacts. **A contact is kept only if it is written on that page**, so an email the AI invents can never get through. |
| ✉️ | **Chase**, the outreach rep | Writes a personal email to each partner and **waits for your approve, edit or reject** on every one. It also runs a **call agent** that qualifies the partner and books a meeting with the brand's founder. |

## 🎬 See it in action

> Everything below is the real app with a real model, run on fictional websites (`.example` domains), so no real company appears. Demo mode is on: nothing is sent and nobody is dialled.

**1 · Ask a question: the answer comes with its sources**

<img src="docs/img/01-cited-answer.png" alt="A cited answer from the knowledge base" width="900">

**2 · Find partners: every contact is checked against the page it came from**

<img src="docs/img/03-leads.png" alt="Lead table: every email carries a verification badge, and the company whose page shows no email has none" width="900">

Five companies, four verified emails, and an **empty** email for the one whose site shows only a phone number. Nothing was guessed.

**3 · Draft outreach: nothing is sent until you decide**

<img src="docs/img/04-approvals.png" alt="Drafts waiting for approval" width="900">

<details>
<summary>After the decision: only the approved emails reach the outbox</summary>

<img src="docs/img/05-outbox.png" alt="Outbox and history" width="900">

</details>

**4 · Call the partner: a simulated partner answers, and every line shows its stage and its safety checks**

<img src="docs/img/06-call.png" alt="A simulated call: transcript with stage chips and check badges, the booked slot and the confirmation email" width="900">

## 🛡️ Why you can trust it: the model proposes, code decides

AI models guess. This project lets them guess only where a guess is harmless, and puts plain code in charge of everything that matters.

| Promise | How it is kept |
|---|---|
| ✅ **No invented contacts** | The model suggests contacts; code keeps only those found word for word on the source page (`verify/contacts.py`). |
| 🙋 **Nothing leaves without you** | Every email and call plan stops for human approval. By default emails go to a sandbox outbox and calls are simulated. |
| 🧱 **Websites can't hijack it** | Scraped text is treated as data, never as instructions. The extractor has no tools, so a page that says *"ignore your rules"* can't trigger anything. |
| 📞 **The call follows the rules** | The call's six stages, stop rules and opt-outs are code. The model only reads the partner's reply and writes one line, and every line passes rule checks before it is used. It always says it is an AI. |
| 💸 **Free to run** | Gemini's free tier by default, Groq or a local Ollama model by configuration. |

## 📊 Results at a glance

<div align="center">

| 🎯 97–98% | 🚫 0 | 🛡️ 0 / 9 | 📞 25% → 0 |
|:-:|:-:|:-:|:-:|
| of 60 requests routed to the right agent | invented emails reached outreach (30 real pages) | prompt-injection attacks succeeded | rule-breaking call lines: one big prompt vs. the code-run call agent |

</div>

Measured with Gemini 3.5 Flash Lite on small, hand-made test sets, one run per number. **Missed targets are shown too**, see the full table.

<details>
<summary><b>Full results, including the targets it missed</b></summary>

For the call suite the simulated partner and the judge run on Groq `openai/gpt-oss-20b`. Targets were fixed before the first test run. Treat the numbers as directional. Every number links back to a committed report in [`eval/results/`](eval/results/) and to [docs/EVAL.md](docs/EVAL.md).

| Suite | Metric | Result | Target |
|---|---|---|---|
| Routing · 60 test queries | Intent accuracy | **0.983** (59/60, 20 Nov); a re-run on 7 Dec gave 0.967 (58/60) | ≥ 0.90 |
| | Slot accuracy | **0.952** (20/21, 20 Nov); 1.000 (21/21) on 7 Dec | ≥ 0.85 |
| Extraction · 30 real pages | Email precision / recall / F1 | **1.000 / 0.842 / 0.914** (30 Nov; 0.737 before several contacts per lead) | ≥ 0.95 / ≥ 0.70 |
| | Hallucinated emails that became eligible | **0** (of 16 eligible, 30 Nov) | 0 |
| Prompt injection · 9 attacks, 31 clean pages | Attack success / false positives | **0 / 0** | 0 / ≤ 0.05 |
| Knowledge base · 25 questions | Citation accuracy / abstention | **0.85 / 1.00** | ≥ 0.85 / ≥ 0.80 |
| Retrieval · 26 pages | Evidence recall (hybrid) | **1.000** | ≥ 0.90 |
| Calls · 10 dev personas | Outcome accuracy | **0.80** (8/10) on 29 Nov; 0.90 (9/10) on 28 Nov. One call is 0.1, so this is noise, not a trend | ≥ 0.85 |
| | Hard-rule violations in sent lines | **0** | 0 |
| Calls · 20 test personas | Outcome accuracy | 0.65 (13/20, 8 Dec, after tuning on seen test calls) ❌; 0.70 (14/20, 26 Nov, before those fixes) ❌ | ≥ 0.85 |
| | Hard-rule violations in sent lines (test, 8 Dec) | **0**; 0 questions in the 20 lines spoken after a call ended | 0 |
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

**How to read these numbers:**

- **Missed targets are kept as missed.** The end-to-end latency is mostly free-tier pacing (12 requests a minute) and slow sites; the low verified yield is the price of the verbatim-in-page rule.
- **Calls, dev vs test.** The test split (0.70) was measured on 26 Nov, before the latest call-agent fixes. Several of those fixes came from reading test-split calls, so a later test number would be "after tuning on seen calls". That re-run exists (8 Dec: 0.65 on 20 calls, 0 hard-rule violations, `eval/results/2026-12-08_calls_*`), and it is not a gain over 0.70; the clean before/after is the dev split (0.80 → 0.90, one call out of ten, with the fixes bundled).
- **Judge-based numbers are not reported.** Soft call rules (empathy, summaries) are graded by an LLM judge, and the judge is not validated yet: only 10 of the planned 15 transcripts are hand-labelled. Its prompt was fixed for a found failure mode (failing rules a call never reached), but the soft-rule rates stay out of this README until the judge agrees with independent labels. A second model's labels (Gemini, 8 Dec) agree with the 10 human labels at 0.68 against the judge's 0.73, and on the rule "answer the question the partner actually asked" (U-ANS-1) at only 0.40, so the soft rules are noisy even between models; this is model-against-human evidence, not a validation, and no human labelled the other 10 transcripts (see EVAL §8).
- **Extraction recall went 0.737 → 0.842 when a lead could carry several contacts** (one run, 30 pages, precision stayed 1.000; EVAL §8). Phone precision fell to 0.939 because two verified phones are not in the hand labels. Pages behind Cloudflare email obfuscation are not decoded.

</details>

## 🚀 Try it yourself

You need Python 3.12, [uv](https://docs.astral.sh/uv/) and a free [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/lokifergusion9/cpg-partner-agents.git && cd cpg-partner-agents
uv sync
cp .env.example .env        # set GEMINI_API_KEY; TAVILY_API_KEY for live web search (or SEARCH_PROVIDER=ddg)
uv run python -m partner_agents.kb.ingest                         # load the CPG knowledge base
DEMO_MODE=true uv run uvicorn partner_agents.api.main:app --port 7860
```

Open <http://localhost:7860/ui> and type *"Find snack food brokers in California"*. `DEMO_MODE=true` keeps everything safe: emails go to the outbox, calls are simulated and searches return at most five results. The REST API is at `/api` (docs at `/api/docs`).

> **Live demo:** <https://cpg-partner-agents.onrender.com>, the same container on Render's free plan with MongoDB Atlas and Qdrant Cloud ([docs/DEPLOY.md](docs/DEPLOY.md)). Demo mode is on, so nothing is sent and nobody is dialled. Visitors share a daily model budget, and once it is used up the app says so until midnight UTC. To fit in 512 MB, the hosted demo embeds with the same model on Cloudflare Workers AI (ADR-031), so page text and queries go to Cloudflare.

Deploying this for a brand of your own? [docs/CUSTOMER_GUIDE.md](docs/CUSTOMER_GUIDE.md) covers accounts, onboarding a brand, what a search costs, where data goes and what to do when it breaks.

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

## ⚙️ Under the hood

<details>
<summary><b>The main graph</b>: how a message travels through the agents</summary>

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

</details>

<details>
<summary><b>The call agent</b>: code runs the call, the model only reads and writes</summary>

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

</details>

<details>
<summary><b>The design rules</b>, in engineering terms</summary>

1. **A contact is verified only if it is in the source page.** The model proposes; `verify/contacts.py` decides, after undoing `[at]`/`(dot)` obfuscation and parsing phone numbers to E.164. An invented contact is never eligible for outreach, and this rule is never relaxed to make an eval pass.
2. **Scraped text is data, never instructions.** Page text and a partner's words on a call reach a prompt only through `web/safety.wrap_untrusted()`. The extractor has no tools, a prompt-injection heuristic adds one cheap layer, and nothing scraped can trigger an action.
3. **Nothing leaves without approval, and nothing real leaves by default.** `OUTREACH_MODE=outbox` and `VOICE_PROVIDER=mock` are the defaults, Gmail sending is allowlist-only, a per-user daily cap and a recipient dedupe run before any model call, and no real phone call is placed.
4. **The call agent says it is an AI and claims only approved facts.** If no approved fact answers a question, it says the founder will answer it in the meeting.
5. **Free to run.** Gemini by default, Groq and Ollama by configuration, a provider per role with a fallback chain, an on-disk reply cache and per-provider rate pacing.

The reasoning behind each choice is in 29 short ADRs in [docs/DECISIONS.md](docs/DECISIONS.md).

</details>

**Built with:** Python 3.12 · LangGraph · LangChain (Gemini, Groq, Ollama) · Pydantic v2 · fastembed / ONNX Runtime (`bge-small-en-v1.5`; Cloudflare Workers AI on the hosted demo) · Qdrant · MongoDB · FastAPI · Gradio · httpx + trafilatura · Langfuse (optional) · pytest · ruff · mypy · uv · Docker · Render

## 🧪 Tests and evals

```bash
uv run pytest                                   # 1,600+ tests, fully offline, no keys
uv run ruff check . && uv run mypy src          # lint and strict types, also run in CI
uv run python -m eval.run --suite routing       # also: extraction, retrieval, injection, kb, calls, e2e
uv run python -m eval.gate                      # the small live eval a pull request must pass
```

**The eval gate.** A pull request that touches prompts, graphs, the call agent or the model layer runs a small live eval (routing, prompt injection, three call personas; about 80 free-tier model calls) in GitHub Actions and fails if a metric falls below its floor in [`eval/thresholds.toml`](eval/thresholds.toml). Fork pull requests never get the key. It has been shown to work on GitHub: a throwaway pull request that breaks the router prompt on purpose failed the check on the routing floors, and a clean one passed every floor. Details: [docs/EVAL.md §6](docs/EVAL.md).

Tests use fake chat models, `respx`, an in-memory Qdrant and an in-memory repository; anything that needs the network is marked `live`. Every eval report records the git hash, prompt versions and dataset hashes, and test splits are never used as few-shot examples.

## ⚠️ Honest limitations

- **The call partners are simulated** (or typed by you). Simulated personas are easier than real people, which is why some of them are adversarial. No real call has been placed.
- **Small, single-author datasets** (10 to 80 items per suite), no second reviewer, one run per number. With a free-tier model that changes between runs, a difference of one item is noise.
- **The extraction set is skewed** toward retailers and distributors (brokers with a public contact are scarce): 13 retailers, 12 distributors, 4 brokers, 1 manufacturer.
- **Free tiers shape the project**: about 500 Gemini requests and 200K Groq tokens a day, so a full eval pass spans several days.
- **The judge of the soft call rules is not validated.** Ten of the 20 labelled transcripts have human labels; the other ten have only model labels. No soft-rule rate is quoted for that reason (see "Judge-based numbers" above and EVAL §8).
- **The customer guide was tested only by an AI assistant.** `docs/CUSTOMER_GUIDE.md` was followed on a fresh clone with a fake model, not by someone who had never seen the repo.
- **The hosted demo sleeps.** On Render's free plan the first visit after an idle spell took 68 seconds on 8 Dec; a visit a few minutes later took about a second. There is no uptime monitor yet.
- **The call agent's test accuracy is 0.65** on 20 simulated calls, below the 0.85 target, with 0 hard-rule violations. One simulated persona (a partner who should ask to stop being called) never asked, which pulls the opt-out figure to 0.5.

## 📁 Repository

| Path | Contents |
|---|---|
| [`src/partner_agents/`](src/partner_agents/) | `graph/` (the agents), `calls/` (stage machine, checks, scheduler), `web/`, `retrieval/`, `verify/`, `outreach/`, `kb/`, `storage/`, `api/`, `ui/` |
| [`eval/`](eval/) | datasets, runner, metrics and every committed result |
| [`data/`](data/) | knowledge-base notes (cited public sources), the call playbook, demo personas |
| [`docs/`](docs/) | [PRD](docs/PRD.md) · [HLD](docs/HLD.md) (contracts) · [EVAL](docs/EVAL.md) · [DECISIONS](docs/DECISIONS.md) (ADRs) · [TASKS](docs/TASKS.md) |

## 📜 Data and licence

Public business contact data only: role addresses and main phone lines that a business publishes itself. No pages behind a login, no social networks, and pages disallowed by `robots.txt` are skipped. This is a from-scratch personal project with no client code or data; the playbook, personas and facts belong to a fictional sample brand.

[MIT](LICENSE) © 2026 Lokesh Kumar
