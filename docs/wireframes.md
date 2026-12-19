# Wireframe – LearnHub GDPR (C2)

Các màn hình chính theo phân công (`user`, `support`, `dpo`). Mỗi màn ghi endpoint sẽ gọi. Giao diện thực hiện bằng Streamlit (`frontend/app.py`), bố cục theo sidebar + vùng nội dung.

Ghi chú: bản PDF (`wireframes.pdf`) chưa xuất. Bản này là wireframe dạng văn bản khớp với phiên bản `frontend/app.py` hiện tại.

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
Lỗi: 401 hiển thị "Chưa đăng nhập hoặc phiên đã hết hạn (401)." / "Email hoặc mật khẩu không đúng."

## 2. Xem dữ liệu cá nhân

```
+---------------+----------------------------------------+
| Vai trò: user | Dữ liệu cá nhân của tôi                |
|---------------|----------------------------------------|
| > Xem dữ liệu | [v] P1 - Tài khoản & hồ sơ (cơ sở/hạn)|
|   Sửa dữ liệu | [v] P2 - Khóa học đã đăng ký           |
|   Xuất dữ liệu| [v] P3 - Hóa đơn                       |
|   Yêu cầu xóa | [v] P5 - Đồng ý bản tin                |
|   Quyền riêng tư (SĐT/ngày sinh/địa chỉ đã giải mã)    |
+---------------+----------------------------------------+
```

Endpoint: `GET /api/v1/me/data` → `user`, `profile` và `purposes` phân nhóm theo `P1–P5`.

## 3. Sửa dữ liệu cá nhân

```
+-----------------------------------------------------+
| Sửa dữ liệu cá nhân                                 |
|   Họ tên        [__________________________]        |
|   Số điện thoại [__________________________]        |
|   Ngày sinh     [YYYY-MM-DD________________]        |
|   Địa chỉ       [__________________________]        |
|   [x] Đồng ý nhận bản tin/khuyến mãi (P5)           |
|                              [ Lưu ]                |
|   Thông báo: "Đã lưu." / lỗi 422 hiển thị rõ        |
+-----------------------------------------------------+
```

Endpoint: `PATCH /api/v1/me/data` – trường cấm (`id`, `email`, `role`) không có trên form và bị backend chặn bằng `extra="forbid"` (422).

## 4. Xuất dữ liệu

```
+-----------------------------------------------------+
| Xuất dữ liệu cá nhân (GDPR Điều 20)                 |
|   Định dạng: (*) json   ( ) csv                     |
|          [ Tải về my-data.json / my-data.csv ]      |
+-----------------------------------------------------+
```

Endpoint: `GET /api/v1/me/export?format=json|csv` → tải file JSON hoặc CSV.

## 5. Yêu cầu xóa và trạng thái

```
+-----------------------------------------------------+
| Yêu cầu xóa dữ liệu (GDPR Điều 17)                  |
|   Lý do (không bắt buộc) [________________]         |
|   [ ] Tôi hiểu một số dữ liệu được giữ lại          |
|                              [ Gửi yêu cầu ]        |
|-----------------------------------------------------|
| Các yêu cầu của tôi                                 |
|   #3  pending    gửi 04/12/2026                     |
+-----------------------------------------------------+
```

Endpoint: `POST /api/v1/me/erasure` (201), `GET /api/v1/me/erasure`.
Lỗi 409: đã có yêu cầu đang chờ xử lý.

## 6. Màn hình DPO (duyệt xóa, nhật ký truy cập và retention)

```
+---------------+----------------------------------------+
| Vai trò: dpo  | DPO – Duyệt xóa                        |
|---------------|  #3 user 4 – pending | [Ghi chú] |Duyệt|Từ chối|
| > Duyệt xóa   |----------------------------------------|
|   Nhật ký     | DPO – Nhật ký truy cập (Access Logs)   |
|   Retention   |  Lọc: Actor / Subject / Action / Result|
|   Quyền riêng |  [Bảng access_logs]                    |
|               |----------------------------------------|
|               | DPO – Retention                        |
|               |  [Chạy thử dry-run] / [ ] Xác nhận [Chạy thật]|
+---------------+----------------------------------------+
```

Endpoints: `GET /api/v1/admin/erasure`, `PATCH /api/v1/admin/erasure/{id}` (từ chối bắt buộc có `notes`), `GET /api/v1/admin/access-logs`, `POST /api/v1/admin/retention/run?dry_run=true|false`.

## 7. Màn hình Support (hồ sơ bị che dữ liệu)

```
+------------------+-------------------------------------+
| Vai trò: support | Support – Xem hồ sơ (Dữ liệu bị che)|
|------------------|  ID người dùng: [ 3 ] [ Tra cứu ]   |
| > Support Hồ sơ  |  email: a***@learnhub.vn            |
|   Quyền riêng tư |  full_name: A***  | phone: ***103   |
+------------------+-------------------------------------+
```

Endpoint: `GET /api/v1/support/users/{id}` (chỉ vai trò `support` gọi được; `user`/`dpo` nhận 403).

---

## Ghi chú thiết kế

- Các trường nhạy cảm (`phone`, `date_of_birth`, `address`, `billing_address`) được mã hóa AES-256-GCM ở backend; giao diện người dùng chỉ nhận giá trị giải mã đối với chính chủ, còn Support chỉ thấy giá trị đã che mờ.
- Nút xóa thật trong retention được disable cho đến khi tick xác nhận để tránh bấm nhầm.
- Menu sidebar hiển thị đúng theo vai trò (`user`, `support`, `dpo`); quyền truy cập thực tế được kiểm tra lại ở backend qua RBAC.
