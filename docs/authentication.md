# Authentication

AEVRIX supports JWT-based authentication with optional Google OAuth integration.

## Implementation

- `backend/app/auth/service.py` — Core auth service (register, login, logout, API keys, Google OAuth)
- `backend/app/auth/jwt.py` — JWT token creation and decoding
- `backend/app/auth/password.py` — Password hashing (bcrypt)
- `backend/app/auth/middleware.py` — Auth middleware for protected routes
- `backend/app/auth/models.py` — User, Role, UserSession, APIKey, AuditLog models

## JWT Authentication

1. User registers or logs in via `/api/auth/register` or `/api/auth/login`
2. Server creates a `UserSession` record with a JTI claim
3. Server returns a JWT access token (24-hour expiry)
4. Client sends token in `Authorization: Bearer <token>` header
5. Middleware validates token, checks session is active, and injects `user_id` into request state

## Google OAuth

1. Frontend initiates Google OAuth flow and obtains a Google ID token
2. Client sends token to `/api/auth/google`
3. `AuthService.google_authenticate()` handles:
   - Existing Google-linked account → login
   - Existing email/password account → link Google identity (account linking)
   - New user → create account with Google profile
4. Returns JWT token and user info

## API Keys

- Users can create scoped API keys via `/api/auth/api-keys`
- Keys are stored as SHA-256 hashes (full key shown only at creation)
- Keys support scope restrictions (e.g., `["chat"]`, `["admin"]`)
- Keys are validated via `X-API-Key` header

## Role-Based Access

Three default roles:
- **user**: Standard access (chat, projects, tasks, files, memory, workflows)
- **admin**: All user permissions + admin, users, system
- **super_admin**: Full access (`["*"]`)

Roles are assigned at registration and checked in middleware.

## Audit Logging

All auth events are logged to `audit_logs` table:
- Login success/failure
- Registration
- API key creation/revocation
- Logout
