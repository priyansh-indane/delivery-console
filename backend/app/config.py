from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/delivery"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 720
    cors_origins: str = "http://localhost:5173"

    # worker settings
    run_worker: bool = True
    tick_seconds: float = 1.0
    rider_speed_mps: float = 50.0
    auto_cancel_seconds: int = 120

    model_config = SettingsConfigDict(env_file=".env")

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, v: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v


settings = Settings()