"""Database and cache setup.

This module provides database and Redis cache connections for the application.
"""

from redis import Redis
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import get_settings

settings = get_settings()

engine = create_engine(settings.database_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()

# Initialize Redis connection if URL is provided
redis_client: Redis = None
if settings.redis_url:
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)


def get_db():
    """Get database session for dependency injection.
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_redis():
    """Get Redis client for caching operations.
    
    Returns:
        Redis: Redis client instance or None if not configured
    """
    return redis_client
