"""Chèn độ trễ quanh app.database.record để diễn tập ca 6 (phần E, F). KHÔNG sửa mã nguồn chung.

Chỉ được nạp qua tv3-tre.override.yaml (thay lệnh khởi động container):
  python /tv3/tre.py worker   -> chạy app.worker.main()
  python /tv3/tre.py api      -> chạy uvicorn app.finance:app trên cổng 8000

TV3_TRE_TRUOC_GHI: số giây chờ TRƯỚC khi ghi (Finance chậm -> Academic hết thời gian chờ).
TV3_TRE_SAU_GHI:   số giây chờ SAU khi giao dịch đã commit, trước khi worker ack.
"""
import os
import sys
import time

sys.path.insert(0, "/srv")  # WORKDIR của image chung

from app import database  # noqa: E402
from app.common import log  # noqa: E402

TRUOC = float(os.environ.get("TV3_TRE_TRUOC_GHI", "0") or 0)
SAU = float(os.environ.get("TV3_TRE_SAU_GHI", "0") or 0)
_goc = database.record


def record(*args, **kwargs):
    if TRUOC:
        log("tv3_tre_truoc_ghi", seconds=TRUOC)
        time.sleep(TRUOC)
    result = _goc(*args, **kwargs)  # đã commit khi hàm này trả về
    if SAU:
        log("tv3_tre_sau_ghi", seconds=SAU)
        time.sleep(SAU)
    return result


database.record = record

if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        from app import worker
        worker.main()
    else:
        import uvicorn
        uvicorn.run("app.finance:app", host="0.0.0.0", port=8000)
