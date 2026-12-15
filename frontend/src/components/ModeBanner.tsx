import { FlaskConical, Sparkles } from "lucide-react";
import { cn } from "../lib/utils";
import type { AnalysisResult } from "../types";

/** States unambiguously which engine produced the report on screen (and in print). */
export function ModeBanner({ result, compact = false }: { result: AnalysisResult; compact?: boolean }) {
  const gemini = result.mode === "gemini";
  const fellBack = !gemini && result.warnings.some((w) => w.includes("built-in analysis instead"));
  const bundled = result.id === "sample-report";

  const title = gemini ? "Gemini live" : fellBack ? "Demo engine (Gemini unavailable)" : bundled ? "Demo mode: bundled sample" : "Demo mode";
  const detail = gemini
    ? `This report was written by Google Gemini (${result.model ?? "model"}) and every claim was checked against your resume text.`
    : fellBack
      ? "The AI request failed, so the built-in rule-based engine produced this report instead."
      : bundled
        ? "Offline sample report bundled with the app. Start the backend to analyse your own resume."
        : "Rule-based analysis running locally. No AI model and no API key were used. Add GEMINI_API_KEY to the backend to enable Gemini.";

  const Icon = gemini ? Sparkles : FlaskConical;
  return (
    <div
      data-testid="mode-banner"
      data-mode={result.mode}
      className={cn(
        "flex items-start gap-3 rounded-xl border text-sm",
        compact ? "px-3.5 py-2.5" : "px-4 py-3.5",
        gemini ? "border-ok/40 bg-ok/10 text-emerald-100" : "border-warn/40 bg-warn/10 text-amber-100",
      )}
    >
      <span className={cn("mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg", gemini ? "bg-ok/20 text-ok" : "bg-warn/20 text-warn")}>
        <Icon size={15} />
      </span>
      <div className="min-w-0">
        <p className="font-semibold text-white">{title}</p>
        <p className={cn("leading-relaxed", compact ? "text-xs" : "text-sm", gemini ? "text-emerald-100/80" : "text-amber-100/80")}>{detail}</p>
      </div>
    </div>
  );
}
