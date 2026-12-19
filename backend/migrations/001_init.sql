-- =============================================================
-- Migration 001: Khởi tạo schema LearnHub
-- Tác giả : Thành viên B
-- Ngày    : 2026-11-30 (cập nhật khớp RoPA v1.0)
-- Mô tả   : Tạo toàn bộ bảng theo ERD và yêu cầu GDPR
-- =============================================================

-- Bật ràng buộc khóa ngoại (SQLite mặc định tắt)
PRAGMA foreign_keys = ON;


-- -----------------------------------------------------------
-- 1. USERS — tài khoản đăng nhập (P1, P5)
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    email            TEXT    NOT NULL UNIQUE,          -- P1: đăng nhập, liên hệ
    password_hash    TEXT    NOT NULL,                 -- P1: bcrypt/argon2, không lưu plaintext
    role             TEXT    NOT NULL DEFAULT 'user'   -- P1: 'user' | 'support' | 'dpo'
                     CHECK(role IN ('user','support','dpo')),
    status           TEXT    NOT NULL DEFAULT 'active' -- P1: 'active' | 'closed' | 'deleted' | 'anonymized'
                     CHECK(status IN ('active','closed','deleted','anonymized')),
    created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    closed_at        TEXT,                             -- P1: mốc tính hạn xóa 30 ngày sau đóng tài khoản
    last_activity_at TEXT                              -- P5: mốc tính 24 tháng không tương tác
);


-- -----------------------------------------------------------
-- 2. PROFILES — thông tin cá nhân (P1, mã hóa AES-256-GCM)
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS profiles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    full_name     TEXT,                             -- P1: tên hiển thị
    phone         TEXT,                             -- P1: MÃ HÓA AES-256-GCM
    date_of_birth TEXT,                             -- P1: MÃ HÓA AES-256-GCM
    address       TEXT,                             -- P1: MÃ HÓA AES-256-GCM
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT NOT NULL DEFAULT (datetime('now'))
);


-- -----------------------------------------------------------
-- 3. CONSENTS — đồng ý nhận bản tin/khuyến mãi (P5)
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS consents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose      TEXT    NOT NULL DEFAULT 'marketing', -- P5: 'marketing'
    granted      INTEGER NOT NULL DEFAULT 0 CHECK(granted IN (0,1)),
    granted_at   TEXT,
    withdrawn_at TEXT,
    UNIQUE(user_id, purpose)
);


-- -----------------------------------------------------------
-- 4. COURSES — khóa học (không chứa dữ liệu cá nhân)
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
-- 5. ENROLLMENTS — học viên đăng ký khóa học (P2)
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS enrollments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id    INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    enrolled_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, course_id)
);


-- -----------------------------------------------------------
-- 6. INVOICES — hóa đơn thanh toán (P3, ngoại lệ Điều 17(3)(b))
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS invoices (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER REFERENCES users(id) ON DELETE SET NULL, -- NULL khi đã ẩn danh liên kết
    enrollment_id    INTEGER REFERENCES enrollments(id) ON DELETE SET NULL,
    amount           REAL    NOT NULL,
    billing_address  TEXT,                           -- P3: MÃ HÓA AES-256-GCM
    issued_at        TEXT    NOT NULL DEFAULT (datetime('now')),
    retain_until     TEXT,                           -- P3: hạn lưu trữ chứng từ (7 năm)
    retained_summary TEXT                            -- P3: lý do giữ lại sau khi xóa
);


-- -----------------------------------------------------------
-- 7. ERASURE_REQUESTS — yêu cầu xóa dữ liệu (P6, GDPR Art.17)
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS erasure_requests (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason           TEXT,
    status           TEXT    NOT NULL DEFAULT 'pending'
                     CHECK(status IN ('pending','approved','rejected','completed')),
    requested_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    due_at           TEXT,                           -- P6: hạn xử lý mặc định +30 ngày (Điều 12(3))
    decided_at       TEXT,
    decided_by       INTEGER REFERENCES users(id),
    notes            TEXT,                           -- P6: bắt buộc khi từ chối
    retained_summary TEXT                            -- P6: JSON tóm tắt dữ liệu đã xóa/giữ lại
);


-- -----------------------------------------------------------
-- 8. ACCESS_LOGS — nhật ký truy cập (P4, Điều 5(2) & Điều 32)
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS access_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id    INTEGER,
    actor_role  TEXT,
    subject_id  INTEGER,
    action      TEXT    NOT NULL,
    resource    TEXT    NOT NULL,
    result      TEXT    NOT NULL DEFAULT 'success'
                CHECK(result IN ('success','denied','error')),
    ip          TEXT,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
