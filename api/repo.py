"""Compatibilidade: repositório agora vive em app/repo.py."""

from app.repo import (
    MAX_LIMITE,
    MAX_MENSAGEM,
    Conflito,
    ErroValidacao,
    NaoEncontrado,
    aleatorio,
    atualizar,
    buscar,
    criar,
    listar,
    marcar_enviado,
    registrar_curtida,
    remover,
    total,
    validar_categoria,
    validar_mensagem,
)

__all__ = [
    "MAX_LIMITE",
    "MAX_MENSAGEM",
    "Conflito",
    "ErroValidacao",
    "NaoEncontrado",
    "aleatorio",
    "atualizar",
    "buscar",
    "criar",
    "listar",
    "marcar_enviado",
    "registrar_curtida",
    "remover",
    "total",
    "validar_categoria",
    "validar_mensagem",
]
