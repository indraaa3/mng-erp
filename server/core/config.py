from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "MNG ERP"
    app_env: str = "development"
    secret_key: str = "change-me-in-production-min-32-chars"
    access_token_expire_minutes: int = 60 * 12
    jwt_algorithm: str = "HS256"

    database_url: str = "postgresql+psycopg://mngerp:mngerp_secret_dev@db:5432/mngerp_db"
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"


settings = Settings()
