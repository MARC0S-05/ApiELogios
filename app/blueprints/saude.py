"""Rota de saúde da API."""

from flask import Blueprint, current_app, jsonify

from app import db, repo

saude_bp = Blueprint("saude", __name__)


@saude_bp.route("/healthz", methods=["GET"])
def healthz():
    conn = db.conectar(current_app.config["DATABASE_PATH"])
    try:
        return jsonify({"status": "ok", "total": repo.total(conn)})
    finally:
        conn.close()
