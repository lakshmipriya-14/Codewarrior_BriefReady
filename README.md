# BriefReady

**Adaptive AI-Powered Project Requirement Discovery Platform**

BriefReady helps freelancers, clients, independent developers, and small teams turn a simple project sentence (for example, *"I need an e-commerce website."*) into a structured, unambiguous, evidence-linked project brief.

Instead of relying on static questionnaires or generic chatbots, BriefReady uses a stateful **LangGraph** workflow powered by **Google Gemini** to ask one tailored question at a time, skip irrelevant branches automatically, explain unfamiliar options in plain language, detect vague terms and contradictions, and keep AI suggestions clearly separated from confirmed requirements.

---

## Features Implemented

- **Initial Idea Framing**: Start from a single sentence; BriefReady analyzes the project category, domain, main objective, potential users, and candidate discovery areas (without treating them as confirmed requirements).
- **Adaptive Question Engine (LangGraph)**: Stateful `StateGraph` orchestration across 8 logical nodes (`understand_project`, `identify_requirement_areas`, `interpret_user_response`, `explain_options`, `analyze_requirements`, `update_conversation_state`, `generate_next_question`, `generate_project_brief`) with conditional routing and anti-repetition guards.
- **Contextual Explanation Engine**: "Not sure. Explain the options." and "Why does this matter?" interactions explain choices in plain language with adaptive depth (`brief`, `standard`, `detailed` with practical examples), then return to the exact unanswered question.
- **Four-Class Evidence-Linked Requirements**:
  - `CONFIRMED` — explicitly stated or directly confirmed by the user, linked to verbatim source text.
  - `UNCLEAR` — vague or conflicting statements flagged for clarification (e.g., *"fast delivery"* → asks for measurable hours/days).
  - `MISSING` — relevant discovery areas not yet addressed.
  - `PENDING_CONFIRMATION` — AI-generated suggestions kept separate until the user approves or rejects them.
- **Vague-Term & Contradiction Detection**: Built-in deterministic guardrails combined with Gemini interpretation so ambiguous targets and conflicting decisions are caught reliably.
- **Dynamic Editable Project Brief**: Live 16-section structured brief that updates after every turn, preserves user edits, uses `"To be confirmed"` for unknown values, supports clipboard copy, and exports cleanly as a **PDF** (ReportLab).
- **Answer Revision & Persistence**: Go back and edit previous answers; all projects, conversations, messages, requirements, and briefs persist in **MySQL** (or local SQLite when `DATABASE_URL` points to SQLite).
- **Guided Offline Fallback Engine**: When `GEMINI_API_KEY` is not yet configured (or during temporary API failures), BriefReady transparently activates a rule-based adaptive fallback engine and indicates the active mode in the header. Live Gemini reasoning is never misrepresented when offline.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 18, Vite, Tailwind CSS, Axios, React Router v7, Lucide Icons |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, ReportLab |
| AI & Orchestration | Google Gemini API (`google-genai`), LangGraph (`StateGraph`), Structured JSON validation |
| Database | MySQL 8+ via PyMySQL (SQLite supported for zero-setup local runs) |
| Testing | pytest, FastAPI TestClient / HTTPX |
| Deployment | Vercel (frontend), Render (backend) |

---

## Project Structure

```text
Briefready/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, CORS, health check, error handler
│   │   ├── config.py                  # Environment settings (Gemini, DB, CORS)
│   │   ├── database.py                # SQLAlchemy engine & session (MySQL/SQLite)
│   │   ├── models/
│   │   │   └── db_models.py           # Project, Conversation, Message, Requirement, Brief
│   │   ├── schemas/                   # Pydantic request & response schemas
│   │   ├── api/
│   │   │   ├── project.py             # Project CRUD & start discovery
│   │   │   ├── conversation.py        # Answer, explain, next-question, revise answer
│   │   │   ├── requirements.py        # Requirement grouping, confirm/reject/edit
│   │   │   └── brief.py               # Read, edit, finalize, PDF export
│   │   ├── prompts/
│   │   │   └── system_prompts.py      # Structured JSON prompts for Gemini
│   │   ├── services/
│   │   │   ├── llm_service.py         # google-genai wrapper + JSON repair retry
│   │   │   ├── fallback_engine.py     # Adaptive offline fallback engine
│   │   │   ├── question_engine.py     # Dynamic next-question selection & guards
│   │   │   ├── explanation_engine.py  # Contextual explanation builder
│   │   │   ├── requirement_analyzer.py# Evidence verification, vague terms, contradictions
│   │   │   ├── brief_generator.py     # 16-section brief assembly
│   │   │   ├── pdf_exporter.py        # ReportLab PDF generator
│   │   │   └── persistence.py         # DB/state sync helpers
│   │   └── workflow/
│   │       ├── state.py               # LangGraph TypedDict state schema
│   │       ├── nodes.py               # 8 logical workflow nodes
│   │       └── graph.py               # Compiled conditional StateGraph
│   ├── tests/
│   │   └── test_workflows.py          # Automated tests covering Scenarios A–G
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/client.js              # Axios API client
│   │   ├── components/                # Logo, StatusBadge, WorkspaceHeader, ExplanationPanel, LiveBriefPreview
│   │   ├── pages/                     # LandingPage, DiscoveryPage, ReviewPage, BriefPage
│   │   ├── utils/briefFormat.js       # Markdown copy formatter & status metadata
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── vercel.json
│   ├── package.json
│   └── .env.example
├── render.yaml
├── .gitignore
└── README.md
```

---

## Local Setup Instructions

### 1. Prerequisites
- Python 3.11+ (tested with Python 3.12)
- Node.js 18+ and npm
- MySQL Server 8.0+ (optional for immediate local start; recommended for full team persistence)
- Google Gemini API key from [Google AI Studio](https://aistudio.google.com/)

### 2. Configure MySQL Database
Start MySQL and create the database:

```sql
CREATE DATABASE briefready CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

You do not need to create tables manually — SQLAlchemy creates all tables (`projects`, `conversations`, `messages`, `requirements`, `briefs`) automatically on backend startup.

### 3. Backend Setup & Environment

```powershell
# From the repository root
python -m venv backend/.venv
backend\.venv\Scripts\activate
pip install -r backend/requirements.txt

# Copy environment template
copy backend\.env.example backend\.env
```

Edit `backend/.env`:

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash

# MySQL connection string:
DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/briefready

# Or for zero-setup local SQLite:
# DATABASE_URL=sqlite:///./briefready.db

CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
APP_ENV=development
LOG_LEVEL=INFO
```

> **Security:** Never place `GEMINI_API_KEY` inside `frontend/` or commit `.env` files to Git.

Run the FastAPI backend:

```powershell
cd backend
.venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive OpenAPI documentation is available at:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### 4. Frontend Setup & Run

Open a new terminal from the repository root:

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open `http://localhost:5173` in your browser. In development, Vite proxies `/api` requests to `http://127.0.0.1:8000` automatically.

---

## REST API Reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health, active AI mode (`gemini` / `fallback`), and database dialect |
| `GET` | `/api/projects` | List saved discovery projects |
| `POST` | `/api/projects` | Create project, analyze initial idea, and return first adaptive question |
| `GET` | `/api/projects/{project_id}` | Fetch project metadata and candidate requirement areas |
| `DELETE` | `/api/projects/{project_id}` | Delete a project and cascaded records |
| `GET` | `/api/projects/{project_id}/conversation` | Fetch message history, active question, and discovery metrics |
| `POST` | `/api/projects/{project_id}/answer` | Submit option selection or free-text answer through LangGraph |
| `POST` | `/api/projects/{project_id}/explain` | Request contextual explanation (`brief` / `standard` / `detailed`) |
| `POST` | `/api/projects/{project_id}/next-question` | Trigger generation of the next adaptive question |
| `POST` | `/api/projects/{project_id}/messages/{message_id}/revise` | Edit a previous user answer and re-analyze |
| `GET` | `/api/projects/{project_id}/requirements` | Grouped requirements (`confirmed`, `unclear`, `missing`, `pending_confirmation`, `rejected`) |
| `POST` | `/api/projects/{project_id}/requirements` | Manually add a requirement |
| `PATCH` | `/api/requirements/{req_id}` | Confirm, edit, clarify, or reject a requirement or suggestion |
| `DELETE` | `/api/requirements/{req_id}` | Remove a requirement |
| `GET` | `/api/projects/{project_id}/brief` | Retrieve live structured project brief |
| `PUT` | `/api/projects/{project_id}/brief` | Save manual edits to the brief |
| `POST` | `/api/projects/{project_id}/brief/finalize` | Finalize brief after review |
| `GET` | `/api/projects/{project_id}/brief/export/pdf` | Download formatted PDF project brief |

---

## Automated Tests

Run the pytest suite covering Scenarios A–G (project understanding, direct-purchase branching, seller-enquiry branching, contextual explanations returning to the same question, vague-term detection for *"fast delivery"*, pending-confirmation isolation for AI suggestions, brief editing, finalization, and PDF export):

```powershell
backend\.venv\Scripts\pytest backend/tests -v
```

Build check for the React frontend:

```powershell
cd frontend
npm run build
```

---

## Deployment

### Backend (Render)
1. Push the repository to GitHub.
2. Create a new **Blueprint** or **Web Service** on Render using `render.yaml` (`rootDir: backend`).
3. Set environment variables in Render:
   - `GEMINI_API_KEY`
   - `GEMINI_MODEL` (`gemini-2.5-flash`)
   - `DATABASE_URL` (hosted MySQL connection string, e.g., PlanetScale / Aiven / Railway MySQL)
   - `CORS_ORIGINS` (your deployed Vercel frontend URL)

### Frontend (Vercel)
1. Import the repository in Vercel with **Root Directory** set to `frontend`.
2. Add environment variable:
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api`
3. Deploy. `frontend/vercel.json` handles React Router SPA fallbacks automatically.

---

## Current Limitations

- User authentication / multi-tenant login is intentionally omitted from the MVP so users can enter discovery immediately.
- Live Gemini reasoning requires setting a valid `GEMINI_API_KEY` in `backend/.env`; without a key, the application transparently runs on the guided offline fallback engine.
- Database migrations are handled via `Base.metadata.create_all` for simplicity; teams evolving production schemas should add Alembic migrations.
