"""App factory. Kept thin on purpose — all behaviour lives in services/."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


def create_app() -> FastAPI:
    # StaticFiles checks the directory at mount time, so this cannot wait for
    # the lifespan hook.
    settings.media_path.mkdir(parents=True, exist_ok=True)

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Record-keeping for smallholder livestock farms. "
            "One record per animal: feed, weight, milk or eggs, health, breeding, cost."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=settings.cors_origin_regex,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "khamar_tag", "environment": settings.environment}

    # Photos in development are served straight off disk; production puts a
    # CDN or the S3 backend in front of the same paths.
    app.mount("/media", StaticFiles(directory=settings.media_path), name="media")

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
