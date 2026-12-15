import { ArrowRight, FileSearch, FlaskConical, Printer, ScanText, Sparkles, Target, TrendingUp } from "lucide-react";
import { Link } from "react-router-dom";
import { ModeBanner } from "../components/ModeBanner";
import { countSkills, rankOpportunities } from "../lib/skills";
import { getWeeklyAvailability, normalizeRoadmap } from "../lib/roadmap";
import { CartesianGrid, Cell, Line, LineChart, Pie, PieChart, PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Bar, BarChart } from "recharts";
import { ScoreRing } from "../components/ScoreRing";
import { Badge, Banner, Card, PageHeader, Stat } from "../components/ui";
import { useAnalysis } from "../context/AnalysisContext";
import { CHART_TOOLTIP, formatDate, scoreColor, STATUS_COLOR } from "../lib/utils";
import type { AnalysisResult } from "../types";

function Welcome() {
  const { loadSample, apiOnline } = useAnalysis();
  return (
    <div className="space-y-6">
      <section className="card relative overflow-hidden p-7 sm:p-10">
        <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-brand-violet/20 blur-3xl" aria-hidden="true" />
        <div className="relative max-w-2xl">
          <Badge tone="violet"><Sparkles size={12} /> AI resume and job matching</Badge>
          <h1 className="mt-4 text-3xl font-bold leading-tight text-white sm:text-4xl">See your resume the way a recruiter and an ATS see it.</h1>
          <p className="mt-4 text-base leading-relaxed text-slate-300">
            Upload a PDF, paste a job description, and get a match score, the skills you are missing, honest rewrite suggestions, interview questions and a plan to close the gaps.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to="/analyze" className="btn-primary"><FileSearch size={16} /> Analyse my resume <ArrowRight size={16} /></Link>
            <button type="button" className="btn-ghost" onClick={() => void loadSample()}><FlaskConical size={16} /> Open sample report</button>
          </div>
          {apiOnline === false && <p className="mt-4 text-xs text-slate-500">The backend is not running. The sample report still works offline.</p>}
        </div>
      </section>
      <div className="grid gap-4 md:grid-cols-3">
        {[
          { icon: Target, title: "Skill gap analysis", body: "Matched, partial and missing skills, ranked by how much each would raise your score." },
          { icon: ScanText, title: "ATS keyword check", body: "See which job keywords your resume already uses and which it lacks." },
          { icon: TrendingUp, title: "Plan to improve", body: "Rewrites that never invent experience, plus a week-by-week learning roadmap." },
        ].map(({ icon: Icon, title, body }) => (
          <div key={title} className="card card-pad">
            <Icon size={20} className="text-brand-violet" />
            <h2 className="mt-3 text-base font-semibold text-white">{title}</h2>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{body}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function Dashboard({ r }: { r: AnalysisResult }) {
  const { history, clearHistory } = useAnalysis();
  const b = r.score_breakdown;
  const c = countSkills(r.skills);
  const roadmap = normalizeRoadmap(r.roadmap, getWeeklyAvailability(r.roadmap.hours_per_week));
  const radar = [
    { metric: "Skills", value: b.skills },
    { metric: "Keywords", value: b.keywords },
    { metric: "Experience", value: b.experience },
    { metric: "Education", value: b.education },
    { metric: "Impact", value: b.impact },
  ];
  const donut = [
    { name: "Matched", value: c.matched, color: STATUS_COLOR.matched },
    { name: "Partial", value: c.partial, color: STATUS_COLOR.partial },
    { name: "Missing", value: c.missing, color: STATUS_COLOR.missing },
  ].filter((d) => d.value > 0);
  const rankedGaps = rankOpportunities(r.skills);
  const gaps = rankedGaps
    .map((s) => ({ name: s.name, gain: s.score_gain, status: s.status }));
  const trend = [...history].reverse().map((h, i) => ({ label: `#${i + 1}`, score: h.score, role: h.role }));

  return (
    <div className="space-y-5">
      <PageHeader
        title={r.candidate_name ? `${r.candidate_name}'s match report` : "Match report"}
        subtitle={`Target role: ${r.target_role}. Analysed ${formatDate(r.created_at)}.`}
        actions={
          <>
            <button type="button" className="btn-ghost" onClick={() => window.print()}><Printer size={16} /> Print / save PDF</button>
            <Link to="/analyze" className="btn-primary"><FileSearch size={16} /> New analysis</Link>
          </>
        }
      />
      <ModeBanner result={r} />
      {r.warnings.filter((w) => !w.startsWith("Demo mode:")).map((w) => <Banner key={w} tone="info">{w}</Banner>)}

      <div className="grid gap-5 lg:grid-cols-3">
        <section className="card card-pad lg:col-span-2">
          <div className="flex flex-col items-center gap-6 sm:flex-row sm:items-center">
            <ScoreRing score={r.overall_score} size={190} label={r.verdict} sublabel="out of 100" />
            <div className="min-w-0 flex-1 text-center sm:text-left">
              <div className="flex flex-wrap justify-center gap-2 sm:justify-start">
                <Badge tone={r.mode === "gemini" ? "ok" : "warn"}>{r.mode === "gemini" ? `Gemini live${r.model ? ` · ${r.model}` : ""}` : "Demo mode · built-in engine"}</Badge>
                <Badge>{r.resume_stats.words} words</Badge>
                <Badge>{r.resume_stats.bullets} bullets</Badge>
              </div>
              <p className="mt-4 text-sm leading-relaxed text-slate-300">{r.summary}</p>
              <div className="mt-4 flex flex-wrap justify-center gap-2 sm:justify-start">
                <Link to="/skills" className="btn-ghost !py-2 text-xs">View skills</Link>
                <Link to="/improve" className="btn-ghost !py-2 text-xs">Fix my resume</Link>
              </div>
            </div>
          </div>
        </section>

        <Card title="Score breakdown" hint="How each area contributes to the match">
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radar} outerRadius="72%">
                <PolarGrid stroke="#26325F" />
                <PolarAngleAxis dataKey="metric" tick={{ fill: "#94A3B8", fontSize: 12 }} />
                <Radar dataKey="value" stroke="#7C5CFF" fill="#7C5CFF" fillOpacity={0.35} />
                <Tooltip {...CHART_TOOLTIP} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="print-stat-grid grid grid-cols-2 gap-4 lg:grid-cols-5">
        <Stat testId="stat-matched" label="Matched skills" value={`${c.matched}/${c.total}`} note={`${c.requiredMatched} of ${c.requiredTotal} required`} accent={STATUS_COLOR.matched} />
        <Stat testId="stat-partial" label="Partially matched" value={c.partial} note="related skill shown" accent={STATUS_COLOR.partial} />
        <Stat testId="stat-missing" label="Missing skills" value={c.missing} note={`${c.gaps} gaps in total`} accent={STATUS_COLOR.missing} />
        <Stat testId="stat-ats" label="ATS readiness" value={r.ats.score} note={`${r.ats.keyword_coverage}% keyword coverage`} accent={scoreColor(r.ats.score)} />
        <Stat testId="stat-plan" label="Learning plan" value={roadmap.total_weeks ? `${roadmap.total_weeks} wk` : "None"} note={`${roadmap.total_hours ?? roadmap.total_weeks * roadmap.hours_per_week} total hrs, ${roadmap.hours_per_week} hrs per week`} />
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card title="Skill coverage" hint={`${c.total} skills from the job description`}>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={donut} dataKey="value" nameKey="name" innerRadius={52} outerRadius={80} paddingAngle={3} stroke="none">
                  {donut.map((d) => <Cell key={d.name} fill={d.color} />)}
                </Pie>
                <Tooltip {...CHART_TOOLTIP} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <ul className="mt-2 flex justify-center gap-4 text-xs text-slate-400">
            {donut.map((d) => (
              <li key={d.name} className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: d.color }} />{d.name} {d.value}</li>
            ))}
          </ul>
        </Card>
        <Card title="Biggest opportunities" hint={`Points gained by closing each gap. Top ${gaps.length} of ${c.gaps} gaps (missing + partial)`} className="lg:col-span-2">
          {gaps.length === 0 ? (
            <p className="muted">No gaps found. Your resume covers every skill in this job description.</p>
          ) : (
            <div className="opportunity-chart" style={{ height: Math.max(180, gaps.length * 34 + 20) }}>
              <ol className="sr-only" data-testid="opportunity-order">
                {rankedGaps.map((skill) => <li key={skill.name}>{skill.name}: {skill.score_gain}</li>)}
              </ol>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={gaps} layout="vertical" margin={{ left: 8, right: 16 }}>
                  <CartesianGrid stroke="#1A2447" horizontal={false} />
                  <XAxis type="number" tick={{ fill: "#94A3B8", fontSize: 11 }} unit=" pts" axisLine={false} tickLine={false} />
                  <YAxis type="category" dataKey="name" width={108} tick={{ fill: "#CBD5E1", fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip {...CHART_TOOLTIP} formatter={(v: number) => [`+${v} points`, "Potential gain"]} />
                  <Bar dataKey="gain" radius={[0, 6, 6, 0]} barSize={16}>
                    {gaps.map((g) => <Cell key={g.name} fill={STATUS_COLOR[g.status]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>

      <div className="closing-report-grid grid gap-5 md:grid-cols-2">
        <Card title="Strengths">
          <ul className="space-y-2.5">
            {r.strengths.map((s) => <li key={s} className="flex gap-2.5 text-sm leading-relaxed text-slate-300"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-ok" />{s}</li>)}
          </ul>
        </Card>
        <Card title="Needs attention">
          <ul className="space-y-2.5">
            {r.weaknesses.map((s) => <li key={s} className="flex gap-2.5 text-sm leading-relaxed text-slate-300"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-bad" />{s}</li>)}
          </ul>
        </Card>
      </div>

      {history.length > 0 && (
        <Card
          title="Recent analyses"
          hint="Stored only in this browser"
          className="no-print"
          action={<button type="button" className="text-xs font-semibold text-slate-400 hover:text-white" onClick={clearHistory}>Clear history</button>}
        >
          <div className="grid gap-5 lg:grid-cols-5">
            {trend.length > 1 && (
              <div className="h-44 lg:col-span-2">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trend} margin={{ left: -16, right: 8, top: 8 }}>
                    <CartesianGrid stroke="#1A2447" vertical={false} />
                    <XAxis dataKey="label" tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <Tooltip {...CHART_TOOLTIP} />
                    <Line type="monotone" dataKey="score" stroke="#7C5CFF" strokeWidth={2.5} dot={{ r: 3, fill: "#7C5CFF" }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
            <ul className={`divide-y divide-navy-700 ${trend.length > 1 ? "lg:col-span-3" : "lg:col-span-5"}`}>
              {history.slice(0, 5).map((h) => (
                <li key={h.id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                  <div className="min-w-0">
                    <p className="truncate font-medium text-slate-200">{h.role}</p>
                    <p className="text-xs text-slate-500">{formatDate(h.created_at)} · {h.matched}/{h.total} skills</p>
                  </div>
                  <span className="font-display text-lg font-bold" style={{ color: scoreColor(h.score) }}>{h.score}</span>
                </li>
              ))}
            </ul>
          </div>
        </Card>
      )}
    </div>
  );
}

export function DashboardPage() {
  const { result } = useAnalysis();
  return result ? <Dashboard r={result} /> : <Welcome />;
}
