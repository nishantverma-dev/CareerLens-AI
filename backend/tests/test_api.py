import io
import json
from pathlib import Path

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.content import build_roadmap
from app.engine import analyze_local, classify_skills
from app.gemini_service import GeminiError, analyze_with_gemini, call_gemini, get_api_connectivity
from app.job_parser import parse_job
from app.main import app
from app.resume_parser import parse_resume
from app.schemas import Roadmap, RoadmapItem, RoadmapPhase, SkillItem
from app.scoring import finalize_skills, normalize_skill_items

SAMPLES = Path(__file__).resolve().parents[1] / "sample_data"
RESUME_TXT = (SAMPLES / "sample_resume.txt").read_text()
JD_TXT = (SAMPLES / "sample_job_description.txt").read_text()
RESUME_PDF = (SAMPLES / "sample_resume.pdf").read_bytes()

client = TestClient(app)


def post_pdf(data: bytes, name="resume.pdf", jd=JD_TXT, ctype="application/pdf"):
    return client.post("/api/analyze", files={"resume": (name, data, ctype)}, data={"job_description": jd})


# ---------------------------------------------------------------- basics
def test_health_reports_demo_mode(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    body = client.get("/api/health").json()
    assert body["status"] == "ok" and body["mode"] == "demo"
    assert body["gemini_configured"] is False
    assert body["gemini_connectivity"] == "unknown"


def test_health_reports_gemini_mode_when_key_present(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "abc123")
    body = client.get("/api/health").json()
    assert body["mode"] == "gemini"
    assert body["gemini_configured"] is True
    assert body["gemini_connectivity"] == "unknown"


def test_placeholder_key_counts_as_demo(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "your_gemini_api_key_here")
    assert client.get("/api/health").json()["mode"] == "demo"


def test_gemini_timeout_defaults_to_120(monkeypatch):
    monkeypatch.delenv("GEMINI_TIMEOUT_SECONDS", raising=False)
    assert get_settings().gemini_timeout == 120.0
    assert get_settings().gemini_model == "gemini-3.5-flash-lite"


def test_gemini_timeout_is_configurable(monkeypatch):
    monkeypatch.setenv("GEMINI_TIMEOUT_SECONDS", "175")
    assert get_settings().gemini_timeout == 175.0


def test_demo_endpoint_structure():
    r = client.get("/api/demo")
    assert r.status_code == 200
    d = r.json()
    assert 0 <= d["overall_score"] <= 100
    assert {s["status"] for s in d["skills"]} == {"matched", "partial", "missing"}
    assert d["rewrites"] and d["interview_questions"] and d["roadmap"]["phases"]
    assert d["skill_counts"]["total"] == len(d["skills"])


def test_opportunity_gains_reflect_weight_and_gap_status():
    items = [
        SkillItem(name="Python", category="Languages", importance="required", status="missing"),
        SkillItem(name="SQL", category="Databases", importance="preferred", status="missing"),
        SkillItem(name="React", category="Frontend", importance="required", status="partial"),
        SkillItem(name="Communication", category="Soft Skills", importance="required", status="missing"),
    ]
    finalize_skills(items)
    gains = {item.name: item.score_gain for item in items}
    assert gains["Python"] > gains["SQL"]
    assert gains["Python"] > gains["React"]
    assert gains["Python"] > gains["Communication"]
    assert len(set(gains.values())) > 1


def test_opportunity_gains_cannot_exceed_available_overall_score():
    items = [
        SkillItem(name="Python", category="Languages", importance="required", status="missing"),
        SkillItem(name="SQL", category="Databases", importance="preferred", status="missing"),
        SkillItem(name="React", category="Frontend", importance="required", status="partial"),
    ]
    finalize_skills(items, available_score=3.25)
    assert sum(item.score_gain for item in items) <= 3.25
    assert all(item.score_gain >= 0 for item in items)


def test_demo_roadmap_has_actionable_gap_plan_and_consistent_durations():
    result = client.get("/api/demo").json()
    roadmap = result["roadmap"]
    items = [item for phase in roadmap["phases"] for item in phase["items"]]
    assert [phase["name"] for phase in roadmap["phases"]] == [
        "Phase 1: Core fundamentals",
        "Phase 2: Technical skill development",
        "Phase 3: Practical implementation",
        "Phase 4: Portfolio and interview preparation",
    ]
    assert items
    assert roadmap["hours_per_week"] == 8
    assert roadmap["total_weeks"] == sum(item["estimated_weeks"] for item in items)
    assert roadmap["total_hours"] == roadmap["total_weeks"] * roadmap["hours_per_week"]
    assert all(phase["weeks"] == sum(item["estimated_weeks"] for item in phase["items"]) for phase in roadmap["phases"])
    assert all(phase["objectives"] and phase["tasks"] and phase["outcomes"] for phase in roadmap["phases"])
    for item in items:
        assert item["estimated_hours"] == item["estimated_weeks"] * 8
        assert item["objectives"] and item["exercises"] and item["completion_criteria"]
        assert item["project_idea"]
        assert item["resources"] and all(resource["url"].startswith("https://") for resource in item["resources"])
        assert len({resource["url"] for resource in item["resources"]}) == len(item["resources"])


def test_roadmap_includes_every_gap_not_only_the_top_ten():
    skills = [
        SkillItem(name=f"Skill {index}", category="Other", importance="preferred", status="missing")
        for index in range(12)
    ]
    roadmap = build_roadmap(skills)
    roadmap_items = [item for phase in roadmap.phases for item in phase.items]
    assert len(roadmap_items) == len(skills)
    assert {item.skill for item in roadmap_items} == {skill.name for skill in skills}


def test_roadmap_reconciles_legacy_summary_phase_and_skill_durations():
    def item(name, weeks):
        return RoadmapItem(skill=name, priority="high", estimated_weeks=weeks, estimated_hours=weeks * 8,
                           why="", steps=["Practice"], score_gain=0)

    roadmap = Roadmap(
        headline="Stale 20-week summary",
        total_weeks=20,
        hours_per_week=8,
        phases=[
            RoadmapPhase(name="Phase 1", focus="Core", weeks=8, items=[item("Python", 4), item("SQL", 4)]),
            RoadmapPhase(name="Phase 2", focus="Technical", weeks=12, items=[item(f"Skill {i}", 4) for i in range(3)]),
            RoadmapPhase(name="Phase 3", focus="Practical", weeks=0, items=[item("Project A", 2), item("Project B", 2)]),
        ],
    )
    scheduled = [entry for phase in roadmap.phases for entry in phase.items]
    assert roadmap.total_weeks == 24
    assert roadmap.total_hours == 192
    assert [phase.weeks for phase in roadmap.phases] == [8, 12, 4]
    assert sum(entry.estimated_hours for entry in scheduled) == roadmap.total_hours
    assert all(round(entry.week_end - entry.week_start, 4) == entry.estimated_weeks for entry in scheduled)
    assert all(left.week_end == right.week_start for left, right in zip(scheduled, scheduled[1:]))
    assert "24 weeks" in roadmap.headline


def test_roadmap_536_hours_at_16_hours_per_week_is_33_5_weeks():
    activities = [
        RoadmapItem(skill=f"Skill {index}", priority="high", estimated_weeks=1,
                    estimated_hours=hours, why="", steps=["Practice"])
        for index, hours in enumerate((256, 200, 80))
    ]
    roadmap = Roadmap(
        headline="Stale integer schedule", total_weeks=37, hours_per_week=16,
        phases=[RoadmapPhase(name="Phase", focus="", weeks=37, items=activities)],
    )
    assert roadmap.total_hours == 536
    assert roadmap.total_weeks == 33.5
    assert roadmap.phases[0].weeks == 33.5
    assert [item.estimated_weeks for item in roadmap.phases[0].items] == [16.0, 12.5, 5.0]
    assert all(round(item.week_end - item.week_start, 4) == item.estimated_weeks for item in roadmap.phases[0].items)


def test_roadmap_rejects_duplicate_activity_names():
    item = RoadmapItem(skill="FastAPI", priority="high", estimated_weeks=2, why="", steps=["Practice"])
    with pytest.raises(ValueError, match="unique"):
        Roadmap(
            headline="Duplicate plan", total_weeks=4,
            phases=[RoadmapPhase(name="Phase", focus="", weeks=4, items=[item, item.model_copy()])],
        )


def test_skill_normalization_deduplicates_aliases_but_keeps_distinct_tools():
    normalized = normalize_skill_items([
        SkillItem(name="GitHub.com", importance="preferred", status="matched", evidence="GitHub.com"),
        SkillItem(name="GitHub", importance="required", status="missing"),
        SkillItem(name="Postgres", importance="required", status="missing"),
        SkillItem(name="PostgreSQL", importance="preferred", status="partial", related_found=["SQL"]),
        *[
            SkillItem(name=name, importance="required", status="missing")
            for name in ("NumPy", "Pandas", "TensorFlow", "PyTorch", "Docker", "AWS", "FastAPI", "Flask")
        ],
    ])
    by_name = {item.name: item for item in normalized}
    assert len(normalized) == 10
    assert by_name["GitHub"].importance == "required"
    assert by_name["PostgreSQL"].importance == "required"
    assert by_name["NumPy"].status == by_name["Pandas"].status == "missing"
    assert {"TensorFlow", "PyTorch", "Docker", "AWS", "FastAPI", "Flask"} <= set(by_name)
    ungrounded = normalize_skill_items([SkillItem(name="Unverified Tool", importance="required", status="matched")])
    assert ungrounded[0].status == "missing"


def test_git_and_github_require_distinct_job_mentions_and_grounding():
    job = parse_job("Target Role: Engineer\nRequirements:\n- Git version control workflows\n- GitHub pull request collaboration\n")
    assert {"Git", "GitHub", "Teamwork"} <= set(job.skills)

    resume = parse_resume("Alex Example\nSKILLS\nGitHub\nPROJECTS\nUsed GitHub pull requests for a class project.\n", pages=1)
    skills = {item.name: item for item in classify_skills(resume, job)}
    assert skills["Git"].status == "partial"
    assert skills["Git"].related_found == ["GitHub"]
    assert skills["GitHub"].status == "matched"
    assert skills["GitHub"].evidence


def test_compound_data_structures_alias_and_transfer_evidence_quality():
    dsa_job = parse_job("Target Role: Engineer\nRequirements:\n- Data Structures and Algorithms\n")
    assert set(dsa_job.skills) == {"Data Structures & Algorithms"}

    job = parse_job("Target Role: Data Engineer\nRequirements:\n- MySQL\n- PostgreSQL\n- Apache Spark\n")
    resume = parse_resume("Alex Example\nSKILLS\nSQL, Pandas\n", pages=1)
    skills = {item.name: item for item in classify_skills(resume, job)}
    assert skills["MySQL"].status == "partial"
    assert skills["PostgreSQL"].status == "partial"
    assert skills["Apache Spark"].status == "missing"


@pytest.mark.parametrize("job_text", [
    "Target Role: Engineer\nRequirements:\n- Data Structures and Algorithms\n- Pandas\n- NumPy\n",
    "Target Role: Data Engineer\nRequirements:\n- SQL\n- MySQL\n- PostgreSQL\n- Apache Spark\n- ETL\n- Airflow\n",
    "Target Role: Cloud Backend Engineer\nRequirements:\n- AWS\n- GCP\n- Docker\n- FastAPI\n- Flask\n- Git\n- GitHub\n",
])
def test_multiple_generated_reports_reconcile_skill_counts_and_roadmaps(job_text):
    result = analyze_local(RESUME_TXT, job_text)
    names = [skill.name.casefold() for skill in result.skills]
    assert len(names) == len(set(names))
    counts = result.skill_counts
    assert counts.matched + counts.partial + counts.missing == counts.total == len(result.skills)
    roadmap_items = [item for phase in result.roadmap.phases for item in phase.items]
    roadmap_names = [item.skill.casefold() for item in roadmap_items]
    assert len(roadmap_names) == len(set(roadmap_names))
    assert set(roadmap_names) == {skill.name.casefold() for skill in result.skills if skill.status != "matched"}
    assert result.roadmap.total_hours == sum(item.estimated_hours for item in roadmap_items)
    assert result.roadmap.total_weeks == pytest.approx(sum(item.estimated_hours for item in roadmap_items) / result.roadmap.hours_per_week)
    assert sum(phase.weeks for phase in result.roadmap.phases) == pytest.approx(result.roadmap.total_weeks)


def test_skill_specific_roadmap_objectives_and_projects():
    examples = {
        "System Design": ("Concepts", ["architecture diagram", "scalability"], "trade-offs"),
        "FastAPI": ("Backend", ["Pydantic", "authentication"], "CRUD API"),
        "Flask": ("Backend", ["blueprints", "test client"], "app factory"),
        "NumPy": ("Data & ML", ["ndarrays", "broadcasting"], "vectorized operations"),
        "Pandas": ("Data & ML", ["DataFrames", "groupby"], "data-quality checks"),
        "TensorFlow": ("Data & ML", ["Keras", "validation split"], "TensorFlow/Keras"),
        "PyTorch": ("Data & ML", ["nn.Module", "DataLoader"], "PyTorch training"),
        "AWS": ("Cloud & DevOps", ["least-privilege IAM", "health"], "scoped IAM"),
        "Hugging Face": ("Data & ML", ["tokenizer", "fine-tuning"], "transformer evaluation"),
        "Docker": ("Cloud & DevOps", ["Dockerfile", "Compose"], "Containerize"),
        "LLMs & GenAI": ("Data & ML", ["embeddings", "RAG"], "RAG assistant"),
        "Teamwork": ("Soft Skills", ["pull requests", "code-review"], "collaboration"),
        "Leadership": ("Soft Skills", ["milestones", "decision"], "decision log"),
    }
    skills = [SkillItem(name=name, category=category, importance="required", status="missing")
              for name, (category, _, _) in examples.items()]
    roadmap = build_roadmap(skills)
    planned = {item.skill: item for phase in roadmap.phases for item in phase.items}
    assert set(planned) == set(examples)
    for name, (_, terms, project_term) in examples.items():
        text = " ".join(planned[name].objectives + planned[name].exercises + [planned[name].project_idea]).casefold()
        assert all(term.casefold() in text for term in terms)
        assert project_term.casefold() in text


def test_sample_endpoints():
    assert "Aarav" in client.get("/api/sample").json()["resume_text"]
    assert client.get("/api/sample/resume.pdf").content[:5] == b"%PDF-"


# ---------------------------------------------------------------- upload
def test_analyze_sample_pdf_demo_mode():
    r = post_pdf(RESUME_PDF)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["mode"] == "demo"
    assert d["candidate_name"] == "Aarav Mehta"
    names = {s["name"]: s["status"] for s in d["skills"]}
    assert names["Python"] == "matched" and names["Docker"] == "missing" and names["FastAPI"] == "partial"
    assert any("Demo mode" in w for w in d["warnings"])


def test_rejects_text_file_named_pdf():
    r = post_pdf(b"hello this is not a pdf" * 20)
    assert r.status_code == 415 and r.json()["code"] == "not_a_pdf"


def test_rejects_wrong_extension():
    assert post_pdf(RESUME_PDF, name="resume.docx").status_code == 415


def test_rejects_empty_file():
    assert post_pdf(b"").status_code == 400


def test_rejects_oversized_file(monkeypatch):
    monkeypatch.setenv("MAX_UPLOAD_MB", "1")
    r = post_pdf(b"%PDF-1.4\n" + b"0" * (1024 * 1024 + 10))
    assert r.status_code == 413


def test_rejects_corrupt_pdf():
    r = post_pdf(b"%PDF-1.4 this is garbage")
    assert r.status_code == 422


def test_rejects_scanned_pdf_without_text():
    doc = pymupdf.open()
    doc.new_page()
    r = post_pdf(doc.tobytes())
    assert r.status_code == 422 and r.json()["code"] == "no_text"


def test_rejects_encrypted_pdf():
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), "secret " * 40)
    data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="o", user_pw="u")
    r = post_pdf(data)
    assert r.status_code == 422 and r.json()["code"] == "encrypted_pdf"


def test_rejects_short_job_description():
    assert post_pdf(RESUME_PDF, jd="too short").status_code == 422


def test_analyze_text_endpoint():
    r = client.post("/api/analyze-text", json={"resume_text": RESUME_TXT, "job_description": JD_TXT})
    assert r.status_code == 200 and r.json()["target_role"] == "Junior AI Full-Stack Engineer"


def test_rate_limit(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    from app import main
    main._hits.clear()
    codes = [client.post("/api/analyze-text", json={"resume_text": RESUME_TXT, "job_description": JD_TXT}).status_code for _ in range(4)]
    assert codes[:2] == [200, 200] and codes[-1] == 429
    main._hits.clear()


# ---------------------------------------------------------------- engine
def test_engine_scores_better_for_better_fit():
    strong_resume = RESUME_TXT + "\nSKILLS\nDocker, AWS, CI/CD, TypeScript, PostgreSQL, FastAPI, Agile, Kubernetes, Communication\n"
    base = analyze_local(RESUME_TXT, JD_TXT).overall_score
    better = analyze_local(strong_resume, JD_TXT).overall_score
    assert better > base


def test_rewrites_never_add_numbers():
    d = analyze_local(RESUME_TXT, JD_TXT)
    import re
    for r in d.rewrites:
        assert set(re.findall(r"\d+", r.improved)) <= set(re.findall(r"\d+", r.original))


def test_no_recognisable_skills_warns():
    d = analyze_local(RESUME_TXT, "We need a friendly person who enjoys gardening and baking bread for our small shop every morning of the week.")
    assert any("No recognisable skills" in w for w in d.warnings)


# ---------------------------------------------------------------- gemini
def fake_gemini(payload, status=200):
    def handler(request: httpx.Request):
        assert request.headers["x-goog-api-key"] == "test-key"
        if status != 200:
            return httpx.Response(status, json={"error": {"message": "API key not valid"}})
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]})
    return httpx.Client(transport=httpx.MockTransport(handler))


def fake_gemini_text(text, status=200):
    def handler(request: httpx.Request):
        assert request.headers["x-goog-api-key"] == "test-key"
        return httpx.Response(status, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})
    return httpx.Client(transport=httpx.MockTransport(handler))


def fake_gemini_sequence(payloads):
    remaining = iter(payloads)
    requests = []

    def handler(request: httpx.Request):
        requests.append(json.loads(request.content))
        payload = next(remaining)
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]})

    return httpx.Client(transport=httpx.MockTransport(handler)), requests


def valid_gemini_payload():
    return {
        "target_role": "Junior AI Full-Stack Engineer",
        "summary": "The resume shows relevant Python experience and room to grow in backend development.",
        "skills": [{
            "name": "Python", "importance": "required", "status": "matched",
            "evidence": "Comfortable with Python, React and SQL", "related_found": [],
        }],
        "strengths": ["Python appears in the resume.", "The candidate has project experience.", "The resume lists education."],
        "weaknesses": ["Add more measured outcomes.", "Clarify project contributions.", "Expand backend examples."],
        "suggestions": [{
            "title": "Add project outcomes", "detail": "Describe verified results from the listed projects.",
            "priority": "medium", "category": "Impact",
        }],
        "rewrites": [],
        "interview_questions": [
            {
                "question": f"How would you approach a Python task, technical question {index}?",
                "category": "technical", "difficulty": "medium", "skill": "Python",
                "why_asked": "Assess job-relevant Python knowledge.", "answer_hint": "Explain your approach clearly.",
            }
            for index in range(3)
        ] + [
            {
                "question": f"What did you build in your course planner project, question {index}?",
                "category": "project", "difficulty": "medium", "skill": "Python",
                "why_asked": "Explore the project listed in the resume.", "answer_hint": "Discuss only your actual work.",
            }
            for index in range(3)
        ] + [
            {
                "question": f"How would you develop the required REST API skill, question {index}?",
                "category": "gap", "difficulty": "medium", "skill": "REST APIs",
                "why_asked": "Explore a required skill not evidenced in the resume.", "answer_hint": "Share an honest learning plan.",
            }
            for index in range(3)
        ] + [
            {
                "question": f"How do you respond when a project task is unclear, question {index}?",
                "category": "behavioral", "difficulty": "medium", "skill": None,
                "why_asked": "Assess collaboration approach without assuming prior experience.", "answer_hint": "Use a real example if available.",
            }
            for index in range(3)
        ],
        "roadmap": [],
    }


@pytest.fixture
def settings(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    return get_settings()


def test_gemini_grounding_blocks_fabrication(settings):
    payload = valid_gemini_payload()
    payload.update({
        "skills": [
            {"name": "Docker", "importance": "required", "status": "matched", "evidence": "Deployed Docker containers on Kubernetes at Google", "related_found": []},
            {"name": "Python", "importance": "required", "status": "matched", "evidence": "Comfortable with Python, React and SQL", "related_found": []},
            {"name": "AWS", "importance": "required", "status": "partial", "evidence": None, "related_found": ["Azure"]},
            {"name": "Blockchain", "importance": "required", "status": "missing", "evidence": None, "related_found": []},
        ],
        "rewrites": [
            {"original": "Responsible for writing unit tests with pytest for the order module", "improved": "Wrote unit tests with pytest for the order module", "reason": "Direct verb", "needs_metric": True},
            {"original": "Built a React dashboard that displays stock levels and reduced manual spreadsheet updates by 40%", "improved": "Built a React dashboard that cut manual updates by 90%", "reason": "x", "needs_metric": True},
            {"original": "Helped debug slow SQL queries and added two indexes", "improved": "Debugged slow SQL queries using Docker and added two indexes", "reason": "x", "needs_metric": False},
            {"original": "Led a team of 50 engineers at Google", "improved": "Led 50 engineers", "reason": "x", "needs_metric": False},
        ],
        "roadmap": [{"skill": "Docker", "estimated_weeks": 3, "why": "Core deployment skill", "steps": ["Install Docker", "Containerize an app"], "resources": ["https://evil.example/x", "Docker Docs"], "project_idea": "Containerize your Flask app"}],
    })
    result = analyze_with_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini(payload))
    by_name = {s.name: s for s in result.skills}
    assert result.mode == "gemini"
    assert by_name["Docker"].status == "missing"          # fabricated evidence rejected
    assert by_name["Python"].status == "matched"
    assert by_name["AWS"].status == "missing"             # related skill not in resume
    assert "Blockchain" not in by_name                    # not in the job description
    originals = [r.original for r in result.rewrites]
    assert any("unit tests" in o for o in originals)
    assert not any("40%" in r.improved and "90%" in r.improved for r in result.rewrites)
    assert not any("Docker" in r.improved for r in result.rewrites)
    assert not any("Google" in o for o in originals)
    docker_item = next(i for p in result.roadmap.phases for i in p.items if i.skill == "Docker")
    assert all(not (r.url or "").startswith("https://evil") for r in docker_item.resources)
    assert 0 <= result.overall_score <= 100


def test_gemini_alias_duplicates_use_local_grounding_and_required_importance(settings):
    resume = "Alex Example\nSKILLS\nGitHub, Python\nPROJECTS\nUsed GitHub pull requests on a class project.\n"
    job = "Target Role: Engineer\nRequirements:\n- Git version control workflows\n- GitHub pull request collaboration\n- Python\n"
    payload = valid_gemini_payload()
    payload["skills"] = [
        {"name": "Git", "importance": "preferred", "status": "missing", "evidence": None, "related_found": []},
        {"name": "GitHub", "importance": "preferred", "status": "missing", "evidence": None, "related_found": []},
        {"name": "github.com", "importance": "required", "status": "matched", "evidence": "Used GitHub pull requests on a class project.", "related_found": []},
        {"name": "Python", "importance": "required", "status": "matched", "evidence": "Python", "related_found": []},
    ]
    result = analyze_with_gemini(settings, resume, job, client=fake_gemini(payload))
    by_name = {item.name: item for item in result.skills}
    assert set(by_name) == {"Git", "GitHub", "Teamwork", "Python"}
    assert by_name["Git"].status == "partial"
    assert by_name["GitHub"].status == "matched" and by_name["GitHub"].importance == "required"
    assert len({item.name.casefold() for item in result.skills}) == result.skill_counts.total
    assert result.skill_counts.matched + result.skill_counts.partial + result.skill_counts.missing == result.skill_counts.total


def test_gemini_bad_key_raises_friendly_error(settings):
    with pytest.raises(GeminiError, match="rejected"):
        analyze_with_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini({}, status=400))


def test_gemini_accepts_valid_json_and_requests_structured_output(settings):
    expected = valid_gemini_payload()
    captured = {}

    def handler(request: httpx.Request):
        captured.update(json.loads(request.content))
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(expected)}]}}]})

    result = call_gemini(settings, RESUME_TXT, JD_TXT, client=httpx.Client(transport=httpx.MockTransport(handler)))
    generation = captured["generationConfig"]
    assert generation["responseMimeType"] == "application/json"
    assert generation["responseSchema"]["required"] == [
        "target_role", "summary", "skills", "strengths", "weaknesses", "suggestions",
        "rewrites", "interview_questions", "roadmap",
    ]
    assert generation["responseSchema"]["properties"]["interview_questions"]["minItems"] == 12
    assert result == expected


def test_gemini_rejects_too_few_interview_questions_with_counts(settings, caplog):
    payload = valid_gemini_payload()
    payload["interview_questions"] = payload["interview_questions"][:8]
    with pytest.raises(GeminiError, match="interview_questions") as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini(payload))
    assert exc.value.category == "response_validation"
    assert exc.value.retry_feedback is not None
    assert '"expected_minimum":12' in caplog.text
    assert '"actual_count":8' in caplog.text


def test_gemini_accepts_correct_number_and_category_mix(settings):
    payload = valid_gemini_payload()
    parsed = call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini(payload))
    questions = parsed["interview_questions"]
    assert len(questions) == 12
    assert {category: sum(q["category"] == category for q in questions)
            for category in ("technical", "project", "gap", "behavioral")} == {
                "technical": 3, "project": 3, "gap": 3, "behavioral": 3,
            }


def test_gemini_retries_too_few_questions_with_targeted_correction(settings):
    too_few = valid_gemini_payload()
    too_few["interview_questions"] = too_few["interview_questions"][:8]
    client, requests = fake_gemini_sequence([too_few, valid_gemini_payload()])
    result = analyze_with_gemini(settings, RESUME_TXT, JD_TXT, client=client)
    assert result.mode == "gemini"
    assert len(result.interview_questions) == 12
    assert len(requests) == 2
    correction = requests[1]["contents"][0]["parts"][0]["text"]
    assert "CORRECTION REQUIRED" in correction
    assert "at least 12 total questions" in correction


def test_gemini_targeted_question_retry_exhaustion_raises(settings):
    too_few = valid_gemini_payload()
    too_few["interview_questions"] = too_few["interview_questions"][:8]
    client, requests = fake_gemini_sequence([too_few, too_few])
    with pytest.raises(GeminiError, match="interview_questions") as exc:
        analyze_with_gemini(settings, RESUME_TXT, JD_TXT, client=client)
    assert exc.value.category == "response_validation"
    assert len(requests) == 2


def test_gemini_rejects_invalid_questions_without_retry(settings):
    invalid = valid_gemini_payload()
    invalid["interview_questions"][0]["category"] = "invented_category"
    client, requests = fake_gemini_sequence([invalid, valid_gemini_payload()])
    with pytest.raises(GeminiError) as exc:
        analyze_with_gemini(settings, RESUME_TXT, JD_TXT, client=client)
    assert exc.value.category == "response_validation"
    assert len(requests) == 1


def test_gemini_retries_when_question_category_coverage_is_short(settings):
    insufficient_categories = valid_gemini_payload()
    insufficient_categories["interview_questions"] = [
        {**question, "category": "technical"} for question in insufficient_categories["interview_questions"]
    ]
    client, requests = fake_gemini_sequence([insufficient_categories, valid_gemini_payload()])
    result = analyze_with_gemini(settings, RESUME_TXT, JD_TXT, client=client)
    assert result.mode == "gemini"
    assert len(requests) == 2
    assert "at least 3 questions in each category" in requests[1]["contents"][0]["parts"][0]["text"]


def test_gemini_accepts_markdown_wrapped_json(settings):
    text = "```json\n" + json.dumps(valid_gemini_payload()) + "\n```"
    result = call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini_text(text))
    assert result["target_role"] == "Junior AI Full-Stack Engineer"


def test_gemini_accepts_json_escaped_as_a_json_string(settings):
    text = json.dumps(json.dumps(valid_gemini_payload()))
    result = call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini_text(text))
    assert result["target_role"] == "Junior AI Full-Stack Engineer"


def test_gemini_rejects_malformed_json_with_location(settings):
    with pytest.raises(GeminiError, match=r"malformed JSON at line 1, column") as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini_text('{"target_role": nope}'))
    assert exc.value.category == "invalid_json"


def test_gemini_rejects_json_surrounded_by_explanatory_text(settings):
    text = "Analysis follows:\n" + json.dumps(valid_gemini_payload())
    with pytest.raises(GeminiError) as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini_text(text))
    assert exc.value.category == "invalid_json"


def test_gemini_rejects_missing_required_fields(settings):
    payload = valid_gemini_payload()
    del payload["weaknesses"]
    with pytest.raises(GeminiError, match="weaknesses") as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini(payload))
    assert exc.value.category == "response_validation"


def test_gemini_rejects_incorrect_field_types(settings):
    payload = valid_gemini_payload()
    payload["strengths"] = "not an array"
    with pytest.raises(GeminiError, match="strengths") as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini(payload))
    assert exc.value.category == "response_validation"


def test_gemini_rejects_invalid_enums(settings):
    payload = valid_gemini_payload()
    payload["skills"][0]["status"] = "excellent"
    with pytest.raises(GeminiError, match="skills.0.status") as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini(payload))
    assert exc.value.category == "response_validation"


def test_gemini_rejects_unexpected_fields(settings):
    payload = valid_gemini_payload()
    payload["unrequested_field"] = "unexpected"
    with pytest.raises(GeminiError, match="unrequested_field") as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini(payload))
    assert exc.value.category == "response_validation"


def test_retired_gemini_model_warning_is_specific():
    from app.gemini_service import _http_error_message

    response = httpx.Response(
        404,
        json={"error": {"message": "This model is no longer available to new users."}},
    )
    assert "no longer available" in _http_error_message(response, "gemini-2.5-flash")


@pytest.mark.parametrize(
    ("status", "category"),
    [
        (429, "quota"),
        (404, "model_not_found"),
        (403, "permission"),
    ],
)
def test_gemini_non_retryable_http_errors(settings, monkeypatch, status, category):
    monkeypatch.setattr("app.gemini_service.time.sleep", lambda _: None)
    attempts = 0

    def handler(request):
        nonlocal attempts
        attempts += 1
        return httpx.Response(status, json={"error": {"message": "sanitized provider detail"}})

    with pytest.raises(GeminiError) as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert exc.value.category == category
    assert attempts == 1


def test_gemini_retries_503_twice(settings, monkeypatch):
    monkeypatch.setattr("app.gemini_service.time.sleep", lambda _: None)
    attempts = 0

    def handler(request):
        nonlocal attempts
        attempts += 1
        return httpx.Response(503, json={"error": {"message": "overloaded"}})

    with pytest.raises(GeminiError) as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert exc.value.category == "overload"
    assert attempts == 3


def test_gemini_retries_timeout_twice(settings, monkeypatch):
    monkeypatch.setattr("app.gemini_service.time.sleep", lambda _: None)
    attempts = 0

    def handler(request):
        nonlocal attempts
        attempts += 1
        raise httpx.ReadTimeout("upstream timed out", request=request)

    with pytest.raises(GeminiError) as exc:
        call_gemini(settings, RESUME_TXT, JD_TXT, client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert exc.value.category == "timeout"
    assert attempts == 3
    assert get_api_connectivity() == "unreachable"


def test_api_falls_back_to_demo_when_gemini_fails(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    from app import main

    def boom(*a, **k):
        raise GeminiError("Gemini took too long to respond. Please try again.")

    monkeypatch.setattr(main, "analyze_with_gemini", boom)
    r = client.post("/api/analyze-text", json={"resume_text": RESUME_TXT, "job_description": JD_TXT})
    assert r.status_code == 200
    d = r.json()
    assert d["mode"] == "demo" and any("took too long" in w for w in d["warnings"])


def test_api_falls_back_to_demo_with_parse_failure_warning(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    from app import main

    def malformed(*a, **k):
        raise GeminiError("Gemini returned malformed JSON at line 1, column 2.", "invalid_json")

    monkeypatch.setattr(main, "analyze_with_gemini", malformed)
    response = client.post("/api/analyze-text", json={"resume_text": RESUME_TXT, "job_description": JD_TXT})
    assert response.status_code == 200
    result = response.json()
    assert result["mode"] == "demo" and result["model"] is None
    assert result["warnings"] == [
        "Gemini returned malformed JSON at line 1, column 2. Showing the built-in analysis instead."
    ]


# ---------------------------------------------------------------- consistency / modes
def _assert_counts_consistent(d):
    skills, c = d["skills"], d["skill_counts"]
    assert c["matched"] == sum(s["status"] == "matched" for s in skills)
    assert c["partial"] == sum(s["status"] == "partial" for s in skills)
    assert c["missing"] == sum(s["status"] == "missing" for s in skills)
    assert c["matched"] + c["partial"] + c["missing"] == c["total"] == len(skills)
    req = [s for s in skills if s["importance"] == "required"]
    assert c["required_total"] == len(req)
    assert c["required_matched"] == sum(s["status"] == "matched" for s in req)


def test_skill_counts_consistent_in_demo_and_upload():
    _assert_counts_consistent(client.get("/api/demo").json())
    _assert_counts_consistent(post_pdf(RESUME_PDF).json())


def test_roadmap_items_have_individual_durations():
    d = client.get("/api/demo").json()
    items = [i for p in d["roadmap"]["phases"] for i in p["items"]]
    assert items and all(0 < i["estimated_weeks"] <= 16 for i in items)
    assert d["roadmap"]["total_weeks"] == sum(i["estimated_weeks"] for i in items)
    gap_names = {s["name"] for s in d["skills"] if s["status"] != "matched"}
    assert {i["skill"] for i in items} <= gap_names


def test_demo_mode_result_has_no_model():
    d = client.get("/api/demo").json()
    assert d["mode"] == "demo" and d["model"] is None


def test_gemini_result_reports_model(settings):
    payload = valid_gemini_payload()
    result = analyze_with_gemini(settings, RESUME_TXT, JD_TXT, client=fake_gemini(payload))
    assert result.mode == "gemini" and result.model == settings.gemini_model
    assert get_api_connectivity() == "reachable"
    _assert_counts_consistent(result.model_dump())
