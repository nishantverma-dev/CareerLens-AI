import { FileText, FlaskConical, ShieldCheck, Sparkles, Trash2, UploadCloud, X } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Banner, Card, PageHeader } from "../components/ui";
import { useAnalysis } from "../context/AnalysisContext";
import { getSample, getSampleResumeFile } from "../lib/api";
import { cn } from "../lib/utils";

const MAX_MB = 5;

export function AnalyzePage() {
  const { runAnalysis, loading, error, dismissError, health, loadSample } = useAnalysis();
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [jd, setJd] = useState("");
  const [useAi, setUseAi] = useState(true);
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [loadingSample, setLoadingSample] = useState(false);

  const aiAvailable = health?.mode === "gemini";

  function pickFile(f: File | undefined | null) {
    setLocalError(null);
    if (!f) return;
    if (!f.name.toLowerCase().endsWith(".pdf") && f.type !== "application/pdf") {
      setLocalError("Only PDF files are supported. Export your resume as a PDF and try again.");
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setLocalError(`That file is larger than ${MAX_MB} MB. Please upload a smaller PDF.`);
      return;
    }
    if (f.size === 0) {
      setLocalError("That file is empty.");
      return;
    }
    setFile(f);
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    pickFile(e.dataTransfer.files?.[0]);
  }

  async function useSample() {
    setLocalError(null);
    setLoadingSample(true);
    try {
      const [sample, pdf] = await Promise.all([getSample(), getSampleResumeFile()]);
      setJd(sample.job_description);
      setFile(pdf);
    } catch {
      setLocalError("The backend is not reachable, so the sample files could not be loaded. Use 'Open sample report' to explore the app offline.");
    } finally {
      setLoadingSample(false);
    }
  }

  async function submit() {
    setLocalError(null);
    if (!file) return setLocalError("Upload your resume as a PDF first.");
    if (jd.trim().length < 50) return setLocalError("Paste a job description of at least 50 characters.");
    const ok = await runAnalysis(file, jd.trim(), useAi && aiAvailable);
    if (ok) navigate("/");
  }

  const shownError = localError ?? error;

  return (
    <div>
      <PageHeader title="New analysis" subtitle="Upload your resume and paste the job description you are targeting. Your PDF is read in memory and never stored." />
      {shownError && (
        <div className="mb-5"><Banner tone="error" onClose={() => { setLocalError(null); dismissError(); }}>{shownError}</Banner></div>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Your resume" hint={`PDF only, up to ${MAX_MB} MB, text-based (not a scan)`}>
          <div
            role="button"
            tabIndex={0}
            aria-label="Upload resume PDF"
            onClick={() => inputRef.current?.click()}
            onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && inputRef.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            className={cn(
              "flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-4 py-10 text-center transition",
              dragging ? "border-brand-violet bg-brand-violet/10" : "border-navy-600 bg-navy-900/50 hover:border-navy-500",
            )}
          >
            <input ref={inputRef} type="file" accept="application/pdf,.pdf" className="sr-only" onChange={(e) => { pickFile(e.target.files?.[0]); e.target.value = ""; }} />
            {file ? (
              <div className="flex w-full max-w-sm items-center gap-3 rounded-xl border border-navy-600 bg-navy-800 p-3 text-left" onClick={(e) => e.stopPropagation()}>
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-brand-violet/15 text-brand-violet"><FileText size={20} /></span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold text-white">{file.name}</p>
                  <p className="text-xs text-slate-400">{(file.size / 1024).toFixed(0)} KB</p>
                </div>
                <button type="button" aria-label="Remove file" className="rounded-lg p-2 text-slate-400 hover:bg-navy-700 hover:text-white" onClick={() => setFile(null)}><X size={16} /></button>
              </div>
            ) : (
              <>
                <UploadCloud size={34} className="text-brand-violet" />
                <p className="mt-3 text-sm font-semibold text-white">Drop your PDF here or click to browse</p>
                <p className="mt-1 text-xs text-slate-500">Export from Word or Google Docs for best results</p>
              </>
            )}
          </div>
          <div className="mt-4 flex items-start gap-2.5 rounded-xl bg-navy-900/60 p-3 text-xs leading-relaxed text-slate-400">
            <ShieldCheck size={16} className="mt-0.5 shrink-0 text-ok" />
            Your resume text is used only to produce this report. Keys for the AI service stay on the server and are never sent to your browser.
          </div>
        </Card>

        <Card
          title="Job description"
          hint="Paste the full posting including requirements"
          action={jd && <button type="button" className="flex items-center gap-1 text-xs font-semibold text-slate-400 hover:text-white" onClick={() => setJd("")}><Trash2 size={13} /> Clear</button>}
        >
          <label htmlFor="jd" className="sr-only">Job description</label>
          <textarea id="jd" className="input min-h-[17rem] resize-y leading-relaxed" placeholder="Paste the job description here..." value={jd} maxLength={20000} onChange={(e) => setJd(e.target.value)} />
          <p className="mt-2 text-right text-xs text-slate-500">{jd.length.toLocaleString()} / 20,000</p>
        </Card>
      </div>

      <div className="card card-pad mt-5 flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-col gap-3">
          <label className={cn("flex items-start gap-3 text-sm", !aiAvailable && "opacity-70")}>
            <input type="checkbox" className="mt-1 h-4 w-4 accent-violet-500" checked={useAi && aiAvailable} disabled={!aiAvailable} onChange={(e) => setUseAi(e.target.checked)} />
            <span>
              <span className="flex items-center gap-1.5 font-semibold text-white"><Sparkles size={14} className="text-brand-violet" /> Use Gemini AI</span>
              <span className="muted block">
                {aiAvailable ? `Enhanced analysis with ${health?.model}. Falls back to the built-in engine if it fails.` : "Demo mode is active: the built-in engine runs locally. Add GEMINI_API_KEY on the backend to enable AI."}
              </span>
            </span>
          </label>
        </div>
        <div className="flex flex-wrap gap-3">
          <button type="button" className="btn-ghost" onClick={useSample} disabled={loadingSample || loading}>
            <FlaskConical size={16} /> {loadingSample ? "Loading..." : "Use sample data"}
          </button>
          <button type="button" className="btn-ghost" onClick={() => void loadSample().then(() => navigate("/"))} disabled={loading}>
            Open sample report
          </button>
          <button type="button" className="btn-primary" onClick={() => void submit()} disabled={loading}>
            <Sparkles size={16} /> Analyse resume
          </button>
        </div>
      </div>
    </div>
  );
}
