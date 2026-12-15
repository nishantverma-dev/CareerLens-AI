"""Deterministic scoring shared by the local engine and the Gemini path.

Using one formula for both modes keeps scores consistent and explainable:
  overall = 50% skills + 20% ATS keywords + 15% experience + 5% education + 10% impact
"""
from __future__ import annotations

import re

from .job_parser import JobProfile
from .resume_parser import ResumeProfile
from .schemas import ScoreBreakdown, SkillCounts, SkillItem
from .skills_db import CATEGORY, canonical_skill

WEIGHTS = {"skills": 0.50, "keywords": 0.20, "experience": 0.15, "education": 0.05, "impact": 0.10}
_DEGREE_IN_RESUME = re.compile(r"b\.?\s?tech|bachelor|\bb\.?e\.?\b|b\.?sc|master|m\.?tech|\bm\.?s\.?\b|ph\.?d|university|college|institute", re.IGNORECASE)


def skill_weight(item: SkillItem) -> float:
    weight = 1.0 if item.importance == "required" else 0.5
    if item.category == "Soft Skills":
        weight *= 0.5
    return weight


def _credit(status: str) -> float:
    return {"matched": 1.0, "partial": 0.5}.get(status, 0.0)


def _skill_key(name: str) -> str:
    canonical = canonical_skill(name)
    if canonical:
        return canonical.casefold()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9+#]+", " ", name.casefold())).strip()


def normalize_skill_items(items: list[SkillItem]) -> list[SkillItem]:
    """Merge aliases only; related technologies remain distinct requirements."""
    merged: dict[str, SkillItem] = {}
    rank = {"missing": 0, "partial": 1, "matched": 2}
    for item in items:
        name = canonical_skill(item.name) or re.sub(r"\s+", " ", item.name).strip()
        key = _skill_key(name)
        if not key:
            continue
        status = item.status
        if status == "matched" and not (item.evidence or item.demonstrated):
            status = "missing"
        candidate = item.model_copy(update={
            "name": name,
            "category": CATEGORY.get(name, item.category),
            "status": status,
            "evidence": item.evidence if status != "missing" else None,
            "related_found": list(dict.fromkeys(item.related_found))[:3] if status == "partial" else [],
            "demonstrated": item.demonstrated if status == "matched" else False,
            "score_gain": 0.0,
        })
        existing = merged.get(key)
        if existing is None:
            merged[key] = candidate
            continue
        strongest = max((existing.status, candidate.status), key=lambda value: rank[value])
        matched_evidence = next((value for value in (existing, candidate) if value.status == "matched" and (value.evidence or value.demonstrated)), None)
        evidence = (matched_evidence or candidate if candidate.status == strongest else existing).evidence
        related = list(dict.fromkeys(existing.related_found + candidate.related_found))[:3]
        merged[key] = existing.model_copy(update={
            "importance": "required" if "required" in {existing.importance, candidate.importance} else "preferred",
            "status": strongest,
            "evidence": evidence if strongest != "missing" else None,
            "related_found": related if strongest == "partial" else [],
            "demonstrated": bool(matched_evidence and matched_evidence.demonstrated) if strongest == "matched" else False,
            "score_gain": 0.0,
        })
    return list(merged.values())


def skills_score(items: list[SkillItem]) -> int | None:
    items = normalize_skill_items(items)
    total = sum(skill_weight(i) for i in items)
    if total == 0:
        return None
    return round(100 * sum(skill_weight(i) * _credit(i.status) for i in items) / total)


def finalize_skills(items: list[SkillItem], available_score: float | None = None) -> list[SkillItem]:
    """Attach each gap's weighted score contribution and sort by status and gain."""
    items[:] = normalize_skill_items(items)
    total = sum(skill_weight(i) for i in items) or 1.0
    raw_gains: dict[str, float] = {}
    for item in items:
        gap = 1.0 - _credit(item.status)
        raw_gains[item.name] = WEIGHTS["skills"] * 100 * skill_weight(item) * gap / total

    raw_total = sum(raw_gains.values())
    cap = raw_total if available_score is None else max(0.0, min(raw_total, available_score))
    scale = min(1.0, cap / raw_total) if raw_total else 0.0
    for item in items:
        item.score_gain = round(raw_gains[item.name] * scale, 2)

    while sum(item.score_gain for item in items) > cap + 1e-9:
        largest = max(items, key=lambda item: item.score_gain, default=None)
        if largest is None or largest.score_gain <= 0:
            break
        largest.score_gain = round(largest.score_gain - 0.01, 2)

    order = {"matched": 0, "partial": 1, "missing": 2}
    items.sort(key=lambda i: (order[i.status], i.importance != "required", -i.score_gain, i.name))
    return items


def count_skills(items: list[SkillItem]) -> SkillCounts:
    items = normalize_skill_items(items)
    required = [i for i in items if i.importance == "required"]
    return SkillCounts(
        matched=sum(i.status == "matched" for i in items),
        partial=sum(i.status == "partial" for i in items),
        missing=sum(i.status == "missing" for i in items),
        total=len(items),
        required_total=len(required),
        required_matched=sum(i.status == "matched" for i in required),
    )


def experience_score(resume: ResumeProfile, job: JobProfile) -> int:
    has_practice = "experience" in resume.sections or "projects" in resume.sections
    bonus = 10 if "projects" in resume.sections else 0
    if job.required_years is None:
        base = 70 if "experience" in resume.sections else 55
        return min(85, base + bonus)
    if job.required_years == 0:
        return 85 if has_practice else 60
    ratio = resume.years / job.required_years
    return max(20, min(100, round(ratio * 100 + bonus)))


def education_score(resume: ResumeProfile, job: JobProfile) -> int:
    edu_text = " ".join(resume.sections.get("education", []))
    has_degree = bool(_DEGREE_IN_RESUME.search(edu_text)) if edu_text else False
    if job.wants_degree:
        return 100 if has_degree else 40
    return 85 if has_degree else 60


def impact_score(resume: ResumeProfile) -> int:
    if not resume.bullets:
        return 35
    score = 30 + 35 * min(1.0, resume.metric_ratio / 0.4) + 35 * resume.strong_verb_ratio
    return round(min(100, score))


def overall_score(b: ScoreBreakdown) -> int:
    return round(
        WEIGHTS["skills"] * b.skills
        + WEIGHTS["keywords"] * b.keywords
        + WEIGHTS["experience"] * b.experience
        + WEIGHTS["education"] * b.education
        + WEIGHTS["impact"] * b.impact
    )


def verdict_for(score: int) -> str:
    if score >= 80:
        return "Strong match"
    if score >= 65:
        return "Good match"
    if score >= 45:
        return "Moderate match"
    return "Needs work"
