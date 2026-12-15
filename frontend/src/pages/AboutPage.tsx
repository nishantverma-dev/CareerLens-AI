import { Cpu, FileCheck2, FileSearch, FlaskConical, Gauge, LayoutDashboard, ListChecks, ShieldCheck, Sparkles } from "lucide-react";
import { useAnalysis } from "../context/AnalysisContext";
import { Badge, Card, PageHeader } from "../components/ui";
import { cn } from "../lib/utils";

const PIPELINE = [
  { icon: FileSearch, title: "1. Upload and validate", body: "The PDF is checked for type, size (5 MB), page count (10), encryption and extractable text. PyMuPDF reads it in memory. Nothing is stored." },
  { icon: ListChecks, title: "2. Parse", body: "Resume sections, bullet points, dates and contact details are detected. The job description is split into required and preferred requirements, and about 95 known skills are found in both texts." },
  { icon: Cpu, title: "3. Analyse", body: "Demo mode uses the built-in rule-based engine. Gemini mode sends the texts to Google Gemini, which returns structured JSON for skills, suggestions, rewrites, questions and a roadmap." },
  { icon: ShieldCheck, title: "4. Ground and validate", body: "Every AI claim is checked against your resume. Matched skills need a verbatim quote, rewrites cannot add numbers or tools, and invented skills or links are discarded." },
  { icon: Gauge, title: "5. Score", body: "One deterministic formula, shared by both modes, turns the validated skills and resume signals into a 0 to 100 match score with a five-part breakdown." },
  { icon: LayoutDashboard, title: "6. Report", body: "Results feed the dashboard, skill analysis, ATS report, resume fixes, interview prep and the learning roadmap, all from the same validated data." },
];

const WEIGHTS = [
  { name: "Skills", weight: 50, how: "Weighted share of the job's skills found in your resume. Required = 1.0, preferred = 0.5, soft skills count half. Partial matches earn half credit." },
  { name: "ATS keywords", weight: 20, how: "Importance-weighted share of job keywords (skills and frequent terms) that appear in your resume." },
  { name: "Experience", weight: 15, how: "Estimated years from dated roles compared with the years the posting asks for. Projects add a small bonus, and entry-level postings are scored kindly." },
  { name: "Education", weight: 5, how: "Whether a degree is requested and whether your education section shows one." },
  { name: "Impact", weight: 10, how: "Share of bullets with measurable results plus share that start with strong action verbs." },
];

const TECH = [
  { group: "Frontend", items: ["React 18", "TypeScript", "Vite", "Tailwind CSS", "Recharts", "Lucide icons", "React Router"] },
  { group: "Backend", items: ["Python 3.12", "FastAPI", "Pydantic v2", "Uvicorn", "httpx"] },
  { group: "Document processing", items: ["PyMuPDF"] },
  { group: "AI", items: ["Google Gemini API (REST, server side)", "Grounding validators", "Rule-based fallback engine"] },
  { group: "Quality and delivery", items: ["pytest", "Vitest and Testing Library", "Vercel (frontend)", "Render (backend)"] },
];

export function AboutPage() {
  const { health, apiOnline } = useAnalysis();
  const live = apiOnline ? health?.mode : null;

  const modes = [
    { id: "demo", icon: FlaskConical, title: "Demo mode", tone: "warn", engine: "Built-in rule-based engine", key: "Not needed", gen: "Skills, ATS, suggestions, rewrites, questions and roadmap from templates and your own resume text", where: "Runs entirely on the backend, no external calls" },
    { id: "gemini", icon: Sparkles, title: "Gemini live", tone: "ok", engine: "Google Gemini plus validators", key: "GEMINI_API_KEY on the server", gen: "Tailored summary, suggestions, rewrites, interview questions and roadmap steps, validated against your resume", where: "Backend calls Gemini. The key never reaches the browser" },
  ] as const;

  return (
    <div className="space-y-5">
      <PageHeader title="About CareerLens AI" subtitle="How an uploaded resume becomes a score, a skill gap report and a plan, and why you can trust what it says." />

      <section aria-labelledby="modes-h">
        <h2 id="modes-h" className="mb-3 text-lg font-bold text-white">Demo mode and Gemini live</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {modes.map((m) => {
            const active = live === m.id;
            const Icon = m.icon;
            return (
              <div key={m.id} className={cn("card card-pad border-l-4", m.tone === "ok" ? "border-l-ok" : "border-l-warn")}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="flex items-center gap-2 text-base font-semibold text-white"><Icon size={18} className={m.tone === "ok" ? "text-ok" : "text-warn"} /> {m.title}</h3>
                  {active && <Badge tone={m.tone}>Active now</Badge>}
                </div>
                <dl className="mt-3 space-y-2 text-sm">
                  {[["Engine", m.engine], ["API key", m.key], ["Generates", m.gen], ["Runs", m.where]].map(([k, v]) => (
                    <div key={k} className="flex gap-3"><dt className="w-20 shrink-0 font-semibold text-slate-300">{k}</dt><dd className="text-slate-400">{v}</dd></div>
                  ))}
                </dl>
              </div>
            );
          })}
        </div>
        <p className="muted mt-3">Every report is labelled with the engine that produced it. If a Gemini request fails, the report is produced by the built-in engine and says so.</p>
      </section>

      <section aria-labelledby="pipe-h">
        <h2 id="pipe-h" className="mb-3 text-lg font-bold text-white">The AI pipeline</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {PIPELINE.map(({ icon: Icon, title, body }) => (
            <article key={title} className="card card-pad">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-violet/15 text-brand-violet"><Icon size={18} /></span>
              <h3 className="mt-3 text-sm font-semibold text-white">{title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{body}</p>
            </article>
          ))}
        </div>
      </section>

      <section aria-labelledby="score-h">
        <Card title="Scoring methodology" hint="overall = 50% skills + 20% keywords + 15% experience + 5% education + 10% impact">
          <h2 id="score-h" className="sr-only">Scoring methodology</h2>
          <ul className="space-y-4">
            {WEIGHTS.map((w) => (
              <li key={w.name}>
                <div className="mb-1.5 flex items-center justify-between text-sm"><span className="font-semibold text-white">{w.name}</span><span className="font-semibold text-slate-300">{w.weight}%</span></div>
                <div className="h-2 overflow-hidden rounded-full bg-navy-700"><div className="h-full rounded-full bg-gradient-to-r from-brand-violet to-brand-blue" style={{ width: `${w.weight * 2}%` }} /></div>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{w.how}</p>
              </li>
            ))}
          </ul>
          <div className="mt-6 grid gap-4 border-t border-navy-700 pt-5 md:grid-cols-3">
            <div><h3 className="text-sm font-semibold text-white">Score bands</h3><p className="mt-1.5 text-xs leading-relaxed text-slate-400">80 and above: Strong match. 65 to 79: Good match. 45 to 64: Moderate match. Below 45: Needs work.</p></div>
            <div><h3 className="text-sm font-semibold text-white">Points per gap</h3><p className="mt-1.5 text-xs leading-relaxed text-slate-400">Each missing or partial skill shows the overall points you would gain by closing it. This ranks the dashboard chart and the roadmap.</p></div>
            <div><h3 className="text-sm font-semibold text-white">Roadmap durations</h3><p className="mt-1.5 text-xs leading-relaxed text-slate-400">Choose weekly study availability on the roadmap. The estimated learning hours stay fixed while the schedule adjusts to your selected hours per week.</p></div>
          </div>
        </Card>
      </section>

      <section aria-labelledby="tech-h">
        <h2 id="tech-h" className="mb-3 text-lg font-bold text-white">Technologies</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {TECH.map((t) => (
            <div key={t.group} className="card card-pad">
              <h3 className="text-sm font-semibold text-white">{t.group}</h3>
              <div className="mt-3 flex flex-wrap gap-2">{t.items.map((i) => <Badge key={i}>{i}</Badge>)}</div>
            </div>
          ))}
        </div>
      </section>

      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Honest by design">
          <p className="flex gap-2.5 text-sm leading-relaxed text-slate-400"><FileCheck2 size={16} className="mt-0.5 shrink-0 text-ok" />Rewrites reuse only facts already in your resume. Missing numbers appear as [brackets] for you to fill in truthfully. Roadmap links come from a fixed list of official documentation.</p>
        </Card>
        <Card title="Privacy and limits">
          <p className="text-sm leading-relaxed text-slate-400">Resumes are processed in memory and not stored. Results and history stay in your browser. Scanned PDFs cannot be read, and scores are guidance rather than a prediction of any company's ATS.</p>
        </Card>
      </div>
    </div>
  );
}
