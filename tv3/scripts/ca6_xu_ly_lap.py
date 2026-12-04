"""Việc ngày 06/12 – Ca 6: thông điệp bị xử lý lặp và cách hệ thống chống trùng (YC07).

  python tv3/scripts/ca6_xu_ly_lap.py               # phần A–D
  python tv3/scripts/ca6_xu_ly_lap.py --mo-phong-sap --timeout-rest   # thêm phần E và F

A. Gửi 2 lần cùng request_id + cùng nội dung qua RabbitMQ -> 1 dòng SQLite, 1 created + 1 duplicate.
B. Gửi REST cùng request_id nhưng KHÁC số tiền -> 409, dữ liệu cũ giữ nguyên.
C. Gửi REST cùng request_id + cùng nội dung -> ghi lại mã thực tế (idempotent, không tạo thêm).
D. Gửi qua RabbitMQ cùng request_id nhưng khác nội dung -> Academic vẫn trả 202, worker ghi "conflict".
E. Bật độ trễ giữa COMMIT và ACK, "giết" worker trong khoảng đó -> RabbitMQ giao lại thông điệp
   (redelivered = true), worker nhận ra trùng -> vẫn đúng 1 dòng. (Cần ACK_DELAY_SECONDS trong worker.)
F. Làm Finance chậm 5 giây -> REST trả 504 nhưng Finance vẫn ghi -> Academic gửi lại cùng ID
   -> nhận duplicate, vẫn 1 dòng. (Cần FINANCE_DELAY_SECONDS trong finance-api.)
"""
import argparse
import json

import tv3lib as t

PROCESSED = {"created", "duplicate", "conflict"}


def names(evs):
    return [t.event_name(e) for e in evs if t.event_name(e) in PROCESSED]


def part_e(checks, out):
    print("\nE) Mô phỏng worker chết sau COMMIT nhưng trước ACK")
    delay = "20"  # đủ rộng để kịp "giết" worker trước khi nó ack
    t.control("recreate_worker", "finance_worker", extra_env={"ACK_DELAY_SECONDS": delay})
    t.wait_queue(lambda s: s["consumers"] >= 1, 30, "worker có mặt")
    p = t.payload(t.new_id("CA6E"))
    c, b, _ = t.send_async(p)
    evs = t.wait_events(p["request_id"], {"created"}, 1, timeout=20)
    created_at = next((e.get("processed_at") for e in evs if t.event_name(e) == "created"), t.now())
    unacked = t.wait_queue(lambda s: s["unacked"] == 1, 12, "Unacked = 1")
    print(f"   Đã COMMIT lúc {created_at}, chưa ACK: {unacked}")
    killed_at = t.now()
    t.control("kill", "finance_worker")
    back = t.wait_queue(lambda s: s["ready"] == 1 and s["consumers"] == 0, 30, "Ready = 1 sau khi kill")
    print(f"   Worker bị kill lúc {killed_at}; thông điệp trở lại queue: {back}")
    t.control("recreate_worker", "finance_worker", extra_env={"ACK_DELAY_SECONDS": "0"})
    evs = t.wait_events(p["request_id"], PROCESSED, 2, timeout=30)
    done = t.wait_queue(lambda s: s["ready"] == 0 and s["unacked"] == 0, 30, "xử lý xong")
    seq = names(evs)
    redelivered = [e.get("redelivered") for e in evs if t.event_name(e) in PROCESSED]
    send_ids = [e.get("send_id") for e in evs if t.event_name(e) in PROCESSED]
    rows = t.count_rows(p["request_id"])
    out["E_sap_giua_commit_va_ack"] = {
        "send_ids": send_ids,
        "payload": p, "http": c, "ack_delay_s": delay, "commit_at": created_at, "killed_at": killed_at,
        "queue_khi_chua_ack": unacked, "queue_sau_kill": back, "queue_cuoi": done,
        "su_kien": seq, "redelivered": redelivered, "so_dong": rows,
    }
    t.check(checks, "E: sau khi kill, thông điệp đã commit quay lại queue (Ready = 1)", back.get("ready") == 1,
            json.dumps(back, ensure_ascii=False))
    t.check(checks, "E: lần giao lại được đánh dấu redelivered và ghi nhận duplicate",
            seq == ["created", "duplicate"] and redelivered[-1:] == [True], f"{seq}, redelivered={redelivered}")
    t.check(checks, "E: hai lần nhận có cùng send_id (giao lại, không phải gửi mới)",
            len(send_ids) == 2 and send_ids[0] == send_ids[1], str(send_ids))
    t.check(checks, "E: vẫn đúng 1 dòng SQLite", rows == 1, f"{rows} dòng")
    return p["request_id"]


def part_f(checks, out):
    print("\nF) REST bị timeout nhưng Finance vẫn ghi -> Academic gửi lại")
    t.control("recreate_finance_api", "finance_api", extra_env={"FINANCE_DELAY_SECONDS": "5"})
    t.wait_finance_ready()
    p = t.payload(t.new_id("CA6F"))
    c1, b1, ms1 = t.send_sync(p)
    print(f"   Lần 1: HTTP {c1} sau {ms1} ms")
    code, charge = t.wait_charge(p["request_id"], timeout=15)
    print(f"   Tra Finance sau đó: HTTP {code}")
    t.control("recreate_finance_api", "finance_api", extra_env={"FINANCE_DELAY_SECONDS": "0"})
    t.wait_finance_ready()
    c2, b2, ms2 = t.send_sync(p)  # Academic "thử lại" với cùng request_id
    rows = t.count_rows(p["request_id"])
    out["F_timeout_roi_gui_lai"] = {
        "payload": p, "lan_1": {"http": c1, "ms": ms1, "body": b1}, "tra_sau_timeout": {"http": code, "charge": charge},
        "lan_2_gui_lai": {"http": c2, "ms": ms2, "body": b2}, "so_dong": rows}
    t.check(checks, "F: lần 1 Academic nhận 504 (timeout)", c1 == 504, f"nhận {c1}")
    t.check(checks, "F: dù 504, Finance vẫn đã tạo khoản thu", code == 200,
            "Academic tưởng thất bại nhưng Finance đã commit")
    t.check(checks, "F: gửi lại cùng request_id không tạo thêm (duplicate, 1 dòng)",
            c2 == 200 and (b2.get("status") == "duplicate") and rows == 1, f"HTTP {c2}, {rows} dòng")
    return p["request_id"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mo-phong-sap", action="store_true")
    ap.add_argument("--timeout-rest", action="store_true")
    args = ap.parse_args()

    print("== Ca 6: Xử lý lặp (TV3) ==")
    checks, out = [], {}
    st = t.queue_state()
    if st.get("ready") or st.get("unacked"):
        raise SystemExit(f"Queue chưa trống: {st}")

    print("A) Gửi 2 lần cùng payload qua RabbitMQ")
    p = t.payload(t.new_id("CA6"))
    sends = []
    for i in range(2):
        c, b, _ = t.send_async(p)
        sends.append({"lan": i + 1, "http": c, "send_id": b.get("send_id"), "sent_at": b.get("sent_at"),
                      "confirmed_at": b.get("confirmed_at")})
    evs = t.wait_events(p["request_id"], PROCESSED, 2, timeout=20)
    seq = names(evs)
    rows = t.count_rows(p["request_id"])
    code, charge, _ = t.get_charge(p["request_id"])
    out["A_gui_lap_qua_queue"] = {"payload": p, "lan_gui": sends, "su_kien_worker": seq,
                                 "so_dong_sqlite": rows, "khoan_thu": charge}
    t.check(checks, "A: cả 2 lần gửi đều được broker nhận (202)", [s["http"] for s in sends] == [202, 202],
            str([s["http"] for s in sends]))
    t.check(checks, "A: đúng 1 dòng trong SQLite", rows == 1, f"{rows} dòng")
    t.check(checks, "A: log worker có 1 created và 1 duplicate",
            seq.count("created") == 1 and seq.count("duplicate") == 1, str(seq))
    t.check(checks, "A: khoản thu khớp payload", code == 200 and not t.compare(p, charge))

    print("\nB) REST cùng ID, khác số tiền")
    p_khac = {**p, "amount_vnd": p["amount_vnd"] + 1_000_000}
    c, b, _ = t.send_sync(p_khac)
    code, charge2, _ = t.get_charge(p["request_id"])
    out["B_rest_khac_noi_dung"] = {"payload": p_khac, "http": c, "body": b, "khoan_thu_sau": charge2}
    t.check(checks, "B: trả 409 khi cùng ID khác dữ liệu", c == 409, f"nhận {c}")
    t.check(checks, "B: số tiền cũ giữ nguyên", charge2.get("amount_vnd") == p["amount_vnd"])

    print("\nC) REST cùng ID, cùng nội dung")
    c, b, _ = t.send_sync(p)
    out["C_rest_cung_noi_dung"] = {"http": c, "body": b, "so_dong_sau": t.count_rows(p["request_id"])}
    t.check(checks, "C: không tạo thêm dòng (vẫn 1)", out["C_rest_cung_noi_dung"]["so_dong_sau"] == 1,
            f"HTTP {c}")

    print("\nD) RabbitMQ cùng ID, khác nội dung")
    c, b, _ = t.send_async(p_khac)
    evs = t.wait_events(p["request_id"], {"conflict"}, 1, timeout=20)
    code, charge3, _ = t.get_charge(p["request_id"])
    out["D_queue_khac_noi_dung"] = {"http": c, "su_kien_worker": names(evs), "khoan_thu_sau": charge3}
    t.check(checks, "D: worker ghi nhận conflict, không sửa khoản thu",
            "conflict" in names(evs) and charge3.get("amount_vnd") == p["amount_vnd"],
            f"Academic trả {c}; sự kiện {names(evs)}")

    ids = [p["request_id"]]
    if args.mo_phong_sap:
        if not t.CFG["commands"].get("recreate_worker"):
            print("Bỏ qua phần E: config không có lệnh recreate_worker")
        else:
            ids.append(part_e(checks, out))
    if args.timeout_rest:
        if not t.CFG["commands"].get("recreate_finance_api"):
            print("Bỏ qua phần F: config không có lệnh recreate_finance_api")
        else:
            ids.append(part_f(checks, out))

    out["ket_luan"] = t.summary(checks)
    out["tieu_chi"] = checks
    print("Bằng chứng:", t.save_evidence("06-ca6-xu-ly-lap", out, {"worker-events.log": t.logs_text(ids)}))


if __name__ == "__main__":
    main()
