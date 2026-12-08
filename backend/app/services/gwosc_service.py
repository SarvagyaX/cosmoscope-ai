"""GWOSC Gravitational Wave Open Science Center service and observed/educational waveform analyzer."""

import gzip
import io
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np
from scipy.fft import rfft, rfftfreq
from scipy.signal import butter, sosfiltfilt

from app.config import get_settings
from app.schemas.gravitational_waves import (
    GWEventListResponse,
    GWEventRecord,
    GWFrequencyPoint,
    GWStrainPoint,
    GWWaveformResponse,
)
from app.utils.cache import archive_cache
from app.utils.http import get_with_retry

MAX_STRAIN_DOWNLOAD_BYTES = 6_000_000  # Safety cap (6 MB) to avoid downloading 4096s 500MB archives

# Real catalog parameters sourced from GWOSC GWTC publications
# Used ONLY when GWOSC live API is unreachable or times out.
REFERENCE_GW_EVENTS: List[Dict[str, Any]] = [
    {
        "event_id": "GW150914-v3",
        "common_name": "GW150914",
        "catalog": "GWTC-1-confident",
        "gps_time": 1126259462.4,
        "utc_time": "2015-09-14T09:50:45Z",
        "classification": "BBH",
        "mass_1_source": 35.6,
        "mass_1_lower": -3.1,
        "mass_1_upper": 4.7,
        "mass_2_source": 30.6,
        "mass_2_lower": -4.4,
        "mass_2_upper": 3.0,
        "total_mass_source": 66.2,
        "chirp_mass_source": 28.6,
        "final_mass_source": 63.1,
        "luminosity_distance": 440.0,
        "luminosity_distance_lower": -170.0,
        "luminosity_distance_upper": 150.0,
        "redshift": 0.09,
        "network_matched_filter_snr": 24.4,
        "far": 1e-7,
        "detectors": ["H1", "L1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-1-confident/GW150914/v3/",
    },
    {
        "event_id": "GW151226-v2",
        "common_name": "GW151226",
        "catalog": "GWTC-1-confident",
        "gps_time": 1135136350.6,
        "utc_time": "2015-12-26T03:38:53Z",
        "classification": "BBH",
        "mass_1_source": 13.7,
        "mass_1_lower": -3.2,
        "mass_1_upper": 8.8,
        "mass_2_source": 7.7,
        "mass_2_lower": -2.5,
        "mass_2_upper": 2.2,
        "total_mass_source": 21.5,
        "chirp_mass_source": 8.9,
        "final_mass_source": 20.5,
        "luminosity_distance": 450.0,
        "luminosity_distance_lower": -190.0,
        "luminosity_distance_upper": 180.0,
        "redshift": 0.09,
        "network_matched_filter_snr": 13.1,
        "far": 1e-7,
        "detectors": ["H1", "L1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-1-confident/GW151226/v2/",
    },
    {
        "event_id": "GW170104-v2",
        "common_name": "GW170104",
        "catalog": "GWTC-1-confident",
        "gps_time": 1167559936.6,
        "utc_time": "2017-01-04T10:11:58Z",
        "classification": "BBH",
        "mass_1_source": 30.8,
        "mass_1_lower": -5.6,
        "mass_1_upper": 7.3,
        "mass_2_source": 20.0,
        "mass_2_lower": -4.6,
        "mass_2_upper": 4.9,
        "total_mass_source": 51.0,
        "chirp_mass_source": 21.4,
        "final_mass_source": 48.9,
        "luminosity_distance": 990.0,
        "luminosity_distance_lower": -430.0,
        "luminosity_distance_upper": 440.0,
        "redshift": 0.20,
        "network_matched_filter_snr": 13.0,
        "far": 1e-7,
        "detectors": ["H1", "L1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-1-confident/GW170104/v2/",
    },
    {
        "event_id": "GW170814-v3",
        "common_name": "GW170814",
        "catalog": "GWTC-1-confident",
        "gps_time": 1186741861.5,
        "utc_time": "2017-08-14T10:30:43Z",
        "classification": "BBH",
        "mass_1_source": 30.6,
        "mass_1_lower": -3.0,
        "mass_1_upper": 5.6,
        "mass_2_source": 25.2,
        "mass_2_lower": -4.0,
        "mass_2_upper": 2.8,
        "total_mass_source": 55.9,
        "chirp_mass_source": 24.1,
        "final_mass_source": 53.2,
        "luminosity_distance": 600.0,
        "luminosity_distance_lower": -220.0,
        "luminosity_distance_upper": 150.0,
        "redshift": 0.12,
        "network_matched_filter_snr": 15.9,
        "far": 1e-7,
        "detectors": ["H1", "L1", "V1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-1-confident/GW170814/v3/",
    },
    {
        "event_id": "GW170817-v3",
        "common_name": "GW170817",
        "catalog": "GWTC-1-confident",
        "gps_time": 1187008882.4,
        "utc_time": "2017-08-17T12:41:04Z",
        "classification": "BNS",
        "mass_1_source": 1.46,
        "mass_1_lower": -0.10,
        "mass_1_upper": 0.12,
        "mass_2_source": 1.27,
        "mass_2_lower": -0.09,
        "mass_2_upper": 0.09,
        "total_mass_source": 2.73,
        "chirp_mass_source": 1.186,
        "final_mass_source": None,
        "luminosity_distance": 40.0,
        "luminosity_distance_lower": -15.0,
        "luminosity_distance_upper": 7.0,
        "redshift": 0.01,
        "network_matched_filter_snr": 33.0,
        "far": 1e-7,
        "detectors": ["H1", "L1", "V1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-1-confident/GW170817/v3/",
    },
    {
        "event_id": "GW190412-v3",
        "common_name": "GW190412",
        "catalog": "GWTC-2.1-confident",
        "gps_time": 1239082262.2,
        "utc_time": "2019-04-12T05:30:44Z",
        "classification": "BBH",
        "mass_1_source": 27.7,
        "mass_1_lower": -6.0,
        "mass_1_upper": 6.0,
        "mass_2_source": 9.0,
        "mass_2_lower": -1.4,
        "mass_2_upper": 2.0,
        "total_mass_source": 36.7,
        "chirp_mass_source": 13.3,
        "final_mass_source": 35.6,
        "luminosity_distance": 720.0,
        "luminosity_distance_lower": -220.0,
        "luminosity_distance_upper": 240.0,
        "redshift": 0.15,
        "network_matched_filter_snr": 19.0,
        "far": 1e-7,
        "detectors": ["H1", "L1", "V1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-2.1-confident/GW190412/v3/",
    },
    {
        "event_id": "GW190521-v3",
        "common_name": "GW190521",
        "catalog": "GWTC-2.1-confident",
        "gps_time": 1242442967.4,
        "utc_time": "2019-05-21T03:02:29Z",
        "classification": "BBH",
        "mass_1_source": 98.4,
        "mass_1_lower": -21.7,
        "mass_1_upper": 33.6,
        "mass_2_source": 57.2,
        "mass_2_lower": -30.1,
        "mass_2_upper": 27.1,
        "total_mass_source": 153.9,
        "chirp_mass_source": 63.3,
        "final_mass_source": 147.4,
        "luminosity_distance": 3310.0,
        "luminosity_distance_lower": -1800.0,
        "luminosity_distance_upper": 2790.0,
        "redshift": 0.56,
        "network_matched_filter_snr": 14.3,
        "far": 1e-4,
        "detectors": ["H1", "L1", "V1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-2.1-confident/GW190521/v3/",
    },
    {
        "event_id": "GW190814-v3",
        "common_name": "GW190814",
        "catalog": "GWTC-2.1-confident",
        "gps_time": 1249852257.0,
        "utc_time": "2019-08-14T21:10:39Z",
        "classification": "NSBH/MassGap",
        "mass_1_source": 23.3,
        "mass_1_lower": -1.4,
        "mass_1_upper": 1.4,
        "mass_2_source": 2.59,
        "mass_2_lower": -0.09,
        "mass_2_upper": 0.08,
        "total_mass_source": 25.8,
        "chirp_mass_source": 6.11,
        "final_mass_source": 25.6,
        "luminosity_distance": 230.0,
        "luminosity_distance_lower": -50.0,
        "luminosity_distance_upper": 40.0,
        "redshift": 0.05,
        "network_matched_filter_snr": 25.3,
        "far": 1e-7,
        "detectors": ["H1", "L1", "V1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-2.1-confident/GW190814/v3/",
    },
    {
        "event_id": "GW200115_042309-v2",
        "common_name": "GW200115",
        "catalog": "GWTC-3-confident",
        "gps_time": 1263097407.7,
        "utc_time": "2020-01-15T04:23:09Z",
        "classification": "NSBH",
        "mass_1_source": 5.9,
        "mass_1_lower": -2.5,
        "mass_1_upper": 2.0,
        "mass_2_source": 1.44,
        "mass_2_lower": -0.29,
        "mass_2_upper": 0.85,
        "total_mass_source": 7.4,
        "chirp_mass_source": 2.43,
        "final_mass_source": 7.2,
        "luminosity_distance": 290.0,
        "luminosity_distance_lower": -100.0,
        "luminosity_distance_upper": 150.0,
        "redshift": 0.06,
        "network_matched_filter_snr": 11.4,
        "far": 1e-4,
        "detectors": ["H1", "L1", "V1"],
        "reference_url": "https://gwosc.org/eventapi/html/GWTC-3-confident/GW200115_042309/v2/",
    },
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _classify_event(m1: Optional[float], m2: Optional[float]) -> Optional[str]:
    if m1 is None or m2 is None:
        return None
    if m1 <= 2.5 and m2 <= 2.5:
        return "BNS"
    if m1 >= 5.0 and m2 <= 2.5:
        return "NSBH"
    if m1 >= 5.0 and m2 >= 5.0:
        return "BBH"
    return "MassGap/CompactBinary"


def _parse_gwosc_event(raw_key: str, ev: Dict[str, Any]) -> GWEventRecord:
    m1 = ev.get("mass_1_source")
    m2 = ev.get("mass_2_source")
    detectors_raw = ev.get("detectors")
    detectors: List[str] = []
    if isinstance(detectors_raw, list):
        detectors = [str(d) for d in detectors_raw]
    elif isinstance(detectors_raw, str):
        detectors = [d.strip() for d in detectors_raw.split(",") if d.strip()]

    return GWEventRecord(
        event_id=raw_key,
        common_name=str(ev.get("commonName") or raw_key.split("-v")[0]),
        catalog=str(ev.get("catalog.shortName") or ev.get("catalog") or "GWOSC"),
        gps_time=float(ev["GPS"]) if ev.get("GPS") is not None else None,
        utc_time=ev.get("utc_time"),
        classification=_classify_event(m1, m2),
        mass_1_source=float(m1) if m1 is not None else None,
        mass_1_lower=float(ev["mass_1_source_lower"]) if ev.get("mass_1_source_lower") is not None else None,
        mass_1_upper=float(ev["mass_1_source_upper"]) if ev.get("mass_1_source_upper") is not None else None,
        mass_2_source=float(m2) if m2 is not None else None,
        mass_2_lower=float(ev["mass_2_source_lower"]) if ev.get("mass_2_source_lower") is not None else None,
        mass_2_upper=float(ev["mass_2_source_upper"]) if ev.get("mass_2_source_upper") is not None else None,
        total_mass_source=float(ev["total_mass_source"]) if ev.get("total_mass_source") is not None else None,
        chirp_mass_source=float(ev["chirp_mass_source"]) if ev.get("chirp_mass_source") is not None else None,
        final_mass_source=float(ev["final_mass_source"]) if ev.get("final_mass_source") is not None else None,
        luminosity_distance=(
            float(ev["luminosity_distance"]) if ev.get("luminosity_distance") is not None else None
        ),
        luminosity_distance_lower=(
            float(ev["luminosity_distance_lower"]) if ev.get("luminosity_distance_lower") is not None else None
        ),
        luminosity_distance_upper=(
            float(ev["luminosity_distance_upper"]) if ev.get("luminosity_distance_upper") is not None else None
        ),
        redshift=float(ev["redshift"]) if ev.get("redshift") is not None else None,
        network_matched_filter_snr=(
            float(ev["network_matched_filter_snr"]) if ev.get("network_matched_filter_snr") is not None else None
        ),
        far=float(ev["far"]) if ev.get("far") is not None else None,
        detectors=detectors,
        reference_url=ev.get("reference") or f"https://gwosc.org/eventapi/html/event/{raw_key}/",
        source_status="live",
    )


async def _fetch_gwosc_catalog() -> tuple[List[GWEventRecord], str]:
    cached = archive_cache.get("gwosc:catalog")
    if cached is not None:
        return cached

    settings = get_settings()
    url = f"{settings.gwosc_api_url.rstrip('/')}/GWTC"
    try:
        async with httpx.AsyncClient(
            timeout=settings.external_api_timeout_seconds,
            follow_redirects=True,
        ) as client:
            resp = await get_with_retry(client, url, retries=1)
            resp.raise_for_status()
            data = resp.json()
            events_dict = data.get("events", {})
            if isinstance(events_dict, dict) and events_dict:
                parsed = [_parse_gwosc_event(k, v) for k, v in events_dict.items()]
                parsed.sort(key=lambda e: e.gps_time or 0.0, reverse=True)
                archive_cache.set("gwosc:catalog", (parsed, "live"), ttl_seconds=settings.cache_ttl_seconds)
                return parsed, "live"
    except Exception:
        pass

    fallback = [GWEventRecord(**{**item, "source_status": "cached_reference"}) for item in REFERENCE_GW_EVENTS]
    return fallback, "cached_reference"


async def list_gw_events(
    search: Optional[str] = None,
    classification: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> GWEventListResponse:
    """List gravitational-wave events from GWOSC or clearly-labelled cached reference."""
    events, status = await _fetch_gwosc_catalog()
    filtered = events
    if search:
        q = search.lower().strip()
        filtered = [
            e
            for e in filtered
            if q in e.event_id.lower() or q in e.common_name.lower() or q in e.catalog.lower()
        ]
    if classification:
        c = classification.lower().strip()
        filtered = [e for e in filtered if (e.classification or "").lower() == c]

    total = len(filtered)
    start = (page - 1) * page_size
    items = filtered[start : start + page_size]

    source_name = (
        "GWOSC Event API (GWTC Catalog)"
        if status == "live"
        else "GWOSC GWTC Catalog (Bundled Reference Subset)"
    )
    note = (
        None
        if status == "live"
        else "GWOSC live API was unreachable; displaying verified GWTC reference catalog records."
    )
    return GWEventListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        source=source_name,
        source_status=status,
        retrieved_at=_now_iso(),
        note=note,
    )


async def get_gw_event(event_id: str) -> Optional[GWEventRecord]:
    """Find a gravitational-wave event by exact ID or common name (e.g. GW150914)."""
    events, _ = await _fetch_gwosc_catalog()
    target = event_id.strip().lower()
    for ev in events:
        if ev.event_id.lower() == target or ev.common_name.lower() == target:
            return ev
    return None


async def _fetch_observed_strain_txt(ev: GWEventRecord, detector: str) -> Optional[Tuple[np.ndarray, float, float, str, str]]:
    """Fetch a compact 32s 4kHz observed strain .txt.gz file from GWOSC API v2."""
    settings = get_settings()
    try:
        async with httpx.AsyncClient(
            timeout=max(settings.external_api_timeout_seconds, 18.0),
            follow_redirects=True,
        ) as client:
            async def _get_32s_txt(version_id: str) -> List[Dict[str, Any]]:
                ep = f"https://gwosc.org/api/v2/event-versions/{version_id}/strain-files"
                r = await client.get(ep)
                if r.status_code != 200:
                    return []
                results = r.json().get("results", [])
                return [
                    x
                    for x in results
                    if x.get("duration") == 32
                    and x.get("file_format") == "TXT"
                    and x.get("sample_rate_kHz") == 4
                    and x.get("download_url")
                ]

            candidates = await _get_32s_txt(ev.event_id)
            if not candidates:
                ev_meta = await client.get(f"https://gwosc.org/api/v2/events/{ev.common_name}")
                if ev_meta.status_code == 200:
                    versions = ev_meta.json().get("versions", [])
                    for v in reversed(versions):
                        vid = str(v.get("detail_url", "")).rstrip("/").split("/")[-1]
                        if vid and vid != ev.event_id:
                            candidates = await _get_32s_txt(vid)
                            if candidates:
                                break

            if not candidates:
                return None

            chosen = next((c for c in candidates if c.get("detector") == detector), candidates[0])
            dl_url = str(chosen["download_url"])
            head_r = await client.head(dl_url)
            cl = int(head_r.headers.get("content-length", 0) or 0)
            if cl > MAX_STRAIN_DOWNLOAD_BYTES:
                return None

            dl_r = await client.get(dl_url)
            dl_r.raise_for_status()
            if len(dl_r.content) > MAX_STRAIN_DOWNLOAD_BYTES:
                return None

            raw_txt = gzip.decompress(dl_r.content).decode("utf-8", errors="ignore")
            data_lines = [line for line in raw_txt.splitlines() if line and not line.startswith("#")]
            if not data_lines:
                return None

            strain_arr = np.loadtxt(io.StringIO("\n".join(data_lines)), dtype=np.float64)
            gps_start = float(chosen.get("gps_start") or (ev.gps_time - 16.0 if ev.gps_time else 0.0))
            duration_s = float(chosen.get("duration") or 32.0)
            sample_rate = float(len(strain_arr) / duration_s) if duration_s > 0 else 4096.0
            actual_det = str(chosen.get("detector") or detector)
            return strain_arr, gps_start, sample_rate, actual_det, dl_url
    except Exception:
        return None


def _compute_fft_spectrum(signal: np.ndarray, sample_rate: float) -> List[GWFrequencyPoint]:
    n = len(signal)
    if n < 16:
        return []
    window = np.hanning(n)
    yf = np.abs(rfft(signal * window)) * (2.0 / n)
    xf = rfftfreq(n, 1.0 / sample_rate)
    mask = (xf >= 20.0) & (xf <= 450.0)
    xf_sel = xf[mask]
    yf_sel = yf[mask]
    freq_step = max(1, len(xf_sel) // 140)
    return [
        GWFrequencyPoint(frequency_hz=round(float(xf_sel[i]), 2), amplitude=float(yf_sel[i]))
        for i in range(0, len(xf_sel), freq_step)
    ]


async def get_gw_waveform(event_id: str, detector: str = "H1") -> Optional[GWWaveformResponse]:
    """Retrieve observed GWOSC 32s strain slice when available, or clearly-labelled synthetic model."""
    ev = await get_gw_event(event_id)
    if ev is None:
        return None

    det = detector if (not ev.detectors or detector in ev.detectors) else ev.detectors[0]
    cache_key = f"gwosc:wf:{ev.event_id}:{det}"
    cached = archive_cache.get(cache_key)
    if cached is not None:
        return cached.model_copy(update={"data_mode": "cached"})

    # Attempt real observed public GWOSC strain retrieval
    observed = await _fetch_observed_strain_txt(ev, det)
    if observed is not None:
        raw_strain, gps_start, sample_rate, actual_det, dl_url = observed
        n_total = len(raw_strain)
        merger_gps = ev.gps_time if ev.gps_time is not None else (gps_start + n_total / (2.0 * sample_rate))
        offset_s = merger_gps - gps_start

        # Bandpass 35-350 Hz across the 32s buffer to isolate gravitational-wave band from seismic noise
        sos = butter(4, [35.0, 350.0], btype="bandpass", fs=sample_rate, output="sos")
        filtered_full = sosfiltfilt(sos, np.nan_to_num(raw_strain, nan=0.0))

        # Slice 0.6s window centered around merger [-0.42s, +0.18s]
        win_start_idx = max(0, int((offset_s - 0.42) * sample_rate))
        win_end_idx = min(n_total, int((offset_s + 0.18) * sample_rate))
        if win_end_idx - win_start_idx >= 128:
            slice_strain = filtered_full[win_start_idx:win_end_idx]
            rel_times = np.arange(win_start_idx, win_end_idx) / sample_rate - offset_s
            step = max(1, len(slice_strain) // 240)
            time_series = [
                GWStrainPoint(time_s=round(float(rel_times[i]), 5), strain=float(slice_strain[i]))
                for i in range(0, len(slice_strain), step)
            ]
            freq_spectrum = _compute_fft_spectrum(slice_strain, sample_rate)
            wf_resp = GWWaveformResponse(
                event_id=ev.event_id,
                common_name=ev.common_name,
                detector=actual_det,
                sample_rate_hz=sample_rate,
                data_mode="observed",
                is_synthetic_educational=False,
                provenance=(
                    f"OBSERVED GWOSC PUBLIC STRAIN: Retrieved 32-second {int(sample_rate)} Hz time-series "
                    f"from GWOSC ({actual_det}) centered on GPS {merger_gps:.2f}."
                ),
                processing_applied=(
                    "4th-order zero-phase Butterworth bandpass filter (35–350 Hz) applied to attenuate "
                    "low-frequency seismic and high-frequency shot noise; time origin t=0 aligned to catalog GPS merger time."
                ),
                source_url=dl_url,
                gps_start=round(gps_start + win_start_idx / sample_rate, 4),
                gps_end=round(gps_start + win_end_idx / sample_rate, 4),
                explanation=(
                    f"Observed interferometer strain around {ev.common_name} in detector {actual_det} "
                    f"(bandpassed 35–350 Hz) alongside its discrete FFT amplitude spectrum."
                ),
                time_series=time_series,
                frequency_spectrum=freq_spectrum,
                retrieved_at=_now_iso(),
            )
            archive_cache.set(cache_key, wf_resp, ttl_seconds=get_settings().cache_ttl_seconds)
            return wf_resp

    # Synthetic educational fallback when live strain download is unavailable
    chirp_m = ev.chirp_mass_source or 25.0
    distance_mpc = ev.luminosity_distance or 400.0
    sample_rate = 1024.0
    duration = 0.5
    n_samples = int(sample_rate * duration)
    t = np.linspace(-0.42, 0.08, n_samples)

    tau_scale = max(0.03, min(0.25, 28.0 / max(chirp_m, 1.0) * 0.12))
    amp_scale = 1.0e-21 * (440.0 / max(distance_mpc, 20.0)) * min(3.0, (chirp_m / 28.6) ** 0.7)

    strain = np.zeros_like(t)
    pre = t <= 0.0
    t_pre = np.abs(t[pre]) + 1e-4
    f_inst = np.clip(35.0 * (0.18 / t_pre) ** 0.375, 25.0, 320.0)
    phase = 2.0 * np.pi * np.cumsum(f_inst) / sample_rate
    env_pre = np.exp(-t_pre / (2.2 * tau_scale)) * (1.0 / np.power(t_pre + 0.015, 0.25))
    env_pre = env_pre / np.max(env_pre)
    strain[pre] = amp_scale * env_pre * np.cos(phase)

    post = t > 0.0
    f_ring = float(f_inst[-1]) if np.any(pre) else 220.0
    strain[post] = amp_scale * np.exp(-t[post] / 0.012) * np.cos(2.0 * np.pi * f_ring * t[post] + phase[-1])

    step = max(1, len(t) // 220)
    time_series = [
        GWStrainPoint(time_s=round(float(t[i]), 5), strain=float(strain[i]))
        for i in range(0, len(t), step)
    ]
    freq_spectrum = _compute_fft_spectrum(strain, sample_rate)

    return GWWaveformResponse(
        event_id=ev.event_id,
        common_name=ev.common_name,
        detector=det,
        sample_rate_hz=sample_rate,
        data_mode="synthetic_educational",
        is_synthetic_educational=True,
        provenance=(
            "SYNTHETIC EDUCATIONAL MODEL: Analytical inspiral-merger-ringdown chirp parameterized by "
            f"GWOSC catalog chirp mass ({chirp_m:.2f} M_sun) and luminosity distance ({distance_mpc:.1f} Mpc). "
            "NOT raw LIGO/Virgo detector strain."
        ),
        processing_applied="Analytical educational model (used because live 32s strain retrieval was unavailable).",
        explanation=(
            f"The synthetic chirp illustration for {ev.common_name} demonstrates gravitational-wave amplitude and "
            "frequency rising before merger (t = 0 s), followed by damped ringdown."
        ),
        time_series=time_series,
        frequency_spectrum=freq_spectrum,
        retrieved_at=_now_iso(),
    )
