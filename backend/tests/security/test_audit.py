"""
Kiểm thử bảo mật cho A6 (Nhật ký truy cập), A7 (Đọc thẳng DB ciphertext) và Support che dữ liệu.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, get_db
from app.main import app


@pytest.fixture(scope="module")
def audit_engine():
    db_file = Path("test_audit.db")
    if db_file.exists():
        os.remove(db_file)
    engine = create_engine("sqlite:///./test_audit.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if db_file.exists():
        os.remove(db_file)


@pytest.fixture(scope="module")
def audit_session(audit_engine):
    Session = sessionmaker(bind=audit_engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture(scope="module")
def audit_client(audit_engine):
    Session = sessionmaker(bind=audit_engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def audit_seeded(audit_client, audit_session):
    from app.models.user import Profile, User
    from app.security.auth import hash_password
    from app.security.crypto import encrypt_field

    now = datetime.now(timezone.utc).isoformat()
    dpo = User(email="dpo@audit.example.com", password_hash=hash_password("Dpo@123456"), role="dpo", status="active", created_at=now, updated_at=now)
    sup = User(email="sup@audit.example.com", password_hash=hash_password("Sup@123456"), role="support", status="active", created_at=now, updated_at=now)
    usr = User(email="alice@audit.example.com", password_hash=hash_password("Alice@123456"), role="user", status="active", created_at=now, updated_at=now)
    audit_session.add_all([dpo, sup, usr])
    audit_session.flush()

    prof = Profile(
        user_id=usr.id,
        full_name="Alice Johnson",
        phone=encrypt_field("+44 7700 900103"),
        date_of_birth=encrypt_field("2000-01-10"),
        address=encrypt_field("221B Baker Street, London"),
        created_at=now,
        updated_at=now,
    )
    audit_session.add(prof)
    audit_session.commit()
    audit_session.refresh(dpo)
    audit_session.refresh(sup)
    audit_session.refresh(usr)
    return {"dpo": dpo, "support": sup, "user": usr}


def _login(client, email, password):
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return r.json()["access_token"]


def test_access_logs_rbac(audit_client, audit_seeded):
    """TC-RBAC-LOG: Chỉ DPO được gọi GET /admin/access-logs (401/403/200)."""
    assert audit_client.get("/api/v1/admin/access-logs").status_code == 401

    user_tok = _login(audit_client, "alice@audit.example.com", "Alice@123456")
    assert audit_client.get("/api/v1/admin/access-logs", headers={"Authorization": f"Bearer {user_tok}"}).status_code == 403

    sup_tok = _login(audit_client, "sup@audit.example.com", "Sup@123456")
    assert audit_client.get("/api/v1/admin/access-logs", headers={"Authorization": f"Bearer {sup_tok}"}).status_code == 403

    dpo_tok = _login(audit_client, "dpo@audit.example.com", "Dpo@123456")
    r = audit_client.get("/api/v1/admin/access-logs", headers={"Authorization": f"Bearer {dpo_tok}"})
    assert r.status_code == 200


def test_support_masked_profile_and_rbac(audit_client, audit_seeded):
    """TC-SUP-01: Support xem hồ sơ bị che dữ liệu nhạy cảm; user/dpo bị 403."""
    uid = audit_seeded["user"].id
    user_tok = _login(audit_client, "alice@audit.example.com", "Alice@123456")
    dpo_tok = _login(audit_client, "dpo@audit.example.com", "Dpo@123456")
    sup_tok = _login(audit_client, "sup@audit.example.com", "Sup@123456")

    assert audit_client.get(f"/api/v1/support/users/{uid}", headers={"Authorization": f"Bearer {user_tok}"}).status_code == 403
    assert audit_client.get(f"/api/v1/support/users/{uid}", headers={"Authorization": f"Bearer {dpo_tok}"}).status_code == 403

    r = audit_client.get(f"/api/v1/support/users/{uid}", headers={"Authorization": f"Bearer {sup_tok}"})
    assert r.status_code == 200
    body = r.json()
    assert body["email"].startswith("a***@")
    assert body["phone"] == "***103"
    assert body["full_name"] == "A***"
    assert "date_of_birth" not in body
    assert "address" not in body

    assert audit_client.get("/api/v1/support/users/99999", headers={"Authorization": f"Bearer {sup_tok}"}).status_code == 404


def test_audit_logs_created_for_six_actions_and_no_pii(audit_client, audit_seeded):
    """TC-LOG-01 & TC-LOG-02: Tối thiểu 6 loại hành động sinh log và không chứa dữ liệu cá nhân."""
    user_tok = _login(audit_client, "alice@audit.example.com", "Alice@123456")
    dpo_tok = _login(audit_client, "dpo@audit.example.com", "Dpo@123456")
    sup_tok = _login(audit_client, "sup@audit.example.com", "Sup@123456")
    uid = audit_seeded["user"].id

    # View, Edit, Export, Deletion request, View masked, Deletion reject
    assert audit_client.get("/api/v1/me/data", headers={"Authorization": f"Bearer {user_tok}"}).status_code == 200
    assert audit_client.patch(
        "/api/v1/me/data",
        headers={"Authorization": f"Bearer {user_tok}"},
        json={"phone": "+44 7700 900777"},
    ).status_code == 200
    assert audit_client.get("/api/v1/me/export?format=json", headers={"Authorization": f"Bearer {user_tok}"}).status_code == 200
    del_r = audit_client.post("/api/v1/me/erasure", headers={"Authorization": f"Bearer {user_tok}"}, json={"reason": "Test log"})
    assert del_r.status_code == 201
    rid = del_r.json()["id"]

    assert audit_client.get(f"/api/v1/support/users/{uid}", headers={"Authorization": f"Bearer {sup_tok}"}).status_code == 200
    assert audit_client.patch(
        f"/api/v1/admin/erasure/{rid}",
        headers={"Authorization": f"Bearer {dpo_tok}"},
        json={"decision": "reject", "notes": "Pending tax audit"},
    ).status_code == 200

    logs_r = audit_client.get("/api/v1/admin/access-logs", headers={"Authorization": f"Bearer {dpo_tok}"})
    assert logs_r.status_code == 200
    logs = logs_r.json()
    actions = {item["action"] for item in logs}
    expected_actions = {"login", "view", "edit", "export", "deletion_request", "view_masked", "deletion_reject"}
    assert expected_actions.issubset(actions)

    serialized = json.dumps(logs, ensure_ascii=False)
    for sensitive in ("+44 7700 900777", "+44 7700 900103", "2000-01-10", "221B Baker Street", "Alice@123456"):
        assert sensitive not in serialized

    # Kiểm tra lọc theo action
    filtered = audit_client.get("/api/v1/admin/access-logs?action=edit", headers={"Authorization": f"Bearer {dpo_tok}"})
    assert filtered.status_code == 200
    assert len(filtered.json()) >= 1
    assert all(row["action"] == "edit" for row in filtered.json())


def test_raw_db_ciphertext_not_plaintext(audit_seeded, audit_session):
    """TC-ENC-01: Đọc thẳng DB bảng profiles không thấy dữ liệu rõ."""
    from app.models.user import Profile

    prof = audit_session.query(Profile).filter(Profile.user_id == audit_seeded["user"].id).first()
    assert prof is not None
    assert "7700 900" not in (prof.phone or "")
    assert "2000-01-10" not in (prof.date_of_birth or "")
    assert "Baker Street" not in (prof.address or "")
