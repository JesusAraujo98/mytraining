from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Toda la configuración viene de env vars. Nombres exactos
    documentados en infra-requirements.md — sin defaults para secrets."""

    database_url: str
    redis_url: str
    jwt_secret: str
    totp_encryption_key: str

    jwt_issuer: str = "pilon-auth"
    access_token_ttl_seconds: int = 900           # 15 min
    refresh_token_ttl_seconds: int = 2_592_000    # 30 días

    otel_exporter_otlp_endpoint: str | None = None
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
