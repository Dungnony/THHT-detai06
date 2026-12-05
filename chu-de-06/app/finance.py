from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app import database
from app.common import Tuition, log, now


@asynccontextmanager
async def lifespan(app):
    database.initialize()
    yield


app = FastAPI(title="Finance — Khoản học phí", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/charges", status_code=201)
def create(item: Tuition):
    received = now()
    log("received", source="rest", request_id=item.request_id, received_at=received)
    try:
        status, row = database.record(item, "rest", received)
    except database.Conflict:
        raise HTTPException(409, "request_id đã được dùng với dữ liệu khác")
    return JSONResponse({"status": status, "charge": row}, 201 if status == "created" else 200)


@app.get("/charges/{request_id}")
def find(request_id: str):
    row = database.lookup(request_id)
    if row is None:
        raise HTTPException(404, "Chưa tìm thấy khoản thu")
    return row
