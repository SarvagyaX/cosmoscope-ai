"""Tests for health, auth, preferences, and cross-user ownership checks."""

from fastapi.testclient import TestClient


def _register_and_login(client: TestClient, email: str, name: str, password: str = "CosmosPass123!"):
    reg = client.post(
        "/api/auth/register",
        json={"email": email, "full_name": name, "password": password},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["app_name"] == "COSMOSCOPE AI"


def test_register_login_me_and_preferences(client: TestClient):
    headers = _register_and_login(client, "alice@cosmoscope.org", "Dr. Alice Vance")

    dup = client.post(
        "/api/auth/register",
        json={"email": "alice@cosmoscope.org", "full_name": "Dup", "password": "CosmosPass123!"},
    )
    assert dup.status_code == 409

    bad_login = client.post(
        "/api/auth/login",
        json={"email": "alice@cosmoscope.org", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/auth/login",
        json={"email": "alice@cosmoscope.org", "password": "CosmosPass123!"},
    )
    assert good_login.status_code == 200

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@cosmoscope.org"

    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    pref_upd = client.put(
        "/api/preferences",
        headers=headers,
        json={
            "default_cosmology_model": "WMAP9",
            "preferred_distance_unit": "Gpc",
            "preferred_mass_unit": "solar_mass",
            "gaia_query_limit": 150,
        },
    )
    assert pref_upd.status_code == 200
    assert pref_upd.json()["default_cosmology_model"] == "WMAP9"
    assert pref_upd.json()["gaia_query_limit"] == 150


def test_research_ownership_isolation(client: TestClient):
    headers_a = _register_and_login(client, "owner@cosmoscope.org", "Owner Researcher")
    headers_b = _register_and_login(client, "other@cosmoscope.org", "Other Researcher")

    run_resp = client.post(
        "/api/research/run",
        headers=headers_a,
        json={"question": "Calculate the Schwarzschild radius of a 10 solar mass black hole."},
    )
    assert run_resp.status_code == 201
    session_id = run_resp.json()["id"]

    # Owner can view and export
    assert client.get(f"/api/research/{session_id}", headers=headers_a).status_code == 200

    # Other user is forbidden
    assert client.get(f"/api/research/{session_id}", headers=headers_b).status_code == 403
    assert client.delete(f"/api/research/{session_id}", headers=headers_b).status_code == 403
    assert client.get(f"/api/research/{session_id}/report?format=markdown", headers=headers_b).status_code == 403


def test_ready_endpoint_and_security_headers(client: TestClient):
    resp = client.get("/api/ready")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


def test_request_size_and_content_length_validation(client: TestClient):
    bad_cl = client.post("/api/physics/black-hole", json={"mass": 1.0}, headers={"Content-Length": "abc"})
    assert bad_cl.status_code == 400

    too_big = client.post(
        "/api/physics/black-hole",
        json={"mass": 1.0},
        headers={"Content-Length": "99999999"},
    )
    assert too_big.status_code == 413


def test_research_rate_limiting_429(client: TestClient, monkeypatch):
    headers = _register_and_login(client, "ratelimit@cosmoscope.org", "Rate Limit User")

    from app.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "research_rate_limit_per_minute", 2)

    q = {"question": "Calculate Schwarzschild radius of 5 solar masses"}
    assert client.post("/api/research/run", headers=headers, json=q).status_code == 201
    assert client.post("/api/research/run", headers=headers, json=q).status_code == 201
    limited = client.post("/api/research/run", headers=headers, json=q)
    assert limited.status_code == 429


def test_database_url_and_cors_normalization():
    from app.config import Settings

    s1 = Settings(
        database_url="postgresql://user:pass@ep-demo.neon.tech/neondb?sslmode=require",
        cors_origins="https://cosmoscope.vercel.app/ , http://localhost:5173/",
    )
    assert s1.normalized_database_url == "postgresql+psycopg2://user:pass@ep-demo.neon.tech/neondb?sslmode=require"
    assert s1.cors_origins_list == ["https://cosmoscope.vercel.app", "http://localhost:5173"]

    s2 = Settings(database_url="postgres://user:pass@host/db")
    assert s2.normalized_database_url == "postgresql+psycopg2://user:pass@host/db"
