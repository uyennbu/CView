"""Pytest fixtures and configuration for backend testing with automated database rollback."""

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
    transaction = connection.begin()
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

    def override_get_db():
        try:
            yield session
        finally:
            pass

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    try:
        yield session
    finally:
        try:
            real_close()
        finally:
            try:
                transaction.rollback()
            finally:
                connection.close()


@pytest.fixture(scope="function")
def test_session_record(db_session):
    """Create an isolated account/session pair for audit-log tests."""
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
    """Keep uploaded test files outside the repository and remove them after each test."""
    with TemporaryDirectory(prefix="cview-test-uploads-") as upload_dir:
        monkeypatch.setattr(settings, "UPLOAD_DIR", upload_dir)
        yield upload_dir


@pytest.fixture(scope="function")
def db_session(db_session_rollback):
    """Cung cấp database session có rollback tự động cho các bài test."""
    return db_session_rollback


@pytest.fixture(scope="function")
def client(db_session):
    """FastAPI TestClient kết nối cùng session có rollback tự động."""
    return TestClient(app)
