"""CareerLens AI - FastAPI application."""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from .config import SAMPLE_DIR, Settings, get_settings
from .engine import analyze_local
from .gemini_service import GeminiError, analyze_with_gemini, get_api_connectivity
from .pdf_utils import PDFValidationError, extract_pdf_text
from .schemas import AnalysisResult, HealthResponse, SampleResponse, TextAnalysisRequest

VERSION = "1.0.0"
logger = logging.getLogger("careerlens")
logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="CareerLens AI API",
    version=VERSION,
    description="Resume and job-description analysis. Runs in demo mode without an API key and uses Google Gemini when GEMINI_API_KEY is set.",
)

_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.allowed_origins,
    allow_origin_regex=_settings.allowed_origin_regex,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    max_age=600,
)

# --- very small in-memory rate limiter (per client IP) ----------------------
_hits: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.method == "POST" and request.url.path.startswith("/api/analyze"):
        limit = get_settings().rate_limit_per_minute
        forwarded = request.headers.get("x-forwarded-for", "")
        client = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
        now = time.monotonic()
        window = _hits[client]
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= limit:
            return JSONResponse({"detail": "Too many requests. Please wait a minute and try again.", "code": "rate_limited"}, status_code=429)
        window.append(now)
    return await call_next(request)


@app.exception_handler(PDFValidationError)
async def pdf_error_handler(_: Request, exc: PDFValidationError):
    return JSONResponse({"detail": exc.message, "code": exc.code}, status_code=exc.status_code)


@app.exception_handler(Exception)
async def unhandled_error_handler(_: Request, exc: Exception):
    logger.exception("Unhandled error: %s", type(exc).__name__)
    return JSONResponse({"detail": "Something went wrong while analysing the resume. Please try again.", "code": "server_error"}, status_code=500)


# --- helpers ---------------------------------------------------------------


def _validate_job_description(text: str) -> str:
    text = (text or "").strip()
    if len(text) < 50:
        raise HTTPException(status_code=422, detail="Please paste a longer job description (at least 50 characters).")
    if len(text) > 20000:
        raise HTTPException(status_code=422, detail="The job description is too long. Please keep it under 20,000 characters.")
    return text


def run_analysis(settings: Settings, resume_text: str, job_text: str, pages: int, use_ai: bool) -> AnalysisResult:
    """Use Gemini when configured and requested; otherwise (or on failure) use the local engine."""
    if use_ai and settings.ai_enabled:
        try:
            return analyze_with_gemini(settings, resume_text, job_text, pages=pages)
        except GeminiError as exc:
            logger.warning(
                "Gemini failed category=%s; falling back to local engine",
                getattr(exc, "category", "api_error"),
            )
            return analyze_local(resume_text, job_text, pages=pages, warnings=[f"{exc} Showing the built-in analysis instead."])
    warnings = []
    if use_ai and not settings.ai_enabled:
        warnings.append("Demo mode: no GEMINI_API_KEY is configured, so the built-in rule-based engine produced this analysis.")
    return analyze_local(resume_text, job_text, pages=pages, warnings=warnings)


def _read_sample(name: str) -> str:
    path = SAMPLE_DIR / name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Sample data is missing from the server.")
    return path.read_text(encoding="utf-8")


# --- routes ----------------------------------------------------------------


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    s = get_settings()
    return HealthResponse(
        status="ok",
        mode="gemini" if s.ai_enabled else "demo",
        model=s.gemini_model if s.ai_enabled else None,
        gemini_configured=s.ai_enabled,
        gemini_connectivity=get_api_connectivity(),
        version=VERSION,
    )


@app.get("/api/sample", response_model=SampleResponse)
def sample() -> SampleResponse:
    return SampleResponse(resume_text=_read_sample("sample_resume.txt"), job_description=_read_sample("sample_job_description.txt"),
                          resume_filename="sample_resume.pdf")


@app.get("/api/sample/resume.pdf")
def sample_pdf():
    path = SAMPLE_DIR / "sample_resume.pdf"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Sample PDF is missing from the server.")
    return FileResponse(path, media_type="application/pdf", filename="sample_resume.pdf")


@app.get("/api/demo", response_model=AnalysisResult)
def demo() -> AnalysisResult:
    """Always uses the local engine so the demo works for everyone, with or without an API key."""
    return analyze_local(_read_sample("sample_resume.txt"), _read_sample("sample_job_description.txt"), pages=1)


@app.post("/api/analyze", response_model=AnalysisResult)
async def analyze(resume: UploadFile = File(...), job_description: str = Form(...), use_ai: bool = Form(True)) -> AnalysisResult:
    settings = get_settings()
    job_text = _validate_job_description(job_description)
    data = await resume.read(settings.max_upload_bytes + 1)
    extracted = await run_in_threadpool(extract_pdf_text, data, resume.filename, settings.max_upload_bytes, settings.max_pdf_pages)
    return await run_in_threadpool(run_analysis, settings, extracted.text, job_text, extracted.pages, use_ai)


@app.post("/api/analyze-text", response_model=AnalysisResult)
async def analyze_text(payload: TextAnalysisRequest) -> AnalysisResult:
    settings = get_settings()
    job_text = _validate_job_description(payload.job_description)
    return await run_in_threadpool(run_analysis, settings, payload.resume_text, job_text, 1, payload.use_ai)
