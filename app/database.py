"""Kho dữ liệu Finance (SQLite). Khóa chính request_id bảo vệ khoản thu khỏi bị tạo lặp (YC07)."""
import os
import sqlite3

from app.common import TuitionRequest, now_iso

DB_PATH = os.getenv("DB_PATH", "/data/finance.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS charges (
    request_id   TEXT PRIMARY KEY,
    student_id   TEXT NOT NULL,
    semester     TEXT NOT NULL,
    amount_vnd   INTEGER NOT NULL CHECK (amount_vnd > 0),
    channel      TEXT NOT NULL,          -- 'rest' hoặc 'mq': kênh đã tạo ra dòng này
    send_id      TEXT,                   -- lần gửi đã tạo ra dòng này
    received_at  TEXT NOT NULL,          -- Finance nhận yêu cầu
    processed_at TEXT NOT NULL           -- giao dịch đã commit
)
"""

BUSINESS_FIELDS = ("student_id", "semester", "amount_vnd")


def connect() -> sqlite3.Connection:
    folder = os.path.dirname(DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.execute(SCHEMA)


def create_charge(req: TuitionRequest, channel: str, send_id: str | None, received_at: str):
    """Tạo khoản thu một cách idempotent.

    Trả về (status, row):
      - "created":   chưa có request_id -> ghi mới và COMMIT.
      - "duplicate": đã có request_id với cùng nội dung -> không ghi gì thêm.
      - "conflict":  đã có request_id nhưng khác nội dung -> không ghi, báo xung đột.
    BEGIN IMMEDIATE khóa ghi ngay từ đầu nên API và Worker chạy song song vẫn an toàn.
    """
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM charges WHERE request_id = ?", (req.request_id,)
        ).fetchone()
        if row is not None:
            conn.execute("COMMIT")
            existing = dict(row)
            same = all(existing[k] == getattr(req, k) for k in BUSINESS_FIELDS)
            return ("duplicate" if same else "conflict"), existing
        processed_at = now_iso()
        conn.execute(
            "INSERT INTO charges (request_id, student_id, semester, amount_vnd, channel,"
            " send_id, received_at, processed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (req.request_id, req.student_id, req.semester, req.amount_vnd, channel,
             send_id, received_at, processed_at),
        )
        conn.execute("COMMIT")
        row = conn.execute(
            "SELECT * FROM charges WHERE request_id = ?", (req.request_id,)
        ).fetchone()
        return "created", dict(row)
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def get_charge(request_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM charges WHERE request_id = ?", (request_id,)
        ).fetchone()
    return dict(row) if row else None


def list_charges(prefix: str = "", limit: int = 200) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM charges WHERE request_id LIKE ? ORDER BY processed_at DESC LIMIT ?",
            (prefix + "%", limit),
        ).fetchall()
    return [dict(r) for r in rows]
