# warp-claude-code-gateway

Python FastAPI gateway that exposes Claude Code CLI as a streaming API. No direct Anthropic API calls — all inference routes through the Claude Code CLI binary.

## Tech Stack

- **Runtime:** Python 3.12+
- **Package manager:** uv
- **Framework:** FastAPI + uvicorn
- **Type checker:** pyright (strict)
- **Linter:** ruff
- **Test runner:** pytest (`uv run pytest`)

## Commands

| Action | Command |
|--------|---------|
| Install dependencies | `uv sync` |
| Type check | `pyright src/` |
| Lint | `ruff check .` |
| Lint (fix) | `ruff check . --fix` |
| Run tests | `uv run pytest` |
| Run tests (verbose) | `uv run pytest -v` |
| Start dev server | `uv run uvicorn gateway.main:app --reload` |

All three quality gates must pass before merging: `ruff check .`, `pyright src/`, `uv run pytest`.

## Project Structure

```
src/gateway/
  domain/       # Session, Turn, StateMachine
  events/        # EventBus + event types
  transport/     # Transport ABC, NullTransport, PtyTransport, TmuxTransport, ChannelTransport
  persistence/   # MemoryStore, SQLiteStore
  routing/       # Prefix hash, canonicalization, matching
  compat/        # OpenAI-format request/response mappers
  engine/        # TurnEngine, continuation handling
  streaming/     # SSE, reconcile, disconnect handling
  tools/         # Permissions, intent, inbound/outbound tools, renderer
  api/           # Auth middleware, FastAPI routes
  ops/           # GC, analytics, health checks
  conformance/   # Test fixtures and conformance suites
tests/           # pytest tests
```

## Architecture Invariant

**No direct Anthropic API calls anywhere in the codebase.** All LLM inference is performed by invoking the Claude Code CLI as a subprocess. Do not introduce `anthropic` SDK calls, HTTP requests to `api.anthropic.com`, or any other direct API integration.

## Conventions

- All source lives under `src/gateway/`.
- Use `from gateway.xxx import ...` for intra-package imports.
- Pyright strict mode is enforced; every function must have complete type annotations.
- Ruff is the sole linter/formatter; do not add black, isort, or flake8.
- Tests mirror the source layout under `tests/`.
- Use async/await throughout; blocking I/O must run in a thread executor.
- SSE streaming uses `AsyncIterator[ServerSentEvent]`.
- Transport implementations must subclass the ABC in `transport/`.

## Testing

- Run with `uv run pytest`.
- Fixtures live in `src/gateway/conformance/`.
- Integration tests that spawn the CLI must be marked `@pytest.mark.integration` and skipped in CI unless the CLI binary is available.