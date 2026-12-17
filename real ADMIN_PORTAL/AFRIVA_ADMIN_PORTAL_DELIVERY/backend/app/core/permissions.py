"""Admin guard for Phase 4 routes.

ADJUST HERE if your Phase 3 user model marks admins differently.
Supported: user.is_admin / user.is_superuser, or user.role / user.role.name == "admin".
"""
from fastapi import Depends, HTTPException, status

from app.core.dependencies import get_current_user


def _is_admin(user) -> bool:
    if getattr(user, "is_admin", False) or getattr(user, "is_superuser", False):
        return True
    role = getattr(user, "role", None)
    name = getattr(role, "name", role)
    return isinstance(name, str) and name.lower() == "admin"


def require_admin(user=Depends(get_current_user)):
    if not _is_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    return user
