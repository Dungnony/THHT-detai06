"""Finance API: tạo khoản thu qua REST (luồng đồng bộ) và tra cứu khoản thu."""
import os
import sqlite3
import time

from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse

from app import database
from app.common import TuitionRequest, log_event, now_iso

SERVICE = os.getenv("SERVICE_NAME", "finance-api")
# Chỉ dùng khi muốn mô phỏng Finance chậm để thử timeout (mặc định 0).
DELAY = float(os.getenv("FINANCE_DELAY_SECONDS", "0"))

app = FastAPI(title="Finance", version="1.0")


@app.on_event("startup")
def startup() -> None:
    database.init_db()
    log_event(SERVICE, "started", db_path=database.DB_PATH)


@app.get("/health")
def health():
    return {"status": "ok", "service": SERVICE}


@app.post("/charges", status_code=201)
def create_charge(req: TuitionRequest, x_send_id: str | None = Header(default=None)):
    received_at = now_iso()
    log_event(SERVICE, "received", request_id=req.request_id, send_id=x_send_id,
              channel="rest", received_at=received_at)
    if DELAY:
        time.sleep(DELAY)
    try:
        status, row = database.create_charge(req, "rest", x_send_id, received_at)
    except sqlite3.OperationalError as exc:
        log_event(SERVICE, "db_error", request_id=req.request_id, error=str(exc))
        return JSONResponse(status_code=503, content={"status": "db_unavailable", "detail": str(exc)})

    log_event(SERVICE, status, request_id=req.request_id, send_id=x_send_id, channel="rest",
              received_at=received_at, processed_at=row["processed_at"])
    if status == "created":
        return {"status": "created", "charge": row}
    if status == "duplicate":
        # Cùng ID, cùng nội dung: trả lại khoản thu đã có, không tạo thêm.
        return JSONResponse(status_code=200, content={"status": "duplicate", "charge": row})
    return JSONResponse(
        status_code=409,
        content={"status": "conflict",
                 "detail": "request_id đã tồn tại với nội dung khác",
                 "existing": row},
    )


@app.get("/charges/{request_id}")
def get_charge(request_id: str):
    row = database.get_charge(request_id)
    if row is None:
        return JSONResponse(status_code=404, content={"status": "not_found", "request_id": request_id})
    return row


@app.get("/charges")
def list_charges(prefix: str = "", limit: int = 200):
    return database.list_charges(prefix, limit)
