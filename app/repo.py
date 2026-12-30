"""Camada de acesso a dados: funções puras sobre uma conexão SQLite."""

import random
import sqlite3

try:
    from . import dados
except ImportError:
    import dados


class ErroValidacao(ValueError):
    """Payload ou parâmetro inválido (HTTP 400)."""


class NaoEncontrado(LookupError):
    """Recurso inexistente (HTTP 404)."""


class Conflito(Exception):
    """Conflito de unicidade ou estado (HTTP 409)."""


class ErroPermissao(PermissionError):
    """Escrita bloqueada por política da API (HTTP 403)."""


MAX_MENSAGEM = 300
MAX_LIMITE = 100


def _item(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "mensagem": row["mensagem"],
        "categoria": row["categoria"],
        "created_at": row["created_at"],
    }


def validar_mensagem(mensagem) -> str:
    if not isinstance(mensagem, str):
        raise ErroValidacao("Mensagem é obrigatória")
    mensagem = mensagem.strip()
    if not mensagem:
        raise ErroValidacao("Mensagem não pode estar vazia")
    if len(mensagem) > MAX_MENSAGEM:
        raise ErroValidacao(f"Mensagem deve ter no máximo {MAX_MENSAGEM} caracteres")
    return mensagem


def validar_categoria(categoria) -> str:
    if categoria is None:
        return "geral"
    if not isinstance(categoria, str) or categoria not in dados.CATEGORIAS:
        raise ErroValidacao("Categoria inválida")
    return categoria


def total(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM elogios").fetchone()[0]


def listar(
    conn: sqlite3.Connection,
    pagina: int = 1,
    limite: int = 20,
    categoria: str | None = None,
) -> dict:
    if pagina < 1 or limite < 1 or limite > MAX_LIMITE:
        raise ErroValidacao(f"pagina deve ser >= 1 e limite entre 1 e {MAX_LIMITE}")
    if categoria is not None:
        categoria = validar_categoria(categoria)

    where = "WHERE categoria = ?" if categoria else ""
    params = (categoria,) if categoria else ()
    qtd = conn.execute(f"SELECT COUNT(*) FROM elogios {where}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT * FROM elogios {where} ORDER BY id LIMIT ? OFFSET ?",
        (*params, limite, (pagina - 1) * limite),
    ).fetchall()
    return {
        "total": qtd,
        "pagina": pagina,
        "limite": limite,
        "itens": [_item(row) for row in rows],
    }


def buscar(conn: sqlite3.Connection, id: int) -> dict:
    row = conn.execute("SELECT * FROM elogios WHERE id = ?", (id,)).fetchone()
    if row is None:
        raise NaoEncontrado("Elogio não encontrado")
    return _item(row)


def marcar_enviado(
    conn: sqlite3.Connection, elogio_id: int, chat_id: str, canal: str
) -> None:
    conn.execute(
        "INSERT INTO enviados (elogio_id, chat_id, canal) VALUES (?, ?, ?)",
        (elogio_id, str(chat_id), canal),
    )
    conn.commit()


def aleatorio(
    conn: sqlite3.Connection, chat_id: str = "web", canal: str = "web"
) -> dict:
    """Sorteia priorizando elogios ainda não enviados a (chat_id, canal).

    Quando todos já foram enviados, reinicia o ciclo para esse par.
    Complexidade: O(N + E) em leitura única + memória O(N).
    A subconsulta NOT EXISTS foi substituída por busca em set (hash), que é O(1) por item.
    """
    if total(conn) == 0:
        raise NaoEncontrado("Nenhum elogio cadastrado")

    chat_id = str(chat_id)
    # 1. Buscar IDs já enviados para esse par em um set (hash) — O(1) por conferência
    enviados = {
        row[0]
        for row in conn.execute(
            "SELECT elogio_id FROM enviados WHERE chat_id = ? AND canal = ?",
            (chat_id, canal),
        )
    }

    # 2. Montar o pool: elogios cujo id NÃO está no set de enviados
    pool = [r for r in conn.execute("SELECT * FROM elogios").fetchall() if r["id"] not in enviados]

    # 3. Se o pool ficou vazio (todos já foram enviados), redefinir o ciclo
    if not pool:
        conn.execute(
            "DELETE FROM enviados WHERE chat_id = ? AND canal = ?",
            (chat_id, canal),
        )
        conn.commit()
        pool = conn.execute("SELECT * FROM elogios").fetchall()

    # 4. Ponderação: 70% de chance de escolher entre os favoritos (curtidos), resto do pool
    curtidos = {
        row[0]
        for row in conn.execute(
            "SELECT elogio_id FROM curtidas WHERE chat_id = ?", (chat_id,)
        )
    }
    favoritos = [row for row in pool if row["id"] in curtidos]
    pool = favoritos if favoritos and random.random() < 0.7 else pool

    row = random.choice(pool)
    marcar_enviado(conn, row["id"], chat_id, canal)
    return _item(row)


def registrar_curtida(conn: sqlite3.Connection, elogio_id: int, chat_id: str) -> dict:
    buscar(conn, elogio_id)
    conn.execute(
        "INSERT OR IGNORE INTO curtidas (elogio_id, chat_id) VALUES (?, ?)",
        (elogio_id, str(chat_id)),
    )
    conn.commit()
    return {"elogio_id": elogio_id, "chat_id": str(chat_id), "curtido": True}


def criar(
    conn: sqlite3.Connection, mensagem, categoria=None
) -> dict:
    mensagem = validar_mensagem(mensagem)
    categoria = validar_categoria(categoria)
    try:
        cur = conn.execute(
            "INSERT INTO elogios (mensagem, categoria) VALUES (?, ?)",
            (mensagem, categoria),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise Conflito("Elogio já cadastrado") from exc
    return buscar(conn, cur.lastrowid)


def atualizar(
    conn: sqlite3.Connection, id: int, mensagem=None, categoria=None
) -> dict:
    buscar(conn, id)
    campos, valores = [], []

    if mensagem is not None:
        campos.append("mensagem = ?")
        valores.append(validar_mensagem(mensagem))
    if categoria is not None:
        campos.append("categoria = ?")
        valores.append(validar_categoria(categoria))

    if not campos:
        raise ErroValidacao("Informe mensagem e/ou categoria para atualizar")

    valores.append(id)
    try:
        conn.execute(
            f"UPDATE elogios SET {', '.join(campos)} WHERE id = ?", valores
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise Conflito("Elogio já cadastrado") from exc
    return buscar(conn, id)


def remover(conn: sqlite3.Connection, id: int) -> int:
    buscar(conn, id)
    conn.execute("DELETE FROM enviados WHERE elogio_id = ?", (id,))
    conn.execute("DELETE FROM curtidas WHERE elogio_id = ?", (id,))
    conn.execute("DELETE FROM elogios WHERE id = ?", (id,))
    conn.commit()
    return id
