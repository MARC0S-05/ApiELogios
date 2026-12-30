"""Aplicação web/API do BomplimentsAPI (compatibilidade e dev local).

O núcleo reutilizável está no pacote `app/` na raiz do repositório.
"""

import os
import sys
from pathlib import Path

# Ao rodar `python api/app.py`, sys.path[0] é api/ e `import app` resolveria
# para este próprio arquivo. Colocamos a raiz do repo em primeiro lugar.
RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app import create_app as criar_aplicacao

__all__ = ["app", "create_app"]


def create_app(database_path: str | None = None):
    return criar_aplicacao(database_path=database_path)


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
