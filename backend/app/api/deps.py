from typing import Annotated

from fastapi import Depends, Request

from app.services.scan_service import ScanService


def get_scan_service(request: Request) -> ScanService:
    return request.app.state.scan_service


ScanServiceDep = Annotated[ScanService, Depends(get_scan_service)]
