"""Rule-based generators for suggestions, bullet rewrites, interview questions and roadmap.

Everything here is derived from the candidate's own resume text and the job description.
Nothing is invented: rewrites only reorder or tighten existing wording, and any missing
numbers are left as clearly marked placeholders for the candidate to fill in truthfully.
"""
from __future__ import annotations

import re
from math import ceil

from .job_parser import JobProfile
from .resume_parser import STRONG_VERBS, ResumeProfile, first_word, has_metric
from .schemas import (
    ATSAnalysis, BulletRewrite, InterviewQuestion, ResourceLink, Roadmap, RoadmapItem,
    RoadmapPhase, SkillItem, Suggestion,
)
from .skills_db import CATEGORY, DOCS, PROJECT_IDEAS, STEPS_BY_CATEGORY, WEEKS

# ---------------------------------------------------------------------------
# Suggestions
# ---------------------------------------------------------------------------


def build_suggestions(skills: list[SkillItem], resume: ResumeProfile, job: JobProfile, ats: ATSAnalysis) -> list[Suggestion]:
    out: list[Suggestion] = []
    missing_req = [s for s in skills if s.status == "missing" and s.importance == "required"]
    partial = [s for s in skills if s.status == "partial"]

    for s in missing_req[:3]:
        out.append(Suggestion(
            title=f"Address the {s.name} gap",
            detail=f"{s.name} is a required skill in this job description but does not appear in your resume. If you have genuinely used it (coursework, a project, an internship), add it with a concrete example. If not, build a small project and follow the learning roadmap before applying it to your resume.",
            priority="high", category="Skills"))
    for s in partial[:2]:
        found = ", ".join(s.related_found) or "a related tool"
        out.append(Suggestion(
            title=f"Bridge {found} to {s.name}",
            detail=f"You show {found}, which transfers to {s.name}. Mention the shared concepts you have used, and only claim {s.name} directly if you have worked with it.",
            priority="medium", category="Skills"))

    undemonstrated = [s for s in skills if s.status == "matched" and not s.demonstrated and s.importance == "required"]
    if undemonstrated:
        names = ", ".join(s.name for s in undemonstrated[:4])
        out.append(Suggestion(
            title="Show skills in action, not just in a list",
            detail=f"{names} appear only in your skills section. Reference them in a project or experience bullet so recruiters can see how you used them.",
            priority="high", category="Evidence"))

    if resume.metric_ratio < 0.3 and resume.bullets:
        out.append(Suggestion(
            title="Add measurable results to your bullets",
            detail=f"Only {round(resume.metric_ratio * 100)}% of your bullets include a number. Where true, add scale, speed, accuracy, users or time saved. If you do not have a metric, describe the concrete outcome instead.",
            priority="high", category="Impact"))
    if resume.bullets and resume.strong_verb_ratio < 0.6:
        out.append(Suggestion(
            title="Start bullets with strong action verbs",
            detail="Open each bullet with a direct verb such as Built, Designed, Implemented or Reduced. See the rewrites on this page for examples based on your own bullets.",
            priority="medium", category="Impact"))

    for sec in ats.sections:
        if not sec.present and sec.name in {"Summary", "Projects", "Skills"}:
            out.append(Suggestion(title=f"Add a {sec.name} section", detail=sec.tip, priority="medium" if sec.name != "Skills" else "high", category="Structure"))

    for check in ats.checks:
        if not check.passed and check.label in {"Email address found", "Phone number found", "Professional links"}:
            out.append(Suggestion(title=check.label.replace(" found", "") + " is missing", detail=check.detail, priority="medium", category="ATS"))

    role_words = [w for w in re.findall(r"[a-z]+", job.role.lower()) if len(w) > 3 and w not in {"senior", "junior", "intern"}]
    if role_words and not any(w in resume.text.lower() for w in role_words):
        out.append(Suggestion(
            title="Mirror the job title where it is accurate",
            detail=f"The role is '{job.role}'. If it genuinely describes your focus, use matching wording in your headline or summary so ATS filters pick it up.",
            priority="low", category="ATS"))
    if not 250 <= resume.word_count <= 1100:
        out.append(Suggestion(
            title="Adjust resume length",
            detail=f"Your resume has {resume.word_count} words. Students and early-career candidates usually do best with one page (about 400 to 700 words).",
            priority="low", category="Structure"))

    rank = {"high": 0, "medium": 1, "low": 2}
    out.sort(key=lambda s: rank[s.priority])
    return out[:10]


def build_strengths_weaknesses(skills: list[SkillItem], resume: ResumeProfile, ats: ATSAnalysis) -> tuple[list[str], list[str]]:
    strengths: list[str] = []
    weaknesses: list[str] = []
    matched_req = [s.name for s in skills if s.status == "matched" and s.importance == "required"]
    missing_req = [s.name for s in skills if s.status == "missing" and s.importance == "required"]
    if matched_req:
        strengths.append(f"Covers {len(matched_req)} required skills: {', '.join(matched_req[:5])}{'...' if len(matched_req) > 5 else ''}.")
    if "projects" in resume.sections:
        strengths.append("Includes a projects section that shows hands-on work.")
    if resume.metric_ratio >= 0.3:
        strengths.append(f"{round(resume.metric_ratio * 100)}% of bullets include measurable results.")
    if resume.strong_verb_ratio >= 0.6:
        strengths.append("Most bullets open with clear action verbs.")
    if ats.score >= 70:
        strengths.append(f"Solid ATS readiness ({ats.score}/100).")
    if resume.has_links:
        strengths.append("Includes professional links such as GitHub or LinkedIn.")
    if missing_req:
        weaknesses.append(f"Missing {len(missing_req)} required skills: {', '.join(missing_req[:5])}{'...' if len(missing_req) > 5 else ''}.")
    if resume.bullets and resume.metric_ratio < 0.3:
        weaknesses.append("Few bullets quantify results.")
    if resume.bullets and resume.strong_verb_ratio < 0.6:
        weaknesses.append("Several bullets start with weak or passive phrasing.")
    if ats.keyword_coverage < 60:
        weaknesses.append(f"Only {ats.keyword_coverage}% of important job keywords appear in the resume.")
    if "summary" not in resume.sections:
        weaknesses.append("No professional summary at the top.")
    return strengths[:5] or ["Resume text was parsed successfully."], weaknesses[:5] or ["No major weaknesses detected for this role."]


# ---------------------------------------------------------------------------
# Bullet rewrites (never invent facts)
# ---------------------------------------------------------------------------

_IRREGULAR = {"writing": "wrote", "building": "built", "making": "made", "running": "ran", "leading": "led", "setting": "set", "taking": "took"}
_GERUND = {"build": "building", "develop": "developing", "create": "creating", "design": "designing", "implement": "implementing",
           "improve": "improving", "test": "testing", "deploy": "deploying", "write": "writing", "migrate": "migrating",
           "optimize": "optimizing", "debug": "debugging", "maintain": "maintaining", "analyze": "analyzing", "launch": "launching",
           "organize": "organizing", "manage": "managing", "run": "running", "automate": "automating", "integrate": "integrating"}


def _gerund_to_past(word: str) -> str | None:
    low = word.lower()
    if low in _IRREGULAR:
        return _IRREGULAR[low]
    if low.endswith("ing") and len(low) > 5:
        return low[:-3] + "ed"
    return None


def _capitalize(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def _fix_gerund_start(rest: str, fallback: str) -> str:
    first, _, tail = rest.partition(" ")
    past = _gerund_to_past(first)
    if past:
        return _capitalize(past) + (" " + tail if tail else "")
    return fallback + rest


def rewrite_weak_opening(bullet: str) -> tuple[str, str | None]:
    """Return (rewritten, reason). Only tightens wording; adds no new facts."""
    s = bullet.strip()
    low = s.lower()
    m = re.match(r"^(?:was |were |am )?(?:responsible for|tasked with|in charge of)\s+(?:the\s+)?", low)
    if m:
        return _fix_gerund_start(s[m.end():], "Handled "), "'Responsible for' describes a duty. A direct verb shows what you actually did."
    m = re.match(r"^worked on\s+", low)
    if m:
        return "Contributed to " + s[m.end():], "'Worked on' is vague. 'Contributed to' is accurate and reads as active."
    m = re.match(r"^helped (?:to )?(\w+)\s+", low)
    if m and m.group(1) in _GERUND:
        return "Contributed to " + _GERUND[m.group(1)] + " " + s[m.end():], "'Helped' understates your role. This keeps the meaning but sounds more active."
    m = re.match(r"^(?:assisted|helped)(?: in| with)?\s+", low)
    if m:
        return "Supported " + s[m.end():], "'Assisted' is passive. 'Supported' is direct and keeps the same meaning."
    m = re.match(r"^(?:involved|participated) in\s+", low)
    if m:
        return "Participated in " + s[m.end():], "A more specific verb makes your contribution easier to picture."
    m = re.match(r"^duties (?:included|include)[:\s]+", low)
    if m:
        return _capitalize(s[m.end():]), "Listing duties reads as a job description. Lead with what you did."
    return s, None


def _finish(s: str) -> str:
    s = s.strip()
    return s if s.endswith((".", "!", "?")) else s + "."


def build_rewrites(resume: ResumeProfile, limit: int = 5) -> list[BulletRewrite]:
    pool = [b for b in resume.bullets if len(b.split()) >= 4]
    if not pool:
        pool = [l for sec in ("experience", "projects") for l in resume.sections.get(sec, []) if 40 <= len(l) <= 260 and not l.startswith("- ")]
    scored: list[tuple[int, int, str]] = []
    for idx, b in enumerate(pool):
        rewritten, reason = rewrite_weak_opening(b)
        weak = 2 if reason else 0
        weak += 0 if has_metric(b) else 1
        weak += 1 if len(b.split()) < 8 else 0
        weak += 1 if (first_word(b) not in STRONG_VERBS and not reason) else 0
        if weak >= 1:
            scored.append((weak, -idx, b))
    scored.sort(reverse=True)

    out: list[BulletRewrite] = []
    for _, _, original in scored[:limit]:
        rewritten, reason = rewrite_weak_opening(original)
        needs_metric = not has_metric(original)
        if reason is None:
            reason = "The bullet has no measurable result." if needs_metric else "The opening verb could be stronger."
            if first_word(original) not in STRONG_VERBS:
                reason = "Starts without a clear action verb. Lead with what you did, then the outcome."
        improved = _finish(_capitalize(rewritten))
        if needs_metric:
            improved = improved.rstrip(".") + ", [add a real result, e.g. time saved, users, accuracy, or scale]."
        out.append(BulletRewrite(original=_finish(original), improved=improved, reason=reason, needs_metric=needs_metric))
    return out


# ---------------------------------------------------------------------------
# Interview questions
# ---------------------------------------------------------------------------

_SKILL_QUESTIONS: dict[str, list[tuple[str, str, str]]] = {
    "Python": [("Explain the difference between a list, tuple, set and dict in Python, and when you would choose each.", "easy", "Cover mutability, ordering, lookup cost, and a real use case from your own project."),
               ("How do Python generators work, and when are they better than returning a list?", "medium", "Mention lazy evaluation, memory use, and the yield keyword.")],
    "JavaScript": [("What is the event loop, and how do promises and async/await fit into it?", "medium", "Talk about the call stack, microtask queue and why blocking code freezes the UI.")],
    "TypeScript": [("What problems does TypeScript solve over plain JavaScript, and how do you type API responses safely?", "medium", "Mention static checks, interfaces, generics and runtime validation limits.")],
    "React": [("When does a React component re-render, and how would you prevent unnecessary renders?", "medium", "Cover state and props changes, memoisation, keys and state placement."),
              ("How do you decide between local state, context and an external store?", "hard", "Discuss scope of data, update frequency and complexity.")],
    "SQL": [("What is the difference between INNER JOIN and LEFT JOIN? Write a query to find users with no orders.", "easy", "Use LEFT JOIN with a NULL filter, or NOT EXISTS."),
            ("How do indexes speed up queries, and what is their cost?", "medium", "Mention B-trees, write overhead and selectivity.")],
    "FastAPI": [("How does FastAPI use type hints for validation, and how do you handle errors consistently?", "medium", "Pydantic models, dependency injection, exception handlers.")],
    "Flask": [("How would you structure a larger Flask application and handle configuration per environment?", "medium", "Blueprints, application factory, environment variables.")],
    "Django": [("Explain Django's request/response cycle and how the ORM avoids N+1 queries.", "medium", "Middleware, views, select_related and prefetch_related.")],
    "Docker": [("What is the difference between an image and a container, and how do you keep images small?", "medium", "Layers, multi-stage builds, .dockerignore.")],
    "Kubernetes": [("What do a Pod, Deployment and Service do in Kubernetes?", "medium", "Describe scheduling, rollout and stable networking.")],
    "AWS": [("Which AWS services would you use to host a small web app, and why?", "medium", "Compare compute, storage and database options and cost.")],
    "Git": [("What is the difference between merge and rebase, and when would you use each?", "easy", "History shape, shared branches, conflicts.")],
    "Machine Learning": [("How do you detect and handle overfitting?", "medium", "Train/validation split, regularisation, cross-validation, more data."),
                         ("Which metrics would you use for an imbalanced classification problem and why?", "hard", "Precision, recall, F1, PR-AUC instead of accuracy.")],
    "Deep Learning": [("Explain backpropagation in simple terms and why vanishing gradients occur.", "hard", "Chain rule, activation choice, residual connections.")],
    "Node.js": [("How does Node.js handle concurrency with a single thread?", "medium", "Event loop, non-blocking I/O, worker threads for CPU work.")],
    "Java": [("What is the difference between an abstract class and an interface in Java?", "easy", "State vs contract, multiple inheritance, default methods.")],
    "REST APIs": [("How do you design a REST API for pagination, filtering and consistent error responses?", "medium", "Query parameters, status codes, error schema, idempotency.")],
    "PostgreSQL": [("How would you investigate a slow PostgreSQL query?", "medium", "EXPLAIN ANALYZE, indexes, statistics, query shape.")],
    "MongoDB": [("When would you choose MongoDB over a relational database?", "medium", "Flexible schema, document access patterns, trade-offs.")],
    "CI/CD": [("Describe a CI/CD pipeline you would set up for a web app.", "medium", "Lint, test, build, deploy, rollback.")],
    "System Design": [("Design a URL shortener. What are the main components and bottlenecks?", "hard", "API, storage, ID generation, caching, scaling.")],
    "Data Structures & Algorithms": [("When would you use a hash map versus a balanced tree?", "medium", "Lookup cost, ordering, memory and worst cases.")],
    "Pandas": [("How would you clean a dataset with missing values and duplicates using pandas?", "easy", "isna, fillna or dropna, drop_duplicates, document your choices.")],
    "Linux": [("How do you find which process is using a port and stop it safely?", "easy", "lsof or ss, ps, kill signals.")],
    "Testing": [("How do you decide what to unit test versus integration test?", "medium", "Test pyramid, mocks, speed and confidence.")],
}

_CATEGORY_TEMPLATES: dict[str, list[tuple[str, str, str]]] = {
    "Languages": [("What are the strengths and limitations of {skill}, and where have you used it?", "medium", "Give a concrete example and one trade-off.")],
    "Frontend": [("Walk me through how you built an interface with {skill} and handled state, errors and accessibility.", "medium", "Describe structure, data flow and one challenge.")],
    "Backend": [("How have you used {skill} to build or consume an API, and how did you test it?", "medium", "Mention validation, error handling and tests.")],
    "Databases": [("How did you model data in {skill}, and what queries or indexes mattered most?", "medium", "Explain schema choices and one performance decision.")],
    "Cloud & DevOps": [("How have you used {skill} to deploy or operate a project?", "medium", "Describe the setup, what broke and how you fixed it.")],
    "Data & ML": [("Describe a project where you applied {skill}. How did you evaluate the result?", "medium", "Problem, data, method, metric, limitations.")],
    "Tools": [("How do you use {skill} in your day-to-day workflow?", "easy", "Give a specific habit or example.")],
    "Concepts": [("Explain {skill} in your own words and give an example from your work.", "medium", "Define it, then apply it.")],
    "Soft Skills": [("Tell me about a time you demonstrated {skill} on a project.", "easy", "Use the STAR format: situation, task, action, result.")],
    "Other": [("How have you used {skill} in practice?", "medium", "Give a concrete example.")],
}


def _questions_for(skill: str) -> list[tuple[str, str, str]]:
    if skill in _SKILL_QUESTIONS:
        return _SKILL_QUESTIONS[skill]
    return [(q.format(skill=skill), d, h) for q, d, h in _CATEGORY_TEMPLATES.get(CATEGORY.get(skill, "Other"), _CATEGORY_TEMPLATES["Other"])]


def build_questions(skills: list[SkillItem], resume: ResumeProfile, job: JobProfile) -> list[InterviewQuestion]:
    out: list[InterviewQuestion] = []
    matched = [s for s in skills if s.status == "matched" and s.category != "Soft Skills"]
    matched.sort(key=lambda s: (s.importance != "required", not s.demonstrated))
    for s in matched[:6]:
        q, diff, hint = _questions_for(s.name)[0]
        out.append(InterviewQuestion(question=q, category="technical", difficulty=diff, skill=s.name,  # type: ignore[arg-type]
                                     why_asked=f"{s.name} is {s.importance} for this role and appears on your resume.", answer_hint=hint))
    # second, harder question for the top two matched skills that have one
    for s in matched[:2]:
        pool = _questions_for(s.name)
        if len(pool) > 1:
            q, diff, hint = pool[1]
            out.append(InterviewQuestion(question=q, category="technical", difficulty=diff, skill=s.name,  # type: ignore[arg-type]
                                         why_asked=f"Interviewers often probe depth in {s.name} after a basic question.", answer_hint=hint))

    project_names = [l for l in resume.sections.get("projects", []) if not l.startswith("- ") and 4 <= len(l) <= 90][:2]
    for name in project_names:
        title = re.split(r"\s[|\u2013\u2014-]\s|\(", name)[0].strip()
        out.append(InterviewQuestion(
            question=f"Walk me through your project '{title}'. What problem did it solve, how is it built, and what would you change?",
            category="project", difficulty="medium", skill=None,
            why_asked="Interviewers use projects to check ownership and depth.",
            answer_hint="Use problem, approach, architecture, trade-offs, result. Be ready for 'why this tech?'"))
    if not project_names and resume.bullets:
        out.append(InterviewQuestion(
            question="Pick the project on your resume you are proudest of and explain the hardest technical problem you solved.",
            category="project", difficulty="medium", skill=None,
            why_asked="Open project questions test ownership and depth.", answer_hint="Choose one problem, explain options considered and why you picked one."))

    gaps = [s for s in skills if s.status != "matched" and s.importance == "required" and s.category != "Soft Skills"][:3]
    for s in gaps:
        related = f" You have {', '.join(s.related_found)}, which is related." if s.related_found else ""
        out.append(InterviewQuestion(
            question=f"This role uses {s.name}, which is not clearly on your resume.{related} How would you get productive with it in your first month?",
            category="gap", difficulty="medium", skill=s.name,
            why_asked=f"{s.name} is a required skill that is missing or only partially shown.",
            answer_hint="Be honest about your level, name transferable skills, and describe a concrete learning plan."))

    out.append(InterviewQuestion(
        question=f"Why are you interested in the {job.role} role, and which part of your background fits it best?",
        category="behavioral", difficulty="easy", skill=None, why_asked="Checks motivation and self-awareness.",
        answer_hint="Link two or three real strengths from your resume to the job's main responsibilities."))
    out.append(InterviewQuestion(
        question="Describe a time a project did not go as planned. What did you do and what did you learn?",
        category="behavioral", difficulty="medium", skill=None, why_asked="Tests resilience and communication.",
        answer_hint="Use STAR. Focus on your actions and what you changed afterwards."))
    return out[:15]


# ---------------------------------------------------------------------------
# Learning roadmap
# ---------------------------------------------------------------------------


def _item_for(skill: SkillItem) -> RoadmapItem:
    category = skill.category if skill.category in STEPS_BY_CATEGORY else "Other"
    base_weeks = WEEKS.get(skill.name, 4)
    estimated_hours = base_weeks * 8 * (0.5 if skill.status == "partial" else 1)
    if skill.importance == "preferred":
        estimated_hours *= 0.65
    if skill.category == "Soft Skills":
        estimated_hours *= 0.6
    hours = max(1, ceil(estimated_hours))
    weeks = round(hours / 8, 4)
    if skill.category == "Soft Skills":
        priority = "medium" if skill.importance == "required" else "low"
    elif skill.importance == "required":
        priority = "high" if skill.status == "missing" else "medium"
    else:
        priority = "low"
    resources: list[ResourceLink] = []
    if skill.name in DOCS:
        resources.append(ResourceLink(title=f"Official {skill.name} documentation", url=DOCS[skill.name]))
    category_resources = {
        "Languages": ("FreeCodeCamp learning paths", "https://www.freecodecamp.org/learn/"),
        "Frontend": ("MDN web development learning area", "https://developer.mozilla.org/en-US/docs/Learn"),
        "Backend": ("FreeCodeCamp backend development", "https://www.freecodecamp.org/learn/"),
        "Databases": ("SQLBolt interactive SQL lessons", "https://sqlbolt.com/"),
        "Cloud & DevOps": ("GitHub getting started guides", "https://docs.github.com/en/get-started"),
        "Data & ML": ("Kaggle Learn courses", "https://www.kaggle.com/learn"),
        "Tools": ("GitHub getting started guides", "https://docs.github.com/en/get-started"),
        "Concepts": ("roadmap.sh learning paths", "https://roadmap.sh/"),
        "Soft Skills": ("Atlassian Team Playbook", "https://www.atlassian.com/team-playbook"),
        "Other": ("FreeCodeCamp learning paths", "https://www.freecodecamp.org/learn/"),
    }
    title, url = category_resources[category]
    resources.append(ResourceLink(title=title, url=url))
    resources = list({resource.url: resource for resource in resources}.values())
    why = f"{skill.importance.capitalize()} skill that is {'missing from' if skill.status == 'missing' else 'only partly shown on'} your resume."
    if skill.related_found:
        why += f" You already show {', '.join(skill.related_found)}, so you can transfer some concepts."
    if skill.score_gain:
        why += f" Closing this gap could add about {skill.score_gain} points to your match score."
    objectives = [
        f"Explain the core concepts of {skill.name} and when they are useful.",
        f"Apply {skill.name} in a small, testable example.",
        f"Describe what you can demonstrate with {skill.name}; related skills are not the same as direct experience.",
    ]
    exercises = [
        f"Complete a beginner exercise that uses {skill.name}, then explain the result in your own words.",
        f"Extend a small example with one realistic edge case and test the behavior.",
        f"Review the implementation and document one trade-off or limitation.",
    ]
    completion_criteria = [
        f"Build and explain a working example that demonstrates {skill.name}.",
        "Complete the listed exercises and be able to reproduce the result.",
        "Add it to a resume only after you have evidence from completed work.",
    ]
    project_idea = PROJECT_IDEAS.get(category, PROJECT_IDEAS["Other"]).format(skill=skill.name)
    if skill.name == "System Design":
        objectives = ["Translate requirements into components and an architecture diagram.", "Design data storage and request flows, then evaluate scalability bottlenecks.", "Compare at least two designs and explain their trade-offs."]
        exercises = ["Diagram a URL shortener and trace its write/read paths.", "Estimate traffic and identify database, cache and availability constraints.", "Revise the design for one bottleneck and document the trade-off."]
        completion_criteria = ["Submit a component and data-flow diagram.", "Identify one scalability bottleneck and propose a mitigation.", "Compare two designs and record database and trade-off rationale."]
        project_idea = "Write an architecture brief with component and data-flow diagrams, a scaling plan, database choices and explicit trade-offs."
    elif skill.name == "FastAPI":
        objectives = ["Build CRUD endpoints with typed request and response models.", "Validate invalid inputs with Pydantic and return consistent errors.", "Protect routes with authentication and verify behavior with automated tests."]
        exercises = ["Implement create/read/update/delete routes for a small resource.", "Test valid, invalid and boundary payloads with the test client.", "Add an authenticated route and test allowed and denied access."]
        completion_criteria = ["Demonstrate CRUD endpoints with typed request and response models.", "Show tests for validation failures and successful requests.", "Demonstrate authentication behavior with passing allow/deny tests."]
        project_idea = "Build a tested CRUD API with Pydantic validation, authentication, documented errors and a reproducible README."
    elif skill.name == "Flask":
        objectives = ["Build route handlers and organize a small app with blueprints.", "Validate request data and configure the app through environment-specific settings.", "Test routes and error handlers with Flask's test client."]
        exercises = ["Create a blueprint with CRUD routes and a shared error handler.", "Test valid and invalid request payloads and status codes.", "Separate test configuration and verify the app factory setup."]
        completion_criteria = ["Demonstrate a tested app factory and blueprint structure.", "Show route tests for success, validation and error responses.", "Explain how environment-specific settings are applied."]
        project_idea = "Build a small Flask app with an app factory, blueprints, validated routes, consistent errors and route tests."
    elif skill.name == "NumPy":
        objectives = ["Use ndarrays, indexing, shapes and dtypes for numerical data.", "Apply broadcasting and vectorization to avoid unnecessary Python loops.", "Measure numerical results and memory/performance trade-offs."]
        exercises = ["Replace a loop with a vectorized array operation and compare outputs.", "Use broadcasting on arrays with different compatible shapes.", "Benchmark two implementations and explain memory use and precision."]
        completion_criteria = ["Demonstrate correct array shapes, dtypes and broadcast behavior.", "Compare vectorized and loop-based results on the same input.", "Document a performance or memory trade-off from measurement."]
        project_idea = "Create a tested numerical analysis notebook using NumPy arrays, vectorized operations, shape validation and a small performance comparison."
    elif skill.name == "Pandas":
        objectives = ["Clean DataFrames and handle missing or malformed values deliberately.", "Combine datasets with joins and summarize them with groupby operations.", "Validate tabular results and explain data-quality decisions."]
        exercises = ["Clean a public dataset and report missing-value handling.", "Join two tables and verify row counts and key uniqueness.", "Build a groupby summary and test expected totals and null behavior."]
        completion_criteria = ["Produce a repeatable DataFrame cleaning and join workflow.", "Validate join cardinality and grouped totals with checks.", "Document how missing values and malformed records were handled."]
        project_idea = "Build a reproducible data-cleaning report using DataFrames, joins, groupby summaries and explicit data-quality checks."
    elif skill.name == "TensorFlow":
        objectives = ["Represent inputs with tensors and build a Keras model.", "Train a model with a fixed validation split and track suitable metrics.", "Evaluate failure cases and describe overfitting or deployment trade-offs."]
        exercises = ["Build and train a small Keras model on a documented dataset.", "Compare a baseline with one changed architecture or training setting.", "Inspect validation metrics and examples where predictions fail."]
        completion_criteria = ["Run a reproducible TensorFlow/Keras baseline and training pass.", "Report metrics on a held-out validation split.", "Explain one failure case and a limitation of the model."]
        project_idea = "Create a reproducible TensorFlow/Keras training notebook with a baseline, validation metrics and error analysis."
    elif skill.name == "PyTorch":
        objectives = ["Build a model with nn.Module and understand autograd gradients.", "Use Dataset/DataLoader and write a clear training and validation loop.", "Evaluate metrics and inspect model errors with reproducible settings."]
        exercises = ["Implement a small nn.Module and verify its forward output shapes.", "Train with DataLoader and track loss on separate training and validation data.", "Compare a baseline run with one controlled training change."]
        completion_criteria = ["Demonstrate a working nn.Module and explain its forward pass.", "Run separate training and validation loops with recorded metrics.", "Reproduce a baseline and explain one controlled experiment."]
        project_idea = "Build a reproducible PyTorch training project with nn.Module, DataLoader, a validation loop and error analysis."
    elif skill.name == "Hugging Face":
        objectives = ["Load a transformer and tokenizer and inspect tokenization behavior.", "Fine-tune a small model or use a trainer on a clearly scoped dataset.", "Evaluate with suitable metrics and document limitations and reproducibility."]
        exercises = ["Tokenize sample inputs and compare truncation and padding settings.", "Run a small fine-tuning experiment with a fixed validation split.", "Compare baseline and tuned model metrics and inspect failure cases."]
        completion_criteria = ["Explain tokenizer and model choices in a reproducible notebook.", "Report baseline and tuned results on a held-out split.", "Document evaluation metrics and one model limitation."]
        project_idea = "Create a reproducible transformer evaluation notebook covering tokenization, a small fine-tune, metrics and error analysis."
    elif skill.name == "Docker":
        objectives = ["Write a Dockerfile that builds a reproducible application image.", "Explain the distinction between images, containers, layers and volumes.", "Run a multi-service development setup with Docker Compose."]
        exercises = ["Build and inspect a small image, then run it with configured ports.", "Persist data with a volume and verify container recreation behavior.", "Use Compose to run an app and its dependency, then inspect service logs."]
        completion_criteria = ["Build and run the app from a documented Dockerfile.", "Explain image/container behavior and demonstrate a persistent volume.", "Start the app and dependency using Docker Compose from a clean checkout."]
        project_idea = "Containerize an existing small application with a documented Dockerfile, Compose services, health checks and persistent data where needed."
    elif skill.name == "AWS":
        objectives = ["Choose AWS compute, storage and networking services for a small workload.", "Use least-privilege IAM and externalized configuration for deployment.", "Deploy and verify an application while monitoring cost and health."]
        exercises = ["Map a small app to AWS services and document its request/data flow.", "Create a scoped IAM role and verify its access boundaries.", "Deploy a test service, check health and logs, then document teardown."]
        completion_criteria = ["Explain service choices and the application data flow.", "Demonstrate scoped access rather than broad credentials.", "Verify deployment health and document cleanup steps."]
        project_idea = "Deploy an existing small app to AWS with documented service choices, scoped IAM, health checks and cleanup instructions."
    elif skill.name == "LLMs & GenAI":
        objectives = ["Design prompts with clear instructions and test cases.", "Generate and retrieve embeddings from a small document collection.", "Build a retrieval-augmented generation flow and evaluate groundedness and retrieval quality."]
        exercises = ["Compare prompt variants against a fixed set of representative inputs.", "Create embeddings and measure retrieval results for known queries.", "Evaluate a small RAG pipeline for relevance, unsupported claims and failure cases."]
        completion_criteria = ["Provide a fixed evaluation set and prompt comparison results.", "Show relevant retrieval results for known queries.", "Document groundedness checks and observed RAG failure cases."]
        project_idea = "Build a small, cited RAG assistant with a fixed evaluation set, retrieval metrics and documented failure cases."
    elif skill.name == "Teamwork":
        objectives = ["Use branches and pull requests to coordinate changes safely.", "Give specific, respectful code-review feedback and respond to review notes.", "Communicate task status, blockers and handoffs clearly."]
        exercises = ["Practise a branch-to-pull-request workflow with a clear change description.", "Review a peer change for correctness, tests and maintainability.", "Write a concise handoff covering completed work and open questions."]
        completion_criteria = ["Open a pull request with a concise change description.", "Give actionable review feedback and respond to review comments.", "Complete an accurate handoff of work and open questions."]
        project_idea = "Contribute a reviewed change to a team or open-source project and document the collaboration workflow without claiming unverified results."
    elif skill.name == "Leadership":
        objectives = ["Define a small project goal, scope and ownership boundaries.", "Plan work into milestones and make decisions using explicit criteria.", "Review progress, surface risks and communicate decision rationale."]
        exercises = ["Create a lightweight plan with tasks, dependencies and owners.", "Compare two implementation choices and record the rationale.", "Run a retrospective that identifies one actionable improvement."]
        completion_criteria = ["Produce a scoped milestone plan with dependencies and ownership.", "Record a decision with explicit options and criteria.", "Identify one retrospective action and document its follow-through."]
        project_idea = "Prepare a project decision log and milestone plan for a real or learning project, using only actions you actually performed."
    return RoadmapItem(
        skill=skill.name, category=skill.category, priority=priority, estimated_weeks=weeks, estimated_hours=hours, why=why,  # type: ignore[arg-type]
        objectives=objectives,
        steps=[s.format(skill=skill.name) for s in STEPS_BY_CATEGORY[category]],
        exercises=exercises,
        completion_criteria=completion_criteria,
        resources=resources, project_idea=project_idea,
        score_gain=skill.score_gain)


def build_roadmap(skills: list[SkillItem], overrides: dict[str, RoadmapItem] | None = None) -> Roadmap:
    gaps = [s for s in skills if s.status != "matched"]
    rank = {"high": 0, "medium": 1, "low": 2}
    entries: list[tuple[RoadmapItem, bool]] = []
    for s in gaps:
        item = _item_for(s)
        override = overrides.get(s.name.lower()) if overrides else None
        if override:
            item = item.model_copy(update={
                "why": override.why or item.why,
                "steps": override.steps or item.steps,
                "project_idea": override.project_idea or item.project_idea,
            })
        entries.append((item, s.category == "Soft Skills"))
    entries.sort(key=lambda e: (rank[e[0].priority], e[1], -e[0].score_gain, e[0].estimated_weeks))
    return assemble_roadmap([e[0] for e in entries])


def assemble_roadmap(items: list[RoadmapItem]) -> Roadmap:
    if not items:
        return Roadmap(headline="No skill gaps detected for this role. Focus on interview practice and polishing project write-ups.", total_weeks=0, phases=[])
    fundamentals = [i for i in items if i.category in {"Languages", "Concepts", "Databases"}]
    technical_items = [i for i in items if i not in fundamentals]
    phases = [
        RoadmapPhase(
            name="Phase 1: Core fundamentals",
            focus="Establish foundations for missing or partially matched core concepts.",
            weeks=0,
            items=[],
            actions=["Start with the listed objectives and exercises for foundational gaps."],
            objectives=["Build prerequisite understanding for core job-related skills."],
            tasks=["Follow the learning steps and exercises on each foundational skill card."],
            outcomes=["Meet the completion criteria on every foundational skill card."],
        ),
        RoadmapPhase(
            name="Phase 2: Technical skill development",
            focus="Build practical capability in the remaining job-related skill gaps.",
            weeks=0,
            items=technical_items,
            actions=["Use each skill card's objectives, learning steps and exercises in order."],
            objectives=["Apply job-relevant technical concepts in increasing depth."],
            tasks=["Work through each technical skill card's exercises and proof project."],
            outcomes=["Meet the completion criteria on every technical skill card."],
        ),
        RoadmapPhase(
            name="Phase 3: Practical implementation",
            focus="Complete each skill's proof project within that skill's allocated hours; this phase adds no duplicate study hours.",
            weeks=0,
            items=[],
            actions=["Use each skill card's proof project as the implementation for that skill."],
            objectives=["Connect practice to a reviewable project for each identified gap."],
            tasks=["Complete the linked proof projects within the study hours assigned to their skills."],
            outcomes=["Produce reviewable project evidence for each skill without adding separate schedule hours."],
        ),
        RoadmapPhase(
            name="Phase 4: Portfolio and interview preparation",
            focus="Prepare truthful evidence within skill estimates; portfolio and interview preparation are not counted twice.",
            weeks=0,
            items=[],
            actions=["Use the completion criteria on each skill card to prepare truthful interview examples."],
            objectives=["Prepare accurate evidence of learning and a clear explanation of each proof project."],
            tasks=["Rehearse one concise walkthrough per completed skill project."],
            outcomes=["Explain project purpose, personal contribution, one design choice, and one limitation truthfully."],
        ),
    ]
    total = sum(i.estimated_weeks for i in items)
    phases[0] = phases[0].model_copy(update={"items": fundamentals, "weeks": sum(i.estimated_weeks for i in fundamentals)})
    phases[1] = phases[1].model_copy(update={"items": technical_items, "weeks": sum(i.estimated_weeks for i in technical_items)})
    return Roadmap(
        headline=f"About {total} weeks at roughly 8 hours per week to work through the identified skill gaps. Portfolio and interview activities are included in those skill estimates.",
        total_weeks=total, hours_per_week=8, phases=phases)
