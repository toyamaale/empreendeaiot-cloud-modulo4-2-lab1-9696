
import pytest

import persistencia

from app import app


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    monkeypatch.setattr(
        persistencia,
        "DB_PATH",
        str(tmp_path / "teste_api_9696.db")
    )

    persistencia.inicializar_banco()


@pytest.fixture
def client():
    return app.test_client()


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"
    assert response.get_json()["aluno_id"] == "aluno-9696"


def test_put_sem_nome(client):
    response = client.put("/itens/1", json={})

    assert response.status_code == 400
    assert response.get_json()["erro"] == (
        "campo 'nome' obrigatorio"
    )


def test_put_item_valido(client):
    response = client.put(
        "/itens/sensor-9696",
        json={"nome": "Sensor de temperatura"}
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "id": "sensor-9696",
        "nome": "Sensor de temperatura"
    }


@pytest.mark.parametrize(
    "nome",
    [None, "", "   ", 123, True, [], {}]
)
def test_put_nome_invalido(client, nome):
    response = client.put(
        "/itens/sensor-9696",
        json={"nome": nome}
    )

    assert response.status_code == 400
    assert response.get_json()["erro"] == (
        "campo 'nome' deve ser uma string nao vazia"
    )


@pytest.mark.parametrize(
    "dados",
    [[], ["sensor"], "sensor", 123, True]
)
def test_put_json_nao_objeto(client, dados):
    response = client.put(
        "/itens/sensor-9696",
        json=dados
    )

    assert response.status_code == 400


def test_put_json_malformado(client):
    response = client.put(
        "/itens/sensor-9696",
        data='{"nome":',
        content_type="application/json"
    )

    assert response.status_code == 400


def test_put_sem_corpo(client):
    response = client.put("/itens/sensor-9696")

    assert response.status_code == 400


def test_put_idempotente(client):
    dados = {"nome": "Sensor de temperatura"}

    primeira = client.put(
        "/itens/sensor-9696",
        json=dados
    )

    segunda = client.put(
        "/itens/sensor-9696",
        json=dados
    )

    assert primeira.status_code == 200
    assert segunda.status_code == 200
    assert primeira.get_json() == segunda.get_json()

    with persistencia.conectar() as conexao:
        total = conexao.execute("""
            SELECT COUNT(*)
            FROM itens
            WHERE id = ?
        """, ("sensor-9696",)).fetchone()[0]

    assert total == 1


def test_put_atualiza_item(client):
    primeira = client.put(
        "/itens/sensor-9696",
        json={"nome": "Sensor original"}
    )

    segunda = client.put(
        "/itens/sensor-9696",
        json={"nome": "Sensor atualizado"}
    )

    assert primeira.status_code == 200
    assert segunda.status_code == 200

    with persistencia.conectar() as conexao:
        item = conexao.execute("""
            SELECT id, nome
            FROM itens
            WHERE id = ?
        """, ("sensor-9696",)).fetchone()

    assert item["id"] == "sensor-9696"
    assert item["nome"] == "Sensor atualizado"


def test_persistencia_entre_clientes():
    primeiro_cliente = app.test_client()

    response = primeiro_cliente.put(
        "/itens/sensor-9696",
        json={"nome": "Sensor refrigerado"}
    )

    assert response.status_code == 200

    segundo_cliente = app.test_client()

    response = segundo_cliente.put(
        "/itens/sensor-9696",
        json={"nome": "Sensor refrigerado"}
    )

    assert response.status_code == 200

    with persistencia.conectar() as conexao:
        itens = conexao.execute("""
            SELECT id, nome
            FROM itens
            WHERE id = ?
        """, ("sensor-9696",)).fetchall()

    assert len(itens) == 1
    assert itens[0]["nome"] == "Sensor refrigerado"


def test_resumo_sem_eventos(client):
    response = client.get("/resumo")

    assert response.status_code == 200

    dados = response.get_json()

    assert dados["aluno_id"] == "aluno-9696"
    assert dados["total_recebidos"] == 0
    assert dados["total_processados"] == 0
    assert dados["total_duplicados"] == 0
    assert dados["total_invalidos"] == 0
    assert dados["temperatura_media_c"] is None
