# MILESTONE — Hackathon Demo & Pitch Guide

**Tagline:** *Every Step. A New Possibility.*  
**One-liner:** An education-to-employment platform that maps a student's skills to career paths using scikit-learn TF-IDF matching and a transparent rule-based readiness rubric, links to official opportunity sources, checks job descriptions, simulates skill growth, and exports a private PDF readiness report — all working without requiring an LLM API key.

---

## Pre-Demo Checklist (2 Minutes Before Pitching)

1. Open **https://milestone-nu-fawn.vercel.app** ~1 minute early to wake the Render free-tier backend from sleep (first load takes ~30–50 s when idle; warm responses take `< 1 s`).
2. Confirm **https://milestone-api-jiqr.onrender.com/api/v1/health** returns:
   - `"status": "ok"`
   - `"ml_ready": true`
   - `"scheduler": { "running": true }`
   - Check `"llm": { "configured": ... }` and `"email": { "configured": ... }` so you know whether Local Structured Mode and in-app-only reminders are active.
3. Optional local backup: run backend (`uvicorn app.main:app --port 8000`) and frontend (`npm.cmd run dev`), then open `http://localhost:5173/`.
4. Keep `/docs` (FastAPI Swagger) open as a backup tab for technical judges.

---

## 3-Minute Live Demo Script

### 0:00 – 0:25 · The Problem
> "Students waste months guessing which skills matter, which roles fit their profile, and which hackathons or scholarships are worth applying to. Most portals just dump static links with no explanation. We built **MILESTONE** to show *why* each role or opportunity fits, what skills are missing, and what to learn next."

### 0:25 – 0:55 · Demo Login & 3D Globe Dashboard
- Click **Try Demo Student Account (Instant Preview)** *(explicitly badged `Demo` — never an admin, cannot be deleted)*.
- Move the mouse over the interactive **Three.js / React Three Fiber 3D globe** (orbital rings, network arcs, clickable floating category pills: *Internships*, *Hackathons*, *Scholarships*, *Fellowships*).
- Point out the **Rule-Based Readiness Score**, **Academic Progress**, **CGPA**, **Upcoming Deadlines**, and **Top Recommended Career Paths**.

### 0:55 – 1:45 · Careers, JD Checker, “Why this match?” & What-If Simulator
- Open **Careers** (`/careers`):
  - Show the **5-dimension Rule-Based Readiness Breakdown** (clearly separated from trained ML!).
  - Paste a real tech job post into **Job Description Checker** → show the **match estimate** (labeled *"not a hiring chance"*), matched skills, missing skills, and short learning plan with official links. Note that empty, very short, and unrelated posts are handled honestly without fake high scores.
  - Expand **“Why this match?”** on a career card → show exact points earned/max across Skill Coverage (`/40`), TF-IDF Similarity (`/32`), Interest Alignment (`/16`), Degree Fit (`/12`), and Target Role Bonus (`/6`).
  - Tick 2–3 skills in the **What-If Simulator** → show readiness score and career rank deltas (`↑`/`↓`) with the *"Preview Only · Not Saved"* badge (confirming the profile stays unchanged).
- Click **Readiness Report (PDF)** (`/report`) → show the private one-page report and **Save as PDF / Print** button.

### 1:45 – 2:20 · Skill Gap, Hackathons, Tracker & Learning Hub
- Open **Skill Gap & Roadmap** (`/skills`): show structured skill evidence levels, prerequisites, comparison chart, and adaptive vs. custom roadmap.
- Open **Opportunities → Hackathons** (`/opportunities?category=hackathon`): show custom geographic priority ranking (`Konaseema → Eluru → Krishna → Other AP → Telangana → India → International`), separate **Online Hackathons** section (no location penalty), organizer type badges, and **Registration Date / Hackathon Date** displays (`"Not announced"` when unverified).
- Open **Tracker** (`/tracker`): show all 6 stages and inline **personal reminder deadline** picker.

### 2:20 – 2:45 · Honest Assistant & Automated Alerts
- Click **Ask AI** (opens the full `/assistant` page; no floating drawer).
  - When no LLM key is set, point out that MILESTONE honestly labels itself **Local Structured Mode** (rule-based logic + scikit-learn TF-IDF — it never claims fake LLM output or "6 specialised AI agents").
  - When `GEMINI_API_KEY` or `OPENAI_API_KEY` is configured, the single shared LLM client enhances responses across the orchestrator.
- Open **Notifications** (`/notifications`): show user alert preferences and **Scheduled Alerts** status. Manual automation buttons, `/automation/logs`, `/automation/run/*`, `/opportunities/sync`, and `/ml/retrain` are blocked over the web (`403`) while APScheduler jobs run internally.

### 2:45 – 3:00 · Closing
> "Every score is explainable, every opportunity links to official sources (with live-feed listings clearly labeled), and every feature works even without an LLM API key. **MILESTONE — Every Step. A New Possibility.**"

---

## Judge Q&A Cheat Sheet

| Likely Judge Question | Honest Answer |
| --- | --- |
| *"Does it require an LLM API key to work?"* | "No. Job Description Checker, *'Why this match?'*, What-If Simulator, Readiness Report, Skill Gap, Tracker, and Local Structured Mode in `/assistant` all run without an LLM key using deterministic rules and scikit-learn." |
| *"Are the match percentages hiring chances?"* | "No — we explicitly label them **match estimates** based on TF-IDF cosine similarity and exact skill overlap, never hiring probabilities." |
| *"Is the ML real or rule-based?"* | "Both, separated transparently. Matching uses **scikit-learn `TfidfVectorizer` + cosine similarity** (`joblib` artifact) with leave-subset-out taxonomy retrieval metrics (`Recall@1`, `Recall@3`, `MRR`) on the ML Model Card. Readiness uses a **rule-based 5-dimension rubric** so every point is auditable." |
| *"How is user data protected?"* | "Passwords use **Argon2** hashing, sessions use signed **JWTs**, rate limits protect auth and chat endpoints, password reset & email verification use expiring single-use SHA-256-hashed tokens, users can permanently delete their account (cascading all data; demo account protected), and `/privacy` documents data handling." |
| *"Are email reminders live?"* | "Email delivery (`EMAIL_PROVIDER=resend` or `smtp`) is built with per-bucket deduplication, but is **off (`none`)** until configured. When off, password reset and reminder flows explicitly report that email delivery is not configured and never claim an email was sent." |
| *"What happens with database persistence in production?"* | "The code supports both **SQLite** (local dev) and **PostgreSQL** (`DATABASE_URL`, `psycopg2-binary`, cross-dialect Alembic migrations). Production persistence across Render restarts requires attaching a hosted Postgres `DATABASE_URL`." |
| *"Is the 3D globe a video?"* | "No — it is a live **Three.js + React Three Fiber WebGL** scene with procedural Earth textures, Fresnel atmosphere halo, orbital rings, interactive category pills, and a graceful 2D SVG fallback." |
| *"How many users can use it at once?"* | "On a single local worker we measured `~30 req/s` (`50` concurrent users with `0` errors, `1.5 s` median). On Render's free tier (`0.1 vCPU`), expect `~5–10` same-second clicks smoothly or `~25–50` normally browsing students; note the per-IP auth rate limits (`10/min` login/demo, `5/min` register) on shared venue Wi-Fi." |
