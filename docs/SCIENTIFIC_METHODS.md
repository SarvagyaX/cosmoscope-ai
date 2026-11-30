# COSMOSCOPE AI — Scientific Methods, Formulas, and Assumptions

All constants are sourced from `astropy.constants` (CODATA / IAU nominal constants).

## 1. Schwarzschild Radius Calculator

- **Formula**: $r_s = \frac{2GM}{c^2}$
- **Derived quantities**:
  - Photon sphere: $r_{\text{ph}} = 1.5\,r_s$
  - Innermost Stable Circular Orbit (ISCO): $r_{\text{ISCO}} = 3\,r_s$
  - Hawking temperature: $T_H = \frac{\hbar c^3}{8\pi G M k_B}$
- **Assumptions**: Static, spherically symmetric, uncharged Schwarzschild black hole ($a = 0$, $Q = 0$).

## 2. Cosmological Distance Calculator

- **Library**: `astropy.cosmology` (`Planck18`, `Planck15`, `WMAP9`, or `FlatLambdaCDM`).
- **Relations**:
  - Comoving distance: $d_C(z) = \frac{c}{H_0} \int_0^z \frac{dz'}{E(z')}$
  - Luminosity distance (flat): $d_L(z) = (1+z)\,d_C(z)$
  - Angular diameter distance (flat): $d_A(z) = \frac{d_C(z)}{1+z}$
- **Assumptions**: Spatially flat FLRW universe ($\Omega_k = 0$), homogeneous and isotropic on cosmological scales.

## 3. Keplerian Orbital Period Calculator

- **Formula**: $T = 2\pi\sqrt{\frac{a^3}{GM}}$, $v_{\text{circ}} = \sqrt{\frac{GM}{a}}$, $v_{\text{esc}} = \sqrt{\frac{2GM}{a}}$
- **Assumptions**: Two-body Newtonian approximation with companion mass $m \ll M$.

## 4. Stellar Properties Calculator

- **Formula**: Stefan–Boltzmann law $L = 4\pi R^2 \sigma_{\text{SB}} T_{\text{eff}}^4$, Wien displacement $\lambda_{\max} = b / T_{\text{eff}}$.
- **Assumptions**: Ideal spherical blackbody photosphere; ignores limb darkening and extinction.

## 5. Exoplanet Equilibrium Temperature Calculator

- **Formula**:
  - Full redistribution ($4\pi$): $T_{\text{eq}} = \left[\frac{L_*(1 - A_B)}{16\pi \sigma_{\text{SB}} a^2}\right]^{1/4}$
  - Dayside-only ($2\pi$): $T_{\text{eq}} = \left[\frac{L_*(1 - A_B)}{8\pi \sigma_{\text{SB}} a^2}\right]^{1/4}$
- **Important Caveat**: Equilibrium temperature is **not** actual surface temperature; it omits atmospheric greenhouse warming and internal planetary heat flux.

## 6. Gravitational-Wave Binary Inspiral (Educational)

- **Formulas**:
  - Chirp mass: $\mathcal{M} = \frac{(m_1 m_2)^{3/5}}{(m_1 + m_2)^{1/5}}$
  - Newtonian quadrupole strain scale: $h_0 = \frac{4}{d_L}\left(\frac{G\mathcal{M}}{c^2}\right)^{5/3}\left(\frac{\pi f}{c}\right)^{2/3}$
  - Peters coalescence time: $\tau = \frac{5}{256}\frac{c^5}{(G\mathcal{M})^{5/3}(\pi f)^{8/3}}$
- **Limitations**: Leading-order Newtonian point-particle quadrupole approximation only; not precision Bayesian parameter estimation and invalid near/above $f_{\text{ISCO}}$.

## 7. Gaia Distance Estimation

- **Formula**: $d_{\text{pc}} = 1000 / \varpi_{\text{mas}}$ applied **only** when $\varpi > 0$ and $\varpi / \sigma_\varpi \ge 5$.
- **TAP Sources**: Primary ESA Gaia TAP (`gea.esac.esa.int/tap-server/tap/sync`) with automatic fallback to official ARI-Gaia DR3 TAP mirror (`gaia.ari.uni-heidelberg.de/tap/sync`).

## 8. GWOSC Observed Strain Signal Processing

- **Data Provenance**: 32-second 4096 Hz public strain `.txt.gz` archives retrieved from GWOSC API v2 (`/api/v2/event-versions/{id}/strain-files`), strictly separated (`data_mode = "observed"`) from analytical educational models (`data_mode = "synthetic_educational"`).
- **Filtering**: 4th-order zero-phase Butterworth bandpass (`35–350 Hz`, `scipy.signal.sosfiltfilt`) to attenuate low-frequency seismic drift and high-frequency shot noise, plus Hann-windowed single-sided FFT (`scipy.fft.rfft`).
