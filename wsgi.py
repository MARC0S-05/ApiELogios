"""Ponto de entrada WSGI para gunicorn/Docker."""

from api.app import create_app

app = create_app()
