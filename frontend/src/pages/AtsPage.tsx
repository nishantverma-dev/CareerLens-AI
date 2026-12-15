import { Check, X } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ResultGate } from "../components/ResultGate";
import { ScoreRing } from "../components/ScoreRing";
import { Badge, Card, CopyButton, PageHeader, ProgressBar } from "../components/ui";
import { CHART_TOOLTIP, cn, scoreColor } from "../lib/utils";
import type { AnalysisResult } from "../types";

function Content({ r }: { r: AnalysisResult }) {
  const { ats } = r;
  const chart = ats.keywords.slice(0, 10).map((k) => ({ keyword: k.keyword, "Job description": k.jd_count, "Your resume": k.resume_count }));
  return (
    <div className="space-y-5">
      <PageHeader title="ATS keyword analysis" subtitle="Applicant tracking systems filter on exact keywords and standard sections. This shows how your resume lines up with the posting." />

      <div className="grid gap-5 lg:grid-cols-3">
        <Card title="ATS readiness" className="flex flex-col items-center text-center">
          <ScoreRing score={ats.score} size={170} stroke={13} label="ATS score" />
          <div className="mt-5 w-full text-left">
            <div className="mb-1.5 flex justify-between text-xs text-slate-400"><span>Keyword coverage</span><span className="font-semibold text-slate-200">{ats.keyword_coverage}%</span></div>
            <ProgressBar value={ats.keyword_coverage} color={scoreColor(ats.keyword_coverage)} label="Keyword coverage" />
          </div>
        </Card>
        <Card title="Keyword frequency" hint="Top job keywords: mentions in the posting versus your resume" className="lg:col-span-2">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chart} margin={{ left: -12, right: 8 }}>
                <CartesianGrid stroke="#1A2447" vertical={false} />
                <XAxis dataKey="keyword" tick={{ fill: "#94A3B8", fontSize: 11 }} interval={0} angle={-30} textAnchor="end" height={64} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip {...CHART_TOOLTIP} />
                <Legend wrapperStyle={{ fontSize: 12, color: "#94A3B8" }} />
                <Bar dataKey="Job description" fill="#3B82F6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Your resume" fill="#7C5CFF" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {ats.missing_keywords.length > 0 && (
        <Card title="Keywords to consider" hint="Add these only where they honestly describe your experience" action={<CopyButton text={ats.missing_keywords.join(", ")} label="Copy list" />}>
          <div className="flex flex-wrap gap-2">
            {ats.missing_keywords.map((k) => <span key={k} className="chip border-bad/30 bg-bad/10 text-bad">{k}</span>)}
          </div>
        </Card>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="All tracked keywords">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[420px] text-left text-sm">
              <thead>
                <tr className="border-b border-navy-700 text-xs text-slate-400">
                  <th className="pb-2 font-medium">Keyword</th><th className="pb-2 font-medium">Importance</th><th className="pb-2 text-right font-medium">Job</th><th className="pb-2 text-right font-medium">Resume</th><th className="pb-2 text-right font-medium">Found</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800">
                {ats.keywords.map((k) => (
                  <tr key={k.keyword}>
                    <td className="py-2 font-medium text-slate-200">{k.keyword}</td>
                    <td className="py-2"><Badge tone={k.importance === "high" ? "violet" : "neutral"}>{k.importance}</Badge></td>
                    <td className="py-2 text-right text-slate-400">{k.jd_count}</td>
                    <td className="py-2 text-right text-slate-400">{k.resume_count}</td>
                    <td className="py-2 text-right">{k.present ? <Check size={16} className="ml-auto text-ok" aria-label="Present" /> : <X size={16} className="ml-auto text-bad" aria-label="Missing" />}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <div className="space-y-5">
          <Card title="Formatting checks">
            <ul className="space-y-3">
              {ats.checks.map((c) => (
                <li key={c.label} className="flex gap-3">
                  <span className={cn("mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full", c.passed ? "bg-ok/15 text-ok" : "bg-bad/15 text-bad")}>
                    {c.passed ? <Check size={12} /> : <X size={12} />}
                  </span>
                  <div><p className="text-sm font-medium text-slate-200">{c.label}</p><p className="text-xs leading-relaxed text-slate-400">{c.detail}</p></div>
                </li>
              ))}
            </ul>
          </Card>
          <Card title="Sections">
            <ul className="grid grid-cols-2 gap-2">
              {ats.sections.map((s) => (
                <li key={s.name} title={s.tip} className={cn("flex items-center gap-2 rounded-lg border px-3 py-2 text-sm", s.present ? "border-ok/25 bg-ok/5 text-slate-200" : "border-navy-600 text-slate-500")}>
                  {s.present ? <Check size={14} className="text-ok" /> : <X size={14} />} {s.name}
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-slate-500">Hover a missing section for a tip.</p>
          </Card>
        </div>
      </div>
    </div>
  );
}

export function AtsPage() {
  return <ResultGate>{(r) => <Content r={r} />}</ResultGate>;
}
