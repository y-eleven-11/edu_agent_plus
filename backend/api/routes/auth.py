"""Authentication routes - JWT login / registration / current user."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from jose import jwt

from api.deps import get_current_user
from core.config import settings
from data.product_objects import (
    create_user,
    get_user_by_username,
    verify_user_credentials,
)
from models.request import LoginRequest, RegisterRequest
from models.response import TokenResponse

router = APIRouter(prefix="/api/auth", tags=["认证"])


def _create_token(user_id: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRE_HOURS)
    payload = {"sub": user_id, "role": role, "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    """Return the current logged-in user profile."""
    return current_user


@router.post("/register", response_model=TokenResponse)
async def register(req: RegisterRequest):
    """
    Legacy registration endpoint.

    Kept for backward compatibility and tests, but the recommended path
    for real user management is the admin dashboard.
    """
    if await get_user_by_username(req.username):
        raise HTTPException(status_code=400, detail="用户名已存在")

    user_id = await create_user(
        username=req.username,
        password=req.password,
        role=req.role,
        full_name=req.full_name,
        active=True,
    )
    token = _create_token(user_id, req.role)
    return TokenResponse(
        access_token=token,
        user_id=user_id,
        username=req.username,
        role=req.role,
    )


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest):
    """User login."""
    user = await verify_user_credentials(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = _create_token(user["id"], user["role"])
    return TokenResponse(
        access_token=token,
        user_id=user["id"],
        username=user["username"],
        role=user["role"],
    )
