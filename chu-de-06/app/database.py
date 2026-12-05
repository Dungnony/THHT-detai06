import os
import sqlite3
from contextlib import closing

from app.common import Tuition, log, now


class Conflict(Exception):
    pass


def connect():
    db = sqlite3.connect(os.environ.get("DB_PATH", "/data/finance.db"), timeout=10)
    db.row_factory = sqlite3.Row
    return db


def initialize():
    with closing(connect()) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS charges (
            request_id TEXT PRIMARY KEY, student_id TEXT NOT NULL, semester TEXT NOT NULL,
            amount_vnd INTEGER NOT NULL, source TEXT NOT NULL, received_at TEXT NOT NULL,
            created_at TEXT NOT NULL)""")


def lookup(request_id):
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM charges WHERE request_id=?", (request_id,)).fetchone()
        return dict(row) if row else None


def record(item: Tuition, source, received_at):
    data = item.model_dump()
    with closing(connect()) as db, db:
        result = db.execute("""INSERT INTO charges VALUES
            (:request_id,:student_id,:semester,:amount_vnd,:source,:received_at,:created_at)
            ON CONFLICT(request_id) DO NOTHING""",
            {**data, "source": source, "received_at": received_at, "created_at": now()})
        row = dict(db.execute("SELECT * FROM charges WHERE request_id=?",
                              (item.request_id,)).fetchone())
        if any(row[key] != value for key, value in data.items()):
            log("conflict", request_id=item.request_id, source=source)
            raise Conflict(item.request_id)
        status = "created" if result.rowcount else "duplicate"
    log(status, request_id=item.request_id, source=source,
        received_at=received_at, processed_at=now())
    return status, row
