import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.models.verification import VerificationMethod
from tests.conftest import FakeDnsTxtResolver, FakeHttpTextFetcher


def test_create_verification_returns_deterministic_challenge(client: TestClient) -> None:
    first = client.post("/api/verifications", json={"domain": "  Ejemplo.CL. "})
    second = client.post("/api/verifications", json={"domain": "ejemplo.cl"})

    assert first.status_code == 200
    assert second.status_code == 200

    body = first.json()
    assert body == second.json()
    assert body["domain"] == "ejemplo.cl"
    assert len(body["token"]) == 64
    assert body["txt_host"] == "_secaudit.ejemplo.cl"
    assert body["txt_value"] == f"secaudit-verification={body['token']}"
    assert body["well_known_url"] == "https://ejemplo.cl/.well-known/secaudit-verification.txt"
    assert body["well_known_content"] == body["txt_value"]


def test_check_verification_succeeds_with_dns_txt(
    client: TestClient,
    fake_dns_resolver: FakeDnsTxtResolver,
) -> None:
    challenge = client.post("/api/verifications", json={"domain": "ejemplo.cl"}).json()
    fake_dns_resolver.records[challenge["txt_host"]] = [challenge["txt_value"]]

    check = client.post(
        "/api/verifications/check",
        json={"domain": "ejemplo.cl", "method": VerificationMethod.DNS_TXT},
    )

    assert check.status_code == 200
    result = check.json()
    assert result["verified"] is True
    assert result["method"] == VerificationMethod.DNS_TXT

    scan = client.post("/api/scans", json={"domain": "ejemplo.cl"})
    assert scan.status_code == 202


def test_check_verification_succeeds_with_well_known(
    client: TestClient,
    fake_http_fetcher: FakeHttpTextFetcher,
) -> None:
    challenge = client.post("/api/verifications", json={"domain": "ejemplo.cl"}).json()
    fake_http_fetcher.responses[challenge["well_known_url"]] = challenge["well_known_content"]

    check = client.post(
        "/api/verifications/check",
        json={"domain": "ejemplo.cl", "method": VerificationMethod.WELL_KNOWN},
    )

    assert check.status_code == 200
    result = check.json()
    assert result["verified"] is True
    assert result["method"] == VerificationMethod.WELL_KNOWN

    scan = client.post("/api/scans", json={"domain": "ejemplo.cl"})
    assert scan.status_code == 202


def test_check_verification_auto_detects_well_known_when_method_omitted(
    client: TestClient,
    fake_http_fetcher: FakeHttpTextFetcher,
) -> None:
    challenge = client.post("/api/verifications", json={"domain": "ejemplo.cl"}).json()
    fake_http_fetcher.responses[challenge["well_known_url"]] = challenge["well_known_content"]

    check = client.post("/api/verifications/check", json={"domain": "ejemplo.cl"})

    assert check.status_code == 200
    result = check.json()
    assert result["verified"] is True
    assert result["method"] == VerificationMethod.WELL_KNOWN


def test_check_verification_fails_with_wrong_token(
    client: TestClient,
    fake_dns_resolver: FakeDnsTxtResolver,
    fake_http_fetcher: FakeHttpTextFetcher,
) -> None:
    challenge = client.post("/api/verifications", json={"domain": "ejemplo.cl"}).json()
    fake_dns_resolver.records[challenge["txt_host"]] = ["secaudit-verification=token-falso"]
    fake_http_fetcher.responses[challenge["well_known_url"]] = "secaudit-verification=token-falso"

    check = client.post("/api/verifications/check", json={"domain": "ejemplo.cl"})

    assert check.status_code == 200
    assert check.json()["verified"] is False

    scan = client.post("/api/scans", json={"domain": "ejemplo.cl"})
    assert scan.status_code == 403


def test_production_rejects_default_or_short_verification_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production")

    with pytest.raises(ValidationError):
        Settings(environment="production", verification_secret="muy-corto")

    valid = Settings(
        environment="production",
        verification_secret="secreto-produccion-muy-seguro-2026",
    )
    assert valid.environment == "production"
