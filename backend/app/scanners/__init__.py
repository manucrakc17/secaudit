from app.scanners.base import Scanner


def get_default_scanners() -> list[Scanner]:
    """Devuelve los scanners pasivos registrados por defecto (HTTP, TLS y DNS en días 22-24)."""
    return []


__all__ = ["Scanner", "get_default_scanners"]
