"""Việc ngày 03/12 – Kiểm tra volume SQLite dùng chung và API Finance (YC02, YC09).

Chạy:  python tv3/scripts/kiem_tra_trien_khai.py
"""
import json

import tv3lib as t


def main():
    print("== Kiểm tra triển khai (TV3, 03/12) ==")
    checks, out = [], {}

    out["health"] = t.health()
    t.check(checks, "Academic /docs mở được (cổng 8000)", out["health"]["academic_docs"] == 200)
    t.check(checks, "Finance /docs mở được (cổng 8001)", out["health"]["finance_docs"] == 200)

    code, body, ms = t.get_charge("TV3-KHONG-TON-TAI")
    out["tra_id_chua_tao"] = {"http": code, "body": body, "ms": ms}
    t.check(checks, "Tra ID chưa tạo trả 404", code == 404, f"nhận {code}")

    # Tạo 1 khoản thu qua REST rồi tra lại để chắc API tra cứu đọc đúng DB.
    p = t.payload(t.new_id("TK"))
    c1, b1, _ = t.send_sync(p)
    c2, b2, _ = t.get_charge(p["request_id"])
    out["tao_va_tra"] = {"payload": p, "sync_http": c1, "get_http": c2, "charge": b2}
    t.check(checks, "API tra cứu trả đúng khoản thu vừa tạo", c1 == 201 and c2 == 200 and not t.compare(p, b2),
            f"sync {c1}, get {c2}")

    # Management API cập nhật số liệu theo chu kỳ ~5 giây -> chờ tối đa 20 giây.
    q = t.wait_queue(lambda s: s.get("consumers", 0) >= 1, 20, "có consumer")
    out["queue"] = q
    t.check(checks, "Queue tuition.create durable và có consumer",
            q.get("durable") is True and q.get("consumers", 0) >= 1, json.dumps(q, ensure_ascii=False))

    # Chứng minh finance-api và finance-worker gắn cùng một volume dữ liệu.
    r = t.run_cmd("config_json")
    if r is not None and r.returncode == 0:
        cfg = json.loads(r.stdout)
        mounts = {}
        for key in ("finance_api", "finance_worker"):
            vols = cfg["services"][t.svc(key)].get("volumes", [])
            mounts[t.svc(key)] = [f"{v.get('source')}:{v.get('target')}" for v in vols if v.get("type") == "volume"]
        out["volumes"] = mounts
        a, b = mounts.values()
        t.check(checks, "finance-api và finance-worker dùng chung volume", bool(set(a) & set(b)), str(mounts))
    else:
        # Không có docker compose (chạy local): kiểm tra gián tiếp bằng cách đếm dòng qua đường dẫn DB.
        n = t.count_rows(p["request_id"])
        out["volumes"] = f"không dùng Docker; đếm trực tiếp {t.CFG['database']['path']} được {n} dòng"
        t.check(checks, "Worker và API đọc cùng một tệp SQLite", n == 1, out["volumes"])

    ps = t.run_cmd("ps")
    extras = {"ps.txt": ps.stdout if ps else ""}
    out["ket_luan"] = t.summary(checks)
    out["tieu_chi"] = checks
    print("Bằng chứng:", t.save_evidence("02-trien-khai", out, extras))


if __name__ == "__main__":
    main()
