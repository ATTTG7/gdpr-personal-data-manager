# Kịch bản demo – LearnHub GDPR (C8)

Thời lượng: 8–10 phút. Chạy theo README trên máy sạch. Dữ liệu là dữ liệu giả lập.

## Chuẩn bị (trước buổi demo 30 phút)

1. Backend: `python migrations/run_migration.py`, `python seeds/seed.py`, `uvicorn app.main:app --port 8000`.
2. Frontend: `streamlit run app.py` (http://localhost:8501).
3. Mở sẵn 2 cửa sổ: một cho user (alice), một cho DPO. Tab Swagger `http://127.0.0.1:8000/docs` để minh họa API khi cần.
4. Đặt sẵn `docs/diagrams/architecture.drawio` và `docs/02-ropa.md` để chiếu khi nói về kiến trúc và cơ sở pháp lý.

## Thứ tự trình bày

| Phút | Nội dung | Thao tác | Điểm cần nhấn mạnh |
|---|---|---|---|
| 0:00–0:45 | Bối cảnh | Chiếu slide bài toán, nêu 5 giai đoạn vòng đời dữ liệu | Dữ liệu giả lập, không dữ liệu thật |
| 0:45–1:30 | Kiến trúc | Chiếu `architecture.drawio` | Frontend → API → SQLite; phần bảo mật (JWT, RBAC, AES) |
| 1:30–2:30 | Quyền riêng tư | Mở trang "Quyền riêng tư" | Mục đích khớp RoPA, cơ sở pháp lý không mặc định là consent |
| 2:30–3:30 | Xem dữ liệu | Đăng nhập alice → "Xem dữ liệu" | Dữ liệu nhạy cảm đã giải mã với chính chủ |
| 3:30–4:30 | Sửa dữ liệu | Sửa số điện thoại → Lưu | Chỉ trường được phép được sửa |
| 4:30–5:15 | Xuất dữ liệu | Bấm "Tạo tệp xuất" → tải `my-data.json` | Quyền di chuyển dữ liệu (Điều 20) |
| 5:15–6:30 | Yêu cầu xóa | Gửi yêu cầu có tick xác nhận, xem trạng thái `pending` | Quyền xóa (Điều 17), trạng thái chờ duyệt |
| 6:30–8:00 | Duyệt xóa (DPO) | Đăng nhập DPO → "DPO – Duyệt xóa" → Duyệt hoặc Từ chối | Quyết định do DPO thực hiện; hóa đơn được giữ với lý do pháp lý |
| 8:00–8:45 | Phân quyền | Đăng nhập alice, cho thấy không có menu DPO; gọi trực tiếp API `/admin/erasure` bằng token user → 403 | RBAC chặn ở backend, không chỉ ẩn trên giao diện |
| 8:45–9:30 | Retention | DPO → "DPO – Retention" → Chạy thử (dry run) | Chạy thật phải tick xác nhận |
| 9:30–10:00 | Hạn chế và kết luận | Nêu mục "Hạn chế" trong báo cáo | Không tuyên bố tuân thủ GDPR hoàn toàn |

## Phương án dự phòng

- **Backend lỗi khi đang demo:** mở ảnh chụp màn hình đã lưu trong `evidence/` theo mã TC, nói rõ là ảnh từ lần chạy trước.
- **Streamlit không mở:** chạy lại `streamlit run app.py`; nếu vẫn lỗi, dùng Swagger tại `/docs` để thực hiện các bước API.
- **Mạng yếu:** mọi thứ chạy local, không cần internet ngoài việc mở tab tài liệu.

## Câu hỏi thường gặp

- **Vì sao mã hóa chỉ 3 trường?** Theo Phụ lục B: phone, date_of_birth, address. Email cần để đăng nhập, mật khẩu được băm chứ không mã hóa.
- **Nhật ký truy cập ở đâu?** Trạng thái hiện tại: bảng `access_logs` đã có, nhưng chưa được ghi khi thao tác. Đây là hạn chế đã ghi trong báo cáo. (Cập nhật trước buổi demo nếu A đã sửa.)
- **Vì sao dùng Streamlit thay React?** Nhóm thống nhất dùng Streamlit để giảm thời gian làm giao diện; kiểm thử và API không đổi.

## Diễn tập

| Lần | Ngày | Người điều khiển | Kết quả | Lỗi gặp phải |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |

Yêu cầu: diễn tập ≥ 2 lần không lỗi trên bản chạy từ README.
