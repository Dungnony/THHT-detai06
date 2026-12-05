"""Gom bằng chứng mới nhất của từng ca thành bảng đối chiếu ID và bảng kết quả (việc ngày 07/12).

  python tv3/scripts/tong_hop.py
Ghi ra: tv3/bao-cao/bang-doi-chieu-id.md
"""
import json
import os
from datetime import datetime, timedelta, timezone

import tv3lib as t

CASES = ["02-trien-khai", "04-doi-chieu-ca1-ca2", "05-ca4-khoi-phuc", "06-ca6-xu-ly-lap", "07-kiem-tra-cheo-ca1"]
NAMES = {"02-trien-khai": "Kiểm tra triển khai", "04-doi-chieu-ca1-ca2": "Đối chiếu ca 1, 2",
         "05-ca4-khoi-phuc": "Ca 3 + 4: gián đoạn và khôi phục", "06-ca6-xu-ly-lap": "Ca 6: xử lý lặp",
         "07-kiem-tra-cheo-ca1": "Kiểm tra chéo ca 1 (bằng chứng nhóm)"}


def latest(case):
    base = os.path.join(t.TV3_DIR, "bang-chung", case)
    try:
        with open(os.path.join(base, "latest.txt"), encoding="utf-8") as f:
            stamp = f.read().strip()
        with open(os.path.join(base, stamp, "results.json"), encoding="utf-8") as f:
            return stamp, json.load(f)
    except OSError:
        return None, None


VN = timezone(timedelta(hours=7))


def cell(v):
    return "—" if v in (None, "", "None") else str(v)


def vn(ts):
    """Mã chung ghi thời điểm theo UTC; đổi sang giờ Việt Nam để dễ đọc."""
    if not ts:
        return "—"
    try:
        return datetime.fromisoformat(ts).astimezone(VN).isoformat(timespec="milliseconds")
    except ValueError:
        return ts


def main():
    data = {c: latest(c) for c in CASES}
    md = ["# Bảng đối chiếu ID và kết quả kiểm thử (TV3)", "",
          "Tệp này do `tv3/scripts/tong_hop.py` sinh ra từ bằng chứng mới nhất trong `tv3/bang-chung/`. "
          "Chạy lại script sau mỗi lần kiểm thử để cập nhật.", "",
          "## Kết quả theo ca", "", "| Ca | Lượt bằng chứng | Kết luận | Tiêu chí đạt |", "|---|---|---|---|"]
    for c in CASES:
        stamp, r = data[c]
        if r is None:
            md.append(f"| {NAMES[c]} | [CHỜ CHẠY] | — | — |")
            continue
        ok = sum(1 for x in r["tieu_chi"] if x["dat"])
        md.append(f"| {NAMES[c]} | `{c}/{stamp}` | {r['ket_luan']} | {ok}/{len(r['tieu_chi'])} |")

    md += ["", "## Bảng đối chiếu ID", "",
           "Thời gian đổi sang giờ Việt Nam (UTC+7); log gốc của mã chung ghi theo UTC. "
           "*Đến phản hồi* = response_at − sent_at (Academic đo); *đến commit* = processed_at − sent_at. "
           "`processed_at` lấy từ log Finance (sự kiện `created`), vì bảng `charges` của mã chung không có cột này.", "",
           "| request_id | Ca | Kênh | HTTP gửi | Có trong Finance | Khớp payload | Số dòng | sent_at | processed_at | Đến phản hồi (ms) | Đến commit (ms) |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]

    _, r = data["04-doi-chieu-ca1-ca2"]
    for x in (r or {}).get("doi_chieu", []):
        md.append(f"| {x['request_id']} | {x['ca']} | {x['kenh']} | {cell(x['http_gui'])} | "
                  f"{'Có' if x['http_tra'] == 200 else 'Không'} | {'Có' if x['khop'] else 'Không'} | 1 | "
                  f"{vn(x['sent_at'])} | {vn(x['processed_at'])} | {cell(x['ms_den_phan_hoi'])} | {cell(x['ms_den_commit'])} |")

    _, r = data["05-ca4-khoi-phuc"]
    if r:
        rest = r.get("rest_khi_dung")
        if rest:
            md.append(f"| {rest['payload']['request_id']} | 3 | REST | {rest['http']} | Không | — | 0 | "
                      f"{vn(rest['body'].get('sent_at'))} | — | {rest.get('ms_academic') or rest['ms']} | — |")
        for x in r["khoan_thu"]:
            md.append(f"| {x['request_id']} | 3 → 4 | RabbitMQ | {cell(x['http_gui'])} | "
                      f"{'Có' if x['http_tra'] == 200 else 'Không'} | {'Có' if x['khop'] else 'Không'} | "
                      f"{cell(x['so_dong_sqlite'])} | {vn(x['sent_at'])} | {vn(x['processed_at'])} | — | "
                      f"{cell(x['ms_cho_den_commit'])} |")

    _, r = data["06-ca6-xu-ly-lap"]
    if r:
        a = r["A_gui_lap_qua_queue"]
        ch = a["khoan_thu"]
        pa = ch.get("processed_at") or a.get("processed_at")  # lượt cũ không lưu được (log mất khi tạo lại worker)
        md.append(f"| {a['payload']['request_id']} | 6 (A–D) | RabbitMQ ×2, REST ×2, RabbitMQ khác nội dung | "
                  f"{'/'.join(str(s['http']) for s in a['lan_gui'])}, {r['B_rest_khac_noi_dung']['http']}, "
                  f"{r['C_rest_cung_noi_dung']['http']}, {r['D_queue_khac_noi_dung']['http']} | Có | Có | "
                  f"{a['so_dong_sqlite']} | {vn(a['lan_gui'][0]['sent_at'])} | {vn(pa)} | — | "
                  f"{cell(t.ms_between(a['lan_gui'][0]['sent_at'], pa))} |")
        e = r.get("E_sap_giua_commit_va_ack")
        if e:
            md.append(f"| {e['payload']['request_id']} | 6E (worker chết trước ack) | RabbitMQ | {e['http']} | Có | Có | "
                      f"{e['so_dong']} | — | {vn(e['commit_at'])} | — | — |")
        f_ = r.get("F_timeout_roi_gui_lai")
        if f_:
            pf = f_.get("processed_at") or (f_["tra_sau_timeout"]["charge"] or {}).get("processed_at")
            md.append(f"| {f_['payload']['request_id']} | 6F (timeout rồi gửi lại) | REST ×2 | "
                      f"{f_['lan_1']['http']}, {f_['lan_2_gui_lai']['http']} | Có | Có | {f_['so_dong']} | "
                      f"{vn(f_['lan_1']['body'].get('sent_at'))} | {vn(pf)} | "
                      f"{f_['lan_1'].get('ms_academic') or f_['lan_1']['ms']} | "
                      f"{cell(t.ms_between(f_['lan_1']['body'].get('sent_at'), pf))} |")

    path = os.path.join(t.TV3_DIR, "bao-cao", "bang-doi-chieu-id.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nĐã ghi:", path)


if __name__ == "__main__":
    main()
