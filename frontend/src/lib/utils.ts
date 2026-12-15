import type { Status } from "../types";

export const cn = (...parts: Array<string | false | null | undefined>) => parts.filter(Boolean).join(" ");

export const STATUS_COLOR: Record<Status, string> = {
  matched: "#34D399",
  partial: "#FBBF24",
  missing: "#FB7185",
};

export const STATUS_LABEL: Record<Status, string> = {
  matched: "Matched",
  partial: "Partial",
  missing: "Missing",
};

export function scoreColor(score: number): string {
  if (score >= 75) return "#34D399";
  if (score >= 50) return "#FBBF24";
  return "#FB7185";
}

export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const el = document.createElement("textarea");
    el.value = text;
    el.style.position = "fixed";
    el.style.opacity = "0";
    document.body.appendChild(el);
    el.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(el);
    return ok;
  }
}

export function formatDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

export const CHART_TOOLTIP = {
  contentStyle: { background: "#0D1330", border: "1px solid #26325F", borderRadius: 12, color: "#E2E8F0", fontSize: 12 },
  labelStyle: { color: "#94A3B8" },
  itemStyle: { color: "#E2E8F0" },
  cursor: { fill: "rgba(124,92,255,0.08)" },
};
