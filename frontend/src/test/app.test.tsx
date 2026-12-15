import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { ModeBanner } from "../components/ModeBanner";
import sampleJson from "../data/sampleReport.json";
import { AnalysisProvider } from "../context/AnalysisContext";
import { countSkills, normalizeSkillItems, rankOpportunities } from "../lib/skills";
import { normalizeRoadmap } from "../lib/roadmap";
import type { AnalysisResult } from "../types";

const sample = sampleJson as unknown as AnalysisResult;
const cssText = readFileSync("src/index.css", "utf8");

function mockFetch(opts: { mode?: "demo" | "gemini"; analyze?: AnalysisResult } = {}) {
  const calls: { url: string; init?: RequestInit }[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      calls.push({ url, init });
      const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { "Content-Type": "application/json" } });
      if (url.endsWith("/api/health")) return json({ status: "ok", mode: opts.mode ?? "demo", model: opts.mode === "gemini" ? "gemini-2.5-flash" : null, version: "1" });
      if (url.endsWith("/api/analyze")) return json(opts.analyze ?? sample);
      return json({ detail: "not found" }, 404);
    }),
  );
  return calls;
}

function renderApp(path: string, seed: AnalysisResult | null = sample) {
  if (seed) localStorage.setItem("careerlens.result.v1", JSON.stringify(seed));
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AnalysisProvider>
        <App />
      </AnalysisProvider>
    </MemoryRouter>,
  );
}

const tally = countSkills(sample.skills);

describe("skill counts are consistent everywhere", () => {
  it("backend counts equal counts derived from the skills list", () => {
    expect(sample.skill_counts.matched).toBe(tally.matched);
    expect(sample.skill_counts.partial).toBe(tally.partial);
    expect(sample.skill_counts.missing).toBe(tally.missing);
    expect(tally.matched + tally.partial + tally.missing).toBe(tally.total);
  });

  it("deduplicates skill aliases while preserving distinct platform and tool requirements", () => {
    const seed = sample.skills[0];
    const skills = normalizeSkillItems([
      { ...seed, name: "Postgres", importance: "preferred", status: "missing", evidence: null, related_found: [] },
      { ...seed, name: "PostgreSQL", importance: "required", status: "partial", evidence: "SQL queries", related_found: ["SQL"] },
      { ...seed, name: "Git", importance: "required", status: "matched", evidence: "Git workflow", demonstrated: true },
      { ...seed, name: "GitHub.com", importance: "required", status: "matched", evidence: "GitHub collaboration", demonstrated: true },
      { ...seed, name: "Data Structures and Algorithms", importance: "required", status: "matched", evidence: "Data Structures and Algorithms", demonstrated: true },
      { ...seed, name: "Data Structures & Algorithms", importance: "required", status: "missing", evidence: null, demonstrated: false },
      ...["NumPy", "Pandas", "TensorFlow", "PyTorch", "Docker", "AWS", "FastAPI", "Flask"].map((name) => ({ ...seed, name })),
    ]);
    expect(skills).toHaveLength(12);
    expect(skills.find((skill) => skill.name === "PostgreSQL")?.importance).toBe("required");
    expect(skills.find((skill) => skill.name === "Git")?.name).not.toBe(skills.find((skill) => skill.name === "GitHub")?.name);
    expect(skills.filter((skill) => skill.name === "Data Structures & Algorithms")).toHaveLength(1);
    expect(countSkills(skills).matched + countSkills(skills).partial + countSkills(skills).missing).toBe(skills.length);
    expect(normalizeSkillItems([{ ...seed, name: "Unverified Tool", status: "matched", evidence: null, demonstrated: false }])[0].status).toBe("missing");
  });

  it("dashboard cards and legend show the same numbers", () => {
    mockFetch();
    renderApp("/");
    expect(screen.getByTestId("stat-matched").textContent).toContain(`${tally.matched}/${tally.total}`);
    expect(within(screen.getByTestId("stat-partial")).getByText(String(tally.partial))).toBeTruthy();
    expect(within(screen.getByTestId("stat-missing")).getByText(String(tally.missing))).toBeTruthy();
    expect(screen.getByText(`Matched ${tally.matched}`)).toBeTruthy();
    expect(screen.getByText(`Partial ${tally.partial}`)).toBeTruthy();
    expect(screen.getByText(`Missing ${tally.missing}`)).toBeTruthy();
  });

  it("skills page summary matches the column counts", () => {
    mockFetch();
    renderApp("/skills");
    expect(screen.getByTestId("skills-matched").textContent).toContain(String(tally.matched));
    expect(screen.getByTestId("col-count-matched").textContent).toBe(String(tally.matched));
    expect(screen.getByTestId("col-count-partial").textContent).toBe(String(tally.partial));
    expect(screen.getByTestId("col-count-missing").textContent).toBe(String(tally.missing));
  });
});

describe("opportunity scoring consistency", () => {
  it("ranks gaps by score gain for the dashboard while retaining importance as a tie-breaker", () => {
    const gaps = sample.skills.filter((skill) => skill.status !== "matched").map((skill, index) => ({
      ...skill,
      score_gain: index + 1,
    }));
    const ranked = rankOpportunities(gaps);
    expect(ranked.map((skill) => skill.score_gain)).toEqual([...ranked.map((skill) => skill.score_gain)].sort((a, b) => b - a));
  });

  it("uses the same ranked gains on the report chart and keeps report sections printable", () => {
    const gaps = sample.skills.filter((skill) => skill.status !== "matched");
    const report = {
      ...sample,
      skills: sample.skills.map((skill) => ({
        ...skill,
        score_gain: skill.status === "matched" ? 0 : (gaps.length - gaps.indexOf(skill) + 0.25),
      })),
    };
    const expected = rankOpportunities(report.skills).map((skill) => `${skill.name}: ${skill.score_gain}`);
    mockFetch();
    localStorage.setItem("careerlens.history.v1", JSON.stringify([
      { id: "previous", created_at: sample.created_at, role: sample.target_role, score: sample.overall_score, matched: 1, total: 2, mode: "demo" },
    ]));
    const { container } = renderApp("/", report);
    expect(within(screen.getByTestId("opportunity-order")).getAllByRole("listitem").map((item) => item.textContent)).toEqual(expected);
    expect(screen.getByText("Biggest opportunities")).toBeTruthy();
    expect(screen.getByText("Strengths")).toBeTruthy();
    expect(screen.getByText("Needs attention")).toBeTruthy();
    const history = [...container.querySelectorAll("section")].find((section) => section.textContent?.includes("Recent analyses"));
    expect(history?.className).toContain("no-print");
  });
});

describe("learning roadmap", () => {
  it("keeps total effort fixed while respecting the selected weekly availability", () => {
    const defaultPlan = normalizeRoadmap(sample.roadmap, 8);
    const lowerAvailability = normalizeRoadmap(sample.roadmap, 4);
    const items = lowerAvailability.phases.flatMap((phase) => phase.items);
    expect(lowerAvailability.total_hours).toBe(defaultPlan.total_hours);
    expect(lowerAvailability.total_weeks).toBeGreaterThan(defaultPlan.total_weeks);
    expect(items.every((item) => item.estimated_weeks === Math.ceil((item.estimated_hours ?? 0) / 4))).toBe(true);
    expect(items.reduce((total, item) => total + (item.estimated_hours ?? 0), 0)).toBe(lowerAvailability.total_hours);

    const source = sample.roadmap.phases[0];
    const allocations = [256, 200, 80];
    const activities = allocations.map((hours, index) => ({
      ...source.items[index],
      skill: `Allocated skill ${index + 1}`,
      estimated_weeks: 1,
      estimated_hours: hours,
    }));
    const reported = normalizeRoadmap({
      ...sample.roadmap,
      total_weeks: 37,
      total_hours: 536,
      hours_per_week: 16,
      phases: [{ ...source, weeks: 37, items: activities }],
    }, 16);
    expect(reported.total_hours).toBe(536);
    expect(reported.total_weeks).toBe(33.5);
    expect(reported.phases[0].weeks).toBe(33.5);
    expect(reported.phases[0].items.map((item) => item.estimated_weeks)).toEqual([16, 12.5, 5]);
    expect(reported.phases[0].items[0].week_end).toBe(reported.phases[0].items[1].week_start);
  });

  it("persists weekly availability and shares it with the dashboard summary", () => {
    localStorage.removeItem("careerlens.roadmap.hoursPerWeek.v1");
    mockFetch();
    const { unmount } = renderApp("/roadmap");
    fireEvent.change(screen.getByLabelText("Weekly study availability"), { target: { value: "4" } });
    const expected = normalizeRoadmap(sample.roadmap, 4);
    expect(screen.getByTestId("duration-total").textContent).toBe(`${expected.total_weeks} weeks`);
    unmount();
    mockFetch();
    renderApp("/", sample);
    expect(screen.getByTestId("stat-plan").textContent).toContain(`${expected.total_weeks} wk`);
    expect(screen.getByTestId("stat-plan").textContent).toContain(`${expected.total_hours} total hrs`);
    localStorage.removeItem("careerlens.roadmap.hoursPerWeek.v1");
  });

  it("reconciles stale totals and phases from the same unique skill schedule", () => {
    const staleRoadmap = {
      ...sample.roadmap,
      total_weeks: 20,
      phases: sample.roadmap.phases.map((phase, index) => ({
        ...phase,
        weeks: index === 0 ? 8 : index === 1 ? 12 : 0,
      })),
    };
    const normalized = normalizeRoadmap(staleRoadmap);
    const items = normalized.phases.flatMap((phase) => phase.items);
    expect(normalized.total_weeks).toBe(items.reduce((total, item) => total + item.estimated_weeks, 0));
    expect(normalized.total_hours).toBe(items.reduce((total, item) => total + (item.estimated_hours ?? 0), 0));
    expect(normalized.phases.map((phase) => phase.weeks)).toEqual(normalized.phases.map((phase) => phase.items.reduce((total, item) => total + item.estimated_weeks, 0)));
    expect(items.every((item, index) => index === 0 || items[index - 1].week_end === item.week_start)).toBe(true);

    mockFetch();
    renderApp("/", { ...sample, roadmap: staleRoadmap });
    expect(screen.getByTestId("stat-plan").textContent).toContain(`${normalized.total_weeks} wk`);
    expect(screen.getByTestId("stat-plan").textContent).toContain(`${normalized.total_hours} total hrs`);
  });

  it("shows an individual duration for every skill and a matching total", () => {
    mockFetch();
    renderApp("/roadmap");
    const items = sample.roadmap.phases.flatMap((p) => p.items);
    expect(items.length).toBeGreaterThan(0);
    let end = 0;
    for (const item of items) {
      const row = screen.getByTestId(`duration-row-${item.skill}`);
      const skill = sample.skills.find((entry) => entry.name === item.skill)!;
      end += item.estimated_weeks;
      expect(row.textContent).toContain(`${item.estimated_weeks} ${item.estimated_weeks === 1 ? "week" : "weeks"}`);
      expect(row.textContent).toContain(`+${skill.score_gain}`);
      expect(screen.getByTestId(`roadmap-item-${item.skill}`).textContent).toContain(item.estimated_weeks === 1 ? "1 week" : `${item.estimated_weeks} weeks`);
    }
    expect(screen.getByTestId("duration-total").textContent).toBe(`${end} weeks`);
    expect(end).toBe(sample.roadmap.total_weeks);
  });

  it("renders actionable skill objectives, exercises and criteria across the four phases", () => {
    const item = sample.roadmap.phases.flatMap((phase) => phase.items)[0];
    const plan = {
      ...sample.roadmap,
      phases: [
        { name: "Phase 1: Core fundamentals", focus: "Foundations.", weeks: item.estimated_weeks, items: [{ ...item, category: "Languages", estimated_hours: item.estimated_weeks * 8, objectives: ["Explain the concepts."], exercises: ["Test an example."], completion_criteria: ["Build and explain it."] }], actions: [] },
        { name: "Phase 2: Technical skill development", focus: "Practice.", weeks: 0, items: [], actions: ["Use the skill card."] },
        { name: "Phase 3: Practical implementation", focus: "Build.", weeks: 0, items: [], actions: ["Complete a small implementation."] },
        { name: "Phase 4: Portfolio and interview preparation", focus: "Prepare.", weeks: 0, items: [], actions: ["Explain your work truthfully."] },
      ],
    };
    mockFetch();
    renderApp("/roadmap", { ...sample, roadmap: plan });
    for (const phase of plan.phases) expect(screen.getByText(phase.name)).toBeTruthy();
    expect(screen.getByText("Explain the concepts.")).toBeTruthy();
    expect(screen.getByText("Test an example.")).toBeTruthy();
    expect(screen.getByText("Build and explain it.")).toBeTruthy();
    expect(screen.getAllByText(/~\d+ hours/).length).toBeGreaterThan(0);
    expect(screen.getByText("Complete a small implementation.")).toBeTruthy();
  });

  it("renders structured phase objectives, practical tasks, and measurable outcomes", () => {
    const phases = sample.roadmap.phases.map((phase, index) => ({
      ...phase,
      objectives: [`Objective ${index + 1}`],
      tasks: [`Practical task ${index + 1}`],
      outcomes: [`Measurable outcome ${index + 1}`],
    }));
    mockFetch();
    renderApp("/roadmap", { ...sample, roadmap: { ...sample.roadmap, phases } });
    for (let index = 1; index <= phases.length; index += 1) {
      expect(screen.getByText(`Objective ${index}`)).toBeTruthy();
      expect(screen.getByText(`Practical task ${index}`)).toBeTruthy();
      expect(screen.getByText(`Measurable outcome ${index}`)).toBeTruthy();
    }
  });

  it("shows the same repaired total in the detailed schedule", () => {
    const staleRoadmap = {
      ...sample.roadmap,
      total_weeks: 20,
      phases: sample.roadmap.phases.map((phase, index) => ({
        ...phase,
        weeks: index === 0 ? 8 : index === 1 ? 12 : 0,
      })),
    };
    const normalized = normalizeRoadmap(staleRoadmap);
    mockFetch();
    renderApp("/roadmap", { ...sample, roadmap: staleRoadmap });
    expect(screen.getByTestId("duration-total").textContent).toBe(`${normalized.total_weeks} weeks`);
    expect(screen.getByText(normalized.headline)).toBeTruthy();
  });
});

describe("about page", () => {
  it("explains the pipeline, scoring and technologies, and marks the active mode", async () => {
    mockFetch({ mode: "demo" });
    renderApp("/about", null);
    for (const heading of ["About CareerLens AI", "The AI pipeline", "Technologies", "Demo mode and Gemini live"]) {
      expect(screen.getAllByText(heading).length).toBeGreaterThan(0);
    }
    expect(screen.getAllByText("Scoring methodology").length).toBeGreaterThan(0);
    expect(screen.getByText(/50% skills \+ 20% keywords/)).toBeTruthy();
    expect(screen.getByText("FastAPI")).toBeTruthy();
    await waitFor(() => expect(screen.getByText("Active now")).toBeTruthy());
  });
});

describe("demo vs Gemini distinction", () => {
  it("labels reports by engine", () => {
    const { rerender } = render(<ModeBanner result={{ ...sample, id: "x", mode: "demo", warnings: [] }} />);
    expect(screen.getByText("Demo mode")).toBeTruthy();
    expect(screen.getByTestId("mode-banner").getAttribute("data-mode")).toBe("demo");
    rerender(<ModeBanner result={{ ...sample, id: "x", mode: "gemini", model: "gemini-2.5-flash", warnings: [] }} />);
    expect(screen.getByText("Gemini live")).toBeTruthy();
    expect(screen.getByTestId("mode-banner").textContent).toContain("gemini-2.5-flash");
    rerender(<ModeBanner result={{ ...sample, id: "x", mode: "demo", warnings: ["Gemini took too long. Showing the built-in analysis instead."] }} />);
    expect(screen.getByText("Demo engine (Gemini unavailable)")).toBeTruthy();
  });

  it("header badge identifies the latest report engine instead of configured availability", async () => {
    mockFetch({ mode: "gemini" });
    renderApp("/", {
      ...sample,
      id: "fallback-report",
      mode: "demo",
      warnings: ["Gemini returned malformed JSON. Showing the built-in analysis instead."],
    });
    await waitFor(() => expect(screen.getByTestId("mode-badge").getAttribute("data-mode")).toBe("demo"));
    expect(screen.getByTestId("mode-badge").textContent).toContain("Gemini fallback");
  });

  it("labels configured Gemini as configured when there is no report", async () => {
    mockFetch({ mode: "gemini" });
    renderApp("/", null);
    await waitFor(() => expect(screen.getByTestId("mode-badge").getAttribute("data-mode")).toBe("configured"));
    expect(screen.getAllByText("Gemini configured").length).toBeGreaterThan(0);
  });

  it("labels the latest Gemini-generated report", async () => {
    mockFetch({ mode: "gemini" });
    renderApp("/", { ...sample, id: "gemini-report", mode: "gemini", model: "gemini-3.5-flash-lite" });
    await waitFor(() => expect(screen.getByTestId("mode-badge").getAttribute("data-mode")).toBe("gemini"));
    expect(screen.getByTestId("mode-badge").textContent).toContain("gemini-3.5-flash-lite");
  });
});

describe("upload and analysis flow", () => {
  it("rejects non-PDF files before upload", () => {
    mockFetch();
    const { container } = renderApp("/analyze", null);
    const input = container.querySelector<HTMLInputElement>('input[type="file"]')!;
    fireEvent.change(input, { target: { files: [new File(["hello"], "notes.txt", { type: "text/plain" })] } });
    expect(screen.getByText(/Only PDF files are supported/)).toBeTruthy();
  });

  it("uploads the PDF with the job description and shows the report", async () => {
    const calls = mockFetch({ analyze: { ...sample, id: "fresh-1" } });
    const { container } = renderApp("/analyze", null);
    const pdf = new File(["%PDF-1.4 test"], "resume.pdf", { type: "application/pdf" });
    fireEvent.change(container.querySelector<HTMLInputElement>('input[type="file"]')!, { target: { files: [pdf] } });
    fireEvent.change(screen.getByLabelText("Job description"), { target: { value: "Junior engineer. Python, FastAPI, React and SQL required. ".repeat(3) } });
    fireEvent.click(screen.getByRole("button", { name: /Analyse resume/ }));

    await waitFor(() => expect(screen.getByText(/match report/)).toBeTruthy());
    const post = calls.find((c) => c.url.endsWith("/api/analyze"))!;
    expect(post.init?.method).toBe("POST");
    const form = post.init!.body as FormData;
    expect((form.get("resume") as File).name).toBe("resume.pdf");
    expect(String(form.get("job_description"))).toContain("FastAPI");
  });

  it("asks for a resume and a job description before submitting", () => {
    mockFetch();
    renderApp("/analyze", null);
    fireEvent.click(screen.getByRole("button", { name: /Analyse resume/ }));
    expect(screen.getByText("Upload your resume as a PDF first.")).toBeTruthy();
  });
});

describe("resume improvements and interview prep", () => {
  it("lists every suggestion and an editable rewrite for each weak bullet", () => {
    mockFetch();
    renderApp("/improve");
    for (const s of sample.suggestions) expect(screen.getAllByText(s.title).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("textbox").length).toBe(sample.rewrites.length);
  });

  it("shows interview questions and filters by category", () => {
    mockFetch();
    renderApp("/interview");
    for (const q of sample.interview_questions) expect(screen.getByText(q.question)).toBeTruthy();
    fireEvent.click(screen.getByRole("tab", { name: "Skill gaps" }));
    const gaps = sample.interview_questions.filter((q) => q.category === "gap");
    expect(gaps.length).toBeGreaterThan(0);
    for (const q of gaps) expect(screen.getByText(q.question)).toBeTruthy();
    const technical = sample.interview_questions.find((q) => q.category === "technical")!;
    expect(screen.queryByText(technical.question)).toBeNull();
  });
});

describe("print layout", () => {
  it("has print rules that hide navigation, sticky header and buttons", () => {
    expect(cssText).toContain("@media print");
    const printBlock = cssText.slice(cssText.indexOf("@media print"));
    for (const hidden of ["aside", "nav", "header.app-header", ".no-print", "button", ".btn-ghost"]) expect(printBlock).toContain(hidden);
    expect(printBlock).toContain("position: static");
    expect(printBlock).toContain("break-inside: avoid");
    expect(printBlock).toContain(".roadmap-skill-card");
    expect(printBlock).toContain(".roadmap-duration-table thead { display: table-header-group; }");
    expect(printBlock).toContain(".roadmap-duration-table tr { break-inside: avoid; page-break-inside: avoid; }");
    expect(printBlock).toContain(".roadmap-steps { display: none !important; }");
    expect(printBlock).toContain(".roadmap-phase-actions { display: none !important; }");
    expect(printBlock).toContain(".card, article {");
    expect(printBlock).toContain("break-inside: auto;");
    expect(cssText).toMatch(/@page\s*\{\s*size: A4/);
    expect(cssText).toContain('counter(page) " of " counter(pages)');
    expect(printBlock).toContain("background: #fff");
    expect(printBlock).toContain("print-color-adjust: exact");
  });

  it("marks the sidebar, header and print brand for print", () => {
    mockFetch();
    const { container } = renderApp("/");
    expect(container.querySelector("aside")!.className).toContain("print:hidden");
    expect(container.querySelector("header.app-header")).not.toBeNull();
    expect(container.querySelector('[data-testid="print-brand"]')!.className).toContain("print:block");
  });
});
