from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.api.deps import ScanServiceDep, VerificationServiceDep
from app.models.scan import ScanCreateRequest, ScanResult

router = APIRouter(prefix="/api/scans", tags=["scans"])


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=ScanResult)
def create_scan(
    payload: ScanCreateRequest,
    background_tasks: BackgroundTasks,
    scan_service: ScanServiceDep,
    verification_service: VerificationServiceDep,
) -> ScanResult:
    if not verification_service.is_verified(payload.domain):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Debes verificar la propiedad del dominio antes de escanearlo.",
        )

    scan = scan_service.create_scan(payload.domain)
    background_tasks.add_task(scan_service.execute_scan, scan.id)
    return scan


@router.get("/{scan_id}", response_model=ScanResult)
def get_scan(scan_id: str, scan_service: ScanServiceDep) -> ScanResult:
    scan = scan_service.get_scan(scan_id)
    if scan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escaneo no encontrado.",
        )
    return scan
