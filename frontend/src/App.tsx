import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AboutPage } from "./pages/AboutPage";
import { AnalyzePage } from "./pages/AnalyzePage";
import { AtsPage } from "./pages/AtsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ImprovePage } from "./pages/ImprovePage";
import { InterviewPage } from "./pages/InterviewPage";
import { RoadmapPage } from "./pages/RoadmapPage";
import { SkillsPage } from "./pages/SkillsPage";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<DashboardPage />} />
        <Route path="analyze" element={<AnalyzePage />} />
        <Route path="skills" element={<SkillsPage />} />
        <Route path="ats" element={<AtsPage />} />
        <Route path="improve" element={<ImprovePage />} />
        <Route path="interview" element={<InterviewPage />} />
        <Route path="roadmap" element={<RoadmapPage />} />
        <Route path="about" element={<AboutPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
