"""Việc ngày 06/12 – Ca 6: thông điệp bị xử lý lặp và cách hệ thống chống trùng (YC07).

  python tv3/scripts/ca6_xu_ly_lap.py               # phần A–D
  python tv3/scripts/ca6_xu_ly_lap.py --mo-phong-sap --timeout-rest   # thêm phần E và F

A. Gửi 2 lần cùng request_id + cùng nội dung qua RabbitMQ -> 1 dòng SQLite, 1 created + 1 duplicate.
B. Gửi REST cùng request_id nhưng KHÁC số tiền -> 409, dữ liệu cũ giữ nguyên.
C. Gửi REST cùng request_id + cùng nội dung -> ghi lại mã thực tế (idempotent, không tạo thêm).
D. Gửi qua RabbitMQ cùng request_id nhưng khác nội dung -> Academic vẫn trả 202, worker ghi "conflict"
   rồi "rejected" (basic_reject, requeue=False).
E. Chèn độ trễ giữa COMMIT và ACK, "giết" worker trong khoảng đó -> RabbitMQ giao lại thông điệp
   (redelivered = true), worker nhận ra trùng -> vẫn đúng 1 dòng.
F. Làm Finance chậm 5 giây -> REST trả 504 nhưng Finance vẫn ghi -> Academic gửi lại cùng ID
   -> nhận duplicate, vẫn 1 dòng.
Độ trễ ở E, F được chèn bằng tv3-tre.override.yaml + tre.py (chỉ thay lệnh khởi động container,
không sửa mã nguồn chung).
"""
import argparse
import json

import tv3lib as t

PROCESSED = {"created", "duplicate", "conflict"}
SNAP = {}  # dòng log JSON đã thu, giữ lại qua các lần tạo lại container (tạo lại thì log cũ mất)


def snapshot(ids):
    """Chép log của finance-worker và finance-api cho các ID này trước khi container bị tạo lại."""
    for rid in ids:
        for svc in ("finance_worker", "finance_api"):
            for e in t.service_events(svc, rid):
                SNAP.setdefault(json.dumps(e, ensure_ascii=False, sort_keys=True), {**e, "_service": svc})


def snapshot_text():
    evs = sorted(SNAP.values(), key=lambda e: (e.get("ts") or "", e.get("_service")))
    return "\n".join(json.dumps(e, ensure_ascii=False) for e in evs) + "\n"


def names(evs):
    return [t.event_name(e) for e in evs if t.event_name(e) in PROCESSED]


def part_e(checks, out, ids_truoc):
    print("\nE) Mô phỏng worker chết sau COMMIT nhưng trước ACK")
    delay = "20"  # đủ rộng để kịp "giết" worker trước khi nó ack
    # Worker chạy qua tv3-tre.override.yaml: ngủ 20 s sau khi record() đã commit, trước basic_ack.
    t.control("tre_worker", "finance_worker", extra_env={"TV3_TRE_SAU_GHI": delay})
    t.wait_queue(lambda s: s["consumers"] >= 1, 30, "worker có mặt")
    p = t.payload(t.new_id("CA6E"))
    c, b, _ = t.send_async(p)
    evs1 = t.wait_events(p["request_id"], {"created"}, 1, timeout=20)
    created_at = next((e.get("processed_at") for e in evs1 if t.event_name(e) == "created"), None)
    unacked = t.wait_queue(lambda s: s["unacked"] == 1, 12, "Unacked = 1")
    print(f"   Đã COMMIT lúc {created_at}, chưa ACK: {unacked}")
    killed_at = t.now()
    t.control("kill", "finance_worker")
    # Lấy log của container vừa bị kill trước khi tạo lại (tạo lại sẽ xóa container cũ cùng log).
    evs1 = t.worker_events(p["request_id"])
    snapshot(ids_truoc + [p["request_id"]])
    back = t.wait_queue(lambda s: s["ready"] == 1 and s["consumers"] == 0, 30, "Ready = 1 sau khi kill")
    print(f"   Worker bị kill lúc {killed_at}; thông điệp trở lại queue: {back}")
    t.control("recreate_worker", "finance_worker")  # trở về lệnh gốc của compose.yaml
    evs2 = t.wait_events(p["request_id"], PROCESSED, 1, timeout=30)
    done = t.wait_queue(lambda s: s["ready"] == 0 and s["unacked"] == 0, 30, "xử lý xong")
    evs = evs1 + evs2
    seq = names(evs)
    received = [e for e in evs if t.event_name(e) == "received"]
    redelivered = [e.get("redelivered") for e in received]
    sent = [e for e in t.service_events("academic", p["request_id"]) if e.get("event") == "sent"]
    rows = t.count_rows(p["request_id"])
    code, charge, _ = t.get_charge(p["request_id"])
    out["E_sap_giua_commit_va_ack"] = {
        "payload": p, "http": c, "tre_sau_commit_s": delay, "commit_at": created_at, "killed_at": killed_at,
        "queue_khi_chua_ack": unacked, "queue_sau_kill": back, "queue_cuoi": done,
        "su_kien": seq, "redelivered": redelivered, "academic_so_lan_gui": len(sent),
        "so_dong": rows, "khoan_thu": charge, "log_worker": evs,
    }
    t.check(checks, "E: khi worker chưa ack, queue có Unacked = 1", unacked.get("unacked") == 1,
            json.dumps(unacked, ensure_ascii=False))
    t.check(checks, "E: sau khi kill, thông điệp đã commit quay lại queue (Ready = 1)", back.get("ready") == 1,
            json.dumps(back, ensure_ascii=False))
    t.check(checks, "E: lần giao lại được đánh dấu redelivered và ghi nhận duplicate",
            seq == ["created", "duplicate"] and redelivered == [False, True], f"{seq}, redelivered={redelivered}")
    t.check(checks, "E: Academic chỉ gửi 1 lần (giao lại do broker, không phải gửi mới)",
            len(sent) == 1, f"{len(sent)} sự kiện sent trong log academic")
    t.check(checks, "E: vẫn đúng 1 dòng SQLite", rows == 1, f"{rows} dòng")
    return p["request_id"]


def part_f(checks, out, ids_truoc):
    print("\nF) REST bị timeout nhưng Finance vẫn ghi -> Academic gửi lại")
    # finance-api chạy qua tv3-tre.override.yaml: chờ 5 s trước khi ghi; Academic chờ tối đa 3 s.
    t.control("tre_finance_api", "finance_api", extra_env={"TV3_TRE_TRUOC_GHI": "5"})
    t.wait_finance_ready()
    p = t.payload(t.new_id("CA6F"))
    c1, b1, ms1 = t.send_sync(p)
    ms1_academic = t.ms_between(b1.get("sent_at"), b1.get("response_at"))
    print(f"   Lần 1: HTTP {c1} sau {ms1_academic} ms (Academic đo)")
    code, charge = t.wait_charge(p["request_id"], timeout=15)
    print(f"   Tra Finance sau đó: HTTP {code}")
    commit = t.commit_at(p["request_id"])  # đọc trước khi tạo lại container (log sẽ mất)
    snapshot(ids_truoc + [p["request_id"]])
    t.control("recreate_finance_api", "finance_api")  # trở về lệnh gốc của compose.yaml
    t.wait_finance_ready()
    c2, b2, ms2 = t.send_sync(p)  # Academic "thử lại" với cùng request_id
    rows = t.count_rows(p["request_id"])
    out["F_timeout_roi_gui_lai"] = {
        "payload": p, "lan_1": {"http": c1, "ms": ms1, "ms_academic": ms1_academic, "body": b1},
        "tra_sau_timeout": {"http": code, "charge": charge}, "processed_at": commit,
        "ms_tu_gui_den_commit": t.ms_between(b1.get("sent_at"), commit),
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
    # Đọc processed_at ngay (log worker sẽ mất khi phần E tạo lại container worker).
    out["A_gui_lap_qua_queue"] = {"payload": p, "lan_gui": sends, "su_kien_worker": seq,
                                 "so_dong_sqlite": rows, "khoan_thu": charge,
                                 "processed_at": t.commit_at(p["request_id"])}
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
    evs = t.wait_events(p["request_id"], {"rejected"}, 1, timeout=20)
    code, charge3, _ = t.get_charge(p["request_id"])
    st = t.wait_queue(lambda s: s["ready"] == 0 and s["unacked"] == 0, 15, "queue trống sau reject")
    seq_d = [t.event_name(e) for e in evs if t.event_name(e) in PROCESSED | {"rejected"}]
    out["D_queue_khac_noi_dung"] = {"http": c, "su_kien_worker": seq_d, "khoan_thu_sau": charge3, "queue_sau": st}
    t.check(checks, "D: worker ghi conflict rồi reject (không đưa lại queue), không sửa khoản thu",
            "conflict" in seq_d and "rejected" in seq_d and charge3.get("amount_vnd") == p["amount_vnd"]
            and st.get("ready") == 0,
            f"Academic trả {c}; sự kiện {seq_d}")

    ids = [p["request_id"]]
    if args.mo_phong_sap:
        if not t.CFG["commands"].get("tre_worker"):
            print("Bỏ qua phần E: config không có lệnh tre_worker")
        else:
            ids.append(part_e(checks, out, list(ids)))
    if args.timeout_rest:
        if not t.CFG["commands"].get("tre_finance_api"):
            print("Bỏ qua phần F: config không có lệnh tre_finance_api")
        else:
            ids.append(part_f(checks, out, list(ids)))

    out["ket_luan"] = t.summary(checks)
    out["tieu_chi"] = checks
    snapshot(ids)
    print("Bằng chứng:", t.save_evidence("06-ca6-xu-ly-lap", out, {"worker-events.log": snapshot_text()}))


if __name__ == "__main__":
    main()
