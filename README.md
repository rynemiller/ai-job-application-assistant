# AI Job Application Assistant

![CI](https://github.com/rynemiller/ai-job-application-assistant/actions/workflows/ci.yml/badge.svg)

**Live demo:** postgresql://ai_job_application_assistant_user:OzVK0UjT3YfcozFF1VuhDAkF0SQXZBuT@dpg-dcm4fal9el5s73fdjva0-a/ai_job_application_assistant *(hosted on a free tier, so the first load after a period of inactivity may take up to a minute)*

An AI-powered job application assistant. Upload your resume, paste a job description, and the app scores how well you fit the role, shows which skills match and which are missing (with quotes from your resume as evidence), rewrites your resume bullets for that job, and tracks every application you send.

![Screenshot of the AI Job Application Assistant](docs/screenshot.png)

---

## Features

- **Fit analysis:** scores your resume against a job description from 0 to 100, with matched skills, missing skills, strengths and concrete suggestions.
- **Evidence-based results:** retrieval-augmented generation (RAG) finds the parts of your resume most relevant to each job and quotes them as evidence.
- **PDF resume upload:** extracts, chunks and embeds your resume for semantic search.
- **Tailored resume bullets:** rewrites your existing bullets for a specific job without inventing experience.
- **Application tracker:** track each job's status (saved, applied, interviewing, offer, rejected) with notes and summary stats.
- **Background processing:** slow AI work runs in the background, so the app responds instantly.

---

## Architecture

```mermaid
flowchart LR
    UI["Streamlit frontend"] -->|HTTP / JSON + API key| API

    subgraph API["FastAPI backend"]
        R["Routes<br/>validate requests"] --> S["Services<br/>analysis, retrieval, tailoring"]
        S --> M["Models<br/>database tables"]
    end

    S -->|embeddings, structured JSON| G["Google Gemini API"]
    M -->|SQL| DB[("PostgreSQL<br/>SQLite in development")]
```

- The **frontend** only talks to the backend over HTTP. It never holds the Gemini key or touches the database.
- The **backend** is layered: routes handle HTTP, services hold the business logic, and models define the database. Each layer only calls the one below it.
- **Gemini** produces embeddings (for retrieval) and structured JSON (for analyses and tailored bullets), which is validated with Pydantic before it's saved.

---

## Tech Stack

| Technology | Role |
| --- | --- |
| **FastAPI** | REST API backend: routing, validation, auto-generated docs |
| **Pydantic** | Validates API requests and responses, and Gemini's structured output |
| **SQLModel + PostgreSQL** | ORM and database for resumes, embeddings and applications (SQLite in development) |
| **Google Gemini API** | Embeddings, fit analysis and tailored bullets |
| **NumPy** | Cosine-similarity search over embeddings for RAG |
| **pypdf** | Extracts text from uploaded PDF resumes |
| **Streamlit** | Web frontend |
| **tenacity** | Retries temporary Gemini failures with exponential backoff |
| **slowapi** | Rate limits AI-backed endpoints to protect API quota |
| **pytest** | Unit and API tests with the Gemini API mocked |
| **Ruff** | Linting |
| **Docker & Docker Compose** | Containers for the frontend, backend and database |
| **GitHub Actions** | CI: runs linting and tests on every push and pull request |
| **Render** | Hosting for the backend, frontend and PostgreSQL |

---

## API Endpoints

Interactive docs are available at `/docs` when the backend is running. All endpoints except `/health` require an `X-API-Key` header.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/resumes` | Save a resume from pasted text |
| `POST` | `/resumes/upload` | Upload a PDF resume |
| `GET` | `/resumes/{id}` | Get a resume |
| `POST` | `/jobs` | Add a job and start its fit analysis (`202 Accepted`) |
| `GET` | `/jobs` | List jobs, optionally filtered by `?status=` |
| `GET` | `/jobs/stats` | Counts by status and average fit score |
| `GET` | `/jobs/{id}` | Get a job with its full analysis |
| `PATCH` | `/jobs/{id}` | Update a job's status or notes |
| `DELETE` | `/jobs/{id}` | Delete a job |
| `POST` | `/jobs/{id}/analyze` | Retry a failed analysis |
| `POST` | `/jobs/{id}/tailor` | Generate tailored resume bullets |

---

## Project Structure

```
ai-job-application-assistant/
├── .github/workflows/ci.yml   # GitHub Actions: lint and test on every push
├── backend/
│   ├── app/
│   │   ├── main.py            # App setup, error handling, logging, rate limiting
│   │   ├── config.py          # Settings loaded from environment variables
│   │   ├── database.py        # Database engine and sessions
│   │   ├── models.py          # Database tables
│   │   ├── schemas.py         # API request and response shapes
│   │   ├── security.py        # API key check
│   │   ├── limiter.py         # Rate limiter
│   │   ├── routes/            # HTTP endpoints
│   │   └── services/          # Gemini calls, retrieval, chunking, background jobs
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── streamlit_app.py
│   ├── api_client.py
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml
└── .env.example
```

---

## Running Locally

### Prerequisites

- Python 3.15
- A Google Gemini API key from [Google AI Studio](https://aistudio.google.com/)

### Setup

```bash
git clone https://github.com/rynemiller/ai-job-application-assistant.git
cd ai-job-application-assistant

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1

cp .env.example .env               # then fill in your keys
pip install -r backend/requirements.txt -r frontend/requirements.txt
```

### Run

In one terminal:

```bash
cd backend
uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd frontend
streamlit run streamlit_app.py
```

Open http://localhost:8501. API docs are at http://127.0.0.1:8000/docs.

### With Docker

```bash
docker compose up --build
```

### Environment variables

| Variable | Description | Required |
| --- | --- | --- |
| `GEMINI_API_KEY` | Google Gemini API key | Yes |
| `APP_API_KEY` | Shared key the frontend uses to call the backend | Yes |
| `DATABASE_URL` | Database connection string (defaults to local SQLite) | No |

---

## Running Tests

```bash
cd backend
pytest -v
```

Tests use an in-memory database and a mocked Gemini API, so they need no API key and make no network calls. CI runs them, along with Ruff, on every push and pull request.

---

## Design Decisions


- **A separate FastAPI backend instead of calling Gemini from Streamlit:** keeps the API key and business logic on the server, and lets any client (a React app, a mobile app) reuse the same API.
- **Structured output validated with Pydantic:** Gemini must answer in a fixed JSON shape, and every answer is validated like untrusted input before it reaches the database.
- **RAG for a single resume:** one resume is small enough to send whole, so retrieval mainly earns its keep by grounding results in quoted evidence. It becomes essential once the app supports multiple documents. At larger scale, embeddings would move to pgvector instead of in-memory NumPy search.
- **Background tasks:** AI analysis takes several seconds, so the API returns `202 Accepted` immediately and the client polls for the result. At scale, FastAPI's in-process background tasks would be replaced by a task queue (Celery or RQ with Redis) that survives restarts and retries failed jobs.
- **Retries and rate limiting:** temporary Gemini errors (503, 429) are retried with exponential backoff, and AI endpoints are rate limited per client to protect the API quota.

---

## Potential Future Improvements

- User accounts and authentication (OAuth or JWT) instead of a shared API key
- Database migrations with Alembic
- A task queue for background jobs
- Support for multiple documents (project write-ups, cover letters)
- Cover letter generation

---

## Author

**Ryne Miller** · [LinkedIn](https://www.linkedin.com/in/ryne-miller-255814435/) · [GitHub](https://github.com/rynemiller)