from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "development"
    cors_origins: str = "http://localhost:3000"

    database_url: str = "postgresql+asyncpg://digitwin:digitwin@localhost:5432/digitwin"
    sync_database_url: str = "postgresql+psycopg://digitwin:digitwin@localhost:5432/digitwin"

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    s3_endpoint_url: str = "http://localhost:9000"
    # Used only to *sign* presigned download URLs — must be reachable from
    # wherever the URL is opened (a browser on the host), unlike
    # s3_endpoint_url above, which is what the api container itself uses
    # to reach MinIO over the docker-compose network and won't resolve
    # from a host browser.
    s3_public_url: str = "http://localhost:9000"
    s3_access_key: str = "digitwin"
    s3_secret_key: str = "digitwin123"
    s3_bucket: str = "digitwin-uploads"

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    openai_api_key: str = ""
    openai_model: str = "gpt-4.1"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_mode(self) -> str:
        return "openai" if self.openai_api_key else "mock"


@lru_cache
def get_settings() -> Settings:
    return Settings()
