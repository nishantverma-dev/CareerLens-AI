import { Check } from "lucide-react";
import { useEffect, useState } from "react";

const STEPS = [
  "Reading your resume",
  "Detecting skills and sections",
  "Comparing against the job description",
  "Scoring ATS keywords",
  "Writing suggestions and interview questions",
  "Building your learning roadmap",
];

export function LoadingOverlay() {
  const [step, setStep] = useState(0);
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    const a = setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 1700);
    const b = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => {
      clearInterval(a);
      clearInterval(b);
    };
  }, []);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/85 p-4 backdrop-blur-sm" role="alertdialog" aria-live="polite" aria-label="Analysing resume">
      <div className="card w-full max-w-md p-7">
        <div className="mx-auto mb-5 h-14 w-14 animate-spin rounded-full border-4 border-navy-700 border-t-brand-violet" aria-hidden="true" />
        <h2 className="text-center text-lg font-bold text-white">Analysing your resume</h2>
        <ul className="mt-5 space-y-2.5">
          {STEPS.map((label, i) => (
            <li key={label} className={`flex items-center gap-3 text-sm transition-opacity ${i > step ? "opacity-35" : "opacity-100"}`}>
              <span className={`flex h-5 w-5 items-center justify-center rounded-full border ${i < step ? "border-ok bg-ok/20 text-ok" : i === step ? "border-brand-violet text-brand-violet" : "border-navy-600"}`}>
                {i < step ? <Check size={12} /> : <span className={`h-1.5 w-1.5 rounded-full ${i === step ? "animate-pulseRing bg-brand-violet" : "bg-navy-600"}`} />}
              </span>
              <span className={i === step ? "font-semibold text-white" : "text-slate-400"}>{label}</span>
            </li>
          ))}
        </ul>
        {seconds >= 8 && <p className="mt-5 text-center text-xs text-slate-500">Still working. Free hosting can take up to a minute to wake up.</p>}
      </div>
    </div>
  );
}
