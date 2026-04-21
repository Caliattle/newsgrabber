.PHONY: help up up-d down restart build logs ps \
        migrate scrape summarize publish pipeline \
        test shell-backend psql clean reset

COMPOSE := docker compose

help:
	@echo "newsgrabber — common tasks"
	@echo ""
	@echo "Stack:"
	@echo "  make up          Start postgres + backend + frontend (foreground)"
	@echo "  make up-d        Start the stack detached"
	@echo "  make down        Stop the stack"
	@echo "  make restart     Restart all services"
	@echo "  make build       Rebuild images"
	@echo "  make logs        Tail logs from all services"
	@echo "  make ps          Show service status"
	@echo ""
	@echo "Pipeline:"
	@echo "  make migrate     Run Alembic migrations"
	@echo "  make scrape      Run the scrape job once"
	@echo "  make summarize   Run the summarize job once (needs ANTHROPIC_API_KEY)"
	@echo "  make publish     Run the publish job once"
	@echo "  make pipeline    scrape -> summarize -> publish"
	@echo ""
	@echo "Dev:"
	@echo "  make test        Run pytest inside the backend container"
	@echo "  make shell-backend  Open a shell in the backend container"
	@echo "  make psql        Open psql against the dev database"
	@echo "  make clean       Stop stack and remove containers"
	@echo "  make reset       Stop stack and delete the postgres volume (destructive)"

# --- Stack lifecycle -------------------------------------------------------

up:
	$(COMPOSE) up --build

up-d:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

restart:
	$(COMPOSE) restart

build:
	$(COMPOSE) build

logs:
	$(COMPOSE) logs -f --tail=100

ps:
	$(COMPOSE) ps

# --- Pipeline --------------------------------------------------------------

migrate:
	$(COMPOSE) exec backend alembic -c db/alembic.ini upgrade head

scrape:
	$(COMPOSE) exec backend python -m backend.jobs.scrape

summarize:
	$(COMPOSE) exec backend python -m backend.jobs.summarize

publish:
	$(COMPOSE) exec backend python -m backend.jobs.publish

pipeline: scrape summarize publish

# --- Dev utilities ---------------------------------------------------------

test:
	$(COMPOSE) exec backend pytest backend/tests

shell-backend:
	$(COMPOSE) exec backend bash

psql:
	$(COMPOSE) exec postgres psql -U postgres -d newsgrabber

clean:
	$(COMPOSE) down --remove-orphans

reset:
	$(COMPOSE) down -v --remove-orphans
