"""Phần dùng chung: hợp đồng dữ liệu (YC01), cấu hình, thời gian và ghi log sự kiện (YC08)."""
import json
import os
import sys
import threading
import uuid
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel, ConfigDict, Field

QUEUE_NAME = os.getenv("QUEUE_NAME", "tuition.create")
RABBITMQ_URL = os.getenv(
    "RABBITMQ_URL", "amqp://tuition_demo:local_demo_only@rabbitmq:5672/%2F"
)
# Giờ Việt Nam (UTC+7) cố định, không phụ thuộc tzdata trong container.
TZ = timezone(timedelta(hours=float(os.getenv("TZ_OFFSET_HOURS", "7"))))


class TuitionRequest(BaseModel):
    """Yêu cầu tạo khoản học phí. Dùng chung cho Academic, Finance API và Worker."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    request_id: str = Field(min_length=1, max_length=64)
    student_id: str = Field(min_length=1, max_length=32)
    semester: str = Field(min_length=1, max_length=16)
    amount_vnd: int = Field(gt=0, strict=True)


def now_iso() -> str:
    return datetime.now(TZ).isoformat(timespec="milliseconds")


def new_send_id() -> str:
    """Mã của MỘT lần gửi. Cùng request_id gửi hai lần sẽ có hai send_id khác nhau."""
    return uuid.uuid4().hex[:12]


_lock = threading.Lock()


def log_event(service: str, event: str, **fields) -> dict:
    """Ghi một dòng JSON ra stdout và (nếu có LOG_DIR) vào LOG_DIR/<service>.log."""
    record = {"ts": now_iso(), "service": service, "event": event, **fields}
    line = json.dumps(record, ensure_ascii=False)
    with _lock:
        print(line, file=sys.stdout, flush=True)
        log_dir = os.getenv("LOG_DIR")
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
            with open(os.path.join(log_dir, f"{service}.log"), "a", encoding="utf-8") as f:
                f.write(line + "\n")
    return record
