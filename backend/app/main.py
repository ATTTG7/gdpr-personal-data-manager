"""
Điểm khởi động ứng dụng FastAPI — LearnHub Backend.

Cách chạy server (từ thư mục backend/):
    uvicorn app.main:app --reload

Sau đó mở trình duyệt tại:
    http://localhost:8000/docs   ← Swagger UI (tương tác với API)
    http://localhost:8000/redoc  ← ReDoc (đọc tài liệu)
"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from fastapi.security import HTTPBearer

from fastapi.openapi.utils import get_openapi
from fastapi.security import HTTPBearer

# Khai báo security scheme để Swagger UI hiểu Bearer token
_bearer = HTTPBearer(auto_error=False)

app = FastAPI(
    title="LearnHub API",
    description="Hệ thống quản lý dữ liệu cá nhân theo GDPR — Dự án BTL ATTT",
    version="1.0.0",
)

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    # Thêm HTTPBearer vào components — Swagger sẽ hiện nút Authorize 🔒
    schema.setdefault("components", {})
    schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    # Áp dụng cho tất cả endpoint
    for path in schema.get("paths", {}).values():
        for operation in path.values():
            operation["security"] = [{"BearerAuth": []}]
    app.openapi_schema = schema
    return schema

app.openapi = custom_openapi


# ------------------------------------------------------------------
# Health check — kiểm tra server còn sống không
# ------------------------------------------------------------------
@app.get("/health", tags=["System"])
def health_check():
    """Trả về trạng thái server. Dùng để kiểm tra nhanh."""
    return {"status": "ok", "service": "learnhub-backend"}


# ------------------------------------------------------------------
# Xử lý lỗi toàn cục theo định dạng đã thỏa thuận với C:
# {"error": {"code": "...", "message": "..."}}
# ------------------------------------------------------------------
from fastapi import Request, HTTPException
from fastapi.exceptions import RequestValidationError

# Đăng ký các router của Thành viên B
from app.api.v1.auth import router as auth_router
from app.api.v1.me import router as me_router
from app.api.v1.erasure import user_router as erasure_user_router
from app.api.v1.erasure import admin_router as erasure_admin_router
from app.api.v1.retention import router as retention_router
from app.api.v1.admin_logs import router as admin_logs_router
from app.api.v1.support import router as support_router

API_PREFIX = "/api/v1"
app.include_router(auth_router,          prefix=API_PREFIX)
app.include_router(me_router,            prefix=API_PREFIX)
app.include_router(erasure_user_router,  prefix=API_PREFIX)
app.include_router(erasure_admin_router, prefix=API_PREFIX)
app.include_router(retention_router,     prefix=API_PREFIX)
app.include_router(admin_logs_router,    prefix=API_PREFIX)
app.include_router(support_router,       prefix=API_PREFIX)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    # Lỗi 422 giữ định dạng mặc định của FastAPI (thỏa thuận với C)
    if exc.status_code == 422:
        return JSONResponse(status_code=422, content={"detail": exc.detail})
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": str(exc.status_code), "message": exc.detail}},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Giữ nguyên định dạng mặc định FastAPI cho lỗi validation (422)
    # Dùng jsonable_encoder để đảm bảo serialize được
    from fastapi.encoders import jsonable_encoder
    return JSONResponse(
        status_code=422,
        content={"detail": jsonable_encoder(exc.errors())},
    )
