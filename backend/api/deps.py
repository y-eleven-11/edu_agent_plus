from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

from core.config import settings
from data.product_objects import get_user_by_id

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Decode JWT and return the current user profile from DB."""
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user = await get_user_by_id(payload["sub"])
        if not user or not user.get("active"):
            raise HTTPException(status_code=401, detail="用户不存在或已禁用")
        return {
            "user_id": user["id"],
            "username": user["username"],
            "role": user["role"],
            "full_name": user.get("full_name", ""),
            "active": bool(user.get("active", 1)),
        }
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的认证令牌")


async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """Require admin role."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="仅超级管理员可管理用户")
    return current_user


_graph_instance = None
_checkpointer_instance = None


async def get_graph():
    """获取编译后的图实例（单例）。"""
    global _graph_instance
    if _graph_instance is None:
        from graph.builder import get_compiled_graph

        _graph_instance = await get_compiled_graph()
    return _graph_instance


async def get_checkpointer():
    """获取 checkpointer 实例（单例）."""
    global _checkpointer_instance
    if _checkpointer_instance is None:
        from graph.builder import get_checkpointer as _build_cp

        _checkpointer_instance = await _build_cp()
    return _checkpointer_instance
