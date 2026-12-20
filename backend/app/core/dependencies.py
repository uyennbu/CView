from typing import Callable
import uuid
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.system import Account, SessionRecord

bearer_scheme = HTTPBearer(auto_error=False)


def _validate_payload_against_db(payload: dict, db: Session) -> dict | None:
    """Xác thực tài khoản đang ACTIVE và phiên đăng nhập (nếu có session_id) chưa bị thu hồi."""
    sub = payload.get("sub")
    if not sub:
        return None
    try:
        account_uuid = uuid.UUID(str(sub))
    except ValueError:
        return None

    account = db.get(Account, account_uuid)
    if not account or account.status != "ACTIVE":
        return None

    session_id_claim = payload.get("session_id")
    if session_id_claim:
        try:
            session_uuid = uuid.UUID(str(session_id_claim))
        except ValueError:
            return None
        session_record = db.get(SessionRecord, session_uuid)
        if not session_record or session_record.account_id != account_uuid or session_record.is_revoked:
            return None

    return payload


def get_current_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    """Decode and validate the Bearer JWT token, account status, and session revocation."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chưa đăng nhập hoặc thiếu Access Token.",
        )
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access Token đã hết hạn.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access Token không hợp lệ.",
        ) from exc

    validated = _validate_payload_against_db(payload, db)
    if validated is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tài khoản không hợp lệ, đã bị khóa hoặc phiên đăng nhập đã bị thu hồi.",
        )
    return validated


def get_optional_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict | None:
    """Decode and validate Bearer JWT token against DB if present; return None if unauthenticated/invalid."""
    if credentials is None:
        return None
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
    except jwt.PyJWTError:
        return None
    return _validate_payload_against_db(payload, db)


def require_roles(*allowed_roles: str) -> Callable:
    """Dependency factory to enforce RBAC roles ('CANDIDATE', 'RECRUITER', 'ADMIN')."""

    def role_checker(payload: dict = Depends(get_current_token_payload)) -> dict:
        user_roles: list[str] = payload.get("roles", [])
        if not any(role in allowed_roles for role in user_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Yêu cầu quyền truy cập thuộc nhóm: {', '.join(allowed_roles)}",
            )
        return payload

    return role_checker

