# COSMOSCOPE AI — Security Architecture & Dependency Audit

## 1. Threat Model & Controls

### Authentication & Authorization
- **Password Hashing**: `bcrypt` with cost factor 12 (`backend/app/core/security.py`). Passwords require minimum 8 characters via Pydantic schema validation (`RegisterRequest`).
- **JWT Sessions**: HS256 signed JWTs via `PyJWT==2.15.1` with explicit `exp` and `iat` claims.
- **Production Secret Warning**: `app/main.py` logs a `CRITICAL` error if `ENVIRONMENT=production` starts with the default development `JWT_SECRET_KEY`.
- **Ownership Isolation**: All research session reads, deletes, saved library items, and Markdown/PDF report downloads verify `session.user_id == current_user.id` and return `403 Forbidden` on cross-user access (`backend/app/api/research.py`).

### HTTP, CORS & Payload Controls
- **Security Headers**: `security_and_size_middleware` injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin` on every API response.
- **Request Size Enforcement**: Requests with `Content-Length > MAX_REQUEST_SIZE_BYTES` (default `1048576` = 1 MB) return `413 Payload Too Large`; malformed `Content-Length` headers return `400 Bad Request`.
- **CORS Allowlist**: Explicit origin list via `CORS_ORIGINS`; restricted to `GET`, `POST`, `PUT`, `DELETE`, `OPTIONS` and `Authorization`, `Content-Type` headers.
- **Rate Limiting**: In-memory sliding-window limiter (`research_rate_limiter`) caps `/api/research/run` per authenticated user ID (`RESEARCH_RATE_LIMIT_PER_MINUTE`, default `20`, returning `429 Too Many Requests`). Note: for multi-worker deployments, move state to Redis.

### Input & Query Safety
- **No SQL Injection / ADQL Injection**: Database operations use SQLAlchemy ORM parameterized queries; external TAP ADQL queries sanitize user strings (stripping/rejecting quote characters and unsafe tokens) and restrict `sort_by` via strict allowlists.
- **No Arbitrary Code Execution**: The LangGraph AI agent invokes only the 13 Pydantic-validated functions registered in `app/agents/tools.py` (no `eval`, `exec`, or shell execution).
- **Safe Error Handling**: Unhandled exceptions are logged server-side and return generic `500 Internal Server Error` JSON without stack traces or internal secrets.

### Secrets Hygiene
- `.env` and `*.db` files are gitignored.
- No API keys or credentials exist in tracked files; `.env.example` contains placeholder values only.

---

## 2. Dependency Vulnerability Remediation

### Frontend (`frontend/package.json`)
- Remediated all high/moderate advisories via `npm audit fix` and upgraded `vite` (`^6.4.4`), `vitest` (`^4.1.11`), `react-router-dom` (`^7.18.2`), `postcss` (`^8.5.34`), `@react-three/drei` (`^9.122.0`), `eslint` (`^9.39.5`), and `typescript-eslint` (`^8.75.0`).
- **Verification**: `npm audit --audit-level=moderate` reports **0 vulnerabilities**.
- **CI Enforcement**: `.github/workflows/ci.yml` runs `npm audit --audit-level=high` cleanly without `|| true`.

### Backend (`backend/requirements.txt`)
- Upgraded core packages cleanly in `backend/.venv` and `backend/requirements.txt`:
  - `fastapi==0.162.5` (with `starlette==1.7.0`)
  - `pydantic==2.14.4` (with `pydantic_core==2.50.5`)
  - `PyJWT==2.15.1`
  - `langgraph==1.2.25`, `langchain-core==1.7.7`, `langgraph-checkpoint==4.3.2`, `langgraph-sdk==0.4.14`, `langsmith==0.14.17`
  - `google-genai==2.33.0`
  - `pytest==9.0.3`, `pytest-asyncio==1.3.0`
- **Residual Python 3.10 Transitive Package Ceilings** (`pip_audit -r backend/requirements.txt`):
  - `dnspython==2.8.0` (transitive dependency of `email-validator==2.2.0`; patched versions `2.9.0`/`2.9.2` require Python `>=3.11`). Risk exposure in COSMOSCOPE AI is limited to syntax/MX validation on user registration emails if enabled.
  - `pillow==12.3.0` (transitive dependency of `reportlab==4.2.5`; patched version `13.0.0` requires Python `>=3.11`). COSMOSCOPE AI generates deterministic PDF text/tables in ReportLab and does not accept untrusted user image uploads for Pillow decoding.
  - Mitigation path: upgrading the container and CI runtime baseline from Python `3.10` to Python `3.11+` allows unblocking `dnspython>=2.9.2` and `pillow>=13.0.0`.
