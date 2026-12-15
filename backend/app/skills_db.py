"""Curated skills taxonomy used by the local engine and for grounding AI output."""
from __future__ import annotations

import re

# (name, category, aliases, related skills that earn partial credit, default learning weeks)
_RAW: list[tuple[str, str, list[str], list[str], int]] = [
    # Languages
    ("Python", "Languages", ["python", "python3"], ["Java", "JavaScript", "R"], 6),
    ("Java", "Languages", ["java"], ["C#", "Kotlin", "C++"], 8),
    ("JavaScript", "Languages", ["javascript", "ecmascript", "es6", "vanilla js"], ["TypeScript", "Node.js"], 6),
    ("TypeScript", "Languages", ["typescript"], ["JavaScript"], 3),
    ("C++", "Languages", ["c++", "cpp"], ["C", "Java", "Rust"], 8),
    ("C", "Languages", ["c programming", "c language", "ansi c"], ["C++"], 8),
    ("C#", "Languages", ["c#", "csharp"], ["Java", ".NET"], 8),
    (".NET", "Backend", [".net", "dotnet", "asp.net", ".net core"], ["C#", "Java"], 6),
    ("Go", "Languages", ["golang", "go language"], ["Rust", "Java"], 6),
    ("Rust", "Languages", ["rust"], ["C++", "Go"], 10),
    ("Kotlin", "Languages", ["kotlin"], ["Java"], 4),
    ("Swift", "Languages", ["swift", "swiftui"], ["Kotlin"], 6),
    ("SQL", "Databases", ["sql", "t-sql", "pl/sql", "plsql"], ["MySQL", "PostgreSQL"], 4),
    ("R", "Languages", ["r programming", "rstudio", "ggplot2"], ["Python"], 6),
    ("Bash", "Languages", ["bash", "shell scripting", "zsh"], ["Linux"], 2),
    ("PHP", "Languages", ["php", "laravel"], ["JavaScript"], 6),
    ("Ruby", "Languages", ["ruby", "ruby on rails", "rails"], ["Python"], 6),
    ("Scala", "Languages", ["scala"], ["Java"], 8),
    ("MATLAB", "Languages", ["matlab"], ["Python"], 4),
    ("HTML", "Frontend", ["html", "html5"], [], 2),
    ("CSS", "Frontend", ["css", "css3", "sass", "scss"], ["Tailwind CSS", "Bootstrap"], 3),
    # Frontend
    ("React", "Frontend", ["react", "reactjs", "react.js"], ["Next.js", "Vue.js", "Angular"], 5),
    ("Next.js", "Frontend", ["next.js", "nextjs"], ["React"], 3),
    ("Angular", "Frontend", ["angular", "angularjs"], ["React", "TypeScript"], 6),
    ("Vue.js", "Frontend", ["vue", "vue.js", "vuejs"], ["React"], 5),
    ("Tailwind CSS", "Frontend", ["tailwind", "tailwindcss", "tailwind css"], ["CSS", "Bootstrap"], 2),
    ("Bootstrap", "Frontend", ["bootstrap"], ["CSS", "Tailwind CSS"], 2),
    ("Redux", "Frontend", ["redux", "redux toolkit", "zustand"], ["React"], 2),
    ("Responsive Design", "Frontend", ["responsive design", "responsive web", "mobile-first"], ["CSS"], 2),
    # Backend
    ("Node.js", "Backend", ["node.js", "nodejs", "node js", "express.js", "expressjs"], ["JavaScript"], 5),
    ("FastAPI", "Backend", ["fastapi"], ["Flask", "Django"], 3),
    ("Flask", "Backend", ["flask"], ["FastAPI", "Django"], 3),
    ("Django", "Backend", ["django"], ["Flask", "FastAPI"], 5),
    ("Spring Boot", "Backend", ["spring boot", "spring framework"], ["Java"], 6),
    ("REST APIs", "Backend", ["rest", "restful", "rest api", "rest apis", "api development"], ["GraphQL"], 3),
    ("GraphQL", "Backend", ["graphql"], ["REST APIs"], 3),
    ("Microservices", "Backend", ["microservices", "microservice"], ["REST APIs", "Docker"], 5),
    ("gRPC", "Backend", ["grpc"], ["REST APIs"], 3),
    ("Authentication", "Backend", ["jwt", "oauth", "oauth2", "authentication", "authorization"], [], 2),
    # Databases
    ("PostgreSQL", "Databases", ["postgresql", "postgres"], ["MySQL", "SQL"], 3),
    ("MySQL", "Databases", ["mysql", "mariadb"], ["PostgreSQL", "SQL"], 3),
    ("MongoDB", "Databases", ["mongodb", "mongo"], ["NoSQL", "Firebase"], 3),
    ("NoSQL", "Databases", ["nosql"], ["MongoDB"], 3),
    ("Redis", "Databases", ["redis"], ["MongoDB"], 2),
    ("SQLite", "Databases", ["sqlite"], ["SQL"], 1),
    ("Elasticsearch", "Databases", ["elasticsearch", "elastic search", "opensearch"], [], 4),
    ("Firebase", "Databases", ["firebase", "firestore"], ["MongoDB"], 3),
    ("DynamoDB", "Databases", ["dynamodb"], ["MongoDB", "NoSQL"], 3),
    ("Snowflake", "Databases", ["snowflake"], ["SQL"], 3),
    ("Database Design", "Databases", ["database design", "schema design", "data modeling", "data modelling", "normalization", "dbms"], ["SQL"], 4),
    # Cloud & DevOps
    ("AWS", "Cloud & DevOps", ["aws", "amazon web services", "ec2", "s3"], ["GCP", "Azure"], 6),
    ("GCP", "Cloud & DevOps", ["gcp", "google cloud"], ["AWS", "Azure"], 6),
    ("Azure", "Cloud & DevOps", ["azure"], ["AWS", "GCP"], 6),
    ("Docker", "Cloud & DevOps", ["docker", "dockerfile", "containerization", "containers"], ["Kubernetes"], 3),
    ("Kubernetes", "Cloud & DevOps", ["kubernetes", "k8s"], ["Docker"], 6),
    ("CI/CD", "Cloud & DevOps", ["ci/cd", "cicd", "continuous integration", "continuous deployment", "github actions", "jenkins", "gitlab ci"], [], 3),
    ("Terraform", "Cloud & DevOps", ["terraform", "infrastructure as code"], ["AWS"], 4),
    ("Linux", "Cloud & DevOps", ["linux", "ubuntu", "unix"], ["Bash"], 3),
    ("Git", "Tools", ["git", "git scm", "version control"], ["GitHub", "GitLab"], 1),
    ("GitHub", "Tools", ["github", "github.com", "git hub"], ["Git"], 2),
    ("GitLab", "Tools", ["gitlab", "gitlab.com", "git lab"], ["Git"], 2),
    ("Nginx", "Cloud & DevOps", ["nginx"], ["Linux"], 2),
    ("Monitoring", "Cloud & DevOps", ["prometheus", "grafana", "monitoring", "observability", "datadog"], [], 3),
    # Data & ML
    ("Machine Learning", "Data & ML", ["machine learning", "ml"], ["Deep Learning", "Statistics", "scikit-learn"], 10),
    ("Deep Learning", "Data & ML", ["deep learning", "neural network", "neural networks", "cnn", "rnn", "lstm", "transformers"], ["Machine Learning", "TensorFlow", "PyTorch"], 10),
    ("NLP", "Data & ML", ["nlp", "natural language processing", "text mining"], ["Machine Learning", "LLMs & GenAI"], 8),
    ("Computer Vision", "Data & ML", ["computer vision", "opencv", "image classification", "object detection"], ["Deep Learning"], 8),
    ("TensorFlow", "Data & ML", ["tensorflow", "keras"], ["PyTorch", "Deep Learning"], 6),
    ("PyTorch", "Data & ML", ["pytorch"], ["TensorFlow", "Deep Learning"], 6),
    ("scikit-learn", "Data & ML", ["scikit-learn", "sklearn", "scikit learn"], ["Machine Learning"], 4),
    ("Pandas", "Data & ML", ["pandas"], ["NumPy", "Data Analysis"], 3),
    ("NumPy", "Data & ML", ["numpy"], ["Pandas"], 2),
    ("Data Analysis", "Data & ML", ["data analysis", "data analytics", "exploratory data analysis", "eda"], ["Pandas", "SQL", "Statistics"], 5),
    ("Data Visualization", "Data & ML", ["data visualization", "data visualisation", "matplotlib", "seaborn", "tableau", "power bi", "plotly"], [], 3),
    ("LLMs & GenAI", "Data & ML", ["llm", "llms", "large language model", "large language models", "generative ai", "genai", "langchain", "prompt engineering", "rag"], ["NLP", "Machine Learning"], 5),
    ("Statistics", "Data & ML", ["statistics", "statistical analysis", "hypothesis testing"], [], 6),
    ("Apache Spark", "Data & ML", ["spark", "pyspark", "apache spark"], [], 6),
    ("Airflow", "Data & ML", ["airflow", "apache airflow"], ["ETL"], 3),
    ("ETL", "Data & ML", ["etl", "elt", "data pipeline", "data pipelines"], ["SQL", "Airflow"], 4),
    ("Kafka", "Data & ML", ["kafka", "apache kafka"], [], 4),
    ("Hugging Face", "Data & ML", ["hugging face", "huggingface"], ["NLP", "PyTorch"], 3),
    ("MLOps", "Data & ML", ["mlops", "mlflow", "model deployment"], ["Docker", "Machine Learning"], 5),
    # Tools & concepts
    ("Agile", "Tools", ["agile", "scrum", "kanban", "sprint", "sprints"], [], 1),
    ("Testing", "Tools", ["unit testing", "pytest", "jest", "integration testing", "test-driven", "tdd", "junit", "selenium", "automated testing"], [], 3),
    ("Postman", "Tools", ["postman", "swagger", "openapi"], ["REST APIs"], 1),
    ("Jira", "Tools", ["jira"], ["Agile"], 1),
    ("Figma", "Tools", ["figma"], [], 2),
    ("System Design", "Concepts", ["system design", "distributed systems", "scalability", "high availability"], ["Microservices"], 8),
    ("Data Structures & Algorithms", "Concepts", ["data structures", "algorithms", "data structures and algorithms", "data structures & algorithms", "algorithms and data structures", "data structures algorithms", "dsa"], [], 10),
    ("OOP", "Concepts", ["oop", "object-oriented", "object oriented"], [], 3),
    ("Design Patterns", "Concepts", ["design patterns"], ["OOP"], 4),
    ("Security", "Concepts", ["cybersecurity", "owasp", "application security", "secure coding"], ["Authentication"], 4),
    # Soft skills
    ("Communication", "Soft Skills", ["communication", "communicator", "stakeholder management"], [], 2),
    ("Leadership", "Soft Skills", ["leadership", "led a team", "team lead", "mentoring", "mentorship"], [], 4),
    ("Teamwork", "Soft Skills", ["teamwork", "collaboration", "collaborative", "collaborate", "collaborated", "cross-functional"], [], 2),
    ("Problem Solving", "Soft Skills", ["problem solving", "problem-solving", "analytical thinking"], [], 2),
]

DOCS: dict[str, str] = {
    "Python": "https://docs.python.org/3/tutorial/",
    "JavaScript": "https://developer.mozilla.org/en-US/docs/Web/JavaScript",
    "TypeScript": "https://www.typescriptlang.org/docs/",
    "React": "https://react.dev/learn",
    "Next.js": "https://nextjs.org/docs",
    "Angular": "https://angular.dev/overview",
    "Vue.js": "https://vuejs.org/guide/introduction.html",
    "Tailwind CSS": "https://tailwindcss.com/docs",
    "Node.js": "https://nodejs.org/en/learn",
    "FastAPI": "https://fastapi.tiangolo.com/tutorial/",
    "Flask": "https://flask.palletsprojects.com/",
    "Django": "https://docs.djangoproject.com/en/stable/intro/tutorial01/",
    "Spring Boot": "https://spring.io/guides",
    "GraphQL": "https://graphql.org/learn/",
    "PostgreSQL": "https://www.postgresql.org/docs/current/tutorial.html",
    "MySQL": "https://dev.mysql.com/doc/",
    "MongoDB": "https://www.mongodb.com/docs/manual/",
    "Redis": "https://redis.io/docs/",
    "AWS": "https://aws.amazon.com/getting-started/",
    "GCP": "https://cloud.google.com/docs",
    "Azure": "https://learn.microsoft.com/en-us/azure/",
    "Docker": "https://docs.docker.com/get-started/",
    "Kubernetes": "https://kubernetes.io/docs/tutorials/",
    "CI/CD": "https://docs.github.com/en/actions",
    "Terraform": "https://developer.hashicorp.com/terraform/tutorials",
    "Git": "https://git-scm.com/book/en/v2",
    "Linux": "https://linuxjourney.com/",
    "scikit-learn": "https://scikit-learn.org/stable/user_guide.html",
    "TensorFlow": "https://www.tensorflow.org/tutorials",
    "PyTorch": "https://pytorch.org/tutorials/",
    "Pandas": "https://pandas.pydata.org/docs/user_guide/10min.html",
    "NumPy": "https://numpy.org/doc/stable/user/absolute_beginners.html",
    "Apache Spark": "https://spark.apache.org/docs/latest/",
    "Airflow": "https://airflow.apache.org/docs/",
    "Kafka": "https://kafka.apache.org/documentation/",
    "Hugging Face": "https://huggingface.co/learn",
    "Testing": "https://docs.pytest.org/",
    "Tailwind": "https://tailwindcss.com/docs",
    "Elasticsearch": "https://www.elastic.co/guide/index.html",
    "Rust": "https://doc.rust-lang.org/book/",
    "Go": "https://go.dev/tour/",
    "Kotlin": "https://kotlinlang.org/docs/getting-started.html",
}

PROJECT_IDEAS: dict[str, str] = {
    "Languages": "Rebuild a past project in {skill}, then add unit tests and a short README that explains your design choices.",
    "Frontend": "Build a small responsive dashboard with {skill} that consumes a public API and handles loading and error states.",
    "Backend": "Build a CRUD API with {skill}, add authentication, input validation and automated tests, then deploy it.",
    "Databases": "Design a schema for a small app, load sample data into {skill}, and write queries with indexes you can explain.",
    "Cloud & DevOps": "Deploy one of your existing projects using {skill} and document the pipeline in your README.",
    "Data & ML": "Pick a Kaggle or public dataset and complete an end-to-end {skill} notebook with a clear problem statement and evaluation.",
    "Tools": "Use {skill} on a team or personal project for two weeks and document your workflow.",
    "Concepts": "Write a short design doc that applies {skill} to a system you have already built, including trade-offs.",
    "Soft Skills": "Lead a small project or study group, keep notes on decisions, and prepare two concrete stories to share.",
    "Other": "Build one small, real project that uses {skill} and publish it on GitHub.",
}

STEPS_BY_CATEGORY: dict[str, list[str]] = {
    "Languages": ["Work through the official tutorial for {skill}.", "Solve 20 to 30 practice problems using {skill}.", "Rebuild one earlier project in {skill} and publish it."],
    "Frontend": ["Learn the core concepts of {skill} from its official docs.", "Build two small interfaces and make them responsive.", "Add {skill} work to your portfolio with a live demo link."],
    "Backend": ["Read the official {skill} guide and run the examples.", "Build a small API with validation, errors and tests.", "Deploy it and describe the architecture in the README."],
    "Databases": ["Install {skill} locally and practise core queries.", "Model a real schema with keys and indexes.", "Measure one query before and after adding an index."],
    "Cloud & DevOps": ["Complete the beginner tutorial for {skill}.", "Deploy one existing project using {skill}.", "Document the setup so others can reproduce it."],
    "Data & ML": ["Learn the fundamentals of {skill} with a guided course.", "Complete one end-to-end project on a public dataset.", "Write up the problem, method and results in a notebook."],
    "Tools": ["Complete the quickstart for {skill}.", "Use it in a real project for two weeks.", "Note the workflow you followed."],
    "Concepts": ["Study the core ideas behind {skill} from one trusted book or course.", "Apply them to a project you already built.", "Practise explaining the trade-offs out loud."],
    "Soft Skills": ["Pick one recent project and write the story using the STAR format.", "Practise explaining it to a friend in under two minutes.", "Collect feedback and refine it."],
    "Other": ["Find the official documentation for {skill}.", "Complete one beginner tutorial.", "Apply it in a small project."],
}

# ---------------------------------------------------------------------------
# Lookup structures
# ---------------------------------------------------------------------------

_LOOKBEHIND = r"(?<![A-Za-z0-9+#])"
_LOOKAHEAD = r"(?![A-Za-z0-9+#])"

CATEGORY: dict[str, str] = {}
RELATED: dict[str, list[str]] = {}
WEEKS: dict[str, int] = {}
ALIAS_INDEX: dict[str, str] = {}
PATTERNS: dict[str, re.Pattern[str]] = {}

for _name, _cat, _aliases, _related, _weeks in _RAW:
    CATEGORY[_name] = _cat
    RELATED[_name] = _related
    WEEKS[_name] = _weeks
    _all = {a.lower() for a in _aliases} | {_name.lower()}
    for _a in _all:
        ALIAS_INDEX.setdefault(_a, _name)
    _alt = "|".join(re.escape(a) for a in sorted(_all, key=len, reverse=True))
    PATTERNS[_name] = re.compile(f"{_LOOKBEHIND}(?:{_alt}){_LOOKAHEAD}", re.IGNORECASE)

SKILL_WORDS: set[str] = {w for alias in ALIAS_INDEX for w in re.split(r"[^a-z]+", alias) if len(w) > 2}
ALL_SKILLS: list[str] = [r[0] for r in _RAW]


def canonical_skill(name: str) -> str | None:
    """Map any alias (e.g. 'Postgres', 'React.js') to its canonical skill name."""
    return ALIAS_INDEX.get(name.strip().lower())


def find_skills(text: str) -> dict[str, int]:
    """Return {skill: occurrences} for every taxonomy skill present in text."""
    found: dict[str, int] = {}
    for skill, pattern in PATTERNS.items():
        count = len(pattern.findall(text))
        if count:
            found[skill] = count
    return found


def skill_in_text(skill: str, text: str) -> bool:
    pattern = PATTERNS.get(skill)
    if pattern is None:
        canon = canonical_skill(skill)
        pattern = PATTERNS.get(canon) if canon else None
    if pattern is None:
        return re.search(rf"(?<![A-Za-z0-9]){re.escape(skill)}(?![A-Za-z0-9])", text, re.IGNORECASE) is not None
    return pattern.search(text) is not None
