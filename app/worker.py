"""Finance Consumer: nhận thông điệp từ tuition.create, ghi khoản thu, ACK SAU KHI COMMIT (YC07)."""
import json
import os
import signal
import sqlite3
import sys
import time

import pika
from pydantic import ValidationError

from app import database
from app.broker import _params, declare_queue
from app.common import QUEUE_NAME, TuitionRequest, log_event, now_iso

SERVICE = os.getenv("SERVICE_NAME", "finance-worker")
# Chỉ dùng cho demo xử lý lặp: chờ N giây giữa COMMIT và ACK để có thời gian "giết" worker.
ACK_DELAY = float(os.getenv("ACK_DELAY_SECONDS", "0"))


def on_message(channel, method, properties, body) -> None:
    received_at = now_iso()
    headers = properties.headers or {}
    send_id = headers.get("send_id")
    base = {"send_id": send_id, "delivery_tag": method.delivery_tag,
            "redelivered": bool(method.redelivered), "channel": "mq"}

    try:
        req = TuitionRequest.model_validate(json.loads(body))
    except (ValueError, ValidationError) as exc:
        # Thông điệp hỏng không bao giờ xử lý được -> bỏ, không đưa lại vào queue.
        log_event(SERVICE, "rejected_invalid", message_id=properties.message_id,
                  received_at=received_at, error=str(exc)[:300], **base)
        channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        return

    log_event(SERVICE, "received", request_id=req.request_id, received_at=received_at, **base)
    try:
        status, row = database.create_charge(req, "mq", send_id, received_at)
    except sqlite3.OperationalError as exc:
        # Lỗi tạm thời (DB bận...) -> trả lại queue để thử lại sau.
        log_event(SERVICE, "db_error", request_id=req.request_id, error=str(exc), **base)
        time.sleep(1)
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        return

    log_event(SERVICE, status, request_id=req.request_id, received_at=received_at,
              processed_at=row["processed_at"], **base)
    if ACK_DELAY:
        log_event(SERVICE, "ack_delay", request_id=req.request_id, seconds=ACK_DELAY)
        time.sleep(ACK_DELAY)
    # created / duplicate / conflict đều đã được ghi nhận -> ack để không xử lý lại mãi.
    channel.basic_ack(delivery_tag=method.delivery_tag)
    log_event(SERVICE, "acked", request_id=req.request_id, acked_at=now_iso(), **base)


def _stop(signum, frame):
    # Trong container, worker là PID 1: phải tự xử lý SIGTERM thì "docker compose stop" mới dừng ngay.
    log_event(SERVICE, "stopping", signal=signum)
    sys.exit(0)


def run() -> None:
    signal.signal(signal.SIGTERM, _stop)
    database.init_db()
    log_event(SERVICE, "started", db_path=database.DB_PATH, queue=QUEUE_NAME, ack_delay=ACK_DELAY)
    while True:
        try:
            connection = pika.BlockingConnection(_params())
            channel = connection.channel()
            declare_queue(channel)
            channel.basic_qos(prefetch_count=1)  # mỗi lần chỉ giữ 1 thông điệp chưa ack
            channel.basic_consume(queue=QUEUE_NAME, on_message_callback=on_message, auto_ack=False)
            log_event(SERVICE, "consuming", queue=QUEUE_NAME)
            channel.start_consuming()
        except pika.exceptions.AMQPError as exc:
            log_event(SERVICE, "broker_disconnected", error=repr(exc)[:200])
            time.sleep(2)  # broker khởi động lại -> thử kết nối lại


if __name__ == "__main__":
    run()
