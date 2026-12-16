from collections.abc import Sequence

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health_router, scans_router
from app.core.config import Settings, get_settings
from app.scanners import Scanner, get_default_scanners
from app.services.scan_service import ScanService


def create_app(
    settings: Settings | None = None,
    scanners: Sequence[Scanner] | None = None,
) -> FastAPI:
    active_settings = settings or get_settings()
    active_scanners = list(scanners) if scanners is not None else get_default_scanners()

    app = FastAPI(title=active_settings.app_name)
    app.state.settings = active_settings
    app.state.scan_service = ScanService(scanners=active_scanners)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(scans_router)

    return app
