from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env.dev"

class DataBaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    DB_NAME: str
    DB_USERNAME: str
    DB_PASSWORD: str
    DB_HOSTNAME: str
    DB_PORT: int
    DB_SCHEMA: str

db_settings = DataBaseSettings()

Environment = Literal["dev", "prod"]

class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    JWT_SECRET_KEY: SecretStr = Field(...)
    JWT_ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30)

    RESEND_API_KEY: str
    EMAIL_FROM: str

    FRONTEND_URL: str | None = Field(default=None)
    environment: Environment = Field(default="dev")

    @computed_field
    @property
    def is_debug(self) -> bool:
        return self.environment == "dev"

app_settings = AppSettings()
