.PHONY: install api frontend-install frontend-dev test lint

install:
	python3.12 -m venv .venv
	. .venv/bin/activate && pip install -r requirements.txt

api:
	uvicorn backend.main:app --host 127.0.0.1 --port 8001

frontend-install:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

test:
	pytest -q

lint:
	ruff check .
