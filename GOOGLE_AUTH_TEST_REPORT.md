# GOOGLE SIGN-IN TEST REPORT

**Date:** 2026-09-05
**Status:** NOT TESTED (requires live Google OAuth credentials)

## Test Matrix

| Test | Expected | Result |
|---|---|---|
| Google new user | Account created | NOT TESTED |
| Google existing user | Login | NOT TESTED |
| Email/password login | Login | NOT TESTED |
| Same email linking | Safe account handling | NOT TESTED |
| OAuth cancellation | Safe return | NOT TESTED |
| Invalid OAuth | Rejected | NOT TESTED |
| Logout | Session terminated | NOT TESTED |
| Protected route | Requires auth | NOT TESTED |
| Client secret exposure | None | NOT TESTED |
| Production OAuth | Works | NOT TESTED |

## Implementation Summary

### Backend Changes
- **User model** (`backend/app/auth/models.py`): Added `google_id`, `provider`, `avatar_url` fields; `hashed_password` now nullable
- **Auth service** (`backend/app/auth/service.py`): Added `google_authenticate()` and `_create_session()` methods; refactored `login()` to check for null password
- **Auth routes** (`backend/app/api/routes/auth.py`): Added `POST /api/auth/google` endpoint with cryptographic RSA signature verification against Google's public keys
- **Config** (`backend/app/core/config.py`): Added `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`
- **Database migration** (`backend/alembic/versions/a1b2c3d4e5f6_`): Adds provider, google_id, avatar_url columns

### Frontend Changes
- **AuthPage** (`frontend/src/pages/AuthPage.jsx`): Replaced placeholder GitHub SSO with real Google Identity Services (GIS) button
- **AuthContext** (`frontend/src/context/AuthContext.jsx`): Added `loginWithGoogle()` method
- **index.html**: Added Google Identity Services script
- **index.css**: Added Google button container styling

### Security
- Google ID tokens are verified cryptographically using RSA signature verification against Google's public keys (fetched from `googleapis.com/oauth2/v3/certs`)
- Issuer, audience (GOOGLE_CLIENT_ID), and expiration are validated
- `GOOGLE_CLIENT_SECRET` never reaches the frontend
- All `.env` files are gitignored

## Configuration Required

### Google Cloud Console Setup
1. Go to https://console.cloud.google.com/apis/credentials
2. Create or select a project
3. Configure OAuth consent screen
4. Create OAuth 2.0 Client ID (Web application type)
5. Set Authorized JavaScript origins:
   - Development: `http://localhost:5173`
   - Production: `https://<your-production-domain>`
6. Set Authorized redirect URIs:
   - Development: `http://localhost:5173`
   - Production: `https://<your-production-domain>`

### Environment Variables
```bash
# Backend (.env)
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret

# Frontend (.env)
VITE_GOOGLE_CLIENT_ID=your_client_id
```

## Architecture

```
User clicks "Continue with Google"
  ↓
Google Identity Services (GIS) opens Google OAuth popup
  ↓
User authenticates with Google
  ↓
GIS returns ID token to frontend
  ↓
Frontend sends token to POST /api/auth/google
  ↓
Backend verifies token cryptographically:
  - Fetches Google's public signing keys
  - Verifies RSA signature
  - Validates issuer, audience, expiration
  ↓
Backend:
  - Links Google identity to existing email account (if exists)
  OR
  - Creates new account with Google identity
  ↓
Backend creates AEVRIX JWT session
  ↓
Frontend stores token and user state
  ↓
Authenticated AEVRIX session
```

## Files Modified

| File | Change |
|---|---|
| `backend/app/auth/models.py` | Added google_id, provider, avatar_url fields |
| `backend/app/auth/service.py` | Added google_authenticate(), _create_session(); refactored login() |
| `backend/app/api/routes/auth.py` | Added POST /google endpoint with RSA verification |
| `backend/app/core/config.py` | Added GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET |
| `backend/requirements.txt` | Added cryptography>=42.0.0 |
| `backend/alembic/versions/a1b2c3d4e5f6_` | Database migration for new columns |
| `frontend/src/pages/AuthPage.jsx` | Google Sign-In button with GIS |
| `frontend/src/context/AuthContext.jsx` | Added loginWithGoogle() |
| `frontend/src/index.css` | Google button container styling |
| `frontend/index.html` | Added GIS script |
| `frontend/.env` | VITE_GOOGLE_CLIENT_ID |
| `frontend/.env.example` | VITE_GOOGLE_CLIENT_ID |
| `.env.example` | Added GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET |
| `backend/.env.example` | Added GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET |
| `docker-compose.yml` | Pass through Google OAuth env vars |

## Notes

- The backend email/password login now checks `user.hashed_password` is not None before verifying, preventing errors on Google-only accounts
- Account linking: if a user has an existing email/password account, their Google identity is linked to it rather than creating a duplicate
- Username collision handling: auto-generates unique usernames for new Google users
- The existing AEVRIX dark theme is preserved; the Google button uses `filled_black` theme
