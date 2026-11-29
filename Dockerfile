# CPG Partner Agents: one image for the API (/api) and the Gradio UI (/ui).
#
#   docker build -t cpg-partner-agents .
#   docker run -p 7860:7860 --env-file .env cpg-partner-agents      # then open /ui, GET /api/health
#
# The embedding model (fastembed / ONNX, no torch: ADR-030), the tiktoken encoding and the
# knowledge base are baked in at build time, so a cold start downloads nothing. The container
# runs as a non-root user. It listens on $PORT (Render sets it; 7860 otherwise). Defaults are
# safe: OUTREACH_MODE=outbox, VOICE_PROVIDER=mock; a public host sets DEMO_MODE=true (HLD §13).

# --- build stage: resolve the locked dependencies ----------------------------------------------
FROM python:3.12-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# Install from uv.lock, not from pyproject: the same versions as in development. The dev group
# and the project itself are not installed (PYTHONPATH points at src/ below).
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-hashes --no-emit-project -o /tmp/requirements.txt \
    && uv venv /opt/venv \
    && VIRTUAL_ENV=/opt/venv uv pip install -r /tmp/requirements.txt

# --- runtime stage ----------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

RUN useradd --create-home --uid 1000 app
COPY --from=build /opt/venv /opt/venv
# MALLOC_ARENA_MAX: fewer glibc arenas, less fragmentation on a 512 MB host.
ENV PATH="/opt/venv/bin:$PATH" \
    VIRTUAL_ENV=/opt/venv \
    PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    FASTEMBED_CACHE_PATH=/opt/models/fastembed \
    TIKTOKEN_CACHE_DIR=/opt/models/tiktoken \
    QDRANT_LOCAL_PATH=/app/.qdrant \
    GRADIO_ANALYTICS_ENABLED=False \
    MALLOC_ARENA_MAX=2 \
    PORT=7860
WORKDIR /app

# Code and data. The eval package, tests and docs stay out of the image (.dockerignore).
COPY src ./src
COPY data ./data

# Bake the models and the knowledge base (local Qdrant, used when QDRANT_URL is empty) as the
# app user. The embedding model id is read from the settings, so a changed EMBEDDING_MODEL is
# baked too.
RUN mkdir -p /opt/models /app/.qdrant && chown -R app:app /opt/models /app
USER app
RUN python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')" \
    && python -c "from partner_agents.config import Settings; \
from partner_agents.retrieval.embeddings import load_fastembed; \
load_fastembed(Settings(_env_file=None).embedding_model)" \
    && python -m partner_agents.kb.ingest

EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os, urllib.request as u; u.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/health', timeout=4)"

# --proxy-headers: behind a host's HTTPS proxy, links and redirects keep https.
CMD ["sh", "-c", "exec uvicorn partner_agents.api.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
