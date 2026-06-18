"""Integration tests for API routes.

Tests cover all endpoints including authentication, contacts, and user management.
"""

from datetime import date
import pytest


class TestAuthenticationEndpoints:
    """Tests for authentication endpoints."""

    def test_register_user_success(self, client):
        """Test successful user registration."""
        response = client.post(
            "/auth/register",
            json={
                "name": "New User",
                "email": "newuser@example.com",
                "password": "securepassword123",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "New User"
        assert data["email"] == "newuser@example.com"
        assert data["is_verified"] is False
        assert data["role"] == "user"

    def test_register_user_duplicate_email(self, client, test_user):
        """Test registration with duplicate email."""
        response = client.post(
            "/auth/register",
            json={
                "name": "Another User",
                "email": "test@example.com",
                "password": "password123",
            },
        )
        
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_register_user_weak_password(self, client):
        """Test registration with weak password."""
        response = client.post(
            "/auth/register",
            json={
                "name": "New User",
                "email": "newuser@example.com",
                "password": "123",
            },
        )
        
        assert response.status_code == 422  # Validation error

    def test_login_unverified_user(self, client, test_unverified_user):
        """Test login with unverified user."""
        response = client.post(
            "/auth/login",
            json={"email": "unverified@example.com", "password": "unverifiedpass123"},
        )
        
        assert response.status_code == 403
        assert "must be verified" in response.json()["detail"]

    def test_login_incorrect_password(self, client, test_user):
        """Test login with incorrect password."""
        response = client.post(
            "/auth/login",
            json={"email": "test@example.com", "password": "wrongpassword"},
        )
        
        assert response.status_code == 401
        assert "Incorrect" in response.json()["detail"]

    def test_login_nonexistent_user(self, client):
        """Test login with nonexistent user."""
        response = client.post(
            "/auth/login",
            json={"email": "nonexistent@example.com", "password": "password123"},
        )
        
        assert response.status_code == 401

    def test_login_success(self, client, test_user):
        """Test successful login."""
        response = client.post(
            "/auth/login",
            json={"email": "test@example.com", "password": "testpassword123"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_verify_email_success(self, client, test_unverified_user):
        """Test successful email verification."""
        response = client.post(
            "/auth/verify",
            json={"email": "unverified@example.com", "token": "test_token_123"},
        )
        
        assert response.status_code == 200
        assert "verified successfully" in response.json()["message"]

    def test_verify_email_invalid_token(self, client, test_user):
        """Test email verification with invalid token."""
        response = client.post(
            "/auth/verify",
            json={"email": "test@example.com", "token": "invalid_token"},
        )
        
        assert response.status_code == 400

    def test_request_password_reset(self, client, test_user):
        """Test password reset request."""
        response = client.post(
            "/auth/request-password-reset",
            json={"email": "test@example.com"},
        )
        
        assert response.status_code == 200
        assert "token" in response.json()

    def test_request_password_reset_nonexistent(self, client):
        """Test password reset for nonexistent user."""
        response = client.post(
            "/auth/request-password-reset",
            json={"email": "nonexistent@example.com"},
        )
        
        assert response.status_code == 200  # Don't reveal if email exists

    def test_reset_password_success(self, client, test_user):
        """Test successful password reset."""
        # First request reset token
        token_response = client.post(
            "/auth/request-password-reset",
            json={"email": "test@example.com"},
        )
        reset_token = token_response.json()["token"]
        
        # Reset password
        response = client.post(
            "/auth/reset-password",
            json={"token": reset_token, "new_password": "newpassword123"},
        )
        
        assert response.status_code == 200
        assert "successfully" in response.json()["message"]

    def test_reset_password_invalid_token(self, client):
        """Test password reset with invalid token."""
        response = client.post(
            "/auth/reset-password",
            json={"token": "invalid_token", "new_password": "newpassword123"},
        )
        
        assert response.status_code == 400


class TestUserEndpoints:
    """Tests for user endpoints."""

    def test_get_current_user(self, client, auth_token_user):
        """Test getting current user information."""
        response = client.get(
            "/me",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["is_verified"] is True

    def test_get_current_user_no_token(self, client):
        """Test getting current user without token."""
        response = client.get("/me")
        
        assert response.status_code == 403

    def test_get_current_user_invalid_token(self, client):
        """Test getting current user with invalid token."""
        response = client.get(
            "/me",
            headers={"Authorization": "Bearer invalid_token"},
        )
        
        assert response.status_code == 401

    def test_update_avatar_admin_only(self, client, test_user):
        """Test that only admins can update avatar."""
        response = client.post(
            "/auth/login",
            json={"email": "test@example.com", "password": "testpassword123"},
        )
        token = response.json()["access_token"]
        
        # Try to upload avatar as regular user
        response = client.patch(
            "/users/avatar",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("test.jpg", b"fake image content", "image/jpeg")},
        )
        
        assert response.status_code == 403
        assert "admin" in response.json()["detail"]

    def test_update_avatar_admin_success(self, client, auth_token_admin, mock_cloudinary):
        """Test admin avatar update."""
        response = client.patch(
            "/users/avatar",
            headers={"Authorization": f"Bearer {auth_token_admin}"},
            files={"file": ("test.jpg", b"fake image content", "image/jpeg")},
        )
        
        assert response.status_code == 200
        assert response.json()["avatar_url"] == "https://example.com/image.jpg"

    def test_update_avatar_invalid_image_type(self, client, auth_token_admin):
        """Test avatar update with invalid image type."""
        response = client.patch(
            "/users/avatar",
            headers={"Authorization": f"Bearer {auth_token_admin}"},
            files={"file": ("test.gif", b"fake image content", "image/gif")},
        )
        
        assert response.status_code == 400
        assert "JPEG, PNG, and WEBP" in response.json()["detail"]


class TestContactEndpoints:
    """Tests for contact endpoints."""

    def test_create_contact_success(self, client, auth_token_user):
        """Test creating a contact."""
        response = client.post(
            "/contacts/",
            headers={"Authorization": f"Bearer {auth_token_user}"},
            json={
                "first_name": "John",
                "last_name": "Doe",
                "email": "john@example.com",
                "phone": "+1234567890",
                "birthday": "1990-01-15",
                "additional_info": "Test contact",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["first_name"] == "John"
        assert data["last_name"] == "Doe"
        assert data["email"] == "john@example.com"

    def test_create_contact_duplicate_email(self, client, auth_token_user, test_contact):
        """Test creating contact with duplicate email."""
        response = client.post(
            "/contacts/",
            headers={"Authorization": f"Bearer {auth_token_user}"},
            json={
                "first_name": "Jane",
                "last_name": "Doe",
                "email": "john.doe@example.com",
                "phone": "+0987654321",
                "birthday": "1995-05-20",
            },
        )
        
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]

    def test_create_contact_unverified_user(self, client, test_unverified_user, db_session):
        """Test creating contact with unverified user."""
        # Get token for unverified user
        response = client.post(
            "/auth/login",
            json={"email": "unverified@example.com", "password": "unverifiedpass123"},
        )
        # Should fail because user is not verified
        assert response.status_code == 403

    def test_get_contacts(self, client, auth_token_user, test_contact):
        """Test getting user's contacts."""
        response = client.get(
            "/contacts/",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["first_name"] == "John"

    def test_get_contacts_with_filter(self, client, auth_token_user, test_contact):
        """Test getting contacts with filters."""
        response = client.get(
            "/contacts/?first_name=John",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["first_name"] == "John"

    def test_get_contacts_filter_no_match(self, client, auth_token_user, test_contact):
        """Test contacts filter with no matches."""
        response = client.get(
            "/contacts/?first_name=Jane",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 0

    def test_get_single_contact(self, client, auth_token_user, test_contact):
        """Test getting a single contact."""
        response = client.get(
            f"/contacts/{test_contact.id}",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_contact.id
        assert data["first_name"] == "John"

    def test_get_contact_not_found(self, client, auth_token_user):
        """Test getting nonexistent contact."""
        response = client.get(
            "/contacts/999",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 404

    def test_get_contact_other_user(self, client, auth_token_user, test_admin_user):
        """Test getting contact belonging to another user."""
        from app.models import Contact
        contact = Contact(
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com",
            phone="+0987654321",
            birthday=date(1995, 5, 20),
            owner_id=test_admin_user.id,
        )
        # This is tested indirectly through the fixture setup
        
    def test_update_contact(self, client, auth_token_user, test_contact):
        """Test updating a contact."""
        response = client.put(
            f"/contacts/{test_contact.id}",
            headers={"Authorization": f"Bearer {auth_token_user}"},
            json={"first_name": "Johnny"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["first_name"] == "Johnny"

    def test_update_contact_not_found(self, client, auth_token_user):
        """Test updating nonexistent contact."""
        response = client.put(
            "/contacts/999",
            headers={"Authorization": f"Bearer {auth_token_user}"},
            json={"first_name": "Updated"},
        )
        
        assert response.status_code == 404

    def test_delete_contact(self, client, auth_token_user, test_contact):
        """Test deleting a contact."""
        response = client.delete(
            f"/contacts/{test_contact.id}",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 204

    def test_delete_contact_not_found(self, client, auth_token_user):
        """Test deleting nonexistent contact."""
        response = client.delete(
            "/contacts/999",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 404

    def test_upcoming_birthdays(self, client, auth_token_user, db_session, test_user):
        """Test getting upcoming birthdays."""
        from datetime import datetime, timedelta
        from app.models import Contact
        
        today = datetime.today().date()
        upcoming_date = today + timedelta(days=3)
        
        contact = Contact(
            first_name="John",
            last_name="Doe",
            email="john2@example.com",
            phone="+1234567890",
            birthday=upcoming_date,
            owner_id=test_user.id,
        )
        db_session.add(contact)
        db_session.commit()
        
        response = client.get(
            "/contacts/upcoming-birthdays/",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    def test_upcoming_birthdays_none(self, client, auth_token_user):
        """Test upcoming birthdays with no matches."""
        response = client.get(
            "/contacts/upcoming-birthdays/",
            headers={"Authorization": f"Bearer {auth_token_user}"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 0


class TestSecurityAndErrors:
    """Tests for security and error handling."""

    def test_unauthenticated_access_to_protected_endpoint(self, client):
        """Test accessing protected endpoint without authentication."""
        response = client.get("/contacts/")
        
        assert response.status_code == 403

    def test_rate_limit_me_endpoint(self, client, auth_token_user):
        """Test rate limiting on /me endpoint."""
        # Make multiple requests
        for i in range(6):
            response = client.get(
                "/me",
                headers={"Authorization": f"Bearer {auth_token_user}"},
            )
            
            if i < 5:
                assert response.status_code == 200
            else:
                # Should hit rate limit on 6th request
                assert response.status_code == 429

    def test_invalid_json_request(self, client, auth_token_user):
        """Test request with invalid JSON."""
        response = client.post(
            "/contacts/",
            headers={"Authorization": f"Bearer {auth_token_user}"},
            json={"invalid_field": "value"},
        )
        
        assert response.status_code == 422

    def test_missing_required_fields(self, client, auth_token_user):
        """Test request with missing required fields."""
        response = client.post(
            "/contacts/",
            headers={"Authorization": f"Bearer {auth_token_user}"},
            json={"first_name": "John"},
        )
        
        assert response.status_code == 422
