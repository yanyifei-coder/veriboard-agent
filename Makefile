.PHONY: install format lint typecheck test all

install:
	python -m pip install -e ".[dev]"

format:
	python -m ruff format veriboard tests
	python -m ruff check --fix veriboard tests

lint:
	python -m ruff check veriboard tests

typecheck:
	python -m mypy veriboard

test:
	python -m pytest -q

all: lint typecheck test
