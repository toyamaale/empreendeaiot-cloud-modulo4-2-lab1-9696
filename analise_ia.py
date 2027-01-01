"""Deteccao de anomalias em eventos IoT - aluno-9696."""

from functools import lru_cache

import numpy as np
from sklearn.ensemble import IsolationForest


SEMENTE = 9696
TOTAL_TREINAMENTO = 1000
CONTAMINACAO = 0.05


def gerar_dados_treinamento():
    """Gera uma base sintetica de referencia."""
    rng = np.random.default_rng(SEMENTE)

    temperaturas = rng.normal(
        loc=25.0,
        scale=3.0,
        size=TOTAL_TREINAMENTO
    )

    umidades = rng.normal(
        loc=55.0,
        scale=10.0,
        size=TOTAL_TREINAMENTO
    )

    return np.column_stack((
        temperaturas,
        np.clip(umidades, 0, 100)
    ))


@lru_cache(maxsize=1)
def obter_modelo():
    """Treina e reutiliza o modelo durante a execucao."""
    modelo = IsolationForest(
        n_estimators=100,
        contamination=CONTAMINACAO,
        random_state=SEMENTE,
        n_jobs=1
    )

    modelo.fit(gerar_dados_treinamento())

    return modelo


def analisar_eventos(eventos):
    """Classifica eventos validos sem alterar a persistencia."""
    resultados = []

    if eventos:
        atributos = np.array([
            [
                evento["temperatura_c"],
                evento["umidade_pct"]
            ]
            for evento in eventos
        ], dtype=float)

        modelo = obter_modelo()

        classificacoes = modelo.predict(atributos)
        scores = modelo.decision_function(atributos)

        for evento, classe, score in zip(
            eventos, classificacoes, scores
        ):
            resultados.append({
                **evento,
                "classificacao": (
                    "ANOMALIA" if classe == -1 else "NORMAL"
                ),
                "score": round(float(score), 6)
            })

    total_anomalias = sum(
        evento["classificacao"] == "ANOMALIA"
        for evento in resultados
    )

    return {
        "aluno_id": "aluno-9696",
        "algoritmo": "Isolation Forest",
        "tipo_aprendizado": "nao supervisionado",
        "origem_treinamento": "dados sinteticos",
        "total_treinamento": TOTAL_TREINAMENTO,
        "contaminacao": CONTAMINACAO,
        "random_state": SEMENTE,
        "total_analisados": len(resultados),
        "total_normais": len(resultados) - total_anomalias,
        "total_anomalias": total_anomalias,
        "eventos": resultados
    }
