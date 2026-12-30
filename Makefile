.PHONY: install test lint run bot

install:
	python -m pip install -r requirements.txt -r requirements-dev.txt

test:
	pytest -q

lint:
	ruff check .

run:
	python api/app.py

bot:
	python run_bot.py
