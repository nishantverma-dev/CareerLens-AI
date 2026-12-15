import { ArrowUpRight, Clock, Hammer } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { countSkills } from "../lib/skills";
import { getWeeklyAvailability, normalizeRoadmap, saveWeeklyAvailability, WEEKLY_AVAILABILITY_OPTIONS } from "../lib/roadmap";
import { ResultGate } from "../components/ResultGate";
import { Badge, Card, PageHeader, PriorityBadge, ProgressBar } from "../components/ui";
import { CHART_TOOLTIP, cn } from "../lib/utils";
import type { AnalysisResult } from "../types";

const KEY = "careerlens.roadmap.v1";
function load(): string[] {
  try { return JSON.parse(localStorage.getItem(KEY) ?? "[]") as string[]; } catch { return []; }
}

const PRIORITY_COLOR = { high: "#FB7185", medium: "#FBBF24", low: "#60A5FA" } as const;

function formatWeeks(value: number): string {
  return Number.isInteger(value) ? String(value) : String(Number(value.toFixed(2)));
}

function formatSchedule(start: number, end: number, duration: number): string {
  if (Number.isInteger(duration)) {
    const lastWeek = end - 1;
    return duration === 1 ? `Week ${formatWeeks(start)}` : `Weeks ${formatWeeks(start)}-${formatWeeks(lastWeek)}`;
  }
  return `Weeks ${formatWeeks(start)}-${formatWeeks(end)}`;
}

function Content({ r }: { r: AnalysisResult }) {
  const [done, setDone] = useState<string[]>(load);
  const [availableHours, setAvailableHours] = useState(() => getWeeklyAvailability(r.roadmap.hours_per_week));
  useEffect(() => {
    try { localStorage.setItem(KEY, JSON.stringify(done)); } catch { /* ignore */ }
  }, [done]);

  const roadmap = useMemo(() => normalizeRoadmap(r.roadmap, availableHours), [r.roadmap, availableHours]);
  const hpw = roadmap.hours_per_week;
  const rows = roadmap.phases.flatMap((phase) => phase.items.map((item) => ({
    skill: item.skill,
    priority: item.priority,
    weeks: item.estimated_weeks,
    start: item.week_start ?? 1,
    end: item.week_end ?? item.estimated_weeks,
    hours: item.estimated_hours ?? item.estimated_weeks * hpw,
    gain: item.score_gain,
    phase: phase.name,
  })));
  const totalWeeks = roadmap.total_weeks;
  const gapCount = countSkills(r.skills).gaps;
  const windows = new Map(rows.map((x) => [x.skill, x]));

  const ids = roadmap.phases.flatMap((p) => p.items.flatMap((i) => i.steps.map((_, idx) => `${i.skill}:${idx}`)));
  const completed = ids.filter((id) => done.includes(id)).length;
  const toggle = (id: string) => setDone((d) => (d.includes(id) ? d.filter((x) => x !== id) : [...d, id]));

  return (
    <div className="space-y-5">
      <PageHeader title="Learning roadmap" subtitle="A personalised plan to close your skill gaps, ordered by how much each one improves your match." />

      <Card>
        <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
          <div>
            <label htmlFor="weekly-availability" className="label">Weekly study availability</label>
            <p className="text-xs text-slate-500">The plan will stay within this weekly limit.</p>
          </div>
          <select
            id="weekly-availability"
            className="input max-w-40"
            value={availableHours}
            onChange={(event) => {
              const hours = Number(event.target.value);
              setAvailableHours(hours);
              saveWeeklyAvailability(hours);
            }}
          >
            {WEEKLY_AVAILABILITY_OPTIONS.map((hours) => <option key={hours} value={hours}>{hours} hours per week</option>)}
          </select>
        </div>
        <p className="text-sm leading-relaxed text-slate-300">{roadmap.headline}</p>
        {ids.length > 0 && (
          <div className="mt-4">
            <div className="mb-2 flex justify-between text-xs text-slate-400"><span>Steps completed</span><span className="font-semibold text-slate-200">{completed} of {ids.length}</span></div>
            <ProgressBar value={(completed / ids.length) * 100} label="Roadmap progress" />
          </div>
        )}
      </Card>

      {rows.length > 0 && (
        <Card title="Learning time by skill" hint={`${rows.length} skills, studied one after another at about ${hpw} hours per week`} action={<Badge tone="violet"><Clock size={12} /> {totalWeeks} weeks total</Badge>}>
          <div className="grid gap-6 lg:grid-cols-5">
            <div className="print-keep-together lg:col-span-2" style={{ height: Math.max(180, rows.length * 34 + 30) }} aria-label="Weeks per skill chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 16 }}>
                  <CartesianGrid stroke="#1A2447" horizontal={false} />
                  <XAxis type="number" allowDecimals unit=" wk" tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis type="category" dataKey="skill" width={96} tick={{ fill: "#CBD5E1", fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip {...CHART_TOOLTIP} formatter={(v: number) => [`${v} weeks`, "Duration"]} />
                  <Bar dataKey="weeks" radius={[0, 6, 6, 0]} barSize={16}>
                    {rows.map((x) => <Cell key={x.skill} fill={PRIORITY_COLOR[x.priority]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="overflow-x-auto lg:col-span-3">
              <table className="roadmap-duration-table w-full min-w-[460px] text-left text-sm" data-testid="duration-table">
                <thead>
                  <tr className="border-b border-navy-700 text-xs text-slate-400">
                    <th className="pb-2 font-medium">Skill</th><th className="pb-2 font-medium">Priority</th><th className="pb-2 text-right font-medium">Duration</th><th className="pb-2 text-right font-medium">Schedule</th><th className="pb-2 text-right font-medium">Hours</th><th className="pb-2 text-right font-medium">Score gain</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-navy-800">
                  {rows.map((x) => (
                    <tr key={x.skill} data-testid={`duration-row-${x.skill}`}>
                      <td className="py-2 font-medium text-slate-200">{x.skill}</td>
                      <td className="py-2 capitalize text-slate-400">{x.priority}</td>
                      <td className="py-2 text-right font-semibold text-white">{formatWeeks(x.weeks)} {x.weeks === 1 ? "week" : "weeks"}</td>
                      <td className="py-2 text-right text-slate-400">{formatSchedule(x.start, x.end, x.weeks)}</td>
                      <td className="py-2 text-right text-slate-400">~{x.hours}</td>
                      <td className="py-2 text-right text-slate-400">+{x.gain}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="border-t border-navy-600 text-sm font-semibold text-white">
                    <td className="pt-2.5" colSpan={2}>Total</td><td className="pt-2.5 text-right" data-testid="duration-total">{formatWeeks(totalWeeks)} weeks</td><td className="pt-2.5 text-right text-slate-400">Weeks 1-{formatWeeks(totalWeeks + 1)}</td><td className="pt-2.5 text-right text-slate-400">~{roadmap.total_hours ?? totalWeeks * hpw}</td><td className="pt-2.5 text-right text-slate-400">+{Math.round(rows.reduce((a, x) => a + x.gain, 0) * 10) / 10}</td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
          {gapCount > rows.length && <p className="muted mt-4">The roadmap covers the {rows.length} highest-impact gaps out of {gapCount} total (missing plus partial).</p>}
        </Card>
      )}

      {roadmap.phases.length === 0 && <Card><p className="muted">No skill gaps were found, so there is nothing to learn for this role. Spend the time on interview practice.</p></Card>}

      <ol className="relative space-y-8 border-l border-navy-600 pl-5 sm:pl-8">
        {roadmap.phases.map((phase) => (
          <li key={phase.name} className="relative">
            <span className="absolute -left-[27px] top-1 h-3.5 w-3.5 rounded-full border-2 border-brand-violet bg-navy-900 sm:-left-[41px]" aria-hidden="true" />
            <div className="mb-3 flex flex-wrap items-center gap-3">
              <h2 className="text-lg font-bold text-white">{phase.name}</h2>
              <Badge><Clock size={12} /> {phase.weeks ? `${formatWeeks(phase.weeks)} weeks in this phase` : "Activities included in skill estimates"}</Badge>
            </div>
            <p className="mb-4 text-sm text-slate-400">{phase.focus}</p>
            {[
              { heading: "Objectives", entries: phase.objectives },
              { heading: "Practical tasks", entries: phase.tasks },
              { heading: "Completion criteria", entries: phase.outcomes },
            ].map(({ heading, entries }) => entries?.length ? (
              <section key={heading} className="mb-4">
                <h3 className="text-sm font-semibold text-slate-200">{heading}</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-relaxed text-slate-300">
                  {entries.map((entry) => <li key={entry}>{entry}</li>)}
                </ul>
              </section>
            ) : null)}
            {phase.actions && phase.actions.length > 0 && (
              <ul className="roadmap-phase-actions mb-4 list-disc space-y-1 pl-5 text-sm text-slate-300">
                {phase.actions.map((action) => <li key={action}>{action}</li>)}
              </ul>
            )}
            <div className="space-y-4">
              {phase.items.map((item) => (
                <article key={item.skill} className="card card-pad roadmap-skill-card" data-testid={`roadmap-item-${item.skill}`}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-base font-semibold text-white">{item.skill}</h3>
                    <div className="flex flex-wrap items-center gap-2">
                      <PriorityBadge priority={item.priority} />
                      <Badge tone="violet"><Clock size={12} /> {formatWeeks(item.estimated_weeks)} {item.estimated_weeks === 1 ? "week" : "weeks"}</Badge>
                      <Badge>~{item.estimated_hours ?? item.estimated_weeks * hpw} hours</Badge>
                      {windows.get(item.skill) && <Badge>{formatSchedule(windows.get(item.skill)!.start, windows.get(item.skill)!.end, item.estimated_weeks)}</Badge>}
                    </div>
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-slate-400">{item.why}</p>
                  {item.objectives && item.objectives.length > 0 && (
                    <section className="mt-4">
                      <h4 className="text-sm font-semibold text-slate-200">Learning objectives</h4>
                      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-relaxed text-slate-300">
                        {item.objectives.map((objective) => <li key={objective}>{objective}</li>)}
                      </ul>
                    </section>
                  )}
                  <ul className="roadmap-steps mt-4 space-y-2">
                    {item.steps.map((step, idx) => {
                      const id = `${item.skill}:${idx}`;
                      const checked = done.includes(id);
                      return (
                        <li key={id}>
                          <label className="flex cursor-pointer items-start gap-3 text-sm">
                            <input type="checkbox" className="mt-1 h-4 w-4 accent-violet-500" checked={checked} onChange={() => toggle(id)} />
                            <span className={cn("leading-relaxed", checked ? "text-slate-500 line-through" : "text-slate-300")}>{step}</span>
                          </label>
                        </li>
                      );
                    })}
                  </ul>
                  {item.exercises && item.exercises.length > 0 && (
                    <section className="mt-4">
                      <h4 className="text-sm font-semibold text-slate-200">Practical exercises</h4>
                      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-relaxed text-slate-300">
                        {item.exercises.map((exercise) => <li key={exercise}>{exercise}</li>)}
                      </ul>
                    </section>
                  )}
                  {item.project_idea && (
                    <div className="mt-4 flex gap-2.5 rounded-xl bg-navy-900/60 p-3 text-sm leading-relaxed text-slate-300">
                      <Hammer size={16} className="mt-0.5 shrink-0 text-brand-violet" />
                      <span><span className="font-semibold text-white">Proof project: </span>{item.project_idea}</span>
                    </div>
                  )}
                  {item.completion_criteria && item.completion_criteria.length > 0 && (
                    <section className="mt-4">
                      <h4 className="text-sm font-semibold text-slate-200">Completion criteria</h4>
                      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-relaxed text-slate-300">
                        {item.completion_criteria.map((criterion) => <li key={criterion}>{criterion}</li>)}
                      </ul>
                    </section>
                  )}
                  {item.resources.length > 0 && (
                    <div className="mt-4 flex flex-wrap gap-2">
                      {item.resources.map((res) =>
                        res.url ? (
                          <a key={res.title} href={res.url} target="_blank" rel="noopener noreferrer" className="chip border-brand-blue/30 bg-brand-blue/10 text-blue-200 hover:bg-brand-blue/20">
                            {res.title} <ArrowUpRight size={12} />
                          </a>
                        ) : (
                          <span key={res.title} className="chip border-navy-600 text-slate-300">{res.title}</span>
                        ),
                      )}
                    </div>
                  )}
                </article>
              ))}
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function RoadmapPage() {
  return <ResultGate>{(r) => <Content r={r} />}</ResultGate>;
}
