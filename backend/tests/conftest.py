"""Các fixture của pytest và cấu hình dùng để kiểm thử backend với cơ chế tự động hoàn tác (rollback) cơ sở dữ liệu."""

from datetime import datetime, timedelta, timezone
import uuid
from tempfile import TemporaryDirectory

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import engine, get_db
import app.core.database as app_db
from app.main import app
import app.middlewares.logger_utils as app_logger_utils
from app.models.system import Account, SessionRecord


@pytest.fixture(scope="function", autouse=True)
def db_session_rollback(monkeypatch):
    """Mỗi bài test chạy trong một savepoint transaction riêng biệt và tự động rollback sau khi test xong.

    Đảm bảo 100% dữ liệu tạo trong quá trình test (qua API hoặc trực tiếp qua ORM)
    không bị lưu lại gây rác cơ sở dữ liệu.
    """
    connection = engine.connect()
    transaction = connection.begin() # Bọc transaction ngoài + savepoint trong 
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )

    # Chống việc middleware/utils gọi session.close() làm đóng sớm session trong lúc test đang chạy
    real_close = session.close
    session.close = lambda: None

    # Override SessionLocal trong app_db và app_logger_utils để toàn bộ các tầng dùng chung session transaction này
    monkeypatch.setattr(app_db, "SessionLocal", lambda: session)
    monkeypatch.setattr(app_logger_utils, "SessionLocal", lambda: session)
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", False)
    monkeypatch.setattr(settings, "EMAIL_VERIFICATION_REQUIRED", False)

    def override_get_db():
        try:
            yield session
        finally:
            pass

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    # dọn dẹp 
    try:
        yield session
    finally:
        try:
            real_close() # đóng session thật
        finally:
            try:
                transaction.rollback() # hoàn tác toàn bộ
            finally:
                connection.close() # trả connection về pool


@pytest.fixture(scope="function")
def test_session_record(db_session):
    """Tạo một cặp tài khoản / phiên đăng nhập cô lập phục vụ cho các bài test audit-log (nhật ký hoạt động)"""
    suffix = uuid.uuid4().hex
    account = Account(
        username=f"test_user_{suffix}",
        email=f"test_{suffix}@example.com",
        password_hash="not-a-login-credential",
        status="ACTIVE",
    )
    db_session.add(account)
    db_session.flush()

    session_record = SessionRecord(
        account_id=account.account_id,
        refresh_token_hash=uuid.uuid4().hex,
        ip_address="127.0.0.1",
        user_agent="pytest-client",
        is_revoked=False,
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )
    db_session.add(session_record)
    db_session.flush()
    return session_record


@pytest.fixture(scope="function")
def isolated_upload_dir(monkeypatch):
    """Giả lập MinIO storage trong bộ nhớ khi chạy test để không cần MinIO server thật."""
    from fastapi import HTTPException, status
    from app.services import storage_service

    store: dict[str, bytes] = {}

    def fake_upload(object_key: str, data: bytes, original_name: str) -> None:
        store[object_key] = data

    def fake_read(object_key: str) -> bytes:
        if object_key not in store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy file PDF gốc của CV trên MinIO.",
            )
        return store[object_key]

    def fake_delete(object_key: str) -> None:
        store.pop(object_key, None)

    monkeypatch.setattr(storage_service, "upload_pdf_to_minio", fake_upload)
    monkeypatch.setattr(storage_service, "read_pdf_from_minio", fake_read)
    monkeypatch.setattr(storage_service, "delete_pdf_from_minio", fake_delete)
    # Patch imported references in routers/services
    from app.routers import resumes as resumes_router
    monkeypatch.setattr(resumes_router, "upload_pdf_to_minio", fake_upload)
    monkeypatch.setattr(resumes_router, "read_pdf_from_minio", fake_read)
    monkeypatch.setattr(resumes_router, "delete_pdf_from_minio", fake_delete)
    yield store


@pytest.fixture(scope="function")
def db_session(db_session_rollback):
    """Trả lại đúng session từ db_session_rollback"""
    return db_session_rollback


@pytest.fixture(scope="function")
def client(db_session):
    """Tạo TestClient(app) để giả lập gọi API (GET, POST...) trực tiếp vào app FastAPI"""
    return TestClient(app)
