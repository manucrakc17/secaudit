import pytest
from pydantic import TypeAdapter, ValidationError

from app.models.domain import Domain

domain_adapter = TypeAdapter(Domain)


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        ("ejemplo.cl", "ejemplo.cl"),
        ("  Ejemplo.CL.  ", "ejemplo.cl"),
        ("sub.mi-pyme-01.com", "sub.mi-pyme-01.com"),
    ],
)
def test_domain_normalizes_valid_values(raw_value: str, expected: str) -> None:
    assert domain_adapter.validate_python(raw_value) == expected


@pytest.mark.parametrize(
    "invalid_value",
    [
        "",
        "   ",
        "https://ejemplo.cl",
        "http://ejemplo.cl",
        "ejemplo.cl/login",
        "ejemplo.cl:443",
        "ejemplo .cl",
        "127.0.0.1",
        "8.8.8.8",
        "::1",
        "localhost",
        "api.localhost",
        "intranet.local",
        "servicio.internal",
        "solo-un-label",
        "-malo.cl",
        "malo-.cl",
    ],
)
def test_domain_rejects_invalid_values(invalid_value: str) -> None:
    with pytest.raises(ValidationError):
        domain_adapter.validate_python(invalid_value)
