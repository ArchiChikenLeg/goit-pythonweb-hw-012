"""Security and authentication utilities.

This module provides JWT authentication, password hashing, and Redis caching
for user sessions.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, Optional
import json

import cloudinary
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, get_redis
from app import models

settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password to compare against
        
    Returns:
        bool: True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generate a hash for a password.
    
    Args:
        password: Plain text password to hash
        
    Returns:
        str: Hashed password
    """
    return pwd_context.hash(password)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token.
    
    Args:
        data: Data to encode in the token
        expires_delta: Optional custom expiration time
        
    Returns:
        str: Encoded JWT token
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def create_reset_token(email: str, expires_delta: timedelta = timedelta(hours=24)) -> str:
    """Create a password reset token.
    
    Args:
        email: User email address
        expires_delta: Token expiration time (default: 24 hours)
        
    Returns:
        str: Encoded reset token
    """
    to_encode = {"sub": email, "type": "reset"}
    expire = datetime.utcnow() + expires_delta
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def verify_reset_token(token: str) -> Optional[str]:
    """Verify and decode a password reset token.
    
    Args:
        token: Reset token to verify
        
    Returns:
        Optional[str]: Email if token is valid, None otherwise
    """
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        token_type: str = payload.get("type")
        if email is None or token_type != "reset":
            return None
        return email
    except JWTError:
        return None


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    """Get user from database by email address.
    
    Args:
        db: Database session
        email: User email address
        
    Returns:
        Optional[models.User]: User if found, None otherwise
    """
    return db.execute(select(models.User).where(models.User.email == email)).scalar_one_or_none()


def authenticate_user(db: Session, email: str, password: str) -> Optional[models.User]:
    """Authenticate user with email and password.
    
    Args:
        db: Database session
        email: User email address
        password: User password
        
    Returns:
        Optional[models.User]: Authenticated user if credentials are valid, None otherwise
    """
    user = get_user_by_email(db, email=email)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.User:
    """Get current authenticated user from token with Redis caching.
    
    Attempts to retrieve user from Redis cache first for performance.
    If not cached, fetches from database and caches the result.
    
    Args:
        token: JWT access token
        db: Database session
        
    Returns:
        models.User: Current authenticated user
        
    Raises:
        HTTPException: If token is invalid or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    # Try to get user from Redis cache
    redis = get_redis()
    if redis:
        try:
            cached_user = redis.get(f"user:{email}")
            if cached_user:
                user_data = json.loads(cached_user)
                # Create a user object from cached data
                user = models.User()
                for key, value in user_data.items():
                    setattr(user, key, value)
                return user
        except Exception:
            # If cache fails, continue to database
            pass
    
    # Get from database
    user = get_user_by_email(db, email=email)
    if user is None:
        raise credentials_exception
    
    # Cache the user in Redis if available
    if redis:
        try:
            user_data = {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "password_hash": user.password_hash,
                "is_verified": user.is_verified,
                "verification_token": user.verification_token,
                "reset_token": user.reset_token,
                "role": user.role,
                "avatar_url": user.avatar_url,
            }
            redis.setex(f"user:{email}", 3600, json.dumps(user_data))  # Cache for 1 hour
        except Exception:
            # If caching fails, continue without it
            pass
    
    return user


def get_current_active_user(current_user: models.User = Depends(get_current_user)) -> models.User:
    """Get current user and verify email is verified.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        models.User: Current user if verified
        
    Raises:
        HTTPException: If email is not verified
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email address is not verified",
        )
    return current_user
