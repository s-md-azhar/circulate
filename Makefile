# Optional convenience Makefile (all primary scripts are Python/npm for Windows safety)
.PHONY: up down train test lint

up:
	docker compose up -d --build

down:
	docker compose down

train:
	python ml/scripts/train.py

test:
	cd ml && pytest -v
	cd api && go test -cover ./...

lint:
	cd ml && ruff check app scripts tests
	cd api && golangci-lint run
	cd web && npm run lint
