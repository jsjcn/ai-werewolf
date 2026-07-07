.PHONY: install backend frontend test lint typecheck demo evolve self-eval docker-up docker-down

install:
	python -m pip install -r requirements.txt
	cd frontend && npm install

backend:
	uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

test:
	python -m pytest backend/tests -q

lint:
	python -m ruff check backend/app backend/tests scripts

typecheck:
	python -m compileall -q backend/app scripts

demo:
	python scripts/run_demo_game.py

evolve:
	python scripts/run_evolution.py --games 20 --generations 1

self-eval:
	python scripts/run_self_evaluation.py

docker-up:
	docker compose up --build

docker-down:
	docker compose down

