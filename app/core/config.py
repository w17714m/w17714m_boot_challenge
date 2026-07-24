from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "nequi-bot-assessment"
    app_env: str = "development"
    debug: bool = False
    database_url: str = "sqlite:///./messages.db"
    enable_public_docs: bool = True
    log_format: str = "text"
    log_level: str = "INFO"
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:8000", "http://127.0.0.1:8000"]
    )
    banned_words: str = "spam,abuse,hate"
    jwt_secret: str = "change-me-to-a-long-random-secret-key-32chars"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    auth_username: str = "admin"
    auth_password: str = "admin123"
    auth_enabled: bool = True
    rate_limit: str = "30/minute"

    @property
    def banned_words_list(self) -> list[str]:
        return [
            word.strip().lower()
            for word in self.banned_words.split(",")
            if word.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
