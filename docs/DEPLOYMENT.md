# COSMOSCOPE AI — Deployment & Release Guide

## 1. Live Production Stack (Free-Tier Cloud Architecture)

COSMOSCOPE AI runs on a verified zero-cost, no-credit-card production stack:

| Service | Provider (Free Tier) | Live Endpoint / Region | Config File | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Frontend SPA | **Vercel Hobby** | https://cosmoscope-ai.vercel.app | `frontend/vercel.json` | Root directory: `frontend`, build: `npm run build`, output: `dist`, SPA rewrites |
| FastAPI Backend | **Render Free Web Service** | https://cosmoscope-ai-api.onrender.com (Oregon) | `render.yaml`, `backend/.python-version` (`3.10`) | Root directory: `backend`, runs `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/api/ready` |
| PostgreSQL DB | **Neon Free PostgreSQL** | `cosmoscope-ai` (Postgres 16, AWS US West 2) | `DATABASE_URL` env var | Persistent serverless PostgreSQL with SSL (`app/config.py` auto-normalizes `postgresql://` → `postgresql+psycopg2://`) |

---

## 2. Step-by-Step Cloud Deployment

### Step 1: Provision Neon Free PostgreSQL
1. Create a free project on Neon (`https://neon.tech`).
2. Copy the PostgreSQL connection string (`postgresql://...`) and convert scheme prefix to `postgresql+psycopg2://` for SQLAlchemy + Alembic:
   `postgresql+psycopg2://<user>:<password>@<host>/<db>?sslmode=require`

### Step 2: Deploy Backend to Render Free Web Service
1. Create a **New Web Service** (or **Blueprint** using `render.yaml`) connected to `SarvagyaX/cosmoscope-ai`.
2. Verify settings:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/api/ready`
3. Set environment variables:
   - `ENVIRONMENT=production`
   - `DATABASE_URL=<Neon SQLAlchemy URL>`
   - `JWT_SECRET_KEY=<generate with secrets.token_urlsafe(48)>`
   - `CORS_ORIGINS=<your Vercel frontend URL, e.g. https://cosmoscope-ai.vercel.app>`
   - `GEMINI_API_KEY=` *(optional; leave blank for deterministic fallback mode)*
4. Verify live endpoints:
   - `GET https://<render-service>.onrender.com/api/health` → `200 OK`
   - `GET https://<render-service>.onrender.com/api/ready` → `200 OK` (confirms Neon PostgreSQL connectivity)

### Step 3: Deploy Frontend to Vercel Hobby
1. Import `SarvagyaX/cosmoscope-ai` in Vercel (`https://vercel.com`).
2. Set **Root Directory** to `frontend` (uses `frontend/vercel.json` SPA rewrites).
3. Add Environment Variable:
   - `VITE_API_BASE_URL=https://<render-service>.onrender.com`
4. Deploy and confirm `https://<vercel-app>.vercel.app` loads and fetches `/api/system/status`.

### Step 4: Configure GitHub Actions Automated Deploy Workflow
Add the following under **GitHub Repository Settings → Secrets and variables → Actions**:
- **Secrets**:
  - `RENDER_DEPLOY_HOOK_URL`: Render service Deploy Hook URL
  - `VERCEL_DEPLOY_HOOK_URL`: Vercel project Deploy Hook URL
- **Variables**:
  - `BACKEND_PUBLIC_URL`: Public URL of the Render service (no trailing slash)
  - `FRONTEND_PUBLIC_URL`: Public URL of the Vercel deployment (no trailing slash)

`.github/workflows/deploy.yml` fails explicitly (`exit 1`) whenever any required secret or variable is missing or if `/api/ready` / frontend availability probes fail.

---

## 3. Local Docker Compose Production-Like Stack

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

- Frontend UI / API proxy: `http://localhost:5173`
- Backend API / Swagger: `http://localhost:8000/docs`
- PostgreSQL 16 persistent volume: `cosmoscope_pgdata`
- Run `docker compose down` to stop containers while preserving PostgreSQL data, or `docker compose down -v` to remove volumes.
