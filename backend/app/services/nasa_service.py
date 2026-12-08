"""NASA Exoplanet Archive TAP service with caching and honest reference fallback."""

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import get_settings
from app.schemas.exoplanets import (
    ExoplanetCompareResponse,
    ExoplanetDetailResponse,
    ExoplanetListResponse,
    ExoplanetRecord,
)
from app.utils.cache import archive_cache
from app.utils.http import get_with_retry

_SAFE_QUERY_RE = re.compile(r"[^A-Za-z0-9\s\-\+\.]")

ALLOWED_SORT_COLUMNS = {
    "pl_name": "pl_name",
    "pl_rade": "pl_rade",
    "pl_bmasse": "pl_bmasse",
    "pl_orbper": "pl_orbper",
    "sy_dist": "sy_dist",
    "disc_year": "disc_year",
}

# Real confirmed exoplanet reference records (NASA Exoplanet Archive pscomppars)
# Used ONLY when the live NASA TAP endpoint is unreachable or times out.
REFERENCE_EXOPLANETS: List[Dict[str, Any]] = [
    {
        "pl_name": "TRAPPIST-1 b",
        "hostname": "TRAPPIST-1",
        "discoverymethod": "Transit",
        "disc_year": 2016,
        "pl_rade": 1.116,
        "pl_bmasse": 1.374,
        "pl_orbper": 1.510826,
        "pl_orbsmax": 0.01154,
        "pl_orbeccen": 0.00622,
        "pl_eqt": 400.0,
        "st_teff": 2566.0,
        "st_rad": 0.1192,
        "st_mass": 0.0898,
        "sy_dist": 12.43,
        "ra": 346.622,
        "dec": -5.041,
    },
    {
        "pl_name": "TRAPPIST-1 c",
        "hostname": "TRAPPIST-1",
        "discoverymethod": "Transit",
        "disc_year": 2016,
        "pl_rade": 1.097,
        "pl_bmasse": 1.308,
        "pl_orbper": 2.421937,
        "pl_orbsmax": 0.01580,
        "pl_orbeccen": 0.00654,
        "pl_eqt": 342.0,
        "st_teff": 2566.0,
        "st_rad": 0.1192,
        "st_mass": 0.0898,
        "sy_dist": 12.43,
        "ra": 346.622,
        "dec": -5.041,
    },
    {
        "pl_name": "TRAPPIST-1 d",
        "hostname": "TRAPPIST-1",
        "discoverymethod": "Transit",
        "disc_year": 2017,
        "pl_rade": 0.788,
        "pl_bmasse": 0.388,
        "pl_orbper": 4.049219,
        "pl_orbsmax": 0.02227,
        "pl_orbeccen": 0.00837,
        "pl_eqt": 288.0,
        "st_teff": 2566.0,
        "st_rad": 0.1192,
        "st_mass": 0.0898,
        "sy_dist": 12.43,
        "ra": 346.622,
        "dec": -5.041,
    },
    {
        "pl_name": "TRAPPIST-1 e",
        "hostname": "TRAPPIST-1",
        "discoverymethod": "Transit",
        "disc_year": 2017,
        "pl_rade": 0.920,
        "pl_bmasse": 0.692,
        "pl_orbper": 6.101013,
        "pl_orbsmax": 0.02925,
        "pl_orbeccen": 0.00510,
        "pl_eqt": 251.0,
        "st_teff": 2566.0,
        "st_rad": 0.1192,
        "st_mass": 0.0898,
        "sy_dist": 12.43,
        "ra": 346.622,
        "dec": -5.041,
    },
    {
        "pl_name": "TRAPPIST-1 f",
        "hostname": "TRAPPIST-1",
        "discoverymethod": "Transit",
        "disc_year": 2017,
        "pl_rade": 1.045,
        "pl_bmasse": 1.039,
        "pl_orbper": 9.207540,
        "pl_orbsmax": 0.03849,
        "pl_orbeccen": 0.01007,
        "pl_eqt": 219.0,
        "st_teff": 2566.0,
        "st_rad": 0.1192,
        "st_mass": 0.0898,
        "sy_dist": 12.43,
        "ra": 346.622,
        "dec": -5.041,
    },
    {
        "pl_name": "TRAPPIST-1 g",
        "hostname": "TRAPPIST-1",
        "discoverymethod": "Transit",
        "disc_year": 2017,
        "pl_rade": 1.129,
        "pl_bmasse": 1.321,
        "pl_orbper": 12.352446,
        "pl_orbsmax": 0.04683,
        "pl_orbeccen": 0.00208,
        "pl_eqt": 199.0,
        "st_teff": 2566.0,
        "st_rad": 0.1192,
        "st_mass": 0.0898,
        "sy_dist": 12.43,
        "ra": 346.622,
        "dec": -5.041,
    },
    {
        "pl_name": "TRAPPIST-1 h",
        "hostname": "TRAPPIST-1",
        "discoverymethod": "Transit",
        "disc_year": 2017,
        "pl_rade": 0.755,
        "pl_bmasse": 0.326,
        "pl_orbper": 18.767953,
        "pl_orbsmax": 0.06189,
        "pl_orbeccen": 0.00567,
        "pl_eqt": 173.0,
        "st_teff": 2566.0,
        "st_rad": 0.1192,
        "st_mass": 0.0898,
        "sy_dist": 12.43,
        "ra": 346.622,
        "dec": -5.041,
    },
    {
        "pl_name": "Proxima Cen b",
        "hostname": "Proxima Cen",
        "discoverymethod": "Radial Velocity",
        "disc_year": 2016,
        "pl_rade": None,
        "pl_bmasse": 1.07,
        "pl_orbper": 11.186,
        "pl_orbsmax": 0.04856,
        "pl_orbeccen": 0.02,
        "pl_eqt": 234.0,
        "st_teff": 2900.0,
        "st_rad": 0.141,
        "st_mass": 0.122,
        "sy_dist": 1.301,
        "ra": 217.392,
        "dec": -62.676,
    },
    {
        "pl_name": "Kepler-186 f",
        "hostname": "Kepler-186",
        "discoverymethod": "Transit",
        "disc_year": 2014,
        "pl_rade": 1.17,
        "pl_bmasse": None,
        "pl_orbper": 129.9441,
        "pl_orbsmax": 0.432,
        "pl_orbeccen": 0.04,
        "pl_eqt": 188.0,
        "st_teff": 3755.0,
        "st_rad": 0.523,
        "st_mass": 0.544,
        "sy_dist": 178.5,
        "ra": 298.653,
        "dec": 43.955,
    },
    {
        "pl_name": "Kepler-22 b",
        "hostname": "Kepler-22",
        "discoverymethod": "Transit",
        "disc_year": 2011,
        "pl_rade": 2.1,
        "pl_bmasse": None,
        "pl_orbper": 289.8623,
        "pl_orbsmax": 0.849,
        "pl_orbeccen": None,
        "pl_eqt": 262.0,
        "st_teff": 5518.0,
        "st_rad": 0.979,
        "st_mass": 0.97,
        "sy_dist": 190.0,
        "ra": 289.217,
        "dec": 47.884,
    },
    {
        "pl_name": "51 Peg b",
        "hostname": "51 Peg",
        "discoverymethod": "Radial Velocity",
        "disc_year": 1995,
        "pl_rade": None,
        "pl_bmasse": 146.2,
        "pl_orbper": 4.230785,
        "pl_orbsmax": 0.0527,
        "pl_orbeccen": 0.013,
        "pl_eqt": 1284.0,
        "st_teff": 5793.0,
        "st_rad": 1.237,
        "st_mass": 1.12,
        "sy_dist": 15.46,
        "ra": 344.367,
        "dec": 20.769,
    },
    {
        "pl_name": "HD 209458 b",
        "hostname": "HD 209458",
        "discoverymethod": "Radial Velocity",
        "disc_year": 1999,
        "pl_rade": 15.58,
        "pl_bmasse": 231.9,
        "pl_orbper": 3.5247486,
        "pl_orbsmax": 0.04707,
        "pl_orbeccen": 0.0,
        "pl_eqt": 1459.0,
        "st_teff": 6091.0,
        "st_rad": 1.20,
        "st_mass": 1.23,
        "sy_dist": 48.3,
        "ra": 330.795,
        "dec": 18.884,
    },
    {
        "pl_name": "K2-18 b",
        "hostname": "K2-18",
        "discoverymethod": "Transit",
        "disc_year": 2015,
        "pl_rade": 2.61,
        "pl_bmasse": 8.63,
        "pl_orbper": 32.940045,
        "pl_orbsmax": 0.1591,
        "pl_orbeccen": 0.09,
        "pl_eqt": 255.0,
        "st_teff": 3457.0,
        "st_rad": 0.4445,
        "st_mass": 0.495,
        "sy_dist": 38.07,
        "ra": 172.560,
        "dec": 7.588,
    },
    {
        "pl_name": "TOI-700 d",
        "hostname": "TOI-700",
        "discoverymethod": "Transit",
        "disc_year": 2020,
        "pl_rade": 1.073,
        "pl_bmasse": 1.25,
        "pl_orbper": 37.42396,
        "pl_orbsmax": 0.1633,
        "pl_orbeccen": 0.042,
        "pl_eqt": 269.0,
        "st_teff": 3480.0,
        "st_rad": 0.420,
        "st_mass": 0.416,
        "sy_dist": 31.13,
        "ra": 97.097,
        "dec": -65.579,
    },
    {
        "pl_name": "55 Cnc e",
        "hostname": "55 Cnc",
        "discoverymethod": "Radial Velocity",
        "disc_year": 2004,
        "pl_rade": 1.875,
        "pl_bmasse": 7.99,
        "pl_orbper": 0.736547,
        "pl_orbsmax": 0.01544,
        "pl_orbeccen": 0.05,
        "pl_eqt": 1958.0,
        "st_teff": 5172.0,
        "st_rad": 0.943,
        "st_mass": 0.905,
        "sy_dist": 12.59,
        "ra": 133.149,
        "dec": 28.331,
    },
    {
        "pl_name": "WASP-121 b",
        "hostname": "WASP-121",
        "discoverymethod": "Transit",
        "disc_year": 2015,
        "pl_rade": 19.65,
        "pl_bmasse": 367.7,
        "pl_orbper": 1.274925,
        "pl_orbsmax": 0.02596,
        "pl_orbeccen": 0.0,
        "pl_eqt": 2358.0,
        "st_teff": 6459.0,
        "st_rad": 1.458,
        "st_mass": 1.353,
        "sy_dist": 269.9,
        "ra": 107.600,
        "dec": -39.097,
    },
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sanitize(text: str) -> str:
    return _SAFE_QUERY_RE.sub("", text).strip()


def _row_to_record(row: Dict[str, Any], status: str) -> ExoplanetRecord:
    return ExoplanetRecord(
        pl_name=str(row.get("pl_name", "")),
        hostname=str(row.get("hostname", "")),
        discoverymethod=row.get("discoverymethod"),
        disc_year=int(row["disc_year"]) if row.get("disc_year") is not None else None,
        pl_rade=float(row["pl_rade"]) if row.get("pl_rade") is not None else None,
        pl_bmasse=float(row["pl_bmasse"]) if row.get("pl_bmasse") is not None else None,
        pl_orbper=float(row["pl_orbper"]) if row.get("pl_orbper") is not None else None,
        pl_orbsmax=float(row["pl_orbsmax"]) if row.get("pl_orbsmax") is not None else None,
        pl_orbeccen=float(row["pl_orbeccen"]) if row.get("pl_orbeccen") is not None else None,
        pl_eqt=float(row["pl_eqt"]) if row.get("pl_eqt") is not None else None,
        st_teff=float(row["st_teff"]) if row.get("st_teff") is not None else None,
        st_rad=float(row["st_rad"]) if row.get("st_rad") is not None else None,
        st_mass=float(row["st_mass"]) if row.get("st_mass") is not None else None,
        sy_dist=float(row["sy_dist"]) if row.get("sy_dist") is not None else None,
        ra=float(row["ra"]) if row.get("ra") is not None else None,
        dec=float(row["dec"]) if row.get("dec") is not None else None,
        data_source="NASA Exoplanet Archive (pscomppars)",
        source_status=status,
    )


async def _query_nasa_tap(adql: str) -> Tuple[List[Dict[str, Any]], bool]:
    settings = get_settings()
    try:
        async with httpx.AsyncClient(
            timeout=settings.external_api_timeout_seconds,
            follow_redirects=True,
        ) as client:
            resp = await get_with_retry(
                client,
                settings.nasa_tap_url,
                params={"query": adql, "format": "json"},
                retries=1,
            )
            resp.raise_for_status()
            data = resp.json()
            if isinstance(data, list):
                return data, True
    except Exception:
        pass
    return [], False


def _filter_reference_exoplanets(
    search: Optional[str] = None,
    method: Optional[str] = None,
    year: Optional[int] = None,
    min_radius: Optional[float] = None,
    max_radius: Optional[float] = None,
    max_period: Optional[float] = None,
    sort_by: str = "pl_name",
    sort_dir: str = "asc",
) -> List[Dict[str, Any]]:
    items = list(REFERENCE_EXOPLANETS)
    if search:
        q = search.lower()
        items = [
            p for p in items if q in p["pl_name"].lower() or q in p["hostname"].lower()
        ]
    if method:
        m = method.lower()
        items = [p for p in items if (p.get("discoverymethod") or "").lower() == m]
    if year is not None:
        items = [p for p in items if p.get("disc_year") == year]
    if min_radius is not None:
        items = [p for p in items if p.get("pl_rade") is not None and p["pl_rade"] >= min_radius]
    if max_radius is not None:
        items = [p for p in items if p.get("pl_rade") is not None and p["pl_rade"] <= max_radius]
    if max_period is not None:
        items = [p for p in items if p.get("pl_orbper") is not None and p["pl_orbper"] <= max_period]

    col = ALLOWED_SORT_COLUMNS.get(sort_by, "pl_name")
    reverse = sort_dir.lower() == "desc"

    def _sort_key(row: Dict[str, Any]):
        val = row.get(col)
        if val is None:
            return (1, "" if col == "pl_name" else 0.0)
        return (0, val)

    items.sort(key=_sort_key, reverse=reverse)
    return items


async def search_exoplanets(
    search: Optional[str] = None,
    method: Optional[str] = None,
    year: Optional[int] = None,
    min_radius: Optional[float] = None,
    max_radius: Optional[float] = None,
    max_period: Optional[float] = None,
    sort_by: str = "pl_name",
    sort_dir: str = "asc",
    page: int = 1,
    page_size: int = 20,
) -> ExoplanetListResponse:
    """Query NASA Exoplanet Archive TAP or fall back cleanly to reference records."""
    cache_key = f"nasa:list:{search}:{method}:{year}:{min_radius}:{max_radius}:{max_period}:{sort_by}:{sort_dir}:{page}:{page_size}"
    cached = archive_cache.get(cache_key)
    if cached is not None:
        return cached

    where_clauses = ["pl_name is not null"]
    if search:
        clean_q = _sanitize(search)
        if clean_q:
            where_clauses.append(
                f"(lower(pl_name) like lower('%{clean_q}%') or lower(hostname) like lower('%{clean_q}%'))"
            )
    if method:
        clean_m = _sanitize(method)
        if clean_m:
            where_clauses.append(f"discoverymethod = '{clean_m}'")
    if year is not None:
        where_clauses.append(f"disc_year = {int(year)}")
    if min_radius is not None:
        where_clauses.append(f"pl_rade >= {float(min_radius)}")
    if max_radius is not None:
        where_clauses.append(f"pl_rade <= {float(max_radius)}")
    if max_period is not None:
        where_clauses.append(f"pl_orbper <= {float(max_period)}")

    sort_col = ALLOWED_SORT_COLUMNS.get(sort_by, "pl_name")
    direction = "DESC" if sort_dir.lower() == "desc" else "ASC"
    where_sql = " AND ".join(where_clauses)
    limit = max(page * page_size, page_size)

    adql = (
        f"SELECT TOP {limit} pl_name, hostname, discoverymethod, disc_year, "
        f"pl_rade, pl_bmasse, pl_orbper, pl_orbsmax, pl_orbeccen, pl_eqt, "
        f"st_teff, st_rad, st_mass, sy_dist, ra, dec "
        f"FROM pscomppars WHERE {where_sql} "
        f"ORDER BY {sort_col} {direction}"
    )

    rows, ok = await _query_nasa_tap(adql)
    if ok and rows:
        start = (page - 1) * page_size
        sliced = rows[start : start + page_size]
        result = ExoplanetListResponse(
            items=[_row_to_record(r, "live") for r in sliced],
            total=len(rows),
            page=page,
            page_size=page_size,
            source="NASA Exoplanet Archive TAP (pscomppars)",
            source_status="live",
            retrieved_at=_now_iso(),
        )
        archive_cache.set(cache_key, result, ttl_seconds=get_settings().cache_ttl_seconds)
        return result

    # Fallback when offline or API temporarily unavailable
    ref_items = _filter_reference_exoplanets(
        search=search,
        method=method,
        year=year,
        min_radius=min_radius,
        max_radius=max_radius,
        max_period=max_period,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )
    start = (page - 1) * page_size
    sliced_ref = ref_items[start : start + page_size]
    return ExoplanetListResponse(
        items=[_row_to_record(r, "cached_reference") for r in sliced_ref],
        total=len(ref_items),
        page=page,
        page_size=page_size,
        source="NASA Exoplanet Archive (Bundled Reference Subset)",
        source_status="cached_reference",
        retrieved_at=_now_iso(),
        note=(
            "Live NASA TAP archive was unreachable; serving curated NASA pscomppars reference records. "
            "Missing measurements remain null and are not fabricated."
        ),
    )


async def get_exoplanet_details(planet_name: str) -> Optional[ExoplanetDetailResponse]:
    """Retrieve a single exoplanet and all confirmed planets orbiting the same host star."""
    clean_name = _sanitize(planet_name)
    if not clean_name:
        return None

    cache_key = f"nasa:detail:{clean_name.lower()}"
    cached = archive_cache.get(cache_key)
    if cached is not None:
        return cached

    adql = (
        "SELECT pl_name, hostname, discoverymethod, disc_year, "
        "pl_rade, pl_bmasse, pl_orbper, pl_orbsmax, pl_orbeccen, pl_eqt, "
        "st_teff, st_rad, st_mass, sy_dist, ra, dec "
        f"FROM pscomppars WHERE lower(pl_name) = lower('{clean_name}')"
    )
    rows, ok = await _query_nasa_tap(adql)
    if ok and rows:
        planet_rec = _row_to_record(rows[0], "live")
        host_clean = _sanitize(planet_rec.hostname)
        sys_adql = (
            "SELECT TOP 20 pl_name, hostname, discoverymethod, disc_year, "
            "pl_rade, pl_bmasse, pl_orbper, pl_orbsmax, pl_orbeccen, pl_eqt, "
            "st_teff, st_rad, st_mass, sy_dist, ra, dec "
            f"FROM pscomppars WHERE lower(hostname) = lower('{host_clean}') "
            "ORDER BY pl_orbper ASC"
        )
        sys_rows, sys_ok = await _query_nasa_tap(sys_adql)
        system_planets = [_row_to_record(r, "live") for r in sys_rows] if sys_ok and sys_rows else [planet_rec]
        resp = ExoplanetDetailResponse(
            planet=planet_rec,
            system_planets=system_planets,
            source="NASA Exoplanet Archive TAP (pscomppars)",
            source_status="live",
            retrieved_at=_now_iso(),
            visualization_note=(
                "3D planetary system visualization normalizes orbital radii, planet radii, and orbital speeds "
                "for clarity; this is a schematic physical model, not a direct telescope image."
            ),
        )
        archive_cache.set(cache_key, resp, ttl_seconds=get_settings().cache_ttl_seconds)
        return resp

    # Reference fallback lookup
    match = next(
        (p for p in REFERENCE_EXOPLANETS if p["pl_name"].lower() == clean_name.lower()),
        None,
    )
    if match is None:
        return None
    planet_rec = _row_to_record(match, "cached_reference")
    system_planets = [
        _row_to_record(p, "cached_reference")
        for p in REFERENCE_EXOPLANETS
        if p["hostname"].lower() == planet_rec.hostname.lower()
    ]
    return ExoplanetDetailResponse(
        planet=planet_rec,
        system_planets=system_planets,
        source="NASA Exoplanet Archive (Bundled Reference Subset)",
        source_status="cached_reference",
        retrieved_at=_now_iso(),
        visualization_note=(
            "3D planetary system visualization normalizes orbital radii, planet radii, and orbital speeds "
            "for clarity; this is a schematic physical model, not a direct telescope image."
        ),
    )


async def compare_exoplanets(planet_names: List[str]) -> ExoplanetCompareResponse:
    """Fetch and compare 2 to 6 confirmed exoplanets."""
    found: List[ExoplanetRecord] = []
    missing: List[str] = []
    statuses = set()

    for name in planet_names:
        detail = await get_exoplanet_details(name)
        if detail is None:
            missing.append(name)
        else:
            found.append(detail.planet)
            statuses.add(detail.source_status)

    source_status = "live" if statuses == {"live"} else ("cached_reference" if found else "unavailable")
    return ExoplanetCompareResponse(
        planets=found,
        missing=missing,
        source="NASA Exoplanet Archive TAP (pscomppars)",
        source_status=source_status,
        retrieved_at=_now_iso(),
    )
