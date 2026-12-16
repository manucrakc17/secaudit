import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.scan import Category, Finding
from app.scanners.base import Scanner

FIXTURES_DIR = Path(__file__).parent / "fixtures"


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
def client(fake_scanner: FixtureScanner) -> TestClient:
    app = create_app(
        settings=Settings(environment="test"),
        scanners=[fake_scanner],
    )
    return TestClient(app)
