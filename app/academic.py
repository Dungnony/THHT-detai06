"""Academic: gửi yêu cầu tạo khoản học phí sang Finance theo hai cách.

  POST /sync/tuition  -> gọi REST Finance trực tiếp và chờ kết quả (đồng bộ).
  POST /async/tuition -> gửi thông điệp vào RabbitMQ, trả 202 khi broker xác nhận (bất đồng bộ).
"""
import os
import time

import httpx
import pika
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app import broker
from app.common import TuitionRequest, log_event, new_send_id, now_iso

SERVICE = os.getenv("SERVICE_NAME", "academic")
FINANCE_URL = os.getenv("FINANCE_URL", "http://finance-api:8001").rstrip("/")
FINANCE_TIMEOUT = float(os.getenv("FINANCE_TIMEOUT", "3"))

app = FastAPI(title="Academic", version="1.0")


@app.get("/health")
def health():
    return {"status": "ok", "service": SERVICE, "finance_url": FINANCE_URL,
            "finance_timeout_s": FINANCE_TIMEOUT}


def _ms(start: float) -> int:
    return round((time.perf_counter() - start) * 1000)


@app.post("/sync/tuition")
def sync_tuition(req: TuitionRequest):
    send_id, sent_at, t0 = new_send_id(), now_iso(), time.perf_counter()
    log_event(SERVICE, "sync_sent", request_id=req.request_id, send_id=send_id, sent_at=sent_at)
    result = {"mode": "sync", "request_id": req.request_id, "send_id": send_id, "sent_at": sent_at}
    try:
        r = httpx.post(f"{FINANCE_URL}/charges", json=req.model_dump(),
                       headers={"X-Send-Id": send_id}, timeout=FINANCE_TIMEOUT)
        code = r.status_code
        try:
            result["finance"] = r.json()
        except ValueError:
            result["finance"] = {"raw": r.text[:300]}
        result["status"] = result["finance"].get("status", "unknown")
    except httpx.TimeoutException:
        code, result["status"] = 504, "finance_timeout"
        result["detail"] = f"Finance không phản hồi trong {FINANCE_TIMEOUT}s"
    except httpx.TransportError as exc:
        code, result["status"] = 503, "finance_unavailable"
        result["detail"] = f"Không kết nối được Finance: {type(exc).__name__}"
    result["response_at"], result["elapsed_ms"] = now_iso(), _ms(t0)
    log_event(SERVICE, "sync_response", request_id=req.request_id, send_id=send_id,
              http_status=code, status=result["status"], sent_at=sent_at,
              response_at=result["response_at"], elapsed_ms=result["elapsed_ms"])
    return JSONResponse(status_code=code, content=result)


@app.post("/async/tuition", status_code=202)
def async_tuition(req: TuitionRequest):
    send_id, sent_at, t0 = new_send_id(), now_iso(), time.perf_counter()
    log_event(SERVICE, "async_sent", request_id=req.request_id, send_id=send_id, sent_at=sent_at)
    result = {"mode": "async", "request_id": req.request_id, "send_id": send_id, "sent_at": sent_at}
    try:
        result["confirmed_at"] = broker.publish(req, send_id, sent_at)
        code, result["status"] = 202, "accepted"
    except pika.exceptions.AMQPConnectionError as exc:
        code, result["status"] = 503, "broker_unavailable"
        result["detail"] = repr(exc)[:200]
    except (pika.exceptions.UnroutableError, pika.exceptions.NackError) as exc:
        code, result["status"] = 502, "broker_rejected"
        result["detail"] = repr(exc)[:200]
    result["response_at"], result["elapsed_ms"] = now_iso(), _ms(t0)
    log_event(SERVICE, "async_response", request_id=req.request_id, send_id=send_id,
              http_status=code, status=result["status"], sent_at=sent_at,
              confirmed_at=result.get("confirmed_at"), response_at=result["response_at"],
              elapsed_ms=result["elapsed_ms"])
    return JSONResponse(status_code=code, content=result)
