from pathlib import Path

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


class DeepSeekSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="forbid")
    API_KEY: SecretStr
    MAX_CONNECTIONS: int | None = Field(default=None, gt=0)


class UnsplashSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="forbid")
    API_KEY: SecretStr
    MAX_CONNECTIONS: int | None = Field(default=None, gt=0)
    TIMEOUT: int | None = Field(default=10, gt=0)


class MinioSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="forbid")

    ENDPOINT: str
    ACCESS_KEY: SecretStr
    SECRET_KEY: SecretStr
    BUCKET: str
    REGION: str
    SECURE: bool = False
    CONNECT_TIMEOUT: int
    READ_TIMEOUT: int
    MAX_POOL_CONNECTIONS: int


class GotenbergSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="forbid")

    URL: str
    WIDTH: int
    FORMAT: str
    MAX_CONNECTIONS: int
    TIMEOUT: int
    WAIT_DELAY: int


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="forbid",
        env_nested_delimiter="__",
    )

    DEBUG: bool = Field(default_factory=ENV_FILE.exists)
    DEEPSEEK: DeepSeekSettings
    UNSPLASH: UnsplashSettings
    MINIO: MinioSettings
    GOTENBERG: GotenbergSettings


try:
    settings = Settings()
except ValidationError as e:
    print("Ошибка в настройках окружения:")
    for err in e.errors():
        field = ".".join(str(x) for x in err["loc"]) or "(root)"
        print(f"  - {field}: {err['msg']}")
    raise SystemExit()
