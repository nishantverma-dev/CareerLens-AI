import { useEffect, useState } from "react";
import { scoreColor } from "../lib/utils";

interface Props {
  score: number;
  size?: number;
  stroke?: number;
  label?: string;
  sublabel?: string;
}

/** Circular score gauge. Animates from 0 once on mount (the one orchestrated motion on the dashboard). */
export function ScoreRing({ score, size = 200, stroke = 14, label, sublabel }: Props) {
  const [shown, setShown] = useState(0);
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const color = scoreColor(score);
  const gradId = `ring-${size}-${stroke}`;

  useEffect(() => {
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      setShown(score);
      return;
    }
    let raf = 0;
    const start = performance.now();
    const duration = 1100;
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      setShown(Math.round(score * (1 - Math.pow(1 - t, 3))));
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [score]);

  const offset = circumference * (1 - shown / 100);
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }} role="img" aria-label={`${label ?? "Score"}: ${score} out of 100`}>
      <svg width={size} height={size} className="-rotate-90">
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#7C5CFF" />
            <stop offset="1" stopColor={score >= 50 ? "#22D3EE" : "#FB7185"} />
          </linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="#1A2447" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={`url(#${gradId})`}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ filter: `drop-shadow(0 0 10px ${color}55)` }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="font-display font-bold leading-none text-white" style={{ fontSize: size * 0.28 }}>
          {shown}
        </span>
        {label && <span className="mt-1.5 text-xs font-semibold text-slate-300" style={{ fontSize: Math.max(11, size * 0.065) }}>{label}</span>}
        {sublabel && <span className="text-slate-500" style={{ fontSize: Math.max(10, size * 0.055) }}>{sublabel}</span>}
      </div>
    </div>
  );
}
