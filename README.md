# Clause

**A contract review and negotiation workspace for startups and small businesses.**

[Walkthrough with screenshots and sample outputs](https://mohie-aldin-sinan.github.io/Clause/) · recorded run on a sample contract, not a live service

Clause reads a contract PDF, splits it into clauses, labels each one (liability, IP, privacy, termination and more), scores its risk, checks it against your own playbook rules and benchmark language, and produces a structured review report. Teams can then comment on clauses, run negotiation rounds, share the workspace and export redline-ready drafts.

---

## Table of contents

- [Features](#features)
- [How a contract is analysed](#how-a-contract-is-analysed)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Quick start (local)](#quick-start-local)
- [Configuration](#configuration)
- [Testing](#testing)
- [Deployment](#deployment)
- [Project structure](#project-structure)
- [Limitations](#limitations)

---

## Features

- **Contract upload and processing.** PDFs are stored in object storage and analysed asynchronously by a background worker.
- **Clause-level review.** Each clause gets a label, a risk indicator and supporting notes.
- **Risk scoring.** A gradient-boosted model (XGBoost) scores each clause, and high-priority items are surfaced first.
- **Playbook checks.** Your own rules (for example, "liability cap must be at least 12 months of fees") are evaluated against each clause.
- **Benchmark comparison.** Clause language is compared against benchmark clauses stored in Qdrant.
- **Reports.** Structured review reports with executive summary, negotiation history and comments.
- **Collaboration.** Clause comments, negotiation rounds, sharing links and an audit log.
- **Exports.** Review outputs and redline-ready revised drafts.
- **Analytics and billing.** A usage dashboard, and Stripe checkout with webhook handling.

## How a contract is analysed

Each upload becomes a background job. The job runs a LangGraph pipeline of eight nodes, each adding to a shared state object.

```mermaid
flowchart LR
    U[Upload PDF] --> Q[(Object storage)]
    Q --> W{{Celery worker}}
    W --> I[1 · Ingestion<br/>extract text and pages]
    I --> C[2 · Classification<br/>label each clause]
    C --> R[3 · Risk scoring<br/>XGBoost]
    R --> P[4 · Playbook review<br/>your rules]
    P --> M[5 · Market comparison<br/>benchmark clauses]
    M --> S[6 · Reasoning<br/>explain each finding]
    S --> V[7 · Validation<br/>check consistency]
    V --> RP[8 · Reporter<br/>build the report]
    RP --> DB[(PostgreSQL)]
```

The graph is defined in `backend/app/agents/graph.py`. Each node is a separate module in `backend/app/agents/nodes/`.

**Reasoning providers.** The reasoning step can run in three modes, chosen with `REASONING_PROVIDER`:

| Mode | What it does |
|---|---|
| `offline` (default) | Deterministic templates. No external calls, so it works without keys. |
| `openai` | Uses an OpenAI model for explanations, when `OPENAI_API_KEY` is set. |
| `ollama` | Uses a local Ollama model. |

## Architecture

```mermaid
flowchart TB
    subgraph Client
        FE[React app<br/>Vite · Tailwind · Zustand]
    end

    subgraph API [FastAPI backend]
        AUTH[Auth · JWT]
        CON[Contracts]
        REP[Reports]
        PB[Playbook]
        AN[Analytics]
        PAY[Payments · Stripe]
        HEALTH[Health checks]
    end

    subgraph Workers
        CEL[Celery worker<br/>analysis and monitoring tasks]
    end

    subgraph Data
        PG[(PostgreSQL)]
        RD[(Redis<br/>broker and results)]
        QD[(Qdrant<br/>benchmark vectors)]
        R2[(Object storage<br/>Cloudflare R2)]
    end

    FE -->|JSON over HTTPS| API
    API --> PG
    API --> R2
    API -->|enqueue| RD --> CEL
    CEL --> PG
    CEL --> R2
    CEL --> QD
    PAY -.->|webhooks| API
```

The frontend's routes and API clients are in `frontend/src/pages/` and `frontend/src/api/`. Database schema changes are managed with Alembic (`backend/alembic/versions/`).

## Tech stack

**Frontend:** React 19, Vite, Tailwind CSS, Zustand, React Router, Axios

**Backend:** FastAPI, SQLAlchemy 2, Alembic, Celery, Redis, PostgreSQL

**Machine learning and retrieval:**
- Clause classification with a contract-domain BERT-style tokenizer and model, falling back to keyword heuristics when no trained weights are present
- XGBoost for risk scoring
- Sentence-transformer embeddings and Qdrant vector search over benchmark clauses
- LangGraph for orchestrating the analysis pipeline

**Hosting:** Render (API and worker), Supabase PostgreSQL, Upstash Redis, Cloudflare R2, Vercel (frontend)

## Quick start (local)

The fastest way to run all services is Docker Compose. It starts PostgreSQL 15, Redis 7 and Qdrant:

```bash
docker compose up -d
```

**Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # fill in the values described below
alembic upgrade head
uvicorn main:app --reload        # http://127.0.0.1:8000
```

**Worker** (in a second terminal, with the same virtual environment)

```bash
cd backend
celery -A app.celery worker --loglevel=info
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

**Optional: demo data.** `python scripts/seed_demo_account.py` creates a demo account and a sample workspace. Its login email and password come from the `DEMO_EMAIL` and `DEMO_PASSWORD` settings.

**Optional: benchmark data.** `python scripts/seed_qdrant_benchmarks.py <seed-file> --recreate` loads benchmark clauses into Qdrant. `scripts/inspect_qdrant_collection.py` checks the result with a sample query.

## Configuration

**Backend** (`backend/.env`)

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis, used by Celery |
| `QDRANT_URL`, `QDRANT_API_KEY` | Vector store for benchmarks |
| `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME` | Object storage for uploads |
| `JWT_SECRET` | Signs session tokens. Use a long random value. |
| `FRONTEND_URL` | Allowed origin for CORS |
| `ENVIRONMENT` | `development` or `production` |
| `REASONING_PROVIDER` | `offline` (default), `openai` or `ollama` |
| `OPENAI_API_KEY`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | Optional, for those providers |

**Frontend** (`frontend/.env`)

| Variable | Purpose |
|---|---|
| `VITE_API_URL` | Backend base URL, e.g. `http://127.0.0.1:8000` |

## Testing

```bash
cd backend
pytest tests -q
```

The suite covers authentication and profiles, health endpoints, analytics, audit logging, playbooks, launch features, and sharing and negotiation rounds. The same command runs in GitHub Actions on every change to `backend/` (see `.github/workflows/backend-ci.yml`).

## Deployment

`render.yaml` defines the backend as a Render web service. It installs dependencies, runs `alembic upgrade head` and starts Uvicorn, with a health check on `/health`. `DEPLOYMENT.md` covers the full free-tier setup for the hosted services.

## Project structure

```text
Clause/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph graph and the eight analysis nodes
│   │   ├── ml/              # classifier, risk scorer, embeddings, feature extraction
│   │   ├── models/          # SQLAlchemy models
│   │   ├── routers/         # API routes
│   │   ├── services/        # business logic and integrations
│   │   └── tasks/           # Celery tasks
│   ├── alembic/             # database migrations
│   ├── scripts/             # seeding and inspection scripts
│   └── tests/
├── frontend/
│   └── src/
│       ├── api/             # typed API clients
│       ├── pages/           # application screens
│       ├── store/           # Zustand state
│       └── components/
├── docker-compose.yml       # PostgreSQL, Redis and Qdrant for local development
├── render.yaml              # Render deployment blueprint
└── DEPLOYMENT.md
```

## Limitations

- **Trained classifier weights are not included in this repository.** Without them, the classifier uses keyword-based heuristics. The labels are less reliable than with the trained model, and this is the first thing to check if classifications look wrong.
- **This is a decision-support tool, not legal advice.** Every finding should be reviewed by a qualified lawyer before it's relied on.
- **Benchmark coverage is limited** to the clause types in the seed data.
- The reasoning step is deterministic by default, so its explanations are templated unless an OpenAI or Ollama provider is configured.
