"""Turn raw resume text into a structured profile (sections, bullets, skills, dates)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .skills_db import find_skills
from .text_utils import normalize_resume_text, snippet

SECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "summary": re.compile(r"^(professional |career )?(summary|profile|objective)|^about me$"),
    "experience": re.compile(r"^(work |professional |relevant )?(experience|employment( history)?)$|^internships?$"),
    "education": re.compile(r"^(education|academic (background|qualifications?))$"),
    "skills": re.compile(r"^(technical |key |core )?(skills|competencies|technologies)( & tools| and tools)?$|^tech stack$"),
    "projects": re.compile(r"^(academic |personal |selected |key )?projects?$"),
    "certifications": re.compile(r"^(certifications?|licenses?|courses?|training)( & certifications?)?$"),
    "achievements": re.compile(r"^(achievements|awards|honou?rs|accomplishments|extracurricular.*)$"),
}

STRONG_VERBS = {
    "achieved", "analyzed", "analysed", "architected", "authored", "automated", "built", "collaborated", "configured",
    "coordinated", "created", "debugged", "delivered", "deployed", "designed", "developed", "documented", "drove",
    "engineered", "enhanced", "established", "evaluated", "executed", "extended", "improved", "increased",
    "implemented", "integrated", "introduced", "launched", "led", "maintained", "managed", "mentored", "migrated",
    "modeled", "modelled", "monitored", "optimized", "optimised", "organized", "orchestrated", "owned", "planned",
    "presented", "produced", "programmed", "published", "reduced", "refactored", "researched", "resolved",
    "restructured", "reviewed", "scaled", "secured", "shipped", "simplified", "spearheaded", "streamlined", "tested",
    "trained", "translated", "upgraded", "wrote", "contributed", "supported", "participated", "handled",
}

_MONTHS = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_RANGE = re.compile(
    rf"(?:{_MONTHS}\s+)?((?:19|20)\d{{2}})\s*(?:-|\u2013|\u2014|to)\s*(present|current|now|ongoing|(?:{_MONTHS}\s+)?(?:(?:19|20)\d{{2}}))",
    re.IGNORECASE,
)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?){2,4}\d{2,4}(?!\d)")
_METRIC = re.compile(r"\d|%|\$|\u20b9")


@dataclass
class SkillHit:
    count: int = 0
    evidence: str | None = None
    demonstrated: bool = False
    in_skills_section: bool = False


@dataclass
class ResumeProfile:
    text: str
    name: str | None
    sections: dict[str, list[str]]
    bullets: list[str]
    skills: dict[str, SkillHit]
    years: float
    has_email: bool
    has_phone: bool
    has_links: bool
    word_count: int
    pages: int = 1
    section_names: list[str] = field(default_factory=list)

    @property
    def metric_ratio(self) -> float:
        if not self.bullets:
            return 0.0
        return sum(1 for b in self.bullets if _METRIC.search(b)) / len(self.bullets)

    @property
    def strong_verb_ratio(self) -> float:
        if not self.bullets:
            return 0.0
        return sum(1 for b in self.bullets if first_word(b) in STRONG_VERBS) / len(self.bullets)


def first_word(bullet: str) -> str:
    s = re.sub(r"^-\s+", "", bullet).strip()
    m = re.match(r"[A-Za-z]+", s)
    return m.group(0).lower() if m else ""


def has_metric(text: str) -> bool:
    return bool(_METRIC.search(text))


def detect_heading(line: str) -> str | None:
    s = line.strip().rstrip(":").strip().lower()
    if not s or len(s) > 40 or s.startswith("- "):
        return None
    s = re.sub(r"\s+", " ", s)
    for name, pattern in SECTION_PATTERNS.items():
        if pattern.search(s):
            return name
    return None


def _guess_name(lines: list[str]) -> str | None:
    for line in lines[:4]:
        s = line.strip()
        if not s or "@" in s or re.search(r"\d", s) or s.startswith("- "):
            continue
        words = s.split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z.'\-]+", w) for w in words):
            if detect_heading(s) is None:
                return s.title() if s.isupper() else s
    return None


def _estimate_years(lines: list[str]) -> float:
    intervals: list[tuple[float, float]] = []
    this_year = date.today().year
    for line in lines:
        for m in _RANGE.finditer(line):
            start = int(m.group(1))
            end_raw = m.group(2).lower()
            end = this_year if end_raw in {"present", "current", "now", "ongoing"} else int(re.search(r"(19|20)\d{2}", end_raw).group(0))  # type: ignore[union-attr]
            if end < start or start < 1980 or end > this_year + 1:
                continue
            intervals.append((float(start), float(end) if end > start else start + 0.4))
    if not intervals:
        return 0.0
    intervals.sort()
    total, (cur_s, cur_e) = 0.0, intervals[0]
    for s, e in intervals[1:]:
        if s <= cur_e:
            cur_e = max(cur_e, e)
        else:
            total += cur_e - cur_s
            cur_s, cur_e = s, e
    total += cur_e - cur_s
    return round(min(total, 40.0), 1)


def parse_resume(raw_text: str, pages: int = 1) -> ResumeProfile:
    text = normalize_resume_text(raw_text)
    lines = text.split("\n")
    sections: dict[str, list[str]] = {}
    current: str | None = None
    skills: dict[str, SkillHit] = {}
    bullets: list[str] = []

    for line in lines:
        s = line.strip()
        if not s:
            continue
        heading = detect_heading(s)
        if heading:
            current = heading
            sections.setdefault(heading, [])
            continue
        if current:
            sections[current].append(s)
        if s.startswith("- ") and current != "skills":
            bullets.append(s[2:].strip())
        for skill, count in find_skills(s).items():
            hit = skills.setdefault(skill, SkillHit())
            hit.count += count
            if current == "skills":
                hit.in_skills_section = True
                if hit.evidence is None:
                    hit.evidence = snippet(s)
            else:
                if not hit.demonstrated:
                    hit.evidence = snippet(s)
                hit.demonstrated = True

    education = set(sections.get("education", []))
    years_lines = sections.get("experience") or [l for l in lines if l not in education]
    return ResumeProfile(
        text=text,
        name=_guess_name(lines),
        sections=sections,
        bullets=bullets,
        skills=skills,
        years=_estimate_years(years_lines),
        has_email=bool(_EMAIL.search(text)),
        has_phone=bool(_PHONE.search(text)),
        has_links=bool(re.search(r"linkedin\.com|github\.com|portfolio|gitlab\.com", text, re.IGNORECASE)),
        word_count=len(re.findall(r"\b\w+\b", text)),
        pages=pages,
        section_names=list(sections.keys()),
    )
