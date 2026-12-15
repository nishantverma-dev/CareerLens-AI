import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ResultGate } from "../components/ResultGate";
import { Badge, Card, PageHeader, Stat, StatusIcon } from "../components/ui";
import { countSkills, normalizeSkillItems } from "../lib/skills";
import { CHART_TOOLTIP, cn, STATUS_COLOR, STATUS_LABEL } from "../lib/utils";
import type { AnalysisResult, Status } from "../types";

type Filter = "all" | "required" | "preferred";
const STATUSES: Status[] = ["matched", "partial", "missing"];

function Content({ r }: { r: AnalysisResult }) {
  const [filter, setFilter] = useState<Filter>("all");
  const normalizedSkills = useMemo(() => normalizeSkillItems(r.skills), [r.skills]);
  const skills = useMemo(() => normalizedSkills.filter((s) => filter === "all" || s.importance === filter), [normalizedSkills, filter]);
  const all = useMemo(() => countSkills(normalizedSkills), [normalizedSkills]);
  const shown = useMemo(() => countSkills(skills), [skills]);

  const byCategory = useMemo(() => {
    const map = new Map<string, { category: string; matched: number; partial: number; missing: number }>();
    for (const s of skills) {
      const row = map.get(s.category) ?? { category: s.category, matched: 0, partial: 0, missing: 0 };
      row[s.status] += 1;
      map.set(s.category, row);
    }
    return [...map.values()].sort((a, b) => b.matched + b.partial + b.missing - (a.matched + a.partial + a.missing));
  }, [skills]);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Skill analysis"
        subtitle="Every skill the job description asks for, checked against your resume. Partial means you show a related skill that transfers."
        actions={
          <div className="inline-flex rounded-xl border border-navy-600 bg-navy-800 p-1" role="tablist" aria-label="Filter skills">
            {(["all", "required", "preferred"] as Filter[]).map((f) => (
              <button key={f} type="button" role="tab" aria-selected={filter === f} onClick={() => setFilter(f)}
                className={cn("rounded-lg px-3 py-1.5 text-xs font-semibold capitalize transition", filter === f ? "bg-gradient-to-r from-brand-violet to-brand-blue text-white" : "text-slate-400 hover:text-white")}>
                {f}
              </button>
            ))}
          </div>
        }
      />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4" data-testid="skills-summary">
        <Stat testId="skills-total" label="Skills in job description" value={all.total} note={`${all.requiredTotal} required, ${all.total - all.requiredTotal} preferred`} />
        <Stat testId="skills-matched" label="Matched" value={all.matched} note={`${all.matchedPct}% of all skills`} accent={STATUS_COLOR.matched} />
        <Stat testId="skills-partial" label="Partially matched" value={all.partial} accent={STATUS_COLOR.partial} />
        <Stat testId="skills-missing" label="Missing" value={all.missing} accent={STATUS_COLOR.missing} />
      </div>
      {filter !== "all" && <p className="muted" data-testid="skills-filter-note">Showing {shown.total} {filter} skills of {all.total}: {shown.matched} matched, {shown.partial} partial, {shown.missing} missing.</p>}

      {skills.length === 0 ? (
        <Card><p className="muted">No {filter} skills were found in this job description.</p></Card>
      ) : (
        <>
          <Card title="Coverage by category" hint="Number of skills in each area">
            <div style={{ height: Math.max(180, byCategory.length * 44 + 50) }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={byCategory} layout="vertical" margin={{ left: 12, right: 12 }}>
                  <CartesianGrid stroke="#1A2447" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis type="category" dataKey="category" width={110} tick={{ fill: "#CBD5E1", fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip {...CHART_TOOLTIP} />
                  <Legend wrapperStyle={{ fontSize: 12, color: "#94A3B8" }} />
                  {STATUSES.map((st) => <Bar key={st} dataKey={st} name={STATUS_LABEL[st]} stackId="a" fill={STATUS_COLOR[st]} barSize={18} />)}
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <div className="grid gap-5 lg:grid-cols-3">
            {STATUSES.map((st) => {
              const list = skills.filter((s) => s.status === st);
              return (
                <section key={st} className="card card-pad">
                  <header className="mb-4 flex items-center justify-between">
                    <h2 className="flex items-center gap-2 text-base font-semibold text-white" style={{ color: STATUS_COLOR[st] }}>
                      <StatusIcon status={st} size={18} /> {STATUS_LABEL[st]}
                    </h2>
                    <span data-testid={`col-count-${st}`} className="rounded-full bg-navy-700 px-2.5 py-0.5 text-xs font-semibold text-slate-300">{list.length}</span>
                  </header>
                  {list.length === 0 ? <p className="muted">Nothing here.</p> : (
                    <ul className="space-y-3">
                      {list.map((s) => (
                        <li key={s.name} className="rounded-xl border border-navy-700 bg-navy-900/50 p-3">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="text-sm font-semibold text-white">{s.name}</span>
                            <div className="flex items-center gap-1.5">
                              <Badge tone={s.importance === "required" ? "violet" : "neutral"}>{s.importance}</Badge>
                              {s.score_gain > 0 && <span className="text-xs font-semibold text-slate-400">+{s.score_gain} pts</span>}
                            </div>
                          </div>
                          {s.status === "partial" && s.related_found.length > 0 && (
                            <p className="mt-1.5 text-xs text-slate-400">Related on your resume: {s.related_found.join(", ")}</p>
                          )}
                          {s.status === "matched" && !s.demonstrated && <p className="mt-1.5 text-xs text-warn">Only listed in skills. Show it in a project or role.</p>}
                          {s.evidence && st !== "missing" && <p className="mt-1.5 border-l-2 border-navy-600 pl-2.5 text-xs italic leading-relaxed text-slate-500">{s.evidence}</p>}
                          {st === "missing" && <p className="mt-1.5 text-xs text-slate-500">{s.category}</p>}
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}

export function SkillsPage() {
  return <ResultGate>{(r) => <Content r={r} />}</ResultGate>;
}
