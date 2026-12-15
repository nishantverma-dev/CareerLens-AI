"""Pydantic models that define the structured API contract."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

Status = Literal["matched", "partial", "missing"]
Importance = Literal["required", "preferred"]
Priority = Literal["high", "medium", "low"]


class SkillItem(BaseModel):
    name: str
    category: str = "Other"
    importance: Importance = "required"
    status: Status
    evidence: str | None = None
    related_found: list[str] = Field(default_factory=list)
    demonstrated: bool = False
    score_gain: float = 0.0


class ScoreBreakdown(BaseModel):
    skills: int
    keywords: int
    experience: int
    education: int
    impact: int


class KeywordStat(BaseModel):
    keyword: str
    jd_count: int
    resume_count: int
    present: bool
    importance: Priority


class ATSCheck(BaseModel):
    label: str
    passed: bool
    detail: str


class SectionCheck(BaseModel):
    name: str
    present: bool
    tip: str


class ATSAnalysis(BaseModel):
    score: int
    keyword_coverage: int
    keywords: list[KeywordStat]
    missing_keywords: list[str]
    sections: list[SectionCheck]
    checks: list[ATSCheck]


class Suggestion(BaseModel):
    title: str
    detail: str
    priority: Priority = "medium"
    category: str = "General"


class BulletRewrite(BaseModel):
    original: str
    improved: str
    reason: str
    needs_metric: bool = False


class InterviewQuestion(BaseModel):
    question: str
    category: Literal["technical", "project", "gap", "behavioral"] = "technical"
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    skill: str | None = None
    why_asked: str = ""
    answer_hint: str = ""


class ResourceLink(BaseModel):
    title: str
    url: str | None = None


class RoadmapItem(BaseModel):
    skill: str
    category: str = "Other"
    priority: Priority
    estimated_weeks: float = Field(gt=0)
    estimated_hours: int = Field(default=0, ge=0)
    why: str
    objectives: list[str] = Field(default_factory=list)
    steps: list[str]
    exercises: list[str] = Field(default_factory=list)
    completion_criteria: list[str] = Field(default_factory=list)
    resources: list[ResourceLink] = Field(default_factory=list)
    project_idea: str = ""
    score_gain: float = 0.0
    week_start: float | None = Field(default=None, ge=1)
    week_end: float | None = Field(default=None, gt=1)


class RoadmapPhase(BaseModel):
    name: str
    focus: str
    weeks: float = Field(ge=0)
    items: list[RoadmapItem]
    actions: list[str] = Field(default_factory=list)
    objectives: list[str] = Field(default_factory=list)
    tasks: list[str] = Field(default_factory=list)
    outcomes: list[str] = Field(default_factory=list)
    week_start: float | None = Field(default=None, ge=1)
    week_end: float | None = Field(default=None, gt=1)


class Roadmap(BaseModel):
    headline: str
    total_weeks: float = Field(ge=0)
    total_hours: int = Field(default=0, ge=0)
    hours_per_week: int = Field(default=8, ge=1)
    phases: list[RoadmapPhase]

    @model_validator(mode="after")
    def reconcile_schedule(self) -> "Roadmap":
        planned_skills: set[str] = set()
        current_week = 1.0
        total_hours = 0
        for phase in self.phases:
            phase_start = current_week if phase.items else None
            phase_weeks = 0
            for item in phase.items:
                key = item.skill.strip().casefold()
                if not key or key in planned_skills:
                    raise ValueError("Roadmap skill activities must be named and unique")
                planned_skills.add(key)
                requested_hours = item.estimated_hours or round(item.estimated_weeks * self.hours_per_week)
                duration_weeks = round(requested_hours / self.hours_per_week, 4)
                item.estimated_weeks = duration_weeks
                item.estimated_hours = requested_hours
                item.week_start = current_week
                item.week_end = round(current_week + duration_weeks, 4)
                current_week = item.week_end
                phase_weeks += duration_weeks
                total_hours += requested_hours
            phase.weeks = phase_weeks
            phase.week_start = phase_start
            phase.week_end = current_week - 1 if phase.items else None

        self.total_weeks = round(current_week - 1, 4)
        self.total_hours = total_hours
        self.headline = (
            f"About {self.total_weeks:g} weeks at {self.hours_per_week} hours per week. "
            "Practical projects and interview preparation are included in each skill plan."
            if self.total_weeks
            else "No skill gaps detected. Focus on interview practice and polishing project write-ups."
        )
        return self


class SkillCounts(BaseModel):
    matched: int
    partial: int
    missing: int
    total: int
    required_total: int
    required_matched: int


class ResumeStats(BaseModel):
    words: int
    pages: int
    bullets: int
    sections_found: list[str]
    estimated_years: float
    metric_bullet_ratio: float


class AnalysisResult(BaseModel):
    id: str
    created_at: str
    mode: Literal["demo", "gemini"]
    model: str | None = None  # Gemini model name when mode == "gemini", otherwise None
    candidate_name: str | None = None
    target_role: str
    overall_score: int
    verdict: str
    summary: str
    score_breakdown: ScoreBreakdown
    skills: list[SkillItem]
    skill_counts: SkillCounts
    strengths: list[str]
    weaknesses: list[str]
    ats: ATSAnalysis
    suggestions: list[Suggestion]
    rewrites: list[BulletRewrite]
    interview_questions: list[InterviewQuestion]
    roadmap: Roadmap
    resume_stats: ResumeStats
    warnings: list[str] = Field(default_factory=list)


class TextAnalysisRequest(BaseModel):
    resume_text: str = Field(min_length=100, max_length=60000)
    job_description: str = Field(min_length=50, max_length=20000)
    use_ai: bool = True


class HealthResponse(BaseModel):
    status: str
    mode: Literal["demo", "gemini"]
    model: str | None = None
    gemini_configured: bool
    gemini_connectivity: Literal["unknown", "reachable", "unreachable"]
    version: str


class SampleResponse(BaseModel):
    resume_text: str
    job_description: str
    resume_filename: str
