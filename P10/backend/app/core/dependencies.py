"""Shared FastAPI dependencies: DB session, pagination, authentication and role checks."""
from typing import Annotated

from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import TokenError, decode_token
from app.models import User
from app.repositories import token_repo, user_repo
from app.schemas.common import PaginationParams
from app.utils.exceptions import ForbiddenError, UnauthorizedError

DBSession = Annotated[Session, Depends(get_db)]
_bearer = HTTPBearer(auto_error=False, description="Access token from /auth/login")
_WWW = {"WWW-Authenticate": "Bearer"}


def pagination_params(
    page: Annotated[int, Query(ge=1, description="Page number (1-based)")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)


Pagination = Annotated[PaginationParams, Depends(pagination_params)]


def get_current_user(
    request: Request, db: DBSession,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    """Valid access token + live (non-revoked) session + active, verified, non-deleted user."""
    if creds is None:
        raise UnauthorizedError("Not authenticated", headers=_WWW)
    try:
        payload = decode_token(creds.credentials, "access")
        user_id = int(payload["sub"])
    except (TokenError, ValueError):
        raise UnauthorizedError("Invalid or expired token", code="invalid_token", headers=_WWW) from None
    family = payload.get("fam")
    if not family or not token_repo.family_active(db, family):
        raise UnauthorizedError("Session expired or logged out", code="session_revoked", headers=_WWW)
    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise UnauthorizedError("Invalid or expired token", code="invalid_token", headers=_WWW)
    if not user.is_active or not user.is_email_verified:
        raise ForbiddenError("This account is not active", code="account_disabled")
    request.state.token_family = family
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def current_family(request: Request, _user: CurrentUser) -> str | None:
    return getattr(request.state, "token_family", None)


CurrentFamily = Annotated[str | None, Depends(current_family)]


def require_roles(*names: str):
    def dependency(user: CurrentUser) -> User:
        if user.role.name not in names:
            raise ForbiddenError("You do not have permission to perform this action")
        return user
    return dependency


AdminUser = Annotated[User, Depends(require_roles("admin"))]
