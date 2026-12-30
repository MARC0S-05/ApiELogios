"""Catálogo inicial de elogios e seed idempotente no SQLite."""

CATEGORIAS = ("amor", "amizade", "animo", "trabalho", "aparencia", "familia", "geral")

# (mensagem, categoria)
mensagens = [
    ("Você é minha Princesa", "amor"),
    ("Você é Dinâmica", "animo"),
    ("Você é uma mulher Incrível", "animo"),
    ("Você é Radiante", "aparencia"),
    ("Você é Bela", "aparencia"),
    ("Você é Amável", "amor"),
    ("Você é uma mulher Guerreira", "animo"),
    ("Você é Talentosa", "trabalho"),
    ("Você é Encantadora", "aparencia"),
    ("Você é Bondosa", "amizade"),
    ("Você é uma namorada Extraordinária", "amor"),
    ("Você é Simpática", "amizade"),
    ("Você é Ótima", "animo"),
    ("Você é Cativante", "aparencia"),
    ("Você é Fiel", "amor"),
    ("Você é Verdadeira", "amizade"),
    ("Você é arte Impecável", "trabalho"),
    ("Você é Fascinante", "aparencia"),
    ("Você é uma Deusa", "aparencia"),
    ("Você é Esforçada", "trabalho"),
    ("Você é minha Companheira", "amor"),
    ("Você é Amorosa", "amor"),
    ("Você é um céu Deslumbrante", "aparencia"),
    ("Você é Divertida", "amizade"),
    ("Você é Alegre", "animo"),
    ("Você é meu Universo", "amor"),
    ("Você é Carinhosa", "amor"),
    ("Você é Estilosa", "aparencia"),
    ("Você é uma Jóia", "aparencia"),
    ("Você é Maravilhosa", "animo"),
    ("Você é Iluminada", "animo"),
    ("Você é Digníssima", "animo"),
    ("Você é uma mulher Encantadora", "aparencia"),
    ("Você é Afetuosa", "amor"),
    ("Você é Brincalhona", "amizade"),
    ("Você é Formosa", "aparencia"),
    ("Você é Sincera", "amizade"),
    ("Você é Feliz", "animo"),
    ("Você é o abraço que acolhe nossa família", "familia"),
    ("Você é Admirável", "amor"),
]

elogios = [
    {"mensagem": mensagem, "categoria": categoria}
    for mensagem, categoria in mensagens
]


def seed(conn) -> int:
    """Insere apenas mensagens ainda não cadastradas. Retorna quantas inseriu."""
    existentes = {row[0] for row in conn.execute("SELECT mensagem FROM elogios")}
    novos = [
        (item["mensagem"], item["categoria"])
        for item in elogios
        if item["mensagem"] not in existentes
    ]
    if novos:
        conn.executemany(
            "INSERT INTO elogios (mensagem, categoria) VALUES (?, ?)", novos
        )
        conn.commit()
    return len(novos)
