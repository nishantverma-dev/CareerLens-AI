"""Text normalisation helpers shared by the parsers."""
from __future__ import annotations

import re

_BULLET_GLYPHS = "\u2022\u25aa\u25e6\u25cf\u25cb\u25a0\u25a1\u2023\u2219\u00b7\u25b8\u25ba\u27a2\uf0b7\uf0a7"
_BULLET_ONLY = re.compile(f"^[{_BULLET_GLYPHS}]$")
_BULLET_START = re.compile(f"^(?:[{_BULLET_GLYPHS}]|[-\u2013\u2014*])\\s+")
_YEAR = re.compile(r"(19|20)\d{2}")

STOPWORDS = {
    "the", "and", "for", "with", "you", "your", "our", "are", "will", "have", "has", "who", "that", "this", "from",
    "their", "they", "them", "can", "able", "all", "any", "but", "not", "other", "such", "more", "most", "also",
    "into", "about", "over", "under", "within", "across", "using", "use", "used", "etc", "per", "via", "own",
    "experience", "work", "working", "works", "team", "teams", "ability", "strong", "skills", "skill", "looking",
    "role", "roles", "responsibilities", "responsibility", "requirements", "requirement", "years", "year",
    "including", "include", "includes", "join", "company", "candidate", "candidates", "position", "preferred",
    "required", "qualifications", "qualification", "plus", "good", "great", "excellent", "knowledge", "understanding",
    "well", "must", "should", "would", "could", "may", "might", "new", "high", "best", "help", "make", "need",
    "needs", "build", "building", "develop", "developing", "development", "developer", "engineer", "engineers",
    "engineering", "software", "technical", "technology", "technologies", "solutions", "solution", "business",
    "customers", "customer", "product", "products", "projects", "project", "based", "related", "relevant", "key",
    "while", "where", "what", "when", "which", "how", "why", "than", "then", "these", "those", "its", "his", "her",
    "being", "been", "were", "was", "had", "does", "did", "get", "got", "set", "day", "days", "time", "part",
    "full", "like", "love", "want", "wants", "seeking", "opportunity", "opportunities", "environment", "culture",
    "benefits", "salary", "location", "remote", "hybrid", "onsite", "apply", "application", "degree", "bachelor",
    "master", "science", "computer", "related", "field", "equivalent", "similar", "various", "variety", "ensure",
    "ensuring", "support", "supporting", "provide", "providing", "drive", "driving", "deliver", "delivering",
    "create", "creating", "design", "designing", "implement", "implementing", "maintain", "maintaining", "write",
    "writing", "collaborate", "collaborating", "participate", "contribute", "contributing", "responsible",
    "familiarity", "proficiency", "proficient", "hands", "hands-on", "minimum", "least", "nice", "have",
    "internship", "intern", "fresher", "entry", "level", "junior", "senior", "lead",
}


def normalize_resume_text(raw: str) -> str:
    """Clean PDF text: unify bullets, re-join wrapped lines, drop odd whitespace."""
    raw = raw.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ").replace("\t", " ")
    out: list[str] = []
    pending_bullet = False
    for line in raw.split("\n"):
        s = re.sub(r"\s{2,}", " ", line.strip())
        if not s:
            pending_bullet = False
            out.append("")
            continue
        if _BULLET_ONLY.match(s):
            pending_bullet = True
            continue
        m = _BULLET_START.match(s)
        if m:
            out.append("- " + s[m.end():].strip())
            pending_bullet = False
            continue
        if pending_bullet:
            out.append("- " + s)
            pending_bullet = False
            continue
        if out and out[-1].startswith("- ") and _is_continuation(out[-1], s):
            out[-1] = out[-1] + " " + s
            continue
        out.append(s)
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _is_continuation(previous_bullet: str, line: str) -> bool:
    if previous_bullet.rstrip().endswith((".", "!", "?", ":")):
        return line[0].islower()
    if line[0].islower() or line[0] in "(&":
        return True
    return (
        len(previous_bullet) >= 80
        and len(line) < 70
        and not _YEAR.search(line)
        and "|" not in line
        and not line.isupper()
        and not line.endswith(":")
    )


def snippet(line: str, limit: int = 140) -> str:
    line = re.sub(r"^-\s+", "", line.strip())
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "\u2026"


def squash(s: str) -> str:
    """Lower-case and collapse whitespace/punctuation for fuzzy containment checks."""
    return re.sub(r"[^a-z0-9%+#]+", " ", s.lower()).strip()


def contains_fuzzy(haystack: str, needle: str) -> bool:
    n = squash(needle)
    return bool(n) and n in squash(haystack)
