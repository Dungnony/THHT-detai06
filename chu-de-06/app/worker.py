import sqlite3
import time
from contextlib import closing

from pika.exceptions import AMQPError
from pydantic import ValidationError

from app import broker, database
from app.common import Tuition, log, now


def receive(channel, delivery, properties, body):
    received = now()
    try:
        item = Tuition.model_validate_json(body)
        log("received", source="amqp", request_id=item.request_id, received_at=received,
            redelivered=delivery.redelivered)
        database.record(item, "amqp", received)
    except (ValidationError, database.Conflict) as exc:
        log("rejected", request_id=properties.message_id, reason=type(exc).__name__)
        channel.basic_reject(delivery.delivery_tag, requeue=False)
        return
    channel.basic_ack(delivery.delivery_tag)


def main():
    while True:
        try:
            database.initialize()
            with closing(broker.connect()) as connection:
                channel = connection.channel()
                broker.declare(channel)
                channel.basic_qos(prefetch_count=1)
                channel.basic_consume(broker.QUEUE, receive, auto_ack=False)
                log("worker_ready", queue=broker.QUEUE)
                channel.start_consuming()
        except (AMQPError, OSError, sqlite3.OperationalError) as exc:
            log("retry", reason=str(exc))
            time.sleep(2)


if __name__ == "__main__":
    main()
