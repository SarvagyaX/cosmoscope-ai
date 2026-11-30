# COSMOSCOPE AI — System Architecture

## Overview

COSMOSCOPE AI uses a modular client-server architecture designed for scientific reproducibility, responsive 3D rendering, and auditable AI tool execution.

## Backend Layers (`backend/app/`)

1. **API Layer (`app/api/`)**: FastAPI routers enforcing Pydantic request validation, JWT Bearer authentication, ownership checks, request payload size limits (1 MB), and safe error handling (no stack traces exposed).
2. **Service Layer (`app/services/`)**:
   - `physics_service.py`: Pure deterministic scientific computation using `astropy.constants`, `astropy.cosmology`, and `math`.
   - `nasa_service.py`, `gwosc_service.py`, `gaia_service.py`: Async `httpx` clients with timeouts, ADQL input sanitization, TTL caching (`app/utils/cache.py`), and clearly labelled reference fallbacks.
   - `report_service.py`: Markdown and ReportLab PDF report generation.
3. **Agent Layer (`app/agents/`)**:
   - `state.py`: Typed `ResearchAgentState`.
   - `tools.py`: Controlled registry of 13 Pydantic-validated scientific tools.
   - `nodes.py`: Planner, executor, validator, and synthesizer supporting optional Google Gen AI SDK (`google-genai`) and deterministic fallback.
   - `graph.py`: Bounded LangGraph `StateGraph` preventing infinite loops via `max_iterations`.
4. **Persistence Layer (`app/models/`, `alembic/`)**:
   - Entities: `User`, `UserPreference`, `ResearchSession`, `ResearchMessage`, `ResearchToolExecution`, `SavedResearch`.
   - Compatible with PostgreSQL 16 (production/Docker) and SQLite (isolated tests).

## Frontend Layers (`frontend/src/`)

- **Routing & Auth**: React Router v6 + `AuthContext` managing JWT persistence.
- **3D Visualization**: React Three Fiber (`@react-three/fiber`) + `@react-three/drei` + Three.js for interactive planetary systems (`PlanetSystem3D`) and Gaia astrometric star fields (`StarField3D`).
- **Charts**: Recharts for exoplanet parameter comparisons, GW strain/FFT spectra, and Gaia color-magnitude plots.
