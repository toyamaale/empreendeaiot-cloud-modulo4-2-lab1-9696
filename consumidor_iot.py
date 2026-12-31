import json
import math
import os

from datetime import datetime

import pika

from persistencia import (
    inicializar_banco,
    salvar_evento,
    salvar_invalido,
    obter_resumo
)


RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")

FILA = "iot.eventos"
FILA_ERROS = "iot.eventos.invalidos"


def validar_evento(evento):
    if not isinstance(evento, dict):
        return "Evento deve ser um objeto JSON"

    campos = [
        "event_id",
        "device_id",
        "timestamp",
        "temperatura_c",
        "umidade_pct"
    ]

    for campo in campos:
        if campo not in evento:
            return f"Campo obrigatorio ausente: {campo}"

    for campo in ("event_id", "device_id", "timestamp"):
        valor = evento[campo]

        if not isinstance(valor, str) or not valor.strip():
            return f"Campo invalido: {campo}"

    try:
        data = datetime.fromisoformat(evento["timestamp"])

        if data.tzinfo is None:
            return "Timestamp sem fuso horario"

    except ValueError:
        return "Timestamp invalido"

    for campo in ("temperatura_c", "umidade_pct"):
        valor = evento[campo]

        if type(valor) not in (int, float):
            return f"Valor numerico invalido: {campo}"

        if not math.isfinite(valor):
            return f"Valor nao finito: {campo}"

    if not -40 <= evento["temperatura_c"] <= 85:
        return "Temperatura fora da faixa permitida"

    if not 0 <= evento["umidade_pct"] <= 100:
        return "Umidade fora da faixa permitida"

    return None


def processar_mensagem(canal, metodo, propriedades, body):
    try:
        try:
            evento = json.loads(body)
            motivo = validar_evento(evento)

        except (ValueError, UnicodeError):
            evento = {
                "payload_original": body.decode(
                    "utf-8", errors="replace"
                )
            }

            motivo = "JSON invalido"

        if motivo:
            mensagem_erro = {
                "evento": evento,
                "motivo": motivo
            }

            canal.basic_publish(
                exchange="",
                routing_key=FILA_ERROS,
                body=json.dumps(mensagem_erro),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=2
                ),
                mandatory=True
            )

            salvar_invalido(evento, motivo)

            print(
                f"[PROCESSAMENTO] INVALIDO "
                f"evento={json.dumps(evento)} "
                f"motivo={motivo} "
                f"destino={FILA_ERROS}",
                flush=True
            )

        elif salvar_evento(evento):
            print(
                f"[PROCESSAMENTO] PROCESSADO "
                f"event_id={evento['event_id']}",
                flush=True
            )

        else:
            print(
                f"[PROCESSAMENTO] DUPLICADO IGNORADO "
                f"event_id={evento['event_id']}",
                flush=True
            )

        print(
            f"[RESUMO] {json.dumps(obter_resumo())}",
            flush=True
        )

        canal.basic_ack(
            delivery_tag=metodo.delivery_tag
        )

    except Exception as erro:
        print(
            f"[ERRO] Falha no processamento: {erro}",
            flush=True
        )

        canal.basic_nack(
            delivery_tag=metodo.delivery_tag,
            requeue=True
        )

        canal.stop_consuming()


def main():
    inicializar_banco()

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

        canal.queue_declare(
            queue=FILA,
            durable=True
        )

        canal.queue_declare(
            queue=FILA_ERROS,
            durable=True
        )

        canal.confirm_delivery()

        canal.basic_qos(prefetch_count=1)

        canal.basic_consume(
            queue=FILA,
            on_message_callback=processar_mensagem,
            auto_ack=False
        )

        print(
            f"[CONSUMIDOR] Aguardando eventos em {FILA}",
            flush=True
        )

        canal.start_consuming()

    except KeyboardInterrupt:
        print("[CONSUMIDOR] Encerrado", flush=True)

    finally:
        if conexao.is_open:
            conexao.close()


if __name__ == "__main__":
    main()
