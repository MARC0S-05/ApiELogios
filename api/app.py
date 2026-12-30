import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

try:
    from . import db, repo
except ImportError:
    import db
    import repo

# O app roda a partir de api/, mas templates/ e static/ estão na raiz do repo.
BASE_DIR = Path(__file__).resolve().parent.parent


def create_app(database_path: str | Path | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    app.config["DATABASE_PATH"] = str(
        database_path if database_path is not None else db.caminho_db()
    )
    CORS(app)

    conn = db.conectar(app.config["DATABASE_PATH"])
    try:
        db.criar_tabelas(conn)
    finally:
        conn.close()

    def abrir_conexao():
        return db.conectar(app.config["DATABASE_PATH"])

    def param_int(nome: str, default: int) -> int:
        bruto = request.args.get(nome)
        if bruto is None:
            return default
        try:
            return int(bruto)
        except ValueError as exc:
            raise repo.ErroValidacao(f"Parâmetro '{nome}' deve ser inteiro") from exc

    @app.errorhandler(repo.ErroValidacao)
    def erro_validacao(exc):
        return jsonify({"erro": str(exc)}), 400

    @app.errorhandler(repo.NaoEncontrado)
    def nao_encontrado(exc):
        return jsonify({"erro": str(exc)}), 404

    @app.errorhandler(repo.Conflito)
    def conflito(exc):
        return jsonify({"erro": str(exc)}), 409

    @app.errorhandler(404)
    def rota_inexistente(exc):
        return jsonify({"erro": "Rota não encontrada"}), 404

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/healthz", methods=["GET"])
    def healthz():
        conn = abrir_conexao()
        try:
            return jsonify({"status": "ok", "total": repo.total(conn)})
        finally:
            conn.close()

    @app.route("/elogios", methods=["GET"])
    def get_elogios():
        conn = abrir_conexao()
        try:
            resultado = repo.listar(
                conn,
                pagina=param_int("pagina", 1),
                limite=param_int("limite", 20),
                categoria=request.args.get("categoria") or None,
            )
            return jsonify(resultado)
        finally:
            conn.close()

    @app.route("/elogios/aleatorio", methods=["GET"])
    def get_elogio_aleatorio():
        conn = abrir_conexao()
        try:
            item = repo.aleatorio(
                conn,
                chat_id=request.args.get("chat_id", "web"),
                canal=request.args.get("canal", "web"),
            )
            return jsonify(item)
        finally:
            conn.close()

    @app.route("/elogios/<int:id>", methods=["GET"])
    def get_elogio(id):
        conn = abrir_conexao()
        try:
            return jsonify(repo.buscar(conn, id))
        finally:
            conn.close()

    @app.route("/elogios", methods=["POST"])
    def create_elogio():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise repo.ErroValidacao("Payload JSON inválido; 'mensagem' é obrigatória")
        conn = abrir_conexao()
        try:
            item = repo.criar(
                conn,
                mensagem=data.get("mensagem"),
                categoria=data.get("categoria"),
            )
            return jsonify(item), 201
        finally:
            conn.close()

    @app.route("/elogios/<int:id>", methods=["PUT"])
    def update_elogio(id):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise repo.ErroValidacao("Payload JSON inválido")
        conn = abrir_conexao()
        try:
            item = repo.atualizar(
                conn,
                id,
                mensagem=data.get("mensagem"),
                categoria=data.get("categoria"),
            )
            return jsonify(item)
        finally:
            conn.close()

    @app.route("/elogios/<int:id>", methods=["DELETE"])
    def delete_elogio(id):
        conn = abrir_conexao()
        try:
            removido = repo.remover(conn, id)
            return jsonify({"removido": removido})
        finally:
            conn.close()

    @app.route("/curtidas", methods=["POST"])
    def create_curtida():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise repo.ErroValidacao("Payload JSON inválido")
        elogio_id = data.get("elogio_id")
        chat_id = data.get("chat_id", "web")
        if not isinstance(elogio_id, int) or isinstance(elogio_id, bool) or elogio_id < 1:
            raise repo.ErroValidacao("elogio_id deve ser um inteiro positivo")
        conn = abrir_conexao()
        try:
            return jsonify(repo.registrar_curtida(conn, elogio_id, chat_id)), 201
        finally:
            conn.close()

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
