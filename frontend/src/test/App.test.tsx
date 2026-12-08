import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AuthProvider } from "../context/AuthContext";
import { CanvasErrorBoundary } from "../components/CanvasErrorBoundary";

vi.mock("../components/PlanetSystem3D", () => ({
  PlanetSystem3D: () => <div data-testid="mock-planet-3d">3D Planetary System Mock</div>,
}));

vi.mock("../components/StarField3D", () => ({
  StarField3D: () => <div data-testid="mock-star-3d">3D Star Field Mock</div>,
}));

function renderApp(initialRoute = "/") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  );
}

describe("COSMOSCOPE AI Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders Universe Dashboard with live status and featured data", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/api/system/status")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              backend_status: "online",
              database_status: "connected",
              database_dialect: "sqlite",
              ai_mode: "deterministic_fallback",
              gemini_configured: false,
              integrations: [
                {
                  name: "NASA Exoplanet Archive (TAP)",
                  status: "online",
                  mode: "live",
                  detail: "HTTP 200",
                  last_checked: "2026-11-30T12:00:00Z",
                },
              ],
              timestamp: "2026-11-30T12:00:00Z",
            }),
            { status: 200 },
          ),
        );
      }
      if (url.includes("/api/exoplanets")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  pl_name: "TRAPPIST-1 e",
                  hostname: "TRAPPIST-1",
                  discoverymethod: "Transit",
                  pl_rade: 0.92,
                  sy_dist: 12.43,
                  data_source: "NASA",
                  source_status: "live",
                },
              ],
              total: 1,
              page: 1,
              page_size: 4,
              source: "NASA Exoplanet Archive",
              source_status: "live",
              retrieved_at: "2026-11-30T12:00:00Z",
            }),
            { status: 200 },
          ),
        );
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({
            items: [
              {
                event_id: "GW150914-v3",
                common_name: "GW150914",
                catalog: "GWTC-1",
                classification: "BBH",
                mass_1_source: 35.6,
                mass_2_source: 30.6,
                luminosity_distance: 440,
                detectors: ["H1", "L1"],
                source_status: "live",
              },
            ],
            total: 1,
            page: 1,
            page_size: 4,
            source: "GWOSC",
            source_status: "live",
            retrieved_at: "2026-11-30T12:00:00Z",
          }),
          { status: 200 },
        ),
      );
    });

    renderApp("/");
    expect(
      await screen.findByText(/Explore the Universe\. Understand the Physics\./i, {}, { timeout: 5000 }),
    ).toBeInTheDocument();
    await waitFor(
      () => {
        expect(screen.getByText("TRAPPIST-1 e")).toBeInTheDocument();
        expect(screen.getByText("GW150914")).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
  });

  it("handles exoplanets search filtering and displays error state on API failure", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/api/exoplanets/")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              planet: {
                pl_name: "TRAPPIST-1 e",
                hostname: "TRAPPIST-1",
                pl_rade: 0.92,
                data_source: "NASA",
                source_status: "cached_reference",
              },
              system_planets: [],
              source: "NASA",
              source_status: "cached_reference",
              retrieved_at: "2026-11-30T12:00:00Z",
              visualization_note: "Normalized scale",
            }),
            { status: 200 },
          ),
        );
      }
      return Promise.resolve(new Response(JSON.stringify({ detail: "Archive unavailable" }), { status: 503 }));
    });

    renderApp("/exoplanets");
    await waitFor(
      () => {
        expect(screen.getByText("Archive unavailable")).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
    expect(fetchMock).toHaveBeenCalled();
  });

  it("executes Schwarzschild radius calculation in Physics Laboratory", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          calculator: "Schwarzschild Radius Calculator",
          input_mass: 10,
          input_unit: "solar_mass",
          mass_kg: 1.9884e31,
          mass_solar: 10,
          schwarzschild_radius_m: 29532.5,
          schwarzschild_radius_km: 29.5325,
          photon_sphere_km: 44.298,
          isco_radius_km: 88.597,
          hawking_temperature_k: 6.17e-9,
          surface_gravity_m_s2: 1.52e12,
          formula: "r_s = 2 * G * M / c^2",
          substituted_values: "r_s = 29.53 km",
          explanation: "Event horizon at 29.53 km.",
          assumptions: ["Schwarzschild metric"],
          units: { schwarzschild_radius_km: "km" },
        }),
        { status: 200 },
      ),
    );

    const user = userEvent.setup();
    renderApp("/physics");
    const calcButton = await screen.findByRole(
      "button",
      { name: /Calculate Schwarzschild Radius/i },
      { timeout: 5000 },
    );
    await user.click(calcButton);
    await waitFor(
      () => {
        expect(screen.getByText(/Event horizon at 29\.53 km\./i)).toBeInTheDocument();
        expect(screen.getByText(/r_s = 2 \* G \* M \/ c\^2/i)).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
  });

  it("renders AI Research Workspace for authenticated user and runs query", async () => {
    localStorage.setItem("cosmoscope_auth_token", "fake-jwt");
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/api/auth/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: "u1",
              email: "test@cosmoscope.org",
              full_name: "Dr. Test",
              is_active: true,
              created_at: "2026-11-30T12:00:00Z",
            }),
            { status: 200 },
          ),
        );
      }
      if (url.includes("/api/research/history")) {
        return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }));
      }
      if (url.includes("/api/research/run")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: "r1",
              title: "Black Hole Horizon Physics",
              question: "Calculate Schwarzschild radius of 10 solar masses",
              task_type: "physics_black_hole",
              status: "completed",
              ai_mode: "deterministic_fallback",
              model_name: "cosmoscope-deterministic-planner-v1",
              plan_json: ["Execute deterministic Astropy Schwarzschild radius calculation."],
              summary: "r_s = 29.53 km",
              methodology: "Executed LangGraph workflow",
              findings_json: { key_points: ["r_s = 29.53 km"] },
              limitations: "Deterministic fallback mode",
              sources_json: [{ name: "Astropy", status: "deterministic_physics", detail: "OK" }],
              created_at: "2026-11-30T12:00:00Z",
              updated_at: "2026-11-30T12:00:00Z",
              messages: [
                {
                  id: "m1",
                  role: "assistant",
                  content: "Schwarzschild radius is 29.53 km.",
                  metadata_json: {},
                  created_at: "2026-11-30T12:00:00Z",
                },
              ],
              tool_executions: [
                {
                  id: "t1",
                  step_index: 1,
                  tool_name: "calculate_black_hole_properties",
                  input_json: { mass: 10 },
                  output_json: { schwarzschild_radius_km: 29.53 },
                  sources_json: [],
                  status: "success",
                  duration_ms: 4,
                  created_at: "2026-11-30T12:00:00Z",
                },
              ],
            }),
            { status: 201 },
          ),
        );
      }
      return Promise.resolve(new Response(JSON.stringify({}), { status: 200 }));
    });

    const user = userEvent.setup();
    renderApp("/research");

    const input = await screen.findByLabelText("Research question");
    await user.type(input, "Calculate Schwarzschild radius of 10 solar masses");
    await user.click(screen.getByRole("button", { name: /^Run$/i }));

    await waitFor(() => {
      expect(screen.getByText(/Schwarzschild radius is 29\.53 km\./i)).toBeInTheDocument();
      expect(screen.getByText(/#1 calculate_black_hole_properties/i)).toBeInTheDocument();
    });
  });

  it("renders Gravitational Wave Observatory and Cosmic Data Explorer routes", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/waveform")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              event_id: "GW150914-v3",
              common_name: "GW150914",
              detector: "H1",
              sample_rate_hz: 1024,
              data_mode: "synthetic_educational",
              is_synthetic_educational: true,
              provenance: "SYNTHETIC EDUCATIONAL MODEL",
              explanation: "Chirp explanation",
              strain_units: "dimensionless strain",
              time_series: [{ time_s: -0.1, strain: 1e-21 }],
              frequency_spectrum: [{ frequency_hz: 100, amplitude: 1e-22 }],
              retrieved_at: "2026-11-30T12:00:00Z",
            }),
            { status: 200 },
          ),
        );
      }
      if (url.includes("/gravitational-waves/events")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  event_id: "GW150914-v3",
                  common_name: "GW150914",
                  catalog: "GWTC-1",
                  classification: "BBH",
                  mass_1_source: 35.6,
                  mass_2_source: 30.6,
                  luminosity_distance: 440,
                  detectors: ["H1", "L1"],
                  source_status: "cached_reference",
                },
              ],
              total: 1,
              page: 1,
              page_size: 15,
              source: "GWOSC",
              source_status: "cached_reference",
              retrieved_at: "2026-11-30T12:00:00Z",
            }),
            { status: 200 },
          ),
        );
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({
            items: [
              {
                source_id: "2947050466531873024",
                designation: "Sirius A",
                ra: 101.28,
                dec: -16.71,
                parallax: 379.21,
                distance_pc: 2.64,
                distance_valid: true,
                distance_note: "Valid",
                phot_g_mean_mag: -1.46,
              },
            ],
            total: 1,
            source: "Gaia",
            source_status: "demonstration_fallback",
            retrieved_at: "2026-11-30T12:00:00Z",
            coordinate_assumptions: "Local sample",
          }),
          { status: 200 },
        ),
      );
    });

    const user = userEvent.setup();
    renderApp("/gravitational-waves");
    await waitFor(() => {
      expect(screen.getByText(/Strain & Frequency-Domain Analysis/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole("link", { name: /Cosmic Data Explorer/i }));
    await waitFor(
      () => {
        expect(screen.getAllByText("Sirius A").length).toBeGreaterThanOrEqual(1);
        expect(screen.getByTestId("mock-star-3d")).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
  });

  it("renders Research Library and Settings routes for authenticated user", async () => {
    localStorage.setItem("cosmoscope_auth_token", "fake-jwt");
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/api/auth/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: "u1",
              email: "test@cosmoscope.org",
              full_name: "Dr. Test",
              is_active: true,
              created_at: "2026-11-30T12:00:00Z",
            }),
            { status: 200 },
          ),
        );
      }
      if (url.includes("/api/research/saved")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: "saved1",
                session_id: "r1",
                title: "Saved Black Hole Report",
                tags_json: ["black-hole"],
                notes: "Horizon notes",
                created_at: "2026-11-30T12:00:00Z",
              },
            ]),
            { status: 200 },
          ),
        );
      }
      if (url.includes("/api/system/status")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              backend_status: "online",
              database_status: "connected",
              database_dialect: "sqlite",
              ai_mode: "deterministic_fallback",
              gemini_configured: false,
              integrations: [],
              timestamp: "2026-11-30T12:00:00Z",
            }),
            { status: 200 },
          ),
        );
      }
      if (url.includes("/api/preferences")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              default_cosmology_model: "Planck18",
              preferred_distance_unit: "Mpc",
              preferred_mass_unit: "solar_mass",
              gaia_query_limit: 50,
            }),
            { status: 200 },
          ),
        );
      }
      return Promise.resolve(new Response(JSON.stringify({}), { status: 200 }));
    });

    const user = userEvent.setup();
    renderApp("/library");
    expect(await screen.findByText("Saved Black Hole Report", {}, { timeout: 5000 })).toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: /^Settings$/i }));
    expect(
      await screen.findByText(/Scientific Preferences/i, {}, { timeout: 5000 }),
    ).toBeInTheDocument();
  });

  it("renders graceful fallback when WebGL CanvasErrorBoundary catches a render error", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    function BrokenCanvas(): never {
      throw new Error("WebGL context lost");
    }
    render(
      <CanvasErrorBoundary fallbackTitle="3D Star View Unavailable">
        <BrokenCanvas />
      </CanvasErrorBoundary>,
    );
    expect(screen.getByText("3D Star View Unavailable")).toBeInTheDocument();
    expect(screen.getByText(/WebGL rendering could not be initialized/i)).toBeInTheDocument();
    spy.mockRestore();
  });
});
