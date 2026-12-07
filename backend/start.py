"""Khởi động backend trong Docker: migrate, seed nếu DB trống, rồi chạy uvicorn."""

import os
import sqlite3
import subprocess
import sys


def _resolve_db_path() -> str:
    db_url = os.getenv("DATABASE_URL", "sqlite:///./learnhub.db")
    db_path = db_url.replace("sqlite:///", "").replace("sqlite://", "")
    if db_path.startswith("./"):
        db_path = db_path[2:]
    return os.path.abspath(db_path)


def main() -> None:
    subprocess.run([sys.executable, "migrations/run_migration.py"], check=True)

    db_path = _resolve_db_path()
    conn = sqlite3.connect(db_path)
    try:
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()

    if user_count == 0:
        print("Database trống — đang chạy seeds/seed.py...")
        subprocess.run([sys.executable, "seeds/seed.py"], check=True)
    else:
        print(f"Database đã có {user_count} users — bỏ qua seed.")

    port = os.getenv("PORT", "8000")
    os.execvp(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            port,
        ],
    )


if __name__ == "__main__":
    main()
