# LearnHub GDPR – Hệ thống quản lý dữ liệu cá nhân (BTL An toàn thông tin – Nhóm 7)

Ứng dụng nhỏ dùng **dữ liệu giả lập**, minh họa cách một dịch vụ trực tuyến quản lý dữ liệu cá nhân theo GDPR: xem, sửa, xuất dữ liệu, gửi yêu cầu xóa; phân quyền RBAC (user / support / dpo); mã hóa một số trường; nhật ký truy cập.

Kế hoạch và phân công: xem bản "Phân công công việc7" của nhóm.

## Cấu trúc

```
backend/    FastAPI + SQLite (A: security, B: api / db / vòng đời dữ liệu)
frontend/   Streamlit (C) – app.py
docs/       RoPA, DFD, ERD, sơ đồ kiến trúc, wireframe, demo script
tests/      test-plan.md, postman_collection.json (C)
evidence/   bằng chứng kiểm thử, đặt tên theo mã TC (C)
report/     báo cáo cuối (A biên tập), chương C
```

Đặc tả API: `backend/openapi.json` (hoặc xem trực tiếp tại `/docs` khi backend chạy).

## Chạy backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seeds/seed.py          # tạo dữ liệu giả lập (XÓA dữ liệu cũ)
uvicorn app.main:app --reload
# http://127.0.0.1:8000/docs
```

Tài khoản test (từ `seeds/seed.py`):

| Vai trò | Email | Mật khẩu |
|---|---|---|
| dpo | dpo@learnhub.vn | Dpo@123456 |
| support | support@learnhub.vn | Support@123456 |
| user | alice@learnhub.vn | Alice@123456 |

## Chạy frontend

Backend phải đang chạy trước.

```powershell
cd frontend
pip install -r requirements.txt
streamlit run app.py
# http://localhost:8501
```

Đổi địa chỉ backend bằng biến môi trường `API_BASE_URL` (mặc định `http://127.0.0.1:8000`).

## Chạy kiểm thử

```powershell
cd backend
pytest -q
```

## Quy ước

- Nhánh: `main` (milestone, tag v0.1–v1.0), `develop` (tích hợp), `feature/<người>-<mã module>-<mô tả>`.
- Commit: `feat(M12): ...`, `fix: ...`, `docs: ...`, `test: ...`.
- Không commit trực tiếp vào `main`/`develop`. Mỗi PR cần một người duyệt không phải tác giả; CI xanh mới được merge.
- Không commit `.env` thật; dùng `.env.example`.
- Toàn bộ dữ liệu trong repo là dữ liệu giả lập.
