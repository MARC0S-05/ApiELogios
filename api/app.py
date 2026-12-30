"""Aplicação web/API do BomplimentsAPI (compatibilidade e dev local).

O núcleo reutilizável está no pacote `app/`.
"""

import os

from app import create_app as criar_aplicacao

__all__ = ["app", "create_app"]


def create_app(database_path: str | None = None):
    return criar_aplicacao(database_path=database_path)


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
