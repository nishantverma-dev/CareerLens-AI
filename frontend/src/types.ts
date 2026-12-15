export type Status = "matched" | "partial" | "missing";
export type Importance = "required" | "preferred";
export type Priority = "high" | "medium" | "low";

export interface SkillItem {
  name: string;
  category: string;
  importance: Importance;
  status: Status;
  evidence: string | null;
  related_found: string[];
  demonstrated: boolean;
  score_gain: number;
}

export interface ScoreBreakdown {
  skills: number;
  keywords: number;
  experience: number;
  education: number;
  impact: number;
}

export interface KeywordStat {
  keyword: string;
  jd_count: number;
  resume_count: number;
  present: boolean;
  importance: Priority;
}

export interface ATSCheck { label: string; passed: boolean; detail: string }
export interface SectionCheck { name: string; present: boolean; tip: string }

export interface ATSAnalysis {
  score: number;
  keyword_coverage: number;
  keywords: KeywordStat[];
  missing_keywords: string[];
  sections: SectionCheck[];
  checks: ATSCheck[];
}

export interface Suggestion { title: string; detail: string; priority: Priority; category: string }
export interface BulletRewrite { original: string; improved: string; reason: string; needs_metric: boolean }

export interface InterviewQuestion {
  question: string;
  category: "technical" | "project" | "gap" | "behavioral";
  difficulty: "easy" | "medium" | "hard";
  skill: string | null;
  why_asked: string;
  answer_hint: string;
}

export interface ResourceLink { title: string; url: string | null }

export interface RoadmapItem {
  skill: string;
  category?: string;
  priority: Priority;
  estimated_weeks: number;
  estimated_hours?: number;
  why: string;
  objectives?: string[];
  steps: string[];
  exercises?: string[];
  completion_criteria?: string[];
  resources: ResourceLink[];
  project_idea: string;
  score_gain: number;
  week_start?: number | null;
  week_end?: number | null;
}

export interface RoadmapPhase { name: string; focus: string; weeks: number; items: RoadmapItem[]; actions?: string[]; objectives?: string[]; tasks?: string[]; outcomes?: string[]; week_start?: number | null; week_end?: number | null }
export interface Roadmap { headline: string; total_weeks: number; total_hours?: number; hours_per_week: number; phases: RoadmapPhase[] }

export interface SkillCounts {
  matched: number;
  partial: number;
  missing: number;
  total: number;
  required_total: number;
  required_matched: number;
}

export interface ResumeStats {
  words: number;
  pages: number;
  bullets: number;
  sections_found: string[];
  estimated_years: number;
  metric_bullet_ratio: number;
}

export interface AnalysisResult {
  id: string;
  created_at: string;
  mode: "demo" | "gemini";
  model?: string | null;
  candidate_name: string | null;
  target_role: string;
  overall_score: number;
  verdict: string;
  summary: string;
  score_breakdown: ScoreBreakdown;
  skills: SkillItem[];
  skill_counts: SkillCounts;
  strengths: string[];
  weaknesses: string[];
  ats: ATSAnalysis;
  suggestions: Suggestion[];
  rewrites: BulletRewrite[];
  interview_questions: InterviewQuestion[];
  roadmap: Roadmap;
  resume_stats: ResumeStats;
  warnings: string[];
}

export interface HealthInfo {
  status: string;
  mode: "demo" | "gemini";
  model: string | null;
  gemini_configured: boolean;
  gemini_connectivity: "unknown" | "reachable" | "unreachable";
  version: string;
}
export interface SampleData { resume_text: string; job_description: string; resume_filename: string }

export interface HistoryEntry {
  id: string;
  created_at: string;
  role: string;
  score: number;
  matched: number;
  total: number;
  mode: "demo" | "gemini";
}
