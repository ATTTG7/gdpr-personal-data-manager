"""
Retention Job — Tự động xóa/ẩn danh dữ liệu hết hạn lưu trữ theo RoPA (GDPR Art.5.1.e).

Quy tắc khớp docs/02-ropa.md:
  - R1 (P1): Tài khoản đã đóng/xóa quá 30 ngày → xóa profile/enrollments/consents, ẩn danh user
  - R2 (P5): Đồng ý bản tin nhưng không hoạt động quá 24 tháng → rút đồng ý (granted=0)
  - R3 (P3): Hóa đơn hết hạn lưu trữ (retain_until < now) → xóa hóa đơn
  - R4 (P4): Nhật ký truy cập quá 12 tháng → xóa log
  - R5 (P6): Yêu cầu xóa đã xử lý quá 3 năm → xóa hồ sơ yêu cầu

Cách chạy thủ công:
    python -m app.api.v1.retention --dry-run
    python -m app.api.v1.retention --run
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.db.database import SessionLocal, get_db
from app.security.audit import get_client_ip, record_access
from app.security.auth import Role, TokenPayload, require_roles

router = APIRouter(prefix="/admin/retention", tags=["Retention — Lưu trữ dữ liệu (DPO)"])


def run_retention(db: Session, dry_run: bool = True) -> Dict:
    """
    Quét và xử lý dữ liệu hết hạn theo RoPA.
    dry_run=True  → chỉ đếm, không sửa/xóa
    dry_run=False → thực thi xử lý thật
    """
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    closed_cutoff = (now - timedelta(days=30)).isoformat()        # 30 ngày (P1)
    inactive_cutoff = (now - timedelta(days=24 * 30)).isoformat() # 24 tháng (P5)
    log_cutoff = (now - timedelta(days=365)).isoformat()          # 12 tháng (P4)
    erasure_cutoff = (now - timedelta(days=3 * 365)).isoformat()  # 3 năm (P6)

    results: Dict = {}

    # R1: Tài khoản closed/deleted quá 30 ngày còn sót dữ liệu hồ sơ/đăng ký/consent
    r1_rows = db.execute(
        text("""
            SELECT u.id
            FROM users u
            WHERE u.status IN ('closed', 'deleted')
              AND u.closed_at IS NOT NULL
              AND u.closed_at < :cutoff
              AND (
                  EXISTS (SELECT 1 FROM profiles p WHERE p.user_id = u.id)
                  OR EXISTS (SELECT 1 FROM enrollments e WHERE e.user_id = u.id)
                  OR EXISTS (SELECT 1 FROM consents c WHERE c.user_id = u.id)
                  OR u.email NOT LIKE 'deleted-%@anonymized.invalid'
              )
        """),
        {"cutoff": closed_cutoff},
    ).fetchall()
    results["closed_accounts_expired"] = len(r1_rows)

    if not dry_run and r1_rows:
        for (uid,) in r1_rows:
            db.execute(text("DELETE FROM profiles WHERE user_id = :u"), {"u": uid})
            db.execute(text("DELETE FROM enrollments WHERE user_id = :u"), {"u": uid})
            db.execute(text("DELETE FROM consents WHERE user_id = :u"), {"u": uid})
            db.execute(
                text("""
                    UPDATE users
                    SET email = :e, password_hash = '!', status = 'anonymized', updated_at = :now
                    WHERE id = :u
                """),
                {"e": f"deleted-{uid}@anonymized.invalid", "now": now_iso, "u": uid},
            )

    # R2: Đồng ý bản tin (P5) không tương tác quá 24 tháng
    r2_rows = db.execute(
        text("""
            SELECT c.id
            FROM consents c
            JOIN users u ON u.id = c.user_id
            WHERE c.purpose = 'marketing'
              AND c.granted = 1
              AND u.last_activity_at IS NOT NULL
              AND u.last_activity_at < :cutoff
        """),
        {"cutoff": inactive_cutoff},
    ).fetchall()
    results["stale_marketing_consents"] = len(r2_rows)

    if not dry_run and r2_rows:
        for (cid,) in r2_rows:
            db.execute(
                text("UPDATE consents SET granted = 0, withdrawn_at = :now WHERE id = :id"),
                {"now": now_iso, "id": cid},
            )

    # R3: Hóa đơn hết hạn lưu trữ (P3: retain_until < now)
    r3_count = db.execute(
        text("SELECT COUNT(*) FROM invoices WHERE retain_until IS NOT NULL AND retain_until < :now"),
        {"now": now_iso},
    ).scalar()
    results["invoices_expired"] = r3_count or 0

    if not dry_run and r3_count:
        db.execute(
            text("DELETE FROM invoices WHERE retain_until IS NOT NULL AND retain_until < :now"),
            {"now": now_iso},
        )

    # R4: Access logs quá 12 tháng (P4)
    r4_count = db.execute(
        text("SELECT COUNT(*) FROM access_logs WHERE created_at < :cutoff"),
        {"cutoff": log_cutoff},
    ).scalar()
    results["access_logs_expired"] = r4_count or 0

    if not dry_run and r4_count:
        db.execute(
            text("DELETE FROM access_logs WHERE created_at < :cutoff"),
            {"cutoff": log_cutoff},
        )

    # R5: Erasure requests đã xử lý quá 3 năm (P6)
    r5_count = db.execute(
        text("""
            SELECT COUNT(*) FROM erasure_requests
            WHERE status IN ('completed', 'rejected')
              AND decided_at IS NOT NULL
              AND decided_at < :cutoff
        """),
        {"cutoff": erasure_cutoff},
    ).scalar()
    results["erasure_requests_expired"] = r5_count or 0

    if not dry_run and r5_count:
        db.execute(
            text("""
                DELETE FROM erasure_requests
                WHERE status IN ('completed', 'rejected')
                  AND decided_at IS NOT NULL
                  AND decided_at < :cutoff
            """),
            {"cutoff": erasure_cutoff},
        )

    if not dry_run:
        db.commit()

    results["dry_run"] = dry_run
    results["ran_at"] = now_iso
    results["note"] = (
        "Chế độ dry-run: không xóa dữ liệu thật. Thêm ?dry_run=false để xóa."
        if dry_run
        else "Đã xử lý dữ liệu hết hạn theo RoPA (GDPR Art.5.1.e)."
    )
    return results


@router.post(
    "/run",
    summary="[DPO] Chạy retention job xóa dữ liệu hết hạn",
    description=(
        "**dry_run=true** (mặc định): chỉ đếm, không xóa.\n\n"
        "**dry_run=false**: xóa/ẩn danh dữ liệu hết hạn theo RoPA."
    ),
)
def trigger_retention(
    request: Request,
    dry_run: bool = Query(default=True, description="true = chỉ xem, false = xóa thật"),
    current_user: TokenPayload = Depends(require_roles(Role.DPO)),
    db: Session = Depends(get_db),
):
    result = run_retention(db, dry_run=dry_run)
    record_access(
        db=db,
        actor_id=int(current_user.sub),
        actor_role=current_user.role.value,
        subject_id=None,
        action="retention_run",
        resource=f"admin/retention/run:dry_run={dry_run}",
        result="success",
        ip=get_client_ip(request),
    )
    return result


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv(dotenv_path=Path(__file__).resolve().parents[3] / ".env")

    parser = argparse.ArgumentParser(description="Retention job — GDPR Art.5.1.e")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run", action="store_true", help="Chỉ xem, không xóa")
    group.add_argument("--run", action="store_true", help="Xóa thật")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        result = run_retention(db, dry_run=args.dry_run)
        print("\n=== Kết quả Retention Job ===")
        for k, v in result.items():
            print(f"  {k:35} : {v}")
    finally:
        db.close()
