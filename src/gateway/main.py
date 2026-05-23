from fastapi import FastAPI

from gateway.api.routes.chat import router as chat_router
from gateway.api.routes.control_ext import router as control_ext_router
from gateway.api.routes.health import router as health_router
from gateway.api.routes.hooks import router as hooks_router
from gateway.api.routes.internal import router as internal_router
from gateway.api.routes.models import router as models_router
from gateway.config import Settings
from gateway.logging import setup_logging

settings = Settings()
setup_logging(level=settings.log_level)

app = FastAPI(title="warp-claude-code-gateway", version="0.1.0")
app.include_router(chat_router)
app.include_router(models_router)
app.include_router(health_router)
app.include_router(internal_router)
app.include_router(hooks_router)
app.include_router(control_ext_router)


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
