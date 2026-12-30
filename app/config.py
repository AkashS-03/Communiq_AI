from functools import lru_cache
from typing import Literal
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")
    environment: str = "development"
    jwt_secret: SecretStr = Field(min_length=32)
    token_minutes: int = 30
    cors_origins: list[str] = ["http://localhost:5173"]
    database_url: str | None = None
    ai_mode: Literal["auto", "local", "http", "mock"] = "auto"
    ai_service_url: str | None = None
    ai_timeout: float = 60
    max_audio_bytes: int = 10 * 1024 * 1024

    @model_validator(mode="after")
    def no_mocks_in_production(self):
        if self.ai_mode == "http" and not self.ai_service_url:
            raise ValueError("AI_SERVICE_URL is required when AI_MODE=http")
        if self.environment == "production":
            if not self.database_url:
                raise ValueError("Production needs DATABASE_URL")
            if self.ai_mode == "mock":
                raise ValueError("AI_MODE=mock is not allowed in production")
        return self

@lru_cache
def get_settings() -> Settings:
    return Settings()
