.PHONY: dev ui api ingest nightly test install clean

# Development commands
dev:
	uvicorn app.main:app --reload

ui:
	python ui/app.py

api:
	uvicorn app.main:app --reload

# Utility commands
ingest:
	python -c "print('Put your ingest CLI here if desired')"

nightly:
	python ops/schedule.py

# Testing
test:
	python tests/test_smoke.py

# Setup commands
install:
	pip install -r requirements.txt

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -name "*.pyc" -delete
	rm -rf .chroma/
	rm -rf out/
	rm -f artifacts.db

# Help
help:
	@echo "Personal Factory Makefile"
	@echo ""
	@echo "Development:"
	@echo "  make dev    - Start API server with auto-reload"
	@echo "  make ui     - Start Gradio UI"
	@echo "  make api    - Start API server"
	@echo ""
	@echo "Utilities:"
	@echo "  make nightly - Run maintenance tasks"
	@echo "  make test   - Run smoke tests"
	@echo ""
	@echo "Setup:"
	@echo "  make install - Install dependencies"
	@echo "  make clean  - Clean cache and generated files"
