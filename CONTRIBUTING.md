# Contributing to COSMOSCOPE AI

Thank you for contributing to COSMOSCOPE AI.

## Development Standards

1. **Scientific Rigor**: Never fabricate missing astronomical measurements or present simplified educational approximations as precision research estimates.
2. **No Hardcoded Secrets**: Always load secrets and API keys from environment variables.
3. **Deterministic Calculations**: All physical calculations must live in `backend/app/services/physics_service.py` with Astropy constants and unit tests.
4. **Code Quality & Checks**:
   - Backend: `ruff check app tests` and `pytest -v` must pass before opening a PR.
   - Frontend: `npm run lint`, `npm run test`, and `npm run build` must pass with zero errors.
5. **Scope**: Keep pull requests focused, well-documented, and covered by automated tests.
