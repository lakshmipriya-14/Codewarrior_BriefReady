import React from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import LandingPage from './pages/LandingPage.jsx';
import DiscoveryPage from './pages/DiscoveryPage.jsx';
import ReviewPage from './pages/ReviewPage.jsx';
import BriefPage from './pages/BriefPage.jsx';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/projects/:projectId/discover" element={<DiscoveryPage />} />
      <Route path="/projects/:projectId/review" element={<ReviewPage />} />
      <Route path="/projects/:projectId/brief" element={<BriefPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
