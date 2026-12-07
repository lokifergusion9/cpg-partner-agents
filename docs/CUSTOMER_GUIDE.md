# Customer guide: running CPG Partner Agents for a brand

For the engineer who will deploy this for a food or consumer-goods brand. You do not need to have read the repository. It covers what you need, how to get a demo running, how to put a new brand in, what it costs, where the data goes, what it will never do, and what to do when it breaks.

**What it is.** Three agents behind one chat and one REST API. *Scout* searches the live web for retailers, distributors and brokers and extracts their contacts; a contact counts as verified only if it appears in the page text. *Chase* drafts outreach emails that a person approves before anything is dispatched. Its *call agent* runs a six-stage phone-call playbook against a simulated partner and books a meeting with the founder. *Charlie* routes messages and answers CPG questions from a short knowledge base. Everything runs on free tiers; nothing sends a real email or places a real call unless you change settings that are off by default.

## 1. What you need

| For | Account | Free tier (as used here) | Needed? |
|---|---|---|---|
| Models | [Google AI Studio](https://aistudio.google.com/apikey) key (Gemini `gemini-3.5-flash-lite`) | 15 requests a minute, 500 a day (observed; check Google's page) | yes |
| Second model provider, fallback and the simulated partner | [Groq](https://console.groq.com/keys) (`openai/gpt-oss-20b`) | 30 requests a minute, 1,000 a day, 8,000 tokens a minute, 200,000 tokens a day (observed) | recommended |
| Live web search | [Tavily](https://tavily.com) | free signup; check its current monthly credits | for live search (or `SEARCH_PROVIDER=ddg`, no key) |
| Data stores for a hosted deployment | MongoDB Atlas M0, Qdrant Cloud free cluster | a free cluster each (check the sizes on their pricing pages) | only when hosted (locally both run in the process) |
| Embeddings on a 512 MB host | Cloudflare Workers AI | 10,000 neurons a day (about 5 million tokens for this model) | only on a small host |
| Hosting | Render free web service (or any Docker host) | 750 instance hours a month per workspace, spins down after 15 idle minutes | only to host |

Limits come from each vendor and change; the figures above are the ones the project measured or read when it was built (EVAL §6, [DEPLOY.md](DEPLOY.md), [RUNBOOK.md](RUNBOOK.md)).

## 2. Get a working local demo (about 10 minutes)

You need Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/lokifergusion9/cpg-partner-agents.git && cd cpg-partner-agents
uv sync
cp .env.example .env          # set GEMINI_API_KEY; TAVILY_API_KEY, or SEARCH_PROVIDER=ddg
uv run python -m partner_agents.kb.ingest            # load the knowledge base once
DEMO_MODE=true uv run uvicorn partner_agents.api.main:app --port 7860
```

On Windows PowerShell the last line is different (`cp` works as written, but a `NAME=value` prefix does not):

```powershell
$env:DEMO_MODE = "true"; uv run uvicorn partner_agents.api.main:app --port 7860
```

The first `uv sync` takes about a minute and a half and the first ingest downloads the embedding model (about 30 seconds here, then 70 seconds in all), so allow a few minutes before the app is up.

Open <http://localhost:7860/ui>, ask *"what is a slotting fee?"* (a cited answer) and then *"Find snack food brokers in California"* (a search, 10 to 120 seconds on the free tier). `uv run pytest` runs the 1,700+ offline tests with no keys. With `LLM_PROVIDER=fake` the app starts without any key, but every model reply is a stock one, so only the plumbing works.

To host it: build the Docker image (`docker build -t cpg-partner-agents .`) or follow [DEPLOY.md](DEPLOY.md) for Render, Atlas and Qdrant Cloud. Set `DEMO_MODE=true` on any public host.

## 3. Put a new brand in (a pack, not code)

Everything the agents say about a brand comes from one profile: name, product, sender, founder, regions, timezone, sign-off and a list of **approved facts**. The call agent may state a number only if an approved fact, the partner or the proposed meeting time gave it.

1. Copy `data/brands/ember_and_oak.toml` (a fictional sauce brand) to `data/brands/<your_brand>.toml` and edit it. List every figure you allow in `approved_numbers`.
2. Check it before anything runs:

   ```bash
   uv run python -m partner_agents.cli brand load data/brands/<your_brand>.toml --user acme --check
   ```

   It stops on errors (a fact containing a number you did not approve, fewer than two facts, a repeated fact id, an unknown timezone or playbook, a missing sender) and warns about thin packs (no regions, a qualification question no fact covers).
3. Load it: the same command without `--check`. It saves the profile for the user id. Set `MONGODB_URI` first, or the profile lives only in that process.
4. Use the same user id in the UI or API. The shipped packs are `hearthside_crumbs` (the demo brand) and `ember_and_oak`; both are invented.

The call playbook (`data/playbooks/partner_intro.toml`) is the same for every brand; a different call is a different playbook file, named in the pack or in `CALL_PLAYBOOK`.

## 4. What a run costs

Free tiers cost nothing. For sizing a paid deployment, `uv run python -m eval.cost` converts measured token counts with the price table in `src/partner_agents/config.py` (`PRICE_TABLE`; paid list prices read on 29 Nov 2026 from third-party trackers, so check the vendors). The reports hold tokens per model, not split into input and output, so a cost is a **range**: all tokens at the input price to all tokens at the output price. These prompts are mostly input, so expect the low end.

| | Tokens | Source | At paid prices (Gemini `gemini-3.5-flash-lite`: $0.30 in / $2.50 out per 1M) | For 100 |
|---|---|---|---|---|
| One partner search (10 results) | 20,227 (extractor 19,146 + router 1,081), mean of 10 live queries | `eval/results/2026-11-26_e2e_none.json` | $0.0061 to $0.0506 | **$0.61 to $5.06** |
| One simulated call (agent side: caller + classifier) | 14,087 (caller 8,556 + classifier 5,531), mean over 20 calls | `eval/results/2026-11-26_calls_gemini_judge-groq-openai-gpt-oss-20b_simulator-groq-openai-gpt-oss-20b.json` (`tokens_per_call`; the 28 Nov dev run gave 13,215) | $0.0042 to $0.0352 | **$0.42 to $3.52** |

`uv run python -m eval.cost` prints both rows from those files. A call's figure leaves out the simulated partner and the judge (the evaluation's cost, not the product's). Each partner turn costs one classifier and one caller request (more when a line is regenerated). The call numbers are for the simulated calls of the evaluation; a real partner talking longer would cost more.

**What the free tier carries.** The hosted demo allows 450 model calls a day for everyone together (`LLM_DAILY_LIMIT`); [DEPLOY.md](DEPLOY.md) puts a search at 10 to 20 calls and a simulated call at 40 to 90, so a few visitors can use the day's budget. Gemini's own 500 a day applies to the key.

**Speed.** A live search took p50 73.7 s and p95 118.2 s on the free tier (the 10-query run in the same file), against a goal of 45 s; the extraction step alone is paced by the 12-requests-a-minute setting that keeps the free key from answering 429. A paid key without that pacing would be faster; that was not measured.

**What you get for it** (EVAL §8, one run each, small sets, see the file for n, date and model): routing intent accuracy 0.983 on 60 queries; email precision 1.000 and recall 0.737 on 30 hand-labelled pages, with 0 unverified contacts reaching outreach; 0 of 9 planted injection attacks reached a lead; 0 hard-rule violations in the call agent's lines. The weak spots, also measured: a search median of 3 leads and 1 verified contact against a goal of 5, and call outcome accuracy 0.70 to 0.80 against 0.85 (the personas are simulated, so real partners are harder). Do not quote the soft-rule judge numbers: the judge is not validated against independent labels.

## 5. Limits you will meet

| Limit | Value | Where |
|---|---|---|
| Discovery runs per visitor and per IP | 5 an hour (`RATE_LIMIT_RUNS_PER_HOUR`) | HLD §7; the cap on keys is advisory, the daily budget is the hard stop (HLD §12) |
| Model calls a day (hosted demo) | 450 (`LLM_DAILY_LIMIT`), resets at midnight UTC and on restart | [RUNBOOK.md](RUNBOOK.md) |
| Results per search in demo mode | 5 | DEPLOY.md |
| Outreach drafts a day, per user | 20 (`OUTREACH_DAILY_CAP`), and the same recipient is not drafted twice in 30 days | HLD §6.9 |
| A free Render service | sleeps after 15 idle minutes, about a minute to wake; 750 hours a month per workspace | RUNBOOK.md |
| Free model quotas | table in section 1 | |

## 6. Where the data goes and how long it stays

| Data | Goes to | Kept |
|---|---|---|
| The question you type | the model provider (Gemini; Groq on a fallback or for the simulated partner) | not stored by this app beyond the run record |
| Search queries | Tavily (or DuckDuckGo) | Tavily's terms; the app caches results 24 hours |
| Text of public web pages (up to the evidence the extractor reads) | Gemini or Groq for extraction; **Cloudflare Workers AI** to embed it, **on the hosted demo only** (locally the embedding model runs in the process and nothing leaves) | pages and their chunks for `DATA_TTL_DAYS` (7); then deleted at startup (Qdrant) or by a TTL index (Atlas) |
| Leads, drafts, run records, brand profile | your MongoDB (Atlas) or the process memory | leads, drafts and profiles stay until you delete them; simulated calls and checkpoints expire after `DATA_TTL_DAYS` |
| Partner lines on a simulated call | Gemini (classifier, caller), Groq (simulator) | with the call record, as above |
| Traces | Langfuse, only if you set its keys | Langfuse's retention |

Contact values (emails, phones) are redacted from logs. Scraped pages and partner replies are treated as untrusted text: they can fill a field but cannot trigger an action. Public pages only; no client data is in the repository.

## 7. What it never does

- **Send an email without a person approving that draft.** The default mode writes to an outbox (a database record). Gmail drafts need your own OAuth setup; a real send needs `OUTREACH_MODE=gmail_send` and a recipient on `OUTREACH_ALLOWLIST`. `DEMO_MODE=true` overrides all of it back to the outbox (pinned by `tests/test_hosted_config.py`).
- **Place a real phone call.** Calls are simulated (a persona played by a model) or typed by you. The voice provider is a mock; a real provider is not built, and would still refuse a number off `VOICE_ALLOWLIST`.
- **Mark a contact verified unless it appears in the page text.**
- **Let the call agent state a fact you did not approve**, or hide that it is an AI: the opening line says so, and a check rejects a line that claims otherwise.

## 8. When it breaks

Start with `GET /api/health?deep=1` (open, no secrets). More incidents, with what was and was not reproduced, are in [RUNBOOK.md](RUNBOOK.md).

| Symptom | Likely cause | Fix |
|---|---|---|
| `/api/health?deep=1` is 503, `"mongo":"down"` | Atlas paused, wrong password, IP not allowed | check Atlas, then restart the service |
| `deep` says `"qdrant":"down"` | Qdrant Cloud cluster suspended or key changed | resume it; reload the knowledge base with `kb.ingest` |
| Every request answers 503 `store_unavailable` | a store above is down | same as the two rows above |
| 429 `daily_limit` | the daily model budget is spent | wait for midnight UTC, or raise `LLM_DAILY_LIMIT` |
| 429 `rate_limited` | more than 5 searches in an hour | wait `retry_after_s` |
| Replies are a "could not work out what you need" clarification and the run shows `model_error` | the Gemini key is wrong, out of quota, or Groq is the only provider and is out | check the key; set `LLM_FALLBACKS`; see the run's `providers` |
| A search returns few or no leads | the pages hide contacts (images, forms) or robots.txt blocked them | expected: the measured median is 3 leads and 1 verified; use a broader query |
| The first visit takes a minute | a free Render service was asleep | keep-warm monitor, see RUNBOOK.md |
| `brand load` says "not loaded" | the pack has an error | read the listed lines; each names a field or a fact |
| Calls end `incomplete` after many turns | the simulated partner never agreed (the stage machine stops at `CALL_MAX_TURNS`) | not a fault; read the transcript |
