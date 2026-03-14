.PHONY: help install test lint format clean run-ui run-api validate

help:
	@echo "AI System Architect - Available Commands:"
	@echo ""
	@echo "Run:"
	@echo "  make run-ui      - Run Streamlit Web UI (port 8501)"
	@echo "  make run-api     - Run FastAPI server (port 8000)"
	@echo "  make validate    - Validate setup"
	@echo ""
	@echo "Development:"
	@echo "  make test        - Run tests"
	@echo "  make lint        - Run linting (ruff)"
	@echo "  make format      - Format code (black)"
	@echo "  make clean       - Clean cache files"

# Run commands (path sudah benar untuk struktur saat ini)
run-ui:
	python -m streamlit run ai_system_architect/app/streamlit_app.py

run-api:
	python -m uvicorn ai_system_architect.app.main:app --reload --host 0.0.0.0 --port 8000

run-cli:
	python -m ai_system_architect.app.cli

validate:
	python ai_system_architect/scripts/validate_setup.py

# Development commands
test:
	pytest ai_system_architect/tests/ -v --tb=short

lint:
	ruff check . --exclude venv

format:
	black . --exclude venv

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache

# Setup
install:
	pip install -r requirements.txt

db-init:
	mkdir -p data
