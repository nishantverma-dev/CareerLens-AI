"""Local analysis engine. Powers demo mode and is the grounding layer for Gemini mode."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from . import content
from .ats import analyze_ats
from .job_parser import JobProfile, parse_job
from .resume_parser import ResumeProfile, parse_resume
from .schemas import (
    AnalysisResult, BulletRewrite, InterviewQuestion, ResumeStats, RoadmapItem, ScoreBreakdown,
    SkillItem, Suggestion,
)
from .scoring import (
    count_skills, education_score, experience_score, finalize_skills, impact_score, normalize_skill_items,
    overall_score, skills_score, verdict_for,
)
from .skills_db import CATEGORY, RELATED


@dataclass
class AIContent:
    """Validated, grounded content produced by the LLM. Any field left empty falls back to local output."""

    role: str | None = None
    summary: str | None = None
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    suggestions: list[Suggestion] = field(default_factory=list)
    rewrites: list[BulletRewrite] = field(default_factory=list)
    questions: list[InterviewQuestion] = field(default_factory=list)
    roadmap_overrides: dict[str, RoadmapItem] = field(default_factory=dict)


def classify_skills(resume: ResumeProfile, job: JobProfile) -> list[SkillItem]:
    items: list[SkillItem] = []
    for skill, importance in job.skills.items():
        hit = resume.skills.get(skill)
        category = CATEGORY.get(skill, "Other")
        if hit:
            items.append(SkillItem(name=skill, category=category, importance=importance, status="matched",  # type: ignore[arg-type]
                                   evidence=hit.evidence, demonstrated=hit.demonstrated))
            continue
        related = [r for r in RELATED.get(skill, []) if r in resume.skills]
        if related:
            ev = resume.skills[related[0]].evidence
            items.append(SkillItem(name=skill, category=category, importance=importance, status="partial",  # type: ignore[arg-type]
                                   related_found=related[:3], evidence=ev))
        else:
            items.append(SkillItem(name=skill, category=category, importance=importance, status="missing"))  # type: ignore[arg-type]
    return items


def build_breakdown(items: list[SkillItem], resume: ResumeProfile, job: JobProfile, keyword_cov: int) -> tuple[ScoreBreakdown, list[str]]:
    warnings: list[str] = []
    s = skills_score(items)
    if s is None:
        s = keyword_cov
        warnings.append("No recognisable skills were found in the job description, so the skills score uses keyword coverage instead. Try pasting the full job description.")
    return ScoreBreakdown(
        skills=s, keywords=keyword_cov, experience=experience_score(resume, job),
        education=education_score(resume, job), impact=impact_score(resume),
    ), warnings


def summarize(name: str | None, role: str, items: list[SkillItem], score: int, verdict: str) -> str:
    counts = count_skills(items)
    who = name or "Your resume"
    if counts.total == 0:
        return f"{who} scored {score}/100 for {role}. The job description did not contain recognisable skills, so the score leans on keyword coverage."
    top_gaps = [i.name for i in items if i.status == "missing" and i.importance == "required"][:3]
    gap_text = f" The biggest gaps are {', '.join(top_gaps)}." if top_gaps else " No required skills are missing."
    return (f"{who} is a {verdict.lower()} for {role} with a score of {score}/100. "
            f"It shows {counts.matched} of {counts.total} skills from the job description ({counts.required_matched} of {counts.required_total} required).{gap_text}")


def assemble(resume: ResumeProfile, job: JobProfile, items: list[SkillItem], mode: str,
             warnings: list[str] | None = None, ai: AIContent | None = None) -> AnalysisResult:
    """Build the full result from classified skills. Shared by demo and Gemini modes."""
    items = normalize_skill_items(items)
    ats = analyze_ats(job, resume)
    breakdown, extra = build_breakdown(items, resume, job, ats.keyword_coverage)
    score = overall_score(breakdown)
    items = finalize_skills(items, available_score=100 - score)
    verdict = verdict_for(score)
    strengths, weaknesses = content.build_strengths_weaknesses(items, resume, ats)
    ai = ai or AIContent()
    role = ai.role or job.role
    rewrites = list(ai.rewrites)
    if len(rewrites) < 3:
        seen = {r.original.lower() for r in rewrites}
        for r in content.build_rewrites(resume):
            if len(rewrites) >= 5:
                break
            if r.original.lower() not in seen:
                rewrites.append(r)
    questions = list(ai.questions)
    if len(questions) < 8:
        have = {q.question.lower() for q in questions}
        questions += [q for q in content.build_questions(items, resume, job) if q.question.lower() not in have][: 14 - len(questions)]
    return AnalysisResult(
        id=uuid.uuid4().hex[:12],
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        mode=mode,  # type: ignore[arg-type]
        candidate_name=resume.name,
        target_role=role,
        overall_score=score,
        verdict=verdict,
        summary=ai.summary or summarize(resume.name, role, items, score, verdict),
        score_breakdown=breakdown,
        skills=items,
        skill_counts=count_skills(items),
        strengths=ai.strengths or strengths,
        weaknesses=ai.weaknesses or weaknesses,
        ats=ats,
        suggestions=ai.suggestions or content.build_suggestions(items, resume, job, ats),
        rewrites=rewrites,
        interview_questions=questions,
        roadmap=content.build_roadmap(items, ai.roadmap_overrides),
        resume_stats=ResumeStats(
            words=resume.word_count, pages=resume.pages, bullets=len(resume.bullets), sections_found=resume.section_names,
            estimated_years=resume.years, metric_bullet_ratio=round(resume.metric_ratio, 2)),
        warnings=(warnings or []) + extra,
    )


def analyze_local(resume_text: str, job_text: str, pages: int = 1, warnings: list[str] | None = None) -> AnalysisResult:
    resume = parse_resume(resume_text, pages=pages)
    job = parse_job(job_text)
    return assemble(resume, job, classify_skills(resume, job), mode="demo", warnings=warnings)
