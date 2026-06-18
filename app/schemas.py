"""Pydantic schemas for request/response validation.

This module defines all Pydantic schemas for validating and serializing
API requests and responses.
"""

from datetime import date
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """Base user schema with common fields."""
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr


class UserCreate(UserBase):
    """Schema for user registration."""
    password: str = Field(..., min_length=6)


class UserRead(UserBase):
    """Schema for reading user data."""
    id: int
    is_verified: bool
    role: str = "user"
    avatar_url: Optional[str] = None

    class Config:
        orm_mode = True


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr
    password: str = Field(..., min_length=6)


class Token(BaseModel):
    """Schema for JWT token response."""
    access_token: str
    token_type: str


class EmailVerification(BaseModel):
    """Schema for email verification."""
    email: EmailStr
    token: str


class PasswordResetRequest(BaseModel):
    """Schema for password reset request."""
    email: EmailStr


class PasswordReset(BaseModel):
    """Schema for password reset completion."""
    token: str
    new_password: str = Field(..., min_length=6)


class ContactBase(BaseModel):
    """Base contact schema with common fields."""
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: str = Field(..., min_length=5, max_length=50)
    birthday: date
    additional_info: Optional[str] = Field(None, max_length=500)


class ContactCreate(ContactBase):
    """Schema for creating a contact."""
    pass


class ContactUpdate(BaseModel):
    """Schema for updating a contact."""
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, min_length=5, max_length=50)
    birthday: Optional[date] = None
    additional_info: Optional[str] = Field(None, max_length=500)


class ContactRead(ContactBase):
    """Schema for reading contact data."""
    id: int

    class Config:
        orm_mode = True
