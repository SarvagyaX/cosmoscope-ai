"""Tests for LangGraph research workflow, tool registry, and report export."""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.agents.tools import TOOL_REGISTRY, execute_registered_tool


def test_tool_registry_contains_all_13_tools():
    expected = {
        "search_exoplanets",
        "get_planet_details",
        "compare_exoplanets",
        "search_gravitational_wave_events",
        "get_event_parameters",
        "analyze_waveform",
        "search_gaia_stars",
        "calculate_cosmological_distance",
        "calculate_black_hole_properties",
        "calculate_orbital_properties",
        "calculate_stellar_properties",
        "calculate_exoplanet_temperature",
        "generate_research_report",
    }
    assert set(TOOL_REGISTRY.keys()) == expected


@pytest.mark.asyncio
async def test_tool_registry_rejects_unknown_and_invalid_inputs():
    unknown = await execute_registered_tool("exec_shell", {"cmd": "ls"}, step_index=1)
    assert unknown["status"] == "error"

    invalid = await execute_registered_tool(
        "calculate_black_hole_properties",
        {"mass": -10, "mass_unit": "solar_mass"},
        step_index=1,
    )
    assert invalid["status"] == "error"


def test_agent_workflow_deterministic_fallback_and_reports(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={"email": "agent_tester@cosmoscope.org", "full_name": "Agent Tester", "password": "CosmosPass123!"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Test with mocked offline archives so execution is fast and deterministic
    with (
        patch("app.services.nasa_service._query_nasa_tap", new=AsyncMock(return_value=([], False))),
        patch("app.services.gwosc_service.httpx.AsyncClient.get", side_effect=RuntimeError("offline")),
    ):
        # 1. Compare GW150914 and GW170817
        resp1 = client.post(
            "/api/research/run",
            headers=headers,
            json={"question": "Compare GW150914 and GW170817."},
        )
        assert resp1.status_code == 201
        s1 = resp1.json()
        assert s1["ai_mode"] == "deterministic_fallback"
        assert len(s1["tool_executions"]) == 2
        assert "GW150914" in s1["summary"] or "GW150914" in s1["messages"][-1]["content"]

        # 2. Explain difference between luminosity distance and comoving distance
        resp2 = client.post(
            "/api/research/run",
            headers=headers,
            json={"question": "Explain the difference between luminosity distance and comoving distance at z=1.5."},
        )
        assert resp2.status_code == 201
        s2 = resp2.json()
        assert any(t["tool_name"] == "calculate_cosmological_distance" for t in s2["tool_executions"])

        # 3. Save research and export Markdown & PDF reports
        save_resp = client.post(
            "/api/research/saved",
            headers=headers,
            json={"session_id": s1["id"], "notes": "GW binary black hole vs neutron star comparison", "tags": ["gwosc"]},
        )
        assert save_resp.status_code == 201

        md_resp = client.get(f"/api/research/{s1['id']}/report?format=markdown", headers=headers)
        assert md_resp.status_code == 200
        assert "# " in md_resp.text
        assert "GW150914" in md_resp.text

        pdf_resp = client.get(f"/api/research/{s1['id']}/report?format=pdf", headers=headers)
        assert pdf_resp.status_code == 200
        assert pdf_resp.content.startswith(b"%PDF")

        # History check
        hist = client.get("/api/research/history", headers=headers)
        assert hist.status_code == 200
        assert len(hist.json()) >= 2
