"""Dependencies shared by protected API routes."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.database.database import get_db
from app.models.user import AuthSession, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_session(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> AuthSession:
    """Resolve a valid bearer token to an active, non-revoked database session."""
    claims = decode_access_token(token)
    try:
        user_id = UUID(str(claims["sub"]))
        session_id = UUID(str(claims["jti"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise _unauthorized() from exc

    auth_session = db.scalar(
        select(AuthSession)
        .options(joinedload(AuthSession.user))
        .where(AuthSession.id == session_id, AuthSession.user_id == user_id)
    )
    if (
        auth_session is None
        or auth_session.revoked_at is not None
        or (auth_session.expires_at.replace(tzinfo=UTC) if auth_session.expires_at.tzinfo is None else auth_session.expires_at) <= datetime.now(UTC)
    ):
        raise _unauthorized()
    return auth_session


def get_current_user(
    auth_session: AuthSession = Depends(get_current_session),
) -> User:
    """Return the user associated with the verified access token."""
    return auth_session.user


def get_development_user(db: Session = Depends(get_db)) -> User:
    """Resolve the one explicitly configured demo user for local transaction work."""
    settings = get_settings()
    if not settings.enable_development_transactions:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unauthenticated transaction access is disabled. Enable it only for development.",
        )
    if settings.development_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Set DEVELOPMENT_USER_ID to Aman’s seeded database user ID.",
        )
    user = db.get(User, settings.development_user_id)
    if user is None or user.name.casefold() != "aman sharma":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Configured development user is missing or is not Aman Sharma.",
        )
    return user
