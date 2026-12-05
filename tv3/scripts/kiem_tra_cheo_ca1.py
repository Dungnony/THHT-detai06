"""Kiểm tra chéo ca 1 (REST bình thường) trong bằng chứng chung của nhóm (YC01, YC08).

  python tv3/scripts/kiem_tra_cheo_ca1.py
  python tv3/scripts/kiem_tra_cheo_ca1.py --bang-chung chu-de-06/evidence/<mã lượt>

Đọc results.json + events.log do chu-de-06/demo/run.py sinh ra (mặc định: lượt mới nhất), đi hết
checklist trong tv3/bao-cao/03-nhan-xet-ca1-cho-TV1.md, tra lại ID ca 1 trên Finance đang chạy.
Bằng chứng nhóm không có ca số tiền âm, nên script tự thử thêm bằng ID TV3- (chỉ gửi payload sai,
không tạo khoản thu nào).
"""
import argparse
import json
import os

import tv3lib as t

FIELDS = ("request_id", "student_id", "semester", "amount_vnd")


def latest_run(base):
    runs = [d for d in os.listdir(base) if os.path.isfile(os.path.join(base, d, "results.json"))]
    if not runs:
        raise SystemExit(f"Không có lượt nào trong {base}")
    return os.path.join(base, max(runs, key=lambda d: os.path.getmtime(os.path.join(base, d, "results.json"))))


def read_events(path):
    """events.log có tiền tố 'service-1 | ' trước mỗi dòng JSON."""
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            svc, _, rest = line.partition("|")
            rest = rest.strip()
            if rest.startswith("{"):
                try:
                    out.append({**json.loads(rest), "_service": svc.strip()})
                except ValueError:
                    pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bang-chung", help="thư mục một lượt của demo/run.py")
    args = ap.parse_args()
    folder = args.bang_chung or latest_run(os.path.join(t.COMPOSE_DIR, "evidence"))
    print("== Kiểm tra chéo ca 1 (TV3) ==\nBằng chứng nhóm:", folder)
    with open(os.path.join(folder, "results.json"), encoding="utf-8") as f:
        steps = json.load(f)
    events = read_events(os.path.join(folder, "events.log"))
    checks, out = [], {"bang_chung_nhom": os.path.relpath(folder, t.ROOT).replace("\\", "/")}

    # Ca 1 = lần gửi sync đầu tiên trả 201, và bước tra cứu ngay sau đó.
    idx = next((i for i, s in enumerate(steps) if s.get("action") == "sync" and s.get("http") == 201), None)
    if idx is None:
        raise SystemExit("Không tìm thấy bước ca 1 (sync, 201) trong results.json")
    send = steps[idx]
    resp = send.get("response", {})
    charge_after = next((s["charge"] for s in steps[idx + 1:idx + 2] if "charge" in s), None)
    rid = resp.get("request_id")
    payload = {k: (resp.get("charge") or {}).get(k) for k in FIELDS}
    payload["request_id"] = rid
    ev = [e for e in events if e.get("request_id") == rid]
    processed_at = next((e.get("processed_at") for e in ev if e.get("event") == "created"), None)
    out["ca1"] = {"request_id": rid, "http": send.get("http"), "phan_hoi": resp, "tra_cuu_trong_bang_chung": charge_after,
                  "su_kien_log": ev, "processed_at": processed_at,
                  "ms_den_phan_hoi": t.ms_between(resp.get("sent_at"), resp.get("response_at")),
                  "ms_den_commit": t.ms_between(resp.get("sent_at"), processed_at)}

    # 1. Payload đủ 4 trường, amount_vnd nguyên dương
    ok_payload = all(payload.get(k) not in (None, "") for k in FIELDS) and isinstance(payload["amount_vnd"], int) \
        and payload["amount_vnd"] > 0
    t.check(checks, "Payload đủ 4 trường, amount_vnd là số nguyên dương", ok_payload, json.dumps(payload, ensure_ascii=False))
    # 2. 201 + sent_at, response_at
    t.check(checks, "POST /sync/tuition trả 201, có sent_at và response_at",
            send.get("http") == 201 and bool(resp.get("sent_at")) and bool(resp.get("response_at")),
            f"HTTP {send.get('http')}, {out['ca1']['ms_den_phan_hoi']} ms")
    # 3. GET khớp đủ 3 trường (trong bằng chứng nhóm)
    lech = t.compare(payload, charge_after)
    t.check(checks, "Tra cứu trong bằng chứng nhóm khớp sinh viên, học kỳ, số tiền", charge_after is not None and not lech,
            f"lệch: {lech or 'không'}")
    # 4. source = rest
    t.check(checks, "Khoản thu có source = rest", (charge_after or {}).get("source") == "rest",
            str((charge_after or {}).get("source")))
    # 5. Có JSON gốc và log hai phía
    names = sorted({f"{e['_service']}:{e.get('event')}" for e in ev})
    t.check(checks, "Có phản hồi JSON gốc và log của Academic lẫn Finance",
            any(e["_service"].startswith("academic") for e in ev) and any(e["_service"].startswith("finance-api") for e in ev),
            ", ".join(names))
    # 6. ID ca 1 không dùng lại ở bước khác
    used = sum(1 for s in steps if (s.get("response") or {}).get("request_id") == rid)
    t.check(checks, "ID ca 1 không bị dùng lại ở ca khác", used == 1, f"{used} lần gửi dùng ID này")
    # 7. Tra lại trên Finance đang chạy (TV3 tự tra)
    code, now_row, _ = t.get_charge(rid)
    out["ca1"]["tv3_tra_lai"] = {"http": code, "charge": now_row}
    t.check(checks, "TV3 tra lại trên Finance: vẫn có, khớp payload, đúng 1 dòng",
            code == 200 and not t.compare(payload, now_row) and t.count_rows(rid) in (1, None),
            f"GET {code}, {t.count_rows(rid)} dòng")
    # 8. Số tiền âm -> 422, không tạo khoản thu (bằng chứng nhóm không có, TV3 tự thử)
    neg = t.payload(t.new_id("CA1NEG"), amount=-1_500_000)
    c_neg, b_neg, _ = t.send_sync(neg)
    c_get, _, _ = t.get_charge(neg["request_id"])
    out["so_tien_am"] = {"payload": neg, "http": c_neg, "body": b_neg, "tra_cuu": c_get,
                         "ghi_chu": "bằng chứng nhóm không có ca này; TV3 tự thử"}
    t.check(checks, "Số tiền âm bị từ chối 422 và không tạo khoản thu (TV3 tự thử)",
            c_neg == 422 and c_get == 404, f"POST {c_neg}, GET {c_get}")

    out["ket_luan"] = t.summary(checks)
    out["tieu_chi"] = checks
    print("Bằng chứng:", t.save_evidence("07-kiem-tra-cheo-ca1", out))


if __name__ == "__main__":
    main()
