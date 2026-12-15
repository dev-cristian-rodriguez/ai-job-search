from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import applications, events, health, opportunities, profile, resumes
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Job Hunter API",
        version="0.1.0",
        description="Traceability for a job search run by Hermes Agent. Writes need X-Agent-Key.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH"],
        allow_headers=["Content-Type", "X-Agent-Key", "X-View-Key"],
    )
    for module in (health, opportunities, applications, events, resumes, profile):
        app.include_router(module.router)
    return app


app = create_app()
