import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { Layout } from "./components/Layout";
import { LoadingState } from "./components/UiPrimitives";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { CampaignsPage } from "./pages/CampaignsPage";
import { MarketsPage } from "./pages/MarketsPage";
import { ICPPage } from "./pages/ICPPage";
import { CompaniesPage } from "./pages/CompaniesPage";
import { LeadsPage } from "./pages/LeadsPage";
import { OutreachPage } from "./pages/OutreachPage";
import { ConversationsPage } from "./pages/ConversationsPage";
import { MeetingsPage } from "./pages/MeetingsPage";
import { HandoffsPage } from "./pages/HandoffsPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { AgentsPage } from "./pages/AgentsPage";
import { IntegrationsPage } from "./pages/IntegrationsPage";
import { ServicesPage } from "./pages/ServicesPage";
import { CrmSheetPage } from "./pages/CrmSheetPage";
import { UsersPage } from "./pages/UsersPage";
import { SettingsPage } from "./pages/SettingsPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return <LoadingState label="Checking session..." />;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export const AppRoutes: React.FC = () => (
  <Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route
      element={
        <ProtectedRoute>
          <Layout />
        </ProtectedRoute>
      }
    >
      <Route path="/" element={<DashboardPage />} />
      <Route path="/campaigns" element={<CampaignsPage />} />
      <Route path="/markets" element={<MarketsPage />} />
      <Route path="/icp" element={<ICPPage />} />
      <Route path="/companies" element={<CompaniesPage />} />
      <Route path="/leads" element={<LeadsPage />} />
      <Route path="/outreach" element={<OutreachPage />} />
      <Route path="/conversations" element={<ConversationsPage />} />
      <Route path="/meetings" element={<MeetingsPage />} />
      <Route path="/handoffs" element={<HandoffsPage />} />
      <Route path="/analytics" element={<AnalyticsPage />} />
      <Route path="/agents" element={<AgentsPage />} />
      <Route path="/services" element={<ServicesPage />} />
      <Route path="/crm-sheet" element={<CrmSheetPage />} />
      <Route path="/integrations" element={<IntegrationsPage />} />
      <Route path="/users" element={<UsersPage />} />
      <Route path="/settings" element={<SettingsPage />} />
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
);

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
