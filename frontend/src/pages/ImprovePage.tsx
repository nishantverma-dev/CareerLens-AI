import { ArrowDown, Lightbulb, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { ResultGate } from "../components/ResultGate";
import { Badge, Banner, Card, CopyButton, PageHeader, PriorityBadge } from "../components/ui";
import type { AnalysisResult, Priority } from "../types";

function Rewrite({ original, improved, reason, needsMetric }: { original: string; improved: string; reason: string; needsMetric: boolean }) {
  const [text, setText] = useState(improved);
  const hasPlaceholder = /\[[^\]]+\]/.test(text);
  return (
    <article className="rounded-2xl border border-navy-700 bg-navy-900/50 p-4">
      <p className="text-xs font-semibold text-slate-500">Original</p>
      <p className="mt-1 text-sm leading-relaxed text-slate-400 line-through decoration-slate-600">{original}</p>
      <div className="my-3 flex items-center gap-2 text-brand-violet"><ArrowDown size={14} /><span className="text-xs font-semibold">Suggested</span></div>
      <label className="sr-only" htmlFor={`rw-${original.slice(0, 20)}`}>Edit suggested bullet</label>
      <textarea id={`rw-${original.slice(0, 20)}`} className="input min-h-[5rem] resize-y text-sm leading-relaxed text-white" value={text} onChange={(e) => setText(e.target.value)} />
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <p className="max-w-xl text-xs leading-relaxed text-slate-400">{reason}</p>
        <div className="flex items-center gap-2">
          {(needsMetric || hasPlaceholder) && <Badge tone="warn">Fill in or remove the [bracket]</Badge>}
          <CopyButton text={text} />
        </div>
      </div>
    </article>
  );
}

function Content({ r }: { r: AnalysisResult }) {
  const groups: Priority[] = ["high", "medium", "low"];
  return (
    <div className="space-y-5">
      <PageHeader title="Resume improvements" subtitle="Specific changes ranked by impact, plus rewrites of your weakest bullets using only the facts already on your resume." />

      <Banner tone="info">
        <span className="flex items-start gap-2"><ShieldCheck size={16} className="mt-0.5 shrink-0" />
          <span>Rewrites never add numbers, tools or results you did not mention. Where a metric would help, you will see a [bracket]. Replace it with a true figure or delete it.</span>
        </span>
      </Banner>

      <Card title="Prioritised suggestions" hint={`${r.suggestions.length} recommendations`}>
        {r.suggestions.length === 0 ? <p className="muted">No suggestions. Your resume already fits this role well.</p> : (
          <div className="space-y-5">
            {groups.map((p) => {
              const list = r.suggestions.filter((s) => s.priority === p);
              if (!list.length) return null;
              return (
                <div key={p} className="space-y-3">
                  {list.map((s) => (
                    <article key={s.title} className="flex gap-3 rounded-xl border border-navy-700 bg-navy-900/50 p-4">
                      <Lightbulb size={18} className="mt-0.5 shrink-0 text-brand-violet" />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2"><h3 className="text-sm font-semibold text-white">{s.title}</h3><PriorityBadge priority={s.priority} /><Badge>{s.category}</Badge></div>
                        <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{s.detail}</p>
                      </div>
                    </article>
                  ))}
                </div>
              );
            })}
          </div>
        )}
      </Card>

      <Card title="Bullet point rewrites" hint="Edit the suggestion, then copy it into your resume">
        {r.rewrites.length === 0 ? (
          <p className="muted">No bullet points were detected. Use a bulleted list under Experience and Projects so they can be analysed.</p>
        ) : (
          <div className="space-y-4">{r.rewrites.map((w) => <Rewrite key={w.original} original={w.original} improved={w.improved} reason={w.reason} needsMetric={w.needs_metric} />)}</div>
        )}
      </Card>
    </div>
  );
}

export function ImprovePage() {
  return <ResultGate>{(r) => <Content r={r} />}</ResultGate>;
}
