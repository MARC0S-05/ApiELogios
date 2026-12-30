"""Pacote reutilizável do BomplimentsAPI.

Montagem em outro projeto:

    from app.blueprints.elogios import elogios_bp
    app.register_blueprint(elogios_bp, url_prefix="/api/v1/elogios")
"""

import time
from collections import defaultdict, deque

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

from app import db, erros
from app.blueprints.elogios import curtir_elogio, elogios_bp
from app.blueprints.saude import saude_bp
from app.config import BASE_DIR, obter_config

__all__ = ["BASE_DIR", "create_app"]


def create_app(
    config_name: str | None = None,
    database_path: str | None = None,
    serve_web: bool = True,
    legacy_routes: bool = True,
) -> Flask:
    config = obter_config(config_name, database_path)

    aplicacao = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    aplicacao.config.from_object(config)
    CORS(aplicacao)

    conn = db.conectar(aplicacao.config["DATABASE_PATH"])
    try:
        db.criar_tabelas(conn)
    finally:
        conn.close()

    erros.registrar(aplicacao)
    _registrar_rate_limit(aplicacao)
    aplicacao.register_blueprint(saude_bp)
    aplicacao.register_blueprint(elogios_bp, url_prefix="/api/v1/elogios")

    if legacy_routes:
        aplicacao.register_blueprint(
            elogios_bp, name="elogios_legado", url_prefix="/elogios"
        )
        aplicacao.add_url_rule(
            "/curtidas", "curtidas_legado", curtir_elogio, methods=["POST"]
        )

        @aplicacao.after_request
        def avisar_rota_legada(resposta):
            if request.path.startswith("/elogios") or request.path == "/curtidas":
                resposta.headers["Deprecation"] = "true"
                resposta.headers["Link"] = (
                    '</api/v1/elogios>; rel="successor-version"'
                )
            return resposta

    if serve_web:

        @aplicacao.route("/")
        def index():
            return render_template("index.html")

    return aplicacao


def _registrar_rate_limit(aplicacao: Flask) -> None:
    """Rate limit leve em memória por IP, sem dependências externas.

    Não limita o HTML nem os arquivos estáticos para não travar o carregamento
    do site. Com múltiplos workers gunicorn, cada processo mantém seu contador.
    """
    historico: dict[str, deque[float]] = defaultdict(deque)

    @aplicacao.before_request
    def limitar():
        if request.path == "/" or request.path.startswith("/static/"):
            return None
        max_req = aplicacao.config["RATE_LIMIT_MAX"]
        janela = aplicacao.config["RATE_LIMIT_WINDOW"]
        chave = request.remote_addr or "desconhecido"
        agora = time.monotonic()
        fila = historico.get(chave)
        if fila is not None:
            while fila and agora - fila[0] >= janela:
                fila.popleft()
            if not fila:
                del historico[chave]
                fila = None
        if fila is None:
            fila = historico[chave] = deque()
        elif len(fila) >= max_req:
            resposta = jsonify(
                {"erro": "Muitas requisições. Tenta de novo em instantes."}
            )
            resposta.status_code = 429
            resposta.headers["Retry-After"] = str(
                max(1, int(janela - (agora - fila[0])))
            )
            return resposta
        fila.append(agora)
        return None
