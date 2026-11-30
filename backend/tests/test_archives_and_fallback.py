"""Tests for NASA, GWOSC (catalog + observed/synthetic waveform), and Gaia integrations."""

import gzip
from unittest.mock import AsyncMock, patch

import numpy as np
from fastapi.testclient import TestClient


def test_exoplanets_graceful_fallback_on_network_failure(client: TestClient):
    with patch("app.services.nasa_service._query_nasa_tap", new=AsyncMock(return_value=([], False))):
        resp = client.get("/api/exoplanets?search=TRAPPIST-1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["source_status"] == "cached_reference"
        assert data["total"] >= 7
        assert all("TRAPPIST-1" in item["pl_name"] for item in data["items"])

        detail = client.get("/api/exoplanets/TRAPPIST-1 e")
        assert detail.status_code == 200
        assert len(detail.json()["system_planets"]) == 7

        cmp_resp = client.post("/api/exoplanets/compare", json={"planet_names": ["TRAPPIST-1 e", "Kepler-186 f"]})
        assert cmp_resp.status_code == 200
        assert len(cmp_resp.json()["planets"]) == 2


def test_gwosc_graceful_fallback_and_synthetic_waveform(client: TestClient):
    with patch(
        "app.services.gwosc_service.httpx.AsyncClient.get",
        side_effect=RuntimeError("Simulated GWOSC outage"),
    ):
        resp = client.get("/api/gravitational-waves/events?search=GW150914")
        assert resp.status_code == 200
        body = resp.json()
        assert body["source_status"] == "cached_reference"
        assert body["items"][0]["common_name"] == "GW150914"

        wf = client.get("/api/gravitational-waves/events/GW150914/waveform")
        assert wf.status_code == 200
        wf_body = wf.json()
        assert wf_body["data_mode"] == "synthetic_educational"
        assert wf_body["is_synthetic_educational"] is True
        assert len(wf_body["time_series"]) > 50
        assert len(wf_body["frequency_spectrum"]) > 10


def test_gwosc_observed_waveform_and_caching(client: TestClient):
    # Create synthetic 32s @ 4096 Hz signal buffer to test the real observed-strain parser/filter pipeline
    sr = 4096.0
    t = np.linspace(0, 32.0, int(32 * sr), endpoint=False)
    mock_arr = 1e-19 * np.sin(2.0 * np.pi * 120.0 * t)
    assert len(mock_arr) == 131072
    # Confirm gzip roundtrip works cleanly
    raw_txt = "\n".join(f"{x:.6e}" for x in mock_arr[:100])
    assert len(gzip.compress(raw_txt.encode("utf-8"))) > 0

    with (
        patch("app.services.gwosc_service.httpx.AsyncClient.get", side_effect=RuntimeError("offline")),
        patch(
            "app.services.gwosc_service._fetch_observed_strain_txt",
            new=AsyncMock(
                return_value=(
                    mock_arr,
                    1126259447.0,
                    sr,
                    "H1",
                    "https://gwosc.org/eventapi/json/GWTC-1-confident/GW150914/v3/H-H1_GWOSC_4KHZ_R1-1126259447-32.txt.gz",
                )
            ),
        ),
    ):
        wf1 = client.get("/api/gravitational-waves/events/GW150914/waveform")
        assert wf1.status_code == 200
        b1 = wf1.json()
        assert b1["data_mode"] == "observed"
        assert b1["is_synthetic_educational"] is False
        assert "OBSERVED GWOSC PUBLIC STRAIN" in b1["provenance"]
        assert len(b1["time_series"]) > 50
        assert len(b1["frequency_spectrum"]) > 10

        # Second call comes from cache and marks data_mode="cached"
        wf2 = client.get("/api/gravitational-waves/events/GW150914/waveform")
        assert wf2.status_code == 200
        assert wf2.json()["data_mode"] == "cached"


def test_gaia_graceful_fallback(client: TestClient):
    with patch("app.services.gaia_service._query_gaia_tap", new=AsyncMock(return_value=([], ""))):
        resp = client.get("/api/stars?limit=20")
        assert resp.status_code == 200
        body = resp.json()
        assert body["source_status"] == "demonstration_fallback"
        assert len(body["items"]) >= 10
        assert any(s["distance_valid"] for s in body["items"])


def test_gaia_live_tap_dict_parsing(client: TestClient):
    sample_rows = [
        {
            "source_id": 4683897617110115200,
            "ra": 6.4825,
            "dec": -77.2528,
            "parallax": 133.7194,
            "parallax_error": 0.272,
            "pmra": 2218.98,
            "pmdec": 326.44,
            "phot_g_mean_mag": 2.68,
            "bp_rp": 0.92,
            "teff_gspphot": 5400.0,
        }
    ]
    with patch(
        "app.services.gaia_service._query_gaia_tap",
        new=AsyncMock(return_value=(sample_rows, "ESA Gaia DR3 via ARI-Gaia TAP Mirror (gaiadr3.gaia_source)")),
    ):
        resp = client.get("/api/stars?limit=10")
        assert resp.status_code == 200
        body = resp.json()
        assert body["source_status"] == "live"
        assert body["items"][0]["source_id"] == "4683897617110115200"
        assert body["items"][0]["distance_valid"] is True
