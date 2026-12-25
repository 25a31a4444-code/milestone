from __future__ import annotations

from typing import Any, Dict, List

# Real, widely established skill learning resources (official docs & free reputable platforms)
LEARNING_RESOURCES: Dict[str, Dict[str, Any]] = {
    "Python": {"title": "Official Python Tutorial", "url": "https://docs.python.org/3/tutorial/", "hours": 20},
    "JavaScript": {"title": "MDN JavaScript Guide", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "hours": 24},
    "TypeScript": {"title": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/handbook/intro.html", "hours": 14},
    "React": {"title": "React Official Docs (Learn)", "url": "https://react.dev/learn", "hours": 22},
    "HTML": {"title": "MDN Learn Web Development — HTML", "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content", "hours": 8},
    "CSS": {"title": "MDN Learn Web Development — CSS", "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics", "hours": 14},
    "Tailwind CSS": {"title": "Tailwind CSS Docs", "url": "https://tailwindcss.com/docs", "hours": 8},
    "Node.js": {"title": "Node.js Learn", "url": "https://nodejs.org/en/learn/getting-started/introduction-to-nodejs", "hours": 16},
    "FastAPI": {"title": "FastAPI Official Tutorial", "url": "https://fastapi.tiangolo.com/tutorial/", "hours": 12},
    "SQL": {"title": "SQLBolt Interactive Lessons", "url": "https://sqlbolt.com/", "hours": 10},
    "PostgreSQL": {"title": "PostgreSQL Tutorial", "url": "https://www.postgresql.org/docs/current/tutorial.html", "hours": 14},
    "Git": {"title": "Pro Git Book", "url": "https://git-scm.com/book/en/v2", "hours": 8},
    "REST APIs": {"title": "MDN Overview of HTTP & APIs", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview", "hours": 8},
    "Data Structures": {"title": "roadmap.sh — Computer Science", "url": "https://roadmap.sh/computer-science", "hours": 40},
    "Algorithms": {"title": "CS50x — Harvard OpenCourseWare", "url": "https://cs50.harvard.edu/x/", "hours": 40},
    "Docker": {"title": "Docker Official Get Started", "url": "https://docs.docker.com/get-started/", "hours": 12},
    "Kubernetes": {"title": "Kubernetes Basics Tutorial", "url": "https://kubernetes.io/docs/tutorials/kubernetes-basics/", "hours": 18},
    "Linux": {"title": "Linux Journey", "url": "https://linuxjourney.com/", "hours": 16},
    "AWS": {"title": "AWS Skill Builder (Free Tier)", "url": "https://skillbuilder.aws/", "hours": 20},
    "CI/CD": {"title": "GitHub Actions Documentation", "url": "https://docs.github.com/en/actions", "hours": 10},
    "Terraform": {"title": "HashiCorp Terraform Tutorials", "url": "https://developer.hashicorp.com/terraform/tutorials", "hours": 14},
    "NumPy": {"title": "NumPy Quickstart", "url": "https://numpy.org/doc/stable/user/quickstart.html", "hours": 10},
    "Pandas": {"title": "Kaggle Learn — Pandas", "url": "https://www.kaggle.com/learn/pandas", "hours": 10},
    "Statistics": {"title": "Khan Academy — Statistics & Probability", "url": "https://www.khanacademy.org/math/statistics-probability", "hours": 24},
    "Scikit-learn": {"title": "Scikit-learn User Guide", "url": "https://scikit-learn.org/stable/user_guide.html", "hours": 22},
    "Machine Learning": {"title": "Kaggle Learn — Intro to ML", "url": "https://www.kaggle.com/learn/intro-to-machine-learning", "hours": 16},
    "Deep Learning": {"title": "PyTorch Official Tutorials", "url": "https://pytorch.org/tutorials/", "hours": 30},
    "PyTorch": {"title": "PyTorch Official Tutorials", "url": "https://pytorch.org/tutorials/", "hours": 24},
    "NLP": {"title": "Hugging Face NLP Course", "url": "https://huggingface.co/learn/nlp-course", "hours": 25},
    "LLMs": {"title": "Hugging Face LLM Course", "url": "https://huggingface.co/learn/llm-course", "hours": 20},
    "Data Visualization": {"title": "Kaggle Learn — Data Visualization", "url": "https://www.kaggle.com/learn/data-visualization", "hours": 8},
    "Excel": {"title": "Microsoft Excel Training", "url": "https://support.microsoft.com/en-us/excel", "hours": 10},
    "Tableau": {"title": "Tableau Public Resources", "url": "https://www.tableau.com/learn/training", "hours": 12},
    "Power BI": {"title": "Microsoft Learn — Power BI", "url": "https://learn.microsoft.com/en-us/training/powerplatform/power-bi/", "hours": 12},
    "Networking": {"title": "Cloudflare Learning Center — Networking", "url": "https://www.cloudflare.com/learning/network-layer/what-is-the-network-layer/", "hours": 16},
    "Cybersecurity": {"title": "TryHackMe Pre-Security Path", "url": "https://tryhackme.com/path/outline/presecurity", "hours": 24},
    "OWASP": {"title": "OWASP Top 10", "url": "https://owasp.org/www-project-top-ten/", "hours": 10},
    "Cryptography": {"title": "Stanford Cryptography (Coursera audit)", "url": "https://www.coursera.org/learn/crypto", "hours": 20},
    "Testing": {"title": "pytest Official Documentation", "url": "https://docs.pytest.org/en/stable/getting-started.html", "hours": 8},
    "System Design": {"title": "System Design Primer (GitHub)", "url": "https://github.com/donnemartin/system-design-primer", "hours": 28},
    "Flutter": {"title": "Flutter Official Codelabs", "url": "https://docs.flutter.dev/codelabs", "hours": 20},
    "React Native": {"title": "React Native Official Docs", "url": "https://reactnative.dev/docs/getting-started", "hours": 20},
    "Kotlin": {"title": "Kotlin Official Docs", "url": "https://kotlinlang.org/docs/home.html", "hours": 18},
    "Swift": {"title": "Swift Official Tour", "url": "https://docs.swift.org/swift-book/documentation/the-swift-programming-language/guidedtour/", "hours": 18},
    "Product Strategy": {"title": "Atlassian Agile & Product Guides", "url": "https://www.atlassian.com/agile/product-management", "hours": 12},
    "User Research": {"title": "Nielsen Norman Group Articles", "url": "https://www.nngroup.com/articles/", "hours": 12},
    "Figma": {"title": "Figma Learn Design", "url": "https://help.figma.com/hc/en-us/categories/360002051613-Get-started", "hours": 10},
    "C++": {"title": "learncpp.com", "url": "https://www.learncpp.com/", "hours": 30},
    "Java": {"title": "Official Java Tutorials", "url": "https://dev.java/learn/", "hours": 26},
    "MongoDB": {"title": "MongoDB University (Free)", "url": "https://learn.mongodb.com/", "hours": 12},
    "Redis": {"title": "Redis University (Free)", "url": "https://university.redis.io/", "hours": 8},
    "GraphQL": {"title": "GraphQL Official Learn", "url": "https://graphql.org/learn/", "hours": 10},
    "Prompt Engineering": {"title": "Google AI for Developers — Prompting Guide", "url": "https://ai.google.dev/gemini-api/docs/prompting-strategies", "hours": 6},
    "MLOps": {"title": "Made With ML — MLOps Guide", "url": "https://madewithml.com/", "hours": 24},
    "TensorFlow": {"title": "TensorFlow Official Tutorials", "url": "https://www.tensorflow.org/tutorials", "hours": 24},
    "R": {"title": "R for Data Science (Online Book)", "url": "https://r4ds.hadley.nz/", "hours": 20},
    "UI/UX": {"title": "Google Material Design 3 Guidelines", "url": "https://m3.material.io/", "hours": 12},
    "Monitoring": {"title": "Prometheus Documentation", "url": "https://prometheus.io/docs/introduction/overview/", "hours": 10},
}


CAREER_ROLES: List[Dict[str, Any]] = [
    {
        "id": "software-engineer",
        "title": "Software Engineer",
        "family": "Software Engineering",
        "description": "Designs, builds, tests, and maintains reliable software applications, APIs, and distributed backend services using strong data structures, algorithms, and engineering fundamentals.",
        "required_skills": ["Python", "Java", "Data Structures", "Algorithms", "SQL", "Git", "REST APIs", "Testing"],
        "bonus_skills": ["C++", "Docker", "System Design", "Linux", "CI/CD"],
        "degrees": ["B.Tech", "B.E.", "B.Sc", "M.Tech", "MCA", "Computer Science", "Information Technology", "Electronics"],
        "interests": ["software engineering", "algorithms", "backend", "systems", "problem solving"],
        "suggested_projects": [
            "Build a RESTful task & notification API with authentication, pagination, and automated pytest coverage.",
            "Implement a URL shortener or rate-limiter service backed by PostgreSQL/Redis with benchmarks.",
        ],
    },
    {
        "id": "frontend-developer",
        "title": "Frontend Developer",
        "family": "Web Development",
        "description": "Crafts fast, accessible, responsive web interfaces with modern JavaScript, TypeScript, React, component design systems, and state management.",
        "required_skills": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Git", "REST APIs"],
        "bonus_skills": ["Tailwind CSS", "UI/UX", "Figma", "Testing", "GraphQL"],
        "degrees": ["B.Tech", "B.E.", "B.Sc", "BCA", "MCA", "Computer Science", "Information Technology", "Design"],
        "interests": ["frontend", "ui", "ux", "web development", "design systems", "animations"],
        "suggested_projects": [
            "Build an accessible SaaS analytics dashboard in React + TypeScript with filters, charts, and dark mode.",
            "Create a reusable UI component library with keyboard navigation and unit tests.",
        ],
    },
    {
        "id": "backend-engineer",
        "title": "Backend Engineer",
        "family": "Software Engineering",
        "description": "Architects scalable server-side systems, relational databases, authentication flows, background workers, caching, and cloud-ready APIs.",
        "required_skills": ["Python", "SQL", "PostgreSQL", "REST APIs", "FastAPI", "Git", "Docker", "Testing"],
        "bonus_skills": ["Node.js", "Redis", "System Design", "AWS", "CI/CD", "MongoDB"],
        "degrees": ["B.Tech", "B.E.", "M.Tech", "MCA", "Computer Science", "Information Technology"],
        "interests": ["backend", "apis", "databases", "distributed systems", "architecture"],
        "suggested_projects": [
            "Build a multi-tenant booking or inventory API with database migrations, JWT auth, and Docker Compose.",
            "Create an asynchronous job scheduler with retry logic and structured audit logging.",
        ],
    },
    {
        "id": "fullstack-developer",
        "title": "Full-Stack Developer",
        "family": "Web Development",
        "description": "Owns features end-to-end across React/TypeScript interfaces, backend APIs, relational databases, deployment pipelines, and observability.",
        "required_skills": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Node.js", "SQL", "REST APIs", "Git"],
        "bonus_skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Tailwind CSS", "CI/CD"],
        "degrees": ["B.Tech", "B.E.", "B.Sc", "BCA", "MCA", "Computer Science", "Information Technology"],
        "interests": ["full-stack", "web development", "startups", "product engineering"],
        "suggested_projects": [
            "Ship a complete deployed full-stack app (auth, CRUD, search, analytics dashboard, and automated tests).",
            "Build a collaborative project tracker with role-based permissions and clean API error handling.",
        ],
    },
    {
        "id": "data-analyst",
        "title": "Data Analyst",
        "family": "Data & AI",
        "description": "Transforms raw business and product datasets into actionable insights using SQL queries, Python/Pandas cleaning, statistical reasoning, and clear dashboards.",
        "required_skills": ["SQL", "Python", "Pandas", "Excel", "Data Visualization", "Statistics"],
        "bonus_skills": ["Tableau", "Power BI", "R", "NumPy"],
        "degrees": ["B.Tech", "B.Sc", "BBA", "B.Com", "Economics", "Mathematics", "Statistics", "Computer Science", "Data Science"],
        "interests": ["data analysis", "analytics", "dashboards", "business intelligence", "visualization"],
        "suggested_projects": [
            "Publish an end-to-end EDA notebook on a public Kaggle dataset with clean KPI storytelling.",
            "Build an interactive SQL + BI dashboard analysing cohort retention or public education metrics.",
        ],
    },
    {
        "id": "data-scientist",
        "title": "Data Scientist",
        "family": "Data & AI",
        "description": "Applies statistical modelling, feature engineering, supervised/unsupervised machine learning, and experimentation to solve complex prediction problems.",
        "required_skills": ["Python", "NumPy", "Pandas", "Statistics", "Scikit-learn", "SQL", "Data Visualization", "Machine Learning"],
        "bonus_skills": ["PyTorch", "TensorFlow", "NLP", "R", "Git"],
        "degrees": ["B.Tech", "B.Sc", "M.Tech", "M.Sc", "Data Science", "Statistics", "Mathematics", "Computer Science"],
        "interests": ["data science", "machine learning", "statistics", "research", "predictive modeling"],
        "suggested_projects": [
            "Train and cross-validate a churn or demand prediction pipeline with SHAP/feature importance analysis.",
            "Run an A/B testing simulation and publish reproducible error analysis in Jupyter.",
        ],
    },
    {
        "id": "ml-engineer",
        "title": "Machine Learning Engineer",
        "family": "Data & AI",
        "description": "Productionizes machine learning models — from data pipelines and reproducible training to model serialization, serving APIs, evaluation, and monitoring.",
        "required_skills": ["Python", "NumPy", "Pandas", "Scikit-learn", "Machine Learning", "PyTorch", "Git", "Docker", "SQL"],
        "bonus_skills": ["MLOps", "FastAPI", "Deep Learning", "NLP", "AWS", "CI/CD", "TensorFlow"],
        "degrees": ["B.Tech", "B.E.", "M.Tech", "M.Sc", "Computer Science", "Data Science", "AI", "Electrical"],
        "interests": ["machine learning", "deep learning", "mlops", "artificial intelligence", "models"],
        "suggested_projects": [
            "Deploy a scikit-learn TF-IDF recommender behind FastAPI with joblib artifacts and Precision@K evaluation.",
            "Containerize a computer vision or NLP classifier with automated evaluation metrics and CI checks.",
        ],
    },
    {
        "id": "ai-engineer",
        "title": "AI / Applied LLM Engineer",
        "family": "Data & AI",
        "description": "Builds reliable AI-powered software combining LLM APIs, retrieval/RAG pipelines, tool calling, structured evaluation, guardrails, and user-centered UX.",
        "required_skills": ["Python", "REST APIs", "FastAPI", "Machine Learning", "NLP", "LLMs", "Prompt Engineering", "Git"],
        "bonus_skills": ["TypeScript", "React", "Docker", "PyTorch", "SQL", "MLOps"],
        "degrees": ["B.Tech", "B.E.", "M.Tech", "Computer Science", "Data Science", "AI", "Information Technology"],
        "interests": ["ai", "generative ai", "llms", "agents", "nlp", "chatbots"],
        "suggested_projects": [
            "Build a citation-grounded RAG study assistant with evaluation test cases and honest fallback modes.",
            "Create a modular multi-agent workflow orchestrator with transparent tool invocation traces.",
        ],
    },
    {
        "id": "cloud-devops-engineer",
        "title": "Cloud & DevOps Engineer",
        "family": "Cloud & Security",
        "description": "Automates cloud infrastructure, CI/CD delivery, container orchestration, reliability monitoring, and deployment security across engineering teams.",
        "required_skills": ["Linux", "Git", "Docker", "CI/CD", "AWS", "Networking", "Kubernetes"],
        "bonus_skills": ["Terraform", "Python", "Monitoring", "SQL", "Cybersecurity"],
        "degrees": ["B.Tech", "B.E.", "MCA", "Computer Science", "Information Technology", "Electronics"],
        "interests": ["cloud", "devops", "infrastructure", "automation", "kubernetes", "sre"],
        "suggested_projects": [
            "Set up a complete GitHub Actions CI/CD pipeline deploying a Dockerized API with health checks.",
            "Provision a VPC + container service using Terraform with Prometheus monitoring dashboards.",
        ],
    },
    {
        "id": "cybersecurity-analyst",
        "title": "Cybersecurity Analyst",
        "family": "Cloud & Security",
        "description": "Protects networks, web applications, and cloud systems through vulnerability assessment, threat detection, secure coding reviews, and incident response.",
        "required_skills": ["Networking", "Linux", "Cybersecurity", "OWASP", "Python", "Cryptography"],
        "bonus_skills": ["AWS", "Docker", "SQL", "Monitoring", "Git"],
        "degrees": ["B.Tech", "B.E.", "B.Sc", "MCA", "Computer Science", "Information Technology", "Cybersecurity"],
        "interests": ["cybersecurity", "security", "ethical hacking", "networking", "ctf", "privacy"],
        "suggested_projects": [
            "Audit a sample web app against OWASP Top 10 and document fixes with reproducible verification steps.",
            "Build a lightweight Python log-anomaly detector flagging brute-force or suspicious HTTP patterns.",
        ],
    },
    {
        "id": "mobile-developer",
        "title": "Mobile App Developer",
        "family": "Web & Mobile",
        "description": "Builds smooth, offline-resilient iOS and Android applications focusing on responsive layouts, API integration, performance, and store readiness.",
        "required_skills": ["JavaScript", "TypeScript", "React Native", "REST APIs", "Git"],
        "bonus_skills": ["Flutter", "Kotlin", "Swift", "UI/UX", "Testing", "SQL"],
        "degrees": ["B.Tech", "B.E.", "BCA", "MCA", "Computer Science", "Information Technology"],
        "interests": ["mobile apps", "android", "ios", "flutter", "react native", "ui"],
        "suggested_projects": [
            "Build an offline-first habit/deadline tracker mobile app syncing with a FastAPI backend.",
            "Publish a campus event companion app with push notifications and accessible navigation.",
        ],
    },
    {
        "id": "product-manager-tech",
        "title": "Technical Product Manager",
        "family": "Product & Strategy",
        "description": "Bridges engineering, design, and users to define product roadmaps, validate problems through user research, prioritize features, and measure outcomes.",
        "required_skills": ["Product Strategy", "User Research", "Data Visualization", "SQL", "Figma"],
        "bonus_skills": ["Python", "Excel", "Statistics", "UI/UX", "REST APIs"],
        "degrees": ["B.Tech", "B.E.", "BBA", "MBA", "Design", "Economics", "Computer Science", "Any"],
        "interests": ["product management", "startups", "strategy", "ux", "leadership", "analytics"],
        "suggested_projects": [
            "Write a full Product Requirement Document (PRD) with user interviews, wireframes, and KPI metrics for a student app.",
            "Conduct a teardown of an ed-tech SaaS onboarding flow and propose data-backed experiments.",
        ],
    },
]

# Skill normalization aliases (case-insensitive)
SKILL_ALIASES: Dict[str, str] = {
    "js": "JavaScript",
    "javascript": "JavaScript",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "py": "Python",
    "python3": "Python",
    "reactjs": "React",
    "react.js": "React",
    "nodejs": "Node.js",
    "node": "Node.js",
    "postgres": "PostgreSQL",
    "psql": "PostgreSQL",
    "sklearn": "Scikit-learn",
    "scikit learn": "Scikit-learn",
    "ml": "Machine Learning",
    "dl": "Deep Learning",
    "llm": "LLMs",
    "large language models": "LLMs",
    "genai": "LLMs",
    "generative ai": "LLMs",
    "dsa": "Data Structures",
    "data structures and algorithms": "Data Structures",
    "api": "REST APIs",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "k8s": "Kubernetes",
    "cicd": "CI/CD",
    "ci cd": "CI/CD",
    "cpp": "C++",
    "c plus plus": "C++",
    "tf": "TensorFlow",
    "viz": "Data Visualization",
    "data viz": "Data Visualization",
    "ui/ux design": "UI/UX",
    "ux": "UI/UX",
    "ui": "UI/UX",
    "github": "Git",
    "pytest": "Testing",
    "unit testing": "Testing",
    "amazon web services": "AWS",
    "security": "Cybersecurity",
    "infosec": "Cybersecurity",
    "pm": "Product Strategy",
    "product management": "Product Strategy",
    "rn": "React Native",
}


def normalize_skill(raw: str) -> str:
    s = raw.strip()
    if not s:
        return ""
    low = s.lower()
    if low in SKILL_ALIASES:
        return SKILL_ALIASES[low]
    for canonical in LEARNING_RESOURCES.keys():
        if canonical.lower() == low:
            return canonical
    # Title-case sensible defaults while keeping acronyms/case
    return s if any(c.isupper() for c in s[1:]) or s.isupper() else s.title()


def get_resource_for_skill(skill: str) -> Dict[str, Any]:
    norm = normalize_skill(skill)
    if norm in LEARNING_RESOURCES:
        return LEARNING_RESOURCES[norm]
    return {
        "title": f"Explore {norm} on roadmap.sh",
        "url": "https://roadmap.sh/",
        "hours": 10,
    }


def get_all_canonical_skills() -> List[str]:
    skills = set(LEARNING_RESOURCES.keys())
    for r in CAREER_ROLES:
        skills.update(r["required_skills"])
        skills.update(r["bonus_skills"])
    return sorted(skills)


def find_career_role(identifier: str) -> Dict[str, Any] | None:
    needle = identifier.strip().lower()
    for role in CAREER_ROLES:
        if role["id"].lower() == needle or role["title"].lower() == needle:
            return role
    for role in CAREER_ROLES:
        if needle in role["title"].lower():
            return role
    return None
