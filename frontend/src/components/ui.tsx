import { AlertTriangle, Check, CheckCircle2, CircleDashed, Copy, Info, X, XCircle } from "lucide-react";
import { useState, type ReactNode } from "react";
import { cn, copyText, STATUS_LABEL } from "../lib/utils";
import type { Priority, Status } from "../types";

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-bold text-white sm:text-3xl">{title}</h1>
        {subtitle && <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-slate-400">{subtitle}</p>}
      </div>
      {actions && <div className="no-print flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export function Card({ title, hint, children, className, action }: { title?: string; hint?: string; children: ReactNode; className?: string; action?: ReactNode }) {
  return (
    <section className={cn("card card-pad", className)}>
      {(title || action) && (
        <header className="mb-4 flex items-start justify-between gap-3">
          <div>
            {title && <h2 className="text-base font-semibold text-white">{title}</h2>}
            {hint && <p className="mt-0.5 text-xs text-slate-400">{hint}</p>}
          </div>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function Stat({ label, value, note, accent, testId }: { label: string; value: ReactNode; note?: string; accent?: string; testId?: string }) {
  return (
    <div className="card card-pad" data-testid={testId}>
      <p className="text-xs font-medium text-slate-400">{label}</p>
      <p className="mt-2 font-display text-3xl font-bold text-white" style={accent ? { color: accent } : undefined}>{value}</p>
      {note && <p className="mt-1 text-xs text-slate-500">{note}</p>}
    </div>
  );
}

const STATUS_STYLE: Record<Status, string> = {
  matched: "border-ok/30 bg-ok/10 text-ok",
  partial: "border-warn/30 bg-warn/10 text-warn",
  missing: "border-bad/30 bg-bad/10 text-bad",
};

export function StatusIcon({ status, size = 14 }: { status: Status; size?: number }) {
  if (status === "matched") return <CheckCircle2 size={size} />;
  if (status === "partial") return <CircleDashed size={size} />;
  return <XCircle size={size} />;
}

export function SkillChip({ name, status, title, suffix }: { name: string; status: Status; title?: string; suffix?: string }) {
  return (
    <span className={cn("chip", STATUS_STYLE[status])} title={title ?? STATUS_LABEL[status]}>
      <StatusIcon status={status} size={12} />
      {name}
      {suffix && <span className="opacity-70">{suffix}</span>}
    </span>
  );
}

const PRIORITY_STYLE: Record<Priority, string> = {
  high: "border-bad/30 bg-bad/10 text-bad",
  medium: "border-warn/30 bg-warn/10 text-warn",
  low: "border-brand-blue/30 bg-brand-blue/10 text-blue-300",
};

export function PriorityBadge({ priority }: { priority: Priority }) {
  return <span className={cn("chip capitalize", PRIORITY_STYLE[priority])}>{priority} priority</span>;
}

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "violet" | "ok" | "warn" }) {
  const tones = {
    neutral: "border-navy-600 bg-navy-700/60 text-slate-300",
    violet: "border-brand-violet/40 bg-brand-violet/15 text-violet-200",
    ok: "border-ok/30 bg-ok/10 text-ok",
    warn: "border-warn/30 bg-warn/10 text-warn",
  };
  return <span className={cn("chip", tones[tone])}>{children}</span>;
}

export function ProgressBar({ value, color = "#7C5CFF", label }: { value: number; color?: string; label?: string }) {
  const pct = Math.max(0, Math.min(100, value));
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-navy-700" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <div className="h-full rounded-full transition-[width] duration-700" style={{ width: `${pct}%`, background: color }} />
    </div>
  );
}

export function CopyButton({ text, label = "Copy" }: { text: string; label?: string }) {
  const [done, setDone] = useState(false);
  return (
    <button
      type="button"
      className="btn-ghost !px-3 !py-1.5 text-xs"
      onClick={async () => {
        if (await copyText(text)) {
          setDone(true);
          setTimeout(() => setDone(false), 1600);
        }
      }}
    >
      {done ? <Check size={14} className="text-ok" /> : <Copy size={14} />}
      {done ? "Copied" : label}
    </button>
  );
}

export function Banner({ tone, children, onClose }: { tone: "error" | "warn" | "info"; children: ReactNode; onClose?: () => void }) {
  const styles = {
    error: "border-bad/30 bg-bad/10 text-rose-200",
    warn: "border-warn/30 bg-warn/10 text-amber-100",
    info: "border-brand-blue/30 bg-brand-blue/10 text-blue-100",
  };
  const Icon = tone === "info" ? Info : AlertTriangle;
  return (
    <div role={tone === "error" ? "alert" : "status"} className={cn("flex items-start gap-3 rounded-xl border px-4 py-3 text-sm", styles[tone])}>
      <Icon size={18} className="mt-0.5 shrink-0" />
      <div className="flex-1 leading-relaxed">{children}</div>
      {onClose && (
        <button type="button" onClick={onClose} aria-label="Dismiss" className="rounded-md p-0.5 opacity-70 hover:opacity-100">
          <X size={16} />
        </button>
      )}
    </div>
  );
}

export function Empty({ title, body, action }: { title: string; body: string; action?: ReactNode }) {
  return (
    <div className="card card-pad flex flex-col items-center py-14 text-center">
      <h2 className="text-lg font-semibold text-white">{title}</h2>
      <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-400">{body}</p>
      {action && <div className="mt-5 flex flex-wrap justify-center gap-2">{action}</div>}
    </div>
  );
}
