"""
Retention Job — Tự động xóa dữ liệu hết hạn lưu trữ.
Thực thi quyền hạn chế lưu trữ theo GDPR Art.5.1.e (Storage Limitation).

Thời hạn theo RoPA:
  - profiles      : 3 năm kể từ updated_at
  - access_logs   : 1 năm kể từ created_at
  - erasure_requests (completed/rejected): 1 năm kể từ decided_at

Cách chạy thủ công (dry-run, không xóa thật):
    python -m app.api.v1.retention --dry-run

Cách chạy thật:
    python -m app.api.v1.retention --run

Cách gọi qua API (chỉ DPO):
    POST /api/v1/admin/retention/run?dry_run=true
    POST /api/v1/admin/retention/run?dry_run=false
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

# Thêm backend/ vào path khi chạy trực tiếp
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.db.database import get_db, SessionLocal
from app.security.auth import TokenPayload, require_roles, Role

router = APIRouter(prefix="/admin/retention", tags=["Retention — Lưu trữ dữ liệu (DPO)"])

# ------------------------------------------------------------------
# Hàm lõi: thực hiện xóa, hỗ trợ dry_run
# ------------------------------------------------------------------

def run_retention(db: Session, dry_run: bool = True) -> Dict:
    """
    Quét và xóa dữ liệu hết hạn theo RoPA.

    dry_run=True  → chỉ đếm, không xóa (an toàn để kiểm tra trước)
    dry_run=False → xóa thật

    Trả về dict tóm tắt kết quả.
    """
    now = datetime.now(timezone.utc)

    # Thời điểm hết hạn
    profile_cutoff   = (now - timedelta(days=3 * 365)).isoformat()   # 3 năm
    log_cutoff       = (now - timedelta(days=365)).isoformat()        # 1 năm
    erasure_cutoff   = (now - timedelta(days=365)).isoformat()        # 1 năm

    results = {}

    # --- 1. Profiles quá hạn ---
    q_profiles = text("""
        SELECT p.id, p.user_id, p.updated_at
        FROM profiles p
        JOIN users u ON u.id = p.user_id
        WHERE u.status = 'active'
          AND p.updated_at IS NOT NULL
          AND p.updated_at < :cutoff
    """)
    rows = db.execute(q_profiles, {"cutoff": profile_cutoff}).fetchall()
    results["profiles_expired"] = len(rows)

    if not dry_run and rows:
        ids = [r[0] for r in rows]
        db.execute(
            text("DELETE FROM profiles WHERE id IN :ids"),
            {"ids": tuple(ids) if len(ids) > 1 else f"({ids[0]})"},
        )

    # --- 2. Access logs quá hạn ---
    q_logs = text("""
        SELECT COUNT(*) FROM access_logs
        WHERE created_at < :cutoff
    """)
    count_logs = db.execute(q_logs, {"cutoff": log_cutoff}).scalar()
    results["access_logs_expired"] = count_logs

    if not dry_run and count_logs:
        db.execute(text("DELETE FROM access_logs WHERE created_at < :cutoff"),
                   {"cutoff": log_cutoff})

    # --- 3. Erasure requests hoàn thành/từ chối quá hạn ---
    q_er = text("""
        SELECT COUNT(*) FROM erasure_requests
        WHERE status IN ('completed', 'rejected')
          AND decided_at < :cutoff
    """)
    count_er = db.execute(q_er, {"cutoff": erasure_cutoff}).scalar()
    results["erasure_requests_expired"] = count_er

    if not dry_run and count_er:
        db.execute(
            text("""DELETE FROM erasure_requests
                    WHERE status IN ('completed','rejected')
                      AND decided_at < :cutoff"""),
            {"cutoff": erasure_cutoff},
        )

    if not dry_run:
        db.commit()

    results["dry_run"]    = dry_run
    results["ran_at"]     = now.isoformat()
    results["note"] = (
        "Chế độ dry-run: không xóa dữ liệu thật. Thêm ?dry_run=false để xóa."
        if dry_run else
        "Đã xóa dữ liệu hết hạn theo RoPA (GDPR Art.5.1.e)."
    )
    return results


# ------------------------------------------------------------------
# API endpoint — chỉ DPO được gọi
# ------------------------------------------------------------------

@router.post(
    "/run",
    summary="[DPO] Chạy retention job xóa dữ liệu hết hạn",
    description=(
        "**dry_run=true** (mặc định): chỉ đếm, không xóa — an toàn để kiểm tra.\n\n"
        "**dry_run=false**: xóa thật dữ liệu hết hạn theo RoPA."
    ),
)
def trigger_retention(
    dry_run: bool = Query(default=True, description="true = chỉ xem, false = xóa thật"),
    current_user: TokenPayload = Depends(require_roles(Role.DPO)),
    db: Session = Depends(get_db),
):
    return run_retention(db, dry_run=dry_run)


# ------------------------------------------------------------------
# Chạy trực tiếp từ command line
# ------------------------------------------------------------------

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=Path(__file__).resolve().parents[3] / ".env")

    parser = argparse.ArgumentParser(description="Retention job — GDPR Art.5.1.e")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run", action="store_true", help="Chỉ xem, không xóa")
    group.add_argument("--run",     action="store_true", help="Xóa thật")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        result = run_retention(db, dry_run=args.dry_run)
        print("\n=== Kết quả Retention Job ===")
        for k, v in result.items():
            print(f"  {k:35} : {v}")
    finally:
        db.close()
