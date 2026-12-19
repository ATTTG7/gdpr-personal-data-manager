# Kịch bản demo – LearnHub GDPR (C8)

Thời lượng: 8–10 phút. Chạy theo README trên máy sạch. Dữ liệu là dữ liệu giả lập.

## Chuẩn bị (trước buổi demo 30 phút)

1. Backend: `python migrations/run_migration.py`, `python seeds/seed.py`, `uvicorn app.main:app --port 8000`.
2. Frontend: `streamlit run app.py` (http://localhost:8501).
3. Mở sẵn cửa sổ trình duyệt cho các vai trò (`alice@learnhub.vn`, `support@learnhub.vn`, `dpo@learnhub.vn`) và tab Swagger `http://127.0.0.1:8000/docs` để minh họa API khi cần.
4. Đặt sẵn `docs/diagrams/architecture.drawio`, `docs/diagrams/erd.png` và `docs/02-ropa.md` để chiếu khi nói về kiến trúc, schema và cơ sở pháp lý.

## Thứ tự trình bày

| Phút | Nội dung | Thao tác | Điểm cần nhấn mạnh |
|---|---|---|---|
| 0:00–0:45 | Bối cảnh | Chiếu slide bài toán, nêu 5 giai đoạn vòng đời dữ liệu | Dữ liệu giả lập (50 user `S1–S5`), không dữ liệu thật |
| 0:45–1:30 | Kiến trúc | Chiếu `architecture.drawio` & `erd.png` | Frontend → API → SQLite; JWT, RBAC, AES-256-GCM, `access_logs` |
| 1:30–2:30 | Quyền riêng tư | Mở trang "Quyền riêng tư" | Mục đích khớp RoPA, 5/6 mục đích không mặc định là consent |
| 2:30–3:30 | Xem dữ liệu | Đăng nhập `alice@learnhub.vn` → "Xem dữ liệu" | Dữ liệu phân nhóm `P1–P5` kèm cơ sở pháp lý/thời hạn, đã giải mã với chính chủ |
| 3:30–4:30 | Sửa dữ liệu | Sửa số điện thoại hoặc `marketing_consent` → Lưu | Chỉ trường được phép được sửa; gửi trường cấm bị chặn 422 |
| 4:30–5:15 | Xuất dữ liệu | Chọn `json` hoặc `csv` → tải `my-data.json` / `my-data.csv` | Quyền di chuyển dữ liệu ở định dạng đọc được bằng máy (Điều 20) |
| 5:15–6:15 | Yêu cầu xóa & Support | Alice gửi yêu cầu xóa (`pending`); đăng nhập `support@learnhub.vn` tra cứu ID 3 | Support chỉ thấy email/tên/SĐT bị che mờ (`***`) |
| 6:15–7:45 | Duyệt xóa & Nhật ký (DPO) | Đăng nhập `dpo@learnhub.vn` → "DPO – Duyệt xóa" (từ chối bắt buộc có ghi chú, duyệt xóa & ẩn danh user, giữ hóa đơn) → "DPO – Nhật ký truy cập" | Quyết định do DPO thực hiện; hóa đơn giữ theo Điều 17(3)(b); mọi thao tác đều có log không chứa PII |
| 7:45–8:30 | Phân quyền | Gọi API `/admin/erasure` hoặc `/admin/access-logs` bằng token user → 403 | RBAC chặn ở backend, không chỉ ẩn menu giao diện |
| 8:30–9:30 | Retention | DPO → "DPO – Retention" → Chạy thử (`dry_run=true`) liệt kê dữ liệu quá hạn `S2–S4` | Chạy thật phải tick xác nhận |
| 9:30–10:00 | Hạn chế và kết luận | Nêu mục "Hạn chế" trong báo cáo | Không tuyên bố tuân thủ GDPR hoàn toàn |

## Phương án dự phòng

- **Backend lỗi khi đang demo:** mở bằng chứng đã lưu trong `evidence/` theo mã TC, nói rõ là kết quả từ lần chạy trước.
- **Streamlit không mở:** chạy lại `streamlit run app.py`; nếu vẫn lỗi, dùng Swagger tại `/docs` để thực hiện các bước API.
- **Mạng yếu:** mọi thứ chạy local, không cần internet ngoài việc mở tab tài liệu.

## Câu hỏi thường gặp

- **Vì sao mã hóa chỉ 3 trường hồ sơ (và `billing_address`)?** Theo Phụ lục B: `phone`, `date_of_birth`, `address` (và `billing_address`). Email cần để đăng nhập, mật khẩu được băm bcrypt chứ không mã hóa.
- **Nhật ký truy cập hoạt động thế nào?** Mọi thao tác đăng nhập, xem, sửa, xuất, yêu cầu xóa, duyệt/từ chối, support tra cứu và retention đều được `app/security/audit.py` ghi vào `access_logs` (chỉ lưu siêu dữ liệu, không lưu giá trị PII), và DPO xem/lọc được qua `GET /api/v1/admin/access-logs` hoặc trang "DPO – Nhật ký truy cập".
- **Vì sao dùng Streamlit thay React?** Nhóm thống nhất dùng Streamlit để giảm thời gian làm giao diện; kiểm thử và hợp đồng API không đổi.

## Diễn tập

| Lần | Ngày | Người điều khiển | Kết quả | Lỗi gặp phải |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |

Yêu cầu: diễn tập ≥ 2 lần không lỗi trên bản chạy từ README.
