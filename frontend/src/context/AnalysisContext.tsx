import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { analyzeResume, ApiError, getDemo, getHealth, offlineSample } from "../lib/api";
import type { AnalysisResult, HealthInfo, HistoryEntry } from "../types";

const RESULT_KEY = "careerlens.result.v1";
const HISTORY_KEY = "careerlens.history.v1";

interface AnalysisState {
  result: AnalysisResult | null;
  loading: boolean;
  error: string | null;
  health: HealthInfo | null;
  apiOnline: boolean | null;
  history: HistoryEntry[];
  runAnalysis: (file: File, jobDescription: string, useAi: boolean) => Promise<boolean>;
  loadSample: () => Promise<void>;
  clearResult: () => void;
  clearHistory: () => void;
  dismissError: () => void;
}

const Ctx = createContext<AnalysisState | null>(null);

function readJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function writeJson(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage can be unavailable (private mode); the app still works */
  }
}

export function AnalysisProvider({ children }: { children: ReactNode }) {
  const [result, setResult] = useState<AnalysisResult | null>(() => readJson<AnalysisResult | null>(RESULT_KEY, null));
  const [history, setHistory] = useState<HistoryEntry[]>(() => readJson<HistoryEntry[]>(HISTORY_KEY, []));
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let cancelled = false;
    getHealth()
      .then((h) => {
        if (!cancelled) {
          setHealth(h);
          setApiOnline(true);
        }
      })
      .catch(() => {
        if (!cancelled) setApiOnline(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const store = useCallback((r: AnalysisResult) => {
    setResult(r);
    writeJson(RESULT_KEY, r);
    setHistory((prev) => {
      const entry: HistoryEntry = {
        id: r.id,
        created_at: r.created_at,
        role: r.target_role,
        score: r.overall_score,
        matched: r.skill_counts.matched,
        total: r.skill_counts.total,
        mode: r.mode,
      };
      const next = [entry, ...prev.filter((h) => h.id !== r.id)].slice(0, 10);
      writeJson(HISTORY_KEY, next);
      return next;
    });
  }, []);

  const runAnalysis = useCallback(
    async (file: File, jobDescription: string, useAi: boolean) => {
      setLoading(true);
      setError(null);
      try {
        store(await analyzeResume(file, jobDescription, useAi));
        return true;
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Something unexpected went wrong. Please try again.");
        return false;
      } finally {
        setLoading(false);
      }
    },
    [store],
  );

  const loadSample = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      store(await getDemo());
    } catch {
      // Backend not running: fall back to the bundled sample so the UI is still explorable.
      store(offlineSample());
    } finally {
      setLoading(false);
    }
  }, [store]);

  const clearResult = useCallback(() => {
    setResult(null);
    try {
      localStorage.removeItem(RESULT_KEY);
    } catch {
      /* ignore */
    }
  }, []);

  const clearHistory = useCallback(() => {
    setHistory([]);
    writeJson(HISTORY_KEY, []);
  }, []);

  const value = useMemo<AnalysisState>(
    () => ({ result, loading, error, health, apiOnline, history, runAnalysis, loadSample, clearResult, clearHistory, dismissError: () => setError(null) }),
    [result, loading, error, health, apiOnline, history, runAnalysis, loadSample, clearResult, clearHistory],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAnalysis(): AnalysisState {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useAnalysis must be used inside AnalysisProvider");
  return ctx;
}
