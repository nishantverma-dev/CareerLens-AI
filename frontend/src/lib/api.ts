import sampleReport from "../data/sampleReport.json";
import type { AnalysisResult, HealthInfo, SampleData } from "../types";

// Dev: empty string so Vite's proxy handles /api. Production: set VITE_API_URL to the Render URL.
const BASE = ((import.meta.env.VITE_API_URL as string | undefined) ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  constructor(message: string, status = 0) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit, timeoutMs = 90_000): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${BASE}${path}`, { ...init, signal: controller.signal });
    if (!res.ok) {
      let detail = "The server could not process this request.";
      try {
        const body = await res.json();
        if (typeof body?.detail === "string") detail = body.detail;
        else if (Array.isArray(body?.detail) && body.detail[0]?.msg) detail = String(body.detail[0].msg);
      } catch {
        /* keep default message */
      }
      throw new ApiError(detail, res.status);
    }
    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError("The request timed out. Free hosting can take up to a minute to wake up, so please try again.");
    }
    throw new ApiError("Cannot reach the CareerLens API. Start the backend (see the README) or try the sample report.");
  } finally {
    clearTimeout(timer);
  }
}

export const getHealth = () => request<HealthInfo>("/api/health", undefined, 8_000);
export const getSample = () => request<SampleData>("/api/sample", undefined, 15_000);
export const getDemo = () => request<AnalysisResult>("/api/demo", undefined, 60_000);

export async function getSampleResumeFile(): Promise<File> {
  const res = await fetch(`${BASE}/api/sample/resume.pdf`);
  if (!res.ok) throw new ApiError("The sample resume could not be loaded.", res.status);
  const blob = await res.blob();
  return new File([blob], "sample_resume.pdf", { type: "application/pdf" });
}

export function analyzeResume(file: File, jobDescription: string, useAi: boolean) {
  const form = new FormData();
  form.append("resume", file);
  form.append("job_description", jobDescription);
  form.append("use_ai", String(useAi));
  // The backend may spend up to 120 seconds per attempt and retry transient failures twice.
  return request<AnalysisResult>("/api/analyze", { method: "POST", body: form }, 390_000);
}

/** Bundled copy of the sample report so the UI still works with no backend running. */
export const offlineSample = (): AnalysisResult => sampleReport as unknown as AnalysisResult;
