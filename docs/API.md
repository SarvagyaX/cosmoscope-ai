# COSMOSCOPE AI — API Reference

Interactive OpenAPI documentation is available at `GET /docs` when the backend is running.

## Health & Diagnostics
- `GET /api/health` — Liveness check.
- `GET /api/system/status` — Database status, AI mode (`gemini` vs `deterministic_fallback`), and live probe status for NASA TAP, GWOSC, and ESA Gaia TAP.

## Authentication & Preferences
- `POST /api/auth/register` — Create researcher account; returns JWT bearer token.
- `POST /api/auth/login` — Authenticate and receive JWT bearer token.
- `GET /api/auth/me` — Authenticated user profile and preferences.
- `GET /api/preferences` / `PUT /api/preferences` — Read or update cosmology model, units, and Gaia query limit.

## Scientific Archives
- `GET /api/exoplanets` — Search, filter (`method`, `year`, `min_radius`, `max_radius`, `max_period`), sort, and paginate confirmed exoplanets.
- `GET /api/exoplanets/{planet_name}` — Detailed parameters plus all sibling planets in the host system.
- `POST /api/exoplanets/compare` — Compare 2–6 exoplanets (`{ "planet_names": [...] }`).
- `GET /api/gravitational-waves/events` — Search and filter GWOSC catalog events.
- `GET /api/gravitational-waves/events/{event_id}` — Event parameters and uncertainties.
- `GET /api/gravitational-waves/events/{event_id}/waveform` — Observed 32s 4 kHz GWOSC strain slice (35–350 Hz bandpassed + FFT) when available (`data_mode="observed"`/`"cached"`), or clearly labelled `synthetic_educational` analytical model.
- `GET /api/stars` — Bounded ESA Gaia DR3 star sample (`limit <= 250`).
- `GET /api/stars/{source_id}` — Single Gaia source record.

## Cosmic Physics Laboratory
- `POST /api/physics/black-hole`
- `POST /api/physics/cosmology`
- `POST /api/physics/orbit`
- `POST /api/physics/stellar`
- `POST /api/physics/exoplanet-temperature`
- `POST /api/physics/gravitational-wave`

## AI Research & Reports (JWT Required + Ownership Enforced)
- `POST /api/research/run` — Execute LangGraph scientific workflow and persist messages + tool traces.
- `GET /api/research/history` — List user's research sessions.
- `GET /api/research/{research_id}` — Detailed session including messages and tool executions.
- `DELETE /api/research/{research_id}` — Delete owned session.
- `GET /api/research/{research_id}/report?format=markdown|pdf` — Download structured report.
- `GET /api/research/saved` / `POST /api/research/saved` / `DELETE /api/research/saved/{saved_id}` — Manage saved investigations in Research Library.
