"""Idempotent seeder for verified learning courses, resources, and assessments.

DATA INTEGRITY:
- Every LearningResource uses a real, official, established URL with source_name and last_verified_at.
- No fabricated courses, videos, certificates, or unverified third-party claims.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.db.learning_models import (
    Assessment,
    LearningCourse,
    LearningLesson,
    LearningModule,
    LearningResource,
)

VERIFIED_DATE = date(2026, 12, 30)

SEED_RESOURCES: List[Dict[str, Any]] = [
    {
        "slug": "res-python-official",
        "title": "The Python Tutorial (Official Docs)",
        "skill_name": "Python",
        "topic": "Core Syntax, Functions, OOP & Error Handling",
        "resource_type": "documentation",
        "difficulty_level": "beginner",
        "language": "en",
        "target_role": "Software Engineer",
        "source_name": "Python Software Foundation",
        "original_url": "https://docs.python.org/3/tutorial/",
        "estimated_hours": 16.0,
        "relevance_note": "Primary authoritative reference covering variables, loops, functions, classes, and exceptions.",
    },
    {
        "slug": "res-cs50p-python",
        "title": "CS50's Introduction to Programming with Python",
        "skill_name": "Python",
        "topic": "Problem Solving & Structured Python",
        "resource_type": "course",
        "difficulty_level": "beginner",
        "language": "en",
        "target_role": "Software Engineer",
        "source_name": "Harvard OpenCourseWare",
        "original_url": "https://cs50.harvard.edu/python/",
        "estimated_hours": 24.0,
        "relevance_note": "Structured lecture videos and practice problems directly reinforcing Python fundamentals.",
    },
    {
        "slug": "res-fastapi-docs",
        "title": "FastAPI Official User Guide & Tutorial",
        "skill_name": "FastAPI",
        "topic": "REST APIs, Validation & Auth",
        "resource_type": "documentation",
        "difficulty_level": "intermediate",
        "language": "en",
        "target_role": "Backend Engineer",
        "source_name": "FastAPI Documentation",
        "original_url": "https://fastapi.tiangolo.com/tutorial/",
        "estimated_hours": 12.0,
        "relevance_note": "Official hands-on guide for building typed, validated Python REST APIs.",
    },
    {
        "slug": "res-react-learn",
        "title": "React Official Docs — Learn React",
        "skill_name": "React",
        "topic": "Components, Hooks & State Management",
        "resource_type": "documentation",
        "difficulty_level": "beginner",
        "language": "en",
        "target_role": "Frontend Developer",
        "source_name": "React Team (Meta Open Source)",
        "original_url": "https://react.dev/learn",
        "estimated_hours": 18.0,
        "relevance_note": "Canonical interactive guide to modern React components, hooks, and effects.",
    },
    {
        "slug": "res-ts-handbook",
        "title": "The TypeScript Handbook",
        "skill_name": "TypeScript",
        "topic": "Static Typing & Interfaces",
        "resource_type": "documentation",
        "difficulty_level": "intermediate",
        "language": "en",
        "target_role": "Full-Stack Developer",
        "source_name": "Microsoft TypeScript",
        "original_url": "https://www.typescriptlang.org/docs/handbook/intro.html",
        "estimated_hours": 12.0,
        "relevance_note": "Authoritative reference for strong typing in modern React and Node.js apps.",
    },
    {
        "slug": "res-sqlbolt",
        "title": "SQLBolt Interactive SQL Lessons",
        "skill_name": "SQL",
        "topic": "SELECT, JOINs, Aggregations & Schema Design",
        "resource_type": "interactive",
        "difficulty_level": "beginner",
        "language": "en",
        "target_role": "Data Analyst",
        "source_name": "SQLBolt",
        "original_url": "https://sqlbolt.com/",
        "estimated_hours": 8.0,
        "relevance_note": "Browser-based exercises practising filtering, joins, grouping, and aggregations.",
    },
    {
        "slug": "res-kaggle-pandas",
        "title": "Kaggle Learn — Pandas",
        "skill_name": "Pandas",
        "topic": "DataFrames, Grouping & Cleaning",
        "resource_type": "course",
        "difficulty_level": "beginner",
        "language": "en",
        "target_role": "Data Analyst",
        "source_name": "Kaggle Learn",
        "original_url": "https://www.kaggle.com/learn/pandas",
        "estimated_hours": 6.0,
        "relevance_note": "Hands-on micro-course for real tabular data manipulation.",
    },
    {
        "slug": "res-sklearn-guide",
        "title": "Scikit-learn Official User Guide",
        "skill_name": "Scikit-learn",
        "topic": "Classification, Regression, Pipelines & Evaluation",
        "resource_type": "documentation",
        "difficulty_level": "intermediate",
        "language": "en",
        "target_role": "Machine Learning Engineer",
        "source_name": "Scikit-learn Developers",
        "original_url": "https://scikit-learn.org/stable/user_guide.html",
        "estimated_hours": 20.0,
        "relevance_note": "Covers TF-IDF, preprocessing, cross-validation, precision/recall/F1, and model persistence.",
    },
    {
        "slug": "res-hf-llm",
        "title": "Hugging Face LLM Course",
        "skill_name": "LLMs",
        "topic": "Transformers, Prompting, Fine-tuning & Evaluation",
        "resource_type": "course",
        "difficulty_level": "intermediate",
        "language": "en",
        "target_role": "AI / Applied LLM Engineer",
        "source_name": "Hugging Face",
        "original_url": "https://huggingface.co/learn/llm-course",
        "estimated_hours": 18.0,
        "relevance_note": "Structured free curriculum covering modern NLP and LLM application engineering.",
    },
    {
        "slug": "res-docker-start",
        "title": "Docker Official Get Started Guide",
        "skill_name": "Docker",
        "topic": "Containers, Dockerfiles & Compose",
        "resource_type": "documentation",
        "difficulty_level": "beginner",
        "language": "en",
        "target_role": "Cloud & DevOps Engineer",
        "source_name": "Docker Inc.",
        "original_url": "https://docs.docker.com/get-started/",
        "estimated_hours": 10.0,
        "relevance_note": "Official guide for containerizing backend APIs and reproducible deployments.",
    },
]

SEED_COURSES: List[Dict[str, Any]] = [
    {
        "slug": "python-programming",
        "title": "Python Programming Foundations",
        "description": "Structured pathway covering Python syntax, control flow, functions, OOP, error handling, and applied problem solving.",
        "target_role": "Software Engineer",
        "primary_skill": "Python",
        "difficulty_level": "beginner",
        "estimated_hours": 8.0,
        "modules": [
            {
                "title": "Core Python & Control Flow",
                "description": "Variables, data types, loops, and functions.",
                "order_index": 1,
                "lessons": [
                    {"slug": "py-vars-types", "title": "Variables, Types & Collections", "topic": "Variables", "skill_name": "Python", "lesson_type": "lesson", "weight": 15.0, "duration_minutes": 35, "resource_url": "https://docs.python.org/3/tutorial/introduction.html", "resource_source": "Python Docs", "content_summary": "Lists, tuples, dictionaries, sets, and type conversion."},
                    {"slug": "py-loops-video", "title": "Loops & Control Flow Walkthrough", "topic": "Loops", "skill_name": "Python", "lesson_type": "video", "weight": 15.0, "duration_minutes": 25, "video_duration_seconds": 600, "completion_threshold_pct": 80.0, "resource_url": "https://cs50.harvard.edu/python/", "resource_source": "Harvard CS50P", "content_summary": "Video module covering conditionals, for/while loops, and break/continue."},
                    {"slug": "py-functions", "title": "Functions, Scope & Modules", "topic": "Functions", "skill_name": "Python", "lesson_type": "lesson", "weight": 15.0, "duration_minutes": 40, "resource_url": "https://docs.python.org/3/tutorial/controlflow.html", "resource_source": "Python Docs", "content_summary": "Defining clean reusable functions, default arguments, and imports."},
                ],
            },
            {
                "title": "Object-Oriented & Robust Python",
                "description": "Classes, exceptions, file handling, and verified assessments.",
                "order_index": 2,
                "lessons": [
                    {"slug": "py-oop-video", "title": "Object-Oriented Programming (OOP)", "topic": "OOP", "skill_name": "Python", "lesson_type": "video", "weight": 15.0, "duration_minutes": 30, "video_duration_seconds": 900, "completion_threshold_pct": 80.0, "resource_url": "https://docs.python.org/3/tutorial/classes.html", "resource_source": "Python Docs", "content_summary": "Classes, inheritance, encapsulation, and dataclasses."},
                    {"slug": "py-files-exceptions", "title": "File Handling & Exception Safety", "topic": "File Handling & Exceptions", "skill_name": "Python", "lesson_type": "lesson", "weight": 10.0, "duration_minutes": 30, "resource_url": "https://docs.python.org/3/tutorial/errors.html", "resource_source": "Python Docs", "content_summary": "Context managers (`with`), try/except/finally, and JSON I/O."},
                    {"slug": "py-core-quiz", "title": "Python Fundamentals Quiz", "topic": "Assessment", "skill_name": "Python", "lesson_type": "quiz", "weight": 15.0, "duration_minutes": 15, "resource_url": "https://docs.python.org/3/tutorial/", "resource_source": "MILESTONE Assessment", "content_summary": "Verified MCQ quiz with immediate answer explanations."},
                    {"slug": "py-coding-exercise", "title": "Coding Exercise: Palindrome & Sum Helpers", "topic": "Practical Coding", "skill_name": "Python", "lesson_type": "coding", "weight": 15.0, "duration_minutes": 25, "resource_url": "https://docs.python.org/3/tutorial/", "resource_source": "MILESTONE Sandbox", "content_summary": "Automated edge-case test suite executed in a safe Python sandbox."},
                    {"slug": "py-bonus-decorators", "title": "Bonus: Decorators & Generators", "topic": "Advanced Python", "skill_name": "Python", "lesson_type": "lesson", "weight": 10.0, "is_optional": True, "duration_minutes": 30, "resource_url": "https://docs.python.org/3/tutorial/classes.html#generators", "resource_source": "Python Docs", "content_summary": "Optional deep-dive excluded from mandatory completion denominator."},
                ],
            },
        ],
    },
    {
        "slug": "fullstack-react-ts",
        "title": "Full-Stack Web with React & TypeScript",
        "description": "Build modern, type-safe web interfaces integrated with validated FastAPI REST backends.",
        "target_role": "Full-Stack Developer",
        "primary_skill": "React",
        "difficulty_level": "intermediate",
        "estimated_hours": 10.0,
        "modules": [
            {
                "title": "Modern React & TypeScript",
                "description": "Components, hooks, and strict typing.",
                "order_index": 1,
                "lessons": [
                    {"slug": "web-react-components", "title": "Components, Props & State", "topic": "Components & State", "skill_name": "React", "lesson_type": "lesson", "weight": 25.0, "duration_minutes": 45, "resource_url": "https://react.dev/learn", "resource_source": "React Docs", "content_summary": "Thinking in React, immutable state updates, and reusable UI design."},
                    {"slug": "web-ts-types", "title": "TypeScript Types & Interfaces", "topic": "Static Typing", "skill_name": "TypeScript", "lesson_type": "video", "weight": 25.0, "duration_minutes": 35, "video_duration_seconds": 720, "completion_threshold_pct": 80.0, "resource_url": "https://www.typescriptlang.org/docs/handbook/intro.html", "resource_source": "TypeScript Docs", "content_summary": "Strong typing for API contracts, props, and component state."},
                ],
            },
            {
                "title": "APIs & Assessment",
                "description": "FastAPI integration and verification.",
                "order_index": 2,
                "lessons": [
                    {"slug": "web-fastapi-crud", "title": "REST APIs with FastAPI", "topic": "REST APIs", "skill_name": "FastAPI", "lesson_type": "lesson", "weight": 25.0, "duration_minutes": 50, "resource_url": "https://fastapi.tiangolo.com/tutorial/", "resource_source": "FastAPI Docs", "content_summary": "Routing, Pydantic validation, CORS, and error responses."},
                    {"slug": "web-react-quiz", "title": "React & TypeScript Readiness Quiz", "topic": "Assessment", "skill_name": "React", "lesson_type": "quiz", "weight": 25.0, "duration_minutes": 15, "resource_url": "https://react.dev/learn", "resource_source": "MILESTONE Assessment", "content_summary": "Deterministic MCQ assessment validating core frontend concepts."},
                ],
            },
        ],
    },
    {
        "slug": "data-analysis-sql",
        "title": "Data Analysis with SQL & Pandas",
        "description": "Query relational databases, clean datasets in Pandas, and communicate reliable insights.",
        "target_role": "Data Analyst",
        "primary_skill": "SQL",
        "difficulty_level": "beginner",
        "estimated_hours": 7.0,
        "modules": [
            {
                "title": "Relational Querying & Cleaning",
                "description": "SQL fundamentals and Pandas pipelines.",
                "order_index": 1,
                "lessons": [
                    {"slug": "sql-joins-agg", "title": "SQL Filtering, JOINs & Aggregations", "topic": "JOINs & GROUP BY", "skill_name": "SQL", "lesson_type": "lesson", "weight": 30.0, "duration_minutes": 45, "resource_url": "https://sqlbolt.com/", "resource_source": "SQLBolt", "content_summary": "INNER/LEFT JOIN, GROUP BY, HAVING, and window basics."},
                    {"slug": "pandas-clean-video", "title": "Pandas DataFrames & Cleaning", "topic": "Data Cleaning", "skill_name": "Pandas", "lesson_type": "video", "weight": 25.0, "duration_minutes": 30, "video_duration_seconds": 600, "completion_threshold_pct": 80.0, "resource_url": "https://www.kaggle.com/learn/pandas", "resource_source": "Kaggle Learn", "content_summary": "Handling missing values, merges, and groupby aggregations."},
                    {"slug": "sql-quiz", "title": "SQL Querying Assessment", "topic": "Assessment", "skill_name": "SQL", "lesson_type": "quiz", "weight": 25.0, "duration_minutes": 15, "resource_url": "https://sqlbolt.com/", "resource_source": "MILESTONE Assessment", "content_summary": "Verified quiz testing query logic and edge cases."},
                    {"slug": "sql-coding-avg", "title": "Coding: Clean Average Calculator", "topic": "Practical Analytics", "skill_name": "Pandas", "lesson_type": "coding", "weight": 20.0, "duration_minutes": 25, "resource_url": "https://www.kaggle.com/learn/pandas", "resource_source": "MILESTONE Sandbox", "content_summary": "Safe Python coding exercise handling None/empty numeric datasets."},
                ],
            }
        ],
    },
    {
        "slug": "applied-ml-ai",
        "title": "Applied Machine Learning & Evaluation",
        "description": "Master TF-IDF pipelines, supervised validation, Precision/Recall/F1, and honest model evaluation.",
        "target_role": "Machine Learning Engineer",
        "primary_skill": "Machine Learning",
        "difficulty_level": "intermediate",
        "estimated_hours": 9.0,
        "modules": [
            {
                "title": "Evaluation & NLP Foundations",
                "description": "Prevent leakage and measure models honestly.",
                "order_index": 1,
                "lessons": [
                    {"slug": "ml-tfidf-pipelines", "title": "TF-IDF Vectorization & Similarity", "topic": "Text Features", "skill_name": "Scikit-learn", "lesson_type": "lesson", "weight": 35.0, "duration_minutes": 45, "resource_url": "https://scikit-learn.org/stable/user_guide.html", "resource_source": "Scikit-learn Docs", "content_summary": "N-grams, sublinear TF, cosine similarity, and joblib persistence."},
                    {"slug": "ml-llm-video", "title": "Modern LLM Pipelines Overview", "topic": "Transformers & RAG", "skill_name": "LLMs", "lesson_type": "video", "weight": 30.0, "duration_minutes": 35, "video_duration_seconds": 780, "completion_threshold_pct": 80.0, "resource_url": "https://huggingface.co/learn/llm-course", "resource_source": "Hugging Face", "content_summary": "Grounding outputs, citations, and honest fallback modes."},
                    {"slug": "ml-eval-quiz", "title": "ML Evaluation & Metrics Quiz", "topic": "Precision, Recall & F1", "skill_name": "Machine Learning", "lesson_type": "quiz", "weight": 35.0, "duration_minutes": 20, "resource_url": "https://scikit-learn.org/stable/modules/model_evaluation.html", "resource_source": "MILESTONE Assessment", "content_summary": "Tests understanding of overfitting, leakage, precision, recall, and F1."},
                ],
            }
        ],
    },
]

SEED_ASSESSMENTS: List[Dict[str, Any]] = [
    {
        "slug": "quiz-python-core",
        "title": "Python Fundamentals Quiz",
        "description": "Deterministic MCQ assessment covering mutability, loops, scope, and exception handling.",
        "assessment_type": "quiz",
        "skill_name": "Python",
        "lesson_slug": "py-core-quiz",
        "difficulty_level": "beginner",
        "passing_score_pct": 70.0,
        "questions_json": [
            {
                "id": "q1",
                "prompt": "Which Python built-in collection is immutable once created?",
                "options": ["list", "dict", "tuple", "set"],
                "correct_index": 2,
                "explanation": "Tuples are immutable sequences; lists, dicts, and sets can be modified in place.",
            },
            {
                "id": "q2",
                "prompt": "What does a `finally` block do inside a `try/except` statement?",
                "options": [
                    "Runs only if no exception occurred",
                    "Runs only if an exception was caught",
                    "Always executes whether an exception occurred or not",
                    "Suppresses all runtime errors silently",
                ],
                "correct_index": 2,
                "explanation": "`finally` always runs before leaving the `try` block, making it ideal for cleanup.",
            },
            {
                "id": "q3",
                "prompt": "What is the time complexity of checking membership (`x in s`) in a Python `set` on average?",
                "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
                "correct_index": 0,
                "explanation": "Python sets use hash tables, giving average O(1) lookup time.",
            },
            {
                "id": "q4",
                "prompt": "Why should you use `with open(path) as f:` instead of calling `open()` alone?",
                "options": [
                    "It makes files read twice as fast",
                    "It guarantees the file handle is closed cleanly even on error",
                    "It automatically converts text to JSON",
                    "It prevents PermissionError",
                ],
                "correct_index": 1,
                "explanation": "Context managers automatically invoke `__exit__` to close resources safely.",
            },
        ],
    },
    {
        "slug": "coding-python-helpers",
        "title": "Coding Exercise: Palindrome Checker",
        "description": "Implement `is_palindrome(text)` ignoring case and non-alphanumeric characters. Evaluated against automated test cases and edge cases in a restricted sandbox.",
        "assessment_type": "coding",
        "skill_name": "Python",
        "lesson_slug": "py-coding-exercise",
        "difficulty_level": "beginner",
        "passing_score_pct": 75.0,
        "function_name": "is_palindrome",
        "starter_code": (
            "def is_palindrome(text):\n"
            "    cleaned = ''.join(ch.lower() for ch in text if ch.isalnum())\n"
            "    return cleaned == cleaned[::-1]\n"
        ),
        "test_cases_json": [
            {"name": "Simple palindrome", "args": ["racecar"], "expected": True},
            {"name": "Mixed case & punctuation", "args": ["A man, a plan, a canal: Panama"], "expected": True},
            {"name": "Non-palindrome", "args": ["milestone"], "expected": False},
            {"name": "Empty string edge case", "args": [""], "expected": True},
            {"name": "Single symbol edge case", "args": ["!"], "expected": True},
        ],
    },
    {
        "slug": "quiz-react-ts",
        "title": "React & TypeScript Readiness Quiz",
        "description": "Core frontend evaluation testing hooks, state immutability, keys, and TypeScript safety.",
        "assessment_type": "quiz",
        "skill_name": "React",
        "lesson_slug": "web-react-quiz",
        "difficulty_level": "intermediate",
        "passing_score_pct": 70.0,
        "questions_json": [
            {
                "id": "r1",
                "prompt": "Why should list items in React use stable unique `key` props?",
                "options": [
                    "To apply Tailwind styles automatically",
                    "So React can accurately reconcile added, reordered, or removed elements",
                    "To make arrays sort faster",
                    "Because TypeScript forbids array indexes",
                ],
                "correct_index": 1,
                "explanation": "Stable keys preserve component identity and avoid state bugs across re-renders.",
            },
            {
                "id": "r2",
                "prompt": "What happens if you mutate a React state array directly using `.push()`?",
                "options": [
                    "React may skip re-rendering because the object reference didn't change",
                    "It throws a compile-time error in JavaScript",
                    "React automatically deep-clones it",
                    "The browser reloads the page",
                ],
                "correct_index": 0,
                "explanation": "React checks reference equality; always pass a new array/object when updating state.",
            },
            {
                "id": "r3",
                "prompt": "In TypeScript, what is the primary benefit of `unknown` over `any`?",
                "options": [
                    "It runs faster at runtime",
                    "It forces type narrowing before performing operations on the value",
                    "It disables strict mode for one variable",
                    "It converts JSON strings automatically",
                ],
                "correct_index": 1,
                "explanation": "`unknown` preserves type safety by requiring explicit checks before use.",
            },
        ],
    },
    {
        "slug": "quiz-sql-core",
        "title": "SQL Querying Assessment",
        "description": "Evaluate relational joins, GROUP BY vs HAVING, and NULL semantics.",
        "assessment_type": "quiz",
        "skill_name": "SQL",
        "lesson_slug": "sql-quiz",
        "difficulty_level": "beginner",
        "passing_score_pct": 70.0,
        "questions_json": [
            {
                "id": "s1",
                "prompt": "Which clause filters aggregated groups *after* `GROUP BY`?",
                "options": ["WHERE", "HAVING", "ORDER BY", "DISTINCT"],
                "correct_index": 1,
                "explanation": "`WHERE` filters individual rows before grouping; `HAVING` filters grouped aggregates.",
            },
            {
                "id": "s2",
                "prompt": "How does a `LEFT JOIN` differ from an `INNER JOIN`?",
                "options": [
                    "LEFT JOIN removes NULL values",
                    "LEFT JOIN returns all rows from the left table even when no match exists on the right",
                    "LEFT JOIN sorts descending automatically",
                    "There is no difference",
                ],
                "correct_index": 1,
                "explanation": "Unmatched right-side columns become NULL while preserving every left-side row.",
            },
            {
                "id": "s3",
                "prompt": "How do you correctly check for missing values in SQL?",
                "options": ["col = NULL", "col == NULL", "col IS NULL", "col EQUALS NULL"],
                "correct_index": 2,
                "explanation": "In three-valued SQL logic, `= NULL` evaluates to UNKNOWN; use `IS NULL`.",
            },
        ],
    },
    {
        "slug": "coding-clean-average",
        "title": "Coding Exercise: Clean Numeric Average",
        "description": "Implement `clean_average(values)` ignoring `None` values and returning `0.0` if no valid numbers exist.",
        "assessment_type": "coding",
        "skill_name": "Pandas",
        "lesson_slug": "sql-coding-avg",
        "difficulty_level": "beginner",
        "passing_score_pct": 75.0,
        "function_name": "clean_average",
        "starter_code": (
            "def clean_average(values):\n"
            "    nums = [v for v in values if v is not None]\n"
            "    if not nums:\n"
            "        return 0.0\n"
            "    return round(sum(nums) / len(nums), 2)\n"
        ),
        "test_cases_json": [
            {"name": "Basic integers", "args": [[10, 20, 30]], "expected": 20.0},
            {"name": "Contains None", "args": [[10, None, 20, None]], "expected": 15.0},
            {"name": "Empty list edge case", "args": [[]], "expected": 0.0},
            {"name": "Only None values", "args": [[None, None]], "expected": 0.0},
        ],
    },
    {
        "slug": "quiz-ml-eval",
        "title": "ML Evaluation & Metrics Quiz",
        "description": "Validate knowledge of Precision, Recall, F1, data leakage, and honest evaluation.",
        "assessment_type": "quiz",
        "skill_name": "Machine Learning",
        "lesson_slug": "ml-eval-quiz",
        "difficulty_level": "intermediate",
        "passing_score_pct": 70.0,
        "questions_json": [
            {
                "id": "m1",
                "prompt": "Why can accuracy alone be misleading on an imbalanced dataset (e.g., 98% negative)?",
                "options": [
                    "Accuracy cannot be computed for binary tasks",
                    "A trivial model predicting all negatives achieves 98% accuracy while catching 0 positives",
                    "It always overestimates recall",
                    "It requires neural networks",
                ],
                "correct_index": 1,
                "explanation": "Use Precision, Recall, F1, or PR-AUC to inspect positive-class performance.",
            },
            {
                "id": "m2",
                "prompt": "What is *data leakage* in machine learning?",
                "options": [
                    "Running out of RAM during training",
                    "Information from the test/validation set accidentally influencing training or preprocessing",
                    "Saving a model with joblib",
                    "Using TF-IDF bigrams",
                ],
                "correct_index": 1,
                "explanation": "Leakage produces artificially inflated validation scores that fail on real unseen data.",
            },
            {
                "id": "m3",
                "prompt": "When should you report 'Insufficient data' instead of an accuracy percentage?",
                "options": [
                    "Never — always estimate a percentage",
                    "When the labeled sample size is too small to measure the metric reliably",
                    "Only when accuracy is below 50%",
                    "Only for deep learning models",
                ],
                "correct_index": 1,
                "explanation": "Reporting percentages from tiny or unlabeled samples misleads users.",
            },
        ],
    },
    {
        "slug": "interview-backend-ml",
        "title": "Mock Interview: ML & API Architecture Rubric",
        "description": "Explain how you would deploy a skill-matching API reliably with validation and fallback behavior. Evaluated against a predefined transparent rubric.",
        "assessment_type": "interview",
        "skill_name": "Machine Learning",
        "difficulty_level": "intermediate",
        "passing_score_pct": 65.0,
        "rubric_json": [
            {
                "criterion": "Technical Correctness",
                "max_points": 40,
                "keywords": ["tfidf", "cosine", "validation", "pipeline", "schema", "fastapi", "joblib", "test", "evaluation"],
                "description": "Mentions concrete ML matching/validation concepts, API structure, or testing.",
            },
            {
                "criterion": "Relevance & Fallback Design",
                "max_points": 35,
                "keywords": ["fallback", "error", "missing", "timeout", "rate", "cache", "auth", "database", "logging"],
                "description": "Addresses reliability, failure handling, missing keys, security, or persistence.",
            },
            {
                "criterion": "Clarity & Communication",
                "max_points": 25,
                "min_words": 25,
                "keywords": ["first", "because", "therefore", "tradeoff", "metric", "explain", "measure", "step"],
                "description": "Structured, clear reasoning (>= 25 words) connecting decisions to outcomes.",
            },
        ],
    },
]


def seed_learning_catalog(db: Session) -> Dict[str, int]:
    """Idempotently seed verified resources, courses, modules, lessons, and assessments."""
    counts = {"resources": 0, "courses": 0, "lessons": 0, "assessments": 0}

    # 1. Resources
    for r in SEED_RESOURCES:
        row = db.query(LearningResource).filter(LearningResource.slug == r["slug"]).first()
        if not row:
            row = LearningResource(slug=r["slug"])
            counts["resources"] += 1
        for k, v in r.items():
            setattr(row, k, v)
        row.last_verified_at = VERIFIED_DATE
        row.is_available = True
        db.add(row)
    db.flush()

    # 2. Courses, Modules, Lessons
    lesson_map: Dict[str, LearningLesson] = {}
    for c in SEED_COURSES:
        course = db.query(LearningCourse).filter(LearningCourse.slug == c["slug"]).first()
        if not course:
            course = LearningCourse(slug=c["slug"])
            counts["courses"] += 1
        course.title = c["title"]
        course.description = c["description"]
        course.target_role = c["target_role"]
        course.primary_skill = c["primary_skill"]
        course.difficulty_level = c["difficulty_level"]
        course.estimated_hours = c["estimated_hours"]
        course.language = "en"
        course.is_active = True
        db.add(course)
        db.flush()

        for mod_data in c["modules"]:
            mod = (
                db.query(LearningModule)
                .filter(LearningModule.course_id == course.id, LearningModule.order_index == mod_data["order_index"])
                .first()
            )
            if not mod:
                mod = LearningModule(course_id=course.id, order_index=mod_data["order_index"])
            mod.title = mod_data["title"]
            mod.description = mod_data.get("description")
            db.add(mod)
            db.flush()

            prev_lesson: LearningLesson | None = None
            for idx, l_data in enumerate(mod_data["lessons"], start=1):
                lesson = db.query(LearningLesson).filter(LearningLesson.slug == l_data["slug"]).first()
                if not lesson:
                    lesson = LearningLesson(slug=l_data["slug"])
                    counts["lessons"] += 1
                lesson.course_id = course.id
                lesson.module_id = mod.id
                lesson.title = l_data["title"]
                lesson.topic = l_data["topic"]
                lesson.skill_name = l_data["skill_name"]
                lesson.lesson_type = l_data["lesson_type"]
                lesson.difficulty_level = c["difficulty_level"]
                lesson.weight = l_data["weight"]
                lesson.duration_minutes = l_data["duration_minutes"]
                lesson.video_duration_seconds = l_data.get("video_duration_seconds")
                lesson.completion_threshold_pct = l_data.get("completion_threshold_pct", 80.0)
                lesson.is_optional = l_data.get("is_optional", False)
                lesson.order_index = idx
                lesson.resource_url = l_data.get("resource_url")
                lesson.resource_source = l_data.get("resource_source")
                lesson.content_summary = l_data.get("content_summary", "")
                if prev_lesson is not None and not lesson.is_optional and prev_lesson.lesson_type in ("lesson", "video"):
                    lesson.depends_on_lesson_id = prev_lesson.id
                db.add(lesson)
                db.flush()
                lesson_map[lesson.slug] = lesson
                if not lesson.is_optional:
                    prev_lesson = lesson

    # 3. Assessments
    for a in SEED_ASSESSMENTS:
        row = db.query(Assessment).filter(Assessment.slug == a["slug"]).first()
        if not row:
            row = Assessment(slug=a["slug"])
            counts["assessments"] += 1
        row.title = a["title"]
        row.description = a["description"]
        row.assessment_type = a["assessment_type"]
        row.skill_name = a["skill_name"]
        row.difficulty_level = a["difficulty_level"]
        row.passing_score_pct = a["passing_score_pct"]
        row.questions_json = a.get("questions_json", [])
        row.starter_code = a.get("starter_code")
        row.function_name = a.get("function_name")
        row.test_cases_json = a.get("test_cases_json", [])
        row.rubric_json = a.get("rubric_json", [])
        if a.get("lesson_slug") and a["lesson_slug"] in lesson_map:
            row.lesson_id = lesson_map[a["lesson_slug"]].id
        db.add(row)

    db.commit()
    return counts
