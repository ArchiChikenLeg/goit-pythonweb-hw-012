"""Unit tests for database models.

Tests cover model creation, relationships, and basic operations.
"""

from datetime import date, datetime
import pytest
from app.models import User, Contact
from app.security import get_password_hash


class TestUserModel:
    """Tests for User model."""

    def test_user_creation(self, db_session):
        """Test creating a user."""
        user = User(
            name="Test User",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
            is_verified=False,
            role="user",
        )
        db_session.add(user)
        db_session.commit()
        
        assert user.id is not None
        assert user.name == "Test User"
        assert user.email == "test@example.com"
        assert user.is_verified is False
        assert user.role == "user"

    def test_user_role_default(self, db_session):
        """Test default user role is 'user'."""
        user = User(
            name="Test User",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
        )
        db_session.add(user)
        db_session.commit()
        
        assert user.role == "user"

    def test_user_admin_role(self, db_session):
        """Test creating a user with admin role."""
        user = User(
            name="Admin User",
            email="admin@example.com",
            password_hash=get_password_hash("password123"),
            role="admin",
        )
        db_session.add(user)
        db_session.commit()
        
        assert user.role == "admin"

    def test_user_verification_fields(self, db_session):
        """Test user verification fields."""
        user = User(
            name="Test User",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
            verification_token="test_token",
            reset_token="reset_token",
        )
        db_session.add(user)
        db_session.commit()
        
        assert user.verification_token == "test_token"
        assert user.reset_token == "reset_token"

    def test_user_avatar_url(self, db_session):
        """Test setting user avatar URL."""
        user = User(
            name="Test User",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
            avatar_url="https://example.com/avatar.jpg",
        )
        db_session.add(user)
        db_session.commit()
        
        assert user.avatar_url == "https://example.com/avatar.jpg"

    def test_user_created_at_timestamp(self, db_session):
        """Test that created_at is set automatically."""
        user = User(
            name="Test User",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
        )
        db_session.add(user)
        db_session.commit()
        
        assert user.created_at is not None
        assert isinstance(user.created_at, datetime)

    def test_user_email_unique(self, db_session):
        """Test that email must be unique."""
        user1 = User(
            name="User 1",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
        )
        db_session.add(user1)
        db_session.commit()
        
        user2 = User(
            name="User 2",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
        )
        db_session.add(user2)
        
        with pytest.raises(Exception):  # IntegrityError
            db_session.commit()


class TestContactModel:
    """Tests for Contact model."""

    def test_contact_creation(self, db_session, test_user):
        """Test creating a contact."""
        contact = Contact(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            birthday=date(1990, 1, 15),
            owner_id=test_user.id,
        )
        db_session.add(contact)
        db_session.commit()
        
        assert contact.id is not None
        assert contact.first_name == "John"
        assert contact.last_name == "Doe"
        assert contact.email == "john@example.com"
        assert contact.phone == "+1234567890"
        assert contact.birthday == date(1990, 1, 15)
        assert contact.owner_id == test_user.id

    def test_contact_additional_info(self, db_session, test_user):
        """Test contact additional info field."""
        contact = Contact(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            birthday=date(1990, 1, 15),
            additional_info="Test additional info",
            owner_id=test_user.id,
        )
        db_session.add(contact)
        db_session.commit()
        
        assert contact.additional_info == "Test additional info"

    def test_contact_owner_relationship(self, db_session, test_user):
        """Test contact owner relationship."""
        contact = Contact(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            birthday=date(1990, 1, 15),
            owner_id=test_user.id,
        )
        db_session.add(contact)
        db_session.commit()
        
        assert contact.owner == test_user
        assert contact in test_user.contacts

    def test_contact_email_unique(self, db_session, test_user):
        """Test that contact email must be unique."""
        contact1 = Contact(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            birthday=date(1990, 1, 15),
            owner_id=test_user.id,
        )
        db_session.add(contact1)
        db_session.commit()
        
        contact2 = Contact(
            first_name="Jane",
            last_name="Doe",
            email="john@example.com",
            phone="+0987654321",
            birthday=date(1995, 5, 20),
            owner_id=test_user.id,
        )
        db_session.add(contact2)
        
        with pytest.raises(Exception):  # IntegrityError
            db_session.commit()

    def test_contact_multiple_users(self, db_session, test_user, test_admin_user):
        """Test contacts for different users."""
        contact1 = Contact(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            birthday=date(1990, 1, 15),
            owner_id=test_user.id,
        )
        contact2 = Contact(
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com",
            phone="+0987654321",
            birthday=date(1995, 5, 20),
            owner_id=test_admin_user.id,
        )
        db_session.add(contact1)
        db_session.add(contact2)
        db_session.commit()
        
        assert len(test_user.contacts) == 1
        assert len(test_admin_user.contacts) == 1
        assert contact1 in test_user.contacts
        assert contact2 in test_admin_user.contacts


class TestUserContactRelationship:
    """Tests for User-Contact relationships."""

    def test_user_has_many_contacts(self, db_session, test_user):
        """Test user can have multiple contacts."""
        contact1 = Contact(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            birthday=date(1990, 1, 15),
            owner_id=test_user.id,
        )
        contact2 = Contact(
            first_name="Jane",
            last_name="Doe",
            email="jane@example.com",
            phone="+0987654321",
            birthday=date(1995, 5, 20),
            owner_id=test_user.id,
        )
        db_session.add(contact1)
        db_session.add(contact2)
        db_session.commit()
        
        assert len(test_user.contacts) == 2

    def test_cascade_delete(self, db_session, test_user):
        """Test that contacts are not deleted when user is deleted (no cascade)."""
        contact = Contact(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            birthday=date(1990, 1, 15),
            owner_id=test_user.id,
        )
        db_session.add(contact)
        db_session.commit()
        
        # Delete user
        db_session.delete(test_user)
        # This should fail due to foreign key constraint
        # unless cascade delete is configured
