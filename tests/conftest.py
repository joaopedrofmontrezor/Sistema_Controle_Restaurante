import pytest

from caixa import create_app


@pytest.fixture
def db_path(tmp_path):
    """Arquivo de banco temporário e isolado, para nunca tocar no caixa.db real."""
    return str(tmp_path / "teste.db")


@pytest.fixture
def app(db_path):
    return create_app({"TESTING": True, "DB_PATH": db_path})


@pytest.fixture
def client(app):
    with app.test_client() as client:
        yield client


@pytest.fixture
def lancar(client):
    """Atalho para criar lançamentos nos testes."""
    def _lancar(valor, tipo="entrada", data="2026-08-08", descricao="Teste", **extra):
        resposta = client.post("/api/lancamentos", json={
            "data": data, "tipo": tipo, "descricao": descricao, "valor": valor, **extra,
        })
        assert resposta.status_code == 201, resposta.get_json()
        return resposta.get_json()["id"]
    return _lancar
