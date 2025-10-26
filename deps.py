# app/deps.py
# ---
# - تعريف dependencies التي تُستخدم في الـ path operations.
# - تشمل `get_db`، `get_current_user`.
# - دوال التحقق من الصلاحيات (Role Checks) مثل `require_admin`.

from typing import Generator
from fastapi import Depends, HTTPException, status

from . import auth, models
from .db import get_db as get_db_session

def get_db() -> Generator:
    yield from get_db_session()

# Simple Role Checkers
def require_admin(current_user: models.User = Depends(auth.get_current_user)):
    if current_user.role != models.UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user doesn't have enough privileges",
        )
    return current_user

def require_teacher(current_user: models.User = Depends(auth.get_current_user)):
    # In this logic, admin and assistant_admin can also do teacher's actions
    allowed_roles = [models.UserRole.teacher, models.UserRole.assistant_admin, models.UserRole.admin]
    if current_user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action requires teacher privileges or higher",
        )
    return current_user