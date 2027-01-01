import pytest

import persistencia

from app import app
from analise_ia import analisar_eventos


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    monkeypatch.setattr(
        persistencia,
        "DB_PATH",
        str(tmp_path / "teste_ia_9696.db")
    )

    persistencia.inicializar_banco()


def criar_evento(event_id, temperatura, umidade):
    return {
        "event_id": event_id,
        "device_id": "sensor-9696",
        "timestamp": "2026-12-31T12:00:00Z",
        "temperatura_c": temperatura,
        "umidade_pct": umidade
    }


def test_modelo_reprodutivel():
    eventos = [
        criar_evento("normal-9696", 25.0, 55.0),
        criar_evento("anomalia-9696", 42.0, 95.0)
    ]

    from analise_ia import obter_modelo

    obter_modelo.cache_clear()
    primeira = analisar_eventos(eventos)

    obter_modelo.cache_clear()
    segunda = analisar_eventos(eventos)

    assert primeira == segunda


def test_evento_normal():
    evento = criar_evento(
        "normal-9696", 25.0, 55.0
    )

    resultado = analisar_eventos([evento])

    assert resultado["total_normais"] == 1
    assert resultado["total_anomalias"] == 0

    item = resultado["eventos"][0]

    assert item["classificacao"] == "NORMAL"
    assert item["score"] >= 0


def test_evento_anomalo():
    evento = criar_evento(
        "anomalia-9696", 42.0, 95.0
    )

    resultado = analisar_eventos([evento])

    assert resultado["total_anomalias"] == 1
    assert resultado["total_normais"] == 0

    item = resultado["eventos"][0]

    assert item["classificacao"] == "ANOMALIA"
    assert item["score"] < 0


def test_anomalias_sem_eventos():
    client = app.test_client()
    resposta = client.get("/anomalias")

    assert resposta.status_code == 200

    dados = resposta.get_json()

    assert dados["aluno_id"] == "aluno-9696"
    assert dados["total_analisados"] == 0
    assert dados["total_normais"] == 0
    assert dados["total_anomalias"] == 0
    assert dados["eventos"] == []


def test_anomalias_com_eventos():
    persistencia.salvar_evento(
        criar_evento("normal-9696", 25.0, 55.0)
    )

    persistencia.salvar_evento(
        criar_evento("anomalia-9696", 42.0, 95.0)
    )

    client = app.test_client()
    resposta = client.get("/anomalias")

    assert resposta.status_code == 200

    dados = resposta.get_json()

    assert dados["algoritmo"] == "Isolation Forest"
    assert dados["total_treinamento"] == 1000
    assert dados["random_state"] == 9696
    assert dados["total_analisados"] == 2
    assert dados["total_normais"] == 1
    assert dados["total_anomalias"] == 1

    assert len(dados["eventos"]) == 2

    for evento in dados["eventos"]:
        assert "event_id" in evento
        assert "classificacao" in evento
        assert "score" in evento


def test_anomalias_ignora_duplicados_invalidos():
    evento = criar_evento(
        "normal-9696", 25.0, 55.0
    )

    assert persistencia.salvar_evento(evento)
    assert not persistencia.salvar_evento(evento)

    invalido = criar_evento(
        "invalido-9696", "invalida", 55.0
    )

    persistencia.salvar_invalido(
        invalido,
        "Temperatura invalida"
    )

    client = app.test_client()
    resposta = client.get("/anomalias")

    assert resposta.status_code == 200

    dados = resposta.get_json()

    assert dados["total_analisados"] == 1
    assert dados["eventos"][0]["event_id"] == (
        "normal-9696"
    )

    resumo = persistencia.obter_resumo()

    assert resumo["total_recebidos"] == 3
    assert resumo["total_duplicados"] == 1
    assert resumo["total_invalidos"] == 1


def test_analise_nao_altera_banco():
    persistencia.salvar_evento(
        criar_evento("normal-9696", 25.0, 55.0)
    )

    persistencia.salvar_evento(
        criar_evento("anomalia-9696", 42.0, 95.0)
    )

    resumo_antes = persistencia.obter_resumo()
    eventos_antes = persistencia.listar_eventos()

    client = app.test_client()

    primeira = client.get("/anomalias")
    segunda = client.get("/anomalias")

    assert primeira.status_code == 200
    assert segunda.status_code == 200
    assert primeira.get_json() == segunda.get_json()

    assert persistencia.obter_resumo() == resumo_antes
    assert persistencia.listar_eventos() == eventos_antes
