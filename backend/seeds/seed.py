"""
Seed data cho LearnHub — tạo dữ liệu giả lập để test (50 người dùng, 5 bộ S1–S5).

Cách chạy (từ thư mục backend/):
    python seeds/seed.py

Dữ liệu tạo ra:
  - 3 tài khoản demo cố định: dpo@learnhub.vn, support@learnhub.vn, alice@learnhub.vn
  - 47 tài khoản giả lập (.test) phủ đủ 5 bộ S1–S5 (tổng 50 users):
    + S1 (user 4–38): người dùng bình thường có profile, khóa học, hóa đơn còn hạn, consent
    + S2 (user 39–41): tài khoản đã đóng quá 30 ngày (closed_at cách 45 ngày) → test retention R1
    + S3 (user 42–44): đồng ý bản tin nhưng không hoạt động 26 tháng → test retention R2
    + S4 (user 45–46): có hóa đơn hết hạn (8 năm trước) và hóa đơn còn hạn → test retention R3 & ngoại lệ xóa
    + S5 (user 47–48): yêu cầu xóa quá hạn (35 ngày) và mới (2 ngày)
    + Dự phòng (user 49–50): người dùng bình thường dự phòng test xóa
  - 20 bản ghi access_logs cũ (14 tháng trước) → test retention R4

CẢNH BÁO: Script này XÓA toàn bộ dữ liệu cũ trước khi tạo mới.
"""

import os
import random
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from faker import Faker

# Thêm thư mục backend vào sys.path để import được app.*
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from app.security.auth import hash_password
from app.security.crypto import encrypt_field

# Đọc .env
load_dotenv(dotenv_path=Path(__file__).parent.parent.parent / ".env")

db_url = os.getenv("DATABASE_URL", "sqlite:///./learnhub.db")
db_path = db_url.replace("sqlite:///", "")
if db_path.startswith("./"):
    db_path = Path(__file__).parent.parent / db_path[2:]
db_path = Path(db_path).resolve()

fake = Faker("en_GB")
Faker.seed(42)
random.seed(42)

NOW = datetime.now(timezone.utc)


def fmt_iso(dt: datetime) -> str:
    return dt.isoformat()


def ago(days: int) -> str:
    return fmt_iso(NOW - timedelta(days=days))


def main():
    print(f"Đang kết nối tới: {db_path}")
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    print("Đang xóa dữ liệu cũ...")
    for table in [
        "access_logs",
        "erasure_requests",
        "invoices",
        "enrollments",
        "consents",
        "profiles",
        "courses",
        "users",
    ]:
        cur.execute(f"DELETE FROM {table}")
        cur.execute(f"DELETE FROM sqlite_sequence WHERE name='{table}'")

    # 1. Tạo 3 khóa học mẫu
    courses = [
        ("Python Fundamentals", "Learn Python from scratch", "Dr. Michael Turner", 500000),
        ("Information Security", "Cryptography and network security", "Prof. Hannah Lin", 800000),
        ("FastAPI Web Development", "Build Python REST APIs", "Alex Dawson", 650000),
    ]
    course_ids = []
    for title, desc, instructor, price in courses:
        cur.execute(
            "INSERT INTO courses (title, description, instructor, price, created_at) VALUES (?, ?, ?, ?, ?)",
            (title, desc, instructor, price, ago(400)),
        )
        course_ids.append(cur.lastrowid)

    # 2. Tạo 3 tài khoản demo cố định (id 1..3)
    dpo_password = os.getenv("DPO_PASSWORD") or "Dpo@123456"
    support_password = os.getenv("SUPPORT_PASSWORD") or "Support@123456"
    demo_users = [
        (1, "dpo@learnhub.vn", dpo_password, "dpo", "Sarah Jenkins (DPO)", "+44 7700 900101", "1985-03-15", "10 Downing Street, London, UK"),
        (2, "support@learnhub.vn", support_password, "support", "David Miller (Support)", "+44 7700 900102", "1990-07-20", "25 King Street, Manchester, UK"),
        (3, "alice@learnhub.vn", "Alice@123456", "user", "Alice Johnson", "+44 7700 900103", "2000-01-10", "221B Baker Street, London, UK"),
    ]
    for uid, email, pwd, role, full_name, phone, dob, addr in demo_users:
        cur.execute(
            """INSERT INTO users (id, email, password_hash, role, status, created_at, updated_at, last_activity_at)
               VALUES (?, ?, ?, ?, 'active', ?, ?, ?)""",
            (uid, email, hash_password(pwd), role, ago(400), ago(10), ago(3)),
        )
        cur.execute(
            """INSERT INTO profiles (user_id, full_name, phone, date_of_birth, address, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (uid, full_name, encrypt_field(phone), encrypt_field(dob), encrypt_field(addr), ago(400), ago(10)),
        )
        if role == "user":
            cur.execute(
                """INSERT INTO consents (user_id, purpose, granted, granted_at)
                   VALUES (?, 'marketing', 1, ?)""",
                (uid, ago(100)),
            )

    # Alice (id=3) đăng ký 2 khóa + 2 hóa đơn còn hạn
    for cid in course_ids[:2]:
        cur.execute(
            "INSERT INTO enrollments (user_id, course_id, enrolled_at) VALUES (?, ?, ?)",
            (3, cid, ago(60)),
        )
        eid = cur.lastrowid
        price = courses[cid - 1][3]
        cur.execute(
            """INSERT INTO invoices (user_id, enrollment_id, amount, billing_address, issued_at, retain_until)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (3, eid, price, encrypt_field("221B Baker Street, London, UK"), ago(60), fmt_iso(NOW + timedelta(days=7 * 365 - 60))),
        )

    # Mật khẩu băm chung cho 47 user giả lập để seed chạy nhanh
    demo_pwd_hash = hash_password("Demo@12345")

    def add_fake_user(uid: int, status: str = "active", closed_days: int | None = None, active_days: int = 5):
        name = fake.name()
        cur.execute(
            """INSERT INTO users (id, email, password_hash, role, status, created_at, updated_at, closed_at, last_activity_at)
               VALUES (?, ?, ?, 'user', ?, ?, ?, ?, ?)""",
            (
                uid,
                f"user{uid}@example.com",
                demo_pwd_hash,
                status,
                ago(400),
                ago(10),
                ago(closed_days) if closed_days is not None else None,
                ago(active_days),
            ),
        )
        cur.execute(
            """INSERT INTO profiles (user_id, full_name, phone, date_of_birth, address, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                uid,
                name,
                encrypt_field(fake.phone_number()),
                encrypt_field(str(fake.date_of_birth(minimum_age=18, maximum_age=60))),
                encrypt_field(fake.address().replace("\n", ", ")),
                ago(400),
                ago(10),
            ),
        )
        for cid in random.sample(course_ids, random.randint(1, 2)):
            cur.execute(
                "INSERT INTO enrollments (user_id, course_id, enrolled_at) VALUES (?, ?, ?)",
                (uid, cid, ago(random.randint(5, 90))),
            )

    def add_invoice(uid: int, issued_days: int, retain_years: int = 7):
        issued_dt = NOW - timedelta(days=issued_days)
        retain_dt = issued_dt + timedelta(days=365 * retain_years)
        cur.execute(
            """INSERT INTO invoices (user_id, amount, billing_address, issued_at, retain_until)
               VALUES (?, ?, ?, ?, ?)""",
            (
                uid,
                random.choice([500000, 650000, 800000]),
                encrypt_field(fake.address().replace("\n", ", ")),
                fmt_iso(issued_dt),
                fmt_iso(retain_dt),
            ),
        )

    # S1 (4..38): Bình thường
    for uid in range(4, 39):
        add_fake_user(uid)
        add_invoice(uid, random.randint(10, 300))
        if random.random() < 0.5:
            cur.execute(
                "INSERT INTO consents (user_id, purpose, granted, granted_at) VALUES (?, 'marketing', 1, ?)",
                (uid, ago(100)),
            )

    # S2 (39..41): Đã đóng tài khoản quá 30 ngày
    for uid in range(39, 42):
        add_fake_user(uid, status="closed", closed_days=45)

    # S3 (42..44): Không hoạt động 26 tháng nhưng vẫn bật marketing
    for uid in range(42, 45):
        add_fake_user(uid, active_days=26 * 30)
        cur.execute(
            "INSERT INTO consents (user_id, purpose, granted, granted_at) VALUES (?, 'marketing', 1, ?)",
            (uid, ago(900)),
        )

    # S4 (45..46): Có hóa đơn hết hạn (8 năm trước) và hóa đơn còn hạn
    for uid in (45, 46):
        add_fake_user(uid)
        add_invoice(uid, issued_days=8 * 365, retain_years=7)  # hết hạn
        add_invoice(uid, issued_days=60, retain_years=7)       # còn hạn

    # S5 (47..48): Yêu cầu xóa quá hạn (35 ngày) và mới (2 ngày)
    for uid, days in ((47, 35), (48, 2)):
        add_fake_user(uid)
        req_dt = NOW - timedelta(days=days)
        due_dt = req_dt + timedelta(days=30)
        cur.execute(
            """INSERT INTO erasure_requests (user_id, reason, status, requested_at, due_at)
               VALUES (?, 'No longer using the service', 'pending', ?, ?)""",
            (uid, fmt_iso(req_dt), fmt_iso(due_dt)),
        )

    # Dự phòng (49..50)
    add_fake_user(49)
    add_fake_user(50)

    # Nhật ký mẫu + 20 log cũ 14 tháng để test retention R4
    sample_logs = [
        (3, "user", 3, "view", "profiles", "success", "127.0.0.1", ago(1)),
        (2, "support", 3, "view", "profiles", "success", "192.168.1.10", ago(1)),
        (3, "user", 3, "export", "profiles", "success", "127.0.0.1", ago(1)),
    ]
    for actor_id, actor_role, subject_id, action, resource, result, ip, created_at in sample_logs:
        cur.execute(
            """INSERT INTO access_logs (actor_id, actor_role, subject_id, action, resource, result, ip, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (actor_id, actor_role, subject_id, action, resource, result, ip, created_at),
        )
    for _ in range(20):
        cur.execute(
            """INSERT INTO access_logs (actor_id, actor_role, subject_id, action, resource, result, ip, created_at)
               VALUES (4, 'user', 4, 'view', 'me/data', 'success', '127.0.0.1', ?)""",
            (ago(14 * 30),),
        )

    conn.commit()
    conn.close()

    print(f"Seed hoàn thành: 50 users (S1–S5) tại {db_path}")
    print("Tài khoản demo:")
    print("  DPO     : dpo@learnhub.vn     / Dpo@123456")
    print("  Support : support@learnhub.vn / Support@123456")
    print("  User    : alice@learnhub.vn   / Alice@123456")


if __name__ == "__main__":
    main()
