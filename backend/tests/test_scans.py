import asyncio

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.scan import Category, Finding, ScanStatus, Severity
from app.scanners.base import Scanner
from app.services.verification import VerificationService
from tests.conftest import FixtureScanner


class DelayedScanner(Scanner):
    name = "delayed-scanner"
    category = Category.TLS

    def __init__(self, finding: Finding, delay: float = 0.01) -> None:
        self._finding = finding
        self._delay = delay

    async def run(self, target: str) -> list[Finding]:
        await asyncio.sleep(self._delay)
        return [self._finding]


class FailingScanner(Scanner):
    name = "failing-scanner"
    category = Category.DNS

    async def run(self, target: str) -> list[Finding]:
        raise RuntimeError(f"fallo simulado para {target}")


def test_create_and_get_scan_with_fake_scanner(
    client: TestClient,
    fake_scanner: FixtureScanner,
    sample_findings: list[Finding],
    verification_service: VerificationService,
) -> None:
    verification_service.mark_verified("ejemplo.cl")

    create_response = client.post("/api/scans", json={"domain": "  Ejemplo.CL. "})

    assert create_response.status_code == 202
    created = create_response.json()
    assert created["domain"] == "ejemplo.cl"
    assert created["status"] == ScanStatus.PENDING
    assert created["completed_at"] is None
    assert created["findings"] == []

    scan_id = created["id"]
    get_response = client.get(f"/api/scans/{scan_id}")

    assert get_response.status_code == 200
    completed = get_response.json()
    assert completed["id"] == scan_id
    assert completed["domain"] == "ejemplo.cl"
    assert completed["status"] == ScanStatus.COMPLETED
    assert completed["completed_at"] is not None
    assert completed["error"] is None
    assert completed["findings"] == [finding.model_dump() for finding in sample_findings]
    assert fake_scanner.targets_seen == ["ejemplo.cl"]


def test_create_scan_returns_403_when_domain_is_not_verified(client: TestClient) -> None:
    response = client.post("/api/scans", json={"domain": "no-verificado.cl"})

    assert response.status_code == 403


def test_create_scan_rejects_invalid_domain(client: TestClient) -> None:
    response = client.post("/api/scans", json={"domain": "https://ejemplo.cl/ruta"})

    assert response.status_code == 422


def test_get_scan_returns_404_for_unknown_id(client: TestClient) -> None:
    response = client.get("/api/scans/no-existe")

    assert response.status_code == 404


def test_scan_runs_multiple_scanners_and_aggregates_findings(
    fake_scanner: FixtureScanner,
    sample_findings: list[Finding],
) -> None:
    extra_finding = Finding(
        id="tls-expiring-soon",
        category=Category.TLS,
        severity=Severity.MEDIUM,
        title="Certificado TLS próximo a vencer",
        description="El certificado vence en menos de 15 días.",
        evidence="notAfter = 2026-12-28T00:00:00Z",
        recommendation="Renovar el certificado TLS y automatizar la renovación.",
        references=[],
    )
    app = create_app(
        settings=Settings(environment="test"),
        scanners=[fake_scanner, DelayedScanner(extra_finding)],
    )
    app.state.verification_service.mark_verified("ejemplo.cl")
    client = TestClient(app)

    create_response = client.post("/api/scans", json={"domain": "ejemplo.cl"})
    assert create_response.status_code == 202
    scan_id = create_response.json()["id"]

    result = client.get(f"/api/scans/{scan_id}").json()
    assert result["status"] == ScanStatus.COMPLETED
    assert len(result["findings"]) == len(sample_findings) + 1
    assert {item["id"] for item in result["findings"]} == {
        *{finding.id for finding in sample_findings},
        extra_finding.id,
    }


def test_scan_marks_failed_when_a_scanner_raises(
    fake_scanner: FixtureScanner,
    sample_findings: list[Finding],
) -> None:
    app = create_app(
        settings=Settings(environment="test"),
        scanners=[fake_scanner, FailingScanner()],
    )
    app.state.verification_service.mark_verified("ejemplo.cl")
    client = TestClient(app)

    create_response = client.post("/api/scans", json={"domain": "ejemplo.cl"})
    assert create_response.status_code == 202
    scan_id = create_response.json()["id"]

    result = client.get(f"/api/scans/{scan_id}").json()
    assert result["status"] == ScanStatus.FAILED
    assert result["completed_at"] is not None
    assert "failing-scanner" in result["error"]
    assert len(result["findings"]) == len(sample_findings)
