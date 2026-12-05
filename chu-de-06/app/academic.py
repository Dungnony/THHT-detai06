import os

import httpx
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.common import Tuition, log, now

app = FastAPI(title="Academic — Gửi yêu cầu học phí")


def reply(item, mode, sent_at, code, data, **fields):
    timing = {"sent_at": sent_at, **fields, "response_at": now()}
    log("response", request_id=item.request_id, mode=mode, http_status=code, **timing)
    return JSONResponse({"request_id": item.request_id, **data, **timing}, code)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/sync/tuition", status_code=201)
def sync(item: Tuition):
    sent = now()
    log("sent", mode="rest", request_id=item.request_id, sent_at=sent)
    try:
        response = httpx.post(os.getenv("FINANCE_URL", "http://finance-api:8000") + "/charges",
            json=item.model_dump(), trust_env=False, timeout=float(os.getenv("HTTP_TIMEOUT_SECONDS", "3")))
        code, data = response.status_code, response.json()
    except httpx.TimeoutException:
        code, data = 504, {"detail": "Hết thời gian chờ Finance. Tra cứu theo request_id."}
    except httpx.RequestError:
        code, data = 503, {"detail": "Không kết nối được Finance"}
    except ValueError:
        code, data = 502, {"detail": "Phản hồi Finance không hợp lệ"}
    return reply(item, "rest", sent, code, data)


@app.post("/async/tuition", status_code=202)
def asynchronous(item: Tuition):
    from pika.exceptions import AMQPError
    from app.broker import publish

    sent = now()
    log("sent", mode="amqp", request_id=item.request_id, sent_at=sent)
    try:
        publish(item, sent)
    except (AMQPError, OSError) as exc:
        log("publish_error", request_id=item.request_id, reason=type(exc).__name__)
        return reply(item, "amqp", sent, 503, {"detail": "Chưa xác nhận được việc gửi. Giữ nguyên ID khi thử lại."})
    return reply(item, "amqp", sent, 202, {"status": "accepted"}, confirmed_at=now())
