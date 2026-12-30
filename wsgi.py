"""Ponto de entrada WSGI para gunicorn/Docker."""

from app import create_app

app = create_app()
