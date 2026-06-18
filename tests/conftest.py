"""Pytest configuration and fixtures for testing.

This module provides shared fixtures and configuration for all tests,
including database setup, test client creation, and user fixtures.
"""

import os
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import User, Contact
from app.security import get_password_hash


# Use SQLite in-memory database for testing
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="function")
def db_engine():
    """Create a test database engine."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=None,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create a test database session."""
    TestingSessionLocal = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with overridden database dependency."""
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db_session):
    """Create a test user."""
    user = User(
        id=1,
        name="Test User",
        email="test@example.com",
        password_hash=get_password_hash("testpassword123"),
        is_verified=True,
        verification_token=None,
        role="user",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_admin_user(db_session):
    """Create a test admin user."""
    user = User(
        id=2,
        name="Admin User",
        email="admin@example.com",
        password_hash=get_password_hash("adminpassword123"),
        is_verified=True,
        verification_token=None,
        role="admin",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_unverified_user(db_session):
    """Create a test unverified user."""
    user = User(
        id=3,
        name="Unverified User",
        email="unverified@example.com",
        password_hash=get_password_hash("unverifiedpass123"),
        is_verified=False,
        verification_token="test_token_123",
        role="user",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_contact(db_session, test_user):
    """Create a test contact."""
    from datetime import date
    contact = Contact(
        id=1,
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        phone="+1234567890",
        birthday=date(1990, 1, 15),
        additional_info="Test contact",
        owner_id=test_user.id,
    )
    db_session.add(contact)
    db_session.commit()
    db_session.refresh(contact)
    return contact


@pytest.fixture
def auth_token_user(client, test_user):
    """Get JWT token for test user."""
    response = client.post(
        "/auth/login",
        json={"email": "test@example.com", "password": "testpassword123"},
    )
    return response.json()["access_token"]


@pytest.fixture
def auth_token_admin(client, test_admin_user):
    """Get JWT token for test admin user."""
    response = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "adminpassword123"},
    )
    return response.json()["access_token"]


@pytest.fixture
def mock_redis():
    """Mock Redis client."""
    with patch('app.database.get_redis') as mock:
        mock.return_value = MagicMock()
        yield mock


@pytest.fixture
def mock_cloudinary():
    """Mock Cloudinary uploader."""
    with patch('app.main.cloudinary.uploader.upload') as mock:
        mock.return_value = {"secure_url": "https://example.com/image.jpg"}
        yield mock
