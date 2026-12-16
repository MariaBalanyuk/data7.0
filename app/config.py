from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    api_url: str

    database_url: str = "postgresql://pipeline:pipeline@localhost:5432/pipeline"

    log_level: str = "INFO"

    quarantine_path: str = "data/quarantine.jsonl"

    schema_version: int = Field(default=1, ge=1)

    http_timeout_seconds: float = Field(default=15.0, gt=0)
    http_max_retries: int = Field(default=3, ge=1, le=10)

    max_amount: float = Field(default=1_000_000, gt=0)
    max_future_days: int = Field(default=1, ge=0)

    batch_size: int = Field(default=100, ge=1)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
