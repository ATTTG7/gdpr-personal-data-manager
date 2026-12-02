import os
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from pydantic import BaseModel


class Role(str, Enum):
    """3 vai trò chuẩn theo Ma trận phân quyền RBAC (Phụ lục A)."""
    USER = "user"
    SUPPORT = "support"
    DPO = "dpo"


class TokenPayload(BaseModel):
    """Cấu trúc dữ liệu nhúng bên trong JWT."""
    sub: str          # user_id dạng chuỗi
    email: str
    role: Role
    exp: Optional[int] = None


# Cấu hình băm mật khẩu bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Scheme đọc header: Authorization: Bearer <token>
bearer_scheme = HTTPBearer(auto_error=False)


def _get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("Biến môi trường JWT_SECRET_KEY chưa được thiết lập.")
    return secret


def _get_jwt_algorithm() -> str:
    return os.getenv("JWT_ALGORITHM", "HS256")


def _get_jwt_expire_minutes() -> int:
    return int(os.getenv("JWT_EXPIRE_MINUTES", "60"))


# ==========================================
# 1. BĂM & KIỂM TRA MẬT KHẨU
# ==========================================
def hash_password(plain_password: str) -> str:
    """Băm mật khẩu thô thành chuỗi bcrypt an toàn trước khi lưu DB."""
    if not plain_password or len(plain_password) < 6:
        raise ValueError("Mật khẩu phải có ít nhất 6 ký tự.")
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Kiểm tra mật khẩu người dùng nhập vào có khớp với bản băm trong DB không."""
    if not plain_password or not hashed_password:
        return False
    return pwd_context.verify(plain_password, hashed_password)


# ==========================================
# 2. TẠO & GIẢI MÃ JWT TOKEN
# ==========================================
def create_access_token(
    user_id: int | str,
    email: str,
    role: Role | str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Tạo JWT access token chứa user_id, email và role."""
    role_value = role.value if isinstance(role, Role) else Role(role).value
    expire = datetime.now(timezone.utc) + (
        expires_delta if expires_delta is not None else timedelta(minutes=_get_jwt_expire_minutes())
    )
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role_value,
        "exp": expire,
    }
    return jwt.encode(payload, _get_jwt_secret(), algorithm=_get_jwt_algorithm())


def decode_access_token(token: str) -> TokenPayload:
    """Giải mã và xác thực chữ ký, thời hạn của JWT token."""
    try:
        raw_payload = jwt.decode(
            token,
            _get_jwt_secret(),
            algorithms=[_get_jwt_algorithm()],
        )
        return TokenPayload(**raw_payload)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token đã hết hạn. Vui lòng đăng nhập lại.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không hợp lệ hoặc đã bị sửa đổi.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


# ==========================================
# 3. FASTAPI DEPENDENCIES PHÂN QUYỀN (RBAC)
# ==========================================
def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> TokenPayload:
    """Dependency lấy thông tin người dùng hiện tại từ Bearer Token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu thông tin xác thực (Bearer token).",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return decode_access_token(credentials.credentials)


def require_roles(*allowed_roles: Role) -> Callable:
    """
    Dependency kiểm tra vai trò (RBAC).
    Ví dụ dùng ở API của Thành viên B:
      - Depends(require_roles(Role.DPO)) -> Chỉ DPO được vào
      - Depends(require_roles(Role.USER, Role.SUPPORT)) -> User hoặc Support được vào
    """
    def role_checker(current_user: TokenPayload = Depends(get_current_user)) -> TokenPayload:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Vai trò '{current_user.role.value}' không có quyền thực hiện thao tác này.",
            )
        return current_user

    return role_checker


def ensure_owner_or_roles(
    target_user_id: int | str,
    current_user: TokenPayload,
    bypass_roles: tuple[Role, ...] = (),
) -> None:
    """
    Kiểm tra quyền sở hữu dữ liệu (chống IDOR):
    - User chỉ được xem/sửa/xóa dữ liệu của chính mình (str(target_user_id) == current_user.sub).
    - Các vai trò trong bypass_roles (nếu có) được phép truy cập.
    """
    if current_user.role in bypass_roles:
        return
    if str(target_user_id) != str(current_user.sub):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền truy cập dữ liệu của người dùng khác.",
        )