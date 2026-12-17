from collections.abc import Sequence

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health_router, scans_router, verifications_router
from app.core.config import Settings, get_settings
from app.scanners import Scanner, get_default_scanners
from app.services.scan_service import ScanService
from app.services.verification import VerificationService


def create_app(
    settings: Settings | None = None,
    scanners: Sequence[Scanner] | None = None,
    verification_service: VerificationService | None = None,
) -> FastAPI:
    active_settings = settings or get_settings()
    active_scanners = list(scanners) if scanners is not None else get_default_scanners()
    active_verification_service = verification_service or VerificationService(
        secret=active_settings.verification_secret
    )

    app = FastAPI(title=active_settings.app_name)
    app.state.settings = active_settings
    app.state.scan_service = ScanService(scanners=active_scanners)
    app.state.verification_service = active_verification_service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(scans_router)
    app.include_router(verifications_router)

    return app
