"""Parse a job description: role title, required vs preferred skills, keywords."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from .skills_db import SKILL_WORDS, find_skills
from .text_utils import STOPWORDS

_PREFERRED_HINT = re.compile(r"nice to have|preferred|bonus|good to have|a plus|desirable|optional|\bplus\b", re.IGNORECASE)
_REQUIRED_HEADING = re.compile(r"requirements?|qualifications?|responsibilit|must|required|what you|who you|about you|what we.re looking", re.IGNORECASE)
_PREFERRED_HEADING = re.compile(r"nice to have|preferred|bonus|good to have|desirable|a plus|plus points", re.IGNORECASE)
_DEGREE = re.compile(r"bachelor|b\.?\s?tech|\bb\.?e\.?\b|b\.?sc|master|m\.?tech|\bm\.?s\.?\b|degree|ph\.?d", re.IGNORECASE)
_ENTRY = re.compile(r"fresher|entry[- ]level|new grad|graduate|intern(ship)?\b|0\s*[-\u2013to]+\s*1\s*years?", re.IGNORECASE)


@dataclass
class JobProfile:
    text: str
    role: str
    skills: dict[str, str]  # skill -> "required" | "preferred"
    skill_counts: dict[str, int]
    required_years: int | None
    wants_degree: bool
    term_counts: Counter


def _role(lines: list[str]) -> str:
    for line in lines[:12]:
        m = re.match(r"\s*(?:job\s*title|position|role|title)\s*[:\-]\s*(.+)", line, re.IGNORECASE)
        if m:
            return m.group(1).strip()[:80]
    for line in lines[:5]:
        s = line.strip().strip("#*").strip()
        if 3 <= len(s) <= 80 and not s.endswith((".", ":")) and len(s.split()) <= 10:
            return s
    return "Target Role"


def _required_years(text: str) -> int | None:
    if _ENTRY.search(text[:600]):
        return 0
    for m in re.finditer(r"(\d{1,2})\s*\+?\s*(?:-|\u2013|to)?\s*\d{0,2}\s*\+?\s*(?:years?|yrs?)", text, re.IGNORECASE):
        context = text[max(0, m.start() - 70): m.end() + 70].lower()
        if "experience" in context:
            return min(int(m.group(1)), 15)
    return None


def parse_job(text: str) -> JobProfile:
    text = text.replace("\r\n", "\n").strip()
    lines = [l for l in text.split("\n")]
    skills: dict[str, str] = {}
    counts: dict[str, int] = {}
    context = "required"

    for line in lines:
        s = line.strip()
        if not s:
            continue
        is_heading = (
            len(s) < 60 and not s.startswith(("-", "*", "\u2022")) and not s.endswith(".")
            and (len(s.split()) <= 6 or s.endswith(":") or s.isupper() or s.startswith("#"))
        )
        if is_heading:
            if _PREFERRED_HEADING.search(s):
                context = "preferred"
            elif _REQUIRED_HEADING.search(s):
                context = "required"
        line_ctx = "preferred" if (_PREFERRED_HINT.search(s) and not is_heading) else context
        for skill, count in find_skills(s).items():
            counts[skill] = counts.get(skill, 0) + count
            if skills.get(skill) == "required" or line_ctx == "required":
                skills[skill] = "required"
            else:
                skills[skill] = "preferred"

    term_counts: Counter = Counter()
    for token in re.findall(r"[a-z][a-z\-]{3,}", text.lower()):
        token = token.strip("-")
        if len(token) < 4 or token in STOPWORDS or token in SKILL_WORDS:
            continue
        term_counts[token] += 1

    return JobProfile(
        text=text,
        role=_role(lines),
        skills=skills,
        skill_counts=counts,
        required_years=_required_years(text),
        wants_degree=bool(_DEGREE.search(text)),
        term_counts=term_counts,
    )
