"""
Pydantic Schemas cho xác thực (đăng nhập / JWT token).
"""

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    """Body client gửi lên khi đăng nhập."""
    email:    EmailStr
    password: str


class TokenResponse(BaseModel):
    """
    Response trả về sau khi đăng nhập thành công.
    access_token: JWT dùng để gọi các API cần xác thực.
    token_type:   luôn là "bearer" theo chuẩn OAuth2.
    role:         vai trò của user (user/support/dpo) — C cần để hiển thị menu đúng.
    """
    access_token: str
    token_type:   str = "bearer"
    role:         str
