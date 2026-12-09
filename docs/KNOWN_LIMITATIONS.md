# COSMOSCOPE AI — Known Limitations & Scope Boundaries

1. **ESA Gaia Primary TAP Portal (`gea.esac.esa.int`)**
   - At verification time, `https://gea.esac.esa.int/tap-server/tap/sync` returned an HTML portal page (`Gaia Science Archive — DR1 Release`) rather than TAP JSON/VOTable data.
   - `backend/app/services/gaia_service.py` detects HTML responses automatically and falls back to the official European ARI-Gaia DR3 mirror (`https://gaia.ari.uni-heidelberg.de/tap/sync`) for live Gaia DR3 queries, falling back to a clearly labelled `demonstration_fallback` 13-star sample if both endpoints are unavailable.

2. **GWOSC Gravitational-Wave Strain Window**
   - Observed strain visualization fetches 32-second `4096 Hz` public `.txt.gz` time-series files (up to a 6 MB response guard) and applies a 35–350 Hz 4th-order Butterworth bandpass filter plus Hann-windowed FFT.
   - Events or detectors lacking public 32s TXT files fall back cleanly to an explicitly labelled `synthetic_educational` inspiral/ringdown model.

3. **3D Cosmic Visualizations**
   - **Exoplanets 3D**: Planetary radii, host star size, orbital semi-major axes, and angular speeds are normalized for legibility rather than rendered at true astronomical scale (`1:1`).
   - **Gaia 3D Star Field**: Displays a bounded local solar-neighborhood sample (`<= 250` stars with parallax SNR `>= 5` and `parallax > 0.1 mas`), not a full Milky Way catalog.

4. **Gemini LLM Live Execution**
   - Live Gemini API execution via `google-genai` requires supplying a user `GEMINI_API_KEY`. When unset (including CI and offline environments), the LangGraph agent operates in a deterministic Astropy/archive-grounded fallback mode (`ai_mode="deterministic_fallback"`).

5. **In-Memory Caching & Rate Limiting**
   - External archive response caching (`app/utils/cache.py`) and AI research sliding-window rate limiting (`app/utils/rate_limit.py`) run in-process in memory. Horizontal scaling across multiple backend worker processes requires sharing state in Redis.

6. **Python 3.10 Transitive Dependency Ceilings**
   - `dnspython==2.8.0` and `pillow==12.3.0` remain flagged by `pip-audit` because their upstream patched versions (`2.9.2` and `13.0.0`) require Python `>=3.11`, while this repository targets Python `3.10` locally, in `backend/Dockerfile`, and in CI. See [SECURITY.md](SECURITY.md) for exposure analysis.

7. **Free-Tier Cloud Hosting**
   - Production hosting runs on Render Free Web Service (512 MB RAM, 15-minute idle spin-down causing ~30–60s cold starts), Neon Free PostgreSQL (scale-to-zero cold wakeups), and Vercel Hobby (personal non-commercial tier), documented in [DEPLOYMENT.md](DEPLOYMENT.md).
