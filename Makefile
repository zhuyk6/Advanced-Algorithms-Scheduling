.PHONY: check format test

check:
	uv run ruff check
	uv run ty check

format:
	uv run ruff format
	uv run ruff check --select I --fix

test:
	uv run pytest
