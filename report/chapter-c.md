# Chương C – Giao diện và kiểm thử

## C.1 Giao diện người dùng và quản trị

Giao diện được xây dựng bằng Streamlit (`frontend/app.py`), gọi API REST của backend theo đặc tả `backend/openapi.json`. Nhóm chọn Streamlit thay cho React + Vite để giảm khối lượng code giao diện, trong khi vẫn giữ nguyên hợp đồng API và luồng kiểm thử.

Giao diện gồm hai nhóm chức năng:

- **Người dùng (mọi vai trò):** xem dữ liệu cá nhân (`GET /me/data`), sửa dữ liệu (`PATCH /me/data`), xuất dữ liệu JSON (`GET /me/export`), gửi yêu cầu xóa và theo dõi trạng thái (`POST` và `GET /me/erasure`), xem trang thông báo quyền riêng tư.
- **DPO:** duyệt hoặc từ chối yêu cầu xóa (`PATCH /admin/erasure/{id}`), chạy retention job ở chế độ thử trước (`POST /admin/retention/run`). Chạy thật yêu cầu tick xác nhận để tránh bấm nhầm.

Menu hiển thị theo vai trò trả về khi đăng nhập. Người dùng thường không thấy mục DPO. Việc ẩn menu chỉ là lớp giao diện; quyền truy cập được kiểm tra lại ở backend qua RBAC, nên gọi trực tiếp API với token của user sẽ nhận 403.

Trang "Quyền riêng tư" hiển thị các mục đích xử lý kèm cơ sở pháp lý, khớp với RoPA trong `docs/02-ropa.md`. Các trường nhạy cảm (số điện thoại, ngày sinh, địa chỉ) được mã hóa AES-256-GCM trong cơ sở dữ liệu; giao diện chỉ nhận giá trị đã giải mã đối với chính chủ.

Hạn chế: giao diện chưa có màn hình nhật ký truy cập cho DPO, vì đặc tả chưa có endpoint `access_logs` và chức năng ghi log chưa được triển khai (xem C.3).

## C.2 Phương pháp kiểm thử

Kế hoạch kiểm thử gồm 47 test case, phân theo nhóm: tài liệu, dữ liệu giả lập, xác thực, phân quyền, xem, sửa, xuất, yêu cầu xóa, mã hóa, nhật ký, retention và bảo mật (`tests/test-plan.md`). Ngoài ra có bộ Postman collection gồm 18 request có assert (`tests/postman_collection.json`).

Các loại kiểm thử đã thực hiện:

1. **Kiểm thử tự động cho backend:** `pytest` chạy 38 test trên server đang chạy, kết quả 38/38 đạt (`evidence/pytest-C-run.txt`).
2. **Kiểm thử thủ công qua API:** script chạy 24 kiểm tra trên các TC chính với server thật, kết quả 23/24 đạt (`evidence/smoke-run-C.txt`). Kiểm tra cột mã hóa trong bảng `profiles` cho thấy giá trị lưu là ciphertext.
3. **Kiểm thử giao diện:** kiểm tra đăng nhập, menu theo vai trò và các trang chính với Streamlit AppTest, không có lỗi ngoại lệ (`evidence/ui-smoke-run-C.txt`).

Chưa thực hiện: chạy bộ Postman collection bằng Newman, kiểm thử E2E bằng trình duyệt (Playwright), và kiểm thử lại trên máy sạch theo README. Các hạng mục này cần thực hiện trước khi nộp.

## C.3 Kết quả và lỗi đã biết

| Mã | Kết quả | Ghi chú |
|---|---|---|
| TC-LOG-01 | Không đạt | Sau các thao tác xem, sửa, xuất và yêu cầu xóa, bảng `access_logs` không có bản ghi mới. Mã nguồn chưa có chỗ nào ghi log. Thuộc module M8 (A6), cần A hoàn thiện. |

Các lỗi về môi trường đã gặp và xử lý khi chạy lại: `requirements.txt` của backend thiếu `cryptography`, `PyJWT`, `passlib`, `bcrypt`, `email-validator`, và các công cụ kiểm thử `pytest`, `httpx`. Nhóm đã bổ sung vào file này. Biến môi trường `FIELD_ENCRYPTION_KEY` và `JWT_SECRET_KEY` phải được đặt trước khi chạy seed và server.

## C.4 Kết luận chương

Giao diện đáp ứng các luồng quyền của chủ thể dữ liệu theo Điều 15, 16, 17 và 20 ở mức chức năng. Nhật ký truy cập (nguyên tắc trách nhiệm giải trình, Điều 5(2) và Điều 32) chưa hoàn thiện và được ghi nhận là hạn chế của đề tài.
