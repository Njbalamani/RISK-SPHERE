import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ResourceManager } from "./components/ResourceManager";
import { useAuth } from "./contexts/AuthContext";
import { resourceMap, resources } from "./config/resources";
import { LoginPage } from "./pages/Login";
import { DashboardPage } from "./pages/Dashboard";
import { AnalyticsPage } from "./pages/Analytics";
import { MyWorkPage } from "./pages/MyWork";
import { ProfilePage } from "./pages/Profile";
import type { ReactNode } from "react";

function Protected({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) {
    return <div className="loading-screen">Loading RiskSphere...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  return <Layout>{children}</Layout>;
}

function ResourceRoute({ resourceKey }: { resourceKey: string }) {
  const config = resourceMap.get(resourceKey);
  if (!config) {
    return <Navigate to="/" replace />;
  }
  return <ResourceManager config={config} />;
}

export default function App() {
  const { user, loading } = useAuth();

  if (loading) {
    return <div className="loading-screen">Loading RiskSphere...</div>;
  }

  return (
    <Routes>
      <Route
        path="/login"
        element={user ? <Navigate to="/" replace /> : <LoginPage />}
      />
      <Route path="/" element={<Protected><DashboardPage /></Protected>} />
      <Route path="/analytics" element={<Protected><AnalyticsPage /></Protected>} />
      <Route path="/my-work" element={<Protected><MyWorkPage /></Protected>} />
      <Route path="/profile" element={<Protected><ProfilePage /></Protected>} />
      {resources.map((resource) => (
        <Route
          key={resource.key}
          path={`/${resource.key}`}
          element={<Protected><ResourceRoute resourceKey={resource.key} /></Protected>}
        />
      ))}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
