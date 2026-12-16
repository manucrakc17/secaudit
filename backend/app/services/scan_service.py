import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

from app.models.domain import Domain
from app.models.scan import Finding, ScanResult, ScanStatus
from app.scanners.base import Scanner


class ScanService:
    def __init__(self, scanners: Sequence[Scanner] | None = None) -> None:
        self._scanners: list[Scanner] = list(scanners) if scanners is not None else []
        self._scans: dict[str, ScanResult] = {}

    def create_scan(self, domain: Domain) -> ScanResult:
        scan = ScanResult(
            id=uuid4().hex,
            domain=domain,
            status=ScanStatus.PENDING,
            created_at=datetime.now(UTC),
        )
        self._scans[scan.id] = scan
        return scan.model_copy(deep=True)

    def get_scan(self, scan_id: str) -> ScanResult | None:
        scan = self._scans.get(scan_id)
        if scan is None:
            return None
        return scan.model_copy(deep=True)

    async def execute_scan(self, scan_id: str) -> ScanResult:
        scan = self._scans.get(scan_id)
        if scan is None:
            raise KeyError(f"Escaneo no encontrado: {scan_id}")

        running_scan = scan.model_copy(update={"status": ScanStatus.RUNNING})
        self._scans[scan_id] = running_scan

        results = await asyncio.gather(
            *(scanner.run(running_scan.domain) for scanner in self._scanners),
            return_exceptions=True,
        )

        findings: list[Finding] = []
        errors: list[str] = []

        for scanner, result in zip(self._scanners, results, strict=True):
            if isinstance(result, BaseException):
                errors.append(f"{scanner.name}: {result}")
            else:
                findings.extend(result)

        completed_at = datetime.now(UTC)
        if errors:
            finished_scan = running_scan.model_copy(
                update={
                    "status": ScanStatus.FAILED,
                    "completed_at": completed_at,
                    "findings": findings,
                    "error": "; ".join(errors),
                }
            )
        else:
            finished_scan = running_scan.model_copy(
                update={
                    "status": ScanStatus.COMPLETED,
                    "completed_at": completed_at,
                    "findings": findings,
                    "error": None,
                }
            )

        self._scans[scan_id] = finished_scan
        return finished_scan.model_copy(deep=True)
