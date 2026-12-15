import type { SkillItem } from "../types";

export interface SkillTally {
  matched: number;
  partial: number;
  missing: number;
  total: number;
  gaps: number; // partial + missing
  requiredTotal: number;
  requiredMatched: number;
  matchedPct: number;
}

const SKILL_ALIASES: Record<string, string> = {
  "git hub": "GitHub",
  "github.com": "GitHub",
  "git lab": "GitLab",
  "gitlab.com": "GitLab",
  postgres: "PostgreSQL",
  postgresql: "PostgreSQL",
  reactjs: "React",
  "react.js": "React",
  nodejs: "Node.js",
  "node js": "Node.js",
  sklearn: "scikit-learn",
  "scikit learn": "scikit-learn",
  "data structures": "Data Structures & Algorithms",
  "data structures and algorithms": "Data Structures & Algorithms",
  "algorithms and data structures": "Data Structures & Algorithms",
  "data structures algorithms": "Data Structures & Algorithms",
  dsa: "Data Structures & Algorithms",
};

function normalizedName(name: string): string {
  const trimmed = name.trim();
  return (SKILL_ALIASES[trimmed.toLocaleLowerCase()] ?? trimmed).toLocaleLowerCase();
}

export function normalizeSkillItems(skills: SkillItem[]): SkillItem[] {
  const unique = new Map<string, SkillItem>();
  const statusRank = { missing: 0, partial: 1, matched: 2 };
  for (const skill of skills) {
    const key = normalizedName(skill.name);
    if (!key) continue;
    const existing = unique.get(key);
        if (!existing) { 
          const status = skill.status === "matched" && !skill.evidence && !skill.demonstrated ? "missing" : skill.status; 
          unique.set(key, { 
            ...skill, 
            name: SKILL_ALIASES[skill.name.trim().toLocaleLowerCase()] ?? skill.name.trim(), 
            status, 
            evidence: status === "missing" ? null : skill.evidence, 
            related_found: status === "partial" ? skill.related_found : [], 
            demonstrated: status === "matched" && skill.demonstrated, 
          }); 
          continue;
    }
    const status = statusRank[existing.status] >= statusRank[skill.status] ? existing.status : skill.status;
    const matchedEvidence = [existing, skill].find((item) => item.status === "matched" && (item.evidence || item.demonstrated));
    const effectiveStatus = status === "matched" && !matchedEvidence
      ? existing.status === "partial" || skill.status === "partial" ? "partial" : "missing"
      : status;
    unique.set(key, {
      ...existing,
      importance: existing.importance === "required" || skill.importance === "required" ? "required" : "preferred",
      status: effectiveStatus,
      evidence: effectiveStatus === "missing" ? null : matchedEvidence?.evidence ?? existing.evidence ?? skill.evidence,
      related_found: effectiveStatus === "partial" ? [...new Set([...existing.related_found, ...skill.related_found])] : [],
      score_gain: Math.max(existing.score_gain, skill.score_gain),
      demonstrated: effectiveStatus === "matched" && Boolean(matchedEvidence?.demonstrated),
    });
  }
  return [...unique.values()];
}

/** Single source of truth for skill counts. Every card, chart and legend derives from this. */
export function countSkills(skills: SkillItem[]): SkillTally {
  const normalized = normalizeSkillItems(skills);
  const matched = normalized.filter((s) => s.status === "matched").length;
  const partial = normalized.filter((s) => s.status === "partial").length;
  const missing = normalized.filter((s) => s.status === "missing").length;
  const required = normalized.filter((s) => s.importance === "required");
  const total = normalized.length;
  return {
    matched,
    partial,
    missing,
    total,
    gaps: partial + missing,
    requiredTotal: required.length,
    requiredMatched: required.filter((s) => s.status === "matched").length,
    matchedPct: total ? Math.round((matched / total) * 100) : 0,
  };
}

export function rankOpportunities(skills: SkillItem[], limit = 8): SkillItem[] {
  return normalizeSkillItems(skills)
    .filter((skill) => skill.status !== "matched")
    .sort((a, b) =>
      b.score_gain - a.score_gain
      || Number(b.importance === "required") - Number(a.importance === "required")
      || Number(b.status === "missing") - Number(a.status === "missing")
      || a.name.localeCompare(b.name),
    )
    .slice(0, limit);
}
