PYTHON ?= python3

.PHONY: install test lint run dev bot

install:
	$(PYTHON) -m pip install -r requirements.txt -r requirements-dev.txt

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check .

run:
	$(PYTHON) api/app.py

dev: run

bot:
	$(PYTHON) run_bot.py
