import ipaddress
import re
from typing import Annotated

from pydantic import AfterValidator

DOMAIN_REGEX = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
BLOCKED_SUFFIXES = (".localhost", ".local", ".internal")


def validate_domain(value: str) -> str:
    cleaned = value.strip().lower().rstrip(".")

    if not cleaned:
        raise ValueError("El dominio no puede estar vacío.")

    if "://" in cleaned or "/" in cleaned or ":" in cleaned or " " in cleaned:
        raise ValueError("Ingresa solo el dominio (ej. ejemplo.cl), sin protocolo, ruta ni puerto.")

    try:
        ipaddress.ip_address(cleaned)
    except ValueError:
        pass
    else:
        raise ValueError("No se permiten direcciones IP; ingresa un nombre de dominio.")

    if cleaned == "localhost" or cleaned.endswith(BLOCKED_SUFFIXES):
        raise ValueError("No se permiten dominios locales o internos.")

    if not DOMAIN_REGEX.match(cleaned):
        raise ValueError("Formato de dominio inválido.")

    return cleaned


Domain = Annotated[str, AfterValidator(validate_domain)]
