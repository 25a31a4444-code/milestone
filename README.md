# MILESTONE — Every Step. A New Possibility.

**AI-Powered Education-to-Employment Intelligence System**

MILESTONE helps university students move from education to employment by analysing academic profiles, identifying skill gaps with scikit-learn TF-IDF + cosine similarity, recommending career paths with transparent rationales, discovering verified internships/jobs/hackathons/scholarships/research programs, tracking applications across 6 stages, and automating deadline monitoring and weekly progress reports.

---

## Key Features

- **Midnight Glassmorphism Dashboard & Interactive 3D Globe:** Built with React Three Fiber & Three.js featuring procedural geographic Earth textures, Fresnel atmospheric glow, animated orbital rings, glowing hub markers, animated connection arcs with light pulses, floating opportunity icons (graduation cap, briefcase, trophy, certificate), starfield particles, gentle mouse parallax, and an automatic 2D SVG fallback for WebGL-less or reduced-motion devices.
- **Authentication & Academic Profile:** Argon2 password hashing (`argon2-cffi`), JWT sessions, strength validation, full profile/skill/project/certificate CRUD.
- **Machine Learning (Honest & Explainable):**
  - `TfidfVectorizer` (1–2 grams, sublinear TF) + cosine similarity skill-to-job & career matcher saved via `joblib`.
  - Transparent leave-subset-out taxonomy retrieval evaluation (`Recall@1`, `Recall@3`, `MRR`) — never fake real-world hiring accuracy.
  - Clearly labelled **Rule-Based Career Readiness Score** (Skill Coverage 35, Projects 25, Certs/Roadmap 15, Academics/CGPA 15, Application Momentum 10).
- **Verified Opportunity Discovery:** Internships, Jobs, Hackathons, Scholarships, Research & Fellowships with official links, provenance tags (`curated_official` / `live_api`), `last_verified_at` dates, eligibility checking, document checklists, global search, multi-facet filters, and optional keyless live API connectors (Remotive & Arbeitnow).
- **Central AI Orchestrator + 6 Modular Python Agents:** Skill, Career, Internship, Hackathon, Scholarship, and Recommendation agents backed by **one shared LLM client** (supports `GEMINI_API_KEY` or OpenAI-compatible `OPENAI_API_KEY`). When unconfigured, runs openly in **Local Structured Mode**.
- **Background Automation (APScheduler):** Deadline monitor, high-match opportunity alerts, weekly progress reports, event-driven roadmap refresh, deduplicated notifications (`dedupe_key`), persistent `automation_logs`, and user preferences.
- **Progress Analytics:** Interactive Recharts visualisations for readiness dimensions, career fit scores, and application pipeline.

---

## Tech Stack

- **Frontend:** React 18, Vite 5, TypeScript, Tailwind CSS, React Router, Three.js, React Three Fiber, Framer Motion, Recharts, Lucide Icons.
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2, SQLite (WAL mode) + Alembic migrations, Argon2, PyJWT, scikit-learn, pandas, numpy, joblib, APScheduler, httpx.

---

## Quick Start (Local Development)

### 1. Configure Environment
Copy `.env.example` to `.env` and set a strong `JWT_SECRET_KEY`. Optionally add `GEMINI_API_KEY` or `OPENAI_API_KEY` to enable live LLM synthesis.

### 2. Backend Setup
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.ml.train
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 3. Frontend Setup
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open: `http://localhost:5173`

> Note for Windows PowerShell with restricted execution policy: use `npm.cmd` / `npx.cmd` instead of `npm` / `npx`.

---

## Running Tests & Builds

```powershell
# Backend test suite
cd backend
.\.venv\Scripts\python.exe -m pytest -v tests/test_milestone.py

# Frontend typecheck & production build
cd frontend
npm.cmd run typecheck
npm.cmd run build
```

---

## Deployment

### Option A: Docker Compose
```bash
cp .env.example .env
# Edit .env with a strong JWT_SECRET_KEY and optional LLM key
docker compose up --build
```
- Frontend (Nginx + API proxy): `http://localhost:5173`
- Backend API: `http://localhost:8000`

### Option B: Split Hosting (Vercel/Netlify + Render/Railway)
- **Backend:** Deploy `backend/` with `DATABASE_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS` (your frontend URL), and optional `GEMINI_API_KEY` / `OPENAI_API_KEY`.
- **Frontend:** Deploy `frontend/` with `VITE_API_BASE_URL=https://<your-backend-host>/api/v1`.
- Never commit `.env` files or expose API keys in frontend bundles.

---

## Data Reliability & Honesty Policy

- Curated opportunity listings link strictly to official portals (`source_type="curated_official"`).
- Cycle-dependent stipends, salaries, and deadlines are never invented; they display `"See official page"` or live API fields.
- Live external feeds (Remotive / Arbeitnow) are optional and fail gracefully when offline.
- When no LLM API key is configured, the AI Assistant explicitly labels responses as **Local Structured Mode**.
