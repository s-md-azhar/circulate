# Deploying Circulate (100% Free-Tier Stack)

Circulate is structured so every layer deploys independently on free hosting tiers with zero paid APIs or external hotlink dependencies. Pre-built deployment manifests (`render.yaml` and `web/vercel.json`) are committed at the repository root and `/web`.

> **Note on cold starts**: Free-tier compute sleeps after inactivity. Circulate's UI automatically displays a `"Waking up the server (free tier)..."` notice whenever a request exceeds 2.5s, and the Go API isolates ML cold starts behind a 500ms timeout + circuit breaker so browsing and listing creation keep working.

---

## 1. Database — Neon (Free Tier)

- **Free-tier limits**: 0.5 GB storage, 100 CU-hours/month, auto-suspends after 5 minutes of inactivity (~500ms–1s wake latency).
- **Steps**:
  1. Create a free Neon project (`Postgres 16`) at [neon.tech](https://neon.tech).
  2. Copy the pooled or direct connection string (`postgres://<user>:<pass>@<host>/<db>?sslmode=require`).
  3. No manual migration tool is required: the Go API executes `/db/migrations/000001_init.up.sql` via `golang-migrate` on startup and seeds 8 categories + 200 listings from `/db/seed/seed.sql` when `SEED_ON_EMPTY=true` and `listings` is empty (`pg_trgm` is supported natively on Neon).

---

## 2. ML Service — Hugging Face Spaces (Docker) or Render Free

### Option A: Hugging Face Spaces (Recommended for ML — 16 GB RAM free)
- **Free-tier limits**: 2 vCPU, 16 GB RAM, sleeps after 48 hours of inactivity.
- **Steps**:
  1. Create a new **Docker** Space (Blank template).
  2. Push `/ml` + `infra/ml.Dockerfile` (or mirror the repo and point `Dockerfile` to `infra/ml.Dockerfile`), and include Hugging Face Space metadata in the Space's `README.md`:
     ```yaml
     title: Circulate ML
     sdk: docker
     app_port: 8000
     ```
  3. The Space exposes `https://<your-space>.hf.space` (`GET /health`, `POST /predict`, `GET /model-info`, `GET /metrics`).

### Option B: Render Free Web Service
- **Free-tier limits**: 512 MB RAM, 0.1 CPU, spins down after 15 minutes of inactivity (~30–50s cold start).
- Because the Ridge + TF-IDF artifact is **1.60 MB** and `ml` omits `pandas` at serving time (`--workers 1`), the container runs well inside Render's 512 MB limit.
- **Steps**: Connect this repo on Render using the root `render.yaml` Blueprint (or create a Docker Web Service pointing to `infra/ml.Dockerfile` with context `.` and health check `/health`).

---

## 3. Go API — Render (Free Web Service)

- **Free-tier limits**: 512 MB RAM, 0.1 CPU, spins down after 15 minutes idle.
- **Steps**:
  1. In Render, click **New + -> Blueprint** and select this GitHub repository (uses `render.yaml`).
  2. Set the secret/environment variables below (`DATABASE_URL`, `ML_SERVICE_URL`, `CORS_ALLOWED_ORIGINS`).
  3. Verify `https://<your-api>.onrender.com/healthz` returns `200 OK` with `"db":{"status":"ok"}`.

---

## 4. Frontend — Vercel (Hobby Plan)

- **Free-tier limits**: 100 GB bandwidth/month, 10s serverless function execution timeout.
- **Steps**:
  1. Import the GitHub repository in Vercel.
  2. Set **Root Directory** to `web` (reads `web/vercel.json`).
  3. Add `NEXT_PUBLIC_API_URL=https://<your-api>.onrender.com` and `INTERNAL_API_URL=https://<your-api>.onrender.com`.
  4. Deploy, then copy the resulting Vercel URL into Render's `CORS_ALLOWED_ORIGINS` (`https://<your-app>.vercel.app`) and redeploy/restart the API.

---

## Environment Variable Reference

| Service | Variable | Required | Default / Example | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **API** | `API_PORT` / `PORT` | Yes (Render sets `PORT`) | `8080` | HTTP listen port |
| **API** | `DATABASE_URL` | Yes | `postgres://...@.../circulate?sslmode=require` | Neon/Postgres DSN |
| **API** | `ML_SERVICE_URL` | Yes | `https://<space>.hf.space` | Upstream ML base URL |
| **API** | `ML_TIMEOUT_MS` | No | `500` | Per-call timeout before fallback |
| **API** | `CORS_ALLOWED_ORIGINS` | Yes | `https://circulate.vercel.app` | Comma-separated web origins |
| **API** | `SEED_ON_EMPTY` | No | `true` | Seed 200 items when DB is empty |
| **API** | `MIGRATIONS_PATH` | No | `/app/db/migrations` | Path to SQL migrations |
| **API** | `SEED_PATH` | No | `/app/db/seed/seed.sql` | Path to idempotent seed script |
| **API** | `LOG_LEVEL` | No | `info` | `slog` JSON log level |
| **ML** | `PORT` / `ML_PORT` | No | `8000` | Uvicorn listen port |
| **ML** | `MODEL_ARTIFACT_PATH` | No | `/app/artifacts/price_model.joblib` | Trained Ridge bundle path |
| **ML** | `MODEL_INFO_PATH` | No | `/app/artifacts/model-info.json` | Training metrics JSON path |
| **Web** | `NEXT_PUBLIC_API_URL` | Yes | `https://<your-api>.onrender.com` | Browser API base URL |
| **Web** | `INTERNAL_API_URL` | Yes | `https://<your-api>.onrender.com` | Server-side Next.js API URL |
