.PHONY: install lint test ingest dbt-deps dbt-build dbt-docs all

install:
	pip install -r requirements-dev.txt

lint:
	ruff check .

test:
	pytest -q

# Load yesterday (+2 previous days for late attribution) for all sources
ingest:
	python -m ingestion.run --source all --date yesterday --days 3

dbt-deps:
	cd dbt_project && dbt deps --profiles-dir .

dbt-build: dbt-deps
	cd dbt_project && dbt build --profiles-dir .

dbt-docs: dbt-deps
	cd dbt_project && dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .

all: ingest dbt-build
