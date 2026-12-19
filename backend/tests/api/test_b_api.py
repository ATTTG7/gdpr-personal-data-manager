"""
B8 — Test toàn bộ API của Thành viên B.

Mã test case theo bảng đối chiếu:
  TC-VIEW  : xem dữ liệu cá nhân
  TC-EDIT  : sửa dữ liệu cá nhân
  TC-EXP   : xuất dữ liệu (GDPR Art.20)
  TC-DEL   : yêu cầu xóa + thực thi (GDPR Art.17)
  TC-RET   : retention job (GDPR Art.5.1.e)
  TC-SEED  : kiểm tra dữ liệu seed đúng

Chạy test:
    pytest tests/api/test_b_api.py -v

Lưu kết quả ra file (nộp cùng báo cáo):
    pytest tests/api/test_b_api.py -v > evidence/pytest-B.txt
"""

import os
import sys
from pathlib import Path

# Đảm bảo import được app.*
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.database import Base, get_db

# ------------------------------------------------------------------
# Fixture: tạo DB riêng cho test (không dùng learnhub.db thật)
# ------------------------------------------------------------------
TEST_DB_URL = "sqlite:///./test_learnhub.db"

@pytest.fixture(scope="module")
def test_db_engine():
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    # Xóa file DB test sau khi xong
    if Path("test_learnhub.db").exists():
        os.remove("test_learnhub.db")


@pytest.fixture(scope="module")
def db_session(test_db_engine):
    TestingSession = sessionmaker(bind=test_db_engine)
    session = TestingSession()
    yield session
    session.close()


@pytest.fixture(scope="module")
def client(test_db_engine):
    """TestClient dùng DB test thay vì DB thật."""
    TestingSession = sessionmaker(bind=test_db_engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ------------------------------------------------------------------
# Fixture: seed dữ liệu test
# ------------------------------------------------------------------
@pytest.fixture(scope="module")
def seeded(client, db_session):
    """Tạo users + profiles trong DB test."""
    from app.security.auth import hash_password
    from app.security.crypto import encrypt_field
    from app.models.user import User, Profile
    from app.models.course import Course, Enrollment
    from datetime import timezone, datetime

    now = datetime.now(timezone.utc).isoformat()

    # Tạo 3 users
    dpo = User(email="dpo@test.vn",     password_hash=hash_password("Dpo@123456"),     role="dpo",     status="active", created_at=now, updated_at=now)
    sup = User(email="sup@test.vn",     password_hash=hash_password("Sup@123456"),     role="support", status="active", created_at=now, updated_at=now)
    usr = User(email="alice@test.vn",   password_hash=hash_password("Alice@123456"),   role="user",    status="active", created_at=now, updated_at=now)
    db_session.add_all([dpo, sup, usr])
    db_session.flush()

    # Tạo profile cho alice (có mã hóa)
    profile = Profile(
        user_id=usr.id,
        full_name="Lê Thị Alice",
        phone=encrypt_field("0903333333"),
        date_of_birth=encrypt_field("2000-01-10"),
        address=encrypt_field("Số 1 Đại Cồ Việt, Hà Nội"),
        updated_at=now,
    )
    db_session.add(profile)

    # Tạo 1 course
    course = Course(title="Python Cơ Bản", price=500000, created_at=now)
    db_session.add(course)
    db_session.flush()

    enr = Enrollment(user_id=usr.id, course_id=course.id, enrolled_at=now)
    db_session.add(enr)

    db_session.commit()
    db_session.refresh(dpo); db_session.refresh(sup); db_session.refresh(usr)

    return {"dpo": dpo, "support": sup, "user": usr}


# Hàm tiện ích: đăng nhập + lấy token
def get_token(client, email: str, password: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"Login failed: {r.text}"
    return r.json()["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ==================================================================
# TC-SEED: kiểm tra seed đúng
# ==================================================================

def test_seed_login_alice(client, seeded):
    """TC-SEED-01: alice đăng nhập thành công."""
    r = client.post("/api/v1/auth/login",
                    json={"email": "alice@test.vn", "password": "Alice@123456"})
    assert r.status_code == 200
    assert r.json()["role"] == "user"
    assert "access_token" in r.json()


def test_seed_login_dpo(client, seeded):
    """TC-SEED-02: DPO đăng nhập thành công."""
    r = client.post("/api/v1/auth/login",
                    json={"email": "dpo@test.vn", "password": "Dpo@123456"})
    assert r.status_code == 200
    assert r.json()["role"] == "dpo"


def test_seed_wrong_password(client, seeded):
    """TC-SEED-03: sai mật khẩu → 401."""
    r = client.post("/api/v1/auth/login",
                    json={"email": "alice@test.vn", "password": "SaiMatKhau"})
    assert r.status_code == 401


# ==================================================================
# TC-VIEW: xem dữ liệu cá nhân
# ==================================================================

def test_view_me_data_success(client, seeded):
    """TC-VIEW-01: user xem dữ liệu của mình → 200, dữ liệu giải mã đúng."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    r = client.get("/api/v1/me/data", headers=auth(token))
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["email"] == "alice@test.vn"
    assert body["profile"]["phone"] == "0903333333"          # đã giải mã
    assert body["profile"]["date_of_birth"] == "2000-01-10"  # đã giải mã
    assert body["profile"]["address"] == "Số 1 Đại Cồ Việt, Hà Nội"


def test_view_me_data_no_token(client, seeded):
    """TC-VIEW-02: không có token → 401."""
    r = client.get("/api/v1/me/data")
    assert r.status_code == 401


def test_view_me_data_invalid_token(client, seeded):
    """TC-VIEW-03: token giả → 401."""
    r = client.get("/api/v1/me/data", headers={"Authorization": "Bearer token.gia.mao"})
    assert r.status_code == 401


# ==================================================================
# TC-EDIT: sửa dữ liệu cá nhân
# ==================================================================

def test_edit_phone_success(client, seeded):
    """TC-EDIT-01: user sửa phone → lưu mã hóa, trả về giải mã đúng."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    r = client.patch("/api/v1/me/data", headers=auth(token),
                     json={"phone": "0911222333"})
    assert r.status_code == 200
    assert r.json()["profile"]["phone"] == "0911222333"


def test_edit_invalid_phone(client, seeded):
    """TC-EDIT-02: phone không hợp lệ → 422."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    r = client.patch("/api/v1/me/data", headers=auth(token),
                     json={"phone": "abc"})
    assert r.status_code == 422


def test_edit_partial_update(client, seeded):
    """TC-EDIT-03: chỉ gửi address, phone không đổi."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    # Lấy phone hiện tại
    before = client.get("/api/v1/me/data", headers=auth(token)).json()
    phone_before = before["profile"]["phone"]

    r = client.patch("/api/v1/me/data", headers=auth(token),
                     json={"address": "123 Trần Hưng Đạo, HCM"})
    assert r.status_code == 200
    body = r.json()
    # Phone không đổi
    assert body["profile"]["phone"] == phone_before
    # Address đã cập nhật
    assert body["profile"]["address"] == "123 Trần Hưng Đạo, HCM"


# ==================================================================
# TC-EXP: xuất dữ liệu (GDPR Art.20)
# ==================================================================

def test_export_success(client, seeded):
    """TC-EXP-01: user xuất dữ liệu → 200, có đủ trường bắt buộc."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    r = client.get("/api/v1/me/export", headers=auth(token))
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "alice@test.vn"
    assert "exported_at" in body
    assert isinstance(body["enrollments"], list)
    # Dữ liệu nhạy cảm đã giải mã
    assert body["date_of_birth"] == "2000-01-10"


def test_export_no_token(client, seeded):
    """TC-EXP-02: không có token → 401."""
    r = client.get("/api/v1/me/export")
    assert r.status_code == 401


# ==================================================================
# TC-DEL: yêu cầu xóa + thực thi (GDPR Art.17)
# ==================================================================

def test_del_create_request(client, seeded):
    """TC-DEL-01: user tạo yêu cầu xóa → 201, status=pending."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    r = client.post("/api/v1/me/erasure", headers=auth(token),
                    json={"reason": "Tôi muốn xóa tài khoản"})
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "pending"
    assert body["user_id"] is not None


def test_del_duplicate_request(client, seeded):
    """TC-DEL-02: tạo request thứ 2 khi đã có pending → 409."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    r = client.post("/api/v1/me/erasure", headers=auth(token),
                    json={"reason": "Lần 2"})
    assert r.status_code == 409


def test_del_user_can_list_own(client, seeded):
    """TC-DEL-03: user xem danh sách yêu cầu của mình → thấy 1 request."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    r = client.get("/api/v1/me/erasure", headers=auth(token))
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_del_dpo_can_list_all(client, seeded):
    """TC-DEL-04: DPO xem tất cả pending → thấy request của alice."""
    token = get_token(client, "dpo@test.vn", "Dpo@123456")
    r = client.get("/api/v1/admin/erasure", headers=auth(token))
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_del_user_cannot_access_admin(client, seeded):
    """TC-DEL-05: user thường gọi /admin/erasure → 403."""
    token = get_token(client, "alice@test.vn", "Alice@123456")
    r = client.get("/api/v1/admin/erasure", headers=auth(token))
    assert r.status_code == 403


def test_del_dpo_approve_executes_erasure(client, seeded, db_session):
    """TC-DEL-06: DPO approve → profile xóa, user.status=deleted, invoice giữ retained_summary."""
    from app.models.user import User, Profile
    from app.models.erasure import ErasureRequest

    # Lấy request đang pending
    dpo_token = get_token(client, "dpo@test.vn", "Dpo@123456")
    list_r = client.get("/api/v1/admin/erasure", headers=auth(dpo_token))
    request_id = list_r.json()[0]["id"]

    # DPO approve
    r = client.patch(f"/api/v1/admin/erasure/{request_id}", headers=auth(dpo_token),
                     json={"decision": "approve", "notes": "Đã xác minh"})
    assert r.status_code == 200
    assert r.json()["status"] == "completed"

    # Kiểm tra DB: user đã bị ẩn danh và status = deleted
    alice_id = seeded["user"].id
    db_session.expire_all()
    alice = db_session.query(User).filter(User.id == alice_id).first()
    assert alice.status == "deleted"
    assert alice.email == f"deleted-{alice_id}@anonymized.invalid"

    # Kiểm tra DB: profile đã xóa
    profile = db_session.query(Profile).filter(Profile.user_id == alice.id).first()
    assert profile is None


def test_del_deleted_user_cannot_login(client, seeded):
    """TC-DEL-07: sau khi bị xóa, alice không đăng nhập được → 401."""
    r = client.post("/api/v1/auth/login",
                    json={"email": "alice@test.vn", "password": "Alice@123456"})
    assert r.status_code == 401


# ==================================================================
# TC-RET: retention job
# ==================================================================

def test_ret_dry_run_as_dpo(client, seeded):
    """TC-RET-01: DPO chạy dry-run → 200, dry_run=True, không xóa."""
    token = get_token(client, "dpo@test.vn", "Dpo@123456")
    r = client.post("/api/v1/admin/retention/run?dry_run=true",
                    headers=auth(token))
    assert r.status_code == 200
    body = r.json()
    assert body["dry_run"] is True
    assert "ran_at" in body


def test_ret_forbidden_for_user(client, seeded):
    """TC-RET-02: user thường gọi retention → 403."""
    # alice đã bị xóa, dùng support
    sup_token = get_token(client, "sup@test.vn", "Sup@123456")
    r = client.post("/api/v1/admin/retention/run?dry_run=true",
                    headers=auth(sup_token))
    assert r.status_code == 403


def test_edit_forbidden_field_returns_422(client, seeded):
    """TC-EDIT-04: gửi trường cấm (email) trong PATCH /me/data → 422."""
    token = get_token(client, "sup@test.vn", "Sup@123456")
    r = client.patch("/api/v1/me/data", headers=auth(token),
                     json={"email": "hacker@example.test"})
    assert r.status_code == 422


def test_view_grouped_by_purposes(client, seeded):
    """TC-VIEW-04: GET /me/data có nhóm dữ liệu theo mục đích (P1–P5)."""
    token = get_token(client, "sup@test.vn", "Sup@123456")
    r = client.get("/api/v1/me/data", headers=auth(token))
    assert r.status_code == 200
    purposes = r.json().get("purposes", {})
    assert "account" in purposes
    assert purposes["account"]["purpose"] == "P1"
    assert "legal_basis" in purposes["account"]
    assert "retention" in purposes["account"]


def test_export_csv_format(client, seeded):
    """TC-EXP-03: GET /me/export?format=csv trả về text/csv hợp lệ."""
    token = get_token(client, "sup@test.vn", "Sup@123456")
    r = client.get("/api/v1/me/export?format=csv", headers=auth(token))
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "section,record,field,value" in r.text


def test_del_reject_requires_notes(client, seeded):
    """TC-DEL-08: DPO từ chối không có ghi chú → 422."""
    sup_token = get_token(client, "sup@test.vn", "Sup@123456")
    req_r = client.post("/api/v1/me/erasure", headers=auth(sup_token),
                        json={"reason": "Test reject"})
    assert req_r.status_code == 201
    rid = req_r.json()["id"]
    assert req_r.json()["due_at"] is not None

    dpo_token = get_token(client, "dpo@test.vn", "Dpo@123456")
    r = client.patch(f"/api/v1/admin/erasure/{rid}", headers=auth(dpo_token),
                     json={"decision": "reject"})
    assert r.status_code == 422
