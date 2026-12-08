"""ESA Gaia DR3 TAP service with official mirror fallback and bounded queries."""

import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import get_settings
from app.schemas.stars import GaiaStarListResponse, GaiaStarRecord
from app.utils.cache import archive_cache
from app.utils.http import get_with_retry

_SAFE_RE = re.compile(r"[^A-Za-z0-9\s\-\+\.]")

# Curated bright nearby star reference dataset (Gaia DR3 / Hipparcos astrometry)
# Used ONLY when both ESA Gaia primary TAP and official ARI-Gaia TAP mirror are unreachable.
DEMONSTRATION_GAIA_STARS: List[Dict[str, Any]] = [
    {
        "source_id": "2947050466531873024",
        "designation": "Sirius A",
        "ra": 101.287155,
        "dec": -16.716116,
        "parallax": 379.21,
        "parallax_error": 1.58,
        "pmra": -546.01,
        "pmdec": -1223.07,
        "phot_g_mean_mag": -1.46,
        "bp_rp": 0.01,
        "teff_gspphot": 9940.0,
    },
    {
        "source_id": "5853498713190525696",
        "designation": "Proxima Centauri (Gaia DR3)",
        "ra": 217.392321,
        "dec": -62.676075,
        "parallax": 768.0665,
        "parallax_error": 0.0499,
        "pmra": -3781.74,
        "pmdec": 769.46,
        "phot_g_mean_mag": 8.98,
        "bp_rp": 3.79,
        "teff_gspphot": 2992.0,
    },
    {
        "source_id": "4472832130942575872",
        "designation": "Barnard's Star",
        "ra": 269.448503,
        "dec": 4.739420,
        "parallax": 546.9759,
        "parallax_error": 0.0401,
        "pmra": -801.55,
        "pmdec": 10362.39,
        "phot_g_mean_mag": 8.19,
        "bp_rp": 2.83,
        "teff_gspphot": 3223.0,
    },
    {
        "source_id": "2091177593842453120",
        "designation": "Vega (Alpha Lyrae)",
        "ra": 279.234735,
        "dec": 38.783689,
        "parallax": 130.23,
        "parallax_error": 0.36,
        "pmra": 200.94,
        "pmdec": 286.23,
        "phot_g_mean_mag": 0.03,
        "bp_rp": 0.00,
        "teff_gspphot": 9602.0,
    },
    {
        "source_id": "3139847906304421632",
        "designation": "Procyon A",
        "ra": 114.825498,
        "dec": 5.224988,
        "parallax": 284.56,
        "parallax_error": 1.26,
        "pmra": -714.59,
        "pmdec": -1036.80,
        "phot_g_mean_mag": 0.34,
        "bp_rp": 0.54,
        "teff_gspphot": 6530.0,
    },
    {
        "source_id": "4293770528823390976",
        "designation": "Altair (Alpha Aquilae)",
        "ra": 297.695827,
        "dec": 8.868321,
        "parallax": 194.95,
        "parallax_error": 0.57,
        "pmra": 536.23,
        "pmdec": 385.29,
        "phot_g_mean_mag": 0.76,
        "bp_rp": 0.27,
        "teff_gspphot": 7550.0,
    },
    {
        "source_id": "2452378776434477184",
        "designation": "Tau Ceti",
        "ra": 26.017014,
        "dec": -15.937480,
        "parallax": 273.8097,
        "parallax_error": 0.1701,
        "pmra": -1721.73,
        "pmdec": 854.96,
        "phot_g_mean_mag": 3.29,
        "bp_rp": 0.85,
        "teff_gspphot": 5344.0,
    },
    {
        "source_id": "5164707970261890560",
        "designation": "Epsilon Eridani",
        "ra": 53.232685,
        "dec": -9.458262,
        "parallax": 310.5773,
        "parallax_error": 0.1355,
        "pmra": -974.76,
        "pmdec": 20.88,
        "phot_g_mean_mag": 3.47,
        "bp_rp": 1.07,
        "teff_gspphot": 5084.0,
    },
    {
        "source_id": "1872046609345556480",
        "designation": "61 Cygni A",
        "ra": 316.724801,
        "dec": 38.749417,
        "parallax": 285.9949,
        "parallax_error": 0.0598,
        "pmra": 4164.17,
        "pmdec": 3249.99,
        "phot_g_mean_mag": 4.78,
        "bp_rp": 1.44,
        "teff_gspphot": 4374.0,
    },
    {
        "source_id": "2635476908753563008",
        "designation": "TRAPPIST-1 Host",
        "ra": 346.622382,
        "dec": -5.041398,
        "parallax": 80.4512,
        "parallax_error": 0.1211,
        "pmra": 930.88,
        "pmdec": -479.40,
        "phot_g_mean_mag": 16.47,
        "bp_rp": 4.86,
        "teff_gspphot": 2566.0,
    },
    {
        "source_id": "3865554496076715776",
        "designation": "Wolf 359",
        "ra": 164.120270,
        "dec": 7.014658,
        "parallax": 415.1794,
        "parallax_error": 0.0684,
        "pmra": -3866.34,
        "pmdec": -2699.21,
        "phot_g_mean_mag": 11.04,
        "bp_rp": 4.18,
        "teff_gspphot": 2800.0,
    },
    {
        "source_id": "4065180753794976256",
        "designation": "Fomalhaut",
        "ra": 344.412693,
        "dec": -29.622237,
        "parallax": 129.81,
        "parallax_error": 0.47,
        "pmra": 328.95,
        "pmdec": -164.67,
        "phot_g_mean_mag": 1.16,
        "bp_rp": 0.11,
        "teff_gspphot": 8590.0,
    },
    {
        "source_id": "3802591502216472064",
        "designation": "Lalande 21185",
        "ra": 165.834142,
        "dec": 35.969880,
        "parallax": 392.7529,
        "parallax_error": 0.0321,
        "pmra": -580.06,
        "pmdec": -4776.59,
        "phot_g_mean_mag": 6.55,
        "bp_rp": 2.21,
        "teff_gspphot": 3547.0,
    },
    {
        "source_id": "3451205784592023168",
        "designation": "Kapteyn's Star",
        "ra": 77.919092,
        "dec": -45.018412,
        "parallax": 254.1986,
        "parallax_error": 0.0243,
        "pmra": 6491.15,
        "pmdec": -5708.61,
        "phot_g_mean_mag": 7.98,
        "bp_rp": 2.13,
        "teff_gspphot": 3570.0,
    },
    {
        "source_id": "391378823426382080",
        "designation": "Kepler-186 Host",
        "ra": 298.652692,
        "dec": 43.955017,
        "parallax": 5.6031,
        "parallax_error": 0.0184,
        "pmra": 2.61,
        "pmdec": 11.42,
        "phot_g_mean_mag": 14.35,
        "bp_rp": 1.88,
        "teff_gspphot": 3755.0,
    },
    {
        "source_id": "1694401007339990784",
        "designation": "Arcturus (Alpha Boötis)",
        "ra": 213.915300,
        "dec": 19.182409,
        "parallax": 88.83,
        "parallax_error": 0.54,
        "pmra": -1093.39,
        "pmdec": -2000.06,
        "phot_g_mean_mag": -0.31,
        "bp_rp": 1.38,
        "teff_gspphot": 4286.0,
    },
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _build_star_record(row: Dict[str, Any]) -> GaiaStarRecord:
    ra = float(row["ra"])
    dec = float(row["dec"])
    plx = float(row["parallax"]) if row.get("parallax") is not None else None
    plx_err = float(row["parallax_error"]) if row.get("parallax_error") is not None else None

    dist_pc: Optional[float] = None
    dist_valid = False
    dist_note = "Parallax unavailable or non-positive"
    x = y = z = None

    if plx is not None and plx > 0:
        snr_ok = True if not plx_err or plx_err <= 0 else (plx / plx_err) >= 5.0
        if snr_ok:
            dist_pc = 1000.0 / plx
            dist_valid = True
            dist_note = "Inverted parallax d = 1000 / parallax (mas) with SNR >= 5"
            ra_rad = math.radians(ra)
            dec_rad = math.radians(dec)
            x = round(dist_pc * math.cos(dec_rad) * math.cos(ra_rad), 4)
            y = round(dist_pc * math.cos(dec_rad) * math.sin(ra_rad), 4)
            z = round(dist_pc * math.sin(dec_rad), 4)
        else:
            dist_note = "Parallax SNR < 5; direct 1/parallax inversion omitted as unreliable"

    source_id = str(row.get("source_id", ""))
    designation = str(row.get("designation") or f"Gaia DR3 {source_id}")

    return GaiaStarRecord(
        source_id=source_id,
        designation=designation,
        ra=ra,
        dec=dec,
        parallax=plx,
        parallax_error=plx_err,
        pmra=float(row["pmra"]) if row.get("pmra") is not None else None,
        pmdec=float(row["pmdec"]) if row.get("pmdec") is not None else None,
        phot_g_mean_mag=float(row["phot_g_mean_mag"]) if row.get("phot_g_mean_mag") is not None else None,
        bp_rp=float(row["bp_rp"]) if row.get("bp_rp") is not None else None,
        teff_gspphot=float(row["teff_gspphot"]) if row.get("teff_gspphot") is not None else None,
        distance_pc=round(dist_pc, 4) if dist_pc is not None else None,
        distance_valid=dist_valid,
        distance_note=dist_note,
        cartesian_x_pc=x,
        cartesian_y_pc=y,
        cartesian_z_pc=z,
    )


def _parse_tap_json(payload: Any) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict):
        return []
    metadata = payload.get("metadata", [])
    data_rows = payload.get("data", [])
    if not isinstance(data_rows, list) or not data_rows:
        return []
    if isinstance(data_rows[0], dict):
        return data_rows
    if metadata and isinstance(data_rows[0], list):
        cols = [m.get("name") for m in metadata]
        return [dict(zip(cols, r)) for r in data_rows]
    return []


async def _query_single_tap(url: str, adql: str, timeout: float) -> Tuple[List[Dict[str, Any]], bool]:
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await get_with_retry(
                client,
                url,
                params={
                    "REQUEST": "doQuery",
                    "LANG": "ADQL",
                    "FORMAT": "json",
                    "QUERY": adql,
                },
                headers={"Accept": "application/json"},
                retries=1,
            )
            resp.raise_for_status()
            ct = resp.headers.get("content-type", "").lower()
            if "html" in ct:
                return [], False
            parsed = _parse_tap_json(resp.json())
            if parsed:
                return parsed, True
    except Exception:
        pass
    return [], False


async def _query_gaia_tap(adql: str) -> Tuple[List[Dict[str, Any]], str]:
    """Query ESA Gaia TAP primary, falling back to official ARI-Gaia DR3 TAP mirror."""
    settings = get_settings()
    rows, ok = await _query_single_tap(settings.gaia_tap_url, adql, settings.external_api_timeout_seconds)
    if ok and rows:
        return rows, "ESA Gaia DR3 TAP Archive (gaiadr3.gaia_source)"

    if settings.gaia_mirror_tap_url:
        rows_m, ok_m = await _query_single_tap(
            settings.gaia_mirror_tap_url, adql, settings.external_api_timeout_seconds
        )
        if ok_m and rows_m:
            return rows_m, "ESA Gaia DR3 via ARI-Gaia TAP Mirror (gaiadr3.gaia_source)"

    return [], ""


async def search_gaia_stars(
    search: Optional[str] = None,
    max_mag: Optional[float] = 10.0,
    min_parallax: Optional[float] = 5.0,
    limit: int = 80,
) -> GaiaStarListResponse:
    """Query a bounded sample of ESA Gaia DR3 stars or demonstration fallback dataset."""
    bounded_limit = max(10, min(limit, 250))
    cache_key = f"gaia:stars:{search}:{max_mag}:{min_parallax}:{bounded_limit}"
    cached = archive_cache.get(cache_key)
    if cached is not None:
        return cached.model_copy(update={"source_status": "cached_reference"})

    where_clauses = ["parallax > 0", "parallax_over_error > 5"]
    if min_parallax is not None:
        where_clauses.append(f"parallax >= {float(min_parallax)}")
    if max_mag is not None:
        where_clauses.append(f"phot_g_mean_mag <= {float(max_mag)}")
    if search:
        clean_q = _SAFE_RE.sub("", search).strip()
        if clean_q.isdigit():
            where_clauses.append(f"source_id = {clean_q}")

    adql = (
        f"SELECT TOP {bounded_limit} source_id, ra, dec, parallax, parallax_error, "
        f"pmra, pmdec, phot_g_mean_mag, bp_rp, teff_gspphot "
        f"FROM gaiadr3.gaia_source WHERE {' AND '.join(where_clauses)} "
        f"ORDER BY phot_g_mean_mag ASC"
    )

    rows, source_label = await _query_gaia_tap(adql)
    if rows and source_label:
        records = [_build_star_record(r) for r in rows]
        resp = GaiaStarListResponse(
            items=records,
            total=len(records),
            source=source_label,
            source_status="live",
            retrieved_at=_now_iso(),
            coordinate_assumptions=(
                "3D heliocentric ICRS Cartesian coordinates (x, y, z) in parsecs derived from "
                "d = 1000 / parallax (mas) for stars with parallax_over_error >= 5. "
                "Represents a small local solar-neighborhood sample, not a full Milky Way map."
            ),
        )
        archive_cache.set(cache_key, resp, ttl_seconds=get_settings().cache_ttl_seconds)
        return resp

    # Demonstration fallback
    filtered = list(DEMONSTRATION_GAIA_STARS)
    if search:
        q = search.lower().strip()
        filtered = [
            s
            for s in filtered
            if q in s["designation"].lower() or q in str(s["source_id"]).lower()
        ]
    if max_mag is not None:
        filtered = [s for s in filtered if s["phot_g_mean_mag"] <= max_mag]
    if min_parallax is not None:
        filtered = [s for s in filtered if s["parallax"] >= min_parallax]

    records = [_build_star_record(r) for r in filtered[:bounded_limit]]
    return GaiaStarListResponse(
        items=records,
        total=len(records),
        source="ESA Gaia DR3 (Bundled Nearby-Star Demonstration Dataset)",
        source_status="demonstration_fallback",
        retrieved_at=_now_iso(),
        coordinate_assumptions=(
            "3D heliocentric ICRS Cartesian coordinates (x, y, z) in parsecs derived from "
            "d = 1000 / parallax (mas). Demonstration dataset used because Gaia TAP services were unreachable; "
            "this is a small local sample, not a complete Milky Way map."
        ),
        note=(
            "Live Gaia TAP services were unreachable; serving curated nearby-star astrometric demonstration records."
        ),
    )


async def get_gaia_star(source_id: str) -> Optional[GaiaStarRecord]:
    """Retrieve a single star by Gaia source_id."""
    clean_id = _SAFE_RE.sub("", source_id).strip()
    if clean_id.isdigit():
        adql = (
            "SELECT TOP 1 source_id, ra, dec, parallax, parallax_error, "
            "pmra, pmdec, phot_g_mean_mag, bp_rp, teff_gspphot "
            f"FROM gaiadr3.gaia_source WHERE source_id = {clean_id}"
        )
        rows, _ = await _query_gaia_tap(adql)
        if rows:
            return _build_star_record(rows[0])

    for star in DEMONSTRATION_GAIA_STARS:
        if star["source_id"] == source_id or star["designation"].lower() == source_id.lower():
            return _build_star_record(star)
    return None
