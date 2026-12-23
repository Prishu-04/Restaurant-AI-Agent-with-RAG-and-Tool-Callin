"""FastAPI application factory and ASGI entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.inbound.http.errors import register_error_handlers
from app.adapters.inbound.http.limits import DemoRequestLimits
from app.adapters.inbound.http.middleware import RequestIdMiddleware
from app.adapters.inbound.http.v1.conversation import router as conversation_router
from app.adapters.inbound.http.v1.health import router as health_router
from app.adapters.inbound.http.v1.public_menu import router as public_menu_router
from app.adapters.inbound.http.v1.staff import router as staff_router
from app.adapters.inbound.http.v1.tools import router as tools_router
from app.bootstrap import Container, build_container
from app.core.config import Settings
from app.core.logging import configure_logging


def create_app(
    settings: Settings | None = None,
    container: Container | None = None,
) -> FastAPI:
    resolved_settings = settings or Settings()
    configure_logging(resolved_settings.log_level)
    resolved_container = container or build_container(resolved_settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await resolved_container.close()

    application = FastAPI(
        title="Restaurant AI Agent API",
        version="0.1.0",
        description="Synthetic restaurant assistant demo API with authenticated sessions.",
        lifespan=lifespan,
    )
    application.state.container = resolved_container
    application.state.settings = resolved_settings
    application.add_middleware(RequestIdMiddleware)
    application.add_middleware(
        DemoRequestLimits,
        max_request_bytes=resolved_settings.max_request_bytes,
        requests_per_minute=resolved_settings.rate_limit_per_minute,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Demo-Session-ID",
            "X-Request-ID",
        ],
        expose_headers=["X-Request-ID"],
    )
    application.include_router(health_router)
    application.include_router(tools_router)
    application.include_router(public_menu_router)
    application.include_router(staff_router)
    application.include_router(conversation_router)
    register_error_handlers(application)
    return application


app = create_app()
