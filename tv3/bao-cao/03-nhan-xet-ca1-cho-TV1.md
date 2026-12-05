# 3. Kiểm tra chéo ca 1 (TV3 nhận xét cho TV1)

**Kết luận:** [ĐIỀN SAU KHI XEM BẰNG CHỨNG CỦA TV1]. TV3 đã tự chạy lại ca 1 với ID `TV3-CA1-…`. Kết quả **201**, tra lại khớp đủ 3 trường, phản hồi trong *11 ms* (chạy mã nguồn chung bằng Docker ngày 05/12). Đây là mốc để so với bằng chứng của TV1.

## Checklist (đánh dấu khi xem bằng chứng của TV1)

- [ ] Payload đủ 4 trường `request_id`, `student_id`, `semester`, `amount_vnd`; `amount_vnd` là số nguyên dương
- [ ] `POST /sync/tuition` trả **201** và có `sent_at`, `response_at`
- [ ] `GET /charges/{request_id}` trả 200 với **đúng** sinh viên, học kỳ, số tiền
- [ ] `source` của khoản thu là `rest`
- [ ] Có phản hồi gốc (JSON) chứ không chỉ ảnh chụp màn hình
- [ ] Có thử số tiền âm: trả 422 và không tạo khoản thu (YC01)
- [ ] ID của ca 1 không bị dùng lại ở ca khác
- [ ] Thời gian đến phản hồi tính đúng công thức `response_at − sent_at`

## Đối chứng của TV3

Lấy từ `tv3/bang-chung/04-doi-chieu-ca1-ca2/20261205-223301/` (giờ Việt Nam; log gốc ghi UTC):

| request_id | HTTP | GET | Khớp | sent_at | Đến phản hồi | Đến commit |
|---|---|---|---|---|---|---|
| TV3-CA1-1205223300-492 | 201 | 200 | Có | 2026-12-05T22:33:00.348+07:00 | *11 ms* | *10 ms* |

Để đối chiếu đúng ID của TV1, lưu các ID đó vào `tv3/ids-ca1-ca2.json` theo mẫu `tv3/ids-mau.json`, rồi chạy:

```
python tv3/scripts/doi_chieu.py --input tv3/ids-ca1-ca2.json
```

## Góp ý cho TV1
[ĐIỀN: ghi chỗ thiếu theo checklist. Ví dụ: "Thiếu ca số tiền âm", "Chỉ có ảnh, chưa có JSON phản hồi".]
