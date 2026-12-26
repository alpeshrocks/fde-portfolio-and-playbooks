.PHONY: setup lint typecheck test check results demo

setup:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .

typecheck:
	uv run mypy

test:
	uv run pytest

check: lint typecheck test

results:
	uv run python scripts/aggregate_fde_results.py

demo:
	uv run fdeplaybooks demo
