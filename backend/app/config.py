import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Course Creator & Studio"
    API_V1_STR: str = "/api"

    # JWT Security Settings
    JWT_SECRET: str = "super_secret_jwt_key_change_in_production_123456789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database Settings (Default SQLite for easy local dev, supports PostgreSQL)
    DATABASE_URL: str = "sqlite:///./ai_course_builder.db"

    # OpenAI Configuration
    OPENAI_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )


settings = Settings()
