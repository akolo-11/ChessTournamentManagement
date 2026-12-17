
# backend/app/security.py

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from uuid import uuid4

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from . import models
from .config import settings
from .database import get_db


# Argon2 is used for new passwords.
# bcrypt remains available to verify existing password hashes.
pwd_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated=["bcrypt"],
)

ALGORITHM = "HS256"

bearer_scheme = HTTPBearer(auto_error=False)


def _utcnow() -> datetime:
    """UTC timestamp compatible with the current naive DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _access_ttl() -> timedelta:
    return timedelta(minutes=settings.access_token_ttl_minutes)


def _refresh_ttl() -> timedelta:
    return timedelta(days=settings.refresh_token_ttl_days)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(user: models.User) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": user.id,
        "username": user.username,
        "role": user.role,
        "iat": now,
        "exp": now + _access_ttl(),
        "type": "access",
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[ALGORITHM],
        )

        if payload.get("type") != "access":
            return None

        if not isinstance(payload.get("sub"), str):
            return None

        return payload

    except JWTError:
        return None


def create_refresh_token(
    db: Session,
    user: models.User,
) -> str:
    raw = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()

    token = models.RefreshToken(
        id=str(uuid4()),
        user_id=user.id,
        token_hash=token_hash,
        expires_at=_utcnow() + _refresh_ttl(),
    )

    try:
        db.add(token)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return raw


def consume_refresh_token(
    db: Session,
    raw: str,
) -> models.User | None:
    """Atomically revoke a valid token before returning its user."""
    token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    now = _utcnow()

    try:
        result = db.execute(
            update(models.RefreshToken)
            .where(
                models.RefreshToken.token_hash == token_hash,
                models.RefreshToken.revoked.is_(False),
                models.RefreshToken.expires_at > now,
            )
            .values(revoked=True)
            .returning(models.RefreshToken.user_id)
        )

        user_id = result.scalar_one_or_none()
        db.commit()

    except Exception:
        db.rollback()
        raise

    if user_id is None:
        return None

    user = db.get(models.User, user_id)

    if user is None or not user.is_active:
        return None

    return user


def revoke_all_refresh_tokens(
    db: Session,
    user_id: str,
) -> None:
    try:
        db.execute(
            update(models.RefreshToken)
            .where(
                models.RefreshToken.user_id == user_id,
                models.RefreshToken.revoked.is_(False),
            )
            .values(revoked=True)
        )
        db.commit()

    except Exception:
        db.rollback()
        raise


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> models.User:
    """Validate the access token and load the current database user."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    payload = decode_access_token(credentials.credentials)

    if payload is None:
        raise unauthorized

    user = db.get(models.User, payload["sub"])

    if user is None or not user.is_active:
        raise unauthorized

    return user


def require_admin(
    current_user: models.User = Depends(get_current_user),
) -> models.User:
    """Allow administrators only."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required",
        )

    return current_user


def require_tournament_access(
    tournament_id: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> models.User:
    """Allow admins or judges assigned to this tournament."""
    if current_user.role == "admin":
        return current_user

    if current_user.role != "judge":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to manage tournaments",
        )

    assignment = db.scalar(
        select(models.TournamentJudge.user_id).where(
            models.TournamentJudge.tournament_id == tournament_id,
            models.TournamentJudge.user_id == current_user.id,
        )
    )

    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this tournament",
        )

    return current_user
