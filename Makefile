.PHONY: check format lint build

build:
	npm run build

format:
	python -m ruff format .

lint:
	python -m ruff check .
	python -m ruff format --check .

check: lint build
	python manage.py check
	python manage.py makemigrations --check --dry-run
	python -m pytest -q
