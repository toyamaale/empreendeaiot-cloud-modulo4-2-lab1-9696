import pytest

import persistencia

from app import app
from simulador_iot import gerar_evento
from consumidor_iot import validar_evento


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    monkeypatch.setattr(
        persistencia,
        "DB_PATH",
        str(tmp_path / "teste_iot.db")
    )

    persistencia.inicializar_banco()


def test_evento_valido():
    evento = gerar_evento()

    assert validar_evento(evento) is None
    assert evento["device_id"] == "sensor-9696"


def test_evento_invalido():
    evento = gerar_evento()
    evento["temperatura_c"] = "invalida"

    motivo = validar_evento(evento)

    assert motivo is not None

    persistencia.salvar_invalido(evento, motivo)

    resumo = persistencia.obter_resumo()

    assert resumo["total_invalidos"] == 1
    assert resumo["total_processados"] == 0


def test_evento_duplicado():
    evento = gerar_evento()

    assert persistencia.salvar_evento(evento) is True
    assert persistencia.salvar_evento(evento) is False

    resumo = persistencia.obter_resumo()

    assert resumo["total_recebidos"] == 2
    assert resumo["total_processados"] == 1
    assert resumo["total_duplicados"] == 1


def test_campo_obrigatorio_ausente():
    evento = gerar_evento()
    del evento["event_id"]

    assert validar_evento(evento) is not None


def test_resumo_pipeline():
    eventos = [gerar_evento() for _ in range(5)]

    for evento in eventos:
        assert validar_evento(evento) is None
        assert persistencia.salvar_evento(evento)

    # Reenvio de um evento ja processado
    assert not persistencia.salvar_evento(eventos[0])

    # Registro de um evento invalido
    invalido = gerar_evento()
    invalido["temperatura_c"] = "invalida"

    motivo = validar_evento(invalido)

    assert motivo is not None

    persistencia.salvar_invalido(invalido, motivo)

    # Consulta do resumo pela API
    client = app.test_client()
    response = client.get("/resumo")

    assert response.status_code == 200

    dados = response.get_json()

    assert dados["aluno_id"] == "aluno-9696"
    assert dados["total_recebidos"] == 7
    assert dados["total_processados"] == 5
    assert dados["total_duplicados"] == 1
    assert dados["total_invalidos"] == 1
