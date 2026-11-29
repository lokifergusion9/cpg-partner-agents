# Runbook: the live demo

For whoever looks after the public demo (Render free + Atlas M0 + Qdrant Cloud + Gemini/Groq + Cloudflare Workers AI; setup in [DEPLOY.md](DEPLOY.md)). One section per incident: what you see, why, what to do. **Reproduced** says how I made it happen on purpose and what I saw; **Not reproduced** says why not, and what backs the entry instead (a test or the code), so no row claims more than was done.

## First: look at the deep health check

```bash
curl -s "https://cpg-partner-agents.onrender.com/api/health?deep=1"
```

```json
{"status":"ok","llm":"gemini","qdrant":"remote","mongo":"configured","search":"tavily",
 "deep":{"mongo":"ok","qdrant":"ok","model_calls_today":37,"model_calls_limit":450,"budget":"ok"}}
```

It is open and carries no secret. `mongo` / `qdrant` are `ok` or `down` (3 s timeout each, no error text). A store that is `down` gives `status: degraded` and **HTTP 503**. `budget: spent` means `LLM_DAILY_LIMIT` model calls were made today (this process, UTC day); the app is still up, so it is 200. Plain `/api/health` makes no outbound call; it is what Render's health check and the uptime monitor use.

| `deep` shows | Go to |
|---|---|
| `mongo: down` | [Atlas unreachable](#atlas-unreachable) |
| `qdrant: down` | [Qdrant unreachable](#qdrant-unreachable) |
| `budget: spent` | [The daily budget is used up](#the-daily-budget-is-used-up) |
| all `ok` but answers fail | [Gemini 429](#gemini-429), [Cloudflare 429](#cloudflare-429), then the Render logs |

## Atlas unreachable

- **Saw (visitor):** every request that reads or writes data answers `503 {"error":{"code":"store_unavailable","message":"A data store is not reachable right now. Please try again in a minute.","retry_after_s":30}}`. No host name, no driver text.
- **Saw (you):** `/api/health` still 200; `/api/health?deep=1` is 503 with `"mongo":"down"`. Render log: `mongo checkpointer unavailable` and/or `mongo indexes not created` (error type only).
- **Why:** Atlas paused or down, the connection string or password changed, or the network access list lost `0.0.0.0/0` (Render's free plan has no fixed IP).
- **Do:** open Atlas: is the cluster running (M0 pauses after inactivity)? Is `0.0.0.0/0` in Network Access? Does the user and password in `MONGODB_URI` still work (Render → Environment)? Then **restart the service**. A restart is needed after a long outage: while Atlas was down at start the app runs with in-memory checkpoints, so a paused approval does not survive a restart until the next start with Atlas up, and the indexes are created at start.
- **Reproduced (29 Nov, local app, fake model):** `MONGODB_URI=mongodb://127.0.0.1:1/?serverSelectionTimeoutMS=1500`. **First attempt: the app did not start** (`Application startup failed`, `ServerSelectionTimeoutError` in `build_checkpointer`, then in `ensure_indexes`), which contradicted HLD §11. Fixed in code (T-69): the app now starts. After the fix: `/api/health` 200, `deep` shows `"mongo":"down"` with 503, and a chat request answers 503 `store_unavailable`. Pinned by `tests/api/test_startup_cleanup.py::test_an_unreachable_mongodb_does_not_stop_the_app_and_requests_get_a_503`. **Not reproduced on the live host** (it would take the real demo down for a while).

## Qdrant unreachable

- **Saw:** `deep` shows `"qdrant":"down"` with 503. A knowledge-base question or a partner search that needs retrieval fails: a Qdrant connection error is mapped to `503 store_unavailable` (same body as above). Questions that the router refuses or clarifies still answer. The startup cleanup of old chunks logs and carries on.
- **Why:** the Qdrant Cloud free cluster is suspended after a week without use, the URL or key changed, or the knowledge base collection was never loaded (then `cpg_kb` is empty and answers fall back to "I could not find that in my notes").
- **Do:** open Qdrant Cloud, resume the cluster, check `QDRANT_URL` and `QDRANT_API_KEY` in Render. Reload the knowledge base from your machine: `QDRANT_URL=... QDRANT_API_KEY=... uv run python -m partner_agents.kb.ingest` (idempotent). No restart needed.
- **Reproduced (29 Nov, local app, fake model):** `QDRANT_URL=http://127.0.0.1:1`. `deep` showed `"qdrant":"down"` with 503 and the app stayed up. The chat I sent was refused by the fake router before it reached retrieval, so **I did not see the visitor-facing 503 for a retrieval request end to end**; the mapping (`ResponseHandlingException` → 503) is in `api/errors.py` but has no test of its own yet.

## The daily budget is used up

- **Saw (visitor):** `429 {"error":{"code":"daily_limit","message":"The free demo has used today's model budget; it resets at midnight UTC. Watch the demo video, or run the app on your own machine with a free Gemini key (see the README)."}}` on a new chat or call. A turn that was already running stops with a `model_error` (`DailyLimitReached`) and a clarify reply.
- **Saw (you):** `deep` shows `"budget":"spent"`, `model_calls_today` equal to `model_calls_limit`.
- **Why:** `LLM_DAILY_LIMIT` (450) model calls were made since midnight UTC or since the last restart (the count lives in the process). A simulated call costs 40-90, a search 10-20, so a few visitors can spend it.
- **Do:** nothing, it resets at midnight UTC. To show the demo now, raise `LLM_DAILY_LIMIT` in Render (mind Gemini's own 500 a day) or restart the service (this resets the counter, **not** Gemini's quota).
- **Reproduced (29 Nov, local app, fake model):** `LLM_DAILY_LIMIT=1`. The first chat used the one call (its reply carried `DailyLimitReached`), the second answered 429 `daily_limit` with the message above.

## Gemini 429

- **Saw:** nothing, if Groq answers: `LLM_FALLBACKS=groq:openai/gpt-oss-20b` serves a 429 / quota / connection error. Only a validation error does not fall back. The run record shows which provider answered (Runs tab, `providers`). If Groq is also out of quota, the turn ends with a `model_error` and a clarify reply.
- **Why:** Gemini free tier: 15 requests a minute, 500 a day (shared with any eval run on the same key).
- **Do:** wait for the reset (about 13:30 IST); keep eval runs off the demo key during a showing.
- **Not reproduced live:** I cannot make Google answer 429 on demand, and a wrong key gives 400, not 429. Backed by `tests/test_llm_chain.py::test_a_429_that_outlasts_the_retries_is_served_by_the_fallback` and `::test_a_validation_error_does_not_trigger_the_fallback`.

## Cloudflare 429

- **Saw:** a partner search or a knowledge-base question is slow, then fails with a `StageError` in the run (embedding step). `utils/retry` retries a 429 with backoff and honours `Retry-After` first.
- **Why:** the Workers AI free plan allows 10,000 neurons a day (about 5 million tokens for this model); a very long run of searches can spend it.
- **Do:** wait for the daily reset (00:00 UTC). If it keeps happening, check the Cloudflare dashboard usage; the fallback is the local ONNX model, which needs more than the free plan's 512 MB, so there is none on the hosted demo.
- **Not reproduced live:** the daily neuron limit cannot be reached cheaply. Backed by `tests/retrieval/test_embeddings.py::test_cloudflare_is_retried_on_429_then_succeeds`.

## A bad deploy

- **Saw:** after a push to `main` (auto-deploy) the site shows errors, or the new deploy never goes live (Render keeps the previous instance when the new one fails its health check on `/api/health`).
- **Do:** Render → the service → **Events / Deploys** → pick the last good deploy → **Rollback**. Then, in git, fix or revert the commit on `main` (this repo's rule: nothing is pushed without asking, so revert locally and push when you decide). To stop automatic deploys while you fix it, turn `autoDeploy` off in the dashboard.
- **Not reproduced:** a rollback changes the live site; I did not do one. The steps follow Render's dashboard as I know it; check them the first time.

## Keeping the demo awake

Render's free web service **spins down after 15 idle minutes** and takes about a minute to wake. It also gets **750 free instance hours per workspace per calendar month** (checked on Render's pricing pages, 29 Nov 2026). One service running all month is about 720-744 hours, so a keep-warm monitor fits **only if this is the only free web service in the workspace**; a second free service would run the hours out and suspend until next month.

Set-up (needs your account; I did not do it):

1. Create a free UptimeRobot account (its free plan: 50 monitors, 5-minute checks; check its terms if you use it commercially).
2. Add an HTTP(s) monitor for `https://cpg-partner-agents.onrender.com/api/health`, every 5 minutes. Do **not** monitor `?deep=1` (it pings Atlas and Qdrant every time; and an outage would page you for a store, which is what you want, but it keeps Atlas awake too: your call).
3. After an idle hour, open the live URL: it should answer in seconds, not a minute. Record the time in the TASKS progress log.
