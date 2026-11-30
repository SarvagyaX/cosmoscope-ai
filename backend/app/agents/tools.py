"""Controlled, Pydantic-validated scientific tool registry (no eval/exec)."""

import time
from typing import Any, Callable, Coroutine, Dict, List, Optional, Tuple, Type

from pydantic import BaseModel, Field

from app.schemas.exoplanets import ExoplanetCompareRequest
from app.schemas.physics import (
    BlackHoleRequest,
    CosmologyRequest,
    ExoplanetTempRequest,
    OrbitRequest,
    StellarRequest,
)
from app.services import gaia_service, gwosc_service, nasa_service, physics_service
from app.services.report_service import build_markdown_report


class SearchExoplanetsArgs(BaseModel):
    search: Optional[str] = None
    method: Optional[str] = None
    min_radius: Optional[float] = Field(default=None, ge=0)
    max_radius: Optional[float] = Field(default=None, ge=0)
    max_period: Optional[float] = Field(default=None, gt=0)
    limit: int = Field(default=10, ge=1, le=25)


class GetPlanetDetailsArgs(BaseModel):
    planet_name: str = Field(min_length=1, max_length=120)


class CompareExoplanetsArgs(BaseModel):
    planet_names: List[str] = Field(min_length=2, max_length=6)


class SearchGWEventsArgs(BaseModel):
    search: Optional[str] = None
    classification: Optional[str] = None
    limit: int = Field(default=10, ge=1, le=25)


class GetEventParametersArgs(BaseModel):
    event_id: str = Field(min_length=2, max_length=80)


class AnalyzeWaveformArgs(BaseModel):
    event_id: str = Field(min_length=2, max_length=80)
    detector: str = Field(default="H1", max_length=10)


class SearchGaiaStarsArgs(BaseModel):
    search: Optional[str] = None
    max_mag: Optional[float] = Field(default=10.0, ge=-5.0, le=22.0)
    min_parallax: Optional[float] = Field(default=5.0, ge=0.1)
    limit: int = Field(default=15, ge=1, le=50)


class GenerateReportToolArgs(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    question: str = Field(min_length=3, max_length=2000)
    summary: str = Field(default="")
    methodology: str = Field(default="")
    limitations: str = Field(default="")


ToolReturn = Tuple[Dict[str, Any], List[Dict[str, Any]]]


async def _exec_search_exoplanets(args: SearchExoplanetsArgs) -> ToolReturn:
    res = await nasa_service.search_exoplanets(
        search=args.search,
        method=args.method,
        min_radius=args.min_radius,
        max_radius=args.max_radius,
        max_period=args.max_period,
        page=1,
        page_size=args.limit,
    )
    return (
        {
            "count": len(res.items),
            "total": res.total,
            "source_status": res.source_status,
            "planets": [p.model_dump() for p in res.items],
        },
        [
            {
                "name": res.source,
                "status": res.source_status,
                "url": "https://exoplanetarchive.ipac.caltech.edu/TAP/sync",
                "detail": f"Retrieved {len(res.items)} exoplanet records.",
            }
        ],
    )


async def _exec_get_planet_details(args: GetPlanetDetailsArgs) -> ToolReturn:
    detail = await nasa_service.get_exoplanet_details(args.planet_name)
    if detail is None:
        return (
            {"found": False, "planet_name": args.planet_name},
            [
                {
                    "name": "NASA Exoplanet Archive TAP",
                    "status": "not_found",
                    "url": "https://exoplanetarchive.ipac.caltech.edu/",
                    "detail": f"No confirmed planet matched '{args.planet_name}'.",
                }
            ],
        )
    return (
        {
            "found": True,
            "source_status": detail.source_status,
            "planet": detail.planet.model_dump(),
            "system_planet_count": len(detail.system_planets),
        },
        [
            {
                "name": detail.source,
                "status": detail.source_status,
                "url": "https://exoplanetarchive.ipac.caltech.edu/",
                "detail": f"Retrieved parameters for {detail.planet.pl_name}.",
            }
        ],
    )


async def _exec_compare_exoplanets(args: CompareExoplanetsArgs) -> ToolReturn:
    req = ExoplanetCompareRequest(planet_names=args.planet_names)
    comp = await nasa_service.compare_exoplanets(req.planet_names)
    return (
        {
            "source_status": comp.source_status,
            "planets": [p.model_dump() for p in comp.planets],
            "missing": comp.missing,
        },
        [
            {
                "name": comp.source,
                "status": comp.source_status,
                "url": "https://exoplanetarchive.ipac.caltech.edu/",
                "detail": f"Compared {len(comp.planets)} exoplanets.",
            }
        ],
    )


async def _exec_search_gw_events(args: SearchGWEventsArgs) -> ToolReturn:
    res = await gwosc_service.list_gw_events(
        search=args.search,
        classification=args.classification,
        page=1,
        page_size=args.limit,
    )
    return (
        {
            "count": len(res.items),
            "total": res.total,
            "source_status": res.source_status,
            "events": [e.model_dump() for e in res.items],
        },
        [
            {
                "name": res.source,
                "status": res.source_status,
                "url": "https://gwosc.org/eventapi/",
                "detail": f"Retrieved {len(res.items)} GWTC event records.",
            }
        ],
    )


async def _exec_get_event_parameters(args: GetEventParametersArgs) -> ToolReturn:
    ev = await gwosc_service.get_gw_event(args.event_id)
    if ev is None:
        return (
            {"found": False, "event_id": args.event_id},
            [
                {
                    "name": "GWOSC Event API",
                    "status": "not_found",
                    "url": "https://gwosc.org/eventapi/",
                    "detail": f"Event '{args.event_id}' not found in GWOSC catalog.",
                }
            ],
        )
    return (
        {"found": True, "event": ev.model_dump()},
        [
            {
                "name": f"GWOSC {ev.catalog} ({ev.common_name})",
                "status": ev.source_status,
                "url": ev.reference_url or "https://gwosc.org/eventapi/",
                "detail": f"Retrieved catalog parameters for {ev.common_name}.",
            }
        ],
    )


async def _exec_analyze_waveform(args: AnalyzeWaveformArgs) -> ToolReturn:
    wf = await gwosc_service.get_gw_waveform(args.event_id, detector=args.detector)
    if wf is None:
        return (
            {"found": False, "event_id": args.event_id},
            [
                {
                    "name": "GWOSC Waveform Analyzer",
                    "status": "not_found",
                    "url": "https://gwosc.org/",
                    "detail": f"No catalog parameters found for '{args.event_id}'.",
                }
            ],
        )
    peak_strain = max((abs(p.strain) for p in wf.time_series), default=0.0)
    peak_freq = max(wf.frequency_spectrum, key=lambda p: p.amplitude, default=None)
    return (
        {
            "found": True,
            "event_id": wf.event_id,
            "common_name": wf.common_name,
            "detector": wf.detector,
            "is_synthetic_educational": wf.is_synthetic_educational,
            "provenance": wf.provenance,
            "explanation": wf.explanation,
            "peak_strain_magnitude": peak_strain,
            "dominant_frequency_hz": peak_freq.frequency_hz if peak_freq else None,
            "sample_count": len(wf.time_series),
        },
        [
            {
                "name": f"GW Waveform Model ({wf.common_name})",
                "status": "synthetic_educational" if wf.is_synthetic_educational else "live",
                "url": "https://gwosc.org/",
                "detail": wf.provenance,
            }
        ],
    )


async def _exec_search_gaia_stars(args: SearchGaiaStarsArgs) -> ToolReturn:
    res = await gaia_service.search_gaia_stars(
        search=args.search,
        max_mag=args.max_mag,
        min_parallax=args.min_parallax,
        limit=args.limit,
    )
    return (
        {
            "count": len(res.items),
            "source_status": res.source_status,
            "stars": [s.model_dump() for s in res.items],
        },
        [
            {
                "name": res.source,
                "status": res.source_status,
                "url": "https://gea.esac.esa.int/archive/",
                "detail": f"Retrieved {len(res.items)} Gaia DR3 astrometric records.",
            }
        ],
    )


async def _exec_calc_cosmology(args: CosmologyRequest) -> ToolReturn:
    res = physics_service.calculate_cosmological_distance(args)
    return (
        res.model_dump(),
        [
            {
                "name": f"Astropy Cosmology ({res.model_name})",
                "status": "deterministic_physics",
                "url": "https://docs.astropy.org/en/stable/cosmology/",
                "detail": f"Computed distances at z={res.redshift}.",
            }
        ],
    )


async def _exec_calc_black_hole(args: BlackHoleRequest) -> ToolReturn:
    res = physics_service.calculate_black_hole_properties(args)
    return (
        res.model_dump(),
        [
            {
                "name": "Astropy/CODATA Schwarzschild Engine",
                "status": "deterministic_physics",
                "url": "https://docs.astropy.org/en/stable/constants/",
                "detail": f"Computed Schwarzschild properties for {res.mass_solar:.4g} M_sun.",
            }
        ],
    )


async def _exec_calc_orbit(args: OrbitRequest) -> ToolReturn:
    res = physics_service.calculate_orbital_properties(args)
    return (
        res.model_dump(),
        [
            {
                "name": "Keplerian Two-Body Engine",
                "status": "deterministic_physics",
                "url": "https://docs.astropy.org/en/stable/constants/",
                "detail": f"Computed orbital period {res.orbital_period_days:.4g} days.",
            }
        ],
    )


async def _exec_calc_stellar(args: StellarRequest) -> ToolReturn:
    res = physics_service.calculate_stellar_properties(args)
    return (
        res.model_dump(),
        [
            {
                "name": "Stefan-Boltzmann Stellar Engine",
                "status": "deterministic_physics",
                "url": "https://docs.astropy.org/en/stable/constants/",
                "detail": f"Solved stellar {res.solved_for} ({res.spectral_class_estimate}).",
            }
        ],
    )


async def _exec_calc_exoplanet_temp(args: ExoplanetTempRequest) -> ToolReturn:
    res = physics_service.calculate_exoplanet_temperature(args)
    return (
        res.model_dump(),
        [
            {
                "name": "Radiative Equilibrium Engine",
                "status": "deterministic_physics",
                "url": "https://docs.astropy.org/en/stable/constants/",
                "detail": f"Estimated T_eq = {res.equilibrium_temperature_k:.1f} K.",
            }
        ],
    )


async def _exec_generate_report(args: GenerateReportToolArgs) -> ToolReturn:
    md = build_markdown_report(
        title=args.title,
        question=args.question,
        ai_mode="tool_invocation",
        model_name="cosmoscope-report-builder",
        summary=args.summary,
        methodology=args.methodology,
        tool_executions=[],
        findings={},
        limitations=args.limitations,
        sources=[],
    )
    return (
        {"report_preview_chars": len(md), "report_ready": True},
        [
            {
                "name": "COSMOSCOPE Report Generator",
                "status": "deterministic_physics",
                "url": "",
                "detail": "Structured Markdown/PDF report assembly validated.",
            }
        ],
    )


class RegisteredTool:
    """Metadata and validated async executor for a scientific tool."""

    def __init__(
        self,
        name: str,
        description: str,
        schema: Type[BaseModel],
        executor: Callable[[Any], Coroutine[Any, Any, ToolReturn]],
    ) -> None:
        self.name = name
        self.description = description
        self.schema = schema
        self.executor = executor


TOOL_REGISTRY: Dict[str, RegisteredTool] = {
    "search_exoplanets": RegisteredTool(
        "search_exoplanets",
        "Search NASA Exoplanet Archive for confirmed exoplanets by keyword, discovery method, radius, or orbital period.",
        SearchExoplanetsArgs,
        _exec_search_exoplanets,
    ),
    "get_planet_details": RegisteredTool(
        "get_planet_details",
        "Retrieve full physical and stellar parameters for a specific confirmed exoplanet.",
        GetPlanetDetailsArgs,
        _exec_get_planet_details,
    ),
    "compare_exoplanets": RegisteredTool(
        "compare_exoplanets",
        "Compare two to six confirmed exoplanets side by side.",
        CompareExoplanetsArgs,
        _exec_compare_exoplanets,
    ),
    "search_gravitational_wave_events": RegisteredTool(
        "search_gravitational_wave_events",
        "Search the GWOSC gravitational-wave event catalog by name or classification (BBH, BNS, NSBH).",
        SearchGWEventsArgs,
        _exec_search_gw_events,
    ),
    "get_event_parameters": RegisteredTool(
        "get_event_parameters",
        "Retrieve GWOSC parameter estimates (masses, distance, SNR, detectors) for a specific event such as GW150914 or GW170817.",
        GetEventParametersArgs,
        _exec_get_event_parameters,
    ),
    "analyze_waveform": RegisteredTool(
        "analyze_waveform",
        "Analyze an educational chirp waveform and frequency spectrum for a GWOSC event.",
        AnalyzeWaveformArgs,
        _exec_analyze_waveform,
    ),
    "search_gaia_stars": RegisteredTool(
        "search_gaia_stars",
        "Search bounded ESA Gaia DR3 astrometric star catalog entries.",
        SearchGaiaStarsArgs,
        _exec_search_gaia_stars,
    ),
    "calculate_cosmological_distance": RegisteredTool(
        "calculate_cosmological_distance",
        "Compute comoving, luminosity, angular diameter distance, and lookback time at redshift z via Astropy.",
        CosmologyRequest,
        _exec_calc_cosmology,
    ),
    "calculate_black_hole_properties": RegisteredTool(
        "calculate_black_hole_properties",
        "Compute Schwarzschild radius, photon sphere, ISCO, and Hawking temperature for a given black-hole mass.",
        BlackHoleRequest,
        _exec_calc_black_hole,
    ),
    "calculate_orbital_properties": RegisteredTool(
        "calculate_orbital_properties",
        "Compute Keplerian orbital period and velocity around a central mass.",
        OrbitRequest,
        _exec_calc_orbit,
    ),
    "calculate_stellar_properties": RegisteredTool(
        "calculate_stellar_properties",
        "Solve Stefan-Boltzmann luminosity, radius, and effective temperature relationships.",
        StellarRequest,
        _exec_calc_stellar,
    ),
    "calculate_exoplanet_temperature": RegisteredTool(
        "calculate_exoplanet_temperature",
        "Compute simplified radiative equilibrium temperature of an exoplanet.",
        ExoplanetTempRequest,
        _exec_calc_exoplanet_temp,
    ),
    "generate_research_report": RegisteredTool(
        "generate_research_report",
        "Validate and assemble a structured scientific research report.",
        GenerateReportToolArgs,
        _exec_generate_report,
    ),
}


async def execute_registered_tool(
    tool_name: str, raw_args: Dict[str, Any], step_index: int
) -> Dict[str, Any]:
    """Validate arguments and safely execute a registered scientific tool."""
    t0 = time.perf_counter()
    tool = TOOL_REGISTRY.get(tool_name)
    if tool is None:
        return {
            "step_index": step_index,
            "tool_name": tool_name,
            "input_json": raw_args,
            "output_json": {"error": f"Unknown tool '{tool_name}' rejected by registry."},
            "sources_json": [],
            "status": "error",
            "duration_ms": int((time.perf_counter() - t0) * 1000),
        }

    try:
        validated = tool.schema.model_validate(raw_args)
        output, sources = await tool.executor(validated)
        status = "fallback" if output.get("source_status") in ("cached_reference", "demonstration_fallback") else "success"
        return {
            "step_index": step_index,
            "tool_name": tool_name,
            "input_json": validated.model_dump(),
            "output_json": output,
            "sources_json": sources,
            "status": status,
            "duration_ms": max(1, int((time.perf_counter() - t0) * 1000)),
        }
    except Exception as exc:
        return {
            "step_index": step_index,
            "tool_name": tool_name,
            "input_json": raw_args,
            "output_json": {"error": f"Tool validation/execution failed: {type(exc).__name__}: {str(exc)}"},
            "sources_json": [],
            "status": "error",
            "duration_ms": max(1, int((time.perf_counter() - t0) * 1000)),
        }
