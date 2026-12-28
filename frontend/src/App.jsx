import React from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import RequirementsAgentPage from './pages/RequirementsAgentPage.jsx';
import LiteratureAgentPage from './pages/LiteratureAgentPage.jsx';
import ExtractionAgentPage from './pages/ExtractionAgentPage.jsx';
import ValidationAgentPage from './pages/ValidationAgentPage.jsx';
import RankingAgentPage from './pages/RankingAgentPage.jsx';
import VerificationAgentPage from './pages/VerificationAgentPage.jsx';
import RecommendationAgentPage from './pages/RecommendationAgentPage.jsx';
import DatabasesPage from './pages/DatabasesPage.jsx';
import HistoryPage from './pages/HistoryPage.jsx';

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/agents/requirements" element={<RequirementsAgentPage />} />
        <Route path="/agents/literature" element={<LiteratureAgentPage />} />
        <Route path="/agents/extraction" element={<ExtractionAgentPage />} />
        <Route path="/agents/validation" element={<ValidationAgentPage />} />
        <Route path="/agents/ranking" element={<RankingAgentPage />} />
        <Route path="/agents/verification" element={<VerificationAgentPage />} />
        <Route path="/agents/recommendation" element={<RecommendationAgentPage />} />
        <Route path="/databases" element={<DatabasesPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
