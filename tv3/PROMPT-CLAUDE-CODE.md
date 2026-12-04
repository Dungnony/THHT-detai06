Dán đoạn dưới vào Claude Code (mở trong thư mục `chu-de-06`, Docker Desktop đang chạy):

---

Đọc CLAUDE.md, README.md và tv3/README.md. Sau đó làm lần lượt, mỗi bước ghi vào tv3/NHAT-KY.md:

1. Chạy `docker compose up -d --build` và `docker compose ps`. Nếu build hoặc khởi động lỗi thì sửa, nhưng không được đổi hợp đồng chung (endpoint, payload, queue, tài khoản, tên service). Chờ RabbitMQ healthy.
2. Chạy lần lượt và cho tôi xem kết quả PASS/FAIL:
   - python tv3/scripts/kiem_tra_trien_khai.py
   - python tv3/scripts/doi_chieu.py --tu-tao
   - python tv3/scripts/ca4_khoi_phuc.py
   - python tv3/scripts/ca6_xu_ly_lap.py --mo-phong-sap --timeout-rest
   - python tv3/scripts/tong_hop.py
   Có tiêu chí FAIL thì tìm nguyên nhân thật, sửa mã hoặc script rồi chạy lại. Không sửa tiêu chí cho dễ đạt.
3. Mở tv3/bao-cao/bang-doi-chieu-id.md. Cập nhật mọi số in nghiêng (thời gian, ms, send_id, request_id) trong tv3/bao-cao/02-phuc-hoi-va-nhat-quan.md, tv3/bao-cao/03-nhan-xet-ca1-cho-TV1.md và tv3/trinh-bay/*.md cho khớp lượt chạy Docker mới. Bỏ câu ghi chú "lượt chạy kiểm tra không Docker".
4. Chạy `python demo/run.py` (queue phải trống, đúng 1 worker) để cả nhóm có bằng chứng 6 ca.
5. Tóm tắt cho tôi: ca nào đạt, đã sửa gì, còn chỗ nào cần ID từ TV1/TV2.
