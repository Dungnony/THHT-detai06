import json
from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]


class Tuition(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_id: Identifier
    student_id: Identifier
    semester: Identifier
    amount_vnd: Annotated[int, Field(gt=0, le=9223372036854775807)]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def log(event, **fields):
    print(json.dumps({"ts": now(), "event": event, **fields}, ensure_ascii=False), flush=True)
