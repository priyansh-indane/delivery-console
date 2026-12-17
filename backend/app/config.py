from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/delivery"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 720
    cors_origins: str = "http://localhost:5173"

    # worker settings
    run_worker: bool = True
    tick_seconds: float = 1.0
    rider_speed_mps: float = 50.0      # metres per second (fast on purpose, so the demo video is short)
    auto_cancel_seconds: int = 120     # cancel 'placed' orders after 2 minutes

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()