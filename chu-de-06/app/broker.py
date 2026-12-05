import os
from contextlib import closing

import pika

QUEUE = os.getenv("QUEUE_NAME", "tuition.create")


def connect():
    credentials = pika.PlainCredentials(os.environ["RABBITMQ_USER"], os.environ["RABBITMQ_PASS"])
    return pika.BlockingConnection(pika.ConnectionParameters(
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"), credentials=credentials,
        heartbeat=20, socket_timeout=4, stack_timeout=8, blocked_connection_timeout=5))


def declare(channel):
    channel.queue_declare(queue=QUEUE, durable=True)


def publish(item, sent_at):
    with closing(connect()) as connection:
        channel = connection.channel()
        declare(channel)
        channel.confirm_delivery()
        channel.basic_publish(exchange="", routing_key=QUEUE, mandatory=True,
            properties=pika.BasicProperties(content_type="application/json", delivery_mode=2,
                message_id=item.request_id, headers={"sent_at": sent_at}),
            body=item.model_dump_json().encode())
