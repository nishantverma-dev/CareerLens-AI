import { FileSearch, FlaskConical } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { useAnalysis } from "../context/AnalysisContext";
import type { AnalysisResult } from "../types";
import { ModeBanner } from "./ModeBanner";
import { Empty } from "./ui";

/** Renders children only when an analysis exists; otherwise shows a helpful empty state. */
export function ResultGate({ children }: { children: (result: AnalysisResult) => ReactNode }) {
  const { result, loadSample } = useAnalysis();
  if (!result) {
    return (
      <Empty
        title="No analysis yet"
        body="Upload a resume and paste a job description to see results here, or open the sample report to explore every page."
        action={
          <>
            <Link to="/analyze" className="btn-primary">
              <FileSearch size={16} /> Start an analysis
            </Link>
            <button type="button" className="btn-ghost" onClick={() => void loadSample()}>
              <FlaskConical size={16} /> Open sample report
            </button>
          </>
        }
      />
    );
  }
  return (
    <div className="space-y-5">
      <ModeBanner result={result} compact />
      {children(result)}
    </div>
  );
}
