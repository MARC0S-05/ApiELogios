"""Blueprint reutilizável de elogios (contrato /api/v1/elogios)."""

from flask import Blueprint, current_app, jsonify, request

from app import db, repo

elogios_bp = Blueprint("elogios", __name__)


def _conn():
    return db.conectar(current_app.config["DATABASE_PATH"])


def _exigir_escrita() -> None:
    if current_app.config.get("API_SOMENTE_LEITURA"):
        raise repo.ErroPermissao("Esta API está em modo somente leitura")


def _param_int(nome: str, default: int) -> int:
    bruto = request.args.get(nome)
    if bruto is None:
        return default
    try:
        return int(bruto)
    except ValueError as exc:
        raise repo.ErroValidacao(f"Parâmetro '{nome}' deve ser inteiro") from exc


@elogios_bp.route("", methods=["GET"], strict_slashes=False)
def listar_elogios():
    conn = _conn()
    try:
        return jsonify(
            repo.listar(
                conn,
                pagina=_param_int("pagina", 1),
                limite=_param_int("limite", 20),
                categoria=request.args.get("categoria") or None,
            )
        )
    finally:
        conn.close()


@elogios_bp.route("/aleatorio", methods=["GET"])
def elogio_aleatorio():
    conn = _conn()
    try:
        return jsonify(
            repo.aleatorio(
                conn,
                chat_id=request.args.get("chat_id", "web"),
                canal=request.args.get("canal", "web"),
            )
        )
    finally:
        conn.close()


@elogios_bp.route("/<int:id>", methods=["GET"])
def buscar_elogio(id):
    conn = _conn()
    try:
        return jsonify(repo.buscar(conn, id))
    finally:
        conn.close()


@elogios_bp.route("", methods=["POST"], strict_slashes=False)
def criar_elogio():
    _exigir_escrita()
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise repo.ErroValidacao("Payload JSON inválido; 'mensagem' é obrigatória")
    conn = _conn()
    try:
        return jsonify(
            repo.criar(
                conn,
                mensagem=data.get("mensagem"),
                categoria=data.get("categoria"),
            )
        ), 201
    finally:
        conn.close()


@elogios_bp.route("/<int:id>", methods=["PUT"])
def atualizar_elogio(id):
    _exigir_escrita()
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise repo.ErroValidacao("Payload JSON inválido")
    conn = _conn()
    try:
        return jsonify(
            repo.atualizar(
                conn,
                id,
                mensagem=data.get("mensagem"),
                categoria=data.get("categoria"),
            )
        )
    finally:
        conn.close()


@elogios_bp.route("/<int:id>", methods=["DELETE"])
def remover_elogio(id):
    _exigir_escrita()
    conn = _conn()
    try:
        return jsonify({"removido": repo.remover(conn, id)})
    finally:
        conn.close()


@elogios_bp.route("/curtidas", methods=["POST"])
def curtir_elogio():
    _exigir_escrita()
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise repo.ErroValidacao("Payload JSON inválido")
    elogio_id = data.get("elogio_id")
    chat_id = data.get("chat_id", "web")
    if not isinstance(elogio_id, int) or isinstance(elogio_id, bool) or elogio_id < 1:
        raise repo.ErroValidacao("elogio_id deve ser um inteiro positivo")
    conn = _conn()
    try:
        return jsonify(repo.registrar_curtida(conn, elogio_id, chat_id)), 201
    finally:
        conn.close()
