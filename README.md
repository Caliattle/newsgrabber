# newsgrabber

Personal news briefing web app. Scrapes articles from RSS/HTML sources 4x/day, summarizes them with Claude Haiku, and publishes a daily digest at midnight.

See `CLAUDE.md` for architecture and conventions, `PRD.md` for the product spec, and `PLAN.md` for the implementation plan.

## Stack

- **Backend**: FastAPI (Python 3.11+) + Uvicorn
- **Frontend**: React 18 SPA behind Nginx
- **Database**: PostgreSQL 15, managed via Alembic
- **Summarization**: Claude Haiku (`ANTHROPIC_API_KEY` required)
- **Orchestration**: Docker Compose for local dev, Kubernetes manifests in `k8s/` for deployment

## Prerequisites

- Docker + Docker Compose
- An Anthropic API key (for the summarize job — the app will start without it, but summarization will fail)

## Quick start (Docker Compose)

From the repo root:

```bash
export ANTHROPIC_API_KEY=sk-ant-...   # optional for login/UI; required for summarize job
make up           # or: docker compose up --build
```

Run `make help` to see all available targets (stack lifecycle, pipeline jobs, tests, psql, reset).

This brings up three services:

| Service   | Port | Notes                                                                   |
|-----------|------|-------------------------------------------------------------------------|
| postgres  | 5432 | db `newsgrabber`, user/pass `postgres`/`postgres`                       |
| backend   | 8000 | FastAPI; runs `alembic upgrade head` on boot                            |
| frontend  | 3000 | React SPA served by Nginx                                               |

Open the app at <http://localhost:3000>. The backend API is at <http://localhost:8000> (health check: `/healthz`, OpenAPI docs: `/docs`).

### First login

The initial Alembic migration seeds a single user and the five topics (Tech, Politics, Business, Sports, Science):

- **username**: `admin`
- **password**: `admin`

Change this before exposing the app to anything beyond localhost. `JWT_SECRET` in `docker-compose.yml` should also be changed for any non-dev use.

## Testing it end-to-end

Once the stack is up, you can exercise the full pipeline manually:

1. **Log in** at <http://localhost:3000> with `admin` / `admin`. The session is stored in an httpOnly cookie.
2. **Pick topics** on the preferences page — only articles from selected topics will show up in the digest.
3. **Run a scrape** (populates `articles`):
   ```bash
   docker compose exec backend python -m backend.jobs.scrape
   ```
4. **Run summarization** (calls Claude Haiku; needs `ANTHROPIC_API_KEY`):
   ```bash
   docker compose exec backend python -m backend.jobs.summarize
   ```
5. **Publish the day's summaries** (flips `is_published=true`):
   ```bash
   docker compose exec backend python -m backend.jobs.publish
   ```
6. **View the digest** at <http://localhost:3000> — today's published summaries appear on the home page, older days under Archive.

In production these three jobs are run by Kubernetes CronJobs defined in `k8s/cronjob-*.yaml` (scrape 4x/day at 6am/12pm/6pm/11pm ET, publish at midnight ET).

### Poking the API directly

```bash
# login and stash the cookie
curl -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin"}' \
  http://localhost:8000/auth/login

# today's digest
curl -b cookies.txt http://localhost:8000/digest

# archive
curl -b cookies.txt http://localhost:8000/archive
```

## Running tests

```bash
docker compose exec backend pytest backend/tests
```

Tests use fixtures in `backend/tests/conftest.py`.

## Running locally without Docker

If you'd rather run the backend on the host:

```bash
# Postgres still runs in Docker
docker compose up -d postgres

cd backend
pip install -r requirements.txt
cd ..
alembic -c db/alembic.ini upgrade head
PYTHONPATH=. uvicorn backend.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm start
```

## Layout

```
backend/        FastAPI app
  routers/      /auth, /topics, /user/topics, /digest, /archive
  jobs/         scrape.py, summarize.py, publish.py (invoked by CronJobs)
  scrapers/     per-topic scrapers (tech, politics, business, sports, science)
  models/       SQLAlchemy models
  tests/        pytest suite
db/             Alembic config + versions/
frontend/       React 18 SPA
k8s/            Deployment, Service, PVC, CronJob, Secret manifests
docker-compose.yml
Dockerfile.backend
```

## Configuration

Everything configurable lives in `backend/config.py` or is read from env vars:

- `DATABASE_URL`, `DATABASE_URL_SYNC` — async and sync Postgres URLs
- `JWT_SECRET` — change before deploying
- `ANTHROPIC_API_KEY` — required by the summarize job
- `APP_TIMEZONE` — pinned to `America/New_York`; drives scraper dedup, publish boundaries, and digest filtering
