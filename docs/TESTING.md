# COSMOSCOPE AI — Testing & Verification Matrix

## 1. Automated Verification Summary

| Suite | Scope | Result | Environment / Mode |
| :--- | :--- | :--- | :--- |
| Backend Lint (`ruff check app tests`) | Style, imports, static lint rules | **Clean (0 errors)** | Python 3.10 |
| Backend Pytest (`pytest -v`) | Physics engine (all 6 calculators, edge cases, overflow/unit conversions), Auth/JWT/Ownership/Rate-limit (`429`), Size limit (`413`), `/api/ready`, Security headers, Agent 13-tool registry & deterministic workflow, NASA/GWOSC/Gaia fallback & live parsing | **24 passed, 0 failed** | SQLite isolated test DB, deterministic fallback mode |
| Frontend ESLint (`npm run lint`) | TypeScript + React Hooks lint rules | **Clean (0 errors)** | Node.js / ESLint 9.39.5 |
| Frontend Typecheck & Build (`npx tsc -b && npm run build`) | Strict TypeScript compilation + Vite production code-splitting (`manualChunks` + `React.lazy`) | **Clean (built cleanly)** | Vite 6.4.6 |
| Frontend Unit Tests (`npm run test`) | Dashboard, Exoplanets error handling, Physics Lab calculation, AI Research workspace + Tool Inspector, GW Observatory + Gaia route navigation, Research Library + Settings, WebGL `CanvasErrorBoundary` fallback | **7 passed, 0 failed** | Vitest 4.1.12 + Testing Library (`mocked` fetch/WebGL mocks) |
| Frontend Audit (`npm audit --audit-level=moderate`) | npm dependency tree audit | **0 vulnerabilities** | npm registry |
| Backend Audit (`pip_audit -r requirements.txt`) | Python dependency audit | **0 direct vulnerabilities**; 2 Python 3.10 transitive ceilings (`dnspython==2.8.0`, `pillow==12.3.0`; see [SECURITY.md](SECURITY.md)) | Python 3.10 |

---

## 2. Live Containerized PostgreSQL & End-to-End Browser QA

Executed against the live 3-container Docker Compose stack (`postgres:16-alpine` + FastAPI backend + Vite frontend):

- **Alembic PostgreSQL Migrations**: `alembic current` confirmed `0001_initial_schema (head)` against `PostgresqlImpl`.
- **Database Dialect Check**: `/api/ready` returned `200 OK` (`ready`) and `/api/system/status` confirmed `database_status: "connected"`, `database_dialect: "postgresql"`.
- **Restart & Volume Persistence**:
  1. Registered user, executed `/api/research/run`, saved investigation to `/api/research/saved` (`PHASE1_OK`).
  2. Ran `docker compose down` and `docker compose up -d --wait` (tearing down and recreating all containers while preserving `cosmoscope_pgdata`).
  3. Re-authenticated and verified saved report and session history persisted intact in PostgreSQL (`PHASE2_PERSISTENCE_OK`).
- **Playwright End-to-End Browser & WebGL QA**:
  - Verified headless Chrome with SwiftShader WebGL rendering across `PlanetSystem3D` (`736.7 x 360`) and `StarField3D` (`736.7 x 380`).
  - Verified live NASA Exoplanet filtering & comparison, live GWOSC `GW150914` observed bandpass-filtered strain chart (`observed` badge present), live Gaia star field, all 6 physics calculators + invalid input rejection, AI Research Workspace + Tool Inspector + Markdown & PDF downloads, Research Library filtering, Settings authentication & preferences, and logout/re-login persistence.
  - Verified **zero horizontal scroll overflow** across all 8 routes at `1920x1080`, `1440x900`, `1280x720`, `768x1024`, and `375x812` (including mobile drawer navigation), with `0` page errors and `0` 5xx server errors.

---

## 3. Running Locally

```bash
# Backend
cd backend
.\.venv\Scripts\python.exe -m ruff check app tests
.\.venv\Scripts\python.exe -m pytest -v

# Frontend
cd frontend
npm run lint
npx tsc -b
npm run test
npm run build
```
