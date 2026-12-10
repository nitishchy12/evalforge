.PHONY: setup doctor dev test lint typecheck evaluate benchmarks docs build clean
setup:
	uv sync --locked --group docs
doctor:
	uv run --locked python -c "import sqlite3,sys; from evalforge import load_tasks; print(sys.version, sqlite3.sqlite_version, len(load_tasks()), 'tasks')"
dev:
	docker compose up --build
test:
	uv run --locked pytest -q
lint:
	uv run --locked ruff format --check app evalforge dashboard tests
	uv run --locked ruff check app evalforge dashboard tests
typecheck:
	uv run --locked mypy app evalforge dashboard
evaluate:
	uv run --locked evalforge demo
benchmarks:
	uv run --locked evalforge audit
	uv run --locked evalforge labs audit
	uv run --locked python -m app.extensions audit
docs:
	uv run --locked --group docs mkdocs build
build:
	uv build --wheel
clean:
	uv cache prune
