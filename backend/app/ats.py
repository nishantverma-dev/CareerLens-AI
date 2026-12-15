"""ATS keyword and formatting analysis."""
from __future__ import annotations

import re

from .job_parser import JobProfile
from .resume_parser import ResumeProfile
from .schemas import ATSAnalysis, ATSCheck, KeywordStat, SectionCheck
from .skills_db import PATTERNS

_IMPORTANCE_WEIGHT = {"high": 3, "medium": 2, "low": 1}


def _term_pattern(term: str) -> re.Pattern[str]:
    stem = term[:5] if len(term) >= 7 else term
    return re.compile(rf"(?<![a-z]){re.escape(stem)}[a-z]*", re.IGNORECASE)


def build_keywords(job: JobProfile, resume: ResumeProfile) -> list[KeywordStat]:
    stats: list[KeywordStat] = []
    for skill, importance in job.skills.items():
        jd_count = job.skill_counts.get(skill, 1)
        hit = resume.skills.get(skill)
        level = "high" if importance == "required" or jd_count >= 3 else "medium"
        stats.append(KeywordStat(keyword=skill, jd_count=jd_count, resume_count=hit.count if hit else 0, present=bool(hit), importance=level))
    stats.sort(key=lambda k: (k.importance != "high", -k.jd_count, k.keyword))

    terms = [(t, c) for t, c in job.term_counts.most_common(40) if c >= 2][:12]
    lower = resume.text.lower()
    for term, count in terms:
        found = len(_term_pattern(term).findall(lower))
        stats.append(KeywordStat(keyword=term, jd_count=count, resume_count=found, present=found > 0, importance="medium" if count >= 3 else "low"))
    return stats[:30]


def coverage(keywords: list[KeywordStat]) -> int:
    total = sum(_IMPORTANCE_WEIGHT[k.importance] for k in keywords)
    if not total:
        return 0
    got = sum(_IMPORTANCE_WEIGHT[k.importance] for k in keywords if k.present)
    return round(100 * got / total)


def section_checks(resume: ResumeProfile) -> list[SectionCheck]:
    s = resume.sections
    return [
        SectionCheck(name="Summary", present="summary" in s, tip="A 2-3 line summary that names your target role helps both recruiters and ATS parsers."),
        SectionCheck(name="Experience", present="experience" in s, tip="Use a standard 'Experience' heading. Internships and freelance work count."),
        SectionCheck(name="Projects", present="projects" in s, tip="Projects are your strongest proof of skill when work experience is limited."),
        SectionCheck(name="Education", present="education" in s, tip="Include your degree, institution and graduation year."),
        SectionCheck(name="Skills", present="skills" in s, tip="A dedicated skills section gives ATS software an easy keyword list."),
        SectionCheck(name="Certifications", present="certifications" in s, tip="Optional, but relevant certificates add keyword coverage."),
    ]


def format_checks(resume: ResumeProfile) -> list[ATSCheck]:
    words = resume.word_count
    return [
        ATSCheck(label="Email address found", passed=resume.has_email, detail="Recruiters and ATS need a machine-readable email." if not resume.has_email else "Contact email detected."),
        ATSCheck(label="Phone number found", passed=resume.has_phone, detail="Add a phone number in plain text." if not resume.has_phone else "Phone number detected."),
        ATSCheck(label="Professional links", passed=resume.has_links, detail="Add GitHub, LinkedIn or a portfolio link." if not resume.has_links else "LinkedIn, GitHub or portfolio link detected."),
        ATSCheck(label="Readable length", passed=250 <= words <= 1100, detail=f"{words} words. Aim for roughly 300 to 900 words (one page for students)."),
        ATSCheck(label="Uses bullet points", passed=len(resume.bullets) >= 5, detail=f"{len(resume.bullets)} bullet points detected. Bullets are easier for ATS to parse."),
        ATSCheck(label="Standard section headings", passed=sum(k in resume.sections for k in ("experience", "education", "skills", "projects")) >= 3, detail="Headings such as Experience, Education, Skills and Projects parse most reliably."),
        ATSCheck(label="Quantified achievements", passed=resume.metric_ratio >= 0.25, detail=f"{round(resume.metric_ratio * 100)}% of bullets contain numbers. Aim for at least a third."),
    ]


def analyze_ats(job: JobProfile, resume: ResumeProfile) -> ATSAnalysis:
    keywords = build_keywords(job, resume)
    cov = coverage(keywords)
    sections = section_checks(resume)
    checks = format_checks(resume)
    core_sections = [s for s in sections if s.name in {"Experience", "Projects", "Education", "Skills"}]
    section_pct = 100 * sum(s.present for s in core_sections) / len(core_sections)
    check_pct = 100 * sum(c.passed for c in checks) / len(checks)
    score = round(0.60 * cov + 0.25 * section_pct + 0.15 * check_pct)
    missing = [k.keyword for k in keywords if not k.present and k.importance != "low"][:15]
    return ATSAnalysis(score=score, keyword_coverage=cov, keywords=keywords, missing_keywords=missing, sections=sections, checks=checks)


def skills_present_in_text(text: str) -> set[str]:
    return {skill for skill, pattern in PATTERNS.items() if pattern.search(text)}
