# LearnHub GDPR – Hệ thống quản lý dữ liệu cá nhân (BTL An toàn thông tin – Nhóm 7)

Ứng dụng nhỏ dùng **dữ liệu giả lập**, minh họa cách một dịch vụ trực tuyến quản lý dữ liệu cá nhân theo GDPR: xem, sửa, xuất dữ liệu (JSON/CSV), gửi yêu cầu xóa; phân quyền RBAC (`user` / `support` / `dpo`); mã hóa một số trường (AES-256-GCM); nhật ký truy cập (`access_logs`); retention job tự động.

Kế hoạch và phân công: xem bản "Phân công công việc7" của nhóm.

## Demo trực tuyến

* **Frontend (Streamlit Community Cloud):** `https://gdpr-personal-data-manager.streamlit.app/`
* **Backend API / Swagger UI (Render):** `https://gdpr-personal-data-manager.onrender.com/docs` *(thay bằng link Render thật của bạn)*

> **Lưu ý:** Backend chạy trên gói Render Free nên có thể tạm ngủ sau ~15 phút không truy cập. Trước khi mở Frontend, có thể truy cập trước `https://<ten-service>.onrender.com/health` để đánh thức server.

## Cấu trúc

```
backend/    FastAPI + SQLite (A: security/audit, B: api / db / vòng đời dữ liệu)
frontend/   Streamlit (C) – app.py
docs/       RoPA, DFD, ERD, sơ đồ kiến trúc, wireframe, OpenAPI YAML, seed-datasets, traceability.xlsx, demo script
tests/      test-plan.md, postman_collection.json (C)
evidence/   bằng chứng kiểm thử, đặt tên theo mã TC (C)
report/     báo cáo cuối (A biên tập), chương C
```

Đặc tả API: `docs/api/openapi.yaml` hoặc `backend/openapi.json` (hoặc xem trực tiếp tại `/docs` khi backend chạy).

## Chuẩn bị biến môi trường

Sao chép `.env.example` thành `.env` tại thư mục gốc `BTL/` và điền khóa bí mật trước khi chạy migration, seed hoặc server (không commit `.env` thật lên Git):

```powershell
Copy-Item .env.example .env
# Tạo khóa 32 bytes Base64 url-safe cho FIELD_ENCRYPTION_KEY:
python -c "import os, base64; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
# Tạo khóa ngẫu nhiên cho JWT_SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Chạy backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python migrations/run_migration.py  # khởi tạo schema SQLite
python seeds/seed.py                # tạo 50 user giả lập (S1–S5, XÓA dữ liệu cũ)
uvicorn app.main:app --reload
# http://127.0.0.1:8000/docs
```

Tài khoản test (từ `seeds/seed.py`):

| Vai trò | Email | Mật khẩu |
|---|---|---|
| `dpo` | `dpo@learnhub.vn` | `Dpo@123456` |
| `support` | `support@learnhub.vn` | `Support@123456` |
| `user` | `alice@learnhub.vn` | `Alice@123456` |

Ngoài ra, `seeds/seed.py` tạo thêm 47 tài khoản giả lập (`user4@example.com` – `user50@example.com`, mật khẩu chung `Demo@12345`) phục vụ kiểm thử 5 bộ dữ liệu `S1–S5` và retention job (chi tiết xem `docs/seed-datasets.md`).

Chạy retention job qua CLI (từ thư mục `backend/`):

```powershell
python -m app.api.v1.retention --dry-run
```

## Chạy frontend

Backend phải đang chạy trước.

```powershell
cd frontend
pip install -r requirements.txt
streamlit run app.py
# http://localhost:8501
```

Đổi địa chỉ backend bằng biến môi trường `API_BASE_URL` (mặc định `http://127.0.0.1:8000`).

## Chạy bằng Docker

```powershell
# Đảm bảo đã có file .env ở thư mục gốc BTL/
docker compose up -d --build
# Frontend: http://localhost:8501 | Backend Docs: http://localhost:8000/docs
# Backend tự động chạy migration và seed nếu database đang trống (qua backend/start.py)

# Dừng hệ thống (giữ nguyên dữ liệu DB trong volume learnhub_data):
docker compose down
```

## Chạy kiểm thử

```powershell
cd backend
pytest tests/api tests/security -v
```

## Quy ước

- Nhánh: `main` (milestone, tag v0.1–v1.0), `develop` (tích hợp), `feature/<người>-<mã module>-<mô tả>`.
- Commit: `feat(M12): ...`, `fix: ...`, `docs: ...`, `test: ...`.
- Không commit trực tiếp vào `main`/`develop`. Mỗi PR cần một người duyệt không phải tác giả; CI xanh mới được merge.
- Không commit `.env` thật hay file `*.db`; dùng `.env.example`.
- Toàn bộ dữ liệu trong repo là dữ liệu giả lập.
