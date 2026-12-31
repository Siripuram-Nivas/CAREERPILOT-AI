import { Suspense, lazy } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { AppLayout } from '../components/layout';
import { LoadingState } from '../components/common';

// Phase 6 performance: route-level code splitting. Auth + shell stay eager;
// every authenticated page (and Recharts via Analytics) loads on demand.
const LandingPage = lazy(() => import('../pages/LandingPage'));
const DashboardPage = lazy(() => import('../pages/DashboardPage'));
const OnboardingPage = lazy(() => import('../pages/ProfilePages').then((m) => ({ default: m.OnboardingPage })));
const ProfilePage = lazy(() => import('../pages/ProfilePages').then((m) => ({ default: m.ProfilePage })));
const CareerDiscoveryPage = lazy(() => import('../pages/CareerPages').then((m) => ({ default: m.CareerDiscoveryPage })));
const RecommendationsPage = lazy(() => import('../pages/CareerPages').then((m) => ({ default: m.RecommendationsPage })));
const SkillGapPage = lazy(() => import('../pages/SkillGapRoadmapPages').then((m) => ({ default: m.SkillGapPage })));
const RoadmapPage = lazy(() => import('../pages/SkillGapRoadmapPages').then((m) => ({ default: m.RoadmapPage })));
const PlacementPrepPage = lazy(() => import('../pages/PlacementAnalyticsPages').then((m) => ({ default: m.PlacementPrepPage })));
const AnalyticsPage = lazy(() => import('../pages/PlacementAnalyticsPages').then((m) => ({ default: m.AnalyticsPage })));
const CareerCoachPage = lazy(() => import('../pages/CoachLabSettingsPages').then((m) => ({ default: m.CareerCoachPage })));
const AILabPage = lazy(() => import('../pages/CoachLabSettingsPages').then((m) => ({ default: m.AILabPage })));
const SettingsPage = lazy(() => import('../pages/CoachLabSettingsPages').then((m) => ({ default: m.SettingsPage })));
const NotFoundPage = lazy(() => import('../pages/CoachLabSettingsPages').then((m) => ({ default: m.NotFoundPage })));

export default function App() {
  return (
    <Suspense fallback={<div className="p-6"><LoadingState label="Loading page" /></div>}>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/onboarding" element={<OnboardingPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/careers" element={<CareerDiscoveryPage />} />
          <Route path="/recommendations" element={<RecommendationsPage />} />
          <Route path="/skill-gaps" element={<SkillGapPage />} />
          <Route path="/roadmap" element={<RoadmapPage />} />
          <Route path="/placement" element={<PlacementPrepPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/coach" element={<CareerCoachPage />} />
          <Route path="/ai-lab" element={<AILabPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Suspense>
  );
}
