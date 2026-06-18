"""REST API for managing contacts with user authentication.

This module contains the main FastAPI application with endpoints for:
- User registration and authentication
- Email verification
- Password reset functionality
- Contact CRUD operations
- Avatar management with role-based access control
"""

from collections import defaultdict
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import uuid4

import cloudinary
import cloudinary.uploader
from fastapi import Depends, FastAPI, File, HTTPException, Query, status, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models
from app.config import get_settings
from app.database import Base, engine, get_db, get_redis
from app.schemas import (
    ContactCreate,
    ContactRead,
    ContactUpdate,
    EmailVerification,
    PasswordReset,
    PasswordResetRequest,
    Token,
    UserCreate,
    UserLogin,
    UserRead,
)
from app.security import (
    authenticate_user,
    create_access_token,
    create_reset_token,
    get_current_active_user,
    get_current_user,
    get_password_hash,
    verify_reset_token,
)

settings = get_settings()

app = FastAPI(
    title="Contacts API",
    version="1.0",
    description="REST API for managing contacts with authentication and caching",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.allowed_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

me_request_log: dict[int, list[float]] = defaultdict(list)
MAX_ME_REQUESTS = 5
ME_WINDOW_SECONDS = 60


def create_database() -> None:
    """Create database tables on startup."""
    Base.metadata.create_all(bind=engine)


@app.on_event("startup")
def on_startup() -> None:
    """Initialize application on startup.
    
    Creates database tables and configures Cloudinary if URL is provided.
    """
    create_database()
    if settings.cloudinary_url:
        cloudinary.config(cloudinary_url=settings.cloudinary_url)


def verify_me_rate_limit(user_id: int) -> None:
    """Verify rate limit for /me endpoint.
    
    Enforces maximum requests per time window to prevent abuse.
    
    Args:
        user_id: ID of the user making the request
        
    Raises:
        HTTPException: If rate limit is exceeded (429 Too Many Requests)
    """
    now = datetime.utcnow().timestamp()
    window_start = now - ME_WINDOW_SECONDS
    requests = [timestamp for timestamp in me_request_log[user_id] if timestamp > window_start]
    requests.append(now)
    me_request_log[user_id] = requests

    if len(requests) > MAX_ME_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests to /me. Please try again later.",
        )


@app.post("/auth/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register_user(user_data: UserCreate, db: Session = Depends(get_db)) -> UserRead:
    """Register a new user account.
    
    Creates a new user with email and password. Generates an email verification
    token that must be used to verify the account before login.
    
    Args:
        user_data: User registration data (name, email, password)
        db: Database session
        
    Returns:
        UserRead: Created user information
        
    Raises:
        HTTPException: If user with this email already exists (409 Conflict)
    """
    existing_user = db.execute(select(models.User).where(models.User.email == user_data.email)).scalar_one_or_none()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A user with this email already exists")

    verification_token = uuid4().hex
    user = models.User(
        name=user_data.name,
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
        verification_token=verification_token,
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    print(f"Email verification token for {user.email}: {verification_token}")
    return user


@app.post("/auth/login", response_model=Token)
def login(user_data: UserLogin, db: Session = Depends(get_db)) -> Token:
    """Authenticate user and return JWT access token.
    
    Validates email and password, then returns JWT token for authenticated requests.
    User must be verified before login.
    
    Args:
        user_data: User login credentials (email, password)
        db: Database session
        
    Returns:
        Token: JWT access token and token type
        
    Raises:
        HTTPException: If credentials are incorrect or user not verified
    """
    user = authenticate_user(db, user_data.email, user_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    if not user.is_verified:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email address must be verified before login")

    access_token = create_access_token({"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/auth/verify", status_code=status.HTTP_200_OK)
def verify_email(data: EmailVerification, db: Session = Depends(get_db)) -> dict:
    """Verify user email address with verification token.
    
    Marks user as verified if the provided token matches the stored token.
    
    Args:
        data: Email and verification token
        db: Database session
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: If verification data is invalid
    """
    user = db.execute(select(models.User).where(models.User.email == data.email)).scalar_one_or_none()
    if user is None or user.verification_token != data.token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification data")

    user.is_verified = True
    user.verification_token = None
    db.commit()
    db.refresh(user)
    
    # Invalidate cache for this user
    redis = get_redis()
    if redis:
        try:
            redis.delete(f"user:{user.email}")
        except Exception:
            pass
    
    return {"message": "Email verified successfully"}


@app.post("/auth/request-password-reset")
def request_password_reset(data: PasswordResetRequest, db: Session = Depends(get_db)) -> dict:
    """Request password reset token.
    
    Generates a password reset token and stores it in database.
    Token is valid for 24 hours.
    
    Args:
        data: Email address to reset password for
        db: Database session
        
    Returns:
        dict: Success message with reset token (for testing purposes)
    """
    user = db.execute(select(models.User).where(models.User.email == data.email)).scalar_one_or_none()
    if user is None:
        # Don't reveal if email exists for security
        return {"message": "If email exists, reset token will be sent"}
    
    reset_token = create_reset_token(user.email)
    user.reset_token = reset_token
    user.reset_token_expires = datetime.utcnow() + timedelta(hours=24)
    db.commit()
    
    print(f"Password reset token for {user.email}: {reset_token}")
    return {"message": "Password reset token generated", "token": reset_token}


@app.post("/auth/reset-password")
def reset_password(data: PasswordReset, db: Session = Depends(get_db)) -> dict:
    """Reset password with reset token.
    
    Validates reset token and updates user password.
    
    Args:
        data: Reset token and new password
        db: Database session
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: If reset token is invalid or expired
    """
    email = verify_reset_token(data.token)
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")
    
    user = db.execute(select(models.User).where(models.User.email == email)).scalar_one_or_none()
    if user is None or user.reset_token != data.token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token")
    
    if user.reset_token_expires and user.reset_token_expires < datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired")
    
    user.password_hash = get_password_hash(data.new_password)
    user.reset_token = None
    user.reset_token_expires = None
    db.commit()
    
    # Invalidate cache for this user
    redis = get_redis()
    if redis:
        try:
            redis.delete(f"user:{user.email}")
        except Exception:
            pass
    
    return {"message": "Password reset successfully"}


@app.get("/me", response_model=UserRead)
def read_current_user(current_user: models.User = Depends(get_current_user)) -> UserRead:
    """Get current authenticated user information.
    
    Returns information about the currently authenticated user.
    Includes rate limiting to prevent abuse.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        UserRead: User information
    """
    verify_me_rate_limit(current_user.id)
    if not current_user.is_verified:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email address is not verified")
    return current_user


@app.patch("/users/avatar", response_model=UserRead)
async def update_avatar(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserRead:
    """Update user avatar.
    
    Only admin users can update their default avatar.
    Uploads image to Cloudinary and stores URL in database.
    
    Args:
        file: Image file to upload
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        UserRead: Updated user information
        
    Raises:
        HTTPException: If user is not admin or image format is invalid
    """
    # Check if user is admin - only admins can change avatar
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can change avatar"
        )
    
    if not settings.cloudinary_url:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Cloudinary is not configured")

    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only JPEG, PNG, and WEBP images are accepted")

    try:
        upload_result = cloudinary.uploader.upload(
            file.file,
            folder="goit-pythonweb-hw-10/avatars",
            public_id=f"user_{current_user.id}",
            overwrite=True,
            resource_type="image",
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))

    current_user.avatar_url = upload_result.get("secure_url")
    db.commit()
    db.refresh(current_user)
    
    # Invalidate cache for this user
    redis = get_redis()
    if redis:
        try:
            redis.delete(f"user:{current_user.email}")
        except Exception:
            pass

    return current_user


@app.post("/contacts/", response_model=ContactRead, status_code=status.HTTP_201_CREATED)
def create_contact(
    contact: ContactCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> ContactRead:
    """Create a new contact.
    
    Creates a new contact for the current user.
    
    Args:
        contact: Contact information
        db: Database session
        current_user: Current authenticated and verified user
        
    Returns:
        ContactRead: Created contact information
        
    Raises:
        HTTPException: If contact with this email already exists
    """
    db_contact = models.Contact(**contact.dict(), owner_id=current_user.id)
    db.add(db_contact)
    try:
        db.commit()
        db.refresh(db_contact)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Contact with this email already exists")
    return db_contact


@app.get("/contacts/", response_model=List[ContactRead])
def get_contacts(
    first_name: Optional[str] = Query(None, title="First name"),
    last_name: Optional[str] = Query(None, title="Last name"),
    email: Optional[str] = Query(None, title="Email"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> List[ContactRead]:
    """Get user's contacts with optional filtering.
    
    Returns all contacts for current user, with optional filtering by
    first name, last name, or email.
    
    Args:
        first_name: Optional first name filter (partial match)
        last_name: Optional last name filter (partial match)
        email: Optional email filter (partial match)
        db: Database session
        current_user: Current authenticated and verified user
        
    Returns:
        List[ContactRead]: List of contacts matching filters
    """
    query = select(models.Contact).where(models.Contact.owner_id == current_user.id)
    filters = []

    if first_name:
        filters.append(models.Contact.first_name.ilike(f"%{first_name}%"))
    if last_name:
        filters.append(models.Contact.last_name.ilike(f"%{last_name}%"))
    if email:
        filters.append(models.Contact.email.ilike(f"%{email}%"))

    if filters:
        query = query.where(and_(*filters))

    result = db.execute(query).scalars().all()
    return result


@app.get("/contacts/{contact_id}", response_model=ContactRead)
def get_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> ContactRead:
    """Get a specific contact by ID.
    
    Returns contact details if it belongs to current user.
    
    Args:
        contact_id: Contact ID to retrieve
        db: Database session
        current_user: Current authenticated and verified user
        
    Returns:
        ContactRead: Contact information
        
    Raises:
        HTTPException: If contact not found or doesn't belong to user
    """
    contact = db.get(models.Contact, contact_id)
    if contact is None or contact.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    return contact


@app.put("/contacts/{contact_id}", response_model=ContactRead)
def update_contact(
    contact_id: int,
    contact_update: ContactUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> ContactRead:
    """Update a contact.
    
    Updates contact information for the current user.
    
    Args:
        contact_id: Contact ID to update
        contact_update: Updated contact information
        db: Database session
        current_user: Current authenticated and verified user
        
    Returns:
        ContactRead: Updated contact information
        
    Raises:
        HTTPException: If contact not found or email already exists
    """
    contact = db.get(models.Contact, contact_id)
    if contact is None or contact.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")

    for field, value in contact_update.dict(exclude_unset=True).items():
        setattr(contact, field, value)

    try:
        db.commit()
        db.refresh(contact)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Contact with this email already exists")

    return contact


@app.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> None:
    """Delete a contact.
    
    Deletes a contact for the current user.
    
    Args:
        contact_id: Contact ID to delete
        db: Database session
        current_user: Current authenticated and verified user
        
    Raises:
        HTTPException: If contact not found or doesn't belong to user
    """
    contact = db.get(models.Contact, contact_id)
    if contact is None or contact.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")

    db.delete(contact)
    db.commit()


@app.get("/contacts/upcoming-birthdays/", response_model=List[ContactRead])
def upcoming_birthdays(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> List[ContactRead]:
    """Get contacts with birthdays in the next 7 days.
    
    Returns all contacts for the current user whose birthdays fall
    within the next 7 days.
    
    Args:
        db: Database session
        current_user: Current authenticated and verified user
        
    Returns:
        List[ContactRead]: List of contacts with upcoming birthdays
    """
    today = datetime.today().date()
    end_date = today + timedelta(days=7)
    contacts = db.execute(select(models.Contact).where(models.Contact.owner_id == current_user.id)).scalars().all()

    upcoming = []
    for contact in contacts:
        birthday_this_year = contact.birthday.replace(year=today.year)
        if today <= birthday_this_year <= end_date:
            upcoming.append(contact)
        else:
            birthday_next_year = contact.birthday.replace(year=today.year + 1)
            if today <= birthday_next_year <= end_date:
                upcoming.append(contact)

    return upcoming
