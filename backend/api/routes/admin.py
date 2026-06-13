"""Admin-only management routes."""

from fastapi import APIRouter, Depends, HTTPException
from pymysql.err import IntegrityError

from api.deps import require_admin
from data.product_objects import (
    create_user,
    deactivate_user,
    list_users,
    update_user,
)
from models.request import UserCreateRequest, UserUpdateRequest

router = APIRouter(prefix="/api/admin", tags=["管理员"])


def _public_user(row: dict | None) -> dict | None:
    if not row:
        return None
    return {
        "id": row["id"],
        "username": row["username"],
        "role": row["role"],
        "full_name": row.get("full_name", ""),
        "active": row.get("active", 1),
        "created_by": row.get("created_by"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


@router.get("/users")
async def admin_user_list(
    role: str | None = None,
    active: int | None = None,
    user: dict = Depends(require_admin),
):
    """List managed users."""
    return {"items": await list_users(role=role, active=active)}


@router.post("/users")
async def admin_user_create(
    req: UserCreateRequest,
    user: dict = Depends(require_admin),
):
    """Create a new user."""
    if req.username == "admin":
        raise HTTPException(status_code=400, detail="默认超级管理员账号不能重复创建")
    try:
        user_id = await create_user(
            username=req.username,
            password=req.password,
            role=req.role,
            full_name=req.full_name,
            active=req.active,
            created_by=user["user_id"],
        )
    except IntegrityError:
        raise HTTPException(status_code=400, detail="用户名已存在")
    return _public_user(await update_user(user_id))


@router.put("/users/{user_id}")
async def admin_user_update(
    user_id: str,
    req: UserUpdateRequest,
    user: dict = Depends(require_admin),
):
    """Update an existing user."""
    if user_id == user["user_id"] and req.active is False:
        raise HTTPException(status_code=400, detail="不能停用当前登录的超级管理员")
    if user_id == user["user_id"] and req.role and req.role != "admin":
        raise HTTPException(status_code=400, detail="不能将当前登录的超级管理员降级")
    try:
        updated = await update_user(
            user_id,
            username=req.username,
            password=req.password,
            role=req.role,
            full_name=req.full_name,
            active=req.active,
        )
    except IntegrityError:
        raise HTTPException(status_code=400, detail="用户名已存在")
    if not updated:
        raise HTTPException(status_code=404, detail="用户不存在")
    return _public_user(updated)


@router.delete("/users/{user_id}")
async def admin_user_deactivate(
    user_id: str,
    user: dict = Depends(require_admin),
):
    """Disable a user."""
    if user_id == user["user_id"]:
        raise HTTPException(status_code=400, detail="不能停用当前登录的超级管理员")
    await deactivate_user(user_id)
    return {"status": "ok"}
