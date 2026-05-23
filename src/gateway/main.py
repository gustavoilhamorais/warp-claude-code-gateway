from fastapi import FastAPI

from gateway.config import Settings
from gateway.logging import setup_logging

settings = Settings()
setup_logging(level=settings.log_level)

app = FastAPI(title="warp-claude-code-gateway", version="0.1.0")


@app.get("/")
async def root() -> dict[str, str]:
    return {"status": "ok"}


def run() -> None:
    import uvicorn

    uvicorn.run(
        "gateway.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )
