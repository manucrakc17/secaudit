from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_VERIFICATION_SECRET = "dev-insecure-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SECAUDIT_",
        env_file=".env",
    )

    app_name: str = "SecAudit"
    environment: Literal["development", "test", "production"] = "development"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    verification_secret: str = DEFAULT_VERIFICATION_SECRET

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.environment == "production" and (
            not self.verification_secret
            or self.verification_secret == DEFAULT_VERIFICATION_SECRET
            or len(self.verification_secret) < 16
        ):
            raise ValueError(
                "SECAUDIT_VERIFICATION_SECRET debe configurarse con un secreto seguro "
                "(mínimo 16 caracteres) en producción."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
