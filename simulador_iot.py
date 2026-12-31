import json
import os
import random
import time
import uuid

from datetime import datetime, timezone

import pika


DEVICE_ID = "sensor-9696"
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
FILA = "iot.eventos"


def gerar_evento():
    return {
        "event_id": str(uuid.uuid4()),
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperatura_c": round(random.uniform(18.0, 42.0), 2),
        "umidade_pct": round(random.uniform(30.0, 85.0), 1)
    }


def publicar_evento(canal, evento, tipo):
    mensagem = json.dumps(evento)

    canal.basic_publish(
        exchange="",
        routing_key=FILA,
        body=mensagem,
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=2
        ),
        mandatory=True
    )

    print(
        f"[INGESTAO] tipo={tipo} evento={mensagem}",
        flush=True
    )


def main():
    conexao = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=RABBITMQ_HOST,
            credentials=pika.PlainCredentials(
                os.environ["RABBITMQ_USER"],
                os.environ["RABBITMQ_PASSWORD"]
                )
        )
    )
    try:
        canal = conexao.channel()
        canal.queue_declare(queue=FILA, durable=True)
        canal.confirm_delivery()

        eventos = []

        # Publica cinco eventos validos
        for _ in range(5):
            evento = gerar_evento()
            eventos.append(evento)
            publicar_evento(canal, evento, "VALIDO")
            time.sleep(1)

        # Reenvia um evento com o mesmo event_id
        publicar_evento(canal, eventos[0], "DUPLICADO")

        # Publica um evento com temperatura invalida
        evento_invalido = gerar_evento()
        evento_invalido["temperatura_c"] = "invalida"

        publicar_evento(
            canal, evento_invalido, "INVALIDO"
        )

        print("[INGESTAO] Total publicado: 7", flush=True)

    finally:
        conexao.close()


if __name__ == "__main__":
    main()
