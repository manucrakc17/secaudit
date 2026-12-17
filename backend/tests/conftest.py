import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.scan import Category, Finding
from app.scanners.base import Scanner
from app.services.verification import VerificationService

FIXTURES_DIR = Path(__file__).parent / "fixtures"


class FakeDnsTxtResolver:
    def __init__(self, records: dict[str, list[str]] | None = None) -> None:
        self.records: dict[str, list[str]] = records or {}

    async def resolve_txt(self, host: str) -> list[str]:
        return list(self.records.get(host, []))


class FakeHttpTextFetcher:
    def __init__(self, responses: dict[str, str] | None = None) -> None:
        self.responses: dict[str, str] = responses or {}

    async def fetch_text(self, url: str) -> str | None:
        return self.responses.get(url)


class FixtureScanner(Scanner):
    name = "fixture-scanner"
    category = Category.HTTP

    def __init__(self, findings_path: Path | None = None) -> None:
        self._findings_path = findings_path or (FIXTURES_DIR / "findings.json")
        self.targets_seen: list[str] = []

    async def run(self, target: str) -> list[Finding]:
        self.targets_seen.append(target)
        raw_findings = json.loads(self._findings_path.read_text(encoding="utf-8"))
        return [Finding.model_validate(item) for item in raw_findings]


@pytest.fixture
def sample_findings() -> list[Finding]:
    raw_findings = json.loads((FIXTURES_DIR / "findings.json").read_text(encoding="utf-8"))
    return [Finding.model_validate(item) for item in raw_findings]


@pytest.fixture
def fake_scanner() -> FixtureScanner:
    return FixtureScanner()


@pytest.fixture
def fake_dns_resolver() -> FakeDnsTxtResolver:
    return FakeDnsTxtResolver()


@pytest.fixture
def fake_http_fetcher() -> FakeHttpTextFetcher:
    return FakeHttpTextFetcher()


@pytest.fixture
def verification_service(
    fake_dns_resolver: FakeDnsTxtResolver,
    fake_http_fetcher: FakeHttpTextFetcher,
) -> VerificationService:
    return VerificationService(
        secret="test-verification-secret-123456",
        dns_resolver=fake_dns_resolver,
        http_fetcher=fake_http_fetcher,
    )


@pytest.fixture
def client(
    fake_scanner: FixtureScanner,
    verification_service: VerificationService,
) -> TestClient:
    app = create_app(
        settings=Settings(environment="test"),
        scanners=[fake_scanner],
        verification_service=verification_service,
    )
    return TestClient(app)
