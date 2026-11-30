import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AuthProvider } from "./context/AuthContext";
import { CosmicDataPage } from "./pages/CosmicDataPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ExoplanetsPage } from "./pages/ExoplanetsPage";
import { GravitationalWavesPage } from "./pages/GravitationalWavesPage";
import { PhysicsLabPage } from "./pages/PhysicsLabPage";
import { ResearchLibraryPage } from "./pages/ResearchLibraryPage";
import { ResearchWorkspacePage } from "./pages/ResearchWorkspacePage";
import { SettingsPage } from "./pages/SettingsPage";

export function AppRoutes() {
  return (
    <Layout>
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
