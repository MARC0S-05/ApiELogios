"""Pacote reutilizável do BomplimentsAPI.

Montagem em outro projeto:

    from app.blueprints.elogios import elogios_bp
    app.register_blueprint(elogios_bp, url_prefix="/api/v1/elogios")
"""

from flask import Flask, render_template, request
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
