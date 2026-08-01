# Clause

Clause is a full-stack contract review and negotiation workspace built for startup and SMB legal workflows. It combines clause classification, risk scoring, benchmark retrieval, structured reporting, collaboration, and export tools in a single application.

## Highlights

- Upload and analyze contract PDFs through a FastAPI backend and React frontend
- Classify clauses across commercial, liability, IP, privacy, and termination categories
- Score contractual risk and surface high-priority review items
- Compare clauses against benchmark language stored in Qdrant
- Generate structured review reports, comments, negotiation rounds, and shareable workspaces
- Export review outputs and redline-ready artifacts for downstream legal review

## System Overview

### Frontend

- React
- Vite
- Tailwind CSS
- Zustand
- Axios

### Backend

- FastAPI
- SQLAlchemy
- Alembic
- Celery
- PostgreSQL
- Redis

### ML and Retrieval

- DistilBERT / contract-domain BERT checkpoints for clause classification
- XGBoost risk scoring
- Sentence-transformer embeddings
- Qdrant vector search
- LangGraph-based orchestration

### Storage and Hosting

- Cloudflare R2 for object storage
- Render for API and worker hosting
- Supabase PostgreSQL
- Upstash Redis
- Vercel for frontend hosting

## Core Features

- Authentication with JWT-based session flow
- Contract upload, parsing, and asynchronous processing
- Clause-level review with labels, risk indicators, and supporting notes
- Report pages with negotiation history, comments, and sharing controls
- Analytics dashboard for usage and model activity
- Demo account seeding for fast product walkthroughs
- Health and readiness endpoints for hosted environments

## Repository Structure

```text
contract-review/
├── backend/
│   ├── app/
│   ├── alembic/
│   ├── scripts/
│   └── tests/
├── frontend/
│   ├── public/
│   └── src/
├── render.yaml
├── DEPLOYMENT.md
└── README.md
```

## Local Development

### 1. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn main:app --reload
```

Backend runs on `http://127.0.0.1:8000`.

### 2. Worker

```powershell
cd backend
.venv\Scripts\activate
celery -A app.celery worker --loglevel=info
```

### 3. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:5173`.

## Environment Variables

### Backend

```env
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
QDRANT_URL=https://your-qdrant-cluster
QDRANT_API_KEY=...
R2_ACCOUNT_ID=...
R2_ACCESS_KEY_ID=...
R2_SECRET_ACCESS_KEY=...
R2_BUCKET_NAME=contract-uploads
JWT_SECRET=your-secure-secret
FRONTEND_URL=http://localhost:5173
ENVIRONMENT=development
REASONING_PROVIDER=offline
```

Optional:

```env
OPENAI_API_KEY=
OLLAMA_BASE_URL=
OLLAMA_MODEL=
CELERY_BROKER_URL=
CELERY_RESULT_BACKEND=
```

### Frontend

```env
VITE_API_URL=http://127.0.0.1:8000
```

The frontend also accepts:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

## Database and Seeding

Run migrations:

```powershell
cd backend
alembic upgrade head
```

Seed the demo account and sample workspace:

```powershell
cd backend
python scripts\seed_demo_account.py
```

Demo credentials:

- `demo@contractai.in`
- `demo1234`

## Benchmark Seeding

To seed Qdrant with benchmark clause data:

```powershell
cd backend
python scripts\seed_qdrant_benchmarks.py ml_training\data\processed\benchmark_seed_cuad.json --recreate
```

Optional verification:

```powershell
cd backend
python scripts\inspect_qdrant_collection.py --sample-query "liability shall not exceed fees paid in the prior 12 months" --clause-type "Cap On Liability"
```

## Health Endpoints

- `/health`
- `/health/live`
- `/health/ready`
- `/health/runtime`

These endpoints support local diagnostics, hosted health checks, and worker/runtime verification.

## Deployment

The repository includes a free-tier deployment path:

- Render for the FastAPI API and Celery worker
- Supabase for PostgreSQL
- Upstash for Redis
- Qdrant Cloud for vector search
- Cloudflare R2 for object storage
- Vercel for the frontend

Infrastructure configuration is provided in `render.yaml`.

For full deployment steps, see `DEPLOYMENT.md`.

## Testing

Backend tests:

```powershell
cd backend
.venv\Scripts\python -m pytest tests -q
```

## Model Assets

The backend is configured to load local model artifacts for:

- clause classification
- risk scoring
- benchmark retrieval support

Model paths are resolved through backend configuration and can be overridden with environment variables where needed.

## Notes

- When hosted on Render free tier, the backend may take a short time to respond after inactivity.
- If R2 is not configured, the application falls back to local disk storage for development use.
- Production mode requires a secure `JWT_SECRET` and a valid deployed `FRONTEND_URL`.
