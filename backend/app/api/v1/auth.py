"""
Router: /api/v1/auth — Xác thực người dùng.

Endpoints:
  POST /auth/login  — đăng nhập, nhận JWT token

Các hàm dùng từ module A (app/security/auth.py):
  - verify_password(plain, hashed) → kiểm tra mật khẩu
  - create_access_token(user_id, email, role) → tạo JWT
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.security.audit import get_client_ip, record_access
from app.security.auth import verify_password, create_access_token, Role
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Auth — Xác thực"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Đăng nhập, nhận JWT token",
    description=(
        "Gửi email + password, nhận access_token để dùng cho các API khác. "
        "Thêm vào header: `Authorization: Bearer <token>`"
    ),
)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    # Bước 1: tìm user theo email
    user = db.query(User).filter(User.email == body.email).first()

    # Bước 2: kiểm tra tồn tại + mật khẩu đúng
    # Dùng cùng thông báo lỗi cho cả 2 trường hợp (tránh lộ email có tồn tại không)
    if not user or not verify_password(body.password, user.password_hash):
        record_access(
            db=db,
            actor_id=user.id if user else None,
            actor_role=user.role if user else None,
            subject_id=user.id if user else None,
            action="login",
            resource="auth/login",
            result="denied",
            ip=ip,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Bước 3: kiểm tra tài khoản còn hoạt động không
    if user.status != "active":
        record_access(
            db=db,
            actor_id=user.id,
            actor_role=user.role,
            subject_id=user.id,
            action="login",
            resource="auth/login",
            result="denied",
            ip=ip,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tài khoản đã bị vô hiệu hóa.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Bước 4: tạo JWT token dùng hàm của A
    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=Role(user.role),
    )

    record_access(
        db=db,
        actor_id=user.id,
        actor_role=user.role,
        subject_id=user.id,
        action="login",
        resource="auth/login",
        result="success",
        ip=ip,
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
    )
