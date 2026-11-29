# Deploy the live demo (Render + Atlas + Qdrant Cloud, all free)

The public demo is **one Render free web service** built from the `Dockerfile`, with **MongoDB Atlas M0** and **Qdrant Cloud** as its stores. Nothing here is needed to run the app locally: see the Quick start in the README.

## What runs where

| Piece | Where | Notes |
|---|---|---|
| API (`/api`) and UI (`/ui`) | Render, one container, one worker | free plan: 512 MB, sleeps after 15 idle minutes |
| Leads, drafts, runs, calls, checkpoints | MongoDB Atlas M0 | indexes and TTLs are created on start |
| Knowledge base and page chunks | Qdrant Cloud (AWS us-east-1) | the service runs in Render's `virginia` region, next to it |
| Models | Gemini free tier; the simulated partner and any 429 on Groq | `LLM_DAILY_LIMIT` caps the calls a day |
| Embeddings (`bge-small-en-v1.5`) | Cloudflare Workers AI, free plan | the same model as locally; the 512 MB plan has no room for it (ADR-031) |

The image has no torch (ADR-030), and the embedding model runs on Cloudflare (ADR-031), so the app fits the 512 MB plan; see HLD §14 for the memory budget.

## 1. The stores

1. **Atlas:** Network Access → allow `0.0.0.0/0`. Render's free plan has no fixed outbound IP, so an IP allowlist cannot work; the database password is what protects it. Copy the `mongodb+srv://` connection string.
2. **Qdrant Cloud:** copy the cluster URL and an API key. Load the knowledge base into it once, from your machine:

   ```bash
   QDRANT_URL=... QDRANT_API_KEY=... uv run python -m partner_agents.kb.ingest
   ```

3. **Cloudflare (embeddings):** a free account at [dash.cloudflare.com](https://dash.cloudflare.com/sign-up), no card. Copy the **Account ID** (Workers & Pages page) and create an **API token** with the *Workers AI* template (My Profile → API Tokens). The free plan allows 10,000 neurons a day, about 5 million tokens for this model.

## 2. Render

1. In Render: **New → Blueprint**, pick this GitHub repository. `render.yaml` defines the service.
2. Fill in the values marked `sync: false`:

   | Variable | Value |
   |---|---|
   | `GEMINI_API_KEY` | a free [Google AI Studio](https://aistudio.google.com/apikey) key with no billing linked |
   | `GROQ_API_KEY` | a free [Groq](https://console.groq.com/keys) key |
   | `TAVILY_API_KEY` | a free [Tavily](https://tavily.com) key (live web search) |
   | `QDRANT_URL`, `QDRANT_API_KEY` | from step 1 |
   | `MONGODB_URI` | from step 1 |
   | `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | from step 1 |

3. Deploy. The first build takes a few minutes. Open `https://<service>.onrender.com/api/health`: it reports `"qdrant": "remote"` and `"mongo": "configured"` when both stores are set (it reads the configuration only and makes no outbound call), then open `/ui` and ask a question.

Every push to `main` redeploys (`autoDeploy: true`).

## Limits to know

- **It sleeps after 15 idle minutes.** The next visit waits about a minute. Open it a few minutes before showing it, or keep it awake with a 5-minute uptime monitor on `/api/health` (Render's free plan gives 750 instance hours a month per workspace, enough for one always-on service; see [RUNBOOK.md](RUNBOOK.md)).
- **When something breaks,** start with `/api/health?deep=1` and [RUNBOOK.md](RUNBOOK.md).
- **Model budget.** `LLM_DAILY_LIMIT=450` model calls a day for everyone together; after that, visitors see a message pointing to the video and the local setup. A simulated call uses about 40-90 calls, a partner search about 10-20. The count resets at midnight UTC and on every restart; Gemini's own daily limit still applies, and Groq takes over when Gemini answers 429.
- **Discovery searches** are limited to 5 an hour per visitor and per IP (`RATE_LIMIT_RUNS_PER_HOUR`), at most 5 results each (`DEMO_MODE`).
- **Nothing is sent.** `DEMO_MODE=true` forces the outbox and the mock voice whatever else is set.
- Free-tier terms change: check the Render, Atlas, Qdrant, Gemini, Groq and Tavily pricing pages if something stops working.
