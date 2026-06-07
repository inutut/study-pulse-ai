from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://study_user:study_password@postgres:5432/study_pulse"
    redis_url: str = "redis://redis:6379/0"
    model_max_chars: int = 3500
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
