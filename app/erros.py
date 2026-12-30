"""Respostas de erro padronizadas em JSON: {"erro": "..."}."""

from flask import Flask, jsonify

from app import repo


def registrar(app: Flask) -> None:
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
    def rota_inexistente(_exc):
        return jsonify({"erro": "Rota não encontrada"}), 404
