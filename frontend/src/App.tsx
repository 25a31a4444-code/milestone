import React, { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./app/AuthContext";
import { AppShell } from "./components/layout/AppShell";
import { AuthPage } from "./features/auth/AuthPage";
import { ResetPasswordPage } from "./features/auth/ResetPasswordPage";
import { VerifyEmailPage } from "./features/auth/VerifyEmailPage";
import { PrivacyPolicyPage } from "./features/legal/PrivacyPolicyPage";

const DashboardPage = lazy(() =>
  import("./features/dashboard/DashboardPage").then((m) => ({ default: m.DashboardPage }))
);
const ProfilePage = lazy(() =>
  import("./features/profile/ProfilePage").then((m) => ({ default: m.ProfilePage }))
);
const SkillsPage = lazy(() =>
  import("./features/skills/SkillsPage").then((m) => ({ default: m.SkillsPage }))
);
const CareersPage = lazy(() =>
  import("./features/careers/CareersPage").then((m) => ({ default: m.CareersPage }))
);
const ReadinessReportPage = lazy(() =>
  import("./features/careers/ReadinessReportPage").then((m) => ({ default: m.ReadinessReportPage }))
);
const OpportunitiesPage = lazy(() =>
  import("./features/opportunities/OpportunitiesPage").then((m) => ({ default: m.OpportunitiesPage }))
);
const TrackerPage = lazy(() =>
  import("./features/tracker/TrackerPage").then((m) => ({ default: m.TrackerPage }))
);
const AssistantPage = lazy(() =>
  import("./features/assistant/AssistantPage").then((m) => ({ default: m.AssistantPage }))
);
const ProgressPage = lazy(() =>
  import("./features/progress/ProgressPage").then((m) => ({ default: m.ProgressPage }))
);
const NotificationsPage = lazy(() =>
  import("./features/notifications/NotificationsPage").then((m) => ({ default: m.NotificationsPage }))
);
const LearningPage = lazy(() =>
  import("./features/learning/LearningPage").then((m) => ({ default: m.LearningPage }))
);
const AccuracyPage = lazy(() =>
  import("./features/accuracy/AccuracyPage").then((m) => ({ default: m.AccuracyPage }))
);

function PageLoader() {
  return (
    <div className="space-y-4">
      <div className="glass-card h-12 w-64 animate-pulse rounded-2xl" />
      <div className="glass-card h-64 animate-pulse rounded-3xl" />
    </div>
  );
}

function ProtectedRoutes() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0B1222] text-[#A7B0C5] text-sm">
        Initializing MILESTONE…
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/auth" replace />;
  }

  return (
    <AppShell>
      <Suspense fallback={<PageLoader />}>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/opportunities" element={<OpportunitiesPage />} />
          <Route path="/careers" element={<CareersPage />} />
          <Route path="/report" element={<ReadinessReportPage />} />
          <Route path="/skills" element={<SkillsPage />} />
          <Route path="/tracker" element={<TrackerPage />} />
          <Route path="/assistant" element={<AssistantPage />} />
          <Route path="/progress" element={<ProgressPage />} />
          <Route path="/learning" element={<LearningPage />} />
          <Route path="/accuracy" element={<AccuracyPage />} />
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </AppShell>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/auth" element={<AuthPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route path="/privacy" element={<PrivacyPolicyPage />} />
        <Route path="/*" element={<ProtectedRoutes />} />
      </Routes>
    </AuthProvider>
  );
}
