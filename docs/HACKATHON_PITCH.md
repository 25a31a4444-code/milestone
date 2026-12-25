# MILESTONE — Hackathon Demo & Pitch Guide

**Tagline:** *Every Step. A New Possibility.*  
**One-liner:** An AI-powered education-to-employment intelligence platform that maps a student's skills to real career paths, explains every gap and recommendation, verifies eligibility against official programs, and automates deadline monitoring.

---

## Pre-Demo Checklist (2 Minutes Before Pitching)

1. Double-click **`start-milestone.bat`** (or confirm both ports are running: `localhost:5173` and `127.0.0.1:8000/api/v1/health`).
2. Confirm `/api/v1/health` shows:
   - `"status": "ok"`
   - `"ml_ready": true`
   - `"scheduler": { "running": true }`
   - `"llm": { "configured": true, "mode": "llm_gemini" }` *(if internet/key are ready; otherwise Local Structured Mode still works offline!)*
3. Open **http://localhost:5173/** in Chrome/Edge at **100% zoom** (hide bookmarks bar with `Ctrl+Shift+B` for a clean executive SaaS look).
4. Have one backup tab open on **`/docs`** (FastAPI Swagger) in case a technical judge asks about API design.

---

## 3-Minute Live Demo Script

### 0:00 – 0:25 · The Problem (Hook)
> "Students waste months guessing which skills matter, which internships fit them, and which scholarships they're actually eligible for. Most student portals just dump static links with zero explanation. We built **MILESTONE** — an explainable education-to-employment intelligence system."

### 0:25 – 1:00 · Instant Wow (Login → 3D Globe Dashboard)
- Click **Try Demo Student Account (Instant Preview)** *(transparently badged as `Demo` in the navbar)*.
- Slowly move the mouse over the **real interactive Three.js / React Three Fiber 3D globe** (point out glowing hub nodes, animated connection arcs, orbital rings, and floating opportunity icons).
- Call out the **AI Navigator live badge**, **Academic Progress**, **CGPA**, **Rule-Based Readiness Score**, **Upcoming Deadlines**, and **Top Recommended Career Paths** with *"Why recommended"* explanations.

### 1:00 – 1:40 · Honest ML + Skill Gap Roadmap
- Click **Careers** (`/careers`):
  - Highlight the **5-dimension Rule-Based Readiness Breakdown** (clearly distinguished from trained ML!).
  - Scroll briefly to the **ML Model Card** showing real scikit-learn `TF-IDF + Cosine Similarity` metrics (`Recall@1`, `Recall@3`, `MRR`) with an explicit honesty disclaimer (no fake hiring accuracy numbers!).
- Click **Skill Gap & Roadmap** (`/skills`):
  - Toggle one missing skill complete → explain it persists in SQLite and immediately adds the skill to the student's profile & updates recommendations.

### 1:40 – 2:20 · Verified Discovery, Search & 6-Stage Tracker
- Type `Google` in the top **global search bar** to show live debounced autocomplete.
- Open **Opportunities** (`/opportunities`):
  - Expand **"Why matched & Eligibility"** on an item to show `source_type="curated_official"`, `last_verified_at`, and real official application URLs (zero invented salaries/stipends!).
  - Optionally click **Sync Live Public Feeds** (Remotive & Arbeitnow keyless APIs).
- Open **Tracker** (`/tracker`): show all 6 stages (`Interested`, `Saved`, `Applied`, `Interview`, `Selected`, `Rejected`).

### 2:20 – 2:45 · 6-Agent AI Orchestrator & Automation
- Click the floating **Ask AI** button and ask:
  > *"What skills should I learn this month and which internships fit me?"*
- Point out the **agent trace badges** (`Skill Agent`, `Internship Agent`, `Recommendation Agent`) and clickable citations — powered by **one shared LLM integration** (`gemini-3.1-flash-lite`) with graceful offline fallback.
- Briefly flash **Notifications** (`/notifications`) showing **APScheduler** status, deduplicated alerts, and execution logs, and **Progress** (`/progress`) showing **Recharts** analytics.

### 2:45 – 3:00 · Closing
> "Every step is explainable, every source is verified, and the entire stack is reproducible — React, Three.js, FastAPI, SQLite/Alembic, scikit-learn, APScheduler, and Docker. **MILESTONE — Every Step. A New Possibility.**"

---

## Judge Q&A Cheat Sheet

| Likely Judge Question | Strong, Honest Answer |
| --- | --- |
| *"Is the ML real or just hardcoded rules?"* | "Both — and we separate them transparently. Skill-to-role and skill-to-opportunity matching uses **scikit-learn `TfidfVectorizer` (1–2 grams, sublinear TF) + cosine similarity** saved as a `joblib` artifact with leave-subset-out retrieval evaluation (`Recall@3 = 1.0`, `MRR = 0.986` on our 12-role taxonomy). Meanwhile, the **Career Readiness Score** is deliberately a transparent **rule-based rubric** across 5 weighted dimensions so students can see every exact point." |
| *"What happens if the LLM API goes down or has no key?"* | "One shared LLM client (`llm_client.py`) handles Gemini or OpenAI-compatible APIs. If unavailable, MILESTONE never fakes it — it openly switches to **Local Structured Mode**, assembling responses directly from the 6 Python agents, scikit-learn scores, and database." |
| *"Are these internships and scholarships real?"* | "Yes. Every curated entry links directly to an official program portal (GSoC, Outreachy, SIH, MLH, Kaggle, Chevening, DAAD, Fulbright, NSP, CERN, Google/Microsoft Research, NASA) with `source_name` and `last_verified_at`. We never fabricate stipends, salaries, or deadlines — and optional live sync pulls from Remotive and Arbeitnow." |
| *"How is authentication secured?"* | "Passwords are hashed with **Argon2** (`argon2-cffi`), validated for strength, never stored in plaintext, and sessions use signed **JWTs** with a 64-character random secret kept in git-ignored `.env`." |
| *"Is the 3D globe a video or GIF?"* | "No — it's a real **Three.js + React Three Fiber WebGL scene** with procedurally generated offline-safe Earth textures, a custom GLSL Fresnel atmosphere shader, animated Bezier arcs with light pulses, orbiting icon sprites, mouse parallax, and an automatic 2D SVG fallback for reduced-motion or WebGL-less devices." |
| *"Why modular Python agents instead of a heavy framework?"* | "Lower latency, zero vendor lock-in, full debuggability, and transparent agent trace badges (`Skill`, `Career`, `Internship`, `Hackathon`, `Scholarship`, `Recommendation`) orchestrated in one clean FastAPI process." |

---

## Suggested 5-Slide Pitch Deck Structure
1. **Title & Vision:** MILESTONE — *Every Step. A New Possibility.* (Screenshot of 3D Globe Hero)
2. **The Problem:** Scattered links, opaque requirements, skill blind spots, missed deadlines.
3. **Architecture:** Clean diagram showing React/R3F → FastAPI → SQLite/Alembic + scikit-learn + 6-Agent Orchestrator (1 shared LLM) + APScheduler.
4. **Trust & Differentiation:** Explainable matching, honest ML metrics, verified official sources, zero fabricated data, graceful offline fallback.
5. **Roadmap & Impact:** Resume PDF parsing, live university placement integrations, peer mentorship, mobile PWA.
