"""LangGraph workflow nodes with Gemini integration and deterministic fallback."""

import asyncio
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from google import genai
from google.genai import types

from app.agents.state import PlannedToolCall, ResearchAgentState
from app.agents.tools import TOOL_REGISTRY, execute_registered_tool
from app.config import get_settings

_GW_EVENT_RE = re.compile(r"\bGW\d{6}(?:_\d{6})?(?:-v\d+)?\b", re.IGNORECASE)
_NUMBER_RE = re.compile(r"(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)")


def _extract_known_planets(question: str) -> List[str]:
    known = [
        "TRAPPIST-1 b",
        "TRAPPIST-1 c",
        "TRAPPIST-1 d",
        "TRAPPIST-1 e",
        "TRAPPIST-1 f",
        "TRAPPIST-1 g",
        "TRAPPIST-1 h",
        "Proxima Cen b",
        "Kepler-186 f",
        "Kepler-22 b",
        "51 Peg b",
        "HD 209458 b",
        "K2-18 b",
        "TOI-700 d",
        "55 Cnc e",
        "WASP-121 b",
    ]
    q_low = question.lower()
    found = [p for p in known if p.lower() in q_low]
    return found


def _deterministic_classify_and_plan(question: str) -> Tuple[str, str, List[str], List[PlannedToolCall]]:
    """Classify the scientific question and generate a deterministic tool plan."""
    q = question.lower()
    gw_matches = _GW_EVENT_RE.findall(question)
    planet_matches = _extract_known_planets(question)

    # 1. Gravitational wave queries
    if gw_matches or any(k in q for k in ("gravitational wave", "gwosc", "chirp", "ligo", "virgo", "binary black hole", "kilonova")):
        if len(gw_matches) >= 2:
            calls: List[PlannedToolCall] = [
                {"tool_name": "get_event_parameters", "arguments": {"event_id": ev}}
                for ev in gw_matches[:4]
            ]
            return (
                "Gravitational-Wave Event Comparison",
                "gw_comparison",
                [
                    f"Identify target gravitational-wave events ({', '.join(gw_matches[:4])}).",
                    "Query GWOSC catalog parameters (masses, luminosity distance, SNR, detectors).",
                    "Compare physical parameters and synthesize uncertainties.",
                ],
                calls,
            )
        if "chirp" in q or "waveform" in q or "strain" in q:
            target_ev = gw_matches[0] if gw_matches else "GW150914"
            return (
                "Gravitational-Wave Chirp & Waveform Analysis",
                "gw_waveform_analysis",
                [
                    f"Retrieve GWOSC catalog parameters for {target_ev}.",
                    f"Analyze chirp time-series and FFT frequency spectrum for {target_ev}.",
                    "Explain chirp physics grounded in retrieved mass and frequency scales.",
                ],
                [
                    {"tool_name": "get_event_parameters", "arguments": {"event_id": target_ev}},
                    {"tool_name": "analyze_waveform", "arguments": {"event_id": target_ev, "detector": "H1"}},
                ],
            )
        if gw_matches:
            return (
                "Gravitational-Wave Event Investigation",
                "gw_analysis",
                [
                    f"Query GWOSC parameters for {gw_matches[0]}.",
                    "Analyze event classification, component masses, distance, and SNR.",
                ],
                [{"tool_name": "get_event_parameters", "arguments": {"event_id": gw_matches[0]}}],
            )
        return (
            "Gravitational-Wave Catalog Survey",
            "gw_analysis",
            ["Search GWOSC catalog for confirmed gravitational-wave events.", "Summarize key detections."],
            [{"tool_name": "search_gravitational_wave_events", "arguments": {"limit": 6}}],
        )

    # 2. Black hole / Schwarzschild radius queries
    if any(k in q for k in ("schwarzschild", "black hole", "event horizon", "photon sphere")):
        mass = 10.0
        unit = "solar_mass"
        nums = _NUMBER_RE.findall(question)
        if nums:
            try:
                mass = float(nums[0])
            except ValueError:
                mass = 10.0
        if "kg" in q or "kilogram" in q:
            unit = "kg"
        elif "earth" in q:
            unit = "earth_mass"
        elif "jupiter" in q:
            unit = "jupiter_mass"
        return (
            "Black Hole Horizon Physics",
            "physics_black_hole",
            [
                f"Parse mass parameter ({mass} {unit}).",
                "Execute deterministic Astropy Schwarzschild radius calculation.",
                "Report event horizon, photon sphere, ISCO, and assumptions.",
            ],
            [{"tool_name": "calculate_black_hole_properties", "arguments": {"mass": mass, "mass_unit": unit}}],
        )

    # 3. Cosmology / redshift / luminosity distance vs comoving distance
    if any(k in q for k in ("luminosity distance", "comoving distance", "angular diameter", "redshift", "lookback", "cosmolog")):
        z = 1.0
        z_match = re.search(r"z\s*=?\s*(\d+(?:\.\d+)?)", q)
        if z_match:
            z = min(50.0, max(0.0, float(z_match.group(1))))
        elif _NUMBER_RE.findall(question):
            try:
                cand = float(_NUMBER_RE.findall(question)[0])
                if 0.0 <= cand <= 20.0:
                    z = cand
            except ValueError:
                pass
        return (
            "Cosmological Distance & Redshift Analysis",
            "physics_cosmology",
            [
                f"Compute FLRW cosmological distances at representative redshift z = {z} using Planck18.",
                "Compare comoving, luminosity, and angular diameter distances.",
                "Explain the physical origin of the (1+z) scaling factors.",
            ],
            [
                {"tool_name": "calculate_cosmological_distance", "arguments": {"redshift": z, "model": "Planck18"}},
            ],
        )

    # 4. Exoplanet comparison / search / equilibrium temp
    if len(planet_matches) >= 2 or ("compare" in q and any(k in q for k in ("planet", "exoplanet", "trappist", "kepler"))):
        targets = planet_matches if len(planet_matches) >= 2 else ["TRAPPIST-1 e", "Kepler-186 f"]
        return (
            "Comparative Exoplanet Analysis",
            "exoplanet_comparison",
            [
                f"Query NASA Exoplanet Archive parameters for {', '.join(targets)}.",
                "Compare radius, mass, orbital period, semi-major axis, equilibrium temperature, and host star properties.",
            ],
            [{"tool_name": "compare_exoplanets", "arguments": {"planet_names": targets}}],
        )

    if len(planet_matches) == 1:
        return (
            f"Exoplanet Investigation: {planet_matches[0]}",
            "exoplanet_detail",
            [f"Fetch confirmed parameters for {planet_matches[0]} from NASA Exoplanet Archive."],
            [{"tool_name": "get_planet_details", "arguments": {"planet_name": planet_matches[0]}}],
        )

    if any(k in q for k in ("exoplanet", "planet", "habitable", "transit", "radial velocity")):
        args: Dict[str, Any] = {"limit": 10}
        r_match = re.search(r"(?:under|below|less than|<|<=|max)\s*(\d+(?:\.\d+)?)\s*(?:earth radii|r_earth|rearth|radii)", q)
        if r_match:
            args["max_radius"] = float(r_match.group(1))
        p_match = re.search(r"(?:period|orbit).*?(?:under|below|less than|<|<=|max)\s*(\d+(?:\.\d+)?)\s*day", q)
        if p_match:
            args["max_period"] = float(p_match.group(1))
        if "radius" in q and "max_radius" not in args:
            nums = _NUMBER_RE.findall(question)
            if nums:
                args["max_radius"] = float(nums[0])
                if len(nums) > 1:
                    args["max_period"] = float(nums[1])
        return (
            "Exoplanet Archive Search",
            "exoplanet_search",
            [
                "Translate radius/period constraints into NASA Exoplanet Archive query filters.",
                "Retrieve matching confirmed exoplanets and highlight missing measurements.",
            ],
            [{"tool_name": "search_exoplanets", "arguments": args}],
        )

    # 5. Gaia stars
    if any(k in q for k in ("gaia", "star", "parallax", "proper motion", "sirius", "proxima", "vega")):
        return (
            "ESA Gaia Astrometric Star Search",
            "stellar_gaia",
            ["Query bounded ESA Gaia DR3 sample.", "Report astrometry, parallax validity, and distances."],
            [{"tool_name": "search_gaia_stars", "arguments": {"limit": 10}}],
        )

    # 6. Orbit / Stellar / Equilibrium temperature calculators
    if any(k in q for k in ("orbital period", "kepler", "orbit")):
        nums = [float(n) for n in _NUMBER_RE.findall(question)]
        mass = nums[0] if len(nums) >= 1 else 1.0
        rad = nums[1] if len(nums) >= 2 else 1.0
        return (
            "Keplerian Orbital Mechanics Calculation",
            "physics_orbit",
            ["Execute deterministic Kepler third-law orbital calculation."],
            [
                {
                    "tool_name": "calculate_orbital_properties",
                    "arguments": {
                        "central_mass": mass,
                        "mass_unit": "solar_mass",
                        "orbital_radius": rad,
                        "radius_unit": "au",
                    },
                }
            ],
        )

    if any(k in q for k in ("stefan", "boltzmann", "luminosity", "stellar")):
        nums = [float(n) for n in _NUMBER_RE.findall(question)]
        r_sol = nums[0] if len(nums) >= 1 else 1.0
        t_k = nums[1] if len(nums) >= 2 else 5772.0
        return (
            "Stellar Stefan-Boltzmann Analysis",
            "physics_stellar",
            ["Compute stellar luminosity and spectral peak via Stefan-Boltzmann law."],
            [
                {
                    "tool_name": "calculate_stellar_properties",
                    "arguments": {"solve_for": "luminosity", "radius_solar": r_sol, "temperature_k": t_k},
                }
            ],
        )

    if "equilibrium temperature" in q or "albedo" in q:
        nums = [float(n) for n in _NUMBER_RE.findall(question)]
        lum = nums[0] if len(nums) >= 1 else 1.0
        dist = nums[1] if len(nums) >= 2 else 1.0
        return (
            "Exoplanet Equilibrium Temperature Analysis",
            "physics_exoplanet_temp",
            ["Compute radiative equilibrium temperature under documented albedo and redistribution assumptions."],
            [
                {
                    "tool_name": "calculate_exoplanet_temperature",
                    "arguments": {
                        "stellar_luminosity_solar": lum,
                        "orbital_distance_au": dist,
                        "bond_albedo": 0.3,
                        "redistribution": "full",
                    },
                }
            ],
        )

    # Default multi-source overview
    return (
        "Astrophysics Multi-Archive Overview",
        "general_astro",
        [
            "Query sample confirmed exoplanets from NASA Exoplanet Archive.",
            "Query recent gravitational-wave events from GWOSC.",
        ],
        [
            {"tool_name": "search_exoplanets", "arguments": {"limit": 5}},
            {"tool_name": "search_gravitational_wave_events", "arguments": {"limit": 4}},
        ],
    )


def _try_gemini_plan(question: str) -> Optional[Dict[str, Any]]:
    """Optionally use Google Gen AI SDK for planning and tool selection."""
    settings = get_settings()
    if not settings.gemini_enabled:
        return None
    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        tool_catalog = "\n".join(
            f"- {name}: {tool.description} (schema fields: {list(tool.schema.model_fields.keys())})"
            for name, tool in TOOL_REGISTRY.items()
        )
        prompt = (
            "You are COSMOSCOPE AI's astrophysics research planner. "
            "Given the user's question, return STRICT JSON with keys: "
            "subject (string), task_type (string), plan (list of 2-4 step strings), "
            "tool_calls (list of 1-3 objects each with tool_name and arguments).\n"
            f"Available tools:\n{tool_catalog}\n\n"
            f"Question: {question}"
        )
        resp = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        text = resp.text or ""
        parsed = json.loads(text)
        if isinstance(parsed, dict) and isinstance(parsed.get("tool_calls"), list):
            return parsed
    except Exception:
        return None
    return None


def _try_gemini_synthesis(state: ResearchAgentState) -> Optional[Dict[str, Any]]:
    """Optionally synthesize scientific answer strictly grounded in tool outputs via Gemini."""
    settings = get_settings()
    if not settings.gemini_enabled:
        return None
    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        compact_results = json.dumps(state["tool_results"], default=str)[:9000]
        prompt = (
            "You are COSMOSCOPE AI, a rigorous astrophysics research assistant.\n"
            "Synthesize an accurate scientific answer STRICTLY grounded in the tool execution outputs below. "
            "Never invent measurements not present in tool outputs; explicitly state missing parameters or "
            "when cached/demonstration/synthetic educational data was used.\n"
            "Return STRICT JSON with keys: title, summary, methodology, key_points (list of strings), "
            "limitations, answer_markdown.\n\n"
            f"Question: {state['question']}\n"
            f"Tool Results:\n{compact_results}"
        )
        resp = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        parsed = json.loads(resp.text or "")
        if isinstance(parsed, dict) and parsed.get("answer_markdown"):
            return parsed
    except Exception:
        return None
    return None


async def classify_and_plan_node(state: ResearchAgentState) -> Dict[str, Any]:
    """Node 1: Identify subject, classify task, and build bounded research plan."""
    settings = get_settings()
    question = state["question"]

    gemini_plan = await asyncio.to_thread(_try_gemini_plan, question)
    if gemini_plan is not None:
        valid_calls: List[PlannedToolCall] = []
        for c in gemini_plan.get("tool_calls", [])[:4]:
            tname = c.get("tool_name")
            if tname in TOOL_REGISTRY and isinstance(c.get("arguments"), dict):
                valid_calls.append({"tool_name": tname, "arguments": c["arguments"]})
        if valid_calls:
            return {
                "ai_mode": "gemini",
                "model_name": settings.gemini_model,
                "subject": str(gemini_plan.get("subject", "Astrophysics Research")),
                "task_type": str(gemini_plan.get("task_type", "general_astro")),
                "plan": [str(s) for s in gemini_plan.get("plan", [])][:6]
                or ["Execute selected scientific tools and synthesize findings."],
                "pending_calls": valid_calls,
                "iteration": 0,
            }

    subject, task_type, plan, calls = _deterministic_classify_and_plan(question)
    return {
        "ai_mode": "deterministic_fallback",
        "model_name": "cosmoscope-deterministic-planner-v1",
        "subject": subject,
        "task_type": task_type,
        "plan": plan,
        "pending_calls": calls,
        "iteration": 0,
    }


async def execute_tools_node(state: ResearchAgentState) -> Dict[str, Any]:
    """Node 2: Execute validated scientific tools from the controlled registry."""
    existing_results = list(state.get("tool_results", []))
    existing_sources = list(state.get("sources", []))
    step_start = len(existing_results) + 1

    for idx, call in enumerate(state.get("pending_calls", [])):
        rec = await execute_registered_tool(
            tool_name=call["tool_name"],
            raw_args=call.get("arguments", {}),
            step_index=step_start + idx,
        )
        existing_results.append(rec)
        for src in rec.get("sources_json", []):
            if src not in existing_sources:
                existing_sources.append(src)

    return {
        "tool_results": existing_results,
        "sources": existing_sources,
        "pending_calls": [],
        "iteration": state.get("iteration", 0) + 1,
    }


async def validate_and_decide_node(state: ResearchAgentState) -> Dict[str, Any]:
    """Node 3: Inspect tool outputs, record missing info, and enforce bounded iteration."""
    missing: List[str] = []
    followups: List[PlannedToolCall] = []

    for res in state.get("tool_results", []):
        out = res.get("output_json", {})
        if res.get("status") == "error":
            missing.append(f"{res['tool_name']}: {out.get('error', 'execution failed')}")
        if out.get("found") is False:
            missing.append(f"Record not found in archive for tool {res['tool_name']}.")
        if out.get("missing"):
            missing.append(f"Missing records: {', '.join(out['missing'])}")
        if out.get("source_status") in ("cached_reference", "demonstration_fallback"):
            missing.append(
                f"{res['tool_name']} used {out['source_status']} because live external TAP/API was unavailable."
            )

        # Bounded follow-up example: if we compared GW events and user asked about chirp/energy, run waveform once
        if (
            state.get("iteration", 0) < state.get("max_iterations", 2)
            and res["tool_name"] == "get_event_parameters"
            and "chirp" in state["question"].lower()
            and not any(r["tool_name"] == "analyze_waveform" for r in state.get("tool_results", []))
        ):
            ev = out.get("event", {})
            if ev.get("common_name"):
                followups.append(
                    {
                        "tool_name": "analyze_waveform",
                        "arguments": {"event_id": ev["common_name"], "detector": "H1"},
                    }
                )

    needs_more = bool(followups) and state.get("iteration", 0) < state.get("max_iterations", 2)
    return {
        "missing_info": missing,
        "pending_calls": followups if needs_more else [],
        "needs_more_research": needs_more,
    }


def _deterministic_synthesize(state: ResearchAgentState) -> Dict[str, Any]:
    """Generate a factual, tool-grounded synthesis without an LLM."""
    q = state["question"]
    results = state.get("tool_results", [])
    key_points: List[str] = []
    sections: List[str] = []

    for res in results:
        tname = res["tool_name"]
        out = res["output_json"]
        if res["status"] == "error":
            key_points.append(f"Tool `{tname}` encountered an error: {out.get('error')}")
            continue

        if tname == "get_event_parameters" and out.get("found"):
            ev = out["event"]
            m1 = ev.get("mass_1_source")
            m2 = ev.get("mass_2_source")
            dl = ev.get("luminosity_distance")
            snr = ev.get("network_matched_filter_snr")
            cls = ev.get("classification") or "Unknown"
            pt = (
                f"**{ev.get('common_name')}** ({cls}, {ev.get('catalog')}): "
                f"m₁ = {m1 if m1 is not None else 'N/A'} M☉, "
                f"m₂ = {m2 if m2 is not None else 'N/A'} M☉, "
                f"chirp mass = {ev.get('chirp_mass_source', 'N/A')} M☉, "
                f"d_L = {dl if dl is not None else 'N/A'} Mpc, "
                f"network SNR = {snr if snr is not None else 'N/A'}, "
                f"detectors = {', '.join(ev.get('detectors') or []) or 'N/A'}."
            )
            key_points.append(pt)
            sections.append(f"### Gravitational-Wave Event: {ev.get('common_name')}\n{pt}")

        elif tname == "analyze_waveform" and out.get("found"):
            pt = (
                f"Waveform analysis for **{out.get('common_name')}** ({out.get('detector')}): "
                f"dominant frequency ≈ {out.get('dominant_frequency_hz')} Hz, "
                f"peak model strain ≈ {out.get('peak_strain_magnitude'):.3e}. "
                f"*{out.get('provenance')}*"
            )
            key_points.append(pt)
            sections.append(f"### Chirp Waveform Physics\n{out.get('explanation')}\n\n{pt}")

        elif tname == "search_gravitational_wave_events":
            evs = out.get("events", [])
            names = ", ".join(e.get("common_name", "?") for e in evs[:6])
            pt = f"Retrieved {len(evs)} GWOSC catalog events (total {out.get('total')}): {names}."
            key_points.append(pt)
            sections.append(f"### GWOSC Catalog Summary\n{pt}")

        elif tname == "calculate_black_hole_properties":
            pt = (
                f"Schwarzschild radius for **{out.get('mass_solar'):.4g} M☉** ({out.get('mass_kg'):.3e} kg): "
                f"**r_s = {out.get('schwarzschild_radius_km'):.4g} km** ({out.get('schwarzschild_radius_m'):.3e} m), "
                f"photon sphere = {out.get('photon_sphere_km'):.4g} km, "
                f"ISCO = {out.get('isco_radius_km'):.4g} km, "
                f"Hawking temperature = {out.get('hawking_temperature_k'):.3e} K."
            )
            key_points.append(pt)
            sections.append(f"### Schwarzschild Black Hole Properties\n{out.get('explanation')}\n\nFormula: `{out.get('formula')}`")

        elif tname == "calculate_cosmological_distance":
            pt = (
                f"At redshift **z = {out.get('redshift')}** ({out.get('model_name')}): "
                f"comoving distance d_C = **{out.get('comoving_distance_mpc'):.3f} Mpc**, "
                f"luminosity distance d_L = **{out.get('luminosity_distance_mpc'):.3f} Mpc**, "
                f"angular diameter distance d_A = **{out.get('angular_diameter_distance_mpc'):.3f} Mpc**, "
                f"lookback time = **{out.get('lookback_time_gyr'):.3f} Gyr**."
            )
            key_points.append(pt)
            sections.append(
                "### Comoving vs. Luminosity Distance\n"
                "Comoving distance ($d_C$) measures spatial separation along the present-day cosmological spatial slice "
                "(removing Hubble expansion). Luminosity distance ($d_L = (1+z)d_C$ in a flat universe) relates intrinsic "
                "bolometric luminosity $L$ to observed flux $F = L/(4\\pi d_L^2)$ and is larger by $(1+z)$ because each photon "
                "loses energy by $(1+z)$ and photon arrival rate is dilated by $(1+z)$.\n\n"
                f"{pt}"
            )

        elif tname == "compare_exoplanets":
            pls = out.get("planets", [])
            for p in pls:
                pt = (
                    f"**{p.get('pl_name')}** (host {p.get('hostname')}): "
                    f"R = {p.get('pl_rade') if p.get('pl_rade') is not None else 'N/A'} R⊕, "
                    f"M = {p.get('pl_bmasse') if p.get('pl_bmasse') is not None else 'N/A'} M⊕, "
                    f"P = {p.get('pl_orbper') if p.get('pl_orbper') is not None else 'N/A'} d, "
                    f"T_eq = {p.get('pl_eqt') if p.get('pl_eqt') is not None else 'N/A'} K, "
                    f"dist = {p.get('sy_dist') if p.get('sy_dist') is not None else 'N/A'} pc."
                )
                key_points.append(pt)
            sections.append("### Exoplanet Comparison\n" + "\n".join(f"- {k}" for k in key_points[-len(pls):]))

        elif tname == "get_planet_details" and out.get("found"):
            p = out["planet"]
            pt = (
                f"**{p.get('pl_name')}** around {p.get('hostname')}: "
                f"method={p.get('discoverymethod')}, year={p.get('disc_year')}, "
                f"R={p.get('pl_rade')} R⊕, P={p.get('pl_orbper')} d, T_eq={p.get('pl_eqt')} K."
            )
            key_points.append(pt)
            sections.append(f"### Exoplanet Parameters: {p.get('pl_name')}\n{pt}")

        elif tname == "search_exoplanets":
            pls = out.get("planets", [])
            for p in pls[:6]:
                key_points.append(
                    f"**{p.get('pl_name')}** ({p.get('discoverymethod')}): "
                    f"R={p.get('pl_rade') if p.get('pl_rade') is not None else 'N/A'} R⊕, "
                    f"P={p.get('pl_orbper') if p.get('pl_orbper') is not None else 'N/A'} d."
                )
            sections.append(
                f"### Exoplanet Search Results ({out.get('count')} shown)\n"
                + ("\n".join(f"- {p.get('pl_name')} (R={p.get('pl_rade')} R⊕, P={p.get('pl_orbper')} d)" for p in pls[:8]) or "No matching records.")
            )

        elif tname == "search_gaia_stars":
            stars = out.get("stars", [])
            pt = f"Retrieved {len(stars)} Gaia DR3 astrometric star records."
            key_points.append(pt)
            sections.append(
                "### Gaia Astrometric Star Results\n"
                + "\n".join(
                    f"- **{s.get('designation')}**: G={s.get('phot_g_mean_mag')} mag, "
                    f"parallax={s.get('parallax')} mas, d={s.get('distance_pc')} pc"
                    for s in stars[:6]
                )
            )

        elif tname in ("calculate_orbital_properties", "calculate_stellar_properties", "calculate_exoplanet_temperature"):
            pt = out.get("explanation", json.dumps(out))
            key_points.append(pt)
            sections.append(f"### {out.get('calculator', tname)}\n{pt}\n\nFormula: `{out.get('formula')}`")

    title = state.get("subject") or f"Research: {q[:70]}"
    summary = " ".join(key_points[:3]) if key_points else f"Completed deterministic investigation for: {q}"
    methodology = (
        f"Executed LangGraph workflow (`{state['task_type']}`) in `{state['ai_mode']}` mode across "
        f"{len(results)} validated scientific tool call(s)."
    )
    limitations_list = list(state.get("missing_info", []))
    if state.get("ai_mode") == "deterministic_fallback":
        limitations_list.insert(
            0,
            "Running in Deterministic Fallback Mode (GEMINI_API_KEY not configured or unavailable); "
            "responses are synthesized deterministically from verified physics calculations and archive payloads.",
        )
    limitations = " ".join(limitations_list) or "All requested tool outputs completed without missing parameters."

    answer_md = (
        f"## {title}\n\n"
        f"> **Mode:** `{state['ai_mode']}` (`{state['model_name']}`)\n\n"
        + ("\n\n".join(sections) if sections else summary)
        + f"\n\n### Limitations & Data Provenance\n{limitations}"
    )

    return {
        "title": title,
        "summary": summary,
        "methodology": methodology,
        "key_points": key_points,
        "limitations": limitations,
        "answer_markdown": answer_md,
    }


async def synthesize_answer_node(state: ResearchAgentState) -> Dict[str, Any]:
    """Node 4: Synthesize structured scientific output grounded in executed tool results."""
    if state.get("ai_mode") == "gemini":
        gem = await asyncio.to_thread(_try_gemini_synthesis, state)
        if gem is not None:
            return {
                "title": str(gem.get("title") or state.get("subject") or "Astrophysics Investigation"),
                "summary": str(gem.get("summary") or ""),
                "methodology": str(gem.get("methodology") or ""),
                "key_points": [str(x) for x in gem.get("key_points", [])],
                "limitations": str(gem.get("limitations") or ""),
                "answer_markdown": str(gem.get("answer_markdown") or ""),
            }
        # Fallback cleanly if Gemini synthesis fails
        state = {**state, "ai_mode": "deterministic_fallback", "model_name": "cosmoscope-deterministic-synthesizer-v1"}

    return _deterministic_synthesize(state)
