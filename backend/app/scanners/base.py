from abc import ABC, abstractmethod
from typing import ClassVar

from app.models.scan import Category, Finding


class Scanner(ABC):
    name: ClassVar[str]
    category: ClassVar[Category]

    @abstractmethod
    async def run(self, target: str) -> list[Finding]:
        """Ejecuta una verificación pasiva sobre el dominio objetivo."""
