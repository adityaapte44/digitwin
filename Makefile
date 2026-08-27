COMPOSE = docker compose --env-file .env -f infra/docker-compose.yml

.PHONY: up down build logs seed test migrate

up:
	$(COMPOSE) up --build

down:
	$(COMPOSE) down -v

build:
	$(COMPOSE) build

logs:
	$(COMPOSE) logs -f

migrate:
	$(COMPOSE) exec api alembic upgrade head

seed:
	$(COMPOSE) exec api python scripts/seed.py

test:
	$(COMPOSE) exec api pytest digitwin/tests -v
