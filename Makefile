.PHONY: help up down build logs shell migrate seed test lint clean

help:
	@echo "POSRecon — Dev Commands"
	@echo "  make up        Start all services"
	@echo "  make down      Stop all services"
	@echo "  make build     Rebuild API image"
	@echo "  make logs      Tail API logs"
	@echo "  make shell     Shell into API container"
	@echo "  make migrate   Run Alembic migrations"
	@echo "  make seed      Seed DB with API key + sample data"
	@echo "  make test      Run full test suite"
	@echo "  make lint      Run ruff linter"
	@echo "  make clean     Remove all volumes and images"

up:
	docker compose up -d
	@echo "POSRecon running:"
	@echo "  API     → http://localhost:8003"
	@echo "  Docs    → http://localhost:8003/docs"
	@echo "  MinIO   → http://localhost:9001  (minioadmin/minioadmin)"
	@echo "  Grafana → http://localhost:3003  (admin/posrecon_admin)"

down:
	docker compose down

build:
	docker compose up -d --build posrecon-api posrecon-worker

logs:
	docker compose logs -f posrecon-api

shell:
	docker compose exec posrecon-api bash

migrate:
	docker compose exec posrecon-api alembic upgrade head

seed:
	@curl -s -X POST http://localhost:8003/v1/auth/keys \
		-H "Content-Type: application/json" \
		-d '{"name":"dev-key","rate_limit":100000}' | python3 -m json.tool

test:
	docker compose exec posrecon-api pytest tests/ -v --tb=short

lint:
	cd posrecon-api && ruff check src/ tests/

clean:
	docker compose down -v --rmi local
# Step 1 — infrastructure
docker compose up -d posrecon-postgres posrecon-redis posrecon-rabbitmq posrecon-minio

# Step 2 — wait ~20 seconds, then check health
docker compose ps

# Step 3 — build and start API
docker compose up -d --build posrecon-api

# Step 4 — migrate and seed
docker compose exec posrecon-api alembic upgrade head

docker compose logs posrecon-api --tail 30

docker compose exec posrecon-api python scripts/seed.py --url http://localhost:8003