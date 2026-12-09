# COSMOSCOPE AI

### Explore the Universe. Understand the Physics. Discover with AI.

[![CI](https://github.com/SarvagyaX/cosmoscope-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/SarvagyaX/cosmoscope-ai/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

COSMOSCOPE AI is an interactive astrophysics exploration, deterministic scientific computing, 3D visualization, and LangGraph-powered AI research platform.

---

## 1. Project Overview

COSMOSCOPE AI connects live astronomical archives, deterministic physics calculations, interactive Three.js 3D scenes, and a bounded LangGraph scientific research agent that grounds explanations in executed tools and explicit data provenance.

## 2. Main Features

- **Universe Dashboard**: Mission control overview with live archive telemetry, AI mode indicator, featured confirmed exoplanets, recent gravitational-wave catalog events, and quick actions.
- **Exoplanet Explorer**: Paginated search, discovery method/year filtering, sorting, and multi-planet comparison backed by the NASA Exoplanet Archive TAP service, paired with an interactive 3D planetary system model.
- **Gravitational Wave Observatory**: GWOSC event catalog search, parameter comparison with uncertainties, and interactive observed strain (32s `4096 Hz` GWOSC public time-series, 35–350 Hz Butterworth bandpass) + FFT frequency-domain charts, with clearly separated synthetic educational fallback when live strain is unavailable.
- **Cosmic Data Explorer (ESA Gaia DR3)**: Bounded astrometric star sample (`gaiadr3.gaia_source`), parallax SNR distance validation, color-magnitude scatter plot, and interactive 3D local neighborhood star field.
- **Cosmic Physics Laboratory**: Six deterministic Python/Astropy calculators (Schwarzschild radius, FLRW cosmological distances, Keplerian orbital mechanics, Stefan–Boltzmann stellar relations, exoplanet radiative equilibrium temperature, and binary GW inspiral).
- **AI Research Workspace**: LangGraph `StateGraph` agent with 13 Pydantic-validated scientific tools, execution timeline inspector, optional Google Gemini integration with deterministic fallback mode, persistent research history, and Research Library bookmarking.
- **Scientific Report Export**: Structured Markdown and ReportLab PDF research report downloads with methodology, tool execution records, limitations, and references.

## 3. Application Screenshots

### Universe Dashboard
![Universe Dashboard](docs/screenshots/01-dashboard.png)

### Exoplanet Explorer & 3D Planetary System
![Exoplanet Explorer 3D](docs/screenshots/02-exoplanets-3d.png)

### Gravitational Wave Observatory (Observed Strain & FFT)
![Gravitational Wave Observatory](docs/screenshots/03-gravitational-waves.png)

### Cosmic Data Explorer (ESA Gaia DR3 & 3D Star Field)
![Gaia 3D Star Field](docs/screenshots/04-gaia-3d.png)

### Cosmic Physics Laboratory
![Cosmic Physics Laboratory](docs/screenshots/05-physics-lab.png)

### AI Research Workspace & Tool Inspector
![AI Research Workspace](docs/screenshots/06-ai-research.png)

### Research Library & Settings Diagnostics
![Research Library](docs/screenshots/07-research-library.png)
![Settings and Diagnostics](docs/screenshots/08-settings.png)

## 4. Architecture Diagram

```mermaid
flowchart LR
    U[Researcher Browser\nReact + TypeScript + R3F] -->|HTTP / JSON + JWT| API[FastAPI Backend\nRouters & Middleware]
    API --> AUTH[Auth & Ownership\nJWT + bcrypt]
    API --> PHYS[Physics Engine\nAstropy + SciPy + NumPy]
    API --> ARCH[Archive Adapters\nNASA TAP / GWOSC / Gaia TAP]
    API --> AGENT[LangGraph Agent\n13 Validated Tools]
    AGENT -->|Optional| GEM[Google Gen AI SDK\nGemini]
    AGENT -->|No Key / Offline| FALL[Deterministic Fallback]
    API --> RPT[Report Builder\nMarkdown & PDF]
    API --> DB[(PostgreSQL / SQLAlchemy\nAlembic Migrations)]
```

## 5. Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, React Router v7, Three.js, React Three Fiber, Drei, Recharts, Lucide Icons, Vitest, ESLint, Prettier.
- **Backend**: Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PostgreSQL (`psycopg2-binary`), PyJWT, bcrypt, NumPy, SciPy, Astropy, ReportLab, Pytest, Ruff.
- **Agentic AI**: LangGraph (`StateGraph`), `langchain-core`, Google Gen AI SDK (`google-genai`), deterministic fallback planner/synthesizer.
- **Infrastructure & CI/CD**: Docker, Docker Compose, PostgreSQL 16, GitHub Actions (`.github/workflows/ci.yml`, `.github/workflows/deploy.yml`).

## 6. Local Installation

Prerequisites: Python 3.10+, Node.js 20+, and PostgreSQL 15+ (or SQLite for quick local testing).

```bash
cp .env.example .env
# Optional for local dev without PostgreSQL: set DATABASE_URL=sqlite:///./cosmoscope_local.db in .env

# 1. Backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. OpenAPI Swagger docs are at `http://localhost:8000/docs`.

*(If host port `8000` is already in use, start Uvicorn on `--port 8010` and set `VITE_API_PROXY_TARGET=http://127.0.0.1:8010` before `npm run dev`.)*

## 7. Docker Setup

```bash
cp .env.example .env
docker compose up --build
```

Host ports are configurable via `.env` (`FRONTEND_HOST_PORT`, `BACKEND_HOST_PORT`, `POSTGRES_HOST_PORT`) while internal container networking remains fixed. PostgreSQL data persists in the `cosmoscope_pgdata` volume.

## 8. Live Production Deployment & Cloud Architecture

COSMOSCOPE AI is deployed live on a zero-cost, persistent cloud stack:

- **Live Frontend (Vercel Hobby)**: https://cosmoscope-ai.vercel.app
- **Live Backend API (Render Free Web Service)**: https://cosmoscope-ai-api.onrender.com
- **API Readiness & OpenAPI Docs**: https://cosmoscope-ai-api.onrender.com/api/ready · https://cosmoscope-ai-api.onrender.com/docs

| Layer | Provider (Free Tier) | Configuration | Status |
| :--- | :--- | :--- | :--- |
| Frontend SPA | Vercel Hobby (Free) | `frontend/vercel.json` + `VITE_API_BASE_URL` | **Live (Production Verified)** |
| FastAPI Backend | Render Free Web Service | `render.yaml` + `.python-version` (`3.10`) | **Live (Production Verified)** |
| PostgreSQL DB | Neon Free PostgreSQL (AWS US West 2) | SSL Direct URL (`DATABASE_URL`) + Alembic | **Live (Production Verified)** |

Automated CI/CD via [deploy.yml](.github/workflows/deploy.yml) is configured with `RENDER_DEPLOY_HOOK_URL`, `VERCEL_DEPLOY_HOOK_URL`, `BACKEND_PUBLIC_URL`, and `FRONTEND_PUBLIC_URL` in GitHub Repository Secrets/Variables, triggering Render and Vercel deployments after CI passes and verifying live `/api/ready` + frontend HTTP 200 responses. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for setup details.

## 9. Environment Variables

See `.env.example` for all supported variables:
- `DATABASE_URL`: PostgreSQL or SQLite SQLAlchemy URL.
- `JWT_SECRET_KEY`: Signing secret for JWTs.
- `GEMINI_API_KEY`: Optional Google Gemini API key (leave empty for deterministic fallback mode).
- `GEMINI_MODEL`: Default `gemini-2.5-flash`.
- `CORS_ORIGINS`: Comma-separated allowed frontend origins.
- `NASA_TAP_URL`, `GWOSC_API_URL`, `GAIA_TAP_URL`, `GAIA_MIRROR_TAP_URL`.
- `FRONTEND_HOST_PORT`, `BACKEND_HOST_PORT`, `POSTGRES_HOST_PORT`.

## 10. Scientific Data Sources

- **NASA Exoplanet Archive**: `https://exoplanetarchive.ipac.caltech.edu/TAP/sync` (`pscomppars` table).
- **GWOSC (Gravitational Wave Open Science Center)**: `https://gwosc.org/eventapi/json/GWTC` and `https://gwosc.org/api/v2/` (catalog parameters + 32s 4 kHz public `.txt.gz` strain time-series).
- **ESA Gaia DR3 Archive**: Primary `https://gea.esac.esa.int/tap-server/tap/sync` with automatic fallback to official European mirror `https://gaia.ari.uni-heidelberg.de/tap/sync` (`gaiadr3.gaia_source`), and curated local demonstration fallback when both TAP endpoints are unreachable.

## 11. AI Agent Workflow

The LangGraph agent runs a bounded `StateGraph`:
`classify_and_plan` → `execute_tools` → `validate_and_decide` → (optional bounded follow-up, max 2 iterations) → `synthesize_answer`.
All 13 tools validate inputs strictly with Pydantic and never expose `eval` or arbitrary code execution.

## 12. Physics Formulas and Assumptions

See [docs/SCIENTIFIC_METHODS.md](docs/SCIENTIFIC_METHODS.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## 13. API Documentation

Interactive OpenAPI docs: `http://localhost:8000/docs` · Full reference: [docs/API.md](docs/API.md).

## 14. Testing and CI/CD

```bash
# Backend
cd backend && ruff check app tests && pytest -v

# Frontend
cd frontend && npm run lint && npx tsc -b && npm run test && npm run build
```

Detailed test coverage and verification evidence: [docs/TESTING.md](docs/TESTING.md) · Deployment guide: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

GitHub Actions workflows:
- [ci.yml](.github/workflows/ci.yml): Runs ESLint, TypeScript check, Vitest, Vite production build, Ruff, Pytest (deterministic fallback mode), Docker Compose validation/build, and dependency audits on pushes/PRs to `main`.
- [deploy.yml](.github/workflows/deploy.yml): Runs after successful CI on `main`; requires `RENDER_DEPLOY_HOOK_URL`, `VERCEL_DEPLOY_HOOK_URL`, `BACKEND_PUBLIC_URL`, and `FRONTEND_PUBLIC_URL` (fails visibly if unconfigured) and verifies live readiness & frontend availability.

## 15. Security Considerations

See [docs/SECURITY.md](docs/SECURITY.md) for the full threat model and dependency audit details:
- Secrets and API keys are never hardcoded or committed (`.env` is gitignored).
- Passwords hashed with `bcrypt` (12 rounds); sessions secured with signed JWT Bearer tokens.
- Per-user ownership enforcement (`403 Forbidden` on cross-user access) on research sessions, saved items, and report exports.
- Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`), 1 MB request payload limit middleware, and sliding-window rate limiting on `/api/research/run`.
- Strict ADQL input sanitization and allowlisted sort fields on TAP queries.

## 16. Known Limitations

See [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) for full details. Key items:

- **ESA Gaia Primary TAP Portal**: At verification time, `gea.esac.esa.int/tap-server/tap/sync` returned an HTML portal page (`Gaia Science Archive — DR1 Release`); `gaia_service.py` transparently falls back to the official ARI-Gaia DR3 TAP mirror (`gaia.ari.uni-heidelberg.de/tap/sync`) for live Gaia DR3 queries.
- **GWOSC Strain Window**: Retrieves 32s 4 kHz public `.txt.gz` files (capped at 6 MB) and applies a 35–350 Hz Butterworth bandpass filter; if a specific event/detector lacks a 32s TXT file, the UI switches to a clearly labelled `synthetic_educational` analytical model.
- **3D Visualizations**: Exoplanet orbital radii, planet radii, and speeds are normalized for legibility; the Gaia 3D map plots a bounded local sample (`<= 250` stars, parallax SNR ≥ 5), not a complete Milky Way map.
- **Gemini Live API**: Tested and verified in deterministic fallback mode; live Gemini LLM calls require supplying `GEMINI_API_KEY`.

## 17. Free-Tier Hosting Limitations

- **Render Free Web Service**: 512 MB RAM, 750 hours/month, spins down after 15 minutes of inactivity causing ~30–60s cold starts on the first request.
- **Neon Free PostgreSQL**: 1 GB storage per project, 100 CU-hours/month, scales to zero with ~300–500ms cold start. (Used instead of Render's free Postgres add-on, which expires after 30 days.)
- **Vercel Hobby**: 100 GB/month bandwidth, personal non-commercial use only.
