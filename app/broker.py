"""Gửi thông điệp vào RabbitMQ với publisher confirm và kiểm tra định tuyến (YC03, YC06)."""
import json

import pika

from app.common import QUEUE_NAME, RABBITMQ_URL, TuitionRequest, now_iso


def _params() -> pika.URLParameters:
    params = pika.URLParameters(RABBITMQ_URL)
    params.connection_attempts = 1
    params.socket_timeout = 5
    params.blocked_connection_timeout = 5
    return params


def declare_queue(channel) -> None:
    # durable=True: queue còn tồn tại sau khi broker khởi động lại.
    channel.queue_declare(queue=QUEUE_NAME, durable=True)


def publish(req: TuitionRequest, send_id: str, sent_at: str) -> str:
    """Gửi và chờ broker xác nhận. Trả về confirmed_at.

    Ném lỗi nếu broker không kết nối được (AMQPConnectionError),
    từ chối (NackError) hoặc không có queue nhận (UnroutableError).
    """
    connection = pika.BlockingConnection(_params())
    try:
        channel = connection.channel()
        channel.confirm_delivery()          # bật publisher confirm
        declare_queue(channel)              # đảm bảo queue có sẵn kể cả khi worker đang dừng
        channel.basic_publish(
            exchange="",
            routing_key=QUEUE_NAME,
            body=json.dumps(req.model_dump(), ensure_ascii=False).encode("utf-8"),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,            # thông điệp bền vững (ghi xuống đĩa)
                message_id=req.request_id,
                headers={"send_id": send_id, "sent_at": sent_at},
            ),
            mandatory=True,                 # không định tuyến được -> báo lỗi thay vì mất thầm lặng
        )
        return now_iso()                    # tới đây broker đã confirm
    finally:
        try:
            connection.close()
        except Exception:
            pass
