"""Việc ngày 04/12 – Đối chiếu khoản thu của ca 1 (REST) và ca 2 (RabbitMQ) (YC01, YC02, YC08).

Hai cách dùng:
  python tv3/scripts/doi_chieu.py --tu-tao
      Tự gửi 1 yêu cầu sync (ca 1) + 1 yêu cầu async (ca 2) bằng ID TV3-, rồi đối chiếu.
  python tv3/scripts/doi_chieu.py --input tv3/ids-ca1-ca2.json
      Đối chiếu ID do TV1/TV2 bàn giao. Tệp là danh sách:
      [{"ca": 1, "request_id": "...", "student_id": "...", "semester": "...", "amount_vnd": 123}]
"""
import argparse
import json

import tv3lib as t


def self_create() -> list[dict]:
    items = []
    p1 = t.payload(t.new_id("CA1"))
    c, b, _ = t.send_sync(p1)
    items.append({"ca": 1, "kenh": "REST", **p1, "http": c, "sent_at": b.get("sent_at"),
                  "response_at": b.get("response_at")})
    p2 = t.payload(t.new_id("CA2"))
    c, b, _ = t.send_async(p2)
    items.append({"ca": 2, "kenh": "RabbitMQ", **p2, "http": c, "sent_at": b.get("sent_at"),
                  "response_at": b.get("response_at"), "confirmed_at": b.get("confirmed_at")})
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tu-tao", action="store_true")
    ap.add_argument("--input")
    args = ap.parse_args()
    if not args.tu_tao and not args.input:
        ap.error("cần --tu-tao hoặc --input <tệp.json>")

    print("== Đối chiếu ca 1 và ca 2 (TV3, 04/12) ==")
    if args.input:
        with open(args.input, encoding="utf-8") as f:
            items = json.load(f)
    else:
        items = self_create()

    checks, rows = [], []
    for it in items:
        code, charge = t.wait_charge(it["request_id"], timeout=20)
        lech = t.compare(it, charge if code == 200 else None)
        row = {
            "ca": it.get("ca"), "kenh": it.get("kenh", ""), "request_id": it["request_id"],
            "http_gui": it.get("http"), "http_tra": code, "khop": not lech, "truong_lech": lech,
            "sent_at": it.get("sent_at"), "response_at": it.get("response_at"),
            "confirmed_at": it.get("confirmed_at"),
            "received_at": charge.get("received_at") if code == 200 else None,
            "created_at": charge.get("created_at") if code == 200 else None,
            # processed_at không nằm trong bảng của mã chung, chỉ có trong log Finance (sau commit)
            "processed_at": (charge.get("processed_at") or t.commit_at(it["request_id"])) if code == 200 else None,
        }
        row["ms_den_phan_hoi"] = t.ms_between(row["sent_at"], row["response_at"])
        row["ms_den_commit"] = t.ms_between(row["sent_at"], row["processed_at"])
        rows.append(row)
        if it.get("http") is not None:
            want = 201 if it.get("ca") == 1 else 202
            t.check(checks, f"Ca {it.get('ca')}: gửi trả {want}", it["http"] == want, f"nhận {it['http']}")
        t.check(checks, f"Ca {it.get('ca')}: {it['request_id']} có trong Finance và khớp payload",
                code == 200 and not lech, f"GET {code}, lệch: {lech or 'không'}")

    md = ["| Ca | Kênh | request_id | HTTP gửi | GET | Khớp | sent_at | phản hồi (ms) | commit (ms) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['ca']} | {r['kenh']} | {r['request_id']} | {r['http_gui']} | {r['http_tra']} | "
                  f"{'Có' if r['khop'] else 'Không'} | {r['sent_at']} | {r['ms_den_phan_hoi']} | {r['ms_den_commit']} |")
    print("\n" + "\n".join(md))
    verdict = t.summary(checks)
    folder = t.save_evidence("04-doi-chieu-ca1-ca2", {"ket_luan": verdict, "tieu_chi": checks, "doi_chieu": rows},
                             {"bang-doi-chieu.md": "\n".join(md) + "\n",
                              "worker-events.log": t.logs_text([r["request_id"] for r in rows])})
    print("Bằng chứng:", folder)


if __name__ == "__main__":
    main()
