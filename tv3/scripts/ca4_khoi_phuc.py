"""Việc ngày 05/12 – Ca 4: khôi phục xử lý sau khi Finance gián đoạn (YC04, YC05).

Hai cách dùng:
  python tv3/scripts/ca4_khoi_phuc.py
      Tự diễn tập trọn vẹn: dừng Finance -> gửi 1 REST + 3 async (ca 3) -> bật lại -> tra 3 ID (ca 4).
  python tv3/scripts/ca4_khoi_phuc.py --ids-file tv3/ids-ca3.json
      Dùng đúng 3 yêu cầu TV1 đã gửi ở ca 3 (Finance phải đang dừng). Tệp là danh sách payload
      [{"request_id": "...", "student_id": "...", "semester": "...", "amount_vnd": 123, "sent_at": "..."}]
      hoặc chỉ danh sách request_id (khi đó chỉ kiểm tra có/không, không so nội dung).
"""
import argparse
import json
import time

import tv3lib as t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids-file")
    ap.add_argument("--so-luong", type=int, default=3)
    ap.add_argument("--bo-qua-kiem-tra-queue", action="store_true")
    ap.add_argument("--cho-chup-anh", type=float, default=0, metavar="GIAY",
                    help="Dừng bấy nhiêu giây khi queue đang Ready = 3 để chụp Management UI, rồi mới bật lại Finance")
    args = ap.parse_args()

    print("== Ca 4: Khôi phục xử lý (TV3) ==")
    checks, out = [], {}

    if args.ids_file:
        with open(args.ids_file, encoding="utf-8") as f:
            raw = json.load(f)
        items = [x if isinstance(x, dict) else {"request_id": x} for x in raw]
        out["nguon"] = f"ID do TV1 bàn giao ({args.ids_file})"
    else:
        out["nguon"] = "TV3 tự diễn tập ca 3"
        st = t.queue_state()
        out["queue_ban_dau"] = st
        if not args.bo_qua_kiem_tra_queue and (st.get("ready") or st.get("unacked")):
            raise SystemExit(f"Queue chưa trống: {st}. Chờ xử lý hết rồi chạy lại.")

        print("1) Dừng finance-api và finance-worker")
        t.control("stop", "finance_api", "finance_worker")
        out["dung_finance_at"] = t.now()
        t.wait_queue(lambda s: s["consumers"] == 0, 30, "consumers = 0")

        print("2) Gửi 1 yêu cầu REST khi Finance dừng")
        p = t.payload(t.new_id("CA3R"))
        c, b, ms = t.send_sync(p)
        ms_academic = t.ms_between(b.get("sent_at"), b.get("response_at"))
        out["rest_khi_dung"] = {"payload": p, "http": c, "body": b, "ms": ms, "ms_academic": ms_academic}
        t.check(checks, "REST khi Finance dừng trả 503 hoặc 504", c in (503, 504),
                f"nhận {c} sau {ms_academic} ms (Academic đo)")

        print("3) Gửi 3 yêu cầu async khi Finance dừng")
        items = []
        for i in range(args.so_luong):
            p = t.payload(t.new_id(f"CA3A{i + 1}"))
            c, b, ms = t.send_async(p)
            items.append({**p, "http": c, "sent_at": b.get("sent_at"), "confirmed_at": b.get("confirmed_at")})
            t.check(checks, f"Async {p['request_id']} trả 202", c == 202, f"nhận {c}")

    n = len(items)
    print(f"4) Trạng thái queue trước khi khôi phục (kỳ vọng Ready >= {n}, Consumers = 0)")
    before = t.wait_queue(lambda s: s["ready"] >= n and s["consumers"] == 0, 30, f"Ready >= {n}")
    out["queue_truoc_khoi_phuc"] = before
    exact = "Ready = 3" if n == 3 and not args.ids_file else f"Ready >= {n}"
    ok_ready = before.get("ready") == n if not args.ids_file else before.get("ready", 0) >= n
    t.check(checks, f"Trước khôi phục: {exact}, Consumers = 0",
            ok_ready and before.get("consumers") == 0, json.dumps(before, ensure_ascii=False))

    code, body, _ = t.get_charge(items[0]["request_id"])
    out["tra_khi_dung"] = {"http": code, "body": body}
    print(f"   Tra cứu khi Finance dừng: {code or 'không kết nối được'}")

    if args.cho_chup_anh > 0:
        out["cho_chup_anh_giay"] = args.cho_chup_anh
        print(f"   >>> CHỤP ẢNH QUEUE NGAY (Ready = {before.get('ready')}). Chờ {args.cho_chup_anh:g} giây...", flush=True)
        time.sleep(args.cho_chup_anh)

    print("5) Bật lại finance-api và finance-worker")
    out["bat_lai_at"] = t.now()
    t.control("start", "finance_api", "finance_worker")

    print("6) Chờ queue xử lý hết (Ready = 0, Unacked = 0)")
    after = t.wait_queue(lambda s: s["ready"] == 0 and s["unacked"] == 0 and s["consumers"] >= 1, 60,
                         "Ready = 0, Unacked = 0")
    out["queue_sau_khoi_phuc"] = after
    t.check(checks, "Sau khôi phục: Ready = 0 và Unacked = 0, có consumer",
            after.get("ready") == 0 and after.get("unacked") == 0 and after.get("consumers", 0) >= 1,
            json.dumps(after, ensure_ascii=False))

    print("7) Tra đủ các ID mà KHÔNG gửi lại")
    rows = []
    for it in items:
        code, charge = t.wait_charge(it["request_id"], timeout=20)
        lech = t.compare(it, charge) if "amount_vnd" in it else ([] if code == 200 else ["không có"])
        evs = t.worker_events(it["request_id"])
        rows.append({
            "request_id": it["request_id"], "http_gui": it.get("http"), "http_tra": code, "khop": not lech,
            "sent_at": it.get("sent_at"), "confirmed_at": it.get("confirmed_at"),
            "received_at": charge.get("received_at") if code == 200 else None,
            "created_at": charge.get("created_at") if code == 200 else None,
            # processed_at chỉ có trong log Finance (sau commit), không nằm trong bảng của mã chung
            "processed_at": (charge.get("processed_at") or t.commit_at(it["request_id"])) if code == 200 else None,
            "so_lan_created": sum(1 for e in evs if t.event_name(e) == "created"),
            "so_dong_sqlite": t.count_rows(it["request_id"]),
        })
        rows[-1]["ms_cho_den_commit"] = t.ms_between(rows[-1]["sent_at"], rows[-1]["processed_at"])
        t.check(checks, f"{it['request_id']} có trong Finance, khớp payload, đúng 1 dòng",
                code == 200 and not lech and rows[-1]["so_dong_sqlite"] in (1, None),
                f"GET {code}, dòng {rows[-1]['so_dong_sqlite']}")
    out["khoan_thu"] = rows

    md = ["| request_id | Gửi | GET | Khớp | sent_at | processed_at | Chờ đến commit (ms) | Số dòng |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['request_id']} | {r['http_gui']} | {r['http_tra']} | {'Có' if r['khop'] else 'Không'} | "
                  f"{r['sent_at']} | {r['processed_at']} | {r['ms_cho_den_commit']} | {r['so_dong_sqlite']} |")
    md += ["", f"Queue trước khôi phục: Ready={before.get('ready')}, Unacked={before.get('unacked')}, "
               f"Consumers={before.get('consumers')} (lúc {before.get('at')})",
           f"Queue sau khôi phục: Ready={after.get('ready')}, Unacked={after.get('unacked')}, "
           f"Consumers={after.get('consumers')} (lúc {after.get('at')})"]
    print("\n" + "\n".join(md))

    out["ket_luan"] = t.summary(checks)
    out["tieu_chi"] = checks
    print("Bằng chứng:", t.save_evidence("05-ca4-khoi-phuc", out, {
        "bang-ca4.md": "\n".join(md) + "\n",
        "worker-events.log": t.logs_text([r["request_id"] for r in rows])}))


if __name__ == "__main__":
    main()
