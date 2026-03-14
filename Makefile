.PHONY: install run test lint list-pipelines

install:
	python3 -m pip install -e .[dev]

run:
	uvicorn app.main:app --reload --port 8000

test:
	pytest

list-pipelines:
	python3 -m app.pipelines.list_jobs

preview-bigquery:
	python3 scripts/bigquery_history_preview.py --user-id "$${USER_ID:-u1}" --source-sku "$${SOURCE_SKU:-sku_cleanser_01}" --limit "$${LIMIT:-10}"
