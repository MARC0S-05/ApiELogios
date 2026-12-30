def test_healthz(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["status"] == "ok"
    assert dados["total"] > 0


def test_pagina_inicial_e_static(client):
    assert client.get("/").status_code == 200
    assert client.get("/static/css/style.css").status_code == 200
    assert client.get("/static/js/script.js").status_code == 200


def test_listagem_e_paginacao(client):
    resp = client.get("/elogios?pagina=1&limite=5")
    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["total"] == 40
    assert dados["pagina"] == 1
    assert dados["limite"] == 5
    assert len(dados["itens"]) == 5
    assert set(dados["itens"][0]) >= {"id", "mensagem", "categoria", "created_at"}


def test_filtro_por_categoria(client):
    dados = client.get("/elogios?categoria=amor").get_json()
    assert dados["total"] > 0
    assert all(item["categoria"] == "amor" for item in dados["itens"])


def test_parametros_invalidos(client):
    assert client.get("/elogios?limite=999").status_code == 400
    assert client.get("/elogios?categoria=inexistente").status_code == 400
    assert client.get("/elogios?pagina=abc").status_code == 400


def test_buscar_por_id(client):
    resp = client.get("/elogios/1")
    assert resp.status_code == 200
    assert resp.get_json()["id"] == 1

    falta = client.get("/elogios/99999")
    assert falta.status_code == 404
    assert falta.get_json() == {"erro": "Elogio não encontrado"}


def test_aleatorio_nao_repite_por_chat(client):
    vistos = [
        client.get("/elogios/aleatorio?chat_id=42&canal=web").get_json()["id"]
        for _ in range(5)
    ]
    assert len(set(vistos)) == 5


def test_aleatorio_sem_elogios(app):
    with app.app_context():
        from app import db

        conn = db.conectar(app.config["DATABASE_PATH"])
        conn.execute("DELETE FROM elogios")
        conn.commit()
        conn.close()
    resp = app.test_client().get("/elogios/aleatorio")
    assert resp.status_code == 404
    assert "erro" in resp.get_json()


def test_criar_validar_e_duplicata(client):
    criado = client.post("/elogios", json={"mensagem": "Novo elogio", "categoria": "animo"})
    assert criado.status_code == 201
    item = criado.get_json()
    assert item["mensagem"] == "Novo elogio"
    assert item["categoria"] == "animo"
    assert item["id"] == 41

    assert client.post("/elogios", json={}).status_code == 400
    assert client.post("/elogios", json={"mensagem": "   "}).status_code == 400
    assert client.post("/elogios", json={"mensagem": "x" * 301}).status_code == 400
    assert client.post("/elogios", json={"mensagem": "x", "categoria": "ruim"}).status_code == 400

    duplicata = client.post("/elogios", json={"mensagem": "Novo elogio"})
    assert duplicata.status_code == 409
    assert "erro" in duplicata.get_json()


def test_atualizar_e_remover(client):
    atualizado = client.put("/elogios/1", json={"categoria": "trabalho"})
    assert atualizado.status_code == 200
    assert atualizado.get_json()["categoria"] == "trabalho"

    assert client.put("/elogios/1", json={}).status_code == 400
    assert client.put("/elogios/99999", json={"mensagem": "x"}).status_code == 404

    removido = client.delete("/elogios/1")
    assert removido.status_code == 200
    assert removido.get_json() == {"removido": 1}
    assert client.get("/elogios/1").status_code == 404
    assert client.delete("/elogios/1").status_code == 404


def test_curtidas(client):
    resp = client.post("/curtidas", json={"elogio_id": 1, "chat_id": "42"})
    assert resp.status_code == 201
    assert resp.get_json() == {"elogio_id": 1, "chat_id": "42", "curtido": True}
    # Idempotente
    assert client.post("/curtidas", json={"elogio_id": 1, "chat_id": "42"}).status_code == 201
    assert client.post("/curtidas", json={"elogio_id": 99999}).status_code == 404
    assert client.post("/curtidas", json={}).status_code == 400


def test_modo_somente_leitura(monkeypatch, tmp_path):
    from app import create_app

    monkeypatch.setenv("API_SOMENTE_LEITURA", "1")
    cliente = create_app(database_path=tmp_path / "readonly.db").test_client()

    assert cliente.get("/healthz").status_code == 200
    assert cliente.get("/api/v1/elogios?limite=2").status_code == 200
    assert cliente.get("/elogios/aleatorio").status_code == 200
    assert cliente.get("/").status_code == 200

    for metodo, rota, payload in [
        ("post", "/api/v1/elogios", {"mensagem": "Bloqueado"}),
        ("put", "/api/v1/elogios/1", {"mensagem": "Bloqueado"}),
        ("delete", "/api/v1/elogios/1", None),
        ("post", "/curtidas", {"elogio_id": 1}),
    ]:
        resp = getattr(cliente, metodo)(rota, json=payload)
        assert resp.status_code == 403, (metodo, rota)
        assert resp.get_json() == {"erro": "Esta API está em modo somente leitura"}


def test_rate_limit(monkeypatch, tmp_path):
    from app import create_app

    monkeypatch.setenv("RATE_LIMIT_MAX", "2")
    monkeypatch.setenv("RATE_LIMIT_WINDOW", "60")
    cliente = create_app(database_path=tmp_path / "limit.db").test_client()

    assert cliente.get("/healthz").status_code == 200
    assert cliente.get("/healthz").status_code == 200
    terceira = cliente.get("/healthz")
    assert terceira.status_code == 429
    assert "erro" in terceira.get_json()
    assert int(terceira.headers["Retry-After"]) >= 1
    # Site e estáticos não entram no limite
    assert cliente.get("/").status_code == 200
    assert cliente.get("/static/css/style.css").status_code == 200


def test_blueprint_reutilizavel_em_prefixo_customizado(tmp_path):
    from flask import Flask

    from app import create_app as criar_core
    from app import db, erros
    from app.blueprints.elogios import elogios_bp

    dev = criar_core("development", database_path=tmp_path / "dev.db", serve_web=False)
    teste = criar_core("testing", database_path=tmp_path / "test.db", serve_web=False)
    assert dev.config["TESTING"] is False
    assert teste.config["TESTING"] is True

    minima = Flask(__name__)
    minima.config["DATABASE_PATH"] = str(tmp_path / "custom.db")
    with minima.app_context():
        conn = db.conectar(minima.config["DATABASE_PATH"])
        db.criar_tabelas(conn)
        conn.close()
    erros.registrar(minima)
    minima.register_blueprint(elogios_bp, url_prefix="/outro/elogios")

    cliente = minima.test_client()
    resp = cliente.get("/outro/elogios?limite=2")
    assert resp.status_code == 200
    assert len(resp.get_json()["itens"]) == 2
    assert cliente.get("/outro/elogios/99999").get_json() == {
        "erro": "Elogio não encontrado"
    }


def test_contrato_v1_e_aviso_legado(client):
    assert client.get("/api/v1/elogios?limite=2").get_json()["limite"] == 2
    legado = client.get("/elogios?limite=2")
    assert legado.status_code == 200
    assert legado.headers.get("Deprecation") == "true"


def test_persistencia_apos_reabrir(app, tmp_path):
    client = app.test_client()
    criado = client.post("/elogios", json={"mensagem": "Sobrevive ao restart"}).get_json()
    from app import create_app

    novo_client = create_app(database_path=tmp_path / "elogios.db").test_client()
    assert novo_client.get(f"/elogios/{criado['id']}").status_code == 200


def test_inicializacao_concorrente_de_workers(tmp_path):
    """Múltiplos processos inicializando o mesmo banco não devem disputar WAL/seed."""
    import os
    import subprocess
    import sys
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path

    from app import db, repo

    raiz = Path(__file__).resolve().parent.parent
    env = {**os.environ, "PYTHONPATH": str(raiz)}
    caminho = tmp_path / "elogios.db"
    script = f"from app import create_app; create_app(database_path={str(caminho)!r})"

    with ThreadPoolExecutor(max_workers=4) as pool:
        resultados = list(
            pool.map(
                lambda _: subprocess.run(
                    [sys.executable, "-c", script],
                    env=env,
                    check=False,
                    capture_output=True,
                    text=True,
                ),
                range(4),
            )
        )
    for res in resultados:
        assert res.returncode == 0, res.stderr

    conn = db.conectar(caminho)
    try:
        assert repo.total(conn) == 40
    finally:
        conn.close()
