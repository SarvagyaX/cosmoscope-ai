export interface UserPreference {
  default_cosmology_model: string;
  preferred_distance_unit: string;
  preferred_mass_unit: string;
  gaia_query_limit: number;
  updated_at: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
  preferences?: UserPreference | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface IntegrationStatus {
  name: string;
  status: string;
  mode: string;
  detail: string;
  last_checked: string;
}

export interface SystemStatus {
  backend_status: string;
  database_status: string;
  database_dialect: string;
  ai_mode: string;
  gemini_configured: boolean;
  gemini_model?: string | null;
  integrations: IntegrationStatus[];
  timestamp: string;
}

export interface ExoplanetRecord {
  pl_name: string;
  hostname: string;
  discoverymethod?: string | null;
  disc_year?: number | null;
  pl_rade?: number | null;
  pl_bmasse?: number | null;
  pl_orbper?: number | null;
  pl_orbsmax?: number | null;
  pl_orbeccen?: number | null;
  pl_eqt?: number | null;
  st_teff?: number | null;
  st_rad?: number | null;
  st_mass?: number | null;
  sy_dist?: number | null;
  ra?: number | null;
  dec?: number | null;
  data_source: string;
  source_status: string;
}

export interface ExoplanetListResponse {
  items: ExoplanetRecord[];
  total: intOrNumber;
  page: number;
  page_size: number;
  source: string;
  source_status: string;
  retrieved_at: string;
  note?: string | null;
}

type intOrNumber = number;

export interface ExoplanetDetailResponse {
  planet: ExoplanetRecord;
  system_planets: ExoplanetRecord[];
  source: string;
  source_status: string;
  retrieved_at: string;
  visualization_note: string;
}

export interface ExoplanetCompareResponse {
  planets: ExoplanetRecord[];
  missing: string[];
  source: string;
  source_status: string;
  retrieved_at: string;
}

export interface GWEventRecord {
  event_id: string;
  common_name: string;
  catalog: string;
  gps_time?: number | null;
  utc_time?: string | null;
  classification?: string | null;
  mass_1_source?: number | null;
  mass_1_lower?: number | null;
  mass_1_upper?: number | null;
  mass_2_source?: number | null;
  mass_2_lower?: number | null;
  mass_2_upper?: number | null;
  total_mass_source?: number | null;
  chirp_mass_source?: number | null;
  final_mass_source?: number | null;
  luminosity_distance?: number | null;
  luminosity_distance_lower?: number | null;
  luminosity_distance_upper?: number | null;
  redshift?: number | null;
  network_matched_filter_snr?: number | null;
  far?: number | null;
  detectors: string[];
  reference_url?: string | null;
  source_status: string;
}

export interface GWEventListResponse {
  items: GWEventRecord[];
  total: number;
  page: number;
  page_size: number;
  source: string;
  source_status: string;
  retrieved_at: string;
  note?: string | null;
}

export interface GWWaveformResponse {
  event_id: string;
  common_name: string;
  detector: string;
  sample_rate_hz: number;
  data_mode: "observed" | "cached" | "synthetic_educational" | string;
  is_synthetic_educational: boolean;
  provenance: string;
  processing_applied?: string;
  source_url?: string | null;
  gps_start?: number | null;
  gps_end?: number | null;
  explanation: string;
  strain_units: string;
  time_series: { time_s: number; strain: number }[];
  frequency_spectrum: { frequency_hz: number; amplitude: number }[];
  retrieved_at: string;
}

export interface GaiaStarRecord {
  source_id: string;
  designation: string;
  ra: number;
  dec: number;
  parallax?: number | null;
  parallax_error?: number | null;
  pmra?: number | null;
  pmdec?: number | null;
  phot_g_mean_mag?: number | null;
  bp_rp?: number | null;
  teff_gspphot?: number | null;
  distance_pc?: number | null;
  distance_valid: boolean;
  distance_note: string;
  cartesian_x_pc?: number | null;
  cartesian_y_pc?: number | null;
  cartesian_z_pc?: number | null;
}

export interface GaiaStarListResponse {
  items: GaiaStarRecord[];
  total: number;
  source: string;
  source_status: string;
  retrieved_at: string;
  coordinate_assumptions: string;
  note?: string | null;
}

export interface ToolExecution {
  id: string;
  step_index: number;
  tool_name: string;
  input_json: Record<string, unknown>;
  output_json: Record<string, unknown>;
  sources_json: { name?: string; status?: string; url?: string; detail?: string }[];
  status: string;
  duration_ms: number;
  created_at: string;
}

export interface ResearchMessage {
  id: string;
  role: string;
  content: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface ResearchSession {
  id: string;
  title: string;
  question: string;
  task_type: string;
  status: string;
  ai_mode: string;
  model_name: string;
  plan_json: string[];
  summary: string;
  methodology: string;
  findings_json: { key_points?: string[] };
  limitations: string;
  sources_json: { name?: string; status?: string; url?: string; detail?: string }[];
  created_at: string;
  updated_at: string;
  messages: ResearchMessage[];
  tool_executions: ToolExecution[];
}

export interface ResearchHistoryItem {
  id: string;
  title: string;
  question: string;
  task_type: string;
  status: string;
  ai_mode: string;
  tool_count: number;
  created_at: string;
  updated_at: string;
}

export interface SavedResearchItem {
  id: string;
  session_id: string;
  title: string;
  notes: string;
  tags_json: string[];
  created_at: string;
}
