from typing import Annotated

from fastapi import Depends, Request

from app.services.scan_service import ScanService
from app.services.verification import VerificationService


def get_scan_service(request: Request) -> ScanService:
    return request.app.state.scan_service


def get_verification_service(request: Request) -> VerificationService:
    return request.app.state.verification_service


ScanServiceDep = Annotated[ScanService, Depends(get_scan_service)]
VerificationServiceDep = Annotated[VerificationService, Depends(get_verification_service)]
