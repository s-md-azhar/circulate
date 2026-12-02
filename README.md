# Circulate

> Inspired by Mercari's mission — *"Circulate all forms of value to unleash the potential in all people"* — Circulate is a peer-to-peer marketplace with real-time ML price guidance, resilient circuit-broken service boundaries, and production observability.

[![CI](https://github.com/s-md-azhar/circulate/actions/workflows/ci.yml/badge.svg)](https://github.com/s-md-azhar/circulate/actions/workflows/ci.yml)

**Live Demo:** [LIVE_DEMO_URL_PLACEHOLDER](LIVE_DEMO_URL_PLACEHOLDER) · **Deploy Guide:** [DEPLOY.md](DEPLOY.md)

![Circulate marketplace browse view](docs/screenshots/home.png)

---

## Architecture

```mermaid
flowchart LR
    U["Browser (Next.js App Router)"] -->|"SSR + Client Fetch"| API["Go 1.22 API (chi + pgxpool)"]
    API -->|"Keyset Pagination & pg_trgm"| PG[("PostgreSQL 16")]
    API -->|"POST /predict (500ms timeout + circuit breaker)"| ML["FastAPI + Ridge ML Service"]
    PROM["Prometheus"] -->|"Scrape /metrics"| API
    PROM -->|"Scrape /metrics"| ML
```

---

## Results (Measured Locally)

| Component | Metric | Measured Result | Notes |
| :--- | :--- | :--- | :--- |
| **ML Model** (`ml/scripts/train.py`) | Holdout RMSLE (`mercari-kaggle`) | **`0.47041`** | `360,000` train / `40,000` holdout rows (`400k` seed-42 sample of `1,481,661` valid rows in `train.tsv`) |
| **ML Artifact** | Model size & features | **`1.60 MB`** / `102,547` features | 100k 1–2 word TF-IDF + 3-level category + brand + condition + shipping (`float32`) |
| **ML Container** | Runtime RAM RSS (`docker stats`) | **`216.4 MiB`** (limit `400 MiB`) | No `pandas` at serving time; single Uvicorn worker |
| **API Baseline** (`k6`, 25 VUs, 20s) | Throughput / Latency / Errors | **`186.00 req/s`**, `p50=55.77ms`, **`p95=359.72ms`**, `0.00%` HTTP errors | `3,788` requests across browse, search, `/suggest`, `/healthz` (`34/947` `/suggest` calls degraded gracefully past 500ms timeout) |
| **API with ML Down** (`k6`, 15 VUs, 15s) | Availability & Fallback (`ml` stopped) | **`122.09 req/s`**, `p50=8.38ms`, **`p95=504.25ms`**, **`0.00%` HTTP errors** | `2,976/2,976` checks passed; `POST /listings` returned `201 Created` (`ml_status: "degraded"`) |
| **Go Test Coverage** (`go test -cover`) | Service / Handler / Repo / Total | **`86.1%`** service, **`83.2%`** handler, **`44.8%`** repo, `54.7%` total | Includes `TestPostgresRepositoryIntegration` against live PostgreSQL 16 |
| **Frontend** (Lighthouse, production container) | Mobile & Desktop scores | **Mobile `92` Perf / `100` A11y** (`CLS=0`); **Desktop `100` Perf / `100` A11y** (`CLS=0`, `LCP=0.7s`) | `next/image` WebP optimization (`sharp`), `0` horizontal overflow at `360px`, `768px`, `1280px` |

---

## Run Locally in 3 Commands

```powershell
# 1. Start PostgreSQL, ML service, Go API, Next.js Web, and Prometheus
docker compose up -d --build

# 2. Verify end-to-end health (API + DB + ML model metadata)
Invoke-RestMethod http://localhost:8080/healthz

# 3. Open the marketplace UI in your browser
Start-Process http://localhost:3000
```

> **Windows-safe retraining (optional — the `1.60 MB` artifact is already committed):**
> Place Kaggle's `train.tsv` (or `train.tsv.7z`) in `ml/data/` or repo root and run `python ml/scripts/train.py`. If neither Kaggle data nor credentials exist, `python ml/scripts/download_data.py` falls back to a synthetic generator and marks `data_source="synthetic data"`.

---

## Product Tour

| Listing Detail & Similar Items | Live ML Price Suggestion (`/sell`) | System Health & Breaker (`/status`) |
| :---: | :---: | :---: |
| ![Listing detail view](docs/screenshots/detail.png) | ![Sell listing composer with live ML suggestion](docs/screenshots/sell.png) | ![System health and circuit breaker dashboard](docs/screenshots/status.png) |

---

## Tech Choices & Trade-offs

- **Keyset pagination (`(created_at, id) < ($1, $2)`) vs. `OFFSET`**: Constant-time indexed scans backed by `idx_listings_category_created_id` and `idx_listings_created_id` with zero skipped/duplicate items during concurrent inserts, trading away arbitrary "jump to page 14" UI controls.
- **Linear Ridge (`float32` sparse TF-IDF + OHE) vs. deep transformer**: Trains on `400k` rows in `83.81s`, ships a `1.60 MB` artifact, serves in `~3.6ms` at `216.4 MiB` RAM (`<400 MiB`), and avoids GPU/memory OOMs on free-tier containers while trading nonlinear interaction expressiveness.
- **500ms timeout + circuit breaker (`5` failures -> `open` 30s -> `half-open`) vs. synchronous ML dependency**: Listing creation (`POST /listings`) and price estimation (`POST /suggest`) never fail or hang when ML restarts or spikes in tail latency, returning `ml_status="degraded"` and `suggested_price=null`.
- **PostgreSQL `pg_trgm` GIN index vs. dedicated search cluster**: Keeps infrastructure lean (single Postgres instance) while accelerating `ILIKE '%q%'` substring matching on `listings.title`; easy to swap for OpenSearch later.

---

## Failure Modes Tested

1. **ML Container Stopped (`docker compose stop ml`)**:
   - `POST /suggest` returned `200 OK` with `suggested_price: null, ml_status: "degraded"`.
   - `POST /listings` returned `201 Created` and persisted the listing with `suggested_price_cents: null, ml_status: "degraded"`.
   - Under `15`-VU `k6` load (`1,860` requests), error rate stayed `0.00%`. After `5` consecutive ML failures, the circuit breaker transitioned to `open` (`consecutive_failures: 18`) and short-circuited subsequent calls in `<2ms`.
2. **Automatic Recovery (`docker compose start ml` + 30s cooldown)**:
   - After 30 seconds, the next `POST /suggest` entered `half-open`, succeeded (`ml_status: "ok"`), and reset the breaker to `closed` (`consecutive_failures: 0`).
3. **High-Concurrency GIL Contention (`25` VUs in `k6`)**:
   - Under burst concurrency on a single Python Uvicorn worker (`--workers 1` for `<400 MiB` RAM), `34/947` `/suggest` requests exceeded the 500ms deadline and cleanly degraded (`ml_status: "degraded"`) instead of queuing unboundedly or returning 5xx errors (`0.00%` HTTP failure rate).
4. **Free-Tier Cold Start UX**:
   - Requests taking `>2.5s` surface `"Waking up the server (free tier)..."` in `/`, `/sell`, and `/status` instead of blank spinners.

---

## Observability

- **Structured JSON Logs (`slog`)**: Every Go HTTP request emits `method`, `path`, `route`, `status`, `latency_ms`, and propagated `X-Request-Id` (`api/internal/middleware/middleware.go`).
- **Go API `/metrics`**: `http_requests_total`, `http_request_duration_seconds`, `ml_client_call_duration_seconds`, `ml_client_failures_total{reason}`, and `ml_circuit_breaker_state` (`0=closed`, `1=half-open`, `2=open`).
- **ML Service `/metrics`**: `ml_predictions_total`, `ml_prediction_duration_seconds`, and `ml_input_length_chars` histogram (basic input-length drift signal).
- **Prometheus & `/status`**: `infra/prometheus.yml` scrapes both `api:8080/metrics` and `ml:8000/metrics`; `/status` polls `/healthz` every 10 seconds to show DB latency, ML latency, RMSLE, `data_source`, and circuit breaker state.

---

## Analytical SQL (`/db/queries.md`)

Includes 5 verified PostgreSQL analytical queries (executed against the 200-row seeded database):
1. Top categories by inventory share and total GMV (`DENSE_RANK()`, `SUM(...) OVER ()`)
2. Seller asking price vs. ML `suggested_price_cents` delta and within-15% accuracy
3. Category `p50` / `p90` prices (`PERCENTILE_CONT`)
4. Top-3 newest listings per category (`ROW_NUMBER() OVER (PARTITION BY category_id ...)`)
5. Brand average price ranking within category (`DENSE_RANK()`)

---

## What I'd Do Next

- **Kafka event stream**: Emit `listing.created` and `price.accepted` events out of `POST /listings` (outbox pattern) to compute real-time seller price acceptance rates and retrain triggers.
- **Feature store**: Precompute brand-level price quantiles and category velocity features in Redis/Feast for online inference without bloating the Ridge vocabulary.
- **Canary model rollout**: Route 5–10% of `/predict` traffic to a LightGBM or fine-tuned small transformer candidate alongside Ridge, comparing shadow RMSLE and p99 latency before promotion.
- **Similar-item search via TF-IDF nearest neighbors**: Index listing embeddings (`TruncatedSVD` over the existing TF-IDF matrix + `pgvector`) so "Similar items" ranks semantic matches rather than recency within the category.

---

## Decisions

- **Monorepo Root**: Placed the monorepo at the repository root (`/api`, `/ml`, `/web`, `/db`, `/infra`) so `git remote` maps directly to `github.com/s-md-azhar/circulate`.
- **Windows-Safe Tooling**: Replaced `download_data.sh` with `ml/scripts/download_data.py` and `make train` with `python ml/scripts/train.py`; added `.gitattributes` (`* text=auto eol=lf`) so Linux Docker builds never encounter CRLF issues. Optional `Makefile` included for Unix users.
- **Pre-flight Tooling**: Installed `GrafanaLabs.k6` (`2.4.0`) and `GolangCI.golangci-lint` (`2.15.0`) via `winget`, and `ruff` (`0.8.2`) via `pip`. Skipped `7z` installation because `train.tsv` was already extracted in the workspace root (`data_source="mercari-kaggle"`, `1,482,535` rows).
- **Local Verification Port Override**: Host port `8080` was occupied by an unrelated local Airflow container during verification, so `infra/docker-compose.yml` exposes `${API_HOST_PORT:-8080}:8080` (defaulting to `8080` everywhere else) and local verification/screenshots ran with `API_HOST_PORT=8081` without modifying any other container on the host.
- **Local Placeholder Artwork**: Generated 40 crisp studio PNG thumbnails (`web/public/placeholders/*.png`) with Pillow instead of hotlinking external URLs, ensuring deterministic offline builds and `0` CLS in `next/image`.
- **WCAG AA Contrast Polish**: Kept Mercari Red `#FF333F` for the brand wordmark/logo accent and used `#D91E2A` (`5.33:1` white-on-red contrast) for primary CTA buttons so Lighthouse Accessibility hits `100`.
