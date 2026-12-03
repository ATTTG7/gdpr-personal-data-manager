-- =============================================================
-- Migration 001: Khởi tạo schema LearnHub
-- Tác giả : Thành viên B
-- Ngày    : 2026-11-30
-- Mô tả   : Tạo toàn bộ bảng theo ERD và yêu cầu GDPR
-- =============================================================

-- Bật ràng buộc khóa ngoại (SQLite mặc định tắt)
PRAGMA foreign_keys = ON;


-- -----------------------------------------------------------
-- 1. USERS — tài khoản đăng nhập
-- -----------------------------------------------------------
-- Lý do GDPR: lưu email (dữ liệu cá nhân), password_hash (không lưu plaintext),
--             status để vô hiệu hóa tài khoản sau khi xóa (Art.17)
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT    NOT NULL UNIQUE,          -- dữ liệu cá nhân → cần kiểm soát truy cập
    password_hash TEXT    NOT NULL,                 -- bcrypt/argon2, KHÔNG BAO GIỜ lưu plaintext
    role          TEXT    NOT NULL DEFAULT 'user'   -- 'user' | 'support' | 'dpo'
                  CHECK(role IN ('user','support','dpo')),
    status        TEXT    NOT NULL DEFAULT 'active' -- 'active' | 'deleted'
                  CHECK(status IN ('active','deleted')),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);


-- -----------------------------------------------------------
-- 2. PROFILES — thông tin cá nhân (các trường nhạy cảm MÃ HÓA)
-- -----------------------------------------------------------
-- Lý do GDPR: phone/date_of_birth/address là "dữ liệu cá nhân đặc biệt"
--             → phải mã hóa khi lưu (Art.32), tối thiểu hóa dữ liệu (Art.5.1.c)
CREATE TABLE IF NOT EXISTS profiles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    full_name     TEXT,                             -- không mã hóa (tên hiển thị)
    phone         TEXT,                             -- MÃ HÓA AES-256-GCM
    date_of_birth TEXT,                             -- MÃ HÓA AES-256-GCM
    address       TEXT,                             -- MÃ HÓA AES-256-GCM
    avatar_url    TEXT,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT NOT NULL DEFAULT (datetime('now'))
);


-- -----------------------------------------------------------
-- 3. COURSES — khóa học (không chứa dữ liệu cá nhân)
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS courses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    description TEXT,
    instructor  TEXT,
    price       REAL    NOT NULL DEFAULT 0.0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);


-- -----------------------------------------------------------
-- 4. ENROLLMENTS — học viên đăng ký khóa học
-- -----------------------------------------------------------
-- Lý do GDPR: liên kết user với course → dữ liệu hành vi, cần lưu giữ
--             theo thời hạn trong RoPA
CREATE TABLE IF NOT EXISTS enrollments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id    INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    enrolled_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, course_id)                      -- mỗi user chỉ đăng ký 1 lần
);


-- -----------------------------------------------------------
-- 5. INVOICES — hóa đơn thanh toán
-- -----------------------------------------------------------
-- Lý do GDPR: hóa đơn là dữ liệu tài chính → ngoại lệ giữ lại khi có
--             yêu cầu xóa (Art.17.3.b - nghĩa vụ pháp lý)
-- billing_address: MÃ HÓA AES-256-GCM (thỏa thuận với A)
CREATE TABLE IF NOT EXISTS invoices (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    enrollment_id   INTEGER REFERENCES enrollments(id) ON DELETE SET NULL,
    amount          REAL    NOT NULL,
    billing_address TEXT,                           -- MÃ HÓA AES-256-GCM
    issued_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    retained_summary TEXT                           -- lý do giữ lại sau khi xóa (tóm tắt ẩn danh)
);


-- -----------------------------------------------------------
-- 6. ERASURE_REQUESTS — yêu cầu xóa dữ liệu (GDPR Art.17)
-- -----------------------------------------------------------
-- Lý do GDPR: quyền xóa (Right to Erasure) là bắt buộc theo GDPR
-- Luồng: user tạo request → DPO duyệt/từ chối → hệ thống thực thi
CREATE TABLE IF NOT EXISTS erasure_requests (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason       TEXT,                              -- lý do user đưa ra
    status       TEXT    NOT NULL DEFAULT 'pending'
                 CHECK(status IN ('pending','approved','rejected','completed')),
    requested_at TEXT    NOT NULL DEFAULT (datetime('now')),
    decided_at   TEXT,                              -- thời điểm DPO ra quyết định
    decided_by   INTEGER REFERENCES users(id),     -- DPO nào duyệt/từ chối
    notes        TEXT                               -- ghi chú của DPO
);


-- -----------------------------------------------------------
-- 7. ACCESS_LOGS — nhật ký truy cập (theo yêu cầu của A)
-- -----------------------------------------------------------
-- Lý do GDPR: trách nhiệm giải trình (Art.5.2) → phải log ai truy cập
--             dữ liệu cá nhân của ai, lúc nào, kết quả gì
-- Cột được thỏa thuận với A (xem mục 2 hướng dẫn):
--   id, actor_id, actor_role, subject_id, action, resource, result, ip, created_at
CREATE TABLE IF NOT EXISTS access_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id    INTEGER,                            -- user thực hiện hành động (NULL = anonymous)
    actor_role  TEXT,                               -- vai trò tại thời điểm đó
    subject_id  INTEGER,                            -- user bị tác động (dữ liệu của ai)
    action      TEXT    NOT NULL,                   -- 'view' | 'edit' | 'export' | 'delete' | 'login'
    resource    TEXT    NOT NULL,                   -- ví dụ: 'profiles' | 'invoices'
    result      TEXT    NOT NULL DEFAULT 'success'
                CHECK(result IN ('success','denied','error')),
    ip          TEXT,                               -- địa chỉ IP của client
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
