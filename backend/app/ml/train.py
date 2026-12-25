"""Train and persist MILESTONE's lightweight scikit-learn models.

Honesty note:
- TF-IDF vectorizer + cosine similarity model is fitted on the curated career-role
  competency corpus (`CAREER_ROLES`) plus verified opportunity descriptions present
  in the database (when run against the DB).
- Evaluation metrics measure **taxonomy retrieval quality** (Recall@1, Recall@3, MRR)
  on leave-subset-out queries derived from role requirements — NOT real-world hiring
  outcome accuracy. This is stated explicitly in `metadata.json` and the UI.
"""
from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ml.taxonomy import CAREER_ROLES

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
TOKEN_PATTERN = r"(?u)\b[a-zA-Z0-9][a-zA-Z0-9\+\#\.\-\/]*\b"


def _role_document(role: Dict[str, Any]) -> str:
    parts = [
        role["title"],
        role["family"],
        role["description"],
        " ".join(role["required_skills"] * 2),
        " ".join(role["bonus_skills"]),
        " ".join(role["interests"]),
    ]
    return " ".join(parts)


def evaluate_retrieval(vectorizer: TfidfVectorizer, role_matrix, roles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Leave-subset-out retrieval check on partial skill + interest queries."""
    rng = random.Random(42)
    hits_at_1 = 0
    hits_at_3 = 0
    reciprocal_ranks: List[float] = []
    total_queries = 0

    for idx, role in enumerate(roles):
        req = list(role["required_skills"])
        # Evaluate 3 different partial-profile subsets per role (50%–70% of required skills)
        for _ in range(3):
            k = max(2, min(len(req), max(2, int(round(len(req) * 0.6)))))
            sample_skills = rng.sample(req, k)
            query = " ".join(sample_skills + role["interests"][:2])
            q_vec = vectorizer.transform([query])
            sims = cosine_similarity(q_vec, role_matrix)[0]
            ranked = np.argsort(-sims)
            rank_pos = int(np.where(ranked == idx)[0][0]) + 1
            if rank_pos == 1:
                hits_at_1 += 1
            if rank_pos <= 3:
                hits_at_3 += 1
            reciprocal_ranks.append(1.0 / rank_pos)
            total_queries += 1

    return {
        "evaluation_type": "taxonomy_partial_profile_retrieval",
        "disclaimer": (
            "Measured via deterministic leave-subset-out queries (60% of each role's skills + 2 interests) "
            "against the 12-role competency taxonomy. Reflects TF-IDF retrieval consistency, not real-world hiring accuracy."
        ),
        "num_roles": len(roles),
        "num_queries": total_queries,
        "recall_at_1": round(hits_at_1 / max(1, total_queries), 4),
        "recall_at_3": round(hits_at_3 / max(1, total_queries), 4),
        "mrr": round(float(np.mean(reciprocal_ranks)), 4),
    }


def train_models(extra_documents: List[str] | None = None) -> Dict[str, Any]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    role_docs = [_role_document(r) for r in CAREER_ROLES]
    corpus = list(role_docs)
    if extra_documents:
        corpus.extend([d for d in extra_documents if d and d.strip()])

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        token_pattern=TOKEN_PATTERN,
        lowercase=True,
        sublinear_tf=True,
        min_df=1,
        max_features=4000,
    )
    vectorizer.fit(corpus)
    role_matrix = vectorizer.transform(role_docs)

    eval_metrics = evaluate_retrieval(vectorizer, role_matrix, CAREER_ROLES)

    bundle = {
        "vectorizer": vectorizer,
        "role_matrix": role_matrix,
        "role_ids": [r["id"] for r in CAREER_ROLES],
    }
    joblib.dump(bundle, ARTIFACTS_DIR / "tfidf_matcher.joblib")

    metadata: Dict[str, Any] = {
        "model_name": "MILESTONE TF-IDF + Cosine Similarity Matcher",
        "algorithm": "sklearn.feature_extraction.text.TfidfVectorizer (1-2 grams, sublinear TF) + cosine_similarity",
        "sklearn_version": __import__("sklearn").__version__,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "corpus_documents": len(corpus),
        "role_documents": len(role_docs),
        "extra_opportunity_documents": len(extra_documents or []),
        "vocabulary_size": len(vectorizer.vocabulary_),
        "evaluation": eval_metrics,
        "readiness_model_note": (
            "Career Readiness Score is a transparent rule-based weighted model (not a supervised ML classifier) "
            "combining skill coverage, portfolio projects, certifications, academics/CGPA, and application activity."
        ),
    }
    (ARTIFACTS_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    meta = train_models()
    print(json.dumps(meta, indent=2))
