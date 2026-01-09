from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shopassist.core.logging import configure_logging
from shopassist.core.settings import settings


def create_app() -> FastAPI:
    configure_logging(settings.environment)

    app = FastAPI(
        title="ShopAssist Autopilot API",
        version="0.1.0",
    )

    allow_origins = [o.strip() for o in settings.cors_allow_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from shopassist.api.routers import agent, analytics, auth, email, health, knowledge, returns, settings as settings_router, shopify, stores, tickets, widget

    app.include_router(health.router)
    app.include_router(auth.router, prefix="/auth", tags=["auth"])
    app.include_router(stores.router, prefix="/stores", tags=["stores"])
    app.include_router(knowledge.router, tags=["knowledge"])
    app.include_router(tickets.router, tags=["tickets"])
    app.include_router(agent.router, tags=["agent"])
    app.include_router(widget.router, tags=["widget"])
    app.include_router(shopify.router, tags=["shopify"])
    app.include_router(email.router, tags=["email"])
    app.include_router(returns.router, tags=["returns"])
    app.include_router(analytics.router, tags=["analytics"])
    app.include_router(settings_router.router, tags=["settings"])

    return app


app = create_app()

