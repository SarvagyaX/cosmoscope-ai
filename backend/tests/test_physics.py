"""Unit and API tests for deterministic astrophysics calculators."""

import math

from fastapi.testclient import TestClient


def test_schwarzschild_radius_solar_mass(client: TestClient):
    resp = client.post("/api/physics/black-hole", json={"mass": 1.0, "mass_unit": "solar_mass"})
    assert resp.status_code == 200
    data = resp.json()
    # 1 M_sun Schwarzschild radius is ~2.95325 km
    assert math.isclose(data["schwarzschild_radius_km"], 2.95325, rel_tol=1e-3)
    assert math.isclose(data["photon_sphere_km"], 1.5 * data["schwarzschild_radius_km"], rel_tol=1e-6)
    assert "r_s = 2 * G * M / c^2" in data["formula"]


def test_cosmological_distance_planck18(client: TestClient):
    resp = client.post("/api/physics/cosmology", json={"redshift": 1.0, "model": "Planck18"})
    assert resp.status_code == 200
    data = resp.json()
    # At z=1 under Planck18: d_L = (1+z) * d_C = 2 * d_C, d_A = d_C / 2
    assert math.isclose(data["luminosity_distance_mpc"], 2.0 * data["comoving_distance_mpc"], rel_tol=1e-5)
    assert math.isclose(data["angular_diameter_distance_mpc"], 0.5 * data["comoving_distance_mpc"], rel_tol=1e-5)
    assert 7.5 < data["lookback_time_gyr"] < 8.5


def test_orbital_period_earth_around_sun(client: TestClient):
    resp = client.post(
        "/api/physics/orbit",
        json={"central_mass": 1.0, "mass_unit": "solar_mass", "orbital_radius": 1.0, "radius_unit": "au"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert math.isclose(data["orbital_period_days"], 365.256, rel_tol=1e-2)
    assert math.isclose(data["orbital_velocity_km_s"], 29.78, rel_tol=1e-2)


def test_stellar_properties_solar_values(client: TestClient):
    resp = client.post(
        "/api/physics/stellar",
        json={"solve_for": "luminosity", "radius_solar": 1.0, "temperature_k": 5772.0},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert math.isclose(data["luminosity_solar"], 1.0, rel_tol=1e-2)
    assert "G-type" in data["spectral_class_estimate"]


def test_exoplanet_equilibrium_temp_earth_baseline(client: TestClient):
    resp = client.post(
        "/api/physics/exoplanet-temperature",
        json={
            "stellar_luminosity_solar": 1.0,
            "orbital_distance_au": 1.0,
            "bond_albedo": 0.30,
            "redistribution": "full",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert 250.0 < data["equilibrium_temperature_k"] < 260.0
    assert "NOT actual surface temperature" in data["explanation"]


def test_gravitational_wave_inspiral_gw150914_scale(client: TestClient):
    resp = client.post(
        "/api/physics/gravitational-wave",
        json={
            "mass_1_solar": 35.6,
            "mass_2_solar": 30.6,
            "luminosity_distance_mpc": 440.0,
            "gw_frequency_hz": 100.0,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert math.isclose(data["chirp_mass_solar"], 28.7, rel_tol=2e-2)
    assert data["characteristic_strain_h0"] > 0.0
    assert len(data["limitations"]) >= 1


def test_invalid_scientific_inputs_rejected(client: TestClient):
    assert client.post("/api/physics/black-hole", json={"mass": -5.0, "mass_unit": "solar_mass"}).status_code == 422
    assert client.post("/api/physics/cosmology", json={"redshift": -0.2, "model": "Planck18"}).status_code == 422
    assert client.post(
        "/api/physics/exoplanet-temperature",
        json={"stellar_luminosity_solar": 1.0, "orbital_distance_au": 1.0, "bond_albedo": 1.2},
    ).status_code == 422


def test_cosmological_distance_z_zero_and_custom_model(client: TestClient):
    z0_resp = client.post("/api/physics/cosmology", json={"redshift": 0.0, "model": "Planck18"})
    assert z0_resp.status_code == 200
    z0_data = z0_resp.json()
    assert math.isclose(z0_data["comoving_distance_mpc"], 0.0, abs_tol=1e-9)
    assert math.isclose(z0_data["luminosity_distance_mpc"], 0.0, abs_tol=1e-9)
    assert math.isclose(z0_data["lookback_time_gyr"], 0.0, abs_tol=1e-9)

    custom_resp = client.post(
        "/api/physics/cosmology",
        json={"redshift": 0.5, "model": "CustomFlatLCDM", "h0": 70.0, "omega_m0": 0.3},
    )
    assert custom_resp.status_code == 200
    custom_data = custom_resp.json()
    assert math.isclose(custom_data["h0_km_s_mpc"], 70.0, rel_tol=1e-5)
    assert math.isclose(custom_data["omega_m0"], 0.3, rel_tol=1e-5)
    assert "CustomFlatLCDM" in custom_data["model_name"]


def test_stellar_solve_for_radius_and_temperature(client: TestClient):
    r_resp = client.post(
        "/api/physics/stellar",
        json={"solve_for": "radius", "luminosity_solar": 1.0, "temperature_k": 5772.0},
    )
    assert r_resp.status_code == 200
    assert math.isclose(r_resp.json()["radius_solar"], 1.0, rel_tol=1e-2)

    t_resp = client.post(
        "/api/physics/stellar",
        json={"solve_for": "temperature", "luminosity_solar": 1.0, "radius_solar": 1.0},
    )
    assert t_resp.status_code == 200
    assert math.isclose(t_resp.json()["temperature_k"], 5772.0, rel_tol=1e-2)


def test_exoplanet_zero_albedo_dayside_and_unit_conversions(client: TestClient):
    full_resp = client.post(
        "/api/physics/exoplanet-temperature",
        json={
            "stellar_luminosity_solar": 1.0,
            "orbital_distance_au": 1.0,
            "bond_albedo": 0.0,
            "redistribution": "full",
        },
    )
    dayside_resp = client.post(
        "/api/physics/exoplanet-temperature",
        json={
            "stellar_luminosity_solar": 1.0,
            "orbital_distance_au": 1.0,
            "bond_albedo": 0.0,
            "redistribution": "dayside",
        },
    )
    assert full_resp.status_code == 200
    assert dayside_resp.status_code == 200
    ratio = dayside_resp.json()["equilibrium_temperature_k"] / full_resp.json()["equilibrium_temperature_k"]
    assert math.isclose(ratio, 2.0**0.25, rel_tol=1e-4)

    # Earth-mass black hole Schwarzschild radius (~8.87 mm)
    earth_bh = client.post("/api/physics/black-hole", json={"mass": 1.0, "mass_unit": "earth_mass"})
    assert earth_bh.status_code == 200
    assert math.isclose(earth_bh.json()["schwarzschild_radius_m"], 0.00887, rel_tol=2e-2)

    # Extreme overflow input rejected cleanly
    overflow = client.post("/api/physics/black-hole", json={"mass": 1e308, "mass_unit": "solar_mass"})
    assert overflow.status_code == 422
