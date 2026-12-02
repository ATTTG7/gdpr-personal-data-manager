from datetime import timedelta
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.security.auth import (
    Role,
    TokenPayload,
    create_access_token,
    decode_access_token,
    ensure_owner_or_roles,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)


@pytest.fixture
def jwt_env(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test_super_secret_jwt_key_for_learnhub_2026")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_EXPIRE_MINUTES", "60")


@pytest.fixture
def test_app(jwt_env):
    """Tạo ứng dụng FastAPI nhỏ để kiểm thử thực tế các endpoint phân quyền RBAC."""
    app = FastAPI()

    @app.get("/me")
    def read_me(user: TokenPayload = Depends(get_current_user)):
        return {"user_id": user.sub, "role": user.role}

    @app.get("/users/{user_id}/profile")
    def read_profile(user_id: int, user: TokenPayload = Depends(get_current_user)):
        ensure_owner_or_roles(user_id, user, bypass_roles=(Role.SUPPORT,))
        return {"owner_id": user_id, "viewed_by": user.role}

    @app.post("/admin/erasure-approve")
    def approve_erasure(user: TokenPayload = Depends(require_roles(Role.DPO))):
        return {"status": "approved", "dpo": user.sub}

    @app.get("/audit-logs")
    def read_logs(user: TokenPayload = Depends(require_roles(Role.DPO))):
        return {"logs": []}

    return TestClient(app)


# 1. Test băm mật khẩu đúng và xác thực thành công
def test_password_hashing_and_verification():
    hashed = hash_password("MatKhauManh@123")
    assert hashed != "MatKhauManh@123"
    assert verify_password("MatKhauManh@123", hashed) is True


# 2. Test nhập sai mật khẩu trả về False
def test_password_verification_wrong_password():
    hashed = hash_password("MatKhauManh@123")
    assert verify_password("SaiMatKhau", hashed) is False


# 3. Test từ chối mật khẩu quá ngắn (< 6 ký tự)
def test_password_too_short_raises_error():
    with pytest.raises(ValueError, match="ít nhất 6 ký tự"):
        hash_password("12345")


# 4. Test tạo và giải mã JWT token hợp lệ
def test_create_and_decode_valid_token(jwt_env):
    token = create_access_token(user_id=10, email="sv@learnhub.vn", role=Role.USER)
    payload = decode_access_token(token)
    assert payload.sub == "10"
    assert payload.email == "sv@learnhub.vn"
    assert payload.role == Role.USER


# 5. Test từ chối token đã hết hạn (401)
def test_expired_token_rejected(test_app):
    expired_token = create_access_token(
        user_id=1,
        email="sv@learnhub.vn",
        role=Role.USER,
        expires_delta=timedelta(minutes=-5),
    )
    res = test_app.get("/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert res.status_code == 401
    assert "hết hạn" in res.json()["detail"]


# 6. Test từ chối token bị sửa đổi chữ ký / sai secret (401)
def test_tampered_token_rejected(test_app):
    token = create_access_token(user_id=1, email="sv@learnhub.vn", role=Role.USER)
    tampered = token[:-4] + "xxxx"
    res = test_app.get("/me", headers={"Authorization": f"Bearer {tampered}"})
    assert res.status_code == 401


# 7. Test gọi API bảo vệ mà không gửi kèm token (401)
def test_missing_bearer_token_rejected(test_app):
    res = test_app.get("/me")
    assert res.status_code == 401


# 8. Test vai trò USER được phép truy cập hồ sơ của chính mình (200)
def test_user_can_access_own_profile(test_app):
    token = create_access_token(user_id=5, email="u5@learnhub.vn", role=Role.USER)
    res = test_app.get("/users/5/profile", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200


# 9. Test chống IDOR: USER không được xem hồ sơ của người khác (403)
def test_user_cannot_access_other_user_profile(test_app):
    token = create_access_token(user_id=5, email="u5@learnhub.vn", role=Role.USER)
    res = test_app.get("/users/99/profile", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 403


# 10. Test vai trò SUPPORT được phép xem hồ sơ hỗ trợ người dùng (200)
def test_support_can_view_user_profile(test_app):
    token = create_access_token(user_id=2, email="sup@learnhub.vn", role=Role.SUPPORT)
    res = test_app.get("/users/99/profile", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200


# 11. Test vai trò USER và SUPPORT bị chặn khi gọi API của DPO (403)
def test_non_dpo_forbidden_from_dpo_endpoints(test_app):
    user_token = create_access_token(user_id=5, email="u5@learnhub.vn", role=Role.USER)
    sup_token = create_access_token(user_id=2, email="sup@learnhub.vn", role=Role.SUPPORT)

    res_user = test_app.post("/admin/erasure-approve", headers={"Authorization": f"Bearer {user_token}"})
    res_sup = test_app.get("/audit-logs", headers={"Authorization": f"Bearer {sup_token}"})

    assert res_user.status_code == 403
    assert res_sup.status_code == 403


# 12. Test vai trò DPO truy cập thành công các endpoint quản trị/duyệt xóa (200)
def test_dpo_allowed_on_dpo_endpoints(test_app):
    dpo_token = create_access_token(user_id=1, email="dpo@learnhub.vn", role=Role.DPO)
    res = test_app.post("/admin/erasure-approve", headers={"Authorization": f"Bearer {dpo_token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "approved"