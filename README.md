# CareerLens AI: Intelligent Resume and Job Matching Platform

CareerLens AI compares a PDF resume with a job description and produces a match score, skill gap analysis, ATS keyword report, honest resume rewrites, interview questions and a personalised learning roadmap. It runs fully offline in demo mode and switches to Google Gemini when an API key is provided.

## Features

1. Upload a resume as a PDF (validated for type, size, page count, encryption and extractable text)
2. Paste a job description
3. Match score from 0 to 100 with a five-part breakdown (skills, keywords, experience, education, impact)
4. Matched, partial and missing skills, ranked by weighted score gains capped at the report's remaining score headroom
5. ATS keyword analysis, formatting checks and section checks
6. Prioritised resume improvement suggestions
7. Bullet point rewrites that never invent experience
8. Technical, project, skill-gap and behavioural interview questions with answer hints
9. Four-phase learning roadmap with objectives, exercises, free learning resources, proof projects and completion criteria
10. Analytics dashboard (radar, donut, bar and trend charts)
11. Demo mode and bundled sample data, so everything works without an API key
12. Clear Demo mode vs Gemini live labelling (header badge, sidebar panel and a banner on every report)
13. Per-skill durations and estimated hours, with a week-by-week schedule and an eight-hour study week
14. A4 print-ready dashboard that hides navigation, controls and recent-analysis history
15. An About page explaining the pipeline, scoring method and technologies

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, TypeScript, Tailwind CSS, Recharts, Lucide icons |
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| PDF parsing | PyMuPDF |
| AI | Google Gemini REST API (server side only) |
| Tests | pytest (26 backend tests), Vitest + Testing Library (14 frontend tests) |

## Project structure

```
careerlens-ai/
  backend/
    app/
      main.py            API routes, CORS, rate limiting, error handling
      pdf_utils.py       PDF validation and text extraction
      resume_parser.py   Sections, bullets, skills, dates
      job_parser.py      Role, required vs preferred skills, keywords
      skills_db.py       Skills taxonomy (about 95 skills)
      scoring.py         Deterministic score formula
      ats.py             ATS keyword and format analysis
      content.py         Suggestions, rewrites, questions, roadmap (rule based)
      engine.py          Local analysis engine (demo mode)
      gemini_service.py  Gemini call plus grounding validation
      schemas.py         Pydantic response models
    sample_data/         Sample resume (PDF and text) and job description
    tests/
    requirements.txt
    .env.example
  frontend/
    src/
      pages/             Dashboard, Analyze, Skills, ATS, Improve, Interview, Roadmap, About
      components/        Layout, ScoreRing, UI kit, loading overlay
      context/           Analysis state (persisted in localStorage)
      lib/               API client, helpers, shared skill counting
      test/              Vitest tests (counts, roadmap, modes, upload flow, print rules)
      data/              Bundled offline sample report
    .env.example
    vercel.json
  render.yaml
  start.sh
```

## Run locally on macOS

Prerequisites: Python 3.10 or newer and Node.js 18 or newer. With Homebrew:

```bash
brew install python@3.12 node
```

### Option A: one command

```bash
cd careerlens-ai
./start.sh
```

Open http://localhost:5173.

### Option B: two terminals

Terminal 1, backend:

```bash
cd careerlens-ai/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Terminal 2, frontend:

```bash
cd careerlens-ai/frontend
npm install
npm run dev
```

Open http://localhost:5173. In development Vite proxies `/api` to the backend, so no CORS setup is needed.

Gemini uses the `GEMINI_MODEL` and `GEMINI_TIMEOUT_SECONDS` settings in `backend/.env`. The `/api/health` response reports whether a key is configured separately from `gemini_connectivity`, which is `unknown` until a live Gemini request is attempted.

### Try it without an API key

Click **Open sample report** on the dashboard, or go to **New analysis**, click **Use sample data**, then **Analyse resume**. The sample resume PDF is also at `backend/sample_data/sample_resume.pdf`. The header badge shows "Demo mode" when no key is configured.

### Run the tests

```bash
# backend
cd backend && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest

# frontend
cd ../frontend
npm test
```

### Export the report as a PDF

Open the dashboard and click **Print / save PDF** (or press Cmd+P). Choose **Save as PDF**. The A4 layout hides navigation, controls and recent-analysis history, uses a high-contrast white background, preserves chart colours, and keeps report cards together where possible. If chart colours are not retained, enable **Background graphics** in the print dialog.

### Demo mode vs Gemini live

| | Demo mode | Gemini live |
|---|---|---|
| Badge | Amber, flask icon | Green, sparkle icon |
| Engine | Built-in rule-based engine | Google Gemini plus validators |
| API key | None | `GEMINI_API_KEY` on the server |

Every report carries a banner naming the engine that produced it. If Gemini fails, the report says it fell back to the built-in engine.

## Get a free Gemini API key

1. Open https://aistudio.google.com/apikey and sign in with a Google account.
2. Click **Create API key** and copy the key.
3. In `backend/`, copy `.env.example` to `.env` and set `GEMINI_API_KEY=` to your key.
4. Restart the backend. The header badge changes to "Gemini live".

If you see a "model not found" message, open Google AI Studio, pick a current Flash model and set `GEMINI_MODEL` accordingly. The free tier has rate limits. If one is hit, the app shows a clear message and falls back to the built-in engine.

The key is read only by the backend from environment variables. It is never sent to the browser, and `.env` is in `.gitignore`.

## How the AI stays honest

* The built-in engine and the Gemini path share one scoring formula, so scores are consistent and explainable.
* A skill counts as matched only if the resume contains it literally or Gemini supplies a verbatim quote that is verified against the resume text.
* Partial matches need related skills that really appear in the resume.
* Skills that are not in the job description are discarded.
* Rewritten bullets must come from the resume. Any rewrite that adds a number or a new tool is rejected. Missing metrics appear as `[brackets]` for you to fill in truthfully.
* Roadmap links come from a fixed list of official documentation. Model-supplied URLs are ignored.
* If Gemini fails for any reason, the built-in engine produces the report and the UI shows a notice.

## Score formula

```
overall = 50% skills + 20% ATS keywords + 15% experience + 5% education + 10% impact
```

Required skills weigh 1.0, preferred 0.5, soft skills half of that. Partial matches earn half credit.

## Deploy

### Backend on Render

1. Push the repository to GitHub.
2. In Render choose **New > Blueprint** and select the repo (it reads `render.yaml`), or create a Web Service manually with root directory `backend`, build command `pip install -r requirements.txt` and start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
3. Set `GEMINI_API_KEY` (optional) and `ALLOWED_ORIGINS` to your Vercel URL, for example `https://careerlens.vercel.app`. For Vercel preview URLs also set `ALLOWED_ORIGIN_REGEX`.
4. Note the service URL. The free plan sleeps when idle, so the first request can take about a minute.

### Frontend on Vercel

1. Import the repo in Vercel and set **Root Directory** to `frontend`. The framework preset is Vite.
2. Add the environment variable `VITE_API_URL` with your Render URL (no trailing slash).
3. Deploy. `vercel.json` already contains the single-page-app rewrite.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Mode (demo or gemini) and version |
| GET | `/api/sample` | Sample resume text and job description |
| GET | `/api/sample/resume.pdf` | Sample resume PDF |
| GET | `/api/demo` | Full analysis of the sample data |
| POST | `/api/analyze` | Multipart: `resume` (PDF), `job_description`, `use_ai` |
| POST | `/api/analyze-text` | JSON: `resume_text`, `job_description`, `use_ai` |

Interactive docs are at http://localhost:8000/docs.

## Privacy

Resumes are processed in memory and never written to disk or logged. Results and history are stored only in your browser's localStorage.

## Limitations

* Scanned or image-only PDFs have no extractable text and are rejected with guidance.
* The built-in skills taxonomy covers common software, data and cloud skills. Skills outside it are handled in Gemini mode.
* Scores are guidance, not a prediction of any real company's ATS.

## License

MIT
