import type { Roadmap } from "../types";

const AVAILABILITY_KEY = "careerlens.roadmap.hoursPerWeek.v1";
export const WEEKLY_AVAILABILITY_OPTIONS = [4, 6, 8, 10, 12, 16] as const;

export function getWeeklyAvailability(fallback = 8): number {
  try {
    const saved = Number(localStorage.getItem(AVAILABILITY_KEY));
    if (WEEKLY_AVAILABILITY_OPTIONS.includes(saved as typeof WEEKLY_AVAILABILITY_OPTIONS[number])) return saved;
  } catch { /* storage may be unavailable */ }
  return WEEKLY_AVAILABILITY_OPTIONS.includes(fallback as typeof WEEKLY_AVAILABILITY_OPTIONS[number]) ? fallback : 8;
}

export function saveWeeklyAvailability(hours: number): void {
  if (!WEEKLY_AVAILABILITY_OPTIONS.includes(hours as typeof WEEKLY_AVAILABILITY_OPTIONS[number])) return;
  try { localStorage.setItem(AVAILABILITY_KEY, String(hours)); } catch { /* storage may be unavailable */ }
}

/** Reconcile legacy saved reports from unique skill durations, then derive every displayed total. */
export function normalizeRoadmap(roadmap: Roadmap, weeklyAvailability = roadmap.hours_per_week): Roadmap {
  const baselineHoursPerWeek = Number.isFinite(roadmap.hours_per_week) && roadmap.hours_per_week > 0
    ? Math.floor(roadmap.hours_per_week)
    : 8;
  const hoursPerWeek = Number.isFinite(weeklyAvailability) && weeklyAvailability > 0
    ? Math.floor(weeklyAvailability)
    : 8;
  const planned = new Set<string>();
  let cursor = 1;
  let totalHours = 0;

  const phases = roadmap.phases.map((phase) => {
    const phaseStart = cursor;
    const items = phase.items.flatMap((item) => {
      const key = item.skill.trim().toLocaleLowerCase();
      if (!key || planned.has(key)) return [];
      planned.add(key);

      const requestedHours = Number.isFinite(item.estimated_hours) && (item.estimated_hours ?? 0) > 0
        ? Math.ceil(item.estimated_hours!)
        : Math.max(1, Math.floor(item.estimated_weeks)) * baselineHoursPerWeek;
      const weeks = Math.round((requestedHours / hoursPerWeek) * 10000) / 10000;
      const hours = requestedHours;
      const weekStart = cursor;
      cursor = Math.round((cursor + weeks) * 10000) / 10000;
      totalHours += hours;

      return [{
        ...item,
        estimated_weeks: weeks,
        estimated_hours: hours,
        week_start: weekStart,
        week_end: cursor,
      }];
    });
    const weeks = items.reduce((total, item) => total + item.estimated_weeks, 0);
    return {
      ...phase,
      items,
      weeks,
      week_start: items.length ? phaseStart : null,
      week_end: items.length ? cursor : null,
    };
  });

  const totalWeeks = Math.round((cursor - 1) * 10000) / 10000;
  return {
    ...roadmap,
    headline: totalWeeks
      ? `About ${totalWeeks} weeks at ${hoursPerWeek} hours per week. Practical projects and interview preparation are included in each skill plan.`
      : "No skill gaps detected. Focus on interview practice and polishing project write-ups.",
    total_weeks: totalWeeks,
    total_hours: totalHours,
    hours_per_week: hoursPerWeek,
    phases,
  };
}