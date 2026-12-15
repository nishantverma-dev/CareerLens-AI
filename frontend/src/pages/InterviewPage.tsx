import { ChevronDown, CircleCheck, Circle } from "lucide-react";
import { useEffect, useState } from "react";
import { ResultGate } from "../components/ResultGate";
import { Badge, Card, CopyButton, PageHeader, ProgressBar } from "../components/ui";
import { cn } from "../lib/utils";
import type { AnalysisResult, InterviewQuestion } from "../types";

const KEY = "careerlens.practiced.v1";
type Cat = "all" | InterviewQuestion["category"];
const CATS: { id: Cat; label: string }[] = [
  { id: "all", label: "All" },
  { id: "technical", label: "Technical" },
  { id: "project", label: "Projects" },
  { id: "gap", label: "Skill gaps" },
  { id: "behavioral", label: "Behavioural" },
];
const DIFF_TONE = { easy: "ok", medium: "warn", hard: "violet" } as const;

function loadPracticed(): string[] {
  try { return JSON.parse(localStorage.getItem(KEY) ?? "[]") as string[]; } catch { return []; }
}

function Content({ r }: { r: AnalysisResult }) {
  const [cat, setCat] = useState<Cat>("all");
  const [open, setOpen] = useState<string | null>(null);
  const [practiced, setPracticed] = useState<string[]>(loadPracticed);

  useEffect(() => {
    try { localStorage.setItem(KEY, JSON.stringify(practiced)); } catch { /* ignore */ }
  }, [practiced]);

  const list = r.interview_questions.filter((q) => cat === "all" || q.category === cat);
  const done = r.interview_questions.filter((q) => practiced.includes(q.question)).length;
  const total = r.interview_questions.length;
  const toggle = (q: string) => setPracticed((p) => (p.includes(q) ? p.filter((x) => x !== q) : [...p, q]));

  return (
    <div className="space-y-5">
      <PageHeader title="Interview preparation" subtitle={`Questions tailored to your resume and the ${r.target_role} role. Practise out loud, then mark each one as done.`} />

      <Card>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="sm:w-1/2">
            <div className="mb-2 flex justify-between text-sm"><span className="font-semibold text-white">Practice progress</span><span className="text-slate-400">{done} of {total}</span></div>
            <ProgressBar value={total ? (done / total) * 100 : 0} label="Practice progress" />
          </div>
          <div className="flex flex-wrap gap-2" role="tablist" aria-label="Question type">
            {CATS.map((c) => (
              <button key={c.id} type="button" role="tab" aria-selected={cat === c.id} onClick={() => setCat(c.id)}
                className={cn("rounded-full border px-3 py-1.5 text-xs font-semibold transition", cat === c.id ? "border-brand-violet bg-brand-violet/20 text-white" : "border-navy-600 text-slate-400 hover:text-white")}>
                {c.label}
              </button>
            ))}
          </div>
        </div>
      </Card>

      <div className="space-y-3">
        {list.length === 0 && <Card><p className="muted">No questions in this category for this analysis.</p></Card>}
        {list.map((q) => {
          const isOpen = open === q.question;
          const isDone = practiced.includes(q.question);
          return (
            <article key={q.question} className="card overflow-hidden">
              <div className="flex items-start gap-3 p-4 sm:p-5">
                <button type="button" onClick={() => toggle(q.question)} aria-pressed={isDone} aria-label={isDone ? "Mark as not practised" : "Mark as practised"} className={cn("mt-0.5 shrink-0 transition", isDone ? "text-ok" : "text-navy-500 hover:text-slate-300")}>
                  {isDone ? <CircleCheck size={22} /> : <Circle size={22} />}
                </button>
                <button type="button" className="min-w-0 flex-1 text-left" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : q.question)}>
                  <p className={cn("text-sm font-semibold leading-relaxed sm:text-base", isDone ? "text-slate-400" : "text-white")}>{q.question}</p>
                  <div className="mt-2 flex flex-wrap gap-2">
                    <Badge tone={DIFF_TONE[q.difficulty]}>{q.difficulty}</Badge>
                    <Badge>{q.category === "gap" ? "skill gap" : q.category}</Badge>
                    {q.skill && <Badge tone="violet">{q.skill}</Badge>}
                  </div>
                </button>
                <button type="button" aria-label={isOpen ? "Collapse" : "Expand"} onClick={() => setOpen(isOpen ? null : q.question)} className="rounded-lg p-1.5 text-slate-400 hover:bg-navy-700">
                  <ChevronDown size={18} className={cn("transition-transform", isOpen && "rotate-180")} />
                </button>
              </div>
              {isOpen && (
                <div className="space-y-3 border-t border-navy-700 bg-navy-900/50 p-4 text-sm leading-relaxed sm:px-5">
                  {q.why_asked && <p><span className="font-semibold text-slate-200">Why they ask: </span><span className="text-slate-400">{q.why_asked}</span></p>}
                  {q.answer_hint && <p><span className="font-semibold text-slate-200">How to answer: </span><span className="text-slate-400">{q.answer_hint}</span></p>}
                  <CopyButton text={q.question} label="Copy question" />
                </div>
              )}
            </article>
          );
        })}
      </div>
    </div>
  );
}

export function InterviewPage() {
  return <ResultGate>{(r) => <Content r={r} />}</ResultGate>;
}
