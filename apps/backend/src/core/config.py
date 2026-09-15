from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import PostgresDsn, SecretStr

class Settings(BaseSettings):
    # Base configuration
    PROJECT_NAME: str = "IndoorNav Core"
    ENVIRONMENT: str = "development"
    API_V1_STR: str = "/api/v1"
    
    # Security (ADR-013)
    SECRET_KEY: SecretStr
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Initial Superuser Setup (For database seeding)
    FIRST_SUPERUSER_EMAIL: str
    FIRST_SUPERUSER_PASSWORD: str

    # PostgreSQL Database
    DATABASE_URL: PostgresDsn

    # Redis / Celery
    REDIS_URL: str

    # Load from the .env file
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings() # type: ignore