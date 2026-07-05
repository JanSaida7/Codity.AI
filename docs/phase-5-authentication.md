# Phase 5 - Authentication

## Goal

Implement secure user registration, token-based authentication via JSON Web Tokens (JWT), current user context extraction, and password change operations using a clean Repository-Service-API pattern.

---

## Architecture & Design

```mermaid
sequenceDiagram
    autonumber
    actor User as Client
    participant API as API Route (auth.py)
    participant Service as AuthService
    participant Repo as UserRepository
    participant DB as PostgreSQL

    Note over User, API: Login Flow
    User->>API: POST /auth/login (email, password)
    API->>Service: authenticate_user(email, password)
    Service->>Repo: get_by_email(email)
    Repo->>DB: Query User
    DB-->>Repo: User record
    Repo-->>Service: User instance
    Service->>Service: Verify hash (bcrypt)
    Service->>Service: Generate JWT (HS256)
    Service-->>API: JWT Token (access_token)
    API-->>User: 200 OK + TokenResponse

    Note over User, API: Authenticated Request Flow
    User->>API: GET /auth/me (Headers: Authorization: Bearer JWT)
    API->>API: get_current_user (Dependency)
    API->>Service: validate_token(jwt)
    Service-->>API: User Context Payload
    API->>Repo: get_by_id(user_id)
    Repo-->>API: User details
    API-->>User: 200 OK + UserResponse
```

---

## Components

### 1. Database & Domain Models (`app/domain/models.py`)
Uses the existing `User` model, which maps to the `users` table:
- `id` (UUID, primary key)
- `email` (String, unique, index)
- `password_hash` (String, bcrypt hash)
- `full_name` (String)
- `is_active` (Boolean)

### 2. Repositories
- **`app/repositories/base.py`**: A generic repository template representing basic database operations.
- **`app/repositories/user_repository.py`**: Inherits from base repository, providing user-specific queries (e.g. `get_by_email`).

### 3. Services
- **`app/services/auth_service.py`**: Orchestrates password checking, encryption, JWT generation, user lookup, registration constraints (checking duplicates), and password updates.

### 4. Schemas (`app/api/schemas/auth.py`)
Pydantic schemas used for validation:
- `RegisterRequest`: Validate `email`, `password`, `full_name`
- `LoginRequest`: Validate `email`, `password`
- `TokenResponse`: Return `access_token`, `token_type`
- `UserResponse`: Return `id`, `email`, `full_name`, `is_active`
- `ChangePasswordRequest`: Validate `old_password`, `new_password`

### 5. API Routes (`app/api/routes/auth.py`)
Endpoints for authentication:
- `POST /auth/register`: Create a new user.
- `POST /auth/login`: Exchange credentials for a JWT token.
- `GET /auth/me`: Retrieve current user context (protected).
- `POST /auth/change-password`: Update password for the current user (protected).

---

## File Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   └── auth.py             # [MODIFY] Implement endpoints & inject AuthService
│   │   └── schemas/
│   │       └── auth.py             # [NEW] Move & expand request/response schemas
│   ├── repositories/
│   │   ├── base.py                 # [NEW] Generic base repository
│   │   └── user_repository.py      # [NEW] User repository database CRUD
│   ├── services/
│   │   └── auth_service.py         # [NEW] Password verification & JWT creation logic
│   └── dependencies.py             # [MODIFY] Wire AuthService & get_current_user
└── tests/
    ├── unit/
    │   └── test_services/
    │       └── test_auth_service.py # [NEW] Test AuthService business logic
    └── integration/
        └── test_auth_api.py        # [NEW] Test endpoints using FastAPI TestClient
```

---

## Security Best Practices
- **Password Protection**: Passwords must be hashed using `bcrypt` via `passlib.context.CryptContext` before storing in the database. Raw passwords must never be logged.
- **JWT Lifespan**: Signed with `HS256` and expires in 24 hours (configured in environment).
- **Endpoint Protection**: High-value/private endpoints require a valid `Authorization: Bearer <Token>` header.

---

## Verification Plan

### Automated Tests
1. **Unit Tests**:
   - `test_register_user_success`: Register a new user and confirm password hash was generated.
   - `test_register_user_duplicate_email`: Ensure registration fails with a `ConflictError` if the email is taken.
   - `test_authenticate_user_success`: Successful authentication returns user object.
   - `test_authenticate_user_invalid_password`: Fail authentication on invalid password.
   - `test_change_password_success`: Update user password successfully.
2. **Integration Tests**:
   - `test_api_register_and_login_flow`: End-to-end integration test running through registration, logging in, requesting the `/me` endpoint with the token, and updating the password.

Run all tests:
```bash
pytest
```
