from functools import lru_cache
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")
    environment: str = "development"
    jwt_secret: SecretStr = Field(min_length=32)
    token_minutes: int = 30
    cors_origins: list[str] = ["http://localhost:5173"]
    database_url: str | None = None
    ai_service_url: str | None = None
    ai_timeout: float = 60
    max_audio_bytes: int = 10 * 1024 * 1024

    @model_validator(mode="after")
    def no_mocks_in_production(self):
        if self.environment == "production" and not (self.database_url and self.ai_service_url):
            raise ValueError("Production needs DATABASE_URL and AI_SERVICE_URL")
        return self

@lru_cache
def get_settings() -> Settings:
    return Settings()
