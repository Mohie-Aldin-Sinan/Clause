# Deployment Guide

This project is configured for a zero-to-low-cost deployment path:

- Backend API: Render free web service
- Celery worker: Render free worker
- PostgreSQL: Supabase free tier
- Redis: Upstash free tier
- Vector DB: Qdrant Cloud free tier
- Object storage: Cloudflare R2 free tier
- Frontend: Vercel free tier

## 1. Render Backend

The root of the repo now includes:

- [render.yaml](C:/Users/Sinan/OneDrive/Desktop/Clause/contract-review/render.yaml)

Backend compatibility shims were added so Render can use the clean commands:

- [backend/main.py](C:/Users/Sinan/OneDrive/Desktop/Clause/contract-review/backend/main.py)
- [backend/app/celery.py](C:/Users/Sinan/OneDrive/Desktop/Clause/contract-review/backend/app/celery.py)

Render commands:

- web:
  - build: `pip install -r requirements.txt && alembic upgrade head`
  - start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- worker:
  - build: `pip install -r requirements.txt`
  - start: `celery -A app.celery worker --loglevel=info`

## 2. Supabase Postgres

1. Create a free Supabase project
2. Copy the connection string
3. Set it as:

```env
DATABASE_URL=postgresql://...
```

If Supabase gives you `postgres://`, the backend normalizes it automatically to `postgresql://`.

Run migrations locally if needed:

```powershell
cd backend
alembic upgrade head
```

## 3. Upstash Redis

1. Create a free Upstash Redis instance
2. Copy the URL
3. Set:

```env
REDIS_URL=redis://...
```

If you do not set `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND`, the backend configuration can inherit from `REDIS_URL`.

## 4. Qdrant Cloud

1. Create a free Qdrant cluster
2. Set:

```env
QDRANT_URL=https://your-qdrant-cluster
QDRANT_API_KEY=...
QDRANT_COLLECTION_NAME=market_clauses
```

3. Seed the collection:

```powershell
cd backend
python scripts\seed_qdrant_benchmarks.py ml_training\data\processed\benchmark_seed_cuad.json --recreate
```

4. Verify:

```powershell
cd backend
python scripts\inspect_qdrant_collection.py --sample-query "liability shall not exceed fees paid in the prior 12 months" --clause-type "Cap On Liability"
```

## 5. Cloudflare R2

Set:

```env
R2_ACCOUNT_ID=...
R2_ACCESS_KEY_ID=...
R2_SECRET_ACCESS_KEY=...
R2_BUCKET_NAME=contract-uploads
```

The app derives the Cloudflare endpoint automatically from `R2_ACCOUNT_ID`.

If R2 is not configured, the app falls back to local disk storage. That is okay for development, but on Render it is ephemeral, so uploaded files can be lost on restart.

## 6. Vercel Frontend

Deploy the `frontend` directory to Vercel.

Set:

```env
VITE_API_URL=https://your-render-service.onrender.com
```

or:

```env
VITE_API_BASE_URL=https://your-render-service.onrender.com/api
```

The frontend supports both.

The repo includes:

- [frontend/vercel.json](C:/Users/Sinan/OneDrive/Desktop/Clause/contract-review/frontend/vercel.json)

## 7. Demo Account

Run this after migrations:

```powershell
cd backend
python scripts\seed_demo_account.py
```

It creates:

- `demo@contractai.in`
- password: `demo1234`

and ensures a pre-analyzed sample contract is visible immediately after login.

## 8. Cold Start

Render free services sleep after inactivity. The frontend includes a hosted-mode wake-up screen that tells users the backend may take around 30 seconds to start.

Optional keep-warm strategy:

- use [cron-job.org](https://cron-job.org) or another free ping service
- ping `https://your-render-service.onrender.com/health` every 14 minutes

## 9. Full Environment Variable Checklist

```env
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
QDRANT_URL=https://your-qdrant-cluster
QDRANT_API_KEY=...
R2_ACCOUNT_ID=...
R2_ACCESS_KEY_ID=...
R2_SECRET_ACCESS_KEY=...
R2_BUCKET_NAME=contract-uploads
JWT_SECRET=generate-a-32-byte-secret
FRONTEND_URL=https://your-vercel-domain.vercel.app
ENVIRONMENT=production
REASONING_PROVIDER=offline
```

Optional:

```env
OPENAI_API_KEY=
OLLAMA_BASE_URL=
OLLAMA_MODEL=
STRIPE_API_KEY=
STRIPE_WEBHOOK_SECRET=
STRIPE_FOUNDER_PRICE_ID=
STRIPE_GROWTH_PRICE_ID=
```

## 10. Recommended Deployment Order

1. Provision Supabase
2. Provision Upstash Redis
3. Provision Qdrant Cloud
4. Provision Cloudflare R2
5. Set backend env vars in Render
6. Deploy Render web service
7. Deploy Render worker
8. Seed Qdrant
9. Run demo seed script
10. Deploy frontend to Vercel
11. Set frontend env vars
12. Test demo login and sample report

## 11. Smoke Test

After backend deployment:

```powershell
cd backend
python scripts\smoke_test_api.py --base-url https://your-render-service.onrender.com
```

## 12. Free-Tier Caveats

- Render can be slow on the first request after sleeping
- Supabase free projects may pause after inactivity
- Upstash has a daily command limit
- R2 fallback on local disk is not persistent on Render
- Free infrastructure is enough for demos, interviews, pilot users, and portfolio review, but not for sustained production traffic
