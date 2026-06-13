"""
中间件 - CORS / 限流 / 请求日志
"""
import time
import logging
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from core.config import settings

logger = logging.getLogger("middleware")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """简易限流中间件 - 基于IP的滑动窗口"""

    # 这些读接口在页面加载时会被并行或重复拉取，放宽限制以免误伤交互。
    _EXEMPT_GET_PATHS = (
        "/api/question/history",
        "/api/course/history",
        "/api/homework/history",
    )

    def __init__(self, app, rpm: int = None):
        super().__init__(app)
        self.rpm = rpm or settings.RATE_LIMIT_RPM
        self._requests: dict[str, list[float]] = {}

    def _is_exempt(self, request: Request) -> bool:
        if request.method != "GET":
            return False
        path = request.url.path
        return any(path == prefix or path.startswith(f"{prefix}/") for prefix in self._EXEMPT_GET_PATHS)

    async def dispatch(self, request: Request, call_next):
        # 健康检查不限流
        if request.url.path == "/api/health":
            return await call_next(request)

        if self._is_exempt(request):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        # 清理过期记录
        if client_ip in self._requests:
            self._requests[client_ip] = [
                t for t in self._requests[client_ip] if now - t < 60
            ]
        else:
            self._requests[client_ip] = []

        # 检查限流
        if len(self._requests[client_ip]) >= self.rpm:
            return JSONResponse(
                status_code=429,
                content={"error_code": "RATE_LIMIT", "detail": "请求过于频繁，请稍后再试"},
            )

        self._requests[client_ip].append(now)
        return await call_next(request)


class LoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        # 处理请求
        response: Response = await call_next(request)

        # 计算耗时
        duration = time.time() - start_time

        # 记录日志（跳过SSE流式请求，避免日志过多）
        is_sse = "/stream" in request.url.path
        if not is_sse:
            logger.info(
                f"{request.method} {request.url.path} "
                f"status={response.status_code} "
                f"duration={duration:.3f}s"
            )

        return response
