"""Deterministic astrophysics calculation engine backed by Astropy constants and cosmology."""

import math
from typing import Dict

from astropy import constants as const
from astropy import units as u
from astropy.cosmology import WMAP9, FlatLambdaCDM, Planck15, Planck18

from app.schemas.physics import (
    BlackHoleRequest,
    BlackHoleResponse,
    CosmologyRequest,
    CosmologyResponse,
    ExoplanetTempRequest,
    ExoplanetTempResponse,
    GravitationalWaveCalcRequest,
    GravitationalWaveCalcResponse,
    OrbitRequest,
    OrbitResponse,
    StellarRequest,
    StellarResponse,
)

G = float(const.G.si.value)
C = float(const.c.si.value)
HBAR = float(const.hbar.si.value)
K_B = float(const.k_B.si.value)
SIGMA_SB = float(const.sigma_sb.si.value)
B_WIEN = float(const.b_wien.si.value)
M_SUN = float(const.M_sun.si.value)
M_EARTH = float(const.M_earth.si.value)
M_JUP = float(const.M_jup.si.value)
R_SUN = float(const.R_sun.si.value)
R_EARTH = float(const.R_earth.si.value)
L_SUN = float(const.L_sun.si.value)
AU_M = float(const.au.si.value)
MPC_M = float(u.Mpc.to(u.m))

MASS_TO_KG: Dict[str, float] = {
    "kg": 1.0,
    "solar_mass": M_SUN,
    "earth_mass": M_EARTH,
    "jupiter_mass": M_JUP,
}

RADIUS_TO_M: Dict[str, float] = {
    "m": 1.0,
    "km": 1000.0,
    "au": AU_M,
    "earth_radius": R_EARTH,
}


def _spectral_class(temp_k: float) -> str:
    if temp_k >= 30000:
        return "O-type (blue supergiant/main sequence)"
    if temp_k >= 10000:
        return "B-type (blue-white)"
    if temp_k >= 7500:
        return "A-type (white)"
    if temp_k >= 6000:
        return "F-type (yellow-white)"
    if temp_k >= 5200:
        return "G-type (solar-like yellow)"
    if temp_k >= 3700:
        return "K-type (orange)"
    return "M-type (red dwarf/giant)"


def calculate_black_hole_properties(req: BlackHoleRequest) -> BlackHoleResponse:
    """Compute Schwarzschild radius and related relativistic horizon scales."""
    mass_kg = req.mass * MASS_TO_KG[req.mass_unit]
    if not math.isfinite(mass_kg) or mass_kg <= 0:
        raise ValueError("Mass must resolve to a finite positive physical value.")

    r_s = (2.0 * G * mass_kg) / (C**2)
    r_s_km = r_s / 1000.0
    photon_sphere_km = 1.5 * r_s_km
    isco_km = 3.0 * r_s_km
    t_hawking = (HBAR * (C**3)) / (8.0 * math.pi * G * mass_kg * K_B)
    kappa = (C**4) / (4.0 * G * mass_kg)
    if not all(math.isfinite(v) for v in (r_s, r_s_km, t_hawking, kappa)):
        raise ValueError("Input mass is outside representable floating-point physical bounds.")

    return BlackHoleResponse(
        input_mass=req.mass,
        input_unit=req.mass_unit,
        mass_kg=mass_kg,
        mass_solar=mass_kg / M_SUN,
        schwarzschild_radius_m=r_s,
        schwarzschild_radius_km=r_s_km,
        photon_sphere_km=photon_sphere_km,
        isco_radius_km=isco_km,
        hawking_temperature_k=t_hawking,
        surface_gravity_m_s2=kappa,
        formula="r_s = 2 * G * M / c^2",
        substituted_values=(
            f"r_s = 2 * ({G:.6e} m^3 kg^-1 s^-2) * ({mass_kg:.6e} kg) / ({C:.6e} m/s)^2 "
            f"= {r_s:.6e} m ({r_s_km:.6e} km)"
        ),
        explanation=(
            f"A non-rotating, uncharged black hole of {mass_kg / M_SUN:.4g} M_sun has an event horizon "
            f"at the Schwarzschild radius r_s = {r_s_km:.4g} km, an unstable circular photon sphere at "
            f"1.5 r_s = {photon_sphere_km:.4g} km, and an innermost stable circular orbit (ISCO) at "
            f"3 r_s = {isco_km:.4g} km."
        ),
        assumptions=[
            "Assumes a static, spherically symmetric, uncharged Schwarzschild black hole (a = 0, Q = 0).",
            "Constants sourced from astropy.constants (CODATA/IAU).",
        ],
        units={
            "mass_kg": "kg",
            "mass_solar": "M_sun",
            "schwarzschild_radius_m": "m",
            "schwarzschild_radius_km": "km",
            "photon_sphere_km": "km",
            "isco_radius_km": "km",
            "hawking_temperature_k": "K",
            "surface_gravity_m_s2": "m/s^2",
        },
    )


def calculate_cosmological_distance(req: CosmologyRequest) -> CosmologyResponse:
    """Compute cosmological distances and lookback time via Astropy cosmology."""
    if req.model == "Planck18":
        cosmo = Planck18
        model_label = "Planck18 (Flat ΛCDM)"
    elif req.model == "Planck15":
        cosmo = Planck15
        model_label = "Planck15 (Flat ΛCDM)"
    elif req.model == "WMAP9":
        cosmo = WMAP9
        model_label = "WMAP9 (Flat ΛCDM)"
    else:
        cosmo = FlatLambdaCDM(H0=req.h0 or 67.4, Om0=req.omega_m0 or 0.315)
        model_label = f"CustomFlatLCDM (H0={cosmo.H0.value:.2f}, Ωm0={cosmo.Om0:.3f})"

    z = req.redshift
    d_c = float(cosmo.comoving_distance(z).to(u.Mpc).value)
    d_l = float(cosmo.luminosity_distance(z).to(u.Mpc).value)
    d_a = float(cosmo.angular_diameter_distance(z).to(u.Mpc).value)
    t_lb = float(cosmo.lookback_time(z).to(u.Gyr).value)
    age_z = float(cosmo.age(z).to(u.Gyr).value)
    hz = float(cosmo.H(z).to(u.km / u.s / u.Mpc).value)
    if not all(math.isfinite(v) for v in (d_c, d_l, d_a, t_lb, age_z, hz)):
        raise ValueError("Cosmological distance parameters exceed finite floating-point computation range.")

    return CosmologyResponse(
        redshift=z,
        model_name=model_label,
        h0_km_s_mpc=float(cosmo.H0.value),
        omega_m0=float(cosmo.Om0),
        omega_lambda0=float(cosmo.Ode0),
        comoving_distance_mpc=d_c,
        luminosity_distance_mpc=d_l,
        angular_diameter_distance_mpc=d_a,
        lookback_time_gyr=t_lb,
        age_at_z_gyr=age_z,
        hubble_at_z_km_s_mpc=hz,
        formula="d_C(z) = (c/H0) ∫_0^z dz' / E(z'),  d_L = (1+z) d_C,  d_A = d_C / (1+z)",
        explanation=(
            f"At redshift z = {z:.4f} under {model_label}, the comoving distance is {d_c:.3f} Mpc, "
            f"luminosity distance is {d_l:.3f} Mpc (larger by (1+z) due to photon energy redshift and "
            f"time dilation), and angular diameter distance is {d_a:.3f} Mpc. Light left the source "
            f"{t_lb:.3f} Gyr ago when the universe was {age_z:.3f} Gyr old."
        ),
        assumptions=[
            "Spatially flat FLRW Friedmann-Lemaître-Robertson-Walker metric (Ω_k = 0).",
            "Homogeneous and isotropic universe on cosmological scales.",
            f"Parameters: H0 = {cosmo.H0.value:.2f} km/s/Mpc, Ω_m0 = {cosmo.Om0:.4f}, Ω_Λ0 = {cosmo.Ode0:.4f}.",
        ],
        units={
            "comoving_distance_mpc": "Mpc",
            "luminosity_distance_mpc": "Mpc",
            "angular_diameter_distance_mpc": "Mpc",
            "lookback_time_gyr": "Gyr",
            "age_at_z_gyr": "Gyr",
            "hubble_at_z_km_s_mpc": "km/(s·Mpc)",
        },
    )


def calculate_orbital_properties(req: OrbitRequest) -> OrbitResponse:
    """Compute Keplerian orbital period and circular velocities."""
    mass_kg = req.central_mass * MASS_TO_KG[req.mass_unit]
    a_m = req.orbital_radius * RADIUS_TO_M[req.radius_unit]
    if mass_kg <= 0 or a_m <= 0:
        raise ValueError("Central mass and orbital radius must be strictly positive.")

    period_s = 2.0 * math.pi * math.sqrt((a_m**3) / (G * mass_kg))
    period_days = period_s / 86400.0
    period_years = period_s / (365.25 * 86400.0)
    v_orb = math.sqrt((G * mass_kg) / a_m)
    v_esc = math.sqrt(2.0) * v_orb
    if not all(math.isfinite(v) for v in (period_s, v_orb, v_esc)):
        raise ValueError("Orbital parameters exceed finite floating-point computation range.")

    return OrbitResponse(
        central_mass_kg=mass_kg,
        semi_major_axis_m=a_m,
        semi_major_axis_au=a_m / AU_M,
        orbital_period_seconds=period_s,
        orbital_period_days=period_days,
        orbital_period_years=period_years,
        orbital_velocity_m_s=v_orb,
        orbital_velocity_km_s=v_orb / 1000.0,
        escape_velocity_km_s=v_esc / 1000.0,
        formula="T = 2π * sqrt(a^3 / (G * M)),  v_circ = sqrt(G * M / a)",
        substituted_values=(
            f"T = 2π * sqrt(({a_m:.4e} m)^3 / ({G:.6e} * {mass_kg:.4e} kg)) "
            f"= {period_days:.4f} days ({period_years:.5f} yr)"
        ),
        explanation=(
            f"At semi-major axis {a_m / AU_M:.4g} AU around a {mass_kg / M_SUN:.4g} M_sun body, "
            f"the Keplerian orbital period is {period_days:.4g} days ({period_years:.4g} Julian years), "
            f"with mean circular orbital speed {v_orb / 1000.0:.4g} km/s."
        ),
        assumptions=[
            "Two-body Newtonian gravity with companion mass m << central mass M.",
            "Mean orbital speed assumes circular orbit (eccentricity e = 0); period applies to any e with semi-major axis a.",
            "Ignores general relativistic precession and third-body perturbations.",
        ],
        units={
            "central_mass_kg": "kg",
            "semi_major_axis_m": "m",
            "semi_major_axis_au": "AU",
            "orbital_period_seconds": "s",
            "orbital_period_days": "days",
            "orbital_period_years": "yr",
            "orbital_velocity_m_s": "m/s",
            "orbital_velocity_km_s": "km/s",
            "escape_velocity_km_s": "km/s",
        },
    )


def calculate_stellar_properties(req: StellarRequest) -> StellarResponse:
    """Solve Stefan-Boltzmann stellar luminosity-radius-temperature relation."""
    if req.solve_for == "luminosity":
        if req.radius_solar is None or req.temperature_k is None:
            raise ValueError("radius_solar and temperature_k are required when solving for luminosity.")
        r_solar = req.radius_solar
        t_k = req.temperature_k
        r_m = r_solar * R_SUN
        lum_w = 4.0 * math.pi * (r_m**2) * SIGMA_SB * (t_k**4)
        lum_solar = lum_w / L_SUN
        subst = f"L = 4π * ({r_m:.4e} m)^2 * ({SIGMA_SB:.6e}) * ({t_k:.1f} K)^4 = {lum_solar:.4g} L_sun"
    elif req.solve_for == "radius":
        if req.luminosity_solar is None or req.temperature_k is None:
            raise ValueError("luminosity_solar and temperature_k are required when solving for radius.")
        lum_solar = req.luminosity_solar
        t_k = req.temperature_k
        lum_w = lum_solar * L_SUN
        r_m = math.sqrt(lum_w / (4.0 * math.pi * SIGMA_SB * (t_k**4)))
        r_solar = r_m / R_SUN
        subst = f"R = sqrt({lum_w:.4e} W / (4π * {SIGMA_SB:.6e} * ({t_k:.1f} K)^4)) = {r_solar:.4g} R_sun"
    else:  # temperature
        if req.luminosity_solar is None or req.radius_solar is None:
            raise ValueError("luminosity_solar and radius_solar are required when solving for temperature.")
        lum_solar = req.luminosity_solar
        r_solar = req.radius_solar
        lum_w = lum_solar * L_SUN
        r_m = r_solar * R_SUN
        t_k = (lum_w / (4.0 * math.pi * (r_m**2) * SIGMA_SB)) ** 0.25
        subst = f"T_eff = ({lum_w:.4e} W / (4π * ({r_m:.4e} m)^2 * {SIGMA_SB:.6e}))^(1/4) = {t_k:.2f} K"

    peak_nm = (B_WIEN / t_k) * 1e9
    if not all(math.isfinite(v) for v in (lum_w, lum_solar, r_m, r_solar, t_k, peak_nm)):
        raise ValueError("Stellar parameters exceed finite floating-point computation range.")
    return StellarResponse(
        solved_for=req.solve_for,
        luminosity_watts=lum_w,
        luminosity_solar=lum_solar,
        radius_m=r_m,
        radius_solar=r_solar,
        temperature_k=t_k,
        peak_wavelength_nm=peak_nm,
        spectral_class_estimate=_spectral_class(t_k),
        formula="L = 4π * R^2 * σ_SB * T_eff^4",
        substituted_values=subst,
        explanation=(
            f"Under the blackbody Stefan-Boltzmann relation, a star of radius {r_solar:.4g} R_sun and "
            f"effective temperature {t_k:.1f} K radiates {lum_solar:.4g} L_sun ({lum_w:.3e} W), with "
            f"Wien peak emission near {peak_nm:.1f} nm ({_spectral_class(t_k)})."
        ),
        assumptions=[
            "Models the stellar photosphere as an ideal spherical blackbody radiator.",
            "Neglects limb darkening, rotational oblateness, and circumstellar dust extinction.",
            "Solar reference constants from astropy.constants (IAU 2015 nominal values).",
        ],
        units={
            "luminosity_watts": "W",
            "luminosity_solar": "L_sun",
            "radius_m": "m",
            "radius_solar": "R_sun",
            "temperature_k": "K",
            "peak_wavelength_nm": "nm",
        },
    )


def calculate_exoplanet_temperature(req: ExoplanetTempRequest) -> ExoplanetTempResponse:
    """Compute simplified radiative equilibrium temperature (not actual surface temperature)."""
    lum_w = req.stellar_luminosity_solar * L_SUN
    a_m = req.orbital_distance_au * AU_M
    # Energy balance: pi R_p^2 (1 - A_B) * L / (4 pi a^2) = f_area * R_p^2 * sigma * T_eq^4
    # Full redistribution: radiating area = 4 pi R_p^2 => denominator = 16 pi sigma a^2 (factor 4)
    # Dayside-only redistribution: radiating area = 2 pi R_p^2 => denominator = 8 pi sigma a^2 (factor 2)
    redistribution_denom = 16.0 if req.redistribution == "full" else 8.0
    redistribution_factor = 0.25 if req.redistribution == "full" else 0.5

    t_eq = ((lum_w * (1.0 - req.bond_albedo)) / (redistribution_denom * math.pi * SIGMA_SB * (a_m**2))) ** 0.25
    insolation = req.stellar_luminosity_solar / (req.orbital_distance_au**2)
    if not (math.isfinite(t_eq) and math.isfinite(insolation)):
        raise ValueError("Exoplanet equilibrium temperature parameters exceed finite computation range.")

    return ExoplanetTempResponse(
        equilibrium_temperature_k=t_eq,
        equilibrium_temperature_c=t_eq - 273.15,
        insolation_earth_flux=insolation,
        bond_albedo=req.bond_albedo,
        redistribution_mode=req.redistribution,
        redistribution_factor=redistribution_factor,
        formula="T_eq = [ L_* * (1 - A_B) / (16π * σ_SB * a^2) ]^(1/4)  (full)  or  / (8π...) (dayside)",
        substituted_values=(
            f"T_eq = [ ({lum_w:.3e} W) * (1 - {req.bond_albedo:.2f}) / "
            f"({int(redistribution_denom)}π * {SIGMA_SB:.6e} * ({a_m:.3e} m)^2) ]^(1/4) = {t_eq:.2f} K"
        ),
        explanation=(
            f"Radiative equilibrium temperature is {t_eq:.1f} K ({t_eq - 273.15:.1f} °C) at "
            f"incident stellar flux {insolation:.3g} S_earth. Note: equilibrium temperature is NOT "
            f"actual surface temperature, because it omits atmospheric greenhouse warming and internal heat."
        ),
        assumptions=[
            "Radiative energy balance only; does NOT predict actual surface temperature.",
            "Ignores greenhouse effect (e.g., Earth T_eq ≈ 255 K vs actual mean surface ~288 K).",
            "Assumes circular orbit at distance a and uniform Bond albedo A_B.",
        ],
        units={
            "equilibrium_temperature_k": "K",
            "equilibrium_temperature_c": "°C",
            "insolation_earth_flux": "S_earth",
        },
    )


def calculate_gravitational_wave_inspiral(
    req: GravitationalWaveCalcRequest,
) -> GravitationalWaveCalcResponse:
    """Educational Newtonian quadrupole binary inspiral parameter calculator."""
    m1 = req.mass_1_solar
    m2 = req.mass_2_solar
    m_tot = m1 + m2
    mu = (m1 * m2) / m_tot
    eta = mu / m_tot
    chirp_solar = ((m1 * m2) ** 0.6) / (m_tot**0.2)

    m_tot_kg = m_tot * M_SUN
    chirp_kg = chirp_solar * M_SUN
    d_l_m = req.luminosity_distance_mpc * MPC_M
    f = req.gw_frequency_hz

    # ISCO GW frequency (twice orbital frequency at r = 6GM/c^2)
    f_isco = (C**3) / ((6.0**1.5) * math.pi * G * m_tot_kg)

    # Leading-order quadrupole characteristic strain amplitude
    h0 = (4.0 / d_l_m) * ((G * chirp_kg / (C**2)) ** (5.0 / 3.0)) * (((math.pi * f) / C) ** (2.0 / 3.0))

    # Time to coalescence from frequency f (Peters 1964)
    tau = (5.0 / 256.0) * (C**5) / (((G * chirp_kg) ** (5.0 / 3.0)) * ((math.pi * f) ** (8.0 / 3.0)))

    # Frequency chirp rate df/dt
    f_dot = (96.0 / 5.0) * (math.pi ** (8.0 / 3.0)) * (((G * chirp_kg) / (C**3)) ** (5.0 / 3.0)) * (f ** (11.0 / 3.0))

    # Quadrupole GW luminosity
    l_gw = (32.0 / 5.0) * ((C**5) / G) * (eta**2) * (((G * m_tot_kg * math.pi * f) / (C**3)) ** (10.0 / 3.0))
    if not all(math.isfinite(v) for v in (f_isco, h0, tau, f_dot, l_gw)):
        raise ValueError("Gravitational-wave inspiral parameters exceed finite computation range.")

    return GravitationalWaveCalcResponse(
        mass_1_solar=m1,
        mass_2_solar=m2,
        total_mass_solar=m_tot,
        reduced_mass_solar=mu,
        chirp_mass_solar=chirp_solar,
        symmetric_mass_ratio=eta,
        isco_gw_frequency_hz=f_isco,
        characteristic_strain_h0=h0,
        time_to_merger_s=tau,
        frequency_derivative_hz_s=f_dot,
        gw_luminosity_watts=l_gw,
        formula="M_c = (m1*m2)^(3/5)/(m1+m2)^(1/5),  τ = (5/256) c^5 / [(G*M_c)^(5/3) (πf)^(8/3)]",
        substituted_values=(
            f"M_c = ({m1}*{m2})^(3/5)/({m_tot})^(1/5) = {chirp_solar:.3f} M_sun; "
            f"h0(f={f} Hz, d_L={req.luminosity_distance_mpc} Mpc) = {h0:.3e}"
        ),
        explanation=(
            f"For a {m1:.2f} + {m2:.2f} M_sun binary at {req.luminosity_distance_mpc:.1f} Mpc, the chirp mass "
            f"is {chirp_solar:.3f} M_sun and the Schwarzschild ISCO GW frequency is {f_isco:.1f} Hz. "
            f"At f = {f:.1f} Hz, the leading-order strain amplitude is h0 ≈ {h0:.3e} with {tau:.4g} s "
            f"remaining until point-mass coalescence."
        ),
        assumptions=[
            "Leading-order Newtonian point-particle quadrupole approximation (Peters 1964).",
            "Assumes quasi-circular inspiral with zero eccentricity and non-spinning components.",
            "Evaluated in the source-frame/non-cosmological limit for educational scale analysis.",
        ],
        limitations=[
            "NOT precision Bayesian parameter estimation (does not include Post-Newtonian, spin-precession, merger, or ringdown numerical-relativity terms).",
            "Breaks down near and above f_ISCO where strong-field merger physics dominates.",
        ],
        units={
            "total_mass_solar": "M_sun",
            "reduced_mass_solar": "M_sun",
            "chirp_mass_solar": "M_sun",
            "isco_gw_frequency_hz": "Hz",
            "characteristic_strain_h0": "dimensionless (ΔL/L)",
            "time_to_merger_s": "s",
            "frequency_derivative_hz_s": "Hz/s",
            "gw_luminosity_watts": "W",
        },
    )
