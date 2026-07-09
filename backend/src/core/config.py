import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DB_USER: str = os.environ.get('POSTGRES_USER', 'user')
    DB_PASSWORD: str = os.environ.get('POSTGRES_PASSWORD', 'password')
    DB_HOST: str = os.environ.get('POSTGRES_HOST', 'localhost')
    DB_PORT: str = os.environ.get('PGPORT', '5432')
    DB_NAME: str = os.environ.get('POSTGRES_DB', 'dbname')
    REDIS_URL: str = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')

    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    STORAGE_DIR: Path = BASE_DIR / "storage" / "files"

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    model_config = SettingsConfigDict(
        case_sensitive=True,
        extra='ignore',
    )


settings = Settings()
settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)