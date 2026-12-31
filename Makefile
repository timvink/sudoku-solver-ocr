PORT ?= 8000

.PHONY: serve test

# The web app: reads a sudoku from a photo and shows the next move.
serve:
	uv run uvicorn webapp.server:app --host 127.0.0.1 --port $(PORT)

test:
	uv run pytest
