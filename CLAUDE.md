# newsgrabber

## Architecture

**newsgrabber** is a personal news briefing web app with the following components:

- **Backend**: FastAPI (Python 3.11+) serving REST API via Uvicorn
- **Frontend**: React 18 SPA served via Nginx
- **Database**: PostgreSQL 15 with Alembic migrations
- **Summarization**: Claude API (Haiku model) for article summarization
- **Orchestration**: Kubernetes (home server) with CronJobs for scraping/publishing
- **Local dev**: Docker Compose mirroring K8s services

### Data Flow

1. CronJobs trigger scraper scripts 4x/day (6am, 12pm, 6pm, 11pm)
2. Scrapers fetch articles from RSS/HTML sources, deduplicate by URL per calendar day
3. Summarization job calls Claude Haiku to produce 2-3 sentence summaries
4. Publish job runs at midnight, marking day's summaries as published
5. Users see published summaries in the Today's Digest view

### Key Design Decisions

- JWT auth stored in httpOnly cookies (no localStorage)
- Single user; account seeded via migration
- RSS feeds preferred over HTML scraping for stability
- APP_TIMEZONE pinned to `America/New_York` for all date logic
- Scraper deduplication uses unique index on (url, DATE(scraped_at))

## Conventions

- **Python**: Black formatting, type hints, async where possible
- **API**: RESTful, JSON responses, snake_case keys
- **Database**: Alembic for all schema changes, models in `backend/models/`
- **Config**: Environment variables for secrets, `backend/config.py` for app settings
- **APP_TIMEZONE**: `America/New_York` — used by scrapers (deduplication), publish job (date boundaries), and digest API (current day filtering). Defined in `backend/config.py`.
- **Tests**: pytest with fixtures in `backend/tests/conftest.py`
- **Frontend**: Functional components, React Router for navigation
