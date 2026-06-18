"""Database models for the Contacts API application.

This module defines SQLAlchemy ORM models for users and contacts.
"""

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):
    """User model for storing user account information.
    
    Attributes:
        id: Primary key identifier
        name: User's full name
        email: User's email address (unique)
        password_hash: Hashed password for security
        is_verified: Whether email has been verified
        verification_token: Token for email verification
        reset_token: Token for password reset
        reset_token_expires: Expiration time for reset token
        role: User role ('user' or 'admin')
        avatar_url: URL to user's avatar image
        created_at: Account creation timestamp
        contacts: Relationship to user's contacts
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(length=100), nullable=False)
    email = Column(String(length=255), nullable=False, unique=True, index=True)
    password_hash = Column(String(length=255), nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    verification_token = Column(String(length=255), nullable=True, unique=True, index=True)
    reset_token = Column(String(length=255), nullable=True, unique=True, index=True)
    reset_token_expires = Column(DateTime(timezone=True), nullable=True)
    role = Column(String(length=20), default="user", nullable=False)
    avatar_url = Column(String(length=500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    contacts = relationship("Contact", back_populates="owner")



class Contact(Base):
    """Contact model for storing contact information.
    
    Attributes:
        id: Primary key identifier
        first_name: Contact's first name
        last_name: Contact's last name
        email: Contact's email address (unique)
        phone: Contact's phone number
        birthday: Contact's date of birth
        additional_info: Optional additional information
        owner_id: Foreign key reference to owner user
        owner: Relationship to owner user
    """
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(length=100), nullable=False)
    last_name = Column(String(length=100), nullable=False)
    email = Column(String(length=255), nullable=False, unique=True, index=True)
    phone = Column(String(length=50), nullable=False)
    birthday = Column(Date, nullable=False)
    additional_info = Column(String(length=500), nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner = relationship("User", back_populates="contacts")
