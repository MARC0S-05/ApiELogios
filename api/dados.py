"""Compatibilidade: catálogo e seed agora vivem em app/dados.py."""

from app.dados import CATEGORIAS, elogios, mensagens, seed

__all__ = ["CATEGORIAS", "elogios", "mensagens", "seed"]
