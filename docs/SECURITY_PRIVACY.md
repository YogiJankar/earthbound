# EARTHBOUND — Security & Privacy Design

## Location Privacy (DPDP-Aligned Foundation)
- Location is requested **only after an explicit in-app explanation modal** ("Use Approx Location").
- Coordinates are rounded to a **~0.004° (~440m) grid** both client-side and server-side (`approximate_coord()` in `backend/app/core/security.py`).
- No continuous background tracking is performed.
- Precise player coordinates are **never** exposed to other players or advertisers.
- Turning off opt-in location storage immediately clears stored approximate coordinates (`approx_lat = NULL`, `approx_lng = NULL`).
- Full self-service **account deletion** (`DELETE /api/v1/auth/me`) permanently removes user rows, profile, preferences, tokens, and mission attempts.

## Safety Governance
- Pilot locations in Mumbai are explicitly stored as `candidate_review` with `data_origin = 'pilot_dev_seed'`.
- Restricted exclusion zones (railway corridors, active multi-lane roadways) are modelled as `is_exclusion_zone = TRUE` and visually displayed on the Earth Explorer map.
- Backend `POST /api/v1/missions/{id}/accept` rejects any mission bound to an exclusion zone.

## Auth & API Security
- Password hashing: Python stdlib `hashlib.scrypt` with random 16-byte salt and `hmac.compare_digest`.
- Tokens: HS256 JWT with `iss`, `iat`, `exp`, `jti`; single-use email verification and password reset tokens stored **SHA-256 hashed** in `auth_tokens`.
- Rate limiting: Sliding-window limiter on authentication routes.
- RBAC: Explicit role checks on `/api/v1/control/*`; regular players receive `403 Forbidden`.
- Security headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`.
- Secrets: Environment-only (`.env.example`); zero API keys exposed in frontend code.
