from pydantic_settings import BaseSettings
from typing import List
import os
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    database_url: str
    openai_api_key: str
    environment: str = "dev"
    cors_origins: str = "http://localhost:3000,http://localhost:8081"
    api_v1_prefix: str = "/api"
    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


_settings_instance: Settings = None


def get_settings() -> Settings:
    """Get settings instance."""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance


def get_cors_origins() -> List[str]:
    """Parse CORS origins from comma-separated string."""
    settings = get_settings()
    return [origin.strip() for origin in settings.cors_origins.split(",")]

