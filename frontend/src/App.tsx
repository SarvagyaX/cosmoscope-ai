import { Suspense, lazy } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AuthProvider } from "./context/AuthContext";

const DashboardPage = lazy(() =>
  import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })),
);
const ExoplanetsPage = lazy(() =>
  import("./pages/ExoplanetsPage").then((m) => ({ default: m.ExoplanetsPage })),
);
const GravitationalWavesPage = lazy(() =>
  import("./pages/GravitationalWavesPage").then((m) => ({ default: m.GravitationalWavesPage })),
);
const CosmicDataPage = lazy(() =>
  import("./pages/CosmicDataPage").then((m) => ({ default: m.CosmicDataPage })),
);
const PhysicsLabPage = lazy(() =>
  import("./pages/PhysicsLabPage").then((m) => ({ default: m.PhysicsLabPage })),
);
const ResearchWorkspacePage = lazy(() =>
  import("./pages/ResearchWorkspacePage").then((m) => ({ default: m.ResearchWorkspacePage })),
);
const ResearchLibraryPage = lazy(() =>
  import("./pages/ResearchLibraryPage").then((m) => ({ default: m.ResearchLibraryPage })),
);
const SettingsPage = lazy(() =>
  import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage })),
);

function PageLoader() {
  return (
    <div className="py-16 text-center text-sm text-slate-400">
      Loading astrophysics module...
    </div>
  );
}

export function AppRoutes() {
  return (
    <Layout>
      <Suspense fallback={<PageLoader />}>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/exoplanets" element={<ExoplanetsPage />} />
          <Route path="/gravitational-waves" element={<GravitationalWavesPage />} />
          <Route path="/stars" element={<CosmicDataPage />} />
          <Route path="/physics" element={<PhysicsLabPage />} />
          <Route path="/research" element={<ResearchWorkspacePage />} />
          <Route path="/library" element={<ResearchLibraryPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </Suspense>
    </Layout>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
