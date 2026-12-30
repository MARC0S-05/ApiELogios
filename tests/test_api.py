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
        client.get("/elogios/aleatorio?chat_id=42&canal=telegram").get_json()["id"]
        for _ in range(5)
    ]
    assert len(set(vistos)) == 5


def test_aleatorio_sem_elogios(app):
    with app.app_context():
        from api import db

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


def test_persistencia_apos_reabrir(app, tmp_path):
    client = app.test_client()
    criado = client.post("/elogios", json={"mensagem": "Sobrevive ao restart"}).get_json()
    from api.app import create_app

    novo_client = create_app(database_path=tmp_path / "elogios.db").test_client()
    assert novo_client.get(f"/elogios/{criado['id']}").status_code == 200
