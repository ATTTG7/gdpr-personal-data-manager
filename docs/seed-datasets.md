# Tài liệu mô tả dữ liệu giả lập (Seed Datasets – TC-SEED-01)

Script `backend/seeds/seed.py` tạo lại toàn bộ cơ sở dữ liệu SQLite (`learnhub.db`) từ đầu bằng dữ liệu giả lập (Faker `en_GB` + tên miền `example.com` theo chuẩn RFC 2606, không chứa dữ liệu thật).

## 1. Tài khoản demo cố định

| ID | Email | Mật khẩu | Vai trò | Tên hiển thị |
|---|---|---|---|---|
| 1 | `dpo@learnhub.vn` | `Dpo@123456` | `dpo` | Sarah Jenkins (DPO) |
| 2 | `support@learnhub.vn` | `Support@123456` | `support` | David Miller (Support) |
| 3 | `alice@learnhub.vn` | `Alice@123456` | `user` | Alice Johnson |

## 2. Năm bộ dữ liệu mẫu (`S1–S5`, tổng 50 người dùng)

Mật khẩu chung cho các tài khoản giả lập (`user4@example.com` – `user50@example.com`): `Demo@12345`.

| Bộ | Phạm vi ID | Đặc điểm dữ liệu | Dùng để kiểm thử |
|---|---|---|---|
| **S1 – Bình thường** | `4–38` | Tài khoản `active`, có profile mã hóa AES-256-GCM, 1–2 khóa học, 1 hóa đơn còn hạn, có/không đồng ý bản tin (`P5`). | Xem, sửa, xuất dữ liệu, màn hình Support che dữ liệu |
| **S2 – Đã đóng tài khoản** | `39–41` | `status = 'closed'`, `closed_at` cách đây **45 ngày** (quá hạn 30 ngày của `P1`). | Retention R1: xóa hồ sơ/đăng ký/consent và ẩn danh tài khoản |
| **S3 – Không hoạt động** | `42–44` | Có `consents` (`purpose='marketing', granted=1`), `last_activity_at` cách đây **26 tháng** (quá hạn 24 tháng của `P5`). | Retention R2: tự động rút đồng ý bản tin (`granted=0`) |
| **S4 – Hóa đơn** | `45–46` | Mỗi user có 1 hóa đơn hết hạn (phát hành **8 năm trước**, quá hạn 7 năm `P3`) và 1 hóa đơn còn hạn (60 ngày trước). | Retention R3 xóa hóa đơn hết hạn; quy trình xóa giữ hóa đơn còn hạn (`user_id=NULL`) |
| **S5 – Yêu cầu xóa** | `47–48` | User `47`: yêu cầu `pending` tạo **35 ngày trước** (đã quá hạn `due_at` 30 ngày); User `48`: yêu cầu `pending` mới (2 ngày trước). | Quy trình DPO duyệt/từ chối và lọc danh sách quá hạn (`overdue=true`) |
| **Dự phòng & Log cũ** | `49–50` + 20 log | 2 tài khoản `active` dự phòng test xóa; 20 bản ghi `access_logs` tạo **14 tháng trước** (quá hạn 12 tháng `P4`). | Test xóa thủ công và Retention R4 xóa log cũ |
