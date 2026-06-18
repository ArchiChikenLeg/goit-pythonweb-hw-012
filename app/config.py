"""Application configuration settings.

This module loads and provides configuration settings from environment variables.
"""

from functools import lru_cache
from typing import Optional

from pydantic import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables.
    
    Attributes:
        database_url: PostgreSQL database connection URL
        secret_key: Secret key for JWT token encoding
        algorithm: Algorithm for JWT token encoding (default: HS256)
        access_token_expire_minutes: JWT token expiration time in minutes
        allowed_origins: Comma-separated list of allowed CORS origins
        cloudinary_url: Cloudinary API URL for image uploads
        redis_url: Redis connection URL for caching
    """
    database_url: str
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    allowed_origins: str = "*"
    cloudinary_url: Optional[str] = None
    redis_url: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings.
    
    Returns:
        Settings: Application configuration object
    """
    return Settings()
