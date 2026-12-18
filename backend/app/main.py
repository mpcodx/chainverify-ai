"""ChainVerify AI FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import Base, get_engine
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.security.rate_limit import RateLimitMiddleware


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    configure_logging("DEBUG" if settings.debug else "INFO")
    if settings.app_env in {"development", "testing"}:
        # Ensure schema exists in dev/test; production uses Alembic migrations
        import app.models  # noqa: F401

        engine = get_engine()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ChainVerify AI API",
        description="Blockchain-Based Digital Identity & Document Verification Platform",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RateLimitMiddleware)
    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.websocket("/ws/events")
    async def websocket_events(websocket: WebSocket) -> None:
        await websocket.accept()
        try:
            await websocket.send_json({"type": "connected", "service": "chainverify-ws"})
            while True:
                msg = await websocket.receive_text()
                await websocket.send_json({"type": "ack", "payload": msg})
        except WebSocketDisconnect:
            return

    return app


app = create_app()
