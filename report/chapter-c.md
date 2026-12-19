# Chương C – Giao diện và kiểm thử

## C.1 Giao diện người dùng và quản trị

Giao diện được xây dựng bằng Streamlit (`frontend/app.py`), gọi API REST của backend theo đặc tả `docs/api/openapi.yaml` (`backend/openapi.json`). Nhóm chọn Streamlit thay cho React + Vite để giảm khối lượng code giao diện, trong khi vẫn giữ nguyên hợp đồng API và luồng kiểm thử.

Giao diện phân tách theo 3 vai trò trả về khi đăng nhập:

- **Người dùng (`user`):** xem dữ liệu cá nhân phân nhóm theo mục đích `P1–P5` (`GET /me/data`), sửa dữ liệu và tùy chọn đồng ý bản tin (`PATCH /me/data`), xuất dữ liệu JSON hoặc CSV (`GET /me/export?format=json|csv`), gửi yêu cầu xóa và theo dõi trạng thái (`POST` và `GET /me/erasure`), xem trang thông báo quyền riêng tư.
- **Hỗ trợ (`support`):** tra cứu hồ sơ người dùng với dữ liệu nhạy cảm bị che mờ (`GET /support/users/{id}`) và trang quyền riêng tư.
- **DPO (`dpo`):** duyệt hoặc từ chối yêu cầu xóa kèm ghi chú (`PATCH /admin/erasure/{id}`, bắt buộc ghi chú khi từ chối), xem và lọc nhật ký truy cập (`GET /admin/access-logs`), và chạy retention job ở chế độ thử trước hoặc chạy thật (`POST /admin/retention/run`). Chạy thật yêu cầu tick xác nhận để tránh bấm nhầm.

Việc ẩn/hiện menu theo vai trò chỉ là lớp giao diện; quyền truy cập được kiểm tra lại ở backend qua RBAC (`require_roles`), nên gọi trực tiếp API sai vai trò sẽ nhận mã `403`.

Trang "Quyền riêng tư" hiển thị các mục đích xử lý kèm cơ sở pháp lý, khớp với RoPA trong `docs/02-ropa.md`. Các trường nhạy cảm (`phone`, `date_of_birth`, `address`, `billing_address`) được mã hóa AES-256-GCM trong cơ sở dữ liệu; giao diện người dùng chỉ nhận giá trị đã giải mã đối với chính chủ.

## C.2 Phương pháp kiểm thử

Kế hoạch kiểm thử gồm 48 test case, phân theo nhóm: tài liệu, dữ liệu giả lập, xác thực, phân quyền, xem, sửa, xuất, yêu cầu xóa, mã hóa, nhật ký, support, retention và bảo mật (`tests/test-plan.md`). Ngoài ra có bộ Postman collection gồm 21 request có assert (`tests/postman_collection.json`).

Các loại kiểm thử đã thực hiện:

1. **Kiểm thử tự động cho backend:** `pytest tests/api tests/security -v` chạy 46 test trên API và bảo mật (`backend/evidence/pytest-B.txt`, `evidence/pytest-C-run.txt`), kết quả **46/46 đạt**.
2. **Kiểm thử luồng API & bằng chứng thực tế:** chạy 28 kiểm tra trên các TC chính với dữ liệu seed 50 user (`S1–S5`), kết quả **28/28 đạt** (`evidence/smoke-run-C.txt`), kèm các tệp bằng chứng cụ thể (`TC-ENC-01.txt`, `TC-EXP-01.json`, `TC-EXP-03.csv`, `TC-DEL-04.txt`, `TC-LOG-01.txt`, `TC-RET-01.txt`, `TC-SEED-01.txt`, `TC-SUP-01.txt`).
3. **Kiểm thử giao diện (lần đầu):** kiểm tra đăng nhập, menu user/DPO và các trang cơ bản (`evidence/ui-smoke-run-C.txt`). Cần chạy lại cho các màn hình vừa bổ sung (`Support`, `DPO – Nhật ký truy cập`, chọn JSON/CSV, ghi chú từ chối).

Chưa thực hiện: chạy lại kiểm thử UI trên phiên bản giao diện mới, chạy bộ Postman collection bằng Newman, kiểm thử E2E bằng trình duyệt (Playwright nếu cần), và kiểm thử lại trên máy sạch theo `README.md`. Các hạng mục này cần hoàn tất trước khi nộp.

## C.3 Kết quả và xử lý lỗi đã biết

| Mã | Kết quả trước đây | Trạng thái hiện tại | Ghi chú |
|---|---|---|---|
| BUG-01 / TC-LOG-01 | Không đạt | **Đã đóng (Đạt)** | Đã bổ sung `backend/app/security/audit.py` (`record_access`), tích hợp ghi log cho các hành động đăng nhập/xem/sửa/xuất/xóa/duyệt/support/retention (không chứa PII) và endpoint `GET /api/v1/admin/access-logs`. |

Các lỗi về môi trường đã gặp và xử lý: `backend/requirements.txt` trước đây thiếu `cryptography`, `PyJWT`, `passlib`, `bcrypt`, `email-validator`, `pytest`, `httpx` và `Faker` — đã bổ sung đầy đủ vào `requirements.txt`. Biến môi trường `FIELD_ENCRYPTION_KEY` và `JWT_SECRET_KEY` cần được thiết lập trong `.env` (tạo từ `.env.example`) trước khi chạy migration, seed và server.

## C.4 Kết luận chương

Hệ thống và giao diện đã đáp ứng đầy đủ các luồng quyền của chủ thể dữ liệu theo Điều 15, 16, 17, 20, phân quyền 3 vai trò (`user`/`support`/`dpo`), mã hóa trường nhạy cảm và nhật ký truy cập (`access_logs` theo Điều 5(2) và Điều 32). Các hạng mục còn lại trước khi nộp gồm chạy kiểm thử UI bổ sung, chạy Postman/Newman, kiểm thử cài đặt trên máy sạch và hoàn thiện báo cáo tổng.
