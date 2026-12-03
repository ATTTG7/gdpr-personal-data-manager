# Wireframe – LearnHub GDPR (C2)

Sáu màn hình theo phân công. Mỗi màn ghi endpoint sẽ gọi. Giao diện thực hiện bằng Streamlit (`frontend/app.py`), bố cục theo sidebar + vùng nội dung.

Ghi chú: bản PDF (`wireframes.pdf`) chưa xuất. Bản này là wireframe dạng văn bản để cả nhóm review qua PR.

---

## 1. Đăng nhập

```
+--------------------------------------------------+
| LearnHub GDPR                                    |
|--------------------------------------------------|
| Đăng nhập                                        |
|   Email     [______________________________]     |
|   Mật khẩu  [______________________________]     |
|                         [ Đăng nhập ]            |
|--------------------------------------------------|
| Thông báo quyền riêng tư (xem trước, không cần   |
| đăng nhập): mục đích xử lý + cơ sở pháp lý       |
+--------------------------------------------------+
```

Endpoint: `POST /api/v1/auth/login` → lưu `access_token` và `role`.
Lỗi: 401 hiển thị "Email hoặc mật khẩu không đúng" (theo auth.py).

## 2. Xem dữ liệu cá nhân

```
+------------+-------------------------------------------+
| Vai trò: user                                          |
|------------|-------------------------------------------|
| > Xem dữ liệu | Tài khoản                              |
|   Sửa dữ liệu | email, role, status, created_at        |
|   Xuất dữ liệu| Hồ sơ                                  |
|   Yêu cầu xóa | họ tên, SĐT, ngày sinh, địa chỉ        |
|   Quyền riêng tư  (SĐT/ngày sinh/địa chỉ đã giải mã)   |
|------------|-------------------------------------------|
```

Endpoint: `GET /api/v1/me/data` → `user` và `profile` (có thể `null`).

## 3. Sửa dữ liệu cá nhân

```
+-----------------------------------------------------+
| Sửa dữ liệu cá nhân                                 |
|   Họ tên        [__________________________]        |
|   Số điện thoại [__________________________]        |
|   Ngày sinh     [YYYY-MM-DD________________]        |
|   Địa chỉ       [__________________________]        |
|                              [ Lưu ]                |
|   Thông báo: "Đã lưu." / lỗi 422 hiển thị rõ        |
+-----------------------------------------------------+
```

Endpoint: `PATCH /api/v1/me/data` – chỉ gửi trường đã nhập. Trường cấm (id, email) không có trên form.

## 4. Xuất dữ liệu

```
+-----------------------------------------------------+
| Xuất dữ liệu cá nhân (GDPR Điều 20)                 |
|   Định dạng: JSON (API hiện chỉ hỗ trợ JSON)        |
|                  [ Tải my-data.json ]               |
+-----------------------------------------------------+
```

Endpoint: `GET /api/v1/me/export` → `UserDataExport`.

## 5. Yêu cầu xóa và trạng thái

```
+-----------------------------------------------------+
| Yêu cầu xóa dữ liệu (GDPR Điều 17)                  |
|   Lý do (không bắt buộc) [________________]         |
|   [ ] Tôi hiểu một số dữ liệu được giữ lại          |
|                              [ Gửi yêu cầu ]        |
|-----------------------------------------------------|
| Các yêu cầu của tôi                                 |
|   #3  pending    gửi 03/12/2026                     |
|   #2  completed  gửi 01/12/2026                     |
+-----------------------------------------------------+
```

Endpoint: `POST /api/v1/me/erasure` (201), `GET /api/v1/me/erasure`.
Lỗi 409: "Bạn đã có yêu cầu đang chờ xử lý".

## 6. Màn hình DPO (duyệt xóa và retention)

```
+-----------------------------------------------------+
| DPO – Duyệt xóa                                     |
|  #3 user 4 – pending – "Muốn xóa tài khoản" |Duyệt|Từ chối|
|-----------------------------------------------------|
| DPO – Retention                                     |
|  [ Chạy thử (dry run) ]                             |
|  [ ] Tôi xác nhận xóa thật                          |
|  [ Chạy thật ]  (disabled cho đến khi tick)         |
+-----------------------------------------------------+
```

Endpoint: `GET /api/v1/admin/erasure`, `PATCH /api/v1/admin/erasure/{id}` (decision = approve | reject), `POST /api/v1/admin/retention/run?dry_run=true|false`.
Chỉ vai trò `dpo` thấy hai mục này. Support gọi các endpoint này sẽ nhận 403.

---

## Ghi chú thiết kế

- Các trường nhạy cảm (SĐT, ngày sinh, địa chỉ) được mã hóa ở backend, giao diện chỉ thấy giá trị đã giải mã.
- Nút xóa thật trong retention được disable cho đến khi xác nhận, để tránh bấm nhầm.
- Chưa có màn hình nhật ký truy cập vì spec chưa có endpoint `access_logs`. Cần hỏi B.
