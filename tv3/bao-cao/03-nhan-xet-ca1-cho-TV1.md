# 3. Kiểm tra chéo ca 1 (TV3 nhận xét cho TV1)

**Kết luận:** ca 1 trong bằng chứng chung của nhóm **đạt**. Lượt `chu-de-06/evidence/493ce8a337` (do `chu-de-06/demo/run.py` sinh ra ngày 05/12/2026) gửi `493ce8a337-S01` qua REST và nhận **201** sau *32 ms*. Finance ghi xong sau *30 ms*. Tra cứu khớp đủ 3 trường, `source = rest`, có log của cả Academic lẫn Finance. TV3 đã tra lại ID này trên Finance đang chạy: vẫn còn, đúng 1 dòng. Bằng chứng nhóm còn thiếu ca số tiền âm, TV3 đã tự thử bổ sung: **422**, không tạo khoản thu.

Script: `tv3/scripts/kiem_tra_cheo_ca1.py`. Bằng chứng: `tv3/bang-chung/07-kiem-tra-cheo-ca1/20261205-225536/` (**8/8 tiêu chí đạt**).

## Checklist

- [x] Payload đủ 4 trường `request_id`, `student_id`, `semester`, `amount_vnd`; `amount_vnd` là số nguyên dương (`SV001`, `2026-1`, `1500000`, lấy từ `demo/run.py` dòng 49)
- [x] `POST /sync/tuition` trả **201** và có `sent_at`, `response_at`
- [x] `GET /charges/{request_id}` trả 200 với **đúng** sinh viên, học kỳ, số tiền
- [x] `source` của khoản thu là `rest`
- [x] Có phản hồi gốc (JSON) chứ không chỉ ảnh chụp màn hình (`results.json`, `events.log` có `sent`/`response` của Academic và `received`/`created` của Finance)
- [ ] Có thử số tiền âm: trả 422 và không tạo khoản thu (YC01). **Bằng chứng nhóm không có**; TV3 đã tự thử với ID `TV3-CA1NEG-…`: 422, tra lại 404.
- [x] ID của ca 1 không bị dùng lại ở ca khác
- [x] Thời gian đến phản hồi tính đúng công thức `response_at − sent_at` (*32 ms*). Script nhóm chưa tự tính, TV3 tính từ dữ liệu gốc.

## Số liệu đối chiếu

Giờ Việt Nam (log gốc ghi UTC).

| Nguồn | request_id | HTTP | GET | Khớp | sent_at | Đến phản hồi | Đến commit |
|---|---|---|---|---|---|---|---|
| Bằng chứng nhóm (`493ce8a337`) | 493ce8a337-S01 | 201 | 200 | Có | 2026-12-05T22:27:30.771+07:00 | *32 ms* | *30 ms* |
| TV3 tự chạy (`04-doi-chieu-ca1-ca2/20261205-223301`) | TV3-CA1-1205223300-492 | 201 | 200 | Có | 2026-12-05T22:33:00.348+07:00 | *11 ms* | *10 ms* |

Hai lượt cùng kết quả. Chênh vài chục ms là dao động giữa các lần gọi, không phải khác biệt về cơ chế.

## Góp ý cho TV1

1. **Thêm ca số tiền âm (YC01).** `demo/run.py` chỉ gửi payload hợp lệ. Nên thêm 1 bước gửi `amount_vnd < 0`, kiểm tra 422 và tra lại 404. TV3 đã chạy thử, kết quả có thể dùng ngay: `07-kiem-tra-cheo-ca1/20261205-225536`, mục `so_tien_am`.
2. **So đủ 3 trường khi tra cứu.** `verify_row` (`demo/run.py` dòng 62) chỉ kiểm `request_id` và `amount_vnd`, chưa kiểm `student_id`, `semester`. Dữ liệu thực tế vẫn khớp (TV3 đã so), nhưng script nên kiểm đủ.
3. **Ghi số thời gian ra bằng chứng.** `results.json` có `sent_at`/`response_at`, nhưng script không tính số ms; còn `processed_at` chỉ nằm trong `events.log`. Nên in bảng "đến phản hồi / đến commit" cho từng ID để báo cáo khỏi phải tính tay.
4. **Ca 3 trong cùng lượt: REST trả 503 sau 8 009 ms** (22:27:34.246 → 22:27:42.255), còn lượt của TV3 (`05-ca4-khoi-phuc/20261205-223403`) là 4 006 ms. Cả hai đều vượt timeout 3 s, do DNS của Docker mất vài giây mới báo không còn tên `finance-api`, và thời gian này không cố định giữa các lượt. Khi trình bày, nên nói "503 sau 4–8 giây, lâu hơn timeout 3 s" và trích đúng số của lượt đang dùng.

Nếu TV1 có thêm bằng chứng riêng (ảnh Swagger, ID khác), lưu ID vào `tv3/ids-ca1-ca2.json` theo mẫu `tv3/ids-mau.json` rồi chạy `python tv3/scripts/doi_chieu.py --input tv3/ids-ca1-ca2.json`, hoặc chạy `kiem_tra_cheo_ca1.py --bang-chung <thư mục lượt>`.
