import pytest

from api.app import create_app


@pytest.fixture
def app(tmp_path):
    aplicacao = create_app(database_path=tmp_path / "elogios.db")
    aplicacao.config["TESTING"] = True
    return aplicacao


@pytest.fixture
def client(app):
    return app.test_client()
