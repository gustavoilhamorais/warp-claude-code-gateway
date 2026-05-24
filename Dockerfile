FROM python:3.12-slim

LABEL maintainer="warp-claude-code-gateway" \
      description="FastAPI gateway exposing Claude Code CLI as a streaming API"

RUN pip install --no-cache-dir uv

WORKDIR /app
COPY pyproject.toml uv.lock* ./
RUN uv sync --no-dev --frozen 2>/dev/null || uv sync --no-dev

COPY src/ src/
RUN uv sync --no-dev --frozen 2>/dev/null || uv sync --no-dev

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -f http://localhost:8000/healthz || exit 1

CMD ["uv", "run", "uvicorn", "gateway.main:app", "--host", "0.0.0.0", "--port", "8000"]
