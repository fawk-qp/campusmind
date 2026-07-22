from pydantic import PostgresDsn, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
    )
    GEMINI_API_KEY: str | None = None
    PROJECT_NAME: str = "CampusMind"
    DEBUG: bool = False
    API_V1_STR: str = "/api/v1"

    DATABASE_URL: PostgresDsn

    # Telegram Credentials
    TELEGRAM_API_ID: int | None = None
    TELEGRAM_API_HASH: str | None = None
    TELEGRAM_SESSION_NAME: str = "campusmind_session"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def async_database_url(self) -> str:
        """Приводит URL базы данных к асинхронному драйверу asyncpg"""
        url = str(self.DATABASE_URL)
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url


settings = Settings()  # type: ignore