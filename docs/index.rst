Contacts API Documentation
===========================

Welcome to the Contacts API documentation. This is a comprehensive REST API application
built with FastAPI for managing contacts with advanced features including user authentication,
email verification, password reset, and Redis caching.

Features
--------

- **User Management**: Register, login, and manage user accounts
- **Email Verification**: Verify user email addresses before login
- **Password Reset**: Secure password reset mechanism with time-limited tokens
- **Contact Management**: Create, read, update, and delete contacts
- **Role-Based Access Control**: Support for user and admin roles
- **Avatar Management**: Upload and manage user avatars (admin only)
- **Caching**: Redis integration for improved performance
- **Rate Limiting**: Protect endpoints from abuse

API Documentation
------------------

.. toctree::
   :maxdepth: 2
   :caption: API Reference

   modules

Getting Started
---------------

1. **Installation**: Install required dependencies from requirements.txt
2. **Configuration**: Set up environment variables (database_url, secret_key, etc.)
3. **Database**: Initialize the database with ``python -m app.database``
4. **Running**: Start the server with ``uvicorn app.main:app --reload``

Authentication
--------------

The API uses JWT (JSON Web Tokens) for authentication. To access protected endpoints:

1. Register a new user at ``POST /auth/register``
2. Verify your email at ``POST /auth/verify``
3. Login at ``POST /auth/login`` to get an access token
4. Include the token in the Authorization header: ``Authorization: Bearer <token>``

User Roles
----------

- **User**: Regular user account (default role)
- **Admin**: Administrator account with additional privileges (e.g., avatar management)

Endpoints Overview
-------------------

Authentication
~~~~~~~~~~~~~~

- ``POST /auth/register`` - Register a new user
- ``POST /auth/login`` - Authenticate user and get JWT token
- ``POST /auth/verify`` - Verify user email
- ``POST /auth/request-password-reset`` - Request password reset token
- ``POST /auth/reset-password`` - Reset password with token

User Management
~~~~~~~~~~~~~~~

- ``GET /me`` - Get current user information
- ``PATCH /users/avatar`` - Update user avatar (admin only)

Contacts
~~~~~~~~

- ``POST /contacts/`` - Create a new contact
- ``GET /contacts/`` - Get all contacts with optional filtering
- ``GET /contacts/{contact_id}`` - Get specific contact
- ``PUT /contacts/{contact_id}`` - Update contact
- ``DELETE /contacts/{contact_id}`` - Delete contact
- ``GET /contacts/upcoming-birthdays/`` - Get contacts with upcoming birthdays

Caching
-------

The application uses Redis for caching user data. When enabled, user information
is cached for 1 hour to reduce database queries. Cache is automatically invalidated
when user data changes.

Testing
-------

The application includes comprehensive unit and integration tests with >75% code coverage.
Run tests with:

.. code-block:: bash

    pytest --cov=app --cov-report=html

Indices and Tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
